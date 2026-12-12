"""Human decision rights and fail-safe behaviour (docs/safety/human-decisions.md).

The AI may read, compute deterministic scores, draft and flag. Only a person approves, rejects, edits or
dismisses; the AI never hides or downgrades a rule-based alert; failures say "not checked", never "normal".
"""

from __future__ import annotations

import dataclasses
import json
import time
from datetime import datetime
from uuid import uuid4

import pytest
from corsia_agents import policy
from corsia_agents.agents import AGENTS
from corsia_agents.agents._base import guarded_explanation
from corsia_agents.context import build_context_pack
from corsia_agents.feedback import DisagreementStore
from corsia_agents.llm import FakeLLMClient, dev_responder
from corsia_agents.orchestrator import ActionStore, Budget, run_task
from corsia_agents.prompts import SEPSIS_EXPLAIN
from corsia_agents.safety import DEFAULT_SAFETY, SafetyConfig, decision_wording, unsafe_wording
from corsia_agents.tools import _RUNNING_AGENT
from corsia_agents.verifier import verify
from corsia_schemas import (
    REVIEW_STATUS,
    ActionKind,
    ActionState,
    AgentResult,
    AgentTask,
    Claim,
    ClaimKind,
    ProposedAction,
    Risk,
    SourceKind,
    SourceRef,
    VerdictKind,
)

K_ROSSI = "Observation/rossi-maria-k-20261211-0730/_history/1"
CREAT_ROSSI = "Observation/rossi-maria-creat-20261211-0730/_history/1"


def fhir(ref: str) -> SourceRef:
    return SourceRef(kind=SourceKind.FHIR, ref=ref)


def broken_llm() -> FakeLLMClient:
    def boom(messages):
        raise ConnectionError("vllm down")

    return FakeLLMClient(boom)


class _FakeAgent:
    """Configurable agent for orchestrator tests."""

    name = "fake"
    version = "0.0.1"
    bundle = "fake@0.0.1#test"

    def __init__(self, behaviour):
        self.behaviour = behaviour

    def run(self, task, gw, llm):
        return self.behaviour(task, gw, llm)


def _result(task, **kw) -> AgentResult:
    return AgentResult(task_id=task.task_id, agent="fake", bundle_version="x", status="ok", **kw)


def _order(patient="rossi-maria", **kw) -> ProposedAction:
    return ProposedAction(kind=ActionKind.ORDER, title="draft order", patient_key=patient, **kw)


# -- orchestrator: only gateway drafts, risk floors, slow / down model ---------------------------------


def test_actions_not_drafted_through_the_gateway_never_reach_the_queue(store, audit, doctor, task):
    agent = _FakeAgent(lambda t, gw, llm: _result(t, proposed_actions=[_order()]))
    actions = ActionStore()
    result, _ = run_task(
        task("fake", doctor),
        store=store,
        audit=audit,
        llm=broken_llm(),
        agents={"fake": agent},
        actions=actions,
    )
    assert result.proposed_actions == []
    assert actions.list(principal=doctor) == []
    assert any(
        e.action == "action.dropped" and e.detail["reason"] == "not drafted through the tool gateway"
        for e in audit.events()
    )


def test_draft_changed_after_drafting_is_dropped(store, audit, doctor, task):
    def behaviour(t, gw, llm):
        drafted = gw.draft(_order(risk=Risk.HIGH))
        return _result(t, proposed_actions=[drafted.model_copy(update={"payload": {"dose": "10 g"}})])

    actions = ActionStore()
    result, _ = run_task(
        task("fake", doctor),
        store=store,
        audit=audit,
        llm=broken_llm(),
        agents={"fake": _FakeAgent(behaviour)},
        actions=actions,
    )
    assert result.proposed_actions == [] and actions.list(principal=doctor) == []


def test_agent_cannot_lower_risk_or_remove_the_pin(store, audit, doctor, task):
    def behaviour(t, gw, llm):
        return _result(t, proposed_actions=[gw.draft(_order(risk=Risk.LOW, requires_pin=False))])

    actions = ActionStore()
    result, _ = run_task(
        task("fake", doctor),
        store=store,
        audit=audit,
        llm=broken_llm(),
        agents={"fake": _FakeAgent(behaviour)},
        actions=actions,
    )
    queued = actions.list(principal=doctor)
    assert len(queued) == 1 and queued[0].risk is Risk.HIGH and queued[0].requires_pin is True
    with pytest.raises(PermissionError, match="PIN"):
        actions.approve(
            queued[0].action_id, principal=doctor, pin_ok=False, audit=audit, evidence_viewed=True
        )


