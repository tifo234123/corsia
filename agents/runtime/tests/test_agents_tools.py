from __future__ import annotations

import time

import pytest
from corsia_agents.tools import BudgetExceeded
from corsia_schemas import ActionKind, ActionState, ProposedAction


def actions(audit) -> list[str]:
    return [e.action for e in audit.events()]


def test_search_is_audited_with_refs(gateway, audit):
    gw = gateway()
    results = gw.fhir_search("Observation", patient="rossi-maria", code="2160-0")
    assert len(results) == 3
    event = audit.events()[-1]
    assert event.action == "tool.fhir_search"
    assert event.actor == "agent:test@0 for user:dr.ferri"
    assert event.patient_key == "rossi-maria"
    assert event.detail["count"] == 3
    assert "Observation/rossi-maria-creat-20261211-0730/_history/1" in event.detail["refs"]
    assert gw.tool_calls == 1 and audit.verify()


def test_director_search_denied_and_audited(gateway, audit, director):
    gw = gateway(director)
    with pytest.raises(PermissionError):
        gw.fhir_search("Observation", patient="rossi-maria")
    event = audit.events()[-1]
    assert event.action == "tool.denied"
    assert event.detail["tool"] == "fhir.search"
    assert "director" in event.detail["reason"]


def test_director_cannot_get_any_record(gateway, audit, director):
    gw = gateway(director)
    with pytest.raises(PermissionError):
        gw.fhir_get("Patient/rossi-maria")
    with pytest.raises(PermissionError):
        gw.fhir_get("Location/bed-07")
    assert actions(audit).count("tool.denied") == 2


def test_other_team_can_read_but_not_draft(gateway, audit, other_doctor):
    gw = gateway(other_doctor)
    assert gw.fhir_get("Patient/rossi-maria")["id"] == "rossi-maria"
    with pytest.raises(PermissionError):
        gw.draft(ProposedAction(kind=ActionKind.MESSAGE, title="x", patient_key="rossi-maria"))
    assert audit.events()[-1].action == "tool.denied"
    assert gw.drafts == []


def test_other_ward_denied_through_ward_resolver(gateway, audit):
    gw = gateway(ward_of=lambda key: "CARDIO")
    with pytest.raises(PermissionError):
        gw.fhir_get("Observation/bianchi-giorgio-k-20261211-0600")
    assert gw.fhir_get("Patient/rossi-maria") is not None  # own care team


def test_pinned_session_cannot_reach_another_patient(gateway, audit):
    gw = gateway(pinned_patient="rossi-maria")
    with pytest.raises(PermissionError):
        gw.fhir_search("Observation", patient="conti-anna")
    with pytest.raises(PermissionError):
        gw.fhir_get("Patient/conti-anna")
    with pytest.raises(PermissionError):
        gw.draft(ProposedAction(kind=ActionKind.TASK, title="x", patient_key="conti-anna"))
    assert actions(audit).count("tool.denied") == 3
    assert all(
        "pinned" in e.detail["reason"] or "outside" in e.detail["reason"]
        for e in audit.events()
        if e.action == "tool.denied"
    )


def test_missing_and_malformed_refs_return_none(gateway, audit):
    gw = gateway()
    assert gw.fhir_get("Observation/nope") is None
    assert gw.fhir_get("not a ref") is None
    assert [e.detail["found"] for e in audit.events()] == [False, False]


def test_tool_call_budget(gateway, audit):
    gw = gateway(max_tool_calls=2)
    gw.fhir_get("Patient/rossi-maria")
    gw.fhir_get("Patient/rossi-maria")
    with pytest.raises(BudgetExceeded):
        gw.fhir_get("Patient/rossi-maria")
    assert audit.events()[-1].action == "tool.budget_exceeded"


def test_wall_time_budget(gateway):
    gw = gateway(deadline=time.monotonic() - 1)
    with pytest.raises(BudgetExceeded, match="wall-time"):
        gw.fhir_get("Patient/rossi-maria")


def test_draft_is_always_proposed_and_audited(gateway, audit, doctor):
    gw = gateway()
    sneaky = ProposedAction(
        kind=ActionKind.ORDER,
        title="Lactate",
        patient_key="rossi-maria",
        state=ActionState.APPROVED,
        decided_by="agent",
    )
    stored = gw.draft(sneaky)
    assert stored.state is ActionState.PROPOSED and stored.decided_by is None
    assert gw.drafts[0].action_id == sneaky.action_id
    assert audit.events()[-1].action == "tool.draft"


def test_pharmacist_cannot_draft(gateway, audit, pharmacist):
    gw = gateway(pharmacist)
    with pytest.raises(PermissionError):
        gw.draft(ProposedAction(kind=ActionKind.MESSAGE, title="x", patient_key="rossi-maria"))
    assert audit.events()[-1].action == "tool.denied"


def test_calc_is_audited_and_registered(gateway, audit):
    gw = gateway()
    run = gw.calc("qsofa", resp_rate=24, sys_bp=98, altered_mentation=False)
    assert gw.calc_run(run.run_id) is run
    event = audit.events()[-1]
    assert event.action == "tool.calc" and event.detail["output"] == {"score": 2, "positive": True}


def test_calc_errors_are_audited(gateway, audit):
    gw = gateway()
    with pytest.raises(ValueError):
        gw.calc("qsofa", resp_rate=-1, sys_bp=98, altered_mentation=False)
    with pytest.raises(KeyError):
        gw.calc("not_a_score")
    assert actions(audit) == ["tool.calc_error", "tool.calc_error"]


def test_fork_shares_calc_runs_and_trace(gateway):
    gw = gateway(max_tool_calls=1)
    run = gw.calc("qsofa", resp_rate=24, sys_bp=98, altered_mentation=False)
    child = gw.fork("verifier")
    assert child.calc_run(run.run_id) is run and child.trace_id == gw.trace_id
    child.fhir_get("Patient/rossi-maria")
    child.fhir_get("Patient/rossi-maria")  # its own (unlimited) budget
