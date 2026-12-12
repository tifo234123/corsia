"""Results reader: newest lab results against the patient's own earlier values.

Flags come from the lab rules below (or the lab's own interpretation code for analytes without a rule);
renal function comes from the score engine (KDIGO AKI stage, CKD-EPI 2021 eGFR) via ``gw.calc``.
The model only writes the summary. Proposes ward TASKs and a MESSAGE to the doctor; executes nothing.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta

from corsia_schemas import (
    ActionKind,
    AgentResult,
    AgentTask,
    Claim,
    ClaimKind,
    Confidence,
    ProposedAction,
    Risk,
    SourceKind,
    SourceRef,
)
from corsia_scores import creatinine_umol_l_to_mg_dl

from corsia_agents.agents._base import bundle_version, guarded_explanation, try_draft
from corsia_agents.fhir import (
    EPOCH,
    LOINC_CREATININE,
    LOINC_CRP,
    LOINC_LACTATE,
    LOINC_POTASSIUM,
    VITAL_CODES,
    age_on,
    all_codes,
    codes_of,
    display,
    effective_time,
    fmt_num,
    obs_value,
)
from corsia_agents.llm import LLMClient
from corsia_agents.prompts import RESULTS_EXPLAIN
from corsia_agents.store import version_ref
from corsia_agents.tools import ToolGateway


def _unit_text(obs: dict) -> str:
    q = obs.get("valueQuantity") or {}
    return str(q.get("unit") or q.get("code") or "")


def _units(obs: dict) -> set[str]:
    q = obs.get("valueQuantity") or {}
    return {
        str(u).strip().lower().replace("µ", "u").replace("μ", "u")
        for u in (q.get("unit"), q.get("code"))
        if u
    }


def _is_umol_l(obs: dict) -> bool:
    return "umol/l" in _units(obs)


def _creatinine_mg_dl(obs: dict) -> float | None:
    """Creatinine in mg/dL from a mg/dL or umol/L result (KDIGO factor 88.4); None for any other unit."""
    value = obs_value(obs)
    if value is None or not isinstance(value[0], float) or value[0] <= 0:
        return None
    units = _units(obs)
    if "mg/dl" in units:
        return value[0]
    if "umol/l" in units:
        return creatinine_umol_l_to_mg_dl(value[0])
    return None


@dataclass(frozen=True)
class LabRule:
    name: str
    codes: tuple[str, ...]
    unit: str
    high: float | None = None
    critical_high: float | None = None
    low: float | None = None
    critical_low: float | None = None
    follow_up: str | None = None  # ward task proposed when the result is flagged


# Ward lab rules (governed configuration; values for adult inpatients). Flags are inclusive at the limit
# for critical values and strict for high/low.
LAB_RULES: tuple[LabRule, ...] = (
    LabRule(
        "Lactate", LOINC_LACTATE, "mmol/L", high=2.0, critical_high=4.0, follow_up="Repeat lactate within 2 h"
    ),
    LabRule(
        "Potassium",
        LOINC_POTASSIUM,
        "mmol/L",
        high=5.5,
        critical_high=6.5,
        low=3.5,
        critical_low=2.5,
        follow_up="Repeat potassium and record an ECG",
    ),
    LabRule("CRP", LOINC_CRP, "mg/L", high=10.0),
    LabRule("Leukocytes", ("6690-2", "26464-8"), "10*9/L", high=11.0, low=4.0),
)
RULES = {r.name: [r.codes, r.unit, r.high, r.critical_high, r.low, r.critical_low] for r in LAB_RULES} | {
    "aki_task_from_stage": 1
}

_INTERPRETATION = {
    "H": "high",
    "HH": "critical high",
    "HU": "critical high",
    "L": "low",
    "LL": "critical low",
    "LU": "critical low",
    "A": "abnormal",
    "AA": "critical abnormal",
}


def _ref(resource: dict) -> SourceRef:
    return SourceRef(kind=SourceKind.FHIR, ref=version_ref(resource))


def _flag(rule: LabRule | None, value: float, obs: dict) -> str | None:
    if rule is not None:
        if rule.critical_high is not None and value >= rule.critical_high:
            return "critical high"
        if rule.high is not None and value > rule.high:
            return "high"
        if rule.critical_low is not None and value <= rule.critical_low:
            return "critical low"
        if rule.low is not None and value < rule.low:
            return "low"
        return None
    for interp in obs.get("interpretation", []) or []:
        for code in codes_of(interp):
            if code in _INTERPRETATION:
                return _INTERPRETATION[code]
    return None


def _rule_for(obs: dict) -> LabRule | None:
    codes = all_codes(obs)
    return next((r for r in LAB_RULES if codes & set(r.codes)), None)


class ResultsReader:
    name = "results_reader"
    version = "1.0.0"

    @property
    def bundle(self) -> str:
        return bundle_version(self.name, self.version, (RESULTS_EXPLAIN,), RULES)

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
        groups: dict[str, list[dict]] = defaultdict(list)
        for obs in observations:
            if all_codes(obs) & VITAL_CODES or obs.get("status") in ("entered-in-error", "cancelled"):
                continue
            category = {c for cat in obs.get("category", []) or [] for c in codes_of(cat)}
            if category and "laboratory" not in category:
                continue
            value = obs_value(obs)
            if value is None or not isinstance(value[0], float):
                continue
            groups[codes_of(obs.get("code"))[0]].append(obs)
        if not groups:
            return AgentResult(
                **base,
                status="insufficient_data",
                summary="No numeric laboratory results found.",
                missing_data=["laboratory results"],
            )
        for group in groups.values():
            group.sort(key=lambda o: effective_time(o) or EPOCH, reverse=True)

        claims: list[Claim] = []
        flagged: list[tuple[str, str, Claim, LabRule | None]] = []
        missing: list[str] = []
        for group in sorted(groups.values(), key=lambda g: effective_time(g[0]) or EPOCH, reverse=True):
            latest, earliest = group[0], group[-1]
            rule = _rule_for(latest)
            value, unit = obs_value(latest)  # type: ignore[misc]
            name = rule.name if rule else display(latest.get("code"), "Result")
            text = f"{name} {fmt_num(value)} {unit} (latest)".replace("  ", " ")
            refs = [_ref(latest)]
            if len(group) > 1:
                first_value, first_unit = obs_value(earliest)  # type: ignore[misc]
                text += f", earliest {fmt_num(first_value)} {first_unit}".rstrip()
                refs.append(_ref(earliest))
            claim = Claim(text=text, kind=ClaimKind.FACT, citations=refs, confidence=Confidence.HIGH)
            claims.append(claim)
            flag = _flag(rule, value, latest)
            if rule is None and not latest.get("interpretation"):
                missing.append(f"{name}: no ward rule and no lab flag, so not assessed")
            if flag:
                flagged.append((name, flag, claim, rule))
                claims.append(
                    Claim(
                        text=f"{name} is flagged {flag} by the lab rules",
                        kind=ClaimKind.INTERPRETATION,
                        citations=[_ref(latest)],
                        confidence=Confidence.HIGH,
                    )
                )

        calcs, aki_stage = self._renal(gw, key, groups, claims, missing)

        notes: list[str] = []
        actions: list[ProposedAction] = []
        calc_claims = [c for c in claims if c.kind is ClaimKind.CALCULATION]
        if aki_stage is not None and aki_stage >= RULES["aki_task_from_stage"]:
            drafted = try_draft(
                gw,
                ProposedAction(
                    kind=ActionKind.TASK,
                    title=(
                        f"AKI stage {aki_stage}: review fluid balance and nephrotoxic drugs, "
                        "repeat creatinine"
                    ),
                    patient_key=key,
                    payload={
                        "task": "AKI review",
                        "checks": [
                            "fluid balance and urine output",
                            "nephrotoxic drugs",
                            "repeat creatinine",
                        ],
                        "due": "today",
                    },
                    rationale=calc_claims,
                    risk=Risk.HIGH if aki_stage >= 3 else Risk.MEDIUM,
                ),
                notes,
            )
            if drafted:
                actions.append(drafted)
        for name, flag, claim, rule in flagged:
            if rule is not None and rule.follow_up and flag != "low":
                drafted = try_draft(
                    gw,
                    ProposedAction(
                        kind=ActionKind.TASK,
                        title=rule.follow_up,
                        patient_key=key,
                        payload={"task": rule.follow_up, "reason": f"{name} flagged {flag}"},
                        rationale=[claim],
                        risk=Risk.HIGH if flag.startswith("critical") else Risk.MEDIUM,
                    ),
                    notes,
                )
                if drafted:
                    actions.append(drafted)

        rule_fired = bool(flagged) or bool(aki_stage)
        if not rule_fired:
            # Say only what was checked: "no AKI" needs a computed stage 0, not missing creatinine.
            parts = ["No result with a ward rule or lab flag is outside its limits."]
            if aki_stage == 0:
                parts.append("No AKI by KDIGO creatinine criteria.")
            else:
                parts.append("AKI could not be assessed (see missing data).")
            return AgentResult(
                **base,
                status="ok",
                summary=" ".join([*parts, *notes]),
                claims=claims,
                missing_data=missing,
            )

        findings = [c for c in claims if c.kind is not ClaimKind.INTERPRETATION]
        flag_text = ", ".join(f"{n} {f}" for n, f, _, _ in flagged)
        fallback = (
            "New results need review: "
            + "; ".join(filter(None, [flag_text, f"AKI stage {aki_stage}" if aki_stage else ""]))
            + "."
        )
        summary, usage, model_used = guarded_explanation(
            gw, llm, RESULTS_EXPLAIN, findings, fallback, calcs=calcs, rule_fired=True
        )
        critical = any(f.startswith("critical") for _, f, _, _ in flagged) or (aki_stage or 0) >= 3
        drafted = try_draft(
            gw,
            ProposedAction(
                kind=ActionKind.MESSAGE,
                title="New results need review: "
                + "; ".join(filter(None, [flag_text, f"AKI stage {aki_stage}" if aki_stage else ""])),
                patient_key=key,
                payload={"to": "responsible doctor", "body": summary, "calc_runs": [c.run_id for c in calcs]},
                rationale=calc_claims + [c for _, _, c, _ in flagged],
                risk=Risk.HIGH if critical else Risk.MEDIUM,
            ),
            notes,
        )
        if drafted:
            actions.insert(0, drafted)
        return AgentResult(
            **base,
            status="ok",
            summary=" ".join([summary, *notes]),
            claims=claims,
            proposed_actions=actions,
            missing_data=missing,
            tokens=usage,
            summary_source="model" if model_used else "rules",
        )

    def _renal(
        self,
        gw: ToolGateway,
        key: str,
        groups: dict[str, list[dict]],
        claims: list[Claim],
        missing: list[str],
    ) -> tuple[list, int | None]:
        # Every creatinine result, whichever accepted LOINC code it carries, newest first.
        creat = sorted(
            (o for group in groups.values() for o in group if all_codes(o) & set(LOINC_CREATININE)),
            key=lambda o: effective_time(o) or EPOCH,
            reverse=True,
        )
        if not creat:
            missing.append("creatinine (renal function unknown)")
            return [], None
        if _creatinine_mg_dl(creat[0]) is None:
            # Never fall back to an older value in a known unit: it would be reported as the current one.
            missing.append(
                f"latest creatinine is in an unrecognised unit ({_unit_text(creat[0])!r}); "
                "renal function not assessed"
            )
            return [], None
        mg = {id(o): v for o in creat if (v := _creatinine_mg_dl(o)) is not None}
        usable = [o for o in creat if id(o) in mg]
        if len(usable) != len(creat):
            missing.append("earlier creatinine values in unrecognised units were left out")
        latest = usable[0]
        current = mg[id(latest)]
        converted = _is_umol_l(latest)
        latest_at = effective_time(latest)
        calcs: list = []
        stage: int | None = None
        earlier = usable[1:]
        if earlier:
            baseline_obs = min(earlier, key=lambda o: mg[id(o)])
            baseline = mg[id(baseline_obs)]
            converted = converted or _is_umol_l(baseline_obs)
            refs = [_ref(latest), _ref(baseline_obs)]
            window = [
                o
                for o in earlier
                if latest_at and (t := effective_time(o)) and latest_at - timedelta(hours=48) <= t < latest_at
            ]
            rise_48h = None
            if window:
                low_obs = min(window, key=lambda o: mg[id(o)])
                rise_48h = round(current - mg[id(low_obs)], 4)
                refs.append(_ref(low_obs))
            kdigo = gw.calc(
                "kdigo_aki",
                baseline_creatinine_mg_dl=baseline,
                current_creatinine_mg_dl=current,
                rise_48h_mg_dl=rise_48h,
                input_refs=list(dict.fromkeys(refs)),
            )
            calcs.append(kdigo)
            stage = int(kdigo.output["stage"])
            text = (
                f"KDIGO AKI stage {stage}: creatinine {fmt_num(current)} mg/dL is "
                f"{fmt_num(kdigo.output['ratio'])}x the baseline {fmt_num(baseline)} mg/dL"
            ) + (" (converted from µmol/L)" if converted else "")
            missing.extend(f"KDIGO AKI not assessed: {item}" for item in kdigo.output.get("not_assessed", []))
            claims.append(
                Claim(
                    text=text,
                    kind=ClaimKind.CALCULATION,
                    citations=[kdigo.ref(), *refs[:2]],
                    confidence=Confidence.HIGH,
                )
            )
        else:
            missing.append("earlier creatinine (no baseline for AKI staging)")
        patient = gw.fhir_get(f"Patient/{key}")
        sex = (patient or {}).get("gender")
        age = age_on((patient or {}).get("birthDate"), latest_at) if latest_at else None
        if sex in ("female", "male") and age is not None and age >= 18:
            try:
                egfr = gw.calc(
                    "egfr_ckd_epi_2021",
                    creatinine_mg_dl=current,
                    age=age,
                    sex=sex,
                    input_refs=[_ref(latest), _ref(patient)],
                )  # type: ignore[arg-type]
            except ValueError as exc:
                missing.append(f"eGFR not computed: {exc}")
            else:
                calcs.append(egfr)
                # CKD-EPI assumes a steady-state creatinine; say so, and say when AKI makes it unreliable.
                caveat = (
                    "not valid while creatinine is changing in acute kidney injury"
                    if stage
                    else "assumes stable creatinine"
                )
                claims.append(
                    Claim(
                        text=f"eGFR {fmt_num(egfr.output['egfr'])} mL/min/1.73m2 (CKD-EPI, creatinine "
                        f"{fmt_num(current)} mg/dL; {caveat})",
                        kind=ClaimKind.CALCULATION,
                        citations=[egfr.ref(), _ref(latest)],
                        confidence=Confidence.HIGH,
                    )
                )
        else:
            missing.append("adult age and sex (needed for eGFR)")
        return calcs, stage
