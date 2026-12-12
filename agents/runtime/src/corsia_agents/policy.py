"""Access policy. Every rule is an explicit function with its own tests; nothing here is inferred.

Rules (plan/02-security-compliance.md §2, contract B):
- read:    own care team, or another team's patient on the same ward (read-only); pharmacists read
           every patient on their ward (read-only); the director never has patient-level access.
- draft:   own care team only (the director never).
- approve: own care team only, and by kind: orders -> doctor; notes, tasks, filed results -> doctor
           or nurse; messages -> any clinical role (doctor, nurse, pharmacist). Never the director.
- reject:  anyone who may approve the action, or any member of the patient's care team.

`patient_ward` is the ward the patient is on, when the caller knows it. ``None`` means "not resolved":
the dev store holds one ward, so it is treated as the principal's ward. Production must resolve it
from ADT and pass it (see the contract notes).
"""

from __future__ import annotations

from corsia_schemas import ActionKind, Principal, ProposedAction, Role

CLINICAL_ROLES = frozenset({Role.DOCTOR, Role.NURSE, Role.PHARMACIST})

APPROVER_ROLES: dict[ActionKind, frozenset[Role]] = {
    ActionKind.ORDER: frozenset({Role.DOCTOR}),
    ActionKind.NOTE: frozenset({Role.DOCTOR, Role.NURSE}),
    ActionKind.TASK: frozenset({Role.DOCTOR, Role.NURSE}),
    ActionKind.FILE_RESULT: frozenset({Role.DOCTOR, Role.NURSE}),
    ActionKind.MESSAGE: CLINICAL_ROLES,
}


def in_care_team(p: Principal, patient_key: str | None) -> bool:
    return patient_key is not None and patient_key in p.care_team_patients


def _same_ward(p: Principal, patient_ward: str | None) -> bool:
    return patient_ward is None or patient_ward == p.ward


def can_read(p: Principal, patient_key: str, *, patient_ward: str | None = None) -> bool:
    if p.role is Role.DIRECTOR:
        return False  # aggregate views only, never patient level
    if p.role not in CLINICAL_ROLES or not patient_key:
        return False
    if in_care_team(p, patient_key):
        return True
    return _same_ward(p, patient_ward)  # other team (or pharmacy): read-only


def can_write(p: Principal, patient_key: str) -> bool:
    """Whether this person may act on the chart (drafts, approvals). False = read-only view."""
    return p.role in CLINICAL_ROLES and in_care_team(p, patient_key)


def can_draft(p: Principal, patient_key: str | None) -> bool:
    if p.role is Role.DIRECTOR or p.role not in CLINICAL_ROLES:
        return False
    return in_care_team(p, patient_key)


def can_approve(p: Principal, action: ProposedAction) -> bool:
    if p.role is Role.DIRECTOR or p.role not in APPROVER_ROLES.get(action.kind, frozenset()):
        return False
    return in_care_team(p, action.patient_key)


def can_reject(p: Principal, action: ProposedAction) -> bool:
    if p.role is Role.DIRECTOR:
        return False
    return can_approve(p, action) or can_draft(p, action.patient_key)


def is_read_only(p: Principal, patient_key: str, *, patient_ward: str | None = None) -> bool:
    """True when the person can see the patient but not act (e.g. another team's patient)."""
    return can_read(p, patient_key, patient_ward=patient_ward) and not can_write(p, patient_key)
