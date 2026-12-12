"""Who am I, the audit trail and the live event stream."""

from __future__ import annotations

from typing import Annotated, Any

from corsia_schemas import Role
from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import StreamingResponse

from corsia_bff.deps import Caller, State, actor, can_read, require_read
from corsia_bff.events import Event

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/me")
def me(p: Caller, state: State) -> dict[str, Any]:
    team = sorted(p.care_team_patients)
    beds = sorted(b.bed for k in team if (b := state.ward.get(k)) and b.bed is not None)
    return {
        "user_id": p.user_id,
        "display_name": p.display_name,
        "role": p.role.value,
        "ward": p.ward,
        "care_team_patients": team,
        "care_team_beds": beds,
        "patient_level_access": p.role is not Role.DIRECTOR,
    }


@router.get("/audit")
def audit(
    p: Caller,
    state: State,
    patient: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=5000)] = 200,
) -> dict[str, Any]:
    """Audit events the caller may see, newest last. ``chain_ok`` verifies the whole chain.

    With ``patient``: that patient's events (needs read access). Without: events about no patient, plus
    events about patients the caller may read (the director sees only events about no patient).
    """
    if patient is not None:
        require_read(state, p, patient, "audit.read")
        events = state.audit.events(patient_key=patient)
    else:
        events = [
            e for e in state.audit.events() if e.patient_key is None or can_read(state, p, e.patient_key)
        ]
    chain_ok = state.audit.verify()
    state.audit.append(
        actor=actor(p), action="read.audit", patient_key=patient, detail={"count": len(events)}
    )
    return {
        "chain_ok": chain_ok,
        "patient": patient,
        "total": len(events),
        "events": [e.model_dump(mode="json") for e in events[-limit:]],
    }


@router.get("/events")
async def events(
    request: Request,
    p: Caller,
    state: State,
    since: Annotated[
        int | None, Query(ge=0, description="Replay events after this id (0 = all buffered)")
    ] = None,
    max_events: Annotated[
        int | None, Query(ge=1, le=1000, description="Close after this many events")
    ] = None,
    idle_timeout: Annotated[
        float | None, Query(gt=0, le=3600, description="Close after this idle time")
    ] = None,
    last_event_id: Annotated[str | None, Header()] = None,
) -> StreamingResponse:
    """Server-Sent Events: ``agent.run``, ``action.proposed``, ``action.decided``, ``ai.disagreement`` for
    readable patients."""
    start = since
    if start is None and last_event_id and last_event_id.isdigit():
        start = int(last_event_id)
    if start is None:
        start = state.bus.last_id  # live only

    def visible(event: Event) -> bool:
        return can_read(state, p, event.patient_key)

    # The stream carries patient-level titles, so subscribing is an audited read.
    state.audit.append(actor=actor(p), action="read.events.subscribe", detail={"from_id": start})

    stream = state.bus.stream(
        visible=visible,
        last_id=start,
        max_events=max_events,
        idle_timeout=idle_timeout,
        heartbeat=state.settings.sse_heartbeat_seconds,
        is_disconnected=request.is_disconnected,
    )
    return StreamingResponse(
        stream,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