def test_slow_model_does_not_cancel_a_deterministic_alert(store, audit, doctor, task):
    def slow(messages):
        time.sleep(0.15)
        return "Respiratory rate 24 drives NEWS2 11."

    actions = ActionStore()
    result, verdict = run_task(
        task("sepsis_sentinel", doctor),
        store=store,
        audit=audit,
        llm=FakeLLMClient(slow),
        actions=actions,
        budget=Budget(wall_time_s=0.05),
    )
    assert result.status == "ok", result.summary
    assert [a.kind for a in result.proposed_actions] == [ActionKind.MESSAGE, ActionKind.ORDER]
    assert len(actions.list(principal=doctor)) == 2
    # the model call was cut off at the deadline: rule-based text, flagged as model unavailable
    assert result.model_status == "unavailable" and result.summary.startswith("Alert raised by rule")
    assert any(e.action == "agent.llm_timeout" for e in audit.events())


def test_late_run_keeps_its_result(store, audit, doctor, task):
    def late(t, gw, llm):
        time.sleep(0.08)
        return _result(t, proposed_actions=[gw.draft(_order(risk=Risk.HIGH))])

    actions = ActionStore()
    result, _ = run_task(
        task("fake", doctor),
        store=store,
        audit=audit,
        llm=broken_llm(),
        agents={"fake": _FakeAgent(late)},
        actions=actions,
        budget=Budget(wall_time_s=0.02),
    )
    assert result.status == "ok" and len(actions.list(principal=doctor)) == 1
    assert any(e.action == "agent.run.over_budget" for e in audit.events())
    assert any("time budget" in n for n in result.notices)


def test_model_down_alert_still_fires_and_says_model_unavailable(store, audit, doctor, task):
    actions = ActionStore()
    result, verdict = run_task(
        task("sepsis_sentinel", doctor), store=store, audit=audit, llm=broken_llm(), actions=actions
    )
    assert result.status == "ok" and verdict.verdict is VerdictKind.PASS
    assert result.model_status == "unavailable" and result.summary_source == "rules"
    assert result.summary.startswith("Alert raised by rule")
    assert any("unavailable" in n for n in result.notices)
    assert len(actions.list(principal=doctor)) == 2
    assert result.review_status == REVIEW_STATUS


def test_copilot_model_down_is_an_explicit_error_not_an_answer(store, audit, doctor, task):
    result, verdict = run_task(
        task("copilot", doctor, question="What is her potassium?"), store=store, audit=audit, llm=broken_llm()
    )
    assert result.status == "error" and result.model_status == "unavailable"
    assert result.claims == [] and verdict.verdict is VerdictKind.FAIL and verdict.summary_withheld


def test_run_audit_records_inputs_and_result_hash(store, audit, doctor, task):
    run_task(
        task("copilot", doctor, question="potassium?"),
        store=store,
        audit=audit,
        llm=FakeLLMClient(dev_responder),
    )
    start = next(e for e in audit.events() if e.action == "agent.run.start")
    end = next(e for e in audit.events() if e.action == "agent.run.end")
    assert start.detail["inputs"]["question"]["chars"] == len("potassium?")
    assert "potassium" not in json.dumps(start.detail)  # free text is hashed in the chain
    assert len(end.detail["result_sha256"]) == 64 and end.detail["model_status"] == "used"


def test_withheld_actions_are_audited(store, audit, doctor, task):
    def behaviour(t, gw, llm):
        drafted = gw.draft(_order(risk=Risk.HIGH))
        bad = Claim(text="Potassium 9.9 mmol/L", kind=ClaimKind.FACT, citations=[fhir(K_ROSSI)])
        return _result(t, claims=[bad], proposed_actions=[drafted])

    actions = ActionStore()
    _, verdict = run_task(
        task("fake", doctor),
        store=store,
        audit=audit,
        llm=broken_llm(),
        agents={"fake": _FakeAgent(behaviour)},
        actions=actions,
    )
    assert verdict.verdict is VerdictKind.FAIL
    assert actions.list(principal=doctor) == []
    assert any(e.action == "action.withheld" for e in audit.events())


