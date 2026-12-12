"""Orchestrator: runs one agent task inside budgets, verifies it, audits every step; plus the approval gate.

``run_task`` never raises for an agent failure: exceptions become an AgentResult with status "error"
(audited). Budgets are enforced at every tool call and model call (cooperative: the run stops at its
next step once a budget is spent).

Only drafts made through the run's ToolGateway (policy-checked and audited) reach the approval queue;
their risk is raised to the floor for their kind and the PIN requirement follows the effective risk, so
an agent cannot make its own draft easier to approve. A run that finishes after its wall-time budget
keeps its result (a deterministic alert is never thrown away because the model was slow); it is noted.

``ActionStore`` is the only place a proposed action changes state, and only for a person: approval needs
``policy.can_approve`` plus a fresh PIN (always, by default), evidence review for high-risk drafts, and it
is refused outright for agents and service accounts and while agent code is running (agents never
receive the store, and cannot use one if they get it). High-risk drafts are approved one at a time; the
approver may edit the draft first (the original is kept and the edit audited); a rejection needs a reason.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from corsia_schemas import (
    ActionState,
    AgentResult,
    AgentTask,
    ModelStatus,
    Principal,
    ProposedAction,
    Usage,
    Verdict,
    VerdictKind,
)

from corsia_agents import policy
from corsia_agents.agents import AGENTS, Agent
from corsia_agents.audit import AuditLog
from corsia_agents.llm import LLMClient, LLMResponse
from corsia_agents.safety import DEFAULT_SAFETY, SafetyConfig
from corsia_agents.store import FhirStore
from corsia_agents.tools import _RUNNING_AGENT, BudgetExceeded, ToolGateway, current_agent
from corsia_agents.verifier import verify


@dataclass(frozen=True)
class Budget:
    max_tool_calls: int = 40
    wall_time_s: float = 20.0
    max_llm_calls: int = 3
    max_tokens: int = 32_000


DEFAULT_BUDGET = Budget()

# Model calls run here so they can be abandoned at the run's deadline (the HTTP client's own timeout
# eventually frees the thread).
_LLM_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="corsia-llm")


class _BudgetedLLM:
    """Wraps the model client for one run: counts calls and tokens, enforces budgets, audits each call
    with hashes of the prompt and output (the full text stays out of the audit chain by default)."""

    def __init__(self, inner: LLMClient, gw: ToolGateway, budget: Budget, deadline: float) -> None:
        self.inner, self.gw, self.budget, self.deadline = inner, gw, budget, deadline
        self.calls = 0
        self.failed = False
        self.usage = Usage()

    def complete(
        self, messages: list[dict], *, json_schema: dict | None = None, temperature: float = 0.0
    ) -> LLMResponse:
        self.calls += 1
        spent = self.usage.prompt_tokens + self.usage.completion_tokens
        reason = None
        if self.calls > self.budget.max_llm_calls:
            reason = f"model-call budget of {self.budget.max_llm_calls} exceeded"
        elif spent >= self.budget.max_tokens:
            reason = f"token budget of {self.budget.max_tokens} exceeded"
        elif time.monotonic() > self.deadline:
            reason = "wall-time budget exceeded"
        if reason:
            self.failed = True
            self.gw.note("llm_budget_exceeded", {"reason": reason})
            raise BudgetExceeded(reason)
        prompt_hash = _sha(json.dumps(messages, sort_keys=True, ensure_ascii=False))
        system = next((str(m.get("content", "")) for m in messages if m.get("role") == "system"), "")
        remaining = max(0.0, self.deadline - time.monotonic())
        future = _LLM_POOL.submit(
            self.inner.complete, messages, json_schema=json_schema, temperature=temperature
        )
        try:
            # Bounded by the run's remaining wall time: a slow model must not delay a rule-based alert.
            response = future.result(timeout=remaining)
        except FutureTimeout:
            self.failed = True
            future.cancel()
            self.gw.note("llm_timeout", {"waited_s": round(remaining, 3)})
            raise BudgetExceeded("model did not answer within the run's time budget") from None
        except Exception:
            self.failed = True
            raise
        self.usage = Usage(
            prompt_tokens=self.usage.prompt_tokens + response.usage.prompt_tokens,
            completion_tokens=self.usage.completion_tokens + response.usage.completion_tokens,
        )
        self.gw.note(
            "llm_call",
            {
                "prompt_id": system.splitlines()[0] if system.startswith("[prompt:") else None,
                "prompt_sha256": prompt_hash,
                "output_sha256": _sha(response.text),
                "model": response.model or getattr(self.inner, "model", None),
                "guided_json": json_schema is not None,
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
            },
        )
        return response


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _actor(agent: str, principal: Principal) -> str:
    return f"agent:{agent} for user:{principal.user_id}"


_REJECTED_NOTES = ("agent.llm_text_rejected", "agent.llm_empty", "agent.llm_output_unparsed")
MODEL_UNAVAILABLE_NOTICE = (
    "The language model was unavailable (down, slow or over budget). Any text shown comes from the "
    "deterministic rules; scores and rule-based alerts are unaffected."
)
MODEL_REJECTED_NOTICE = (
    "The language model's text failed a safety check and was not used; the deterministic text is shown."
)


def _audit_inputs(inputs: Mapping[str, Any]) -> dict[str, Any]:
    """What the run was asked, for the audit chain: scalars as-is, free text as a hash and a length."""
    out: dict[str, Any] = {}
    for key, value in inputs.items():
        if isinstance(value, str):
            out[key] = {"sha256": _sha(value), "chars": len(value)}
        elif isinstance(value, bool | int | float) or value is None:
            out[key] = value
        else:
            out[key] = {"sha256": _sha(json.dumps(value, sort_keys=True, default=str))}
    return out


def _draft_body(action: ProposedAction) -> str:
    body = action.model_dump(mode="json", exclude={"state", "decided_by", "decided_at"})
    return json.dumps(body, sort_keys=True)


def _model_status(model: _BudgetedLLM, gw: ToolGateway) -> ModelStatus:
    if model.failed:
        return "unavailable"
    if any(t.get("action") in _REJECTED_NOTES for t in gw.trace):
        return "output_rejected"
    return "used" if model.calls else "not_used"


def run_task(
    task: AgentTask,
    *,
    store: FhirStore,
    audit: AuditLog,
    llm: LLMClient,
    budget: Budget | None = None,
    agents: Mapping[str, Agent] | None = None,
    actions: ActionStore | None = None,
    ward_of: Callable[[str], str | None] | None = None,
    safety: SafetyConfig | None = None,
) -> tuple[AgentResult, Verdict]:
    """Run `task` for `task.principal`. With `actions`, proposed actions of a run that is not FAIL are
    added to the approval queue (still PROPOSED)."""
    budget = budget or DEFAULT_BUDGET
    safety = safety or (actions.safety if actions is not None else DEFAULT_SAFETY)
    registry = agents if agents is not None else AGENTS
    agent = registry.get(task.agent)
    label = f"{agent.name}@{agent.version}" if agent else task.agent
    bundle = getattr(agent, "bundle", label) if agent else "unknown"
    actor = _actor(label, task.principal)
    started = time.monotonic()
    deadline = started + budget.wall_time_s
    audit.append(
        actor=actor,
        action="agent.run.start",
        patient_key=task.patient_key,
        detail={
            "task_id": str(task.task_id),
            "intent": task.intent,
            "priority": task.priority,
            "purpose_of_use": task.purpose_of_use,
            "bundle_version": bundle,
            "inputs": _audit_inputs(task.inputs),
            "as_of": task.as_of.isoformat() if task.as_of else None,
            "budget": {
                "max_tool_calls": budget.max_tool_calls,
                "wall_time_s": budget.wall_time_s,
                "max_llm_calls": budget.max_llm_calls,
            },
        },
    )
    gw = ToolGateway(
        store,
        task.principal,
        audit,
        label,
        max_tool_calls=budget.max_tool_calls,
        deadline=deadline,
        pinned_patient=task.patient_key,
        ward_of=ward_of,
        safety=safety,
    )
    model = _BudgetedLLM(llm, gw, budget, deadline)

    def error_result(summary: str) -> AgentResult:
        return AgentResult(
            task_id=task.task_id,
            agent=task.agent,
            bundle_version=bundle,
            status="error",
            summary=summary,
            tool_trace_id=gw.trace_id,
            tokens=model.usage,
        )

    result: AgentResult
    notices: list[str] = []
    if agent is None:
        result = error_result(f"unknown agent {task.agent!r}")
        audit.append(
            actor=actor,
            action="agent.run.error",
            patient_key=task.patient_key,
            detail={"task_id": str(task.task_id), "error": "UnknownAgent", "message": result.summary},
        )
    elif task.patient_key and not policy.can_read(
        task.principal, task.patient_key, patient_ward=ward_of(task.patient_key) if ward_of else None
    ):
        result = error_result("permission denied: the principal may not read this patient")
        audit.append(
            actor=actor,
            action="agent.run.denied",
            patient_key=task.patient_key,
            detail={"task_id": str(task.task_id), "role": task.principal.role.value},
        )
    else:
        token = _RUNNING_AGENT.set(label)
        try:
            result = agent.run(task, gw, model)
            if not isinstance(result, AgentResult):
                raise TypeError(f"agent returned {type(result).__name__}, not AgentResult")
            if time.monotonic() > deadline:
                # The run finished, only late (usually a slow model). Its deterministic findings and
                # alerts stand; throwing them away would hide an alert because the model was slow.
                overrun_ms = round((time.monotonic() - deadline) * 1000)
                notices.append("The run took longer than its time budget; its results are still shown.")
                audit.append(
                    actor=actor,
                    action="agent.run.over_budget",
                    patient_key=task.patient_key,
                    detail={"task_id": str(task.task_id), "overrun_ms": overrun_ms},
                )
            result = result.model_copy(
                update={
                    # The run's identity and accounting come from the runtime, not from the agent.
                    "task_id": task.task_id,
                    "agent": task.agent,
                    "bundle_version": bundle,
                    "tool_trace_id": gw.trace_id,
                    "tokens": model.usage if model.calls else result.tokens,
                    "proposed_actions": _gateway_drafts(result, gw, audit, actor, task, safety),
                }
            )
        except Exception as exc:  # noqa: BLE001 - every failure becomes an audited error result
            result = error_result(f"{type(exc).__name__}: {exc}")
            audit.append(
                actor=actor,
                action="agent.run.error",
                patient_key=task.patient_key,
                detail={
                    "task_id": str(task.task_id),
                    "error": type(exc).__name__,
                    "message": str(exc)[:500],
                },
            )
        finally:
            _RUNNING_AGENT.reset(token)

    model_status = _model_status(model, gw)
    if model_status == "unavailable":
        notices.append(MODEL_UNAVAILABLE_NOTICE)
    elif model_status == "output_rejected":
        notices.append(MODEL_REJECTED_NOTICE)
    result = result.model_copy(update={"model_status": model_status, "notices": [*result.notices, *notices]})

    try:
        verdict = verify(result, gw.fork(f"verifier for {label}"), patient_key=task.patient_key)
    except Exception as exc:  # noqa: BLE001 - a broken verifier must hold the result, not pass it
        verdict = Verdict(
            verdict=VerdictKind.FAIL, reasons=[f"verifier error: {type(exc).__name__}"], summary_withheld=True
        )
    audit.append(
        actor=actor,
        action="agent.run.verdict",
        patient_key=task.patient_key,
        detail={
            "task_id": str(task.task_id),
            "verdict": verdict.verdict.value,
            "struck_claims": verdict.struck_claims,
            "reasons": verdict.reasons,
            "summary_withheld": verdict.summary_withheld,
        },
    )
    result = result.model_copy(
        update={
            "proposed_actions": [
                _withhold_model_text(_strip_struck(a, result, verdict), result, verdict)
                for a in result.proposed_actions
            ]
        }
    )
    queue = actions is not None and result.status == "ok" and verdict.verdict is not VerdictKind.FAIL
    for action in result.proposed_actions:
        if queue:
            assert actions is not None
            actions.add(action)
            audit.append(
                actor=actor,
                action="action.proposed",
                patient_key=action.patient_key,
                detail={
                    "task_id": str(task.task_id),
                    "action_id": str(action.action_id),
                    "kind": action.kind.value,
                    "title": action.title,
                    "risk": action.risk.value,
                    "requires_pin": action.requires_pin,
                    "rationale_struck": action.rationale_struck,
                },
            )
        elif actions is not None:
            audit.append(
                actor=actor,
                action="action.withheld",
                patient_key=action.patient_key,
                detail={
                    "task_id": str(task.task_id),
                    "action_id": str(action.action_id),
                    "kind": action.kind.value,
                    "title": action.title,
                    "reason": f"run status {result.status}, verdict {verdict.verdict.value}",
                },
            )
    audit.append(
        actor=actor,
        action="agent.run.end",
        patient_key=task.patient_key,
        detail={
            "task_id": str(task.task_id),
            "status": result.status,
            "claims": len(result.claims),
            "proposed_actions": len(result.proposed_actions),
            "tool_calls": gw.tool_calls,
            "llm_calls": model.calls,
            "model_status": result.model_status,
            "summary_source": result.summary_source,
            "elapsed_ms": round((time.monotonic() - started) * 1000),
            "tool_trace_id": gw.trace_id,
            # proves later exactly what the run returned (the output itself stays out of the chain)
            "result_sha256": _sha(result.model_dump_json()),
        },
    )
    return result, verdict


def _gateway_drafts(
    result: AgentResult,
    gw: ToolGateway,
    audit: AuditLog,
    actor: str,
    task: AgentTask,
    safety: SafetyConfig,
) -> list[ProposedAction]:
    """The agent's proposed actions that were drafted through the gateway (so policy-checked, pinned to
    the patient and audited) and left unchanged since; risk raised to the kind's floor; the PIN
    requirement follows the effective risk. Anything else is dropped and the drop audited."""
    drafted = {d.action_id: _draft_body(d) for d in gw.drafts}
    out: list[ProposedAction] = []
    seen: set[str] = set()
    for action in result.proposed_actions:
        clean = action.model_copy(
            update={
                "state": ActionState.PROPOSED,
                "decided_by": None,
                "decided_at": None,
                "decision_reason": None,
                "original_payload": None,
                "edited_by": None,
            }
        )
        reason = None
        if clean.action_id not in drafted:
            reason = "not drafted through the tool gateway"
        elif drafted[clean.action_id] != _draft_body(clean):
            reason = "changed after it was drafted"
        elif str(clean.action_id) in seen:
            reason = "duplicate"
        if reason is not None:
            audit.append(
                actor=actor,
                action="action.dropped",
                patient_key=clean.patient_key,
                detail={"task_id": str(task.task_id), "action_id": str(clean.action_id), "reason": reason},
            )
            continue
        seen.add(str(clean.action_id))
        risk = policy.effective_risk(clean, safety)
        out.append(
            clean.model_copy(
                update={
                    "risk": risk,
                    "requires_pin": policy.requires_step_up(clean.model_copy(update={"risk": risk}), safety),
                }
            )
        )
    return out


def _strip_struck(action: ProposedAction, result: AgentResult, verdict: Verdict) -> ProposedAction:
    """Remove rationale claims that the verifier struck from the run's claims (same text and sources)."""
    if not verdict.struck_claims or not action.rationale:
        return action
    struck = {
        result.claims[i].model_dump_json() for i in verdict.struck_claims if 0 <= i < len(result.claims)
    }
    kept = [c for c in action.rationale if c.model_dump_json() not in struck]
    removed = len(action.rationale) - len(kept)
    if not removed:
        return action
    return action.model_copy(
        update={"rationale": kept, "rationale_struck": action.rationale_struck + removed}
    )


