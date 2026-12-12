"""Patient endpoints. Every route checks corsia_agents.policy through the deps guards and audits the read."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from corsia_agents import policy
from fastapi import APIRouter, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from corsia_bff.chart import chart_lists, news2_series, observation_view, patient_header
from corsia_bff.deps import AppState, Caller, State, actor, can_read, require_patient_level, require_read
from corsia_bff.runs import run_agent

router = APIRouter(prefix="/api/patients", tags=["patients"])


class CopilotQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


def _access(state: AppState, p, key: str) -> dict[str, bool]:
    return {
        "can_read": True,
        "can_draft": policy.can_draft(p, key),
        "read_only": not policy.can_draft(p, key),
        "in_care_team": key in p.care_team_patients,
    }


def _audit_read(state: AppState, p, key: str | None, what: str, **detail: Any) -> None:
    state.audit.append(actor=actor(p), action=f"read.{what}", patient_key=key, detail=detail)


def _now() -> datetime:
    return datetime.now(UTC)


def _latest_news2(state: AppState, key: str) -> dict[str, Any] | None:
    latest = news2_series(state.store, key)["latest"]
    if latest is None:
        return None
    return {k: latest[k] for k in ("at", "total", "risk", "red_score", "calc_ref")}


@router.get("")
def list_patients(p: Caller, state: State) -> dict[str, Any]:
    require_patient_level(state, p, "patients.list")
    out = []
    for bed in state.ward.patients():
        if not can_read(state, p, bed.patient_key):
            continue
        header = patient_header(state.store, bed.patient_key, bed, _now())
        if header is None:
            continue
        out.append(
            {
                **header,
                "access": _access(state, p, bed.patient_key),
                "news2": _latest_news2(state, bed.patient_key),
            }
        )
    _audit_read(state, p, None, "patients.list", count=len(out))
    return {"patients": out}


def _header_or_404(state: AppState, key: str) -> dict[str, Any]:
    header = patient_header(state.store, key, state.ward.get(key), _now())
    if header is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such patient")
    return header


@router.get("/{key}")
def get_patient(key: str, p: Caller, state: State) -> dict[str, Any]:
    require_read(state, p, key, "patient.read")
    header = _header_or_404(state, key)
    _audit_read(state, p, key, "patient")
    return {
        **header,
        "access": _access(state, p, key),
        **chart_lists(state.store, key),
        "news2": _latest_news2(state, key),
    }


@router.get("/{key}/observations")
def get_observations(
    key: str,
    p: Caller,
    state: State,
    code: Annotated[str | None, Query(description="LOINC code, e.g. 2160-0")] = None,
) -> dict[str, Any]:
    require_read(state, p, key, "observations.read")
    _header_or_404(state, key)
    items = [observation_view(o) for o in state.store.search("Observation", patient=key, code=code)]
    _audit_read(state, p, key, "observations", code=code, count=len(items))
    return {"patient_key": key, "code": code, "observations": items}


@router.get("/{key}/scores/news2")
def get_news2(key: str, p: Caller, state: State) -> dict[str, Any]:
    require_read(state, p, key, "scores.read")
    header = _header_or_404(state, key)
    series = news2_series(state.store, key)
    _audit_read(state, p, key, "scores.news2", points=len(series["series"]))
    return {**series, "patient_ref": header["ref"]}


@router.post("/{key}/copilot")
async def ask_copilot(key: str, body: CopilotQuestion, p: Caller, state: State) -> dict[str, Any]:
    # Copilot answers questions; it reads, never drafts, so read access is enough.
    require_read(state, p, key, "copilot")
    _header_or_404(state, key)
    return await run_in_threadpool(
        run_agent,
        state,
        p,
        agent="copilot",
        patient_key=key,
        intent="copilot.answer",
        inputs={"question": body.question},
    )
