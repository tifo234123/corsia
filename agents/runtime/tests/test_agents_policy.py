from __future__ import annotations

import pytest
from corsia_agents import policy
from corsia_schemas import ActionKind, ProposedAction


def action(kind: ActionKind, patient: str | None = "rossi-maria") -> ProposedAction:
    return ProposedAction(kind=kind, title="t", patient_key=patient)


# -- read ---------------------------------------------------------------------------------------------


def test_own_team_can_read(doctor, nurse):
    assert policy.can_read(doctor, "rossi-maria")
    assert policy.can_read(nurse, "rossi-maria")


def test_other_team_is_read_only(doctor, nurse):
    for p in (doctor, nurse):
        assert policy.can_read(p, "bianchi-giorgio")
        assert not policy.can_draft(p, "bianchi-giorgio")
        assert not policy.can_approve(p, action(ActionKind.MESSAGE, "bianchi-giorgio"))
        assert policy.is_read_only(p, "bianchi-giorgio")
    assert not policy.is_read_only(doctor, "rossi-maria")


def test_other_ward_cannot_read(doctor):
    assert not policy.can_read(doctor, "bianchi-giorgio", patient_ward="CARDIO")
    assert policy.can_read(doctor, "bianchi-giorgio", patient_ward="IM2")
    assert policy.can_read(doctor, "rossi-maria", patient_ward="CARDIO")  # own care team wherever the bed is


def test_director_has_no_patient_access(director):
    assert not policy.can_read(director, "rossi-maria")
    assert not policy.can_read(director, "bianchi-giorgio")
    assert not policy.can_draft(director, "rossi-maria")
    for kind in ActionKind:
        assert not policy.can_approve(director, action(kind))
    assert not policy.can_reject(director, action(ActionKind.MESSAGE))


def test_pharmacist_reads_ward_but_cannot_draft_or_approve_orders(pharmacist):
    assert policy.can_read(pharmacist, "rossi-maria")
    assert policy.is_read_only(pharmacist, "rossi-maria")
    assert not policy.can_draft(pharmacist, "rossi-maria")
    assert not policy.can_approve(pharmacist, action(ActionKind.ORDER))


def test_pharmacist_on_care_team_may_approve_messages_not_orders(pharmacist):
    on_team = pharmacist.model_copy(update={"care_team_patients": frozenset({"rossi-maria"})})
    assert policy.can_approve(on_team, action(ActionKind.MESSAGE))
    assert not policy.can_approve(on_team, action(ActionKind.ORDER))
    assert not policy.can_approve(on_team, action(ActionKind.NOTE))


def test_empty_patient_key_is_never_readable(doctor):
    assert not policy.can_read(doctor, "")


# -- draft --------------------------------------------------------------------------------------------


def test_draft_own_team_only(doctor, nurse, other_doctor):
    assert policy.can_draft(doctor, "rossi-maria")
    assert policy.can_draft(nurse, "rossi-maria")
    assert not policy.can_draft(other_doctor, "rossi-maria")
    assert policy.can_draft(other_doctor, "bianchi-giorgio")
    assert not policy.can_draft(doctor, None)


# -- approve ------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kind", "doctor_ok", "nurse_ok"),
    [
        (ActionKind.ORDER, True, False),
        (ActionKind.NOTE, True, True),
        (ActionKind.TASK, True, True),
        (ActionKind.FILE_RESULT, True, True),
        (ActionKind.MESSAGE, True, True),
    ],
)
def test_approval_by_kind(doctor, nurse, kind, doctor_ok, nurse_ok):
    assert policy.can_approve(doctor, action(kind)) is doctor_ok
    assert policy.can_approve(nurse, action(kind)) is nurse_ok


def test_approval_needs_own_care_team(doctor, other_doctor):
    assert not policy.can_approve(other_doctor, action(ActionKind.ORDER))
    assert not policy.can_approve(doctor, action(ActionKind.MESSAGE, None))


def test_reject_rules(doctor, nurse, other_doctor):
    order = action(ActionKind.ORDER)
    assert policy.can_reject(doctor, order)
    assert policy.can_reject(nurse, order)  # care-team member may turn a draft down, with a reason
    assert not policy.can_reject(other_doctor, order)
