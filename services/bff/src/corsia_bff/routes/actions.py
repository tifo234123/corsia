"""The approval gate over HTTP: inbox, approve (role + step-up PIN), reject (with a reason).

Approving moves a draft to `approved`; nothing is executed or written to the chart here.
"""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from corsia_schemas import ActionState, ProposedAction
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


class RejectRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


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


@router.get("")
def list_actions(
    p: Caller, state: State, state_: Annotated[ActionState | None, Query(alias="state")] = None
) -> dict[str, Any]:
    require_patient_level(state, p, "actions.list")
    items = [action_view(state, p, a) for a in _visible(state, p, state_)]
    return {"actions": items}


def _decided(state: AppState, p, action: ProposedAction) -> dict[str, Any]:
    state.bus.publish(
        "action.decided", {**action_event(action), "decided_by": p.user_id}, patient_key=action.patient_key
    )
    return action_view(state, p, action)


@router.post("/{action_id}/approve")
def approve(action_id: UUID, body: ApproveRequest, p: Caller, state: State) -> dict[str, Any]:
    require_patient_level(state, p, "action.approve")
    action = _find(state, p, action_id)
    require_approve(state, p, action)
    if action.state is not ActionState.PROPOSED:
        raise HTTPException(status.HTTP_409_CONFLICT, f"action is already {action.state.value}")
    if state.pins.locked(p.user_id):
        state.audit.append(
            actor=actor(p),
            action="action.approve.pin_locked",
            patient_key=action.patient_key,
            detail={"action_id": str(action_id)},
        )
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "too many wrong PINs; try again later")
    pin_ok = state.pins.check(p.user_id, body.pin.get_secret_value())
    if not pin_ok:
        # Audit the failure, never the PIN itself.
        raise deny(
            state,
            p,
            "action.approve",
            action.patient_key,
            "PIN check failed",
            {"action_id": str(action_id), "step_up": "pin"},
        )
    try:
        decided = state.actions.approve(action_id, principal=p, pin_ok=True, audit=state.audit)
    except PermissionError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such action") from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return _decided(state, p, decided)


@router.post("/{action_id}/reject")
def reject(action_id: UUID, body: RejectRequest, p: Caller, state: State) -> dict[str, Any]:
    require_patient_level(state, p, "action.reject")
    action = _find(state, p, action_id)
    require_reject(state, p, action)
    if action.state is not ActionState.PROPOSED:
        raise HTTPException(status.HTTP_409_CONFLICT, f"action is already {action.state.value}")
    try:
        decided = state.actions.reject(action_id, principal=p, reason=body.reason.strip(), audit=state.audit)
    except PermissionError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such action") from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return _decided(state, p, decided)