WITHHELD_BODY = (
    "[AI-written text withheld: it could not be verified. See the rule and the cited sources, and write "
    "the message yourself if it is needed.]"
)


def _withhold_model_text(action: ProposedAction, result: AgentResult, verdict: Verdict) -> ProposedAction:
    """When the verifier withheld a model-written summary, the same text must not reach a person through
    a drafted message body either."""
    if not (verdict.summary_withheld and result.summary_source == "model"):
        return action
    body = action.payload.get("body")
    if not isinstance(body, str) or not body.strip() or body.strip() not in result.summary:
        return action
    return action.model_copy(
        update={"payload": {**action.payload, "body": WITHHELD_BODY, "ai_text_withheld": True}}
    )


class ActionStore:
    """The approval gate. In memory and thread-safe; returned actions are copies."""

    def __init__(self, safety: SafetyConfig | None = None) -> None:
        self._lock = threading.Lock()
        self._actions: dict[UUID, ProposedAction] = {}
        self.safety = safety or DEFAULT_SAFETY

    def add(self, a: ProposedAction) -> None:
        if a.state is not ActionState.PROPOSED or a.decided_by is not None:
            raise ValueError("only undecided PROPOSED actions can enter the approval queue")
        # The queue applies the risk floor and step-up rule itself too (defence in depth).
        risk = policy.effective_risk(a, self.safety)
        a = a.model_copy(
            update={
                "risk": risk,
                "requires_pin": policy.requires_step_up(a.model_copy(update={"risk": risk}), self.safety),
            }
        )
        with self._lock:
            if a.action_id in self._actions:
                raise ValueError(f"action {a.action_id} is already queued")
            self._actions[a.action_id] = a.model_copy(deep=True)

    def get(self, action_id: UUID) -> ProposedAction:
        with self._lock:
            return self._actions[action_id].model_copy(deep=True)

    def list(self, *, principal: Principal, state: ActionState | None = None) -> list[ProposedAction]:
        """Actions this person may see (patient-level actions need read access to the patient)."""
        with self._lock:
            items = list(self._actions.values())
        return [
            a.model_copy(deep=True)
            for a in items
            if (state is None or a.state is state)
            and a.patient_key is not None
            and policy.can_read(principal, a.patient_key)
        ]

    def approve(
        self,
        action_id: UUID,
        *,
        principal: Principal,
        pin_ok: bool,
        audit: AuditLog,
        evidence_viewed: bool = False,
        edited_payload: dict[str, Any] | None = None,
        note: str | None = None,
    ) -> ProposedAction:
        """A person approves one draft. `edited_payload` replaces the AI's payload (the original is kept
        on the action and the change audited). High-risk drafts need `evidence_viewed`."""
        return self._decide(
            action_id,
            principal,
            audit,
            approve=True,
            pin_ok=pin_ok,
            reason=(note or "").strip() or None,
            evidence_viewed=evidence_viewed,
            edited_payload=edited_payload,
        )

    def approve_batch(
        self, action_ids: list[UUID], *, principal: Principal, pin_ok: bool, audit: AuditLog
    ) -> list[ProposedAction]:
        """Approve several low-risk drafts with one step-up. All or nothing: if any of them is above the
        batch ceiling (high-risk drafts are always reviewed one at a time) nothing is approved."""
        ids = list(dict.fromkeys(action_ids))
        if not ids:
            raise ValueError("no actions given")
        with self._lock:
            missing = [i for i in ids if i not in self._actions]
            items = [self._actions[i] for i in ids if i in self._actions]
        if missing:
            raise KeyError(f"no action {missing[0]}")
        too_risky = [a for a in items if not policy.may_batch_approve(a, self.safety)]
        if too_risky:
            audit.append(
                actor=f"user:{principal.user_id}",
                action="action.approve_batch.denied",
                patient_key=too_risky[0].patient_key,
                detail={
                    "action_ids": [str(i) for i in ids],
                    "reason": "contains drafts that must be reviewed individually",
                    "individual_review": [str(a.action_id) for a in too_risky],
                },
            )
            raise PermissionError(
                f"{len(too_risky)} of these drafts must be reviewed and approved one at a time"
            )
        # Check every action before deciding any, so a refusal leaves the queue untouched.
        for a in items:
            denial = self._denial(a, principal, approve=True, pin_ok=pin_ok, evidence_viewed=True)
            if denial is not None:
                raise PermissionError(f"{a.action_id}: {denial}")
        batch_id = _sha("|".join(str(i) for i in ids))[:16]
        return [
            self._decide(i, principal, audit, approve=True, pin_ok=pin_ok, reason=None, batch_id=batch_id)
            for i in ids
        ]

    def reject(
        self,
        action_id: UUID,
        *,
        principal: Principal,
        reason: str,
        audit: AuditLog,
        pin_ok: bool = False,
    ) -> ProposedAction:
        """A person rejects (dismisses) a draft. A reason is always required; it is recorded for quality
        review and shown to the next reader, and never counted against the clinician."""
        if not reason or not reason.strip():
            raise ValueError("a rejection needs a reason")
        return self._decide(action_id, principal, audit, approve=False, pin_ok=pin_ok, reason=reason.strip())

    def _denial(
        self,
        action: ProposedAction,
        principal: Principal,
        *,
        approve: bool,
        pin_ok: bool,
        evidence_viewed: bool,
        edited: bool = False,
    ) -> str | None:
        verb = "approve" if approve else "reject"
        running = current_agent()
        if running is not None:
            return f"agents cannot {verb} actions (called inside agent {running})"
        if policy.is_service_account(principal):
            return f"agents and service accounts cannot {verb} actions"
        if action.state is not ActionState.PROPOSED:
            return f"action is already {action.state.value}"
        if approve and not policy.can_approve(principal, action):
            return f"{principal.role.value} may not approve this {action.kind.value}"
        if not approve and not policy.can_reject(principal, action):
            return f"{principal.role.value} may not reject this {action.kind.value}"
        if approve and policy.requires_step_up(action, self.safety) and not pin_ok:
            return "PIN confirmation required"
        if not approve and policy.reject_requires_step_up(action, self.safety) and not pin_ok:
            return "PIN confirmation required to dismiss a high-risk draft"
        if approve and policy.requires_evidence_ack(action, self.safety) and not evidence_viewed:
            return "review the evidence before approving a high-risk draft (evidence_viewed)"
        if edited and not self.safety.allow_edit_before_approve:
            return "editing drafts before approval is switched off"
        return None

    def _decide(
        self,
        action_id: UUID,
        principal: Principal,
        audit: AuditLog,
        *,
        approve: bool,
        pin_ok: bool,
        reason: str | None,
        evidence_viewed: bool = False,
        edited_payload: dict[str, Any] | None = None,
        batch_id: str | None = None,
    ) -> ProposedAction:
        verb = "approve" if approve else "reject"
        actor = f"user:{principal.user_id}"
        with self._lock:
            action = self._actions.get(action_id)
            if action is None:
                raise KeyError(f"no action {action_id}")
            edited = approve and edited_payload is not None and edited_payload != action.payload
            detail: dict[str, Any] = {
                "action_id": str(action_id),
                "kind": action.kind.value,
                "title": action.title,
                "risk": action.risk.value,
            }
            running = current_agent()
            if running is not None:
                actor = f"agent:{running} for user:{principal.user_id}"
            denial = self._denial(
                action,
                principal,
                approve=approve,
                pin_ok=pin_ok,
                evidence_viewed=evidence_viewed or batch_id is not None,
                edited=edited,
            )
            if denial is not None:
                audit.append(
                    actor=actor,
                    action=f"action.{verb}.denied",
                    patient_key=action.patient_key,
                    detail={**detail, "reason": denial},
                )
                raise PermissionError(denial)
            update: dict[str, Any] = {
                "state": ActionState.APPROVED if approve else ActionState.REJECTED,
                "decided_by": principal.user_id,
                "decided_at": datetime.now(UTC),
                "decision_reason": reason,
            }
            if edited:
                assert edited_payload is not None
                update |= {
                    "payload": dict(edited_payload),
                    "original_payload": action.payload,
                    "edited_by": principal.user_id,
                }
                detail["edit"] = _payload_diff(action.payload, edited_payload)
            decided = action.model_copy(update=update)
            self._actions[action_id] = decided
            audit.append(
                actor=actor,
                action="action.approved" if approve else "action.rejected",
                patient_key=action.patient_key,
                detail={
                    **detail,
                    "pin_confirmed": bool(pin_ok),
                    "evidence_viewed": bool(evidence_viewed) if approve else None,
                    "edited": edited,
                    "batch_id": batch_id,
                    "reason": reason,
                },
            )
            return decided.model_copy(deep=True)


def _payload_diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """Top-level keys the approver changed, with old and new values (the audit store holds PHI anyway)."""
    keys = sorted(set(before) | set(after))
    changed = {k: {"from": before.get(k), "to": after.get(k)} for k in keys if before.get(k) != after.get(k)}
    return {
        "changed": changed,
        "original_sha256": _sha(json.dumps(before, sort_keys=True, default=str)),
        "edited_sha256": _sha(json.dumps(after, sort_keys=True, default=str)),
    }
