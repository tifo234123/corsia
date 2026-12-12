"""Agents run -> proposed actions in the inbox -> approve (role + PIN) or reject (reason). Never executed."""

from __future__ import annotations

import logging
import re

import pytest
from bff_testkit import BIANCHI, COLOMBO, ESPOSITO, FERRI, PINS, ROSSI, VITALE, h
from corsia_schemas import ActionKind, ProposedAction, Risk


def _has_token(text: str, secret: str) -> bool:
    """True if `secret` appears as a whole token, not inside a hex hash or UUID (which would be chance)."""
    return re.search(rf"(?<![0-9A-Za-z-]){re.escape(secret)}(?![0-9A-Za-z-])", text) is not None


def _run(client, agent, patient, user=FERRI):
    r = client.post(f"/api/agents/{agent}/run", json={"patient_key": patient}, headers=h(user))
    assert r.status_code == 200, r.text
    return r.json()


def _inject(state, kind: ActionKind, patient: str, title: str = "test action") -> ProposedAction:
    """An action as an agent would have drafted it, put straight into the approval gate."""
    action = ProposedAction(kind=kind, title=title, patient_key=patient, risk=Risk.MEDIUM, requires_pin=True)
    state.actions.add(action)
    return action


def _approve(client, action_id, user, pin, **extra):
    # evidence_viewed: the UI sends it once the approver has opened the evidence (needed for high risk)
    body = {"pin": pin, "evidence_viewed": True, **extra}
    return client.post(f"/api/actions/{action_id}/approve", json=body, headers=h(user))


def test_agent_list(client):
    names = {a["name"] for a in client.get("/api/agents", headers=h(FERRI)).json()["agents"]}
    assert {"sepsis_sentinel", "results_reader", "copilot"} <= names


@pytest.mark.parametrize("agent", ["sepsis_sentinel", "results_reader"])
def test_agent_run_puts_actions_in_inbox(client, agent):
    body = _run(client, agent, ROSSI)
    assert body["result"]["agent"] == agent
    assert body["verdict"]["verdict"] in ("pass", "partial", "fail")
    assert body["result"]["status"] in ("ok", "insufficient_data", "abstain")
    assert body["actions"], f"{agent} proposed nothing for Maria Rossi"
    inbox = client.get("/api/actions?state=proposed", headers=h(FERRI)).json()["actions"]
    ids = {a["action_id"] for a in inbox}
    for a in body["actions"]:
        assert a["action_id"] in ids
        assert a["state"] == "proposed" and a["patient_key"] == ROSSI
        assert a["proposed_by"]["agent"] == agent
    # the nurse on the same care team sees the same inbox
    nurse_ids = {a["action_id"] for a in client.get("/api/actions", headers=h(ESPOSITO)).json()["actions"]}
    assert ids <= nurse_ids


def test_inbox_state_filter_validated(client):
    assert client.get("/api/actions?state=bogus", headers=h(FERRI)).status_code == 422


def test_approve_needs_valid_pin_then_succeeds_once(client, state, audit_path, caplog):
    caplog.set_level(logging.DEBUG)
    action = _inject(state, ActionKind.ORDER, ROSSI, "Repeat lactate at 13:40")
    wrong = "0000"
    r = _approve(client, action.action_id, FERRI, wrong)
    assert r.status_code == 403 and "PIN" in r.json()["detail"]
    assert client.get("/api/actions?state=proposed", headers=h(FERRI)).json()["actions"]
    r = _approve(client, action.action_id, FERRI, PINS[FERRI])
    assert r.status_code == 200, r.text
    assert r.json()["state"] == "approved" and r.json()["decided_by"] == FERRI
    assert _approve(client, action.action_id, FERRI, PINS[FERRI]).status_code == 409
    # the PIN is never written anywhere: not the audit file, not the logs
    text = audit_path.read_text(encoding="utf-8")
    assert not _has_token(text, PINS[FERRI]) and not _has_token(text, wrong)
    assert not _has_token(caplog.text, PINS[FERRI])
    assert state.audit.verify()


def test_pin_lockout(client, state):
    action = _inject(state, ActionKind.ORDER, ROSSI)
    for _ in range(state.settings.pin_max_failures):
        assert _approve(client, action.action_id, FERRI, "9999").status_code == 403
    assert _approve(client, action.action_id, FERRI, PINS[FERRI]).status_code == 429


def test_role_rules_for_approval(client, state):
    order = _inject(state, ActionKind.ORDER, ROSSI, "Sepsis 6-hour review order set")
    message = _inject(state, ActionKind.MESSAGE, ROSSI, "Page Dr. Ferri")
    # nurse: not orders, yes messages (own care team)
    assert _approve(client, order.action_id, ESPOSITO, PINS[ESPOSITO]).status_code == 403
    assert _approve(client, message.action_id, ESPOSITO, PINS[ESPOSITO]).status_code == 200
    # pharmacist: approves nothing, even with the right PIN
    assert _approve(client, order.action_id, COLOMBO, PINS[COLOMBO]).status_code == 403
    # director: no patient-level access at all
    assert _approve(client, order.action_id, VITALE, PINS[VITALE]).status_code == 403
    proposed = client.get("/api/actions?state=proposed", headers=h(FERRI)).json()["actions"]
    assert [a["action_id"] for a in proposed] == [str(order.action_id)]  # untouched by the refusals
    assert proposed[0]["can_approve"] is True


def test_other_team_action_visible_but_not_approvable(client, state):
    action = _inject(state, ActionKind.MESSAGE, BIANCHI, "Repeat potassium at 14:00")
    inbox = client.get("/api/actions", headers=h(FERRI)).json()["actions"]
    mine = [a for a in inbox if a["action_id"] == str(action.action_id)]
    if mine:  # visible read-only on the same ward, never approvable
        assert mine[0]["can_approve"] is False and mine[0]["can_reject"] is False
    r = _approve(client, action.action_id, FERRI, PINS[FERRI])
    assert r.status_code in (403, 404)


def test_reject_needs_reason_and_is_audited(client, state):
    action = _inject(state, ActionKind.ORDER, ROSSI, "Kidney ultrasound")
    url = f"/api/actions/{action.action_id}/reject"
    assert client.post(url, json={"reason": ""}, headers=h(FERRI)).status_code == 422
    assert client.post(url, json={"reason": "already booked"}, headers=h(VITALE)).status_code == 403
    # an order is high risk: dismissing it needs the PIN as well as the reason
    assert client.post(url, json={"reason": "already booked for 11:30"}, headers=h(FERRI)).status_code == 403
    r = client.post(url, json={"reason": "already booked for 11:30", "pin": PINS[FERRI]}, headers=h(FERRI))
    assert r.status_code == 200 and r.json()["state"] == "rejected"
    assert r.json()["decision_reason"] == "already booked for 11:30"
    again = {"reason": "again", "pin": PINS[FERRI]}
    assert client.post(url, json=again, headers=h(FERRI)).status_code == 409
    assert client.get("/api/actions?state=rejected", headers=h(FERRI)).json()["actions"]
    assert any("reject" in e.action for e in state.audit.events(patient_key=ROSSI))


def test_unknown_action_404(client):
    r = _approve(client, "00000000-0000-0000-0000-000000000000", FERRI, PINS[FERRI])
    assert r.status_code == 404
