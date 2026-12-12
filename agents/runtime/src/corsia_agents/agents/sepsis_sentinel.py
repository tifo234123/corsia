"""Sepsis / deterioration sentinel.

Rules decide, the model explains: NEWS2 and qSOFA come from the score engine via ``gw.calc``; the alert
fires on the RCP thresholds below (NEWS2 >= 5, or any single parameter scoring 3). Only then is the LLM
asked, and only to write the explanation. It proposes a MESSAGE to the doctor and, at NEWS2 >= 7, a
draft sepsis-review ORDER set (investigations only: no medications, no doses). Nothing is executed.

A score below the threshold is only reported as "no escalation by rule" when the readings form a current
set (newest within ``max_vitals_age_hours`` of the run's clock, all within ``max_vitals_spread_hours`` of
each other); otherwise the result says it could not check, never that the patient is fine. An alert fires
whatever the age of the data. SpO2 scale 2 counts only when recorded on the chart, unless the hospital
allows a per-run override (then it is stated in the result and audited).
"""

from __future__ import annotations

from datetime import UTC, datetime

from corsia_schemas import (
    ActionKind,
    AgentResult,
    AgentTask,
    Claim,
    ClaimKind,
    Confidence,
    ProposedAction,
    Risk,
)

from corsia_agents.agents._base import bundle_version, guarded_explanation, try_draft
from corsia_agents.clinical import NEWS2_PARAMS, oxygen_text, vitals_snapshot
from corsia_agents.fhir import VITAL_CODES, all_codes
from corsia_agents.llm import LLMClient
from corsia_agents.prompts import SEPSIS_EXPLAIN
from corsia_agents.tools import ToolGateway

# RCP NEWS2 Chart 2 clinical response thresholds. Changing them is a governed release, not a prompt edit.
NEWS2_ALERT_THRESHOLD = 5  # urgent ward-based response
NEWS2_EMERGENCY_THRESHOLD = 7  # emergency response; draft the sepsis-review order set


def _sign(positive: object) -> str:
    return "positive" if positive else "negative"


ALERT_ON_RED_SCORE = True  # any single parameter scoring 3

RULES = {
    "news2_alert": NEWS2_ALERT_THRESHOLD,
    "news2_emergency": NEWS2_EMERGENCY_THRESHOLD,
    "red_score_alert": ALERT_ON_RED_SCORE,
}

SEPSIS_REVIEW_ORDER_SET = [
    {"code": "600-7", "system": "http://loinc.org", "display": "Blood cultures (2 sets) before antibiotics"},
    {"code": "2524-7", "system": "http://loinc.org", "display": "Lactate, repeat"},
    {"code": "58410-2", "system": "http://loinc.org", "display": "Full blood count"},
    {"code": "1988-5", "system": "http://loinc.org", "display": "C-reactive protein"},
    {"code": "24323-8", "system": "http://loinc.org", "display": "Renal and liver panel"},
    {"code": "24336-0", "system": "http://loinc.org", "display": "Blood gas"},
]


