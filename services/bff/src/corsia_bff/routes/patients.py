"""Patient endpoints. Every route checks corsia_agents.policy through the deps guards and audits the read."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from corsia_agents import policy
from corsia_agents.agents.sepsis_sentinel import ALERT_ON_RED_SCORE, NEWS2_ALERT_THRESHOLD
from fastapi import APIRouter, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from corsia_bff.chart import chart_lists, news2_series, observation_view, patient_header
from corsia_bff.deps import (
    AppState,
    Caller,
    State,
    actor,
    can_read,
    require_agent_enabled,
    require_patient_level,
    require_read,
)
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


def _now(state: AppState | None = None) -> datetime:
    if state is not None and state.settings.clinical_now is not None:
        return state.settings.clinical_now
    return datetime.now(UTC)


def news2_status(state: AppState, series: dict[str, Any]) -> dict[str, Any]:
    """The latest NEWS2 with an explicit status, its age, and the deterministic alert flag.

    Never just "nothing": a patient without a complete recent set is 'not_computable' or 'stale', so the
    ward list cannot show a missing score as a normal one. The alert uses the sentinel's rule constants
    (no model involved), so it shows even when every AI agent is down or switched off.
    """
    latest = series["latest"]
    incomplete = series["incomplete_sets"]
    newest_incomplete = max((datetime.fromisoformat(s["at"]) for s in incomplete), default=None)
    if latest is None:
        return {
            "status": "not_computable",
            "reason": "no complete set of vital signs"
            + (" (some sets are incomplete)" if incomplete else ""),
            "incomplete_sets": len(incomplete),
            "alert": None,
        }
    at = datetime.fromisoformat(latest["at"])
    age_h = round((_now(state) - at).total_seconds() / 3600, 1)
    stale = age_h > state.settings.safety.max_vitals_age_hours
    reasons = []
    if latest["total"] >= NEWS2_ALERT_THRESHOLD:
        reasons.append(f"NEWS2 {latest['total']} is at or above {NEWS2_ALERT_THRESHOLD}")
    if ALERT_ON_RED_SCORE and latest["red_score"]:
        reasons.append("a single parameter scores 3 (red score)")
    return {
        **{k: latest[k] for k in ("at", "total", "risk", "red_score", "calc_ref")},
        "status": "stale" if stale else "current",
        "age_hours": age_h,
        # a newer set exists but is incomplete: this score is not from the newest observations
        "newer_incomplete_set": newest_incomplete is not None and newest_incomplete > at,
        "alert": {
            "fired": bool(reasons),
            "reasons": reasons,
            "by": "NEWS2 rules (deterministic, no model)",
            "dismissable_by_ai": False,
        },
    }


def _latest_news2(state: AppState, key: str) -> dict[str, Any]:
    return news2_status(state, news2_series(state.store, key))


@router.get("")
def list_patients(p: Caller, state: State) -> dict[str, Any]:
    require_patient_level(state, p, "patients.list")
    out = []
    for bed in state.ward.patients():
        if not can_read(state, p, bed.patient_key):
            continue
        header = patient_header(state.store, bed.patient_key, bed, _now(state))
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
    header = patient_header(state.store, key, state.ward.get(key), _now(state))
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
    return {**series, "patient_ref": header["ref"], "latest_status": news2_status(state, series)}


@router.post("/{key}/copilot")
async def ask_copilot(key: str, body: CopilotQuestion, p: Caller, state: State) -> dict[str, Any]:
    # Copilot answers questions; it reads, never drafts, so read access is enough.
    require_read(state, p, key, "copilot")
    _header_or_404(state, key)
    require_agent_enabled(state, p, "copilot", key)
    return await run_in_threadpool(
        run_agent,
        state,
        p,
        agent="copilot",
        patient_key=key,
        intent="copilot.answer",
        inputs={"question": body.question},
    )
