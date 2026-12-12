from __future__ import annotations

from uuid import uuid4

import pytest
from corsia_agents.verifier import numbers_in, surviving_claims, verify
from corsia_schemas import AgentResult, Claim, ClaimKind, SourceKind, SourceRef, VerdictKind

K_ROSSI = "Observation/rossi-maria-k-20261211-0730/_history/1"
CREAT_ROSSI = "Observation/rossi-maria-creat-20261211-0730/_history/1"
LACT_ROSSI = "Observation/rossi-maria-lact-20261211-0341/_history/1"
K_BIANCHI = "Observation/bianchi-giorgio-k-20261211-0600/_history/1"


def fhir(ref: str) -> SourceRef:
    return SourceRef(kind=SourceKind.FHIR, ref=ref)


def fact(text: str, *refs: str) -> Claim:
    return Claim(text=text, kind=ClaimKind.FACT, citations=[fhir(r) for r in refs])


def result(*claims: Claim, status: str = "ok") -> AgentResult:
    return AgentResult(
        task_id=uuid4(), agent="test", bundle_version="test@0", status=status, claims=list(claims)
    )


@pytest.fixture
def gw(gateway):
    return gateway(pinned_patient="rossi-maria")


def test_pass_when_every_claim_is_supported(gw):
    verdict = verify(
        result(
            fact("Potassium 4.9 mmol/L (2026-12-11 07:30)", K_ROSSI),
            fact("Creatinine 2.4 mg/dL, up from earlier", CREAT_ROSSI),
            Claim(
                text="Renal function is worsening",
                kind=ClaimKind.INTERPRETATION,
                citations=[fhir(CREAT_ROSSI)],
            ),
        ),
        gw,
        patient_key="rossi-maria",
    )
    assert verdict.verdict is VerdictKind.PASS, verdict.reasons
    assert verdict.struck_claims == []


def test_wrong_number_is_struck_partial(gw):
    r = result(fact("Potassium 4.9 mmol/L", K_ROSSI), fact("Lactate 2.1 mmol/L", LACT_ROSSI))
    verdict = verify(r, gw)
    assert verdict.verdict is VerdictKind.PARTIAL
    assert verdict.struck_claims == [1]
    assert "2.1" in verdict.reasons[0]
    assert [c.text for c in surviving_claims(r, verdict)] == ["Potassium 4.9 mmol/L"]


def test_claim_citing_resource_the_principal_cannot_see(gw):
    """The session is pinned to Rossi; a claim citing Bianchi's potassium must not survive."""
    verdict = verify(
        result(fact("Potassium 4.9 mmol/L", K_ROSSI), fact("Potassium 5.6 mmol/L", K_BIANCHI)), gw
    )
    assert verdict.verdict is VerdictKind.PARTIAL and verdict.struck_claims == [1]
    assert "not visible" in verdict.reasons[0]


def test_director_sees_nothing_so_everything_fails(gateway, director):
    verdict = verify(result(fact("Potassium 4.9 mmol/L", K_ROSSI)), gateway(director))
    assert verdict.verdict is VerdictKind.FAIL and verdict.struck_claims == [0]


def test_cross_patient_citation_struck_even_without_pin(gateway):
    verdict = verify(result(fact("Potassium 5.6 mmol/L", K_BIANCHI)), gateway(), patient_key="rossi-maria")
    assert verdict.verdict is VerdictKind.FAIL and "another patient" in verdict.reasons[0]


def test_calculation_claim_must_match_calc_output(gw):
    run = gw.calc(
        "news2",
        resp_rate=24,
        spo2=93,
        on_oxygen=True,
        sys_bp=98,
        heart_rate=112,
        consciousness="A",
        temp_c=38.6,
    )
    assert run.output["total"] == 11

    def calc(text: str) -> Claim:
        return Claim(text=text, kind=ClaimKind.CALCULATION, citations=[run.ref()])

    verdict = verify(
        result(
            calc("NEWS2 11 (high risk)"),  # matches
            calc("NEWS2 9 (high risk)"),  # wrong total
            calc("NEWS2 2"),  # 2 is a component score, not the total
            calc("NEWS2 11 (medium risk)"),  # wrong band
            calc("NEWS2 11 with respiratory rate 24 and SpO2 93"),  # inputs may be quoted
            calc("NEWS2 11, heart rate 140"),  # 140 is not an input
        ),
        gw,
    )
    assert verdict.verdict is VerdictKind.PARTIAL
    assert verdict.struck_claims == [1, 2, 3, 5], verdict.reasons


