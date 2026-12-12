"""Shared contracts for every Corsia service and agent (plan/01-architecture.md §3.2).

Rules encoded here, not just documented:
- a `fact` or `calculation` claim must carry at least one citation;
- a `calculation` claim must cite a `calc` run (the model never does clinical arithmetic);
- proposed actions are never executed by an agent: they only move to `approved` through a person;
- every agent output is a draft for human review (`AgentResult.review_status`), says whether the model
  was used or unavailable (`model_status`), and carries its bundle version;
- a clinician can record disagreement with any AI output (`Disagreement`); it is audited and shown to
  the next reader (docs/safety/human-decisions.md).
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
    as_of: datetime | None = None
    """The clinical "now" for staleness checks. None = the real clock (always, in production)."""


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


RISK_ORDER: dict[Risk, int] = {Risk.LOW: 0, Risk.MEDIUM: 1, Risk.HIGH: 2}


def risk_at_least(risk: Risk, floor: Risk) -> bool:
    return RISK_ORDER[risk] >= RISK_ORDER[floor]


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
    decision_reason: str | None = None
    """Why a person rejected the draft (required), or an optional note on an approval."""
    original_payload: dict[str, Any] | None = None
    """The AI's draft payload when the approver edited it before approving (the edit is audited)."""
    edited_by: str | None = None
    rationale_struck: int = 0
    """Rationale claims removed because the verifier struck them."""


class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0


ResultStatus = Literal["ok", "insufficient_data", "abstain", "error"]
ModelStatus = Literal["used", "not_used", "unavailable", "output_rejected"]
"""Whether the language model contributed text: used; not needed (rules only); unavailable (down, slow
or over budget: deterministic fallback shown); or its output was rejected by a safety check."""
SummarySource = Literal["rules", "model"]
REVIEW_STATUS = "ai_draft_needs_human_review"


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
    model_status: ModelStatus = "not_used"
    """Set by the runtime from the run's trace, not by the agent."""
    summary_source: SummarySource = "rules"
    """Who wrote `summary`: deterministic rules/templates, or the model."""
    notices: list[str] = Field(default_factory=list)
    """Runtime notices for the reader (e.g. the model was unavailable, the run went over its budget)."""
    review_status: Literal["ai_draft_needs_human_review"] = REVIEW_STATUS
    """Always a draft: nothing an agent returns is a decision."""


class VerdictKind(StrEnum):
    PASS = "pass"
    PARTIAL = "partial"
    FAIL = "fail"


class Verdict(BaseModel):
    verdict: VerdictKind
    struck_claims: list[int] = Field(default_factory=list)
    """Indexes of claims removed because their sources did not support them."""
    reasons: list[str] = Field(default_factory=list)
    summary_withheld: bool = False
    """True when the free-text summary must not be shown (unverifiable numbers, unsafe wording, or a
    model-written summary whose claims were partly struck)."""


DisagreementTarget = Literal["claim", "summary", "action"]


class Disagreement(BaseModel):
    """A clinician's recorded disagreement with an AI output. Audited, never penalised, shown to the
    next reader of that patient's AI output."""

    model_config = ConfigDict(frozen=True)

    disagreement_id: UUID = Field(default_factory=uuid4)
    patient_key: str
    task_id: UUID | None = None
    action_id: UUID | None = None
    agent: str | None = None
    bundle_version: str | None = None
    target: DisagreementTarget
    claim_index: int | None = None
    ai_text: str
    """The AI text disagreed with, copied at the time (claims are not stored elsewhere)."""
    reason: str = Field(min_length=1, max_length=1000)
    user_id: str
    role: Role
    at: datetime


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
    "REVIEW_STATUS",
    "RISK_ORDER",
    "ActionKind",
    "ActionState",
    "AgentResult",
    "AgentTask",
    "AuditEvent",
    "Claim",
    "ClaimKind",
    "Confidence",
    "Disagreement",
    "DisagreementTarget",
    "ModelStatus",
    "Principal",
    "Priority",
    "ProposedAction",
    "PurposeOfUse",
    "ResultStatus",
    "Risk",
    "Role",
    "SourceKind",
    "SourceRef",
    "SummarySource",
    "Usage",
    "Verdict",
    "VerdictKind",
    "risk_at_least",
]
