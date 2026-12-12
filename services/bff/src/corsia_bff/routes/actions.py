"""The approval gate over HTTP: inbox, approve (role + step-up PIN), reject (with a reason).

Approving moves a draft to `approved`; nothing is executed or written to the chart here. Human decision
rights (docs/safety/human-decisions.md):
- every approval is one person's decision with a fresh PIN; high-risk drafts also need the evidence
  opened first (``evidence_viewed``) and are approved one at a time; only low-risk drafts may be approved
  together (``/approve-batch``);
- the approver may edit the draft's payload before approving; the AI's original is kept and the edit is
  audited;
- a rejection always needs a reason (high-risk rejections need the PIN too); it is recorded, shown to the
  next reader and never counted against the clinician.
"""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from corsia_agents import policy
from corsia_schemas import ActionState, Principal, ProposedAction
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field, SecretStr

from corsia_bff.deps import (
    AppState,
    Caller,
    State,
    actor,
    can_read,
    deny,
    require_approve,
    require_patient_level,
    require_reject,
)
from corsia_bff.runs import action_event, action_view

router = APIRouter(prefix="/api/actions", tags=["actions"])


class ApproveRequest(BaseModel):
    pin: SecretStr = Field(description="Step-up PIN. Never logged or audited.")
    evidence_viewed: bool = Field(
        default=False,
        description="The approver opened the draft's evidence. Required for high-risk drafts.",
    )
    edited_payload: dict[str, Any] | None = Field(
        default=None,
        description="The draft as the approver edited it. The AI's original is kept and the edit audited.",
    )
    note: str | None = Field(default=None, max_length=500, description="Optional note on the approval.")


class BatchApproveRequest(BaseModel):
    action_ids: list[UUID] = Field(min_length=1, max_length=50)
    pin: SecretStr = Field(description="Step-up PIN. Never logged or audited.")


class RejectRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)
    pin: SecretStr | None = Field(
        default=None, description="Step-up PIN, needed to dismiss a high-risk draft. Never logged."
    )


def _visible(state: AppState, p, state_filter: ActionState | None = None) -> list[ProposedAction]:
    # The action store applies its own visibility; we also re-check read access (defence in depth).
    return [
        a for a in state.actions.list(principal=p, state=state_filter) if can_read(state, p, a.patient_key)
    ]


def _find(state: AppState, p, action_id: UUID) -> ProposedAction:
    for a in _visible(state, p):
        if a.action_id == action_id:
            return a
    raise HTTPException(status.HTTP_404_NOT_FOUND, "no such action")


def _step_up(state: AppState, p: Principal, action: ProposedAction, pin: SecretStr | None, what: str) -> None:
    """Fresh PIN check with lockout. Audits failures, never the PIN."""
    if state.pins.locked(p.user_id):
        state.audit.append(
            actor=actor(p),
            action=f"{what}.pin_locked",
            patient_key=action.patient_key,
            detail={"action_id": str(action.action_id)},
        )
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "too many wrong PINs; try again later")
    if not state.pins.check(p.user_id, pin.get_secret_value() if pin is not None else None):
        raise deny(
            state,
            p,
            what,
            action.patient_key,
            "PIN check failed",
            {"action_id": str(action.action_id), "step_up": "pin"},
        )


def _gate_errors(exc: Exception) -> HTTPException:
    if isinstance(exc, PermissionError):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    if isinstance(exc, KeyError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "no such action")
    return HTTPException(status.HTTP_409_CONFLICT, str(exc))


@router.get("")
def list_actions(
    p: Caller, state: State, state_: Annotated[ActionState | None, Query(alias="state")] = None
) -> dict[str, Any]:
    require_patient_level(state, p, "actions.list")
    visible = _visible(state, p, state_)
    items = [action_view(state, p, a) for a in visible]
    # The inbox shows patient-level drafts (titles, message bodies), so reading it is audited.
    state.audit.append(
        actor=actor(p),
        action="read.actions",
        detail={"state": state_.value if state_ else None, "count": len(items)},
    )
    return {"actions": items}


