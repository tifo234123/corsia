"""Human decision rights over HTTP (docs/safety/human-decisions.md): every AI output is a labelled draft,
people approve / edit / reject / disagree, high-risk drafts are reviewed one at a time, the AI being
down or switched off is explicit, and the rule-based NEWS2 alert never depends on the model."""

from __future__ import annotations

import dataclasses
from datetime import datetime
from pathlib import Path

import pytest
from bff_testkit import COLOMBO, DATA_DIR, ESPOSITO, FERRI, PINS, ROSSI, VITALE, h, raw_resources
from corsia_agents.llm import FakeLLMClient
from corsia_agents.store import InMemoryFhirStore
from corsia_schemas import ActionKind, ProposedAction, Risk
from fastapi.testclient import TestClient

DEMO_NOW = datetime.fromisoformat("2026-12-11T10:00:00+01:00")


@pytest.fixture
def make_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    for var in ("CORSIA_LLM_BASE_URL", "CORSIA_LLM_MODEL"):
        monkeypatch.delenv(var, raising=False)
    from corsia_bff.app import create_app
    from corsia_bff.settings import Settings

    clients: list[TestClient] = []

    def make(*, llm=None, store=None, **overrides) -> TestClient:
        settings = Settings(
            env="test",
            data_dir=DATA_DIR,
            audit_path=tmp_path / f"audit{len(clients)}.jsonl",
            dev_pins=dict(PINS),
            sse_heartbeat_seconds=0.5,
            **overrides,
        )
        c = TestClient(create_app(settings, llm=llm, store=store))
        c.__enter__()
        clients.append(c)
        return c

    yield make
    for c in clients:
        c.__exit__(None, None, None)


def _inject(state, kind=ActionKind.TASK, risk=Risk.LOW, payload=None) -> ProposedAction:
    action = ProposedAction(
        kind=kind, title=f"{kind.value} draft", patient_key=ROSSI, risk=risk, payload=payload or {}
    )
    state.actions.add(action)
    return action


def _broken_llm() -> FakeLLMClient:
    def boom(messages):
        raise ConnectionError("vllm down")

    return FakeLLMClient(boom)


# -- every AI output is a labelled draft ---------------------------------------------------------------


def test_run_output_is_labelled_as_a_draft_with_provenance(client):
    body = client.post(
        f"/api/patients/{ROSSI}/copilot", json={"question": "What is her potassium?"}, headers=h(FERRI)
    ).json()
    result = body["result"]
    assert result["review_status"] == "ai_draft_needs_human_review"
    assert "clinician decides" in result["ai_notice"]
    assert result["bundle_version"].startswith("copilot@")
    assert result["model_status"] in ("used", "output_rejected")
    assert result["ai_status"] in ("ok", "abstained", "unverified")
    assert all("claim_index" in c and "confidence" in c for c in result["claims"])
    assert body["prior_disagreements"] == []


def test_actions_carry_review_state_and_rules(client, state):
    order = _inject(state, ActionKind.ORDER, Risk.MEDIUM)
    view = next(
        a
        for a in client.get("/api/actions", headers=h(FERRI)).json()["actions"]
        if a["action_id"] == str(order.action_id)
    )
    assert view["ai_drafted"] is True and view["review_status"] == "awaiting_human_decision"
    assert view["risk"] == "high"  # orders never sit below high risk, whatever the agent said
    assert view["requires_evidence_review"] and view["reject_requires_pin"] and not view["batch_approvable"]
    assert any(e.action == "read.actions" for e in state.audit.events())


# -- AI unavailable / switched off ---------------------------------------------------------------------


def test_model_down_copilot_says_unavailable_not_normal(make_client):
    c = make_client(llm=_broken_llm())
    body = c.post(f"/api/patients/{ROSSI}/copilot", json={"question": "potassium?"}, headers=h(FERRI)).json()
    assert body["result"]["ai_status"] == "unavailable"
    assert "unavailable" in body["result"]["summary"] and body["result"]["claims"] == []


def test_model_down_sentinel_still_drafts_the_alert(make_client):
    c = make_client(llm=_broken_llm())
    body = c.post("/api/agents/sepsis_sentinel/run", json={"patient_key": ROSSI}, headers=h(FERRI)).json()
    assert body["result"]["model_status"] == "unavailable"
    assert body["actions"] and body["actions"][0]["kind"] == "message"
    assert any("unavailable" in n for n in body["result"]["notices"])


