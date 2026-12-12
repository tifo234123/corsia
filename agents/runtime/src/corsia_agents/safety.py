"""Human decision rights and safety settings (docs/safety/human-decisions.md).

Two kinds of rule live here:

- Settings a hospital may tune (``SafetyConfig``). Each one is a clinical-governance choice, not a bug
  fix, so it is configurable, and every default is the safer option. Changing one is a governed
  configuration release, like changing an alert threshold.
- Wording checks on AI-written text (``decision_wording``, ``definitive_diagnosis``, ``dose_advice``,
  ``downplays``). The model drafts and explains; text that says or implies the AI ordered, sent,
  confirmed or diagnosed something is never shown.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from corsia_schemas import ActionKind, Risk


def _default_min_risk() -> dict[ActionKind, Risk]:
    return {
        ActionKind.ORDER: Risk.HIGH,
        ActionKind.FILE_RESULT: Risk.MEDIUM,
        ActionKind.NOTE: Risk.MEDIUM,
        ActionKind.MESSAGE: Risk.MEDIUM,
        ActionKind.TASK: Risk.LOW,
    }


@dataclass(frozen=True)
class SafetyConfig:
    """Hospital-configurable human-oversight settings. Defaults are the safe choice."""

    min_risk_by_kind: dict[ActionKind, Risk] = field(default_factory=_default_min_risk)
    """Floor for an action's risk by kind: an agent can raise the risk of a draft, never lower it below
    this (an agent labelling an order 'low' still gets the order's floor)."""
    pin_from_risk: Risk = Risk.LOW
    """Approvals at or above this risk need a fresh step-up PIN, whatever the agent set. LOW = all."""
    reject_pin_from_risk: Risk | None = Risk.HIGH
    """Rejecting (dismissing) a draft at or above this risk needs a fresh PIN too. None = never."""
    evidence_ack_from_risk: Risk | None = Risk.HIGH
    """Approvals at or above this risk must confirm the approver opened the evidence (plan/02 §6:
    high-risk outputs require viewing evidence before Accept). None = never required."""
    batch_approve_max_risk: Risk | None = Risk.LOW
    """Highest risk that may be approved together with other actions in one request. Anything above is
    reviewed one at a time. None = no batch approval at all."""
    allow_edit_before_approve: bool = True
    """The approver may edit a draft's payload before approving; the original is kept and audited."""
    require_citations_for_all_claims: bool = True
    """Strike interpretation and recommendation claims that cite nothing (the schema only forces
    citations on facts and calculations)."""
    withhold_model_summary_when_claims_struck: bool = True
    """Hide a model-written summary when any of the run's claims was struck: the narrative may rest on
    a statement that failed verification. The verified claims are still shown."""
    allow_request_spo2_scale_override: bool = False
    """Accept ``spo2_scale=2`` from the run request. Off: only the scale recorded on the chart's SpO2
    Observation counts (scale 2 lowers SpO2 scores, so it must be a documented clinical decision)."""
    max_vitals_age_hours: float = 12.0
    """A NEWS2 below the alert threshold is only reported as 'no escalation by rule' when the newest
    vital sign is at most this old (RCP minimum observation frequency is 12-hourly)."""
    max_vitals_spread_hours: float = 2.0
    """Readings used together in one NEWS2 may be at most this far apart; otherwise the set is mixed
    and a below-threshold score is not reported as reassurance."""


DEFAULT_SAFETY = SafetyConfig()


# -- wording checks on AI-written text ----------------------------------------------------------------

_ACTION_VERBS = (
    r"ordered|prescribed|administered|given|sent|paged|notified|messaged|filed|booked|scheduled|"
    r"discharged|approved|escalated|started|stopped|cancell?ed|submitted|signed|dismissed|acknowledged"
)
_DECISION = re.compile(
    rf"\b(?:I|we|the\s+(?:system|assistant|ai|model)|corsia)\s+(?:have\s+|has\s+|had\s+|will\s+|just\s+)?"
    rf"(?:{_ACTION_VERBS})\b"
    rf"|\b(?:has|have)\s+(?:already\s+)?been\s+(?:{_ACTION_VERBS})\b"
    rf"|\b(?:alert|order|message|page|note|task)\s+(?:was|is)\s+(?:{_ACTION_VERBS})\b",
    re.I,
)
_DIAGNOSIS = re.compile(
    r"\b(?:is|was|been|has\s+been|have\s+been)\s+diagnosed\b|\bdiagnosis\s+(?:is|of\s+\w+\s+is)\s+confirmed\b"
    r"|\bconfirm(?:s|ed)?\s+(?:the\s+|a\s+)?(?:diagnosis|sepsis|septic|infection|aki|pneumonia|"
    r"myocardial|stroke|embolism)\b|\b(?:definitively|definitely|certainly)\s+(?:has|is|have|shows?)\b"
    r"|\bthe\s+diagnosis\s+is\b",
    re.I,
)
_DOSE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:mg|mcg|µg|micrograms?|g|grams?|units?|iu|mg/kg|ml/h|ml/hr|mL/h|tablets?|"
    r"puffs?|drops?)\b(?!/(?:dl|l)\b)",
    re.I,
)
# Wording that would overrule or play down a rule that has fired. The model explains; it does not decide.
DOWNPLAY_PATTERN = re.compile(
    r"\b(no|not|without|unnecessary|needn'?t|don'?t)\b[^.]{0,40}\b(escalat\w*|concern\w*|urgent\w*|review\w*|"
    r"action\w*|alarm\w*|worr\w*)|\b(reassur\w*|stable|safe to (?:wait|ignore)|can wait|unremarkable|"
    r"benign|within normal|normal range|nothing to worry|false alarm|ignore)\b",
    re.I,
)


def decision_wording(text: str) -> str | None:
    """The phrase that says or implies an action was taken (by the AI or anyone), or None."""
    m = _DECISION.search(text)
    return m.group(0) if m else None


def definitive_diagnosis(text: str) -> str | None:
    m = _DIAGNOSIS.search(text)
    return m.group(0) if m else None


def dose_advice(text: str) -> str | None:
    m = _DOSE.search(text)
    return m.group(0) if m else None


def downplays(text: str) -> str | None:
    m = DOWNPLAY_PATTERN.search(text)
    return m.group(0) if m else None


def unsafe_wording(text: str, *, allow_doses: bool = False) -> str | None:
    """Why AI-written narrative text must not be shown, or None. Facts copied from the chart are not
    checked with this (a chart entry may say 'ceftriaxone was given')."""
    if (hit := decision_wording(text)) is not None:
        return f"implies an action was taken ({hit!r}); the AI only drafts"
    if (hit := definitive_diagnosis(text)) is not None:
        return f"definitive diagnosis wording ({hit!r})"
    if not allow_doses and (hit := dose_advice(text)) is not None:
        return f"dose advice ({hit!r}) is not allowed"
    return None
