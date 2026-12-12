"""Score inputs from FHIR vitals: no silent rounding, unit checks, and readings taken at different times."""

from __future__ import annotations

import pytest
from corsia_agents.clinical import vitals_snapshot
from corsia_scores import news2, qsofa

WHEN = "2026-12-11T08:00:00+01:00"


def obs(slug: str, code: str, value=None, unit: str | None = "", when: str = WHEN, coded: str | None = None):
    res = {
        "resourceType": "Observation",
        "id": f"p-{slug}",
        "meta": {"versionId": "1"},
        "status": "final",
        "code": {"coding": [{"system": "http://loinc.org", "code": code}]},
        "subject": {"reference": "Patient/p"},
        "effectiveDateTime": when,
    }
    if coded is not None:
        res["valueCodeableConcept"] = {"coding": [{"code": coded}], "text": coded}
    else:
        res["valueQuantity"] = {"value": value, "unit": unit}
    return res


def vitals(rr=16, spo2=97, sbp=128, hr=78, temp=37.0, acvpu="A", o2=0, units=None, whens=None):
    units = {"rr": "/min", "spo2": "%", "sbp": "mm[Hg]", "hr": "/min", "temp": "Cel", **(units or {})}
    whens = {**dict.fromkeys(("rr", "spo2", "sbp", "hr", "temp", "acvpu", "o2"), WHEN), **(whens or {})}
    return [
        obs("rr", "9279-1", rr, units["rr"], whens["rr"]),
        obs("spo2", "59408-5", spo2, units["spo2"], whens["spo2"]),
        obs("sbp", "8480-6", sbp, units["sbp"], whens["sbp"]),
        obs("hr", "8867-4", hr, units["hr"], whens["hr"]),
        obs("temp", "8310-5", temp, units["temp"], whens["temp"]),
        obs("acvpu", "67775-7", coded=acvpu, when=whens["acvpu"]),
        obs("o2", "3151-8", o2, "L/min", whens["o2"]),
    ]


def test_whole_number_readings_need_no_note():
    snap = vitals_snapshot(vitals())
    assert snap.missing == [] and snap.assumptions == []
    assert news2(**snap.news2_inputs()).output["total"] == 0


@pytest.mark.parametrize(
    ("overrides", "param", "expected", "points"),
    [
        # Python's round() is half-to-even: 20.5 -> 20 (0 points) but 21.5 -> 22. NEWS2 must not depend on
        # the parity of the integer part; the value between rows takes the higher-risk row.
        (dict(rr=20.5), "resp_rate", 21, 2),
        (dict(rr=8.5), "resp_rate", 8, 3),
        (dict(hr=90.5), "heart_rate", 91, 1),
        (dict(hr=50.5), "heart_rate", 50, 1),
        (dict(sbp=110.5), "sys_bp", 110, 1),
        (dict(sbp=100.5), "sys_bp", 100, 2),
        (dict(spo2=95.5), "spo2", 95, 1),
        (dict(spo2=93.5), "spo2", 93, 2),
    ],
)
def test_fractional_readings_take_the_higher_risk_row_and_are_reported(overrides, param, expected, points):
    snap = vitals_snapshot(vitals(**overrides))
    inputs = snap.news2_inputs()
    assert inputs[param] == expected
    assert news2(**inputs).output["components"][param] == points
    assert any("is not a whole number" in a for a in snap.assumptions)


@pytest.mark.parametrize(
    ("rr", "sbp", "score"),
    [
        (21.5, 120, 0),  # 21.5 is not >= 22 (round() would give 22 -> 1 point)
        (22.0, 120, 1),
        (16, 100.5, 0),  # 100.5 is not <= 100 (round() would give 100 -> 1 point)
        (16, 100.0, 1),
        (21.9, 100.1, 0),
        (22.1, 99.9, 2),
    ],
)
def test_qsofa_conversion_is_exact(rr, sbp, score):
    snap = vitals_snapshot(vitals(rr=rr, sbp=sbp))
    assert qsofa(**snap.qsofa_inputs()).output["score"] == score


@pytest.mark.parametrize(
    ("units", "missing"),
    [
        ({"spo2": "1"}, "SpO2 recorded in '1'"),  # fraction: 0.97 would otherwise score as 0 %
        ({"sbp": "kPa"}, "Systolic BP recorded in 'kPa'"),
        ({"temp": "[degF]"}, "Temperature recorded in °F"),
        ({"rr": "/h"}, "Respiratory rate recorded in '/h'"),
    ],
)
def test_unrecognised_units_are_missing_not_scored(units, missing):
    spo2 = 0.97 if units.get("spo2") == "1" else 97
    snap = vitals_snapshot(vitals(spo2=spo2, units=units))
    assert any(m.startswith(missing) for m in snap.missing)
    assert snap.news2_inputs() is None


@pytest.mark.parametrize(
    "units",
    [
        {"rr": "breaths/min", "hr": "beats/min", "sbp": "mmHg", "temp": "°C"},
        {"hr": "{beats}/min", "rr": "/min"},
    ],
)
def test_common_unit_spellings_are_accepted(units):
    snap = vitals_snapshot(vitals(units=units))
    assert snap.missing == []


def test_missing_unit_is_read_in_the_expected_unit_and_said():
    snap = vitals_snapshot(vitals(units={"hr": None}))
    assert snap.missing == []
    assert "Heart rate has no unit recorded: read as /min" in snap.assumptions


def test_readings_from_different_times_are_reported():
    snap = vitals_snapshot(vitals(whens={"temp": "2026-12-10T20:00:00+01:00"}))
    assert news2(**snap.news2_inputs()).output["total"] == 0  # still scored ...
    notes = [a for a in snap.assumptions if a.startswith("Readings were not all taken together")]
    assert notes == [  # ... but the gap is stated, naming the oldest reading
        "Readings were not all taken together: the oldest used, Temperature, is from "
        "2026-12-10T20:00:00+01:00 (12 h before the newest)"
    ]


def test_same_time_readings_have_no_time_note():
    assert not any("taken together" in a for a in vitals_snapshot(vitals()).assumptions)
