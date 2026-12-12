"""Access policy. Every rule is an explicit function with its own tests; nothing here is inferred.

Rules (plan/02-security-compliance.md §2, contract B):
- read:    own care team, or another team's patient on the same ward (read-only); pharmacists read
           every patient on their ward (read-only); the director never has patient-level access.
- draft:   own care team only (the director never).
- approve: own care team only, and by kind: orders -> doctor; notes, tasks, filed results -> doctor
           or nurse; messages -> any clinical role (doctor, nurse, pharmacist). Never the director.
- reject:  anyone who may approve the action, or any member of the patient's care team.
- never:   agents and service accounts approve or reject anything (``is_service_account``), whatever
           role their principal claims.
- disagree: anyone who may read the patient may record disagreement with an AI output.
- risk:    an action's effective risk is never below the floor for its kind (``effective_risk``), and
           step-up / evidence / batch rules follow the effective risk (corsia_agents.safety).

`patient_ward` is the ward the patient is on, when the caller knows it. ``None`` means "not resolved":
the dev store holds one ward, so it is treated as the principal's ward. Production must resolve it
from ADT and pass it (see the contract notes).
"""

from __future__ import annotations

from corsia_schemas import RISK_ORDER, ActionKind, Principal, ProposedAction, Risk, Role, risk_at_least

from corsia_agents.safety import DEFAULT_SAFETY, SafetyConfig

CLINICAL_ROLES = frozenset({Role.DOCTOR, Role.NURSE, Role.PHARMACIST})

APPROVER_ROLES: dict[ActionKind, frozenset[Role]] = {
    ActionKind.ORDER: frozenset({Role.DOCTOR}),
    ActionKind.NOTE: frozenset({Role.DOCTOR, Role.NURSE}),
    ActionKind.TASK: frozenset({Role.DOCTOR, Role.NURSE}),
    ActionKind.FILE_RESULT: frozenset({Role.DOCTOR, Role.NURSE}),
    ActionKind.MESSAGE: CLINICAL_ROLES,
}


SERVICE_ACCOUNT_PREFIXES = ("agent:", "svc:", "service:", "system:", "bot:")


def is_service_account(p: Principal) -> bool:
    """Agents and service accounts are never decision makers, whatever role they carry."""
    return p.user_id.strip().lower().startswith(SERVICE_ACCOUNT_PREFIXES)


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
    if is_service_account(p):
        return False
    if p.role is Role.DIRECTOR or p.role not in APPROVER_ROLES.get(action.kind, frozenset()):
        return False
    return in_care_team(p, action.patient_key)


def can_reject(p: Principal, action: ProposedAction) -> bool:
    if p.role is Role.DIRECTOR or is_service_account(p):
        return False
    return can_approve(p, action) or can_draft(p, action.patient_key)


def is_read_only(p: Principal, patient_key: str, *, patient_ward: str | None = None) -> bool:
    """True when the person can see the patient but not act (e.g. another team's patient)."""
    return can_read(p, patient_key, patient_ward=patient_ward) and not can_write(p, patient_key)


def can_disagree(p: Principal, patient_key: str, *, patient_ward: str | None = None) -> bool:
    """Any clinician who can see the AI output may say they disagree with it (read-only users too)."""
    return not is_service_account(p) and can_read(p, patient_key, patient_ward=patient_ward)


# -- risk-based human-oversight rules -------------------------------------------------------------------


def effective_risk(action: ProposedAction, config: SafetyConfig = DEFAULT_SAFETY) -> Risk:
    """The agent's risk label, raised to the floor for the action's kind (never lowered)."""
    floor = config.min_risk_by_kind.get(action.kind, Risk.HIGH)
    return action.risk if RISK_ORDER[action.risk] >= RISK_ORDER[floor] else floor


def requires_step_up(action: ProposedAction, config: SafetyConfig = DEFAULT_SAFETY) -> bool:
    """Whether approving needs a fresh PIN: the agent's flag can add the requirement, never remove it."""
    return action.requires_pin or risk_at_least(effective_risk(action, config), config.pin_from_risk)


def reject_requires_step_up(action: ProposedAction, config: SafetyConfig = DEFAULT_SAFETY) -> bool:
    floor = config.reject_pin_from_risk
    return floor is not None and risk_at_least(effective_risk(action, config), floor)


def requires_evidence_ack(action: ProposedAction, config: SafetyConfig = DEFAULT_SAFETY) -> bool:
    floor = config.evidence_ack_from_risk
    return floor is not None and risk_at_least(effective_risk(action, config), floor)


def may_batch_approve(action: ProposedAction, config: SafetyConfig = DEFAULT_SAFETY) -> bool:
    """High-risk drafts are always reviewed one at a time; only low-risk ones may share one approval."""
    ceiling = config.batch_approve_max_risk
    return ceiling is not None and RISK_ORDER[effective_risk(action, config)] <= RISK_ORDER[ceiling]
