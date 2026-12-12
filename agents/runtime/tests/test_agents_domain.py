"""Domain agents: the rules decide, the model only explains."""

from __future__ import annotations

import json

import pytest
from corsia_agents.agents import AGENTS, Agent
from corsia_agents.agents.sepsis_sentinel import NEWS2_ALERT_THRESHOLD, NEWS2_EMERGENCY_THRESHOLD
from corsia_agents.llm import FakeLLMClient, dev_responder
from corsia_agents.verifier import verify
from corsia_schemas import ActionKind, ActionState, Risk, VerdictKind


def downplaying_llm() -> FakeLLMClient:
    return FakeLLMClient(
        lambda messages: "NEWS2 is 1, low risk. The patient is stable; no escalation is needed."
    )


def alarmist_llm() -> FakeLLMClient:
    return FakeLLMClient(lambda messages: "NEWS2 9: escalate immediately, call the outreach team!")


def run(agent: str, task, gateway, principal, patient: str, llm, **inputs):
    gw = gateway(principal, agent=f"{agent}@test", pinned_patient=patient)
    t = task(agent, principal, patient, **inputs)
    return AGENTS[agent].run(t, gw, llm), gw


def test_registry():
    assert {"sepsis_sentinel", "results_reader", "copilot"} <= AGENTS.keys()
    for agent in AGENTS.values():
        assert isinstance(agent, Agent)
        assert agent.bundle.startswith(f"{agent.name}@{agent.version}#")
    assert NEWS2_ALERT_THRESHOLD == 5 and NEWS2_EMERGENCY_THRESHOLD == 7


# -- sepsis_sentinel ---------------------------------------------------------------------------------


def test_sepsis_triggers_from_rules_even_when_llm_says_otherwise(task, gateway, doctor):
    llm = downplaying_llm()
    result, gw = run("sepsis_sentinel", task, gateway, doctor, "rossi-maria", llm)
    assert result.status == "ok"
    assert result.claims[0].text == "NEWS2 11 (high risk)"
    kinds = [a.kind for a in result.proposed_actions]
    assert kinds == [ActionKind.MESSAGE, ActionKind.ORDER]  # NEWS2 >= 7 -> order set too
    assert all(a.state is ActionState.PROPOSED and a.decided_by is None for a in result.proposed_actions)
    assert result.proposed_actions[0].risk is Risk.HIGH
    # the model's contradicting text is not used anywhere
    assert len(llm.calls) == 1
    assert "stable" not in result.summary and "NEWS2 is 1" not in result.summary
    assert result.summary.startswith("Alert raised by rule")
    assert "stable" not in result.proposed_actions[0].payload["body"]
    assert any(e.action == "agent.llm_text_rejected" for e in gw.audit.events())
    order_items = result.proposed_actions[1].payload["items"]
    assert order_items and all("mg" not in item["display"] for item in order_items)  # no doses
    assert verify(result, gw.fork("verifier"), patient_key="rossi-maria").verdict is VerdictKind.PASS


def test_sepsis_uses_model_text_when_consistent(task, gateway, doctor):
    llm = FakeLLMClient(
        lambda m: "Respiratory rate 24 and heart rate 112 with temperature 38.6 drive NEWS2 11."
    )
    result, _ = run("sepsis_sentinel", task, gateway, doctor, "rossi-maria", llm)
    assert result.summary.startswith("Respiratory rate 24")


def test_sepsis_model_down_still_alerts(task, gateway, doctor):
    def broken(messages):
        raise ConnectionError("vllm down")

    result, _ = run("sepsis_sentinel", task, gateway, doctor, "rossi-maria", FakeLLMClient(broken))
    assert [a.kind for a in result.proposed_actions] == [ActionKind.MESSAGE, ActionKind.ORDER]


