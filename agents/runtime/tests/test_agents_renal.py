"""Results reader renal path: which creatinine values reach KDIGO and CKD-EPI, in which unit."""

from __future__ import annotations

from corsia_agents.agents import AGENTS
from corsia_agents.llm import FakeLLMClient, dev_responder
from corsia_agents.verifier import verify
from corsia_schemas import VerdictKind

PID = "edge-patient"


def creatinine(slug: str, when: str, value: float, unit: str, code: str = "2160-0", ucum: str | None = None):
    q = {"value": value, "unit": unit}
    if ucum:
        q |= {"system": "http://unitsofmeasure.org", "code": ucum}
    return {
        "resourceType": "Observation",
        "id": f"{PID}-{slug}",
        "status": "final",
        "category": [{"coding": [{"code": "laboratory"}]}],
        "code": {"coding": [{"system": "http://loinc.org", "code": code, "display": "Creatinine"}]},
        "subject": {"reference": f"Patient/{PID}"},
        "effectiveDateTime": when,
        "valueQuantity": q,
    }


def run_reader(store, gateway, task, doctor, *observations):
    store.put(
        {"resourceType": "Patient", "id": PID, "gender": "female", "birthDate": "1952-03-01"}  # 74 y
    )
    for o in observations:
        store.put(o)
    gw = gateway(doctor, agent="results_reader@test", pinned_patient=PID)
    result = AGENTS["results_reader"].run(
        task("results_reader", doctor, PID), gw, FakeLLMClient(dev_responder)
    )
    return result, gw


def texts(result):
    return [c.text for c in result.claims]


def test_umol_l_creatinine_is_converted_not_dropped(store, gateway, task, doctor):
    result, gw = run_reader(
        store,
        gateway,
        task,
        doctor,
        creatinine("c1", "2026-11-14T09:00:00+01:00", 88, "µmol/L", ucum="umol/L"),
        creatinine("c2", "2026-12-11T07:30:00+01:00", 212, "µmol/L", ucum="umol/L"),
    )
    kdigo = [t for t in texts(result) if t.startswith("KDIGO")]
    # 212/88.4 = 2.398 mg/dL; 88/88.4 = 0.995 mg/dL; ratio 2.409 -> stage 2
    assert kdigo == [
        "KDIGO AKI stage 2: creatinine 2.4 mg/dL is 2.4x the baseline 1 mg/dL (converted from µmol/L)"
    ]
    assert any(t.startswith("eGFR 20.") for t in texts(result))
    assert verify(result, gw.fork("verifier"), patient_key=PID).verdict is VerdictKind.PASS


def test_newest_creatinine_in_unknown_unit_blocks_renal_scores(store, gateway, task, doctor):
    # Before: the mg/dL values were kept and the older 1.6 was reported as the "current" creatinine.
    result, _ = run_reader(
        store,
        gateway,
        task,
        doctor,
        creatinine("c1", "2026-11-14T09:00:00+01:00", 1.0, "mg/dL"),
        creatinine("c2", "2026-12-10T06:10:00+01:00", 1.6, "mg/dL"),
        creatinine("c3", "2026-12-11T07:30:00+01:00", 2.4, "mg/L"),
    )
    assert not any(t.startswith(("KDIGO", "eGFR")) for t in texts(result))
    assert "latest creatinine is in an unrecognised unit ('mg/L'); renal function not assessed" in (
        result.missing_data
    )


def test_creatinine_under_both_loinc_codes_is_one_series(store, gateway, task, doctor):
    # 2160-0 (serum/plasma) and 38483-4 (blood) are both accepted; the newest value must win whichever code
    # it carries. Before, only the first code group found was used, so the 2.4 below was ignored.
    result, _ = run_reader(
        store,
        gateway,
        task,
        doctor,
        creatinine("c1", "2026-11-14T09:00:00+01:00", 1.0, "mg/dL", code="2160-0"),
        creatinine("c2", "2026-12-11T07:30:00+01:00", 2.4, "mg/dL", code="38483-4"),
    )
    assert any(t.startswith("KDIGO AKI stage 2: creatinine 2.4 mg/dL") for t in texts(result))


def test_lowercase_mg_dl_is_accepted(store, gateway, task, doctor):
    result, _ = run_reader(
        store,
        gateway,
        task,
        doctor,
        creatinine("c1", "2026-11-14T09:00:00+01:00", 1.0, "mg/dl"),
        creatinine("c2", "2026-12-11T07:30:00+01:00", 1.6, "mg/dl"),
    )
    assert any(t.startswith("KDIGO AKI stage 1") for t in texts(result))


def test_unassessed_kdigo_criteria_are_listed(store, gateway, task, doctor):
    result, _ = run_reader(
        store,
        gateway,
        task,
        doctor,
        creatinine("c1", "2026-11-14T09:00:00+01:00", 1.0, "mg/dL"),
        creatinine("c2", "2026-12-11T07:30:00+01:00", 1.1, "mg/dL"),
    )
    assert any(t.startswith("KDIGO AKI stage 0") for t in texts(result))
    assert "KDIGO AKI not assessed: urine output criteria (no urine output given)" in result.missing_data
    assert any(
        m.startswith("KDIGO AKI not assessed: creatinine rise within 48 h") for m in result.missing_data
    )


def test_egfr_states_steady_state_caveat(store, gateway, task, doctor):
    aki, _ = run_reader(
        store,
        gateway,
        task,
        doctor,
        creatinine("c1", "2026-11-14T09:00:00+01:00", 1.0, "mg/dL"),
        creatinine("c2", "2026-12-11T07:30:00+01:00", 2.4, "mg/dL"),
    )
    egfr = [t for t in texts(aki) if t.startswith("eGFR")]
    assert egfr and egfr[0].endswith("; not valid while creatinine is changing in acute kidney injury)")


def test_egfr_without_aki_says_it_assumes_stable_creatinine(store, gateway, task, doctor):
    result, gw = run_reader(
        store,
        gateway,
        task,
        doctor,
        creatinine("c1", "2026-11-14T09:00:00+01:00", 1.0, "mg/dL"),
        creatinine("c2", "2026-12-11T07:30:00+01:00", 1.0, "mg/dL"),
    )
    egfr = [t for t in texts(result) if t.startswith("eGFR")]
    assert egfr and egfr[0].endswith("; assumes stable creatinine)")
    assert verify(result, gw.fork("verifier"), patient_key=PID).verdict is VerdictKind.PASS