def test_struck_rationale_is_removed_from_queued_actions(store, audit, doctor, task):
    good = Claim(text="Potassium 4.9 mmol/L", kind=ClaimKind.FACT, citations=[fhir(K_ROSSI)])
    bad = Claim(text="Creatinine 9.9 mg/dL", kind=ClaimKind.FACT, citations=[fhir(CREAT_ROSSI)])

    def behaviour(t, gw, llm):
        drafted = gw.draft(_order(risk=Risk.HIGH, rationale=[good, bad]))
        return _result(t, claims=[good, bad], proposed_actions=[drafted])

    actions = ActionStore()
    result, verdict = run_task(
        task("fake", doctor),
        store=store,
        audit=audit,
        llm=broken_llm(),
        agents={"fake": _FakeAgent(behaviour)},
        actions=actions,
    )
    assert verdict.verdict is VerdictKind.PARTIAL
    queued = actions.list(principal=doctor)[0]
    assert [c.text for c in queued.rationale] == ["Potassium 4.9 mmol/L"] and queued.rationale_struck == 1


# -- approval gate -------------------------------------------------------------------------------------


@pytest.fixture
def gate():
    return ActionStore()


def _queue(gate, kind=ActionKind.ORDER, risk=Risk.HIGH, **kw) -> ProposedAction:
    action = ProposedAction(
        kind=kind, title=f"{kind.value} draft", patient_key="rossi-maria", risk=risk, **kw
    )
    gate.add(action)
    return gate.get(action.action_id)


def test_queue_applies_risk_floor_itself(gate):
    order = _queue(gate, risk=Risk.LOW, requires_pin=False)
    assert order.risk is Risk.HIGH and order.requires_pin is True


def test_service_accounts_and_agents_never_decide(gate, doctor, audit):
    action = _queue(gate)
    svc = doctor.model_copy(update={"user_id": "svc:integration"})
    with pytest.raises(PermissionError, match="service accounts"):
        gate.approve(action.action_id, principal=svc, pin_ok=True, audit=audit, evidence_viewed=True)
    with pytest.raises(PermissionError, match="service accounts"):
        gate.reject(action.action_id, principal=svc, reason="no", audit=audit, pin_ok=True)
    token = _RUNNING_AGENT.set("sneaky@1")
    try:
        with pytest.raises(PermissionError, match="agents cannot"):
            gate.approve(action.action_id, principal=doctor, pin_ok=True, audit=audit, evidence_viewed=True)
    finally:
        _RUNNING_AGENT.reset(token)
    assert gate.get(action.action_id).state is ActionState.PROPOSED
    assert not policy.can_approve(svc, action) and not policy.can_reject(svc, action)


def test_high_risk_approval_needs_evidence_review(gate, doctor, audit):
    action = _queue(gate)
    with pytest.raises(PermissionError, match="evidence"):
        gate.approve(action.action_id, principal=doctor, pin_ok=True, audit=audit)
    decided = gate.approve(action.action_id, principal=doctor, pin_ok=True, audit=audit, evidence_viewed=True)
    assert decided.state is ActionState.APPROVED and decided.decided_by == "dr.ferri"
    with pytest.raises(PermissionError, match="already approved"):  # no re-approval
        gate.approve(action.action_id, principal=doctor, pin_ok=True, audit=audit, evidence_viewed=True)


def test_approver_can_edit_the_draft_and_the_edit_is_recorded(gate, doctor, audit):
    action = _queue(gate, payload={"items": ["lactate"], "priority": "routine"})
    decided = gate.approve(
        action.action_id,
        principal=doctor,
        pin_ok=True,
        audit=audit,
        evidence_viewed=True,
        edited_payload={"items": ["lactate", "blood cultures"], "priority": "urgent"},
        note="added cultures",
    )
    assert decided.payload["priority"] == "urgent"
    assert decided.original_payload == {"items": ["lactate"], "priority": "routine"}
    assert decided.edited_by == "dr.ferri" and decided.decision_reason == "added cultures"
    event = next(e for e in audit.events() if e.action == "action.approved")
    assert event.detail["edited"] is True
    assert event.detail["edit"]["changed"]["priority"] == {"from": "routine", "to": "urgent"}
    assert audit.verify()