def test_kill_switch_is_explicit_and_scores_keep_working(make_client):
    c = make_client(disabled_agents=frozenset({"copilot", "sepsis_sentinel"}), clinical_now=DEMO_NOW)
    r = c.post(f"/api/patients/{ROSSI}/copilot", json={"question": "potassium?"}, headers=h(FERRI))
    assert r.status_code == 503 and r.json()["detail"]["ai_status"] == "disabled"
    r = c.post("/api/agents/sepsis_sentinel/run", json={"patient_key": ROSSI}, headers=h(FERRI))
    assert r.status_code == 503
    assert any(e.action == "agent.run.disabled" for e in c.app.state.corsia.audit.events())
    news2 = c.get(f"/api/patients/{ROSSI}", headers=h(FERRI)).json()["news2"]
    assert news2["alert"]["fired"] is True and news2["alert"]["by"].startswith("NEWS2 rules")
    assert news2["alert"]["dismissable_by_ai"] is False


def test_news2_status_is_explicit_about_age(make_client):
    demo = make_client(clinical_now=DEMO_NOW)
    news2 = demo.get(f"/api/patients/{ROSSI}", headers=h(FERRI)).json()["news2"]
    assert news2["status"] == "current" and news2["age_hours"] >= 0
    later = make_client(clinical_now=datetime.fromisoformat("2026-12-13T10:00:00+01:00"))
    news2 = later.get(f"/api/patients/{ROSSI}", headers=h(FERRI)).json()["news2"]
    assert news2["status"] == "stale" and news2["alert"]["fired"] is True  # an old alert still shows


def test_clinical_clock_is_refused_in_production(make_client):
    from corsia_bff.app import create_app
    from corsia_bff.settings import Settings

    with pytest.raises(RuntimeError, match="CLINICAL_NOW"):
        create_app(Settings(env="production", auth_mode="dev", data_dir=DATA_DIR, clinical_now=DEMO_NOW))


# -- run inputs --------------------------------------------------------------------------------------


def test_run_inputs_are_whitelisted(client):
    r = client.post(
        "/api/agents/sepsis_sentinel/run",
        json={"patient_key": ROSSI, "inputs": {"spo2_scale": 2}},
        headers=h(FERRI),
    )
    assert r.status_code == 422 and "recorded on the patient's SpO2 observation" in r.json()["detail"]
    r = client.post(
        "/api/agents/results_reader/run",
        json={"patient_key": ROSSI, "inputs": {"as_of": "2030"}},
        headers=h(FERRI),
    )
    assert r.status_code == 422


# -- approve: evidence, edit, batch; reject -------------------------------------------------------------


def test_high_risk_approval_needs_the_evidence_opened(client, state):
    order = _inject(state, ActionKind.ORDER, Risk.HIGH)
    url = f"/api/actions/{order.action_id}/approve"
    assert client.post(url, json={"pin": PINS[FERRI]}, headers=h(FERRI)).status_code == 422
    r = client.post(url, json={"pin": PINS[FERRI], "evidence_viewed": True}, headers=h(FERRI))
    assert r.status_code == 200 and r.json()["state"] == "approved"


def test_approver_edits_are_kept_and_audited(client, state):
    order = _inject(state, ActionKind.ORDER, Risk.HIGH, payload={"items": ["lactate"]})
    r = client.post(
        f"/api/actions/{order.action_id}/approve",
        json={
            "pin": PINS[FERRI],
            "evidence_viewed": True,
            "edited_payload": {"items": ["lactate", "blood cultures"]},
            "note": "added cultures",
        },
        headers=h(FERRI),
    )
    body = r.json()
    assert r.status_code == 200 and body["payload"]["items"] == ["lactate", "blood cultures"]
    assert body["original_payload"] == {"items": ["lactate"]} and body["edited_by"] == FERRI
    event = next(e for e in state.audit.events(patient_key=ROSSI) if e.action == "action.approved")
    assert event.detail["edited"] is True and "items" in event.detail["edit"]["changed"]


def test_batch_approval_refuses_high_risk_and_changes_nothing(client, state):
    t1, t2 = _inject(state), _inject(state)
    order = _inject(state, ActionKind.ORDER, Risk.HIGH)
    r = client.post(
        "/api/actions/approve-batch",
        json={"action_ids": [str(t1.action_id), str(order.action_id)], "pin": PINS[FERRI]},
        headers=h(FERRI),
    )
    assert r.status_code == 422 and r.json()["detail"]["action_ids"] == [str(order.action_id)]
    assert {a["state"] for a in client.get("/api/actions", headers=h(FERRI)).json()["actions"]} == {
        "proposed"
    }
    r = client.post(
        "/api/actions/approve-batch",
        json={"action_ids": [str(t1.action_id), str(t2.action_id)], "pin": "0000"},
        headers=h(FERRI),
    )
    assert r.status_code == 403
    r = client.post(
        "/api/actions/approve-batch",
        json={"action_ids": [str(t1.action_id), str(t2.action_id)], "pin": PINS[FERRI]},
        headers=h(FERRI),
    )
    assert r.status_code == 200 and {a["state"] for a in r.json()["actions"]} == {"approved"}


