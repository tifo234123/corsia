"""Clinician disagreement with AI output (docs/safety/human-decisions.md §3).

Any clinician who can read the patient may record "I disagree" with an AI claim, summary or proposed
action, with a reason. The record is audited, kept with the AI text it refers to, and shown to the next
reader of that patient's AI output. It is never scored against the clinician: disagreements feed the
monthly AI quality review (plan/02 §6), not performance metrics. Nothing here edits or hides the original
AI output or the chart; it adds a human voice next to it.
"""

from __future__ import annotations

import threading
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from corsia_schemas import Disagreement, DisagreementTarget, Principal

from corsia_agents import policy
from corsia_agents.audit import AuditLog
from corsia_agents.tools import current_agent


class DisagreementStore:
    """In memory and thread-safe. Records are immutable; there is no delete."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: list[Disagreement] = []

    def record(
        self,
        *,
        principal: Principal,
        patient_key: str,
        target: DisagreementTarget,
        ai_text: str,
        reason: str,
        audit: AuditLog,
        task_id: UUID | None = None,
        action_id: UUID | None = None,
        agent: str | None = None,
        bundle_version: str | None = None,
        claim_index: int | None = None,
        patient_ward: str | None = None,
    ) -> Disagreement:
        reason = (reason or "").strip()
        if not reason:
            raise ValueError("say briefly why you disagree")
        if current_agent() is not None or policy.is_service_account(principal):
            raise PermissionError("only a person can record disagreement")
        if not policy.can_disagree(principal, patient_key, patient_ward=patient_ward):
            raise PermissionError("not permitted to read this patient")
        item = Disagreement(
            patient_key=patient_key,
            task_id=task_id,
            action_id=action_id,
            agent=agent,
            bundle_version=bundle_version,
            target=target,
            claim_index=claim_index,
            ai_text=ai_text,
            reason=reason,
            user_id=principal.user_id,
            role=principal.role,
            at=datetime.now(UTC),
        )
        detail: dict[str, Any] = {
            "disagreement_id": str(item.disagreement_id),
            "target": target,
            "task_id": str(task_id) if task_id else None,
            "action_id": str(action_id) if action_id else None,
            "agent": agent,
            "bundle_version": bundle_version,
            "claim_index": claim_index,
            "ai_text": ai_text,
            "reason": reason,
        }
        audit.append(
            actor=f"user:{principal.user_id}",
            action="ai.disagreement.recorded",
            patient_key=patient_key,
            detail=detail,
        )
        with self._lock:
            self._items.append(item)
        return item

    def for_patient(self, patient_key: str) -> list[Disagreement]:
        with self._lock:
            return [d for d in self._items if d.patient_key == patient_key]

    def for_action(self, action_id: UUID) -> list[Disagreement]:
        with self._lock:
            return [d for d in self._items if d.action_id == action_id]