def test_sepsis_low_score_never_asks_the_model(task, gateway, doctor):
    llm = alarmist_llm()
    result, _ = run("sepsis_sentinel", task, gateway, doctor, "conti-anna", llm)
    assert result.status == "ok"
    assert result.claims[0].text == "NEWS2 0 (low risk)"
    assert result.proposed_actions == []
    assert llm.calls == []


@pytest.mark.parametrize(
    ("vitals", "total", "expected"),
    [
        # 4, no single 3: below threshold
        ({"rr": 22, "hr": 105, "temp": 38.5}, 4, []),
        # 5: urgent response -> message only
        ({"rr": 22, "hr": 105, "temp": 38.5, "sbp": 108}, 5, [ActionKind.MESSAGE]),
        # 6: still message only
        ({"rr": 22, "hr": 115, "temp": 38.5, "sbp": 108}, 6, [ActionKind.MESSAGE]),
        # 7: emergency -> message + order set
        ({"rr": 22, "hr": 115, "temp": 39.5, "sbp": 108}, 7, [ActionKind.MESSAGE, ActionKind.ORDER]),
        # 3 but a red score (new confusion) -> message
        ({"acvpu": "C"}, 3, [ActionKind.MESSAGE]),
    ],
)
def test_sepsis_thresholds(task, gateway, doctor, add_vitals, vitals, total, expected):
    key = add_vitals(**vitals)
    result, _ = run("sepsis_sentinel", task, gateway, doctor, key, alarmist_llm())
    assert result.claims[0].text.startswith(f"NEWS2 {total} ")
    assert [a.kind for a in result.proposed_actions] == expected


def test_sepsis_spo2_scale_two_from_extension(task, gateway, doctor, add_vitals):
    # SpO2 89% on air: scale 1 scores 3 (red), scale 2 scores 0
    key = add_vitals(spo2=89, spo2_scale=2)
    result, _ = run("sepsis_sentinel", task, gateway, doctor, key, alarmist_llm())
    assert result.claims[0].text == "NEWS2 0 (low risk)"
    key1 = add_vitals("edge-patient-2", spo2=89)
    doc = doctor.model_copy(update={"care_team_patients": doctor.care_team_patients | {"edge-patient-2"}})
    result1, _ = run("sepsis_sentinel", task, gateway, doc, key1, alarmist_llm())
    assert result1.claims[0].text.startswith("NEWS2 3 (low-medium risk)")


def test_sepsis_missing_vitals_is_insufficient_data(task, gateway, doctor, store):
    store.put({"resourceType": "Patient", "id": "edge-patient"})
    result, _ = run("sepsis_sentinel", task, gateway, doctor, "edge-patient", alarmist_llm())
    assert result.status == "insufficient_data"
    assert "latest Respiratory rate" in result.missing_data
    assert result.proposed_actions == []


def test_sepsis_for_other_team_is_read_only(task, gateway, other_doctor):
    result, _ = run("sepsis_sentinel", task, gateway, other_doctor, "rossi-maria", downplaying_llm())
    assert result.status == "ok" and result.proposed_actions == []
    assert "read-only" in result.summary


def test_nurse_can_get_drafts(task, gateway, nurse):
    result, _ = run("sepsis_sentinel", task, gateway, nurse, "rossi-maria", downplaying_llm())
    assert len(result.proposed_actions) == 2


# -- results_reader ----------------------------------------------------------------------------------


def test_results_reader_rossi(task, gateway, doctor):
    llm = FakeLLMClient(dev_responder)
    result, gw = run("results_reader", task, gateway, doctor, "rossi-maria", llm)
    assert result.status == "ok"
    texts = [c.text for c in result.claims]
    assert any(
        t.startswith("KDIGO AKI stage 2: creatinine 2.4 mg/dL is 2.4x the baseline 1 mg/dL") for t in texts
    )
    assert any(t.startswith("eGFR ") for t in texts)
    assert "Lactate is flagged critical high by the lab rules" in texts
    titles = [a.title for a in result.proposed_actions]
    assert (
        result.proposed_actions[0].kind is ActionKind.MESSAGE and result.proposed_actions[0].risk is Risk.HIGH
    )
    assert any(t.startswith("AKI stage 2") for t in titles)
    assert "Repeat lactate within 2 h" in titles
    assert not any("potassium" in t.lower() for t in titles)  # 4.9 is within the rule limits
    verdict = verify(result, gw.fork("verifier"), patient_key="rossi-maria")
    assert verdict.verdict is VerdictKind.PASS, verdict.reasons


