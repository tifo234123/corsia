"""Running an agent for a person, and shaping what comes back for the UI.

The orchestrator (corsia_agents) builds the policy-checked tool gateway, runs the agent within budgets,
verifies the result and audits the run. Here we only: build the task, put proposed actions into the
approval gate (via the orchestrator; never executed), publish events, and attach resolved sources
to the citations.

Every result the UI gets is labelled as an AI draft for human review, says whether the model was used
or unavailable, and carries earlier clinicians' disagreements with AI output for the same patient. A
failed, unverifiable or withheld output is shown as "not checked", never as a normal result.
"""

from __future__ import annotations

from typing import Any

from corsia_agents import policy
from corsia_agents.fhir import display, effective_time, obs_value
from corsia_agents.orchestrator import run_task
from corsia_schemas import (
    ActionState,
    AgentResult,
    AgentTask,
    Principal,
    ProposedAction,
    SourceKind,
    Verdict,
    VerdictKind,
)

from corsia_bff.deps import ActionMeta, AppState, RunRecord

AI_DRAFT_NOTICE = (
    "AI draft for review by a clinician. It does not replace clinical judgement; the clinician decides."
)
UNVERIFIED_SUMMARY = (
    "This answer could not be checked against the chart, so it is not shown. This is not a normal "
    "result: review the patient and the chart directly."
)
AI_UNAVAILABLE_SUMMARY = (
    "The AI assistant is unavailable (the model could not be reached in time). Nothing was checked. "
    "Deterministic scores and rule-based alerts are unaffected; use the chart directly."
)
AI_FAILED_SUMMARY = (
    "The AI run failed, so nothing was checked. This is not a normal result: review the patient and "
    "the chart directly."
)
WITHHELD_SUMMARY = (
    "The AI's narrative was withheld because it could not be fully verified. Only the verified "
    "statements below are shown."
)


def run_agent(
    state: AppState,
    p: Principal,
    *,
    agent: str,
    patient_key: str,
    intent: str,
    inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    task = AgentTask(
        agent=agent,
        intent=intent,
        patient_key=patient_key,
        principal=p,
        inputs=inputs or {},
        as_of=state.settings.clinical_now,
    )
    # The orchestrator queues the run's actions in the approval gate itself (only for a run that ended
    # "ok" and did not FAIL verification) and audits each one; we only pick up what it queued.
    result, verdict = run_task(
        task,
        store=state.store,
        audit=state.audit,
        llm=state.llm,
        actions=state.actions,
        ward_of=state.ward_of,
        safety=state.settings.safety,
    )
    state.keep_run(RunRecord(result=result, verdict=verdict, patient_key=patient_key, requested_by=p.user_id))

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
            "ai_status": ai_status(result, verdict),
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
            {**result.claims[i].model_dump(mode="json"), "claim_index": i}
            for i in verdict.struck_claims
            if 0 <= i < len(result.claims)
        ],
        "sources": resolve_sources(state, result),
        "actions": [action_view(state, p, a) for a in queued],
        "withheld_actions": withheld,
        "withheld_actions_note": (
            f"{withheld} proposed action(s) were held back because the run could not be verified. "
            "Nothing was dismissed: assess the patient directly or run the agent again."
            if withheld
            else None
        ),
        "prior_disagreements": [
            d.model_dump(mode="json") for d in state.disagreements.for_patient(patient_key)
        ][-20:],
    }


def ai_status(result: AgentResult, verdict: Verdict) -> str:
    """One explicit word for the UI: ok, unavailable, failed, unverified, abstained, insufficient_data."""
    if result.status == "error":
        return "unavailable" if result.model_status == "unavailable" else "failed"
    if verdict.verdict is VerdictKind.FAIL:
        return "unverified"
    if result.status == "abstain":
        return "abstained"
    if result.status == "insufficient_data":
        return "insufficient_data"
    return "ok"


def shown_result(result: AgentResult, verdict: Verdict) -> dict[str, Any]:
    """The result as the UI may show it: struck claims removed (each shown claim keeps its original
    `claim_index`); nothing but the status on FAIL; a withheld summary replaced by a plain notice."""
    struck = set(verdict.struck_claims)
    data = result.model_dump(mode="json")
    data["claims"] = [{**c, "claim_index": i} for i, c in enumerate(data["claims"]) if i not in struck]
    status = ai_status(result, verdict)
    if result.status == "error":
        data["claims"] = []
        data["summary"] = AI_UNAVAILABLE_SUMMARY if status == "unavailable" else AI_FAILED_SUMMARY
    elif verdict.verdict is VerdictKind.FAIL:
        data["claims"] = []
        data["summary"] = UNVERIFIED_SUMMARY
    elif verdict.summary_withheld:
        data["summary"] = WITHHELD_SUMMARY
    data["summary_withheld"] = verdict.summary_withheld or verdict.verdict is VerdictKind.FAIL
    data["ai_status"] = status
    data["ai_notice"] = AI_DRAFT_NOTICE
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
    safety = state.settings.safety
    data = action.model_dump(mode="json")
    data["proposed_by"] = (
        {"agent": meta.agent, "task_id": meta.task_id, "verdict": meta.verdict, "run_status": meta.run_status}
        if meta
        else None
    )
    data["ai_drafted"] = True
    data["review_status"] = (
        "awaiting_human_decision"
        if action.state is ActionState.PROPOSED
        else f"{action.state.value}_by_person"
    )
    data["can_approve"] = policy.can_approve(p, action)
    data["can_reject"] = policy.can_reject(p, action)
    data["requires_evidence_review"] = policy.requires_evidence_ack(action, safety)
    data["reject_requires_pin"] = policy.reject_requires_step_up(action, safety)
    data["batch_approvable"] = policy.may_batch_approve(action, safety)
    data["editable_before_approval"] = safety.allow_edit_before_approve
    data["disagreements"] = [
        d.model_dump(mode="json") for d in state.disagreements.for_action(action.action_id)
    ]
    return data