def test_low_risk_rejection_needs_only_a_reason(client, state):
    task = _inject(state)
    r = client.post(
        f"/api/actions/{task.action_id}/reject", json={"reason": "done already"}, headers=h(ESPOSITO)
    )
    assert r.status_code == 200 and r.json()["decision_reason"] == "done already"


# -- disagreement --------------------------------------------------------------------------------------


def test_disagreement_is_recorded_audited_and_shown_to_the_next_reader(client, state):
    first = client.post(
        f"/api/patients/{ROSSI}/copilot", json={"question": "What is her potassium?"}, headers=h(FERRI)
    ).json()
    task_id = first["result"]["task_id"]
    claims = first["result"]["claims"]
    target = {"target": "claim", "claim_index": claims[0]["claim_index"]} if claims else {"target": "summary"}
    # the ward pharmacist reads Rossi read-only and may still disagree
    r = client.post(
        f"/api/runs/{task_id}/disagree",
        json={**target, "reason": "value predates the transfusion"},
        headers=h(COLOMBO),
    )
    assert r.status_code == 200, r.text
    assert r.json()["user_id"] == COLOMBO and r.json()["role"] == "pharmacist"
    assert any(e.action == "ai.disagreement.recorded" for e in state.audit.events(patient_key=ROSSI))
    second = client.post(
        f"/api/patients/{ROSSI}/copilot", json={"question": "potassium?"}, headers=h(ESPOSITO)
    ).json()
    assert [d["reason"] for d in second["prior_disagreements"]] == ["value predates the transfusion"]
    listed = client.get(f"/api/patients/{ROSSI}/disagreements", headers=h(ESPOSITO)).json()["disagreements"]
    assert len(listed) == 1
    assert client.get(f"/api/patients/{ROSSI}/disagreements", headers=h(VITALE)).status_code == 403
    r = client.post(
        f"/api/runs/{task_id}/disagree", json={"target": "summary", "reason": "x"}, headers=h(VITALE)
    )
    assert r.status_code == 403
    r = client.post(
        f"/api/runs/{task_id}/disagree",
        json={"target": "claim", "claim_index": 999, "reason": "x"},
        headers=h(FERRI),
    )
    assert r.status_code == 422


def test_disagreement_with_an_action_shows_in_the_inbox(client, state):
    action = _inject(state, ActionKind.MESSAGE, Risk.MEDIUM)
    r = client.post(
        f"/api/actions/{action.action_id}/disagree", json={"reason": "wrong recipient"}, headers=h(ESPOSITO)
    )
    assert r.status_code == 200
    view = next(
        a
        for a in client.get("/api/actions", headers=h(FERRI)).json()["actions"]
        if a["action_id"] == str(action.action_id)
    )
    assert view["state"] == "proposed"  # disagreeing decides nothing
    assert [d["reason"] for d in view["disagreements"]] == ["wrong recipient"]


# -- policy fails closed -------------------------------------------------------------------------------


def test_patient_without_a_bed_is_care_team_only(make_client):
    resources = raw_resources() + [
        {"resourceType": "Patient", "id": "nobed-patient", "gender": "male", "birthDate": "1950-01-01"}
    ]
    c = make_client(store=InMemoryFhirStore(resources))
    assert c.get("/api/patients/nobed-patient", headers=h(COLOMBO)).status_code == 403
    assert c.get("/api/patients/nobed-patient", headers=h(FERRI)).status_code == 403
    opened = make_client(store=InMemoryFhirStore(resources), unresolved_ward_read=True)
    assert opened.get("/api/patients/nobed-patient", headers=h(COLOMBO)).status_code == 200


def test_safety_settings_from_env(monkeypatch):
    from corsia_bff.settings import Settings

    monkeypatch.setenv("CORSIA_SAFETY_BATCH_APPROVE_MAX_RISK", "none")
    monkeypatch.setenv("CORSIA_SAFETY_MAX_VITALS_AGE_HOURS", "6")
    monkeypatch.setenv("CORSIA_SAFETY_ALLOW_REQUEST_SPO2_SCALE_OVERRIDE", "true")
    monkeypatch.setenv("CORSIA_DISABLED_AGENTS", "copilot")
    s = Settings.from_env()
    assert s.safety.batch_approve_max_risk is None and s.safety.max_vitals_age_hours == 6.0
    assert s.safety.allow_request_spo2_scale_override is True
    assert not s.agent_enabled("copilot") and s.agent_enabled("results_reader")
    assert dataclasses.replace(s, disabled_agents=frozenset({"*"})).agent_enabled("results_reader") is False
