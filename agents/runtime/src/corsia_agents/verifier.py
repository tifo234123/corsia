"""Verifier (plan/01-architecture.md §3.6, steps 1-3, plus an optional judge hook for step 4).

1. Schema and citation presence: each claim re-validates (fact/calculation claims cite something,
   calculation claims cite a calc run).
2. Every citation resolves through the ToolGateway, so it is visible to the principal (and inside the
   pinned patient), and FHIR citations are the current version of the resource.
3. Deterministic checks: every number in a fact or calculation claim appears in a cited source (value
   match within the claim's stated precision, with known unit conversions); a calculation claim's
   headline number and risk band equal the calc output.

A claim that fails any step is struck. PASS = nothing struck; PARTIAL = some struck, some survive;
FAIL = claims existed and none survived, or the result itself is an error.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

from corsia_schemas import AgentResult, Claim, ClaimKind, SourceKind, Verdict, VerdictKind

from corsia_agents.fhir import (
    LOINC_CREATININE,
    LOINC_LACTATE,
    LOINC_TEMP,
    all_codes,
    parse_ref,
    patient_key_of,
)
from corsia_agents.tools import ToolGateway

Judge = Callable[[Claim, list[Any]], bool]

# -- number extraction -----------------------------------------------------------------------------

_DATETIME = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?")
_CLOCK = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
_UNIT_NOISE = re.compile(r"/?1\.73\s*m(?:2|²)|10\s*[\^*]\s*\d+\s*/\s*L|[x×]\s*10\s*[\^*]?\s*\d+", re.I)
_NUMBER = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)(?![\d])(?!\s*(?:h|hrs?|hours?|days?)\b)")


@dataclass(frozen=True)
class Num:
    value: float
    decimals: int

    def matches(self, candidate: float) -> bool:
        return abs(candidate - self.value) <= 0.5 * 10 ** (-self.decimals) + 1e-9


def numbers_in(text: str) -> list[Num]:
    """Numbers stated in free text, ignoring dates, clock times, time windows and unit fragments."""
    cleaned = _UNIT_NOISE.sub(" ", _CLOCK.sub(" ", _DATETIME.sub(" ", text)))
    out = []
    for m in _NUMBER.finditer(cleaned):
        raw = m.group(1).replace(",", ".")
        decimals = len(raw.split(".")[1]) if "." in raw else 0
        out.append(Num(float(raw), decimals))
    return out


def numbers_supported(text: str, allowed: Iterable[float]) -> bool:
    """True when every number stated in `text` appears in `allowed` (at the stated precision)."""
    pool = list(allowed)
    return all(any(n.matches(c) for c in pool) for n in numbers_in(text))


# Unit conversions accepted when a claim restates a value in another unit: (codes, unit) -> converters.
_CONVERSIONS: list[tuple[tuple[str, ...], frozenset[str], tuple[Callable[[float], float], ...]]] = [
    (LOINC_CREATININE, frozenset({"mg/dL"}), (lambda v: v * 88.42,)),
    (LOINC_CREATININE, frozenset({"umol/L", "µmol/L"}), (lambda v: v / 88.42,)),
    (LOINC_TEMP, frozenset({"Cel", "°C"}), (lambda v: v * 9 / 5 + 32,)),
    (LOINC_TEMP, frozenset({"[degF]", "°F"}), (lambda v: (v - 32) * 5 / 9,)),
    (LOINC_LACTATE, frozenset({"mmol/L"}), (lambda v: v * 9.008,)),
    (LOINC_LACTATE, frozenset({"mg/dL"}), (lambda v: v / 9.008,)),
]


# FHIR elements that hold identifiers and codes, not clinical values: their digits never support a claim.
_SKIP_KEYS = frozenset(
    {
        "meta",
        "id",
        "code",
        "coding",
        "system",
        "identifier",
        "reference",
        "subject",
        "patient",
        "encounter",
        "category",
        "url",
        "extension",
        "performer",
        "basedOn",
    }
)


def _numeric_leaves(value: Any, out: list[float], skip: frozenset[str] = frozenset()) -> None:
    if isinstance(value, bool):
        return
    if isinstance(value, int | float):
        out.append(float(value))
    elif isinstance(value, str):
        out.extend(n.value for n in numbers_in(value))
    elif isinstance(value, dict):
        for k, v in value.items():
            if k not in skip:
                _numeric_leaves(v, out, skip)
    elif isinstance(value, list | tuple):
        for v in value:
            _numeric_leaves(v, out, skip)


def _fhir_numbers(resource: dict) -> list[float]:
    out: list[float] = []
    _numeric_leaves(resource, out, _SKIP_KEYS)
    codes = all_codes(resource)
    quantities = [resource.get("valueQuantity")] + [
        c.get("valueQuantity") for c in resource.get("component", []) or []
    ]
    for q in quantities:
        if not isinstance(q, dict) or not isinstance(q.get("value"), int | float):
            continue
        unit = str(q.get("unit") or q.get("code") or "")
        for conv_codes, units, fns in _CONVERSIONS:
            if codes & set(conv_codes) and unit in units:
                out.extend(fn(float(q["value"])) for fn in fns)
    return out


# -- calculation claims ----------------------------------------------------------------------------

_HEADLINE: dict[str, tuple[re.Pattern[str], tuple[str, ...]]] = {
    "news2": (
        re.compile(r"NEWS\s*2?\s*(?:score|total)?\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)", re.I),
        ("total",),
    ),
    "qsofa": (re.compile(r"qSOFA\s*(?:score)?\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)", re.I), ("score",)),
    "egfr_ckd_epi_2021": (re.compile(r"eGFR\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)", re.I), ("egfr",)),
    "kdigo_aki": (re.compile(r"stage\s*(\d)", re.I), ("stage",)),
}
_RISK = re.compile(r"\b(low-medium|low|medium|high)\s+risk\b", re.I)
_POLARITY = re.compile(r"\b(positive|negative)\b", re.I)


def calc_contradiction(text: str, calcs: Iterable[Any]) -> str | None:
    """Why `text` contradicts one of the calc runs (headline score, risk band, positive/negative), or None."""
    for run in calcs:
        spec = _HEADLINE.get(run.name)
        if spec is not None:
            m = spec[0].search(text)
            if m:
                stated = numbers_in(m.group(1))
                expected = [
                    float(run.output[k]) for k in spec[1] if isinstance(run.output.get(k), int | float)
                ]
                if stated and expected and not any(stated[0].matches(e) for e in expected):
                    return f"states {run.name} {m.group(1)} but the calc output is {expected[0]:g}"
        risk = run.output.get("risk")
        m = _RISK.search(text)
        if isinstance(risk, str) and m and m.group(1).lower() != risk.lower():
            return f"states {m.group(1)} risk but {run.name} risk is {risk}"
        positive = run.output.get("positive")
        m = _POLARITY.search(text)
        if isinstance(positive, bool) and m and (m.group(1).lower() == "positive") != positive:
            sign = "positive" if positive else "negative"
            return f"states {run.name} {m.group(1)} but the calc output is {sign}"
    return None


def _check_calc_claim(claim: Claim, calcs: list[Any], fhir_numbers: list[float]) -> str | None:
    text = claim.text
    output_numbers: list[float] = []
    for run in calcs:
        _numeric_leaves(run.output, output_numbers)
    contradiction = calc_contradiction(text, calcs)
    if contradiction:
        return contradiction
    nums = numbers_in(text)
    if nums and not any(n.matches(c) for n in nums for c in output_numbers):
        return "no number in the claim matches the calc output"
    pool = list(output_numbers) + fhir_numbers
    for run in calcs:
        _numeric_leaves(run.inputs, pool)
        pool.extend(float(d) for d in re.findall(r"\d+", run.name))
    bad = [n for n in nums if not any(n.matches(c) for c in pool)]
    if bad:
        return f"number {bad[0].value:g} is not in the calc run or its sources"
    return None


# -- verifier --------------------------------------------------------------------------------------


@dataclass
class _Resolved:
    fhir: list[dict] = field(default_factory=list)
    calcs: list[Any] = field(default_factory=list)


def _resolve(claim: Claim, gw: ToolGateway, patient_key: str | None) -> tuple[_Resolved | None, str | None]:
    resolved = _Resolved()
    for cite in claim.citations:
        if cite.kind is SourceKind.FHIR:
            try:
                _, _, vid = parse_ref(cite.ref)
            except ValueError:
                return None, f"citation {cite.ref!r} is not a FHIR reference"
            try:
                resource = gw.fhir_get(cite.ref)
            except PermissionError:
                return None, f"citation {cite.ref} is not visible to {gw.principal.user_id}"
            if resource is None:
                return None, f"citation {cite.ref} does not resolve"
            owner = patient_key_of(resource)
            if patient_key is not None and owner is not None and owner != patient_key:
                return None, f"citation {cite.ref} belongs to another patient"
            if vid is not None:
                current = gw.fhir_get(cite.ref.split("/_history/")[0])
                current_vid = ((current or {}).get("meta") or {}).get("versionId")
                if current_vid is not None and current_vid != vid:
                    return None, f"citation {cite.ref} is superseded by version {current_vid}"
            resolved.fhir.append(resource)
        elif cite.kind is SourceKind.CALC:
            run = gw.calc_run(cite.ref)
            if run is None:
                return None, f"calc citation {cite.ref} was not produced in this run"
            resolved.calcs.append(run)
        else:
            return (
                None,
                f"{cite.kind.value} citation {cite.ref} cannot be resolved (no {cite.kind.value} index)",
            )
    return resolved, None


def _check_claim(claim: Claim, gw: ToolGateway, patient_key: str | None) -> tuple[str | None, list[Any]]:
    # Step 1: schema and citation presence (re-validate: a claim may have been built without validation).
    try:
        Claim.model_validate(claim.model_dump())
    except ValueError as exc:
        return f"schema: {str(exc).splitlines()[-1].strip() or 'invalid claim'}", []
    # Step 2: citations resolve, are visible and current.
    resolved, reason = _resolve(claim, gw, patient_key)
    if resolved is None:
        return reason, []
    sources: list[Any] = [*resolved.fhir, *resolved.calcs]
    # Step 3: deterministic checks.
    fhir_numbers = [n for res in resolved.fhir for n in _fhir_numbers(res)]
    if claim.kind is ClaimKind.CALCULATION:
        return _check_calc_claim(claim, resolved.calcs, fhir_numbers), sources
    if claim.kind is ClaimKind.FACT:
        pool = list(fhir_numbers)
        for run in resolved.calcs:
            _numeric_leaves(run.output, pool)
            _numeric_leaves(run.inputs, pool)
        bad = [n for n in numbers_in(claim.text) if not any(n.matches(c) for c in pool)]
        if bad:
            return f"number {bad[0].value:g} does not appear in the cited source", sources
    return None, sources


def verify(
    result: AgentResult, gw: ToolGateway, *, patient_key: str | None = None, judge: Judge | None = None
) -> Verdict:
    """Check every claim of `result` for the principal behind `gw`. Never raises for a bad claim."""
    if result.status == "error":
        return Verdict(verdict=VerdictKind.FAIL, reasons=[f"agent run failed: {result.summary or 'error'}"])
    if not result.claims:
        return Verdict(verdict=VerdictKind.PASS, reasons=["no claims to verify"])
    struck: list[int] = []
    reasons: list[str] = []
    for i, claim in enumerate(result.claims):
        reason, sources = _check_claim(claim, gw, patient_key)
        if reason is None and judge is not None:
            try:
                if not judge(claim, sources):
                    reason = "judge: claim is not entailed by its sources"
            except Exception as exc:  # the judge is optional; its failure must not pass a claim silently
                reason = f"judge error: {type(exc).__name__}"
        if reason is not None:
            struck.append(i)
            reasons.append(f"claim {i}: {reason}")
    if not struck:
        kind = VerdictKind.PASS
    elif len(struck) == len(result.claims):
        kind = VerdictKind.FAIL
    else:
        kind = VerdictKind.PARTIAL
    return Verdict(verdict=kind, struck_claims=struck, reasons=reasons)


def surviving_claims(result: AgentResult, verdict: Verdict) -> list[Claim]:
    """The claims to show: struck ones removed."""
    struck = set(verdict.struck_claims)
    return [c for i, c in enumerate(result.claims) if i not in struck]
