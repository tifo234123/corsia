"""Orchestrator: runs one agent task inside budgets, verifies it, audits every step; plus the approval gate.

``run_task`` never raises for an agent failure: exceptions become an AgentResult with status "error"
(audited). Budgets are enforced at every tool call and model call (cooperative: the run stops at its
next step once a budget is spent).

``ActionStore`` is the only place a proposed action changes state, and only for a person: approval needs
``policy.can_approve`` plus a fresh PIN when the action requires one, and it is refused outright while
agent code is running (agents never receive the store, and cannot use one if they get it).
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from corsia_schemas import (
    ActionState,
    AgentResult,
    AgentTask,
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


class _BudgetedLLM:
    """Wraps the model client for one run: counts calls and tokens, enforces budgets, audits each call
    with hashes of the prompt and output (the full text stays out of the audit chain by default)."""

    def __init__(self, inner: LLMClient, gw: ToolGateway, budget: Budget, deadline: float) -> None:
        self.inner, self.gw, self.budget, self.deadline = inner, gw, budget, deadline
        self.calls = 0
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
            self.gw.note("llm_budget_exceeded", {"reason": reason})
            raise BudgetExceeded(reason)
        prompt_hash = _sha(json.dumps(messages, sort_keys=True, ensure_ascii=False))
        system = next((str(m.get("content", "")) for m in messages if m.get("role") == "system"), "")
        response = self.inner.complete(messages, json_schema=json_schema, temperature=temperature)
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
) -> tuple[AgentResult, Verdict]:
    """Run `task` for `task.principal`. With `actions`, proposed actions of a run that is not FAIL are
    added to the approval queue (still PROPOSED)."""
    budget = budget or DEFAULT_BUDGET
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
                raise BudgetExceeded("wall-time budget exceeded")
            # The run's identity and accounting come from the runtime, not from the agent.
            result = result.model_copy(
                update={
                    "task_id": task.task_id,
                    "agent": task.agent,
                    "tool_trace_id": gw.trace_id,
                    "tokens": model.usage if model.calls else result.tokens,
                    # whatever the agent built, its actions are drafts
                    "proposed_actions": [
                        a.model_copy(
                            update={"state": ActionState.PROPOSED, "decided_by": None, "decided_at": None}
                        )
                        for a in result.proposed_actions
                    ],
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

    try:
        verdict = verify(result, gw.fork(f"verifier for {label}"), patient_key=task.patient_key)
    except Exception as exc:  # noqa: BLE001 - a broken verifier must hold the result, not pass it
        verdict = Verdict(verdict=VerdictKind.FAIL, reasons=[f"verifier error: {type(exc).__name__}"])
    audit.append(
        actor=actor,
        action="agent.run.verdict",
        patient_key=task.patient_key,
        detail={
            "task_id": str(task.task_id),
            "verdict": verdict.verdict.value,
            "struck_claims": verdict.struck_claims,
            "reasons": verdict.reasons,
        },
    )
    if actions is not None and result.status == "ok" and verdict.verdict is not VerdictKind.FAIL:
        for action in result.proposed_actions:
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
            "elapsed_ms": round((time.monotonic() - started) * 1000),
            "tool_trace_id": gw.trace_id,
        },
    )
    return result, verdict


class ActionStore:
    """The approval gate. In memory and thread-safe; returned actions are copies."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._actions: dict[UUID, ProposedAction] = {}

    def add(self, a: ProposedAction) -> None:
        if a.state is not ActionState.PROPOSED or a.decided_by is not None:
            raise ValueError("only undecided PROPOSED actions can enter the approval queue")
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
        self, action_id: UUID, *, principal: Principal, pin_ok: bool, audit: AuditLog
    ) -> ProposedAction:
        return self._decide(action_id, principal, audit, approve=True, pin_ok=pin_ok, reason=None)

    def reject(
        self, action_id: UUID, *, principal: Principal, reason: str, audit: AuditLog
    ) -> ProposedAction:
        if not reason or not reason.strip():
            raise ValueError("a rejection needs a reason")
        return self._decide(action_id, principal, audit, approve=False, pin_ok=True, reason=reason.strip())

    def _decide(
        self,
        action_id: UUID,
        principal: Principal,
        audit: AuditLog,
        *,
        approve: bool,
        pin_ok: bool,
        reason: str | None,
    ) -> ProposedAction:
        verb = "approve" if approve else "reject"
        actor = f"user:{principal.user_id}"
        with self._lock:
            action = self._actions.get(action_id)
            if action is None:
                raise KeyError(f"no action {action_id}")
            detail: dict[str, Any] = {
                "action_id": str(action_id),
                "kind": action.kind.value,
                "title": action.title,
            }
            denial = None
            running = current_agent()
            if running is not None:
                denial = f"agents cannot {verb} actions (called inside agent {running})"
                actor = f"agent:{running} for user:{principal.user_id}"
            elif principal.user_id.startswith("agent:"):
                denial = f"agents cannot {verb} actions"
            elif action.state is not ActionState.PROPOSED:
                denial = f"action is already {action.state.value}"
            elif approve and not policy.can_approve(principal, action):
                denial = f"{principal.role.value} may not approve this {action.kind.value}"
            elif not approve and not policy.can_reject(principal, action):
                denial = f"{principal.role.value} may not reject this {action.kind.value}"
            elif approve and action.requires_pin and not pin_ok:
                denial = "PIN confirmation required"
            if denial is not None:
                audit.append(
                    actor=actor,
                    action=f"action.{verb}.denied",
                    patient_key=action.patient_key,
                    detail={**detail, "reason": denial},
                )
                raise PermissionError(denial)
            decided = action.model_copy(
                update={
                    "state": ActionState.APPROVED if approve else ActionState.REJECTED,
                    "decided_by": principal.user_id,
                    "decided_at": datetime.now(UTC),
                }
            )
            self._actions[action_id] = decided
            audit.append(
                actor=actor,
                action="action.approved" if approve else "action.rejected",
                patient_key=action.patient_key,
                detail={**detail, "pin_confirmed": bool(pin_ok) if approve else None, "reason": reason},
            )
            return decided.model_copy(deep=True)