class SepsisSentinel:
    name = "sepsis_sentinel"
    version = "1.0.0"

    @property
    def bundle(self) -> str:
        return bundle_version(self.name, self.version, (SEPSIS_EXPLAIN,), RULES)

    def run(self, task: AgentTask, gw: ToolGateway, llm: LLMClient) -> AgentResult:
        base = {
            "task_id": task.task_id,
            "agent": self.name,
            "bundle_version": self.bundle,
            "tool_trace_id": gw.trace_id,
        }
        key = task.patient_key
        if not key:
            return AgentResult(
                **base, status="insufficient_data", summary="No patient given.", missing_data=["patient_key"]
            )

        observations = gw.fhir_search("Observation", patient=key)
        snap = vitals_snapshot([o for o in observations if all_codes(o) & VITAL_CODES])
        facts = [
            Claim(
                text=f"{r.name} {r.text}", kind=ClaimKind.FACT, citations=[r.ref], confidence=Confidence.HIGH
            )
            for name in NEWS2_PARAMS
            if (r := snap.readings.get(name)) is not None
        ]
        if "on_oxygen" in snap.readings:
            r = snap.readings["on_oxygen"]
            facts.append(
                Claim(
                    text=f"Oxygen: {oxygen_text(snap)}",
                    kind=ClaimKind.FACT,
                    citations=[r.ref],
                    confidence=Confidence.HIGH,
                )
            )

        assumptions = list(snap.assumptions)
        # SpO2 scale 2 lowers SpO2 scores: it is a clinician's decision recorded on the SpO2 Observation.
        spo2_scale = snap.spo2_scale
        if task.inputs.get("spo2_scale") == 2 and spo2_scale != 2:
            if gw.safety.allow_request_spo2_scale_override:
                spo2_scale = 2
                assumptions.append(
                    f"SpO2 scale 2 was requested for this run by user:{task.principal.user_id}; "
                    "it is not recorded on the chart"
                )
                gw.note("spo2_scale_override", {"applied": True})
            else:
                assumptions.append(
                    "A request to use SpO2 scale 2 was ignored: only a scale recorded on the chart counts"
                )
                gw.note("spo2_scale_override", {"applied": False})
        inputs = snap.news2_inputs(spo2_scale)
        if inputs is None:
            return AgentResult(
                **base,
                status="insufficient_data",
                claims=facts,
                summary="NEWS2 cannot be computed: some observations are missing. No score was guessed.",
                missing_data=[f"latest {m}" for m in snap.missing],
            )

        news2 = gw.calc("news2", **inputs, input_refs=snap.refs(*NEWS2_PARAMS, "on_oxygen"))
        total, risk, red = news2.output["total"], news2.output["risk"], news2.output["red_score"]
        calc_claims = [
            Claim(
                text=f"NEWS2 {total} ({risk} risk)" + ("; at least one parameter scores 3" if red else ""),
                kind=ClaimKind.CALCULATION,
                citations=[news2.ref()],
                confidence=Confidence.HIGH,
            )
        ]
        calcs = [news2]
        q_inputs = snap.qsofa_inputs()
        if q_inputs is not None:
            qsofa = gw.calc("qsofa", **q_inputs, input_refs=snap.refs("resp_rate", "sys_bp", "consciousness"))
            calcs.append(qsofa)
            calc_claims.append(
                Claim(
                    text=f"qSOFA {qsofa.output['score']} ({_sign(qsofa.output['positive'])})",
                    kind=ClaimKind.CALCULATION,
                    citations=[qsofa.ref()],
                    confidence=Confidence.HIGH,
                )
            )
        claims = calc_claims + facts
        currency = _currency_problem(snap, task, gw)

        # The decision. Rules only; the model is not consulted.
        reasons = []
        if total >= NEWS2_ALERT_THRESHOLD:
            reasons.append(f"NEWS2 {total} is at or above {NEWS2_ALERT_THRESHOLD}")
        if ALERT_ON_RED_SCORE and red:
            reasons.append("a single parameter scores 3 (red score)")
        if not reasons:
            if currency is not None:
                # Never reassure from old or mixed readings: say the check could not be done.
                return AgentResult(
                    **base,
                    status="insufficient_data",
                    claims=claims,
                    missing_data=[*assumptions, f"a current, complete set of observations ({currency})"],
                    summary=f"NEWS2 {total} ({risk} risk) is below the alert threshold, but {currency}, "
                    "so this is not a current assessment. Record a full set of observations.",
                )
            return AgentResult(
                **base,
                status="ok",
                claims=claims,
                missing_data=assumptions,
                summary=f"NEWS2 {total} ({risk} risk) from observations at {_newest_text(snap)}: below "
                "the alert threshold and no red score. No escalation by rule; clinical judgement decides "
                "the next steps.",
            )
        if currency is not None:
            assumptions.append(f"Alert raised although {currency}")

        rule = "; ".join(reasons)
        fallback = (
            f"Alert raised by rule: {rule}. NEWS2 {total} ({risk} risk). "
            "Contributing observations are listed with their sources."
        )
        explanation, usage, model_used = guarded_explanation(
            gw, llm, SEPSIS_EXPLAIN, claims, fallback, calcs=calcs, rule_fired=True, rule=rule
        )

        notes: list[str] = []
        emergency = total >= NEWS2_EMERGENCY_THRESHOLD
        actions = []
        message = try_draft(
            gw,
            ProposedAction(
                kind=ActionKind.MESSAGE,
                title=f"Review now: NEWS2 {total} ({risk} risk)",
                patient_key=key,
                payload={
                    "to": "responsible doctor",
                    "body": explanation,
                    "rule": rule,
                    "calc_runs": [c.run_id for c in calcs],
                },
                rationale=calc_claims,
                risk=Risk.HIGH if emergency else Risk.MEDIUM,
            ),
            notes,
        )
        if message:
            actions.append(message)
        if emergency:
            order = try_draft(
                gw,
                ProposedAction(
                    kind=ActionKind.ORDER,
                    title="Sepsis review order set (draft)",
                    patient_key=key,
                    payload={
                        "order_set": "sepsis-review",
                        "items": SEPSIS_REVIEW_ORDER_SET,
                        "note": "Investigations only. No medications or doses are proposed.",
                        "rule": f"NEWS2 {total} is at or above {NEWS2_EMERGENCY_THRESHOLD}",
                    },
                    rationale=calc_claims,
                    risk=Risk.HIGH,
                    requires_pin=True,
                ),
                notes,
            )
            if order:
                actions.append(order)
        summary = " ".join([explanation, *notes])
        return AgentResult(
            **base,
            status="ok",
            summary=summary,
            claims=claims,
            proposed_actions=actions,
            missing_data=assumptions,
            tokens=usage,
            summary_source="model" if model_used else "rules",
        )


def _reading_times(snap) -> list[datetime | None]:
    return [r.when for name in NEWS2_PARAMS if (r := snap.readings.get(name)) is not None]


def _newest_text(snap) -> str:
    times = [t for t in _reading_times(snap) if t is not None]
    return max(times).astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC") if times else "an unknown time"


def _currency_problem(snap, task: AgentTask, gw: ToolGateway) -> str | None:
    """Why the readings are not a current, coherent set, or None."""
    times = _reading_times(snap)
    if not times or any(t is None for t in times):
        return "some readings have no recorded time"
    known = [t for t in times if t is not None]
    newest, oldest = max(known), min(known)
    now = task.as_of or datetime.now(UTC)
    age_h = (now - newest).total_seconds() / 3600
    spread_h = (newest - oldest).total_seconds() / 3600
    if age_h > gw.safety.max_vitals_age_hours:
        return f"the newest observation is {age_h:.0f} h old"
    if spread_h > gw.safety.max_vitals_spread_hours:
        return f"the readings were taken up to {spread_h:.0f} h apart"
    return None