def test_editing_can_be_switched_off(doctor, audit):
    gate = ActionStore(dataclasses.replace(DEFAULT_SAFETY, allow_edit_before_approve=False))
    action = _queue(gate, payload={"a": 1})
    with pytest.raises(PermissionError, match="editing"):
        gate.approve(
            action.action_id,
            principal=doctor,
            pin_ok=True,
            audit=audit,
            evidence_viewed=True,
            edited_payload={"a": 2},
        )


def test_rejection_needs_a_reason_and_high_risk_needs_the_pin(gate, doctor, audit):
    action = _queue(gate)
    with pytest.raises(ValueError, match="reason"):
        gate.reject(action.action_id, principal=doctor, reason="  ", audit=audit, pin_ok=True)
    with pytest.raises(PermissionError, match="PIN"):
        gate.reject(action.action_id, principal=doctor, reason="not indicated", audit=audit)
    decided = gate.reject(
        action.action_id, principal=doctor, reason="not indicated", audit=audit, pin_ok=True
    )
    assert decided.state is ActionState.REJECTED and decided.decision_reason == "not indicated"
    low = _queue(gate, kind=ActionKind.TASK, risk=Risk.LOW)
    assert gate.reject(low.action_id, principal=doctor, reason="done already", audit=audit).state is (
        ActionState.REJECTED
    )


def test_batch_approval_only_for_low_risk_and_all_or_nothing(gate, doctor, audit):
    t1 = _queue(gate, kind=ActionKind.TASK, risk=Risk.LOW)
    t2 = _queue(gate, kind=ActionKind.TASK, risk=Risk.LOW)
    order = _queue(gate)
    with pytest.raises(PermissionError, match="one at a time"):
        gate.approve_batch([t1.action_id, order.action_id], principal=doctor, pin_ok=True, audit=audit)
    assert all(gate.get(a.action_id).state is ActionState.PROPOSED for a in (t1, t2, order))
    with pytest.raises(PermissionError, match="PIN"):
        gate.approve_batch([t1.action_id, t2.action_id], principal=doctor, pin_ok=False, audit=audit)
    decided = gate.approve_batch([t1.action_id, t2.action_id], principal=doctor, pin_ok=True, audit=audit)
    assert {d.state for d in decided} == {ActionState.APPROVED}
    batch_ids = {e.detail["batch_id"] for e in audit.events() if e.action == "action.approved"}
    assert len(batch_ids) == 1 and None not in batch_ids


def test_batch_approval_can_be_switched_off(doctor, audit):
    gate = ActionStore(dataclasses.replace(DEFAULT_SAFETY, batch_approve_max_risk=None))
    t1 = _queue(gate, kind=ActionKind.TASK, risk=Risk.LOW)
    with pytest.raises(PermissionError):
        gate.approve_batch([t1.action_id], principal=doctor, pin_ok=True, audit=audit)


def test_effective_risk_policy():
    msg = ProposedAction(
        kind=ActionKind.MESSAGE, title="m", patient_key="p", risk=Risk.LOW, requires_pin=False
    )
    assert policy.effective_risk(msg) is Risk.MEDIUM
    assert policy.requires_step_up(msg)  # default: every approval needs a PIN
    relaxed = SafetyConfig(pin_from_risk=Risk.HIGH)
    assert not policy.requires_step_up(msg, relaxed)
    assert policy.requires_step_up(msg.model_copy(update={"requires_pin": True}), relaxed)
    assert policy.requires_evidence_ack(_order(risk=Risk.LOW))
    assert not policy.may_batch_approve(msg) and policy.may_batch_approve(
        ProposedAction(kind=ActionKind.TASK, title="t", patient_key="p", risk=Risk.LOW)
    )


# -- verifier: uncited, unsupported, unsafe wording, summaries ----------------------------------------


def _res(*claims: Claim, summary: str = "", source: str = "rules") -> AgentResult:
    return AgentResult(
        task_id=uuid4(),
        agent="t",
        bundle_version="t@0",
        status="ok",
        claims=list(claims),
        summary=summary,
        summary_source=source,
    )


