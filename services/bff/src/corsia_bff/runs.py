"""Running an agent for a person, and shaping what comes back for the UI.

The orchestrator (corsia_agents) builds the policy-checked tool gateway, runs the agent within budgets,
verifies the result and audits the run. Here we only: build the task, put proposed actions into the
approval gate (via the orchestrator; never executed), publish events, and attach resolved sources
to the citations.
"""

from __future__ import annotations

from typing import Any

from corsia_agents import policy
from corsia_agents.fhir import display, effective_time, obs_value
from corsia_agents.orchestrator import run_task
from corsia_schemas import AgentResult, AgentTask, Principal, ProposedAction, SourceKind, Verdict, VerdictKind

from corsia_bff.deps import ActionMeta, AppState

UNVERIFIED_SUMMARY = "This answer could not be checked against the chart, so it is not shown."


def run_agent(
    state: AppState,
    p: Principal,
    *,
    agent: str,
    patient_key: str,
    intent: str,
    inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    task = AgentTask(agent=agent, intent=intent, patient_key=patient_key, principal=p, inputs=inputs or {})
    # The orchestrator queues the run's actions in the approval gate itself (only for a run that ended
    # "ok" and did not FAIL verification) and audits each one; we only pick up what it queued.
    result, verdict = run_task(
        task,
        store=state.store,
        audit=state.audit,
        llm=state.llm,
        actions=state.actions,
        ward_of=state.ward.ward_of,
    )

    queued: list[ProposedAction] = []
    for action in result.proposed_actions:
        try:
            stored = state.actions.get(action.action_id)
        except KeyError:
            continue  # held back by the orchestrator (error status or failed verification)
        state.action_meta[action.action_id] = ActionMeta(
            agent=result.agent,
            task_id=str(result.task_id),
            verdict=verdict.verdict.value,
            run_status=result.status,
        )
        queued.append(stored)
    withheld = len(result.proposed_actions) - len(queued)

    state.bus.publish(
        "agent.run",
        {
            "task_id": str(result.task_id),
            "agent": result.agent,
            "status": result.status,
            "verdict": verdict.verdict.value,
            "actions": len(queued),
            "withheld_actions": withheld,
        },
        patient_key=patient_key,
    )
    for action in queued:
        state.bus.publish("action.proposed", action_event(action), patient_key=action.patient_key)

    return {
        "result": shown_result(result, verdict),
        "verdict": verdict.model_dump(mode="json"),
        "struck_claims": [
            result.claims[i].model_dump(mode="json")
            for i in verdict.struck_claims
            if 0 <= i < len(result.claims)
        ],
        "sources": resolve_sources(state, result),
        "actions": [action_view(state, p, a) for a in queued],
        "withheld_actions": withheld,
    }


def shown_result(result: AgentResult, verdict: Verdict) -> dict[str, Any]:
    """The result as the UI may show it: struck claims removed; nothing but the status on FAIL."""
    struck = set(verdict.struck_claims)
    data = result.model_dump(mode="json")
    data["claims"] = [c for i, c in enumerate(data["claims"]) if i not in struck]
    if verdict.verdict is VerdictKind.FAIL:
        data["claims"] = []
        data["summary"] = UNVERIFIED_SUMMARY
    return data


def resolve_sources(state: AppState, result: AgentResult) -> dict[str, dict[str, Any]]:
    """ref -> short view of what each citation points at, so the UI can show the evidence."""
    out: dict[str, dict[str, Any]] = {}
    claims = list(result.claims) + [c for a in result.proposed_actions for c in a.rationale]
    for claim in claims:
        for cit in claim.citations:
            if cit.ref in out:
                continue
            if cit.kind is SourceKind.FHIR:
                res = state.store.get(cit.ref)
                if res is None:
                    out[cit.ref] = {"kind": "fhir", "resolved": False}
                    continue
                value = obs_value(res) if res.get("resourceType") == "Observation" else None
                when = effective_time(res)
                out[cit.ref] = {
                    "kind": "fhir",
                    "resolved": True,
                    "resource_type": res.get("resourceType"),
                    "display": display(res.get("code") or res.get("medicationCodeableConcept")),
                    "value": value[0] if value else None,
                    "unit": value[1] if value else None,
                    "effective": when.isoformat() if when else None,
                }
            else:
                out[cit.ref] = {"kind": cit.kind.value, "resolved": None, "label": cit.label}
    return out


def action_event(action: ProposedAction) -> dict[str, Any]:
    return {
        "action_id": str(action.action_id),
        "kind": action.kind.value,
        "title": action.title,
        "risk": action.risk.value,
        "state": action.state.value,
    }


def action_view(state: AppState, p: Principal, action: ProposedAction) -> dict[str, Any]:
    meta = state.action_meta.get(action.action_id)
    data = action.model_dump(mode="json")
    data["proposed_by"] = (
        {"agent": meta.agent, "task_id": meta.task_id, "verdict": meta.verdict, "run_status": meta.run_status}
        if meta
        else None
    )
    data["can_approve"] = policy.can_approve(p, action)
    data["can_reject"] = policy.can_reject(p, action)
    return data