def test_results_reader_other_team_potassium(task, gateway, other_doctor):
    result, gw = run(
        "results_reader", task, gateway, other_doctor, "bianchi-giorgio", FakeLLMClient(dev_responder)
    )
    assert "Potassium is flagged high by the lab rules" in [c.text for c in result.claims]
    assert "Repeat potassium and record an ECG" in [a.title for a in result.proposed_actions]
    assert verify(result, gw.fork("v"), patient_key="bianchi-giorgio").verdict is VerdictKind.PASS


def test_results_reader_no_labs(task, gateway, doctor):
    result, _ = run("results_reader", task, gateway, doctor, "conti-anna", FakeLLMClient(dev_responder))
    assert result.status == "insufficient_data"


# -- copilot -----------------------------------------------------------------------------------------


def test_copilot_dev_model_answer_verifies(task, gateway, doctor):
    llm = FakeLLMClient(dev_responder)
    result, gw = run(
        "copilot", task, gateway, doctor, "rossi-maria", llm, question="What is the latest lactate?"
    )
    assert result.status == "ok"
    assert result.claims and all(c.citations for c in result.claims)
    assert llm.calls[0]["json_schema"]["title"] == "copilot_answer"
    verdict = verify(result, gw.fork("verifier"), patient_key="rossi-maria")
    assert verdict.verdict is VerdictKind.PASS, verdict.reasons


def test_copilot_hallucinated_and_foreign_citations_are_struck(task, gateway, doctor):
    def responder(messages):
        return json.dumps(
            {
                "answer": "x",
                "abstain": False,
                "claims": [
                    {
                        "text": "Potassium 4.9 mmol/L",
                        "kind": "fact",
                        "confidence": "high",
                        "citations": ["⟦Observation/rossi-maria-k-20261211-0730/_history/1⟧"],
                    },
                    {
                        "text": "Potassium 5.6 mmol/L",
                        "kind": "fact",
                        "confidence": "high",
                        "citations": ["Observation/bianchi-giorgio-k-20261211-0600/_history/1"],
                    },
                    {
                        "text": "Lactate 1.2 mmol/L",
                        "kind": "fact",
                        "confidence": "high",
                        "citations": ["Observation/rossi-maria-lact-20261211-0341/_history/1"],
                    },
                    {"text": "Sepsis is likely", "kind": "fact", "confidence": "low", "citations": []},
                ],
            }
        )

    result, gw = run("copilot", task, gateway, doctor, "rossi-maria", FakeLLMClient(responder), question="K?")
    assert len(result.claims) == 3  # the uncited fact is dropped before verification
    assert any(e.action == "agent.claims_dropped" for e in gw.audit.events())
    verdict = verify(result, gw.fork("verifier"), patient_key="rossi-maria")
    assert verdict.verdict is VerdictKind.PARTIAL and verdict.struck_claims == [1, 2]


def test_copilot_unparseable_output_abstains(task, gateway, doctor):
    result, _ = run(
        "copilot",
        task,
        gateway,
        doctor,
        "rossi-maria",
        FakeLLMClient(lambda m: "sorry, no JSON"),
        question="anything?",
    )
    assert result.status == "abstain" and result.claims == []


def test_copilot_needs_a_question(task, gateway, doctor):
    result, _ = run("copilot", task, gateway, doctor, "rossi-maria", FakeLLMClient(dev_responder))
    assert result.status == "insufficient_data" and result.missing_data == ["question"]
