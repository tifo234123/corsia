"""Clinician disagreement with AI output: record it, and show it to the next reader.

Any clinician who can read the patient may say "I disagree" with an AI claim, an AI summary or a proposed
action, with a reason. It is audited (``ai.disagreement.recorded``), published to readers of that patient,
returned with every later AI run for the patient (``prior_disagreements``) and with the action in the
inbox. It is never counted against anyone and never changes the chart or the original AI output.
"""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from corsia_bff.deps import AppState, Caller, State, actor, require_read
from corsia_bff.routes.actions import _find

router = APIRouter(prefix="/api", tags=["feedback"])


class RunDisagreement(BaseModel):
    target: Literal["claim", "summary"]
    claim_index: int | None = Field(default=None, ge=0, description="The claim's `claim_index`.")
    reason: str = Field(min_length=1, max_length=1000)


class ActionDisagreement(BaseModel):
    reason: str = Field(min_length=1, max_length=1000)


def _record(state: AppState, p, **kwargs: Any) -> dict[str, Any]:
    try:
        item = state.disagreements.record(
            principal=p,
            audit=state.audit,
            patient_ward=state.ward_of(kwargs["patient_key"]),
            **kwargs,
        )
    except PermissionError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    state.bus.publish(
        "ai.disagreement",
        {
            "disagreement_id": str(item.disagreement_id),
            "target": item.target,
            "task_id": str(item.task_id) if item.task_id else None,
            "action_id": str(item.action_id) if item.action_id else None,
            "by": p.user_id,
        },
        patient_key=item.patient_key,
    )
    return item.model_dump(mode="json")


@router.post("/runs/{task_id}/disagree")
def disagree_with_run(task_id: UUID, body: RunDisagreement, p: Caller, state: State) -> dict[str, Any]:
    record = state.runs.get(task_id)
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such run")
    require_read(state, p, record.patient_key, "ai.disagree")
    result = record.result
    if body.target == "claim":
        if body.claim_index is None or not 0 <= body.claim_index < len(result.claims):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "claim_index does not name a claim")
        text = result.claims[body.claim_index].text
    else:
        text = result.summary
    return _record(
        state,
        p,
        patient_key=record.patient_key,
        target=body.target,
        ai_text=text,
        reason=body.reason,
        task_id=task_id,
        agent=result.agent,
        bundle_version=result.bundle_version,
        claim_index=body.claim_index if body.target == "claim" else None,
    )


@router.post("/actions/{action_id}/disagree")
def disagree_with_action(
    action_id: UUID, body: ActionDisagreement, p: Caller, state: State
) -> dict[str, Any]:
    """Disagree with a proposed action whatever its state (e.g. one a colleague already approved).
    To stop a pending draft, reject it; this records a view without deciding anything."""
    action = _find(state, p, action_id)
    assert action.patient_key is not None
    require_read(state, p, action.patient_key, "ai.disagree")
    meta = state.action_meta.get(action_id)
    return _record(
        state,
        p,
        patient_key=action.patient_key,
        target="action",
        ai_text=action.title,
        reason=body.reason,
        action_id=action_id,
        task_id=UUID(meta.task_id) if meta else None,
        agent=meta.agent if meta else None,
    )


@router.get("/patients/{key}/disagreements")
def list_disagreements(key: str, p: Caller, state: State) -> dict[str, Any]:
    require_read(state, p, key, "ai.disagreements.read")
    items = [d.model_dump(mode="json") for d in state.disagreements.for_patient(key)]
    state.audit.append(
        actor=actor(p), action="read.ai_disagreements", patient_key=key, detail={"count": len(items)}
    )
    return {"patient_key": key, "disagreements": items}