def _decided(state: AppState, p, action: ProposedAction) -> dict[str, Any]:
    state.bus.publish(
        "action.decided", {**action_event(action), "decided_by": p.user_id}, patient_key=action.patient_key
    )
    return action_view(state, p, action)


@router.post("/approve-batch")
def approve_batch(body: BatchApproveRequest, p: Caller, state: State) -> dict[str, Any]:
    """Approve several low-risk drafts with one PIN. Refused as a whole if any draft must be reviewed
    individually (high-risk drafts are always approved one at a time)."""
    require_patient_level(state, p, "action.approve_batch")
    actions = [_find(state, p, i) for i in dict.fromkeys(body.action_ids)]
    for action in actions:
        require_approve(state, p, action)
        if action.state is not ActionState.PROPOSED:
            raise HTTPException(status.HTTP_409_CONFLICT, f"action {action.action_id} is already decided")
    individual = [str(a.action_id) for a in actions if not policy.may_batch_approve(a, state.settings.safety)]
    if individual:
        state.audit.append(
            actor=actor(p),
            action="action.approve_batch.denied",
            patient_key=actions[0].patient_key,
            detail={"individual_review": individual, "reason": "high-risk drafts are reviewed one at a time"},
        )
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            {"message": "These drafts must be reviewed and approved one at a time", "action_ids": individual},
        )
    _step_up(state, p, actions[0], body.pin, "action.approve_batch")
    try:
        decided = state.actions.approve_batch(
            [a.action_id for a in actions], principal=p, pin_ok=True, audit=state.audit
        )
    except (PermissionError, KeyError, ValueError) as exc:
        raise _gate_errors(exc) from exc
    return {"actions": [_decided(state, p, a) for a in decided]}


@router.post("/{action_id}/approve")
def approve(action_id: UUID, body: ApproveRequest, p: Caller, state: State) -> dict[str, Any]:
    require_patient_level(state, p, "action.approve")
    action = _find(state, p, action_id)
    require_approve(state, p, action)
    if action.state is not ActionState.PROPOSED:
        raise HTTPException(status.HTTP_409_CONFLICT, f"action is already {action.state.value}")
    if policy.requires_evidence_ack(action, state.settings.safety) and not body.evidence_viewed:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "High-risk draft: open and review its evidence, then approve with evidence_viewed=true",
        )
    _step_up(state, p, action, body.pin, "action.approve")
    try:
        decided = state.actions.approve(
            action_id,
            principal=p,
            pin_ok=True,
            audit=state.audit,
            evidence_viewed=body.evidence_viewed,
            edited_payload=body.edited_payload,
            note=body.note,
        )
    except (PermissionError, KeyError, ValueError) as exc:
        raise _gate_errors(exc) from exc
    return _decided(state, p, decided)


@router.post("/{action_id}/reject")
def reject(action_id: UUID, body: RejectRequest, p: Caller, state: State) -> dict[str, Any]:
    require_patient_level(state, p, "action.reject")
    action = _find(state, p, action_id)
    require_reject(state, p, action)
    if action.state is not ActionState.PROPOSED:
        raise HTTPException(status.HTTP_409_CONFLICT, f"action is already {action.state.value}")
    if not body.reason.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "a rejection needs a reason")
    pin_ok = False
    if policy.reject_requires_step_up(action, state.settings.safety):
        _step_up(state, p, action, body.pin, "action.reject")
        pin_ok = True
    try:
        decided = state.actions.reject(
            action_id, principal=p, reason=body.reason.strip(), audit=state.audit, pin_ok=pin_ok
        )
    except (PermissionError, KeyError, ValueError) as exc:
        raise _gate_errors(exc) from exc
    return _decided(state, p, decided)