def test_calculation_claim_with_unknown_run_is_struck(gw):
    fake = Claim(
        text="qSOFA 3 (positive)",
        kind=ClaimKind.CALCULATION,
        citations=[SourceRef(kind=SourceKind.CALC, ref="calc:qsofa:0000000000000000")],
    )
    verdict = verify(result(fake), gw)
    assert verdict.verdict is VerdictKind.FAIL and "not produced in this run" in verdict.reasons[0]


def test_qsofa_polarity_checked(gw):
    run = gw.calc("qsofa", resp_rate=24, sys_bp=98, altered_mentation=False)
    claims = [
        Claim(text=t, kind=ClaimKind.CALCULATION, citations=[run.ref()])
        for t in ("qSOFA 2 (positive)", "qSOFA 2 (negative)")
    ]
    assert verify(result(*claims), gw).struck_claims == [1]


def test_superseded_citation_is_struck(gw, store):
    old = store.get(K_ROSSI)
    store.put(dict(old, valueQuantity={"value": 5.2, "unit": "mmol/L"}))
    verdict = verify(result(fact("Potassium 4.9 mmol/L", K_ROSSI)), gw)
    assert verdict.verdict is VerdictKind.FAIL and "superseded" in verdict.reasons[0]


def test_unresolvable_and_unindexed_citations(gw):
    verdict = verify(
        result(
            fact("Potassium 4.9 mmol/L", "Observation/does-not-exist/_history/1"),
            Claim(
                text="Guideline says review",
                kind=ClaimKind.RECOMMENDATION,
                citations=[SourceRef(kind=SourceKind.RAG, ref="rag:sepsis#4.2")],
            ),
            fact("Potassium 4.9 mmol/L", K_ROSSI),
        ),
        gw,
    )
    assert verdict.verdict is VerdictKind.PARTIAL and verdict.struck_claims == [0, 1]


def test_unit_conversion_and_precision_tolerance(gw):
    verdict = verify(
        result(
            fact("Creatinine 212 µmol/L", CREAT_ROSSI),  # 2.4 mg/dL x 88.42
            fact("Creatinine about 2 mg/dL", CREAT_ROSSI),  # stated at lower precision
            fact("Creatinine 2.5 mg/dL", CREAT_ROSSI),
        ),
        gw,
    )
    assert verdict.struck_claims == [2], verdict.reasons


def test_schema_violation_is_struck(gw):
    bad = Claim.model_construct(text="Potassium 4.9", kind=ClaimKind.FACT, citations=[])
    r = result(fact("Potassium 4.9 mmol/L", K_ROSSI))
    r.claims.insert(0, bad)  # bypasses validation, as a buggy agent could
    verdict = verify(r, gw)
    assert verdict.struck_claims == [0] and "schema" in verdict.reasons[0]


def test_error_result_fails_and_empty_result_passes(gw):
    assert verify(result(status="error"), gw).verdict is VerdictKind.FAIL
    assert verify(result(status="abstain"), gw).verdict is VerdictKind.PASS


def test_judge_hook_can_strike(gw):
    verdict = verify(result(fact("Potassium 4.9 mmol/L", K_ROSSI)), gw, judge=lambda claim, sources: False)
    assert verdict.verdict is VerdictKind.FAIL and "judge" in verdict.reasons[0]


def test_numbers_in_ignores_dates_codes_and_windows():
    nums = [
        n.value
        for n in numbers_in("SpO2 93% at 2026-12-11 07:30 within 48 h; eGFR 21.5 mL/min/1.73m2, NEWS2 7")
    ]
    assert nums == [93.0, 21.5, 7.0]
    assert [n.value for n in numbers_in("potassium 5,6 mmol/L")] == [5.6]
