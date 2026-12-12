"""Agent registry and on-demand runs. Running an agent drafts actions, so it needs draft rights."""

from __future__ import annotations

from typing import Any

from corsia_agents.agents import AGENTS
from fastapi import APIRouter, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from corsia_bff.deps import AppState, Caller, State, require_agent_enabled, require_draft
from corsia_bff.routes.patients import _header_or_404
from corsia_bff.runs import run_agent

router = APIRouter(prefix="/api/agents", tags=["agents"])


def allowed_inputs(state: AppState, agent: str) -> frozenset[str]:
    """Run inputs each agent accepts. Anything else is refused rather than silently ignored."""
    if agent == "copilot":
        return frozenset({"question"})
    if agent == "sepsis_sentinel" and state.settings.safety.allow_request_spo2_scale_override:
        return frozenset({"spo2_scale"})
    return frozenset()


class RunRequest(BaseModel):
    patient_key: str = Field(min_length=1)
    inputs: dict[str, Any] = Field(default_factory=dict)


@router.get("")
def list_agents(p: Caller, state: State) -> dict[str, Any]:
    # The registry holds no patient data; every authenticated user may see what exists.
    agents = []
    for name, agent in sorted(AGENTS.items()):
        doc = (type(agent).__doc__ or "").strip().splitlines()
        agents.append(
            {"name": name, "version": getattr(agent, "version", None), "description": doc[0] if doc else ""}
        )
    return {"agents": agents}


@router.post("/{name}/run")
async def run(name: str, body: RunRequest, p: Caller, state: State) -> dict[str, Any]:
    if name not in AGENTS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"no agent named {name!r}")
    require_draft(state, p, body.patient_key, f"agent.run:{name}")
    _header_or_404(state, body.patient_key)
    require_agent_enabled(state, p, name, body.patient_key)
    unknown = sorted(set(body.inputs) - allowed_inputs(state, name))
    if unknown:
        hint = (
            " SpO2 scale 2 must be recorded on the patient's SpO2 observation by a clinician."
            if "spo2_scale" in unknown
            else ""
        )
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, f"{name} does not accept inputs {unknown}.{hint}"
        )
    if name == "copilot" and not str(body.inputs.get("question", "")).strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "copilot needs inputs.question")
    return await run_in_threadpool(
        run_agent,
        state,
        p,
        agent=name,
        patient_key=body.patient_key,
        intent=f"{name}.on_demand",
        inputs=body.inputs,
    )
