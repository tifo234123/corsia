"""ToolGateway: the only way an agent touches data.

Every call is (1) counted against the run's budget, (2) checked against policy for the principal the
agent acts for, and (3) written to the audit log, denials included. An agent has no other handle on
the store, the audit log or the approval gate.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from contextvars import ContextVar
from datetime import datetime
from typing import Any

from corsia_schemas import ActionState, Principal, ProposedAction

from corsia_agents import policy
from corsia_agents.audit import AuditLog
from corsia_agents.fhir import normalize_patient, parse_ref, patient_key_of
from corsia_agents.safety import DEFAULT_SAFETY, SafetyConfig
from corsia_agents.store import FhirStore, version_ref

# Set while agent code runs (by the gateway's owner, the orchestrator). The approval gate refuses
# to act inside it, so an agent can never approve or reject an action, whatever objects it holds.
_RUNNING_AGENT: ContextVar[str | None] = ContextVar("corsia_running_agent", default=None)


def current_agent() -> str | None:
    return _RUNNING_AGENT.get()


class BudgetExceeded(RuntimeError):
    """The run used up its tool-call budget or its wall time."""


def _default_calc_runner(name: str, **inputs: Any) -> Any:
    import corsia_scores  # imported lazily: the score engine is a separate package

    return corsia_scores.run(name, **inputs)


class ToolGateway:
    def __init__(
        self,
        store: FhirStore,
        principal: Principal,
        audit: AuditLog,
        agent: str,
        *,
        max_tool_calls: int | None = None,
        deadline: float | None = None,
        pinned_patient: str | None = None,
        ward_of: Callable[[str], str | None] | None = None,
        calc_runner: Callable[..., Any] | None = None,
        calc_runs: dict[str, Any] | None = None,
        trace_id: str | None = None,
        safety: SafetyConfig | None = None,
    ) -> None:
        """`deadline` is a time.monotonic() value; `pinned_patient` restricts the session to one patient
        (plan P5); `ward_of` resolves a patient's ward for the other-team read rule."""
        self.store = store
        self.principal = principal
        self.audit = audit
        self.agent = agent
        self.max_tool_calls = max_tool_calls
        self.deadline = deadline
        self.pinned_patient = normalize_patient(pinned_patient) if pinned_patient else None
        self._ward_of = ward_of
        self._calc_runner = calc_runner or _default_calc_runner
        self.calc_runs: dict[str, Any] = calc_runs if calc_runs is not None else {}
        self.drafts: list[ProposedAction] = []
        self.tool_calls = 0
        self.trace_id = trace_id or f"trace:{uuid.uuid4().hex}"
        self.trace: list[dict[str, Any]] = []
        self.safety = safety or DEFAULT_SAFETY

    @property
    def actor(self) -> str:
        return f"agent:{self.agent} for user:{self.principal.user_id}"

    def fork(
        self, agent: str, *, max_tool_calls: int | None = None, deadline: float | None = None
    ) -> ToolGateway:
        """A gateway for another step of the same run (e.g. the verifier): same principal, pin, store and
        calc runs, its own budget."""
        return ToolGateway(
            self.store,
            self.principal,
            self.audit,
            agent,
            max_tool_calls=max_tool_calls,
            deadline=deadline,
            pinned_patient=self.pinned_patient,
            ward_of=self._ward_of,
            calc_runner=self._calc_runner,
            calc_runs=self.calc_runs,
            trace_id=self.trace_id,
            safety=self.safety,
        )

    # -- internals ----------------------------------------------------------------------------------

    def _audit(self, action: str, patient_key: str | None, detail: dict[str, Any]) -> None:
        detail = {"trace_id": self.trace_id, **detail}
        self.audit.append(actor=self.actor, action=action, patient_key=patient_key, detail=detail)
        self.trace.append({"action": action, "patient_key": patient_key, **detail})

    def _spend(self, tool: str, patient_key: str | None) -> None:
        self.tool_calls += 1
        reason = None
        if self.max_tool_calls is not None and self.tool_calls > self.max_tool_calls:
            reason = f"tool-call budget of {self.max_tool_calls} exceeded"
        elif self.deadline is not None and time.monotonic() > self.deadline and tool != "draft.create":
            # Drafting is local and cheap: a run that is late (usually a slow model) must still be able to
            # draft the alert its rules raised. Drafts still count against the tool-call budget.
            reason = "wall-time budget exceeded"
        if reason:
            self._audit("tool.budget_exceeded", patient_key, {"tool": tool, "reason": reason})
            raise BudgetExceeded(reason)

    def _deny(self, tool: str, patient_key: str | None, reason: str, detail: dict[str, Any]) -> None:
        self._audit("tool.denied", patient_key, {"tool": tool, "reason": reason, **detail})
        raise PermissionError(f"{tool} denied: {reason}")

    def _check_read(self, tool: str, patient_key: str, detail: dict[str, Any]) -> None:
        if self.pinned_patient is not None and patient_key != self.pinned_patient:
            self._deny(tool, patient_key, "session is pinned to another patient", detail)
        ward = self._ward_of(patient_key) if self._ward_of else None
        if not policy.can_read(self.principal, patient_key, patient_ward=ward):
            self._deny(tool, patient_key, f"{self.principal.role.value} may not read this patient", detail)

    # -- tools --------------------------------------------------------------------------------------

    def fhir_search(
        self, resource_type: str, *, patient: str, code: str | None = None, since: datetime | None = None
    ) -> list[dict]:
        patient_key = normalize_patient(patient)
        detail: dict[str, Any] = {
            "tool": "fhir.search",
            "resource_type": resource_type,
            "code": code,
            "since": since.isoformat() if since else None,
        }
        self._spend("fhir.search", patient_key)
        self._check_read("fhir.search", patient_key, detail)
        results = self.store.search(resource_type, patient=patient_key, code=code, since=since)
        self._audit(
            "tool.fhir_search",
            patient_key,
            {**detail, "count": len(results), "refs": [version_ref(r) for r in results]},
        )
        return results

    def fhir_get(self, ref: str) -> dict | None:
        detail: dict[str, Any] = {"tool": "fhir.get", "ref": ref}
        self._spend("fhir.get", None)
        try:
            parse_ref(ref)
        except ValueError:
            self._audit("tool.fhir_get", None, {**detail, "found": False, "error": "malformed reference"})
            return None
        resource = self.store.get(ref)
        if resource is None:
            self._audit("tool.fhir_get", None, {**detail, "found": False})
            return None
        patient_key = patient_key_of(resource)
        if patient_key is not None:
            self._check_read("fhir.get", patient_key, detail)
        elif self.principal.role.value == "director":
            self._deny("fhir.get", None, "director has no record-level access", detail)
        self._audit("tool.fhir_get", patient_key, {**detail, "found": True, "version": version_ref(resource)})
        return resource

    def calc(self, name: str, **inputs: Any) -> Any:
        """Run a deterministic score-engine calculation (no authZ resource: pure compute)."""
        self._spend("calc", self.pinned_patient)
        safe_inputs = {k: v for k, v in inputs.items() if k != "input_refs"}
        try:
            run = self._calc_runner(name, **inputs)
        except (KeyError, ValueError) as exc:
            self._audit(
                "tool.calc_error",
                self.pinned_patient,
                {"tool": "calc", "name": name, "inputs": safe_inputs, "error": str(exc)},
            )
            raise
        self.calc_runs[run.run_id] = run
        self._audit(
            "tool.calc",
            self.pinned_patient,
            {
                "tool": "calc",
                "name": run.name,
                "version": run.version,
                "run_id": run.run_id,
                "inputs": run.inputs,
                "output": run.output,
                "input_refs": [r.ref for r in run.input_refs],
            },
        )
        return run

    def calc_run(self, run_id: str) -> Any | None:
        """A calc run made earlier in this run (used by the verifier). Not a data access."""
        return self.calc_runs.get(run_id)

    def draft(self, action: ProposedAction) -> ProposedAction:
        """Store a draft. It is always PROPOSED and undecided: an agent cannot pre-approve anything."""
        detail: dict[str, Any] = {"tool": "draft.create", "kind": action.kind.value, "title": action.title}
        self._spend("draft.create", action.patient_key)
        if self.pinned_patient is not None and action.patient_key != self.pinned_patient:
            self._deny(
                "draft.create", action.patient_key, "draft is for a patient outside this session", detail
            )
        if not policy.can_draft(self.principal, action.patient_key):
            self._deny(
                "draft.create",
                action.patient_key,
                f"{self.principal.role.value} may not draft for this patient",
                detail,
            )
        stored = action.model_copy(
            deep=True,
            update={
                "state": ActionState.PROPOSED,
                "decided_by": None,
                "decided_at": None,
                "decision_reason": None,
                "original_payload": None,
                "edited_by": None,
                "rationale_struck": 0,
            },
        )
        self.drafts.append(stored)
        self._audit(
            "tool.draft",
            action.patient_key,
            {
                **detail,
                "action_id": str(stored.action_id),
                "risk": stored.risk.value,
                "requires_pin": stored.requires_pin,
            },
        )
        return stored.model_copy(deep=True)

    def note(self, event: str, detail: dict[str, Any] | None = None) -> None:
        """Record an agent-side event (e.g. 'dropped uncited claim') in the audit log. Not budgeted."""
        self._audit(f"agent.{event}", self.pinned_patient, detail or {})
