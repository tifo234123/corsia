"""Shared state and FastAPI dependencies: who is calling, and the policy guards every route uses.

Every patient-scoped route calls one of the ``require_*`` guards, which ask corsia_agents.policy and
audit the denial before raising 403. The guards are the only place the BFF turns policy into HTTP.
"""

from __future__ import annotations

import hmac
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Annotated, Any
from uuid import UUID

from corsia_agents import policy
from corsia_agents.audit import AuditLog
from corsia_agents.feedback import DisagreementStore
from corsia_agents.llm import LLMClient
from corsia_agents.orchestrator import ActionStore
from corsia_agents.store import FhirStore
from corsia_schemas import AgentResult, Principal, ProposedAction, Role, Verdict
from fastapi import Depends, HTTPException, Request, status

from corsia_bff.auth import Authenticator
from corsia_bff.chart import WardIndex
from corsia_bff.events import EventBus
from corsia_bff.settings import Settings


class PinGate:
    """Dev step-up PIN check. Constant-time compare, lockout after repeated failures.

    The PIN is never stored beyond settings, never logged and never written to the audit log.
    """

    def __init__(self, pins: dict[str, str], *, max_failures: int, lockout_seconds: int) -> None:
        self._pins = pins
        self._max = max_failures
        self._window = lockout_seconds
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def locked(self, user_id: str) -> bool:
        with self._lock:
            q = self._failures[user_id]
            now = time.monotonic()
            while q and now - q[0] > self._window:
                q.popleft()
            return len(q) >= self._max

    def check(self, user_id: str, pin: str | None) -> bool:
        expected = self._pins.get(user_id)
        ok = bool(expected) and pin is not None and hmac.compare_digest(pin.encode(), expected.encode())
        with self._lock:
            if ok:
                self._failures[user_id].clear()
            else:
                self._failures[user_id].append(time.monotonic())
        return ok

    def __repr__(self) -> str:  # never show the PINs
        return f"PinGate(users={len(self._pins)})"


@dataclass
class ActionMeta:
    """What the inbox shows next to an action: which run proposed it and how that run verified."""

    agent: str
    task_id: str
    verdict: str
    run_status: str


@dataclass(frozen=True)
class RunRecord:
    """A finished agent run, kept so clinicians can refer to it (e.g. to record disagreement)."""

    result: AgentResult
    verdict: Verdict
    patient_key: str
    requested_by: str


MAX_KEPT_RUNS = 2000
UNRESOLVED_WARD = "__unresolved__"


@dataclass
class AppState:
    settings: Settings
    store: FhirStore
    audit: AuditLog
    actions: ActionStore
    llm: LLMClient
    bus: EventBus
    ward: WardIndex
    authenticator: Authenticator
    pins: PinGate
    action_meta: dict[UUID, ActionMeta] = field(default_factory=dict)
    runs: dict[UUID, RunRecord] = field(default_factory=dict)
    disagreements: DisagreementStore = field(default_factory=DisagreementStore)

    def ward_of(self, patient_key: str) -> str | None:
        """The patient's ward for the read policy. Unresolved fails closed unless configured otherwise:
        a patient with no current bed is then visible to their care team only."""
        ward = self.ward.ward_of(patient_key)
        if ward is None and not self.settings.unresolved_ward_read:
            return UNRESOLVED_WARD
        return ward

    def keep_run(self, record: RunRecord) -> None:
        self.runs[record.result.task_id] = record
        while len(self.runs) > MAX_KEPT_RUNS:
            self.runs.pop(next(iter(self.runs)))


def get_state(request: Request) -> AppState:
    return request.app.state.corsia


State = Annotated[AppState, Depends(get_state)]


def get_principal(request: Request, state: State) -> Principal:
    principal = state.authenticator.authenticate(request)
    if principal is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "not authenticated",
            headers={"WWW-Authenticate": 'Corsia-Dev realm="corsia", header="X-Corsia-User"'},
        )
    return principal


Caller = Annotated[Principal, Depends(get_principal)]


def actor(p: Principal) -> str:
    return f"user:{p.user_id}"


def deny(
    state: AppState,
    p: Principal,
    what: str,
    patient_key: str | None,
    reason: str,
    detail: dict[str, Any] | None = None,
) -> HTTPException:
    state.audit.append(
        actor=actor(p),
        action="access.denied",
        patient_key=patient_key,
        detail={"what": what, "reason": reason, "role": p.role.value, **(detail or {})},
    )
    return HTTPException(status.HTTP_403_FORBIDDEN, reason)


def require_patient_level(state: AppState, p: Principal, what: str) -> None:
    """Patient-level endpoints: the director never gets past this (aggregate views only)."""
    if p.role is Role.DIRECTOR:
        raise deny(state, p, what, None, "patient-level data is not available to this role")


def require_read(state: AppState, p: Principal, patient_key: str, what: str) -> None:
    require_patient_level(state, p, what)
    if not policy.can_read(p, patient_key, patient_ward=state.ward_of(patient_key)):
        raise deny(state, p, what, patient_key, "not permitted to read this patient")


def require_draft(state: AppState, p: Principal, patient_key: str, what: str) -> None:
    require_read(state, p, patient_key, what)
    if not policy.can_draft(p, patient_key):
        raise deny(state, p, what, patient_key, "read-only: not in this patient's care team")


def can_read(state: AppState, p: Principal, patient_key: str | None) -> bool:
    if patient_key is None or p.role is Role.DIRECTOR:
        return False
    return policy.can_read(p, patient_key, patient_ward=state.ward_of(patient_key))


def require_approve(state: AppState, p: Principal, action: ProposedAction) -> None:
    if not policy.can_approve(p, action):
        raise deny(
            state,
            p,
            "action.approve",
            action.patient_key,
            f"{p.role.value} may not approve this {action.kind.value}",
            {"action_id": str(action.action_id)},
        )


def require_reject(state: AppState, p: Principal, action: ProposedAction) -> None:
    if not policy.can_reject(p, action):
        raise deny(
            state,
            p,
            "action.reject",
            action.patient_key,
            f"{p.role.value} may not reject this {action.kind.value}",
            {"action_id": str(action.action_id)},
        )


def require_agent_enabled(state: AppState, p: Principal, agent: str, patient_key: str | None) -> None:
    """Kill switch: an agent switched off answers 503 with an explicit 'AI unavailable' state."""
    if state.settings.agent_enabled(agent):
        return
    state.audit.append(
        actor=actor(p),
        action="agent.run.disabled",
        patient_key=patient_key,
        detail={"agent": agent},
    )
    raise HTTPException(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        {
            "ai_status": "disabled",
            "agent": agent,
            "message": f"The AI agent {agent!r} is switched off. Deterministic scores and rule-based "
            "alerts are not affected; use the chart directly.",
        },
    )
