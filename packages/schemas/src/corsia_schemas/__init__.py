"""Shared contracts for every Corsia service and agent (plan/01-architecture.md §3.2).

Rules encoded here, not just documented:
- a `fact` or `calculation` claim must carry at least one citation;
- a `calculation` claim must cite a `calc` run (the model never does clinical arithmetic);
- proposed actions are never executed by an agent: they only move to `approved` through a person.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

Priority = Literal["p0", "p1", "p2", "p3"]
PurposeOfUse = Literal["TREAT", "ETREAT", "HOPERAT", "PAYMENT", "QUALITY"]


class Role(StrEnum):
    DOCTOR = "doctor"
    NURSE = "nurse"
    PHARMACIST = "pharmacist"
    DIRECTOR = "director"


class Principal(BaseModel):
    """The person an agent acts for. An agent never sees more than this principal can."""

    model_config = ConfigDict(frozen=True)

    user_id: str
    display_name: str
    role: Role
    ward: str
    care_team_patients: frozenset[str] = frozenset()
    """Patient keys this person treats. Read access outside it is read-only or denied by policy."""


class SourceKind(StrEnum):
    FHIR = "fhir"  # FHIR resource version: Observation/123/_history/4
    CALC = "calc"  # deterministic score-engine run id
    RAG = "rag"  # guideline / formulary passage id
    DOCUMENT = "document"  # region of an ingested document (page, bbox)


class SourceRef(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: SourceKind
    ref: str
    """e.g. 'Observation/obs-lactate-3/_history/1', 'calc:news2:9f2c…', 'rag:sepsis-guideline#4.2'."""
    label: str | None = None


class ClaimKind(StrEnum):
    FACT = "fact"
    INTERPRETATION = "interpretation"
    RECOMMENDATION = "recommendation"
    CALCULATION = "calculation"


class Confidence(StrEnum):
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"


class Claim(BaseModel):
    text: str
    kind: ClaimKind
    citations: list[SourceRef] = Field(default_factory=list)
    confidence: Confidence = Confidence.MODERATE

    @model_validator(mode="after")
    def _cited(self) -> Claim:
        if self.kind in (ClaimKind.FACT, ClaimKind.CALCULATION) and not self.citations:
            raise ValueError(f"{self.kind.value} claim without a citation: {self.text!r}")
        if self.kind is ClaimKind.CALCULATION and not any(c.kind is SourceKind.CALC for c in self.citations):
            raise ValueError(f"calculation claim must cite a calc run: {self.text!r}")
        return self


class AgentTask(BaseModel):
    task_id: UUID = Field(default_factory=uuid4)
    agent: str
    intent: str
    priority: Priority = "p2"
    patient_key: str | None = None
    timeline_version: int | None = None
    principal: Principal
    purpose_of_use: PurposeOfUse = "TREAT"
    inputs: dict[str, Any] = Field(default_factory=dict)
    deadline: datetime | None = None


class ActionKind(StrEnum):
    ORDER = "order"  # lab / imaging / medication order
    NOTE = "note"  # progress note, discharge letter, handover
    MESSAGE = "message"  # message or page to a person or team
    TASK = "task"  # ward task list entry
    FILE_RESULT = "file_result"  # file structured values from a document into the record


class ActionState(StrEnum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"


class Risk(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ProposedAction(BaseModel):
    """A draft. Agents create these; only a person can approve them (the approval gate)."""

    action_id: UUID = Field(default_factory=uuid4)
    kind: ActionKind
    title: str
    patient_key: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    rationale: list[Claim] = Field(default_factory=list)
    risk: Risk = Risk.MEDIUM
    requires_pin: bool = True
    state: ActionState = ActionState.PROPOSED
    decided_by: str | None = None
    decided_at: datetime | None = None


class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0


ResultStatus = Literal["ok", "insufficient_data", "abstain", "error"]


class AgentResult(BaseModel):
    task_id: UUID
    agent: str
    bundle_version: str
    status: ResultStatus
    summary: str = ""
    claims: list[Claim] = Field(default_factory=list)
    proposed_actions: list[ProposedAction] = Field(default_factory=list)
    missing_data: list[str] = Field(default_factory=list)
    tool_trace_id: str | None = None
    tokens: Usage = Field(default_factory=Usage)


class VerdictKind(StrEnum):
    PASS = "pass"
    PARTIAL = "partial"
    FAIL = "fail"


class Verdict(BaseModel):
    verdict: VerdictKind
    struck_claims: list[int] = Field(default_factory=list)
    """Indexes of claims removed because their sources did not support them."""
    reasons: list[str] = Field(default_factory=list)


class AuditEvent(BaseModel):
    """One append-only, hash-chained audit record."""

    seq: int
    at: datetime
    actor: str
    """'user:dr.ferri' or 'agent:sepsis_sentinel@1.4.0 for user:dr.ferri'."""
    action: str
    patient_key: str | None = None
    detail: dict[str, Any] = Field(default_factory=dict)
    prev_hash: str
    hash: str


__all__ = [
    "ActionKind", "ActionState", "AgentResult", "AgentTask", "AuditEvent", "Claim", "ClaimKind",
    "Confidence", "Principal", "Priority", "ProposedAction", "PurposeOfUse", "ResultStatus", "Risk",
    "Role", "SourceKind", "SourceRef", "Usage", "Verdict", "VerdictKind",
]
