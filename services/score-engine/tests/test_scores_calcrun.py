"""CalcRun: run_id stability and input-order independence, ref(), registry and dispatch."""

from __future__ import annotations

import hashlib
import json

import pytest
from corsia_schemas import SourceKind, SourceRef
from corsia_scores import CALCS, CalcRun, egfr_ckd_epi_2021, kdigo_aki, news2, qsofa, run
from pydantic import ValidationError

NEWS2_INPUTS = dict(
    resp_rate=26,
    spo2=91,
    spo2_scale=1,
    on_oxygen=False,
    sys_bp=98,
    heart_rate=118,
    consciousness="C",
    temp_c=38.9,
)


def test_run_id_format_and_hash():
    r = news2(**NEWS2_INPUTS)
    canonical = json.dumps(r.inputs, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(f"news2|1.1.0|{canonical}".encode()).hexdigest()[:16]
    assert r.run_id == f"calc:news2:{digest}"
    assert r.name == "news2"
    assert r.version == "1.1.0"


def test_run_id_is_stable_across_calls():
    assert news2(**NEWS2_INPUTS).run_id == news2(**NEWS2_INPUTS).run_id
    # Pinned value: a change here means the canonical form or the version changed.
    assert news2(**NEWS2_INPUTS).run_id == "calc:news2:7c275ee4331dac5d"


def test_run_id_is_independent_of_argument_order():
    forward = news2(**NEWS2_INPUTS)
    backward = news2(**dict(reversed(list(NEWS2_INPUTS.items()))))
    assert forward.run_id == backward.run_id
    a = kdigo_aki(
        baseline_creatinine_mg_dl=1.0, current_creatinine_mg_dl=2.4, urine_ml_kg_h=0.4, urine_hours=8
    )
    b = kdigo_aki(
        urine_hours=8, urine_ml_kg_h=0.4, current_creatinine_mg_dl=2.4, baseline_creatinine_mg_dl=1.0
    )
    assert a.run_id == b.run_id


def test_default_spo2_scale_same_as_explicit_scale_1():
    explicit = news2(**NEWS2_INPUTS)
    implicit = news2(**{k: v for k, v in NEWS2_INPUTS.items() if k != "spo2_scale"})
    assert explicit.run_id == implicit.run_id


def test_run_id_changes_with_inputs():
    assert news2(**NEWS2_INPUTS).run_id != news2(**{**NEWS2_INPUTS, "heart_rate": 119}).run_id


def test_run_id_does_not_depend_on_input_refs():
    ref = SourceRef(kind=SourceKind.FHIR, ref="Observation/obs-hr-1/_history/1")
    with_ref = news2(**NEWS2_INPUTS, input_refs=[ref])
    assert with_ref.run_id == news2(**NEWS2_INPUTS).run_id
    assert with_ref.input_refs == [ref]


def test_input_refs_accept_any_sequence_and_reject_non_refs():
    ref = SourceRef(kind=SourceKind.FHIR, ref="Observation/a/_history/2")
    assert qsofa(resp_rate=20, sys_bp=110, altered_mentation=False, input_refs=(ref,)).input_refs == [ref]
    with pytest.raises(ValueError, match="SourceRef"):
        qsofa(resp_rate=20, sys_bp=110, altered_mentation=False, input_refs=["Observation/a"])


def test_ref_for_each_calc():
    n = news2(**NEWS2_INPUTS).ref()
    assert n.kind is SourceKind.CALC
    assert n.ref.startswith("calc:news2:")
    assert n.label == "news2 14 (high, red score)"
    e = egfr_ckd_epi_2021(creatinine_mg_dl=2.4, age=74, sex="female").ref()
    assert e.label == "egfr_ckd_epi_2021 20.7 mL/min/1.73m2"
    k = kdigo_aki(baseline_creatinine_mg_dl=1.0, current_creatinine_mg_dl=2.4).ref()
    assert k.label == "kdigo_aki stage 2 (2.4x baseline, some criteria not assessed)"
    full = kdigo_aki(
        baseline_creatinine_mg_dl=1.0,
        current_creatinine_mg_dl=2.4,
        rise_48h_mg_dl=0.8,
        urine_ml_kg_h=0.6,
        urine_hours=6,
        on_rrt=False,
    ).ref()
    assert full.label == "kdigo_aki stage 2 (2.4x baseline)"
    q = qsofa(resp_rate=26, sys_bp=98, altered_mentation=True).ref()
    assert q.label == "qsofa 3/3 (positive)"


def test_calc_run_is_frozen():
    r = qsofa(resp_rate=20, sys_bp=110, altered_mentation=False)
    with pytest.raises(ValidationError):
        r.name = "other"  # type: ignore[misc]


def test_calc_run_round_trips_through_json():
    r = news2(**NEWS2_INPUTS, input_refs=[SourceRef(kind=SourceKind.FHIR, ref="Observation/x/_history/1")])
    again = CalcRun.model_validate_json(r.model_dump_json())
    assert again == r
    assert again.ref() == r.ref()


def test_calc_run_rejects_tampered_run_id():
    r = qsofa(resp_rate=20, sys_bp=110, altered_mentation=False)
    data = r.model_dump()
    data["inputs"]["sys_bp"] = 90
    with pytest.raises(ValidationError, match="does not match"):
        CalcRun.model_validate(data)


def test_calc_run_fills_run_id_when_omitted():
    r = CalcRun(name="custom", version="0.1.0", inputs={"b": 1, "a": 2}, output={"x": 1})
    assert r.run_id.startswith("calc:custom:")
    assert r.ref().label == 'custom {"x":1}'  # unknown calc: canonical output as the short result


def test_registry_and_dispatch():
    assert set(CALCS) == {"news2", "egfr_ckd_epi_2021", "kdigo_aki", "qsofa"}
    via_run = run("news2", **NEWS2_INPUTS)
    assert via_run == news2(**NEWS2_INPUTS)
    q = run("qsofa", resp_rate=22, sys_bp=100, altered_mentation=False)
    assert q.output == {"score": 2, "positive": True}


def test_run_unknown_name_is_key_error():
    with pytest.raises(KeyError, match="unknown calculation"):
        run("sofa", resp_rate=20)


def test_run_with_wrong_arguments_is_value_error():
    with pytest.raises(ValueError, match="qsofa"):
        run("qsofa", resp_rate=20, sys_bp=110)  # missing altered_mentation
    with pytest.raises(ValueError, match="qsofa"):
        run("qsofa", resp_rate=20, sys_bp=110, altered_mentation=False, gcs=14)


def test_run_propagates_validation_errors():
    with pytest.raises(ValueError, match="temp_c"):
        run("news2", **{**NEWS2_INPUTS, "temp_c": 50.0})