@pytest.fixture
def vgw(gateway):
    return gateway(pinned_patient="rossi-maria")


def test_uncited_interpretation_is_struck(vgw):
    v = verify(_res(Claim(text="Renal function is worsening", kind=ClaimKind.INTERPRETATION)), vgw)
    assert v.verdict is VerdictKind.FAIL and "cites no source" in v.reasons[0]
    relaxed = vgw.fork("v")
    relaxed.safety = SafetyConfig(require_citations_for_all_claims=False)
    assert verify(
        _res(Claim(text="Renal function is worsening", kind=ClaimKind.INTERPRETATION)), relaxed
    ).verdict is (VerdictKind.PASS)


@pytest.mark.parametrize(
    ("text", "kind", "why"),
    [
        ("Potassium 6.1 suggests hyperkalaemia", ClaimKind.INTERPRETATION, "number 6.1"),
        ("I have ordered a repeat potassium", ClaimKind.RECOMMENDATION, "action was taken"),
        ("Repeat potassium has been ordered", ClaimKind.RECOMMENDATION, "action was taken"),
        ("She is diagnosed with acute kidney injury", ClaimKind.INTERPRETATION, "diagnosis"),
        ("This confirms the diagnosis", ClaimKind.INTERPRETATION, "diagnosis"),
        ("Give furosemide 40 mg IV", ClaimKind.RECOMMENDATION, "dose advice"),
    ],
)
def test_unsupported_or_unsafe_claims_are_struck(vgw, text, kind, why):
    v = verify(_res(Claim(text=text, kind=kind, citations=[fhir(K_ROSSI)])), vgw)
    assert v.struck_claims == [0], v.reasons
    assert why in v.reasons[0]


def test_model_summary_with_unsupported_number_is_withheld(vgw):
    k = Claim(text="Potassium 4.9 mmol/L", kind=ClaimKind.FACT, citations=[fhir(K_ROSSI)])
    ok = verify(_res(k, summary="Potassium is 4.9 mmol/L.", source="model"), vgw)
    assert ok.verdict is VerdictKind.PASS and not ok.summary_withheld
    bad = verify(_res(k, summary="Potassium is 6.3 mmol/L.", source="model"), vgw)
    assert bad.verdict is VerdictKind.PASS and bad.summary_withheld
    # rule-written summaries are templates over verified values and thresholds; not model text
    assert not verify(_res(k, summary="Threshold 5 reached.", source="rules"), vgw).summary_withheld


def test_model_summary_is_withheld_when_any_claim_is_struck(vgw):
    k = Claim(text="Potassium 4.9 mmol/L", kind=ClaimKind.FACT, citations=[fhir(K_ROSSI)])
    wrong = Claim(text="Creatinine 9.9 mg/dL", kind=ClaimKind.FACT, citations=[fhir(CREAT_ROSSI)])
    v = verify(_res(k, wrong, summary="Potassium is fine.", source="model"), vgw)
    assert v.verdict is VerdictKind.PARTIAL and v.summary_withheld


def test_model_summary_implying_an_action_is_withheld(vgw):
    k = Claim(text="Potassium 4.9 mmol/L", kind=ClaimKind.FACT, citations=[fhir(K_ROSSI)])
    v = verify(_res(k, summary="I have paged the doctor about potassium.", source="model"), vgw)
    assert v.summary_withheld and "implies an action" in v.reasons[-1]


def test_guarded_explanation_rejects_decision_wording(gateway):
    gw = gateway(pinned_patient="rossi-maria")
    llm = FakeLLMClient(lambda m: "The outreach team has been paged and blood cultures were sent.")
    text, _, used = guarded_explanation(
        gw, llm, SEPSIS_EXPLAIN, [], "fallback text", rule_fired=True, rule="r"
    )
    assert text == "fallback text" and used is False
    assert any(e.action == "agent.llm_text_rejected" for e in gw.audit.events())


@pytest.mark.parametrize(
    "text",
    [
        "Lactate rose from 1.4 to 4.1; repeat within 2 h is due.",
        "Given the rising lactate, review is due.",
        "Ceftriaxone 2 g is on the chart.",
    ],
)
def test_neutral_explanations_are_not_flagged(text):
    assert decision_wording(text) is None
    assert unsafe_wording(text, allow_doses=True) is None


