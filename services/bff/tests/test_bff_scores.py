"""NEWS2 series: computed by corsia_scores from the stored vitals, every point with calc and input refs.

No expected score is hard-coded: the test rebuilds each vital-sign set from the raw bundle on its own and
asks corsia_scores for the answer.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime

import corsia_scores
from bff_testkit import FERRI, RICCI, ROSSI, h, raw_resources

CODES = {
    "9279-1": "resp_rate",
    "59408-5": "spo2",
    "3151-8": "o2",
    "8480-6": "sys_bp",
    "8867-4": "heart_rate",
    "8310-5": "temp_c",
    "67775-7": "consciousness",
}
SCALE_EXT = "https://corsia.example/fhir/StructureDefinition/news2-spo2-scale"


def expected_runs(patient: str) -> dict[datetime, corsia_scores.CalcRun]:
    sets: dict[datetime, dict] = defaultdict(dict)
    for r in raw_resources():
        if r["resourceType"] != "Observation" or r["subject"]["reference"] != f"Patient/{patient}":
            continue
        name = CODES.get(r["code"]["coding"][0]["code"])
        if not name:
            continue
        s = sets[datetime.fromisoformat(r["effectiveDateTime"])]
        if name == "consciousness":
            s[name] = r["valueCodeableConcept"]["text"]
        else:
            s[name] = r["valueQuantity"]["value"]
            if name == "spo2":
                s["scale"] = next(
                    (e["valueInteger"] for e in r.get("extension", []) if e["url"] == SCALE_EXT), 1
                )
    return {
        t: corsia_scores.news2(
            resp_rate=s["resp_rate"],
            spo2=s["spo2"],
            spo2_scale=s["scale"],
            on_oxygen=s["o2"] > 0,
            sys_bp=s["sys_bp"],
            heart_rate=s["heart_rate"],
            consciousness=s["consciousness"],
            temp_c=s["temp_c"],
        )
        for t, s in sets.items()
    }


def test_rossi_news2_series_matches_corsia_scores(client, state):
    body = client.get(f"/api/patients/{ROSSI}/scores/news2", headers=h(FERRI)).json()
    series = body["series"]
    expected = expected_runs(ROSSI)
    assert len(series) == 24 == len(expected)
    assert body["incomplete_sets"] == []
    for point in series:
        run = expected[datetime.fromisoformat(point["at"])]
        assert point["total"] == run.output["total"]
        assert point["components"] == run.output["components"]
        assert point["risk"] == run.output["risk"]
        assert point["calc_ref"]["kind"] == "calc"
        assert point["calc_ref"]["ref"] == point["calc"]["run_id"] == run.run_id  # same inputs, same run id
        assert point["calc"]["name"] == "news2"
        # every input ref is a stored vital sign taken at that time
        assert len(point["input_refs"]) == 7
        for ref in point["input_refs"]:
            res = state.store.get(ref["ref"])
            assert res is not None and res["effectiveDateTime"] == point["at"]
    # times run hourly from 10 Dec 09:00 to 11 Dec 08:00 (Europe/Rome)
    assert series[0]["at"].startswith("2026-12-10T09:00") and series[-1]["at"].startswith("2026-12-11T08:00")
    peak = max(expected.items(), key=lambda kv: (kv[1].output["total"], -kv[0].timestamp()))
    assert body["peak"]["total"] == peak[1].output["total"]
    assert datetime.fromisoformat(body["peak"]["at"]) == peak[0]
    assert body["latest"]["at"] == series[-1]["at"]


def test_rossi_story_shape(client):
    """The story the data was written for: worse overnight, peak in the small hours, better by 08:00."""
    series = client.get(f"/api/patients/{ROSSI}/scores/news2", headers=h(FERRI)).json()["series"]
    totals = {
        p["at"][11:16] + ("" if p["at"].startswith("2026-12-11") else "-10"): p["total"] for p in series
    }
    assert totals["09:00-10"] <= 1
    peak_hour = max(series, key=lambda p: p["total"])["at"]
    assert "2026-12-11T01:00" <= peak_hour <= "2026-12-11T04:00"
    assert totals["08:00"] < max(totals.values())
    assert series[-1]["risk"] in ("medium", "high")


def test_ricci_uses_spo2_scale_2_and_oxygen(client):
    series = client.get(f"/api/patients/{RICCI}/scores/news2", headers=h(FERRI)).json()["series"]
    assert series and all(p["inputs"]["spo2_scale"] == 2 and p["inputs"]["on_oxygen"] for p in series)
    expected = expected_runs(RICCI)
    for p in series:
        assert p["total"] == expected[datetime.fromisoformat(p["at"])].output["total"]


def test_fractional_vitals_take_the_higher_risk_row_and_are_reported():
    # round() is half-to-even (20.5 -> 20, 0 points); the series must score 21 (2 points) and say so.
    from corsia_agents.store import InMemoryFhirStore
    from corsia_bff.chart import news2_series

    when = "2026-12-11T08:00:00+01:00"
    values = {"9279-1": 20.5, "59408-5": 97, "3151-8": 0, "8480-6": 128, "8867-4": 90.5, "8310-5": 37.0}
    resources = [{"resourceType": "Patient", "id": "frac"}]
    for code, value in values.items():
        resources.append(
            {
                "resourceType": "Observation",
                "id": f"frac-{code}",
                "status": "final",
                "code": {"coding": [{"system": "http://loinc.org", "code": code}]},
                "subject": {"reference": "Patient/frac"},
                "effectiveDateTime": when,
                "valueQuantity": {"value": value, "unit": ""},
            }
        )
    resources.append(
        {
            "resourceType": "Observation",
            "id": "frac-acvpu",
            "status": "final",
            "code": {"coding": [{"system": "http://loinc.org", "code": "67775-7"}]},
            "subject": {"reference": "Patient/frac"},
            "effectiveDateTime": when,
            "valueCodeableConcept": {"text": "A"},
        }
    )
    point = news2_series(InMemoryFhirStore(resources), "frac")["latest"]
    assert point["inputs"]["resp_rate"] == 21 and point["components"]["resp_rate"] == 2
    assert point["inputs"]["heart_rate"] == 91 and point["components"]["heart_rate"] == 1
    assert point["total"] == 3
    assert "resp_rate 20.5 is not a whole number: scored as 21 (higher-risk row)" in point["assumptions"]
    assert "heart_rate 90.5 is not a whole number: scored as 91 (higher-risk row)" in point["assumptions"]