# -- sentinel: never reassure from old or mixed data; SpO2 scale 2 -------------------------------------


def _run_agent(name, task_obj, gateway, principal, patient, llm):
    gw = gateway(principal, agent=f"{name}@test", pinned_patient=patient)
    return AGENTS[name].run(task_obj, gw, llm), gw


def test_old_vitals_are_not_reported_as_reassurance(task, gateway, doctor):
    t = task("sepsis_sentinel", doctor, "conti-anna").model_copy(
        update={"as_of": datetime.fromisoformat("2026-12-12T09:00:00+01:00")}
    )
    result, _ = _run_agent("sepsis_sentinel", t, gateway, doctor, "conti-anna", FakeLLMClient(dev_responder))
    assert result.status == "insufficient_data"
    assert "not a current assessment" in result.summary and "No escalation" not in result.summary
    assert any("current, complete set" in m for m in result.missing_data)


def test_old_vitals_still_raise_the_alert(task, gateway, doctor):
    t = task("sepsis_sentinel", doctor).model_copy(
        update={"as_of": datetime.fromisoformat("2026-12-13T09:00:00+01:00")}
    )
    result, _ = _run_agent("sepsis_sentinel", t, gateway, doctor, "rossi-maria", broken_llm())
    assert result.status == "ok"
    assert [a.kind for a in result.proposed_actions] == [ActionKind.MESSAGE, ActionKind.ORDER]
    assert any(m.startswith("Alert raised although") for m in result.missing_data)


def test_mixed_time_readings_are_not_reassurance(task, gateway, doctor, add_vitals, store):
    key = add_vitals()
    store.put(
        {
            "resourceType": "Observation",
            "id": f"{key}-temp",
            "status": "final",
            "code": {"coding": [{"system": "http://loinc.org", "code": "8310-5"}]},
            "subject": {"reference": f"Patient/{key}"},
            "effectiveDateTime": "2026-12-11T02:00:00+01:00",
            "valueQuantity": {"value": 37.0, "unit": "Cel"},
        }
    )
    result, _ = _run_agent(
        "sepsis_sentinel", task("sepsis_sentinel", doctor, key), gateway, doctor, key, broken_llm()
    )
    assert result.status == "insufficient_data" and "6 h apart" in result.summary


def test_current_low_score_says_what_it_is_based_on(task, gateway, doctor):
    result, _ = _run_agent(
        "sepsis_sentinel",
        task("sepsis_sentinel", doctor, "conti-anna"),
        gateway,
        doctor,
        "conti-anna",
        broken_llm(),
    )
    assert result.status == "ok" and "from observations at 2026-12-11 07:00 UTC" in result.summary


def test_spo2_scale_override_from_request_is_ignored_by_default(task, gateway, doctor, add_vitals):
    key = add_vitals(spo2=89)  # scale 1: SpO2 89% on air scores 3 (red score)
    t = task("sepsis_sentinel", doctor, key, spo2_scale=2)
    result, gw = _run_agent("sepsis_sentinel", t, gateway, doctor, key, broken_llm())
    assert result.claims[0].text.startswith("NEWS2 3 (low-medium risk)")
    assert [a.kind for a in result.proposed_actions] == [ActionKind.MESSAGE]
    assert any("was ignored" in m for m in result.missing_data)


def test_spo2_scale_override_when_allowed_is_stated(task, gateway, doctor, add_vitals):
    key = add_vitals(spo2=89)
    gw = gateway(doctor, agent="s@test", pinned_patient=key)
    gw.safety = SafetyConfig(allow_request_spo2_scale_override=True)
    result = AGENTS["sepsis_sentinel"].run(
        task("sepsis_sentinel", doctor, key, spo2_scale=2), gw, broken_llm()
    )
    assert result.claims[0].text == "NEWS2 0 (low risk)"
    assert any("requested for this run by user:dr.ferri" in m for m in result.missing_data)


# -- results reader, context ---------------------------------------------------------------------------


def test_results_reader_never_says_no_aki_without_creatinine(task, gateway, doctor, store):
    store.put({"resourceType": "Patient", "id": "edge-patient", "gender": "male", "birthDate": "1960-01-01"})
    store.put(
        {
            "resourceType": "Observation",
            "id": "edge-crp",
            "status": "final",
            "category": [{"coding": [{"code": "laboratory"}]}],
            "code": {"coding": [{"system": "http://loinc.org", "code": "1988-5"}]},
            "subject": {"reference": "Patient/edge-patient"},
            "effectiveDateTime": "2026-12-11T07:00:00+01:00",
            "valueQuantity": {"value": 4.0, "unit": "mg/L"},
        }
    )
    result, _ = _run_agent(
        "results_reader",
        task("results_reader", doctor, "edge-patient"),
        gateway,
        doctor,
        "edge-patient",
        broken_llm(),
    )
    assert result.status == "ok"
    assert "No AKI" not in result.summary and "AKI could not be assessed" in result.summary
    assert any("creatinine" in m for m in result.missing_data)


def test_context_says_when_labs_were_left_out(gateway):
    gw = gateway(pinned_patient="rossi-maria")
    pack = build_context_pack(gw, "rossi-maria", "test", max_lab_codes=1)
    assert any(ln.section == "GAPS" and "not included" in ln.text for ln in pack.lines)


# -- disagreement --------------------------------------------------------------------------------------


def test_disagreement_is_recorded_and_audited(doctor, pharmacist, director, audit):
    store = DisagreementStore()
    item = store.record(
        principal=pharmacist,
        patient_key="rossi-maria",
        target="claim",
        ai_text="Potassium 4.9 mmol/L",
        reason="sample was haemolysed",
        audit=audit,
        claim_index=0,
    )
    assert store.for_patient("rossi-maria") == [item] and item.role.value == "pharmacist"
    event = audit.events()[-1]
    assert event.action == "ai.disagreement.recorded" and event.detail["reason"] == "sample was haemolysed"
    with pytest.raises(ValueError):
        store.record(
            principal=doctor,
            patient_key="rossi-maria",
            target="summary",
            ai_text="x",
            reason=" ",
            audit=audit,
        )
    with pytest.raises(PermissionError):
        store.record(
            principal=director,
            patient_key="rossi-maria",
            target="summary",
            ai_text="x",
            reason="r",
            audit=audit,
        )
    token = _RUNNING_AGENT.set("agent@1")
    try:
        with pytest.raises(PermissionError):
            store.record(
                principal=doctor,
                patient_key="rossi-maria",
                target="summary",
                ai_text="x",
                reason="r",
                audit=audit,
            )
    finally:
        _RUNNING_AGENT.reset(token)


def test_every_result_is_a_draft_for_review():
    t = AgentTask(
        agent="x", intent="x", principal={"user_id": "u", "display_name": "u", "role": "doctor", "ward": "w"}
    )
    r = AgentResult(task_id=t.task_id, agent="x", bundle_version="x", status="ok")
    assert r.review_status == "ai_draft_needs_human_review" and r.model_status == "not_used"


def test_withheld_model_text_does_not_reach_a_message_body(store, audit, doctor, task):
    k = Claim(text="Potassium 4.9 mmol/L", kind=ClaimKind.FACT, citations=[fhir(K_ROSSI)])
    wrong = Claim(text="Creatinine 9.9 mg/dL", kind=ClaimKind.FACT, citations=[fhir(CREAT_ROSSI)])
    text = "Potassium 4.9 and creatinine 9.9 need review."

    def behaviour(t, gw, llm):
        msg = ProposedAction(
            kind=ActionKind.MESSAGE, title="Review", patient_key="rossi-maria", payload={"body": text}
        )
        return _result(
            t, claims=[k, wrong], summary=text, summary_source="model", proposed_actions=[gw.draft(msg)]
        )

    actions = ActionStore()
    result, verdict = run_task(
        task("fake", doctor),
        store=store,
        audit=audit,
        llm=broken_llm(),
        agents={"fake": _FakeAgent(behaviour)},
        actions=actions,
    )
    assert verdict.summary_withheld
    queued = actions.list(principal=doctor)[0]
    assert queued.payload["ai_text_withheld"] is True and "9.9" not in queued.payload["body"]
