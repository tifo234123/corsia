# ruff: noqa: E501  (data tables read better on one line)
"""Generate the synthetic FHIR R4 bundles in data/synthetic/ (Internal Medicine 2, 11 Dec 2026).

Every person here is invented. The numbers follow the UI mock-up (prototype/index.html) so that the
scores the platform computes match what the mock-up shows: NEWS2 for Maria Rossi peaks at 13 at 02:00
and is 6 at 08:00 on 11 Dec 2026 ("now" is 09:41 Europe/Rome).

Run from the repo root:  .venv/Scripts/python.exe data/generate_synthetic.py
The output is deterministic, so re-running it gives byte-identical files.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

OUT = Path(__file__).resolve().parent / "synthetic"
BASE = "http://corsia.local/fhir"
TZ = "+01:00"  # Europe/Rome in December (CET)
LAST_UPDATED = "2026-12-11T09:41:00+01:00"

LOINC = "http://loinc.org"
SNOMED = "http://snomed.info/sct"
UCUM = "http://unitsofmeasure.org"
ATC = "http://www.whocc.no/atc"
OBS_CAT = "http://terminology.hl7.org/CodeSystem/observation-category"
INTERP = "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation"
ACT_CODE = "http://terminology.hl7.org/CodeSystem/v3-ActCode"
ROUTE = SNOMED
ACVPU = "https://corsia.example/fhir/CodeSystem/acvpu"
BED_ID = "https://corsia.example/fhir/sid/bed"
MRN = "https://corsia.example/fhir/sid/mrn"
SPO2_SCALE_EXT = "https://corsia.example/fhir/StructureDefinition/news2-spo2-scale"
SYNTHETIC_TAG = {
    "system": "https://corsia.example/fhir/CodeSystem/data-origin",
    "code": "synthetic",
    "display": "Synthetic data, no real patient",
}


def ts(day: int, hhmm: str, month: int = 12) -> str:
    return f"2026-{month:02d}-{day:02d}T{hhmm}:00{TZ}"


def meta() -> dict[str, Any]:
    return {"versionId": "1", "lastUpdated": LAST_UPDATED, "tag": [SYNTHETIC_TAG]}


def subj(key: str) -> dict[str, str]:
    return {"reference": f"Patient/{key}"}


# ─────────────────────────── code tables (also rendered into README.md) ───────────────────────────
VITALS = {
    "resp_rate": ("9279-1", "Respiratory rate", "/min", "/min"),
    "spo2": ("59408-5", "Oxygen saturation in Arterial blood by Pulse oximetry", "%", "%"),
    "o2_flow": ("3151-8", "Inhaled oxygen flow rate", "L/min", "L/min"),
    "sys_bp": ("8480-6", "Systolic blood pressure", "mm[Hg]", "mmHg"),
    "dia_bp": ("8462-4", "Diastolic blood pressure", "mm[Hg]", "mmHg"),
    "heart_rate": ("8867-4", "Heart rate", "/min", "beats/min"),
    "temp": ("8310-5", "Body temperature", "Cel", "°C"),
    "acvpu": ("67775-7", "Level of responsiveness", None, None),
}
SPO2_VITALS_PROFILE_CODE = ("2708-6", "Oxygen saturation in Arterial blood")

LABS = {
    "creatinine": ("2160-0", "Creatinine [Mass/volume] in Serum or Plasma", "mg/dL", (0.5, 1.1)),
    "lactate": ("2524-7", "Lactate [Moles/volume] in Venous blood", "mmol/L", (0.5, 2.0)),
    "crp": ("1988-5", "C reactive protein [Mass/volume] in Serum or Plasma", "mg/L", (0.0, 5.0)),
    "potassium": ("2823-3", "Potassium [Moles/volume] in Serum or Plasma", "mmol/L", (3.5, 5.1)),
    "wbc": ("6690-2", "Leukocytes [#/volume] in Blood by Automated count", "10*9/L", (4.0, 10.0)),
    "pco2": ("2019-8", "Carbon dioxide [Partial pressure] in Arterial blood", "kPa", (4.7, 6.0)),
    "urine": ("9187-6", "Urine output", "mL", None),
    "weight": ("29463-7", "Body weight", "kg", None),
}
LAB_TEXT = {
    "creatinine": "Creatinine",
    "lactate": "Lactate",
    "crp": "CRP",
    "potassium": "Potassium",
    "wbc": "WBC",
    "pco2": "pCO2 (arterial)",
    "urine": "Urine output",
    "weight": "Body weight",
}
BLOOD_CULTURE = ("600-7", "Bacteria identified in Blood by Culture")

ACVPU_CODES = {
    "A": ("248234008", "Mentally alert"),
    "C": ("130987000", "Acute confusion"),
    "V": ("300202002", "Responds to voice"),
    "P": ("450847001", "Responds to pain"),
    "U": ("422768004", "Unresponsive"),
}

CONDITIONS = {
    "ckd3": ("433144002", "Chronic kidney disease stage 3"),
    "htn": ("38341003", "Hypertensive disorder, systemic arterial"),
    "vomiting": ("422400008", "Vomiting"),
    "hf": ("84114007", "Heart failure"),
    "copd": ("13645005", "Chronic obstructive lung disease"),
    "hypercapnic": ("65710008", "Acute respiratory failure"),
    "pneumonia": ("233604007", "Pneumonia"),
    "cellulitis": ("128045006", "Cellulitis"),
    "t2dm": ("44054006", "Diabetes mellitus type 2"),
}
ALLERGY = {
    "penicillin": ("764146007", "Penicillin"),
    "rash": ("271807003", "Eruption of skin"),
    "nka": ("716186003", "No known allergy"),
}
DRUGS = {
    "meropenem": ("J01DH02", "meropenem"),
    "ramipril": ("C09AA05", "ramipril"),
    "paracetamol": ("N02BE01", "paracetamol"),
    "nacl": ("B05BB01", "sodium chloride 0.9% (electrolytes)"),
    "enoxaparin": ("B01AB05", "enoxaparin"),
    "spironolactone": ("C03DA01", "spironolactone"),
    "furosemide": ("C03CA01", "furosemide"),
    "tiotropium": ("R03BB04", "tiotropium bromide"),
    "salbutamol": ("R03AC02", "salbutamol"),
    "ceftriaxone": ("J01DD04", "ceftriaxone"),
    "amoxiclav": ("J01CR02", "amoxicillin and beta-lactamase inhibitor"),
}
ROUTES = {
    "iv": ("47625008", "Intravenous route"),
    "po": ("26643006", "Oral route"),
    "sc": ("34206005", "Subcutaneous route"),
    "inh": ("18679011000001101", "Inhalation"),
}
MISC_SNOMED = {
    "no_growth": ("264868006", "No growth"),
    "blood_specimen": ("119297000", "Blood specimen"),
    "bed": ("bd", "Bed"),
}


# ─────────────────────────── resource builders ───────────────────────────
def patient(key: str, given: str, family: str, gender: str, birth: str, mrn: str) -> dict:
    return {
        "resourceType": "Patient",
        "id": key,
        "meta": meta(),
        "identifier": [{"system": MRN, "value": mrn}],
        "name": [{"use": "official", "family": family, "given": [given]}],
        "gender": gender,
        "birthDate": birth,
    }


def bed_location(bed: int) -> dict:
    return {
        "resourceType": "Location",
        "id": f"im2-bed-{bed:02d}",
        "meta": meta(),
        "identifier": [{"system": BED_ID, "value": str(bed)}],
        "status": "active",
        "name": f"Bed {bed}",
        "mode": "instance",
        "physicalType": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/location-physical-type",
                    "code": "bd",
                    "display": "Bed",
                }
            ]
        },
        "partOf": {"reference": "Location/im2"},
    }


def ward_location() -> dict:
    return {
        "resourceType": "Location",
        "id": "im2",
        "meta": meta(),
        "status": "active",
        "name": "Internal Medicine 2",
        "mode": "instance",
        "physicalType": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/location-physical-type",
                    "code": "wa",
                    "display": "Ward",
                }
            ]
        },
    }


def encounter(key: str, bed: int, start: str, reason: tuple[str, str]) -> dict:
    return {
        "resourceType": "Encounter",
        "id": f"enc-{key}",
        "meta": meta(),
        "status": "in-progress",
        "class": {"system": ACT_CODE, "code": "IMP", "display": "inpatient encounter"},
        "subject": subj(key),
        "period": {"start": start},
        "reasonCode": [{"coding": [{"system": SNOMED, "code": reason[0], "display": reason[1]}]}],
        "location": [
            {
                "location": {"reference": f"Location/im2-bed-{bed:02d}", "display": f"Bed {bed}"},
                "status": "active",
                "period": {"start": start},
            },
        ],
        "serviceProvider": {"display": "Internal Medicine 2"},
    }


def condition(
    key: str, cid: str, code: tuple[str, str], onset: str, category: str = "problem-list-item"
) -> dict:
    return {
        "resourceType": "Condition",
        "id": f"{key}-cond-{cid}",
        "meta": meta(),
        "clinicalStatus": {
            "coding": [
                {"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}
            ]
        },
        "verificationStatus": {
            "coding": [
                {"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}
            ]
        },
        "category": [
            {
                "coding": [
                    {"system": "http://terminology.hl7.org/CodeSystem/condition-category", "code": category}
                ]
            }
        ],
        "code": {"coding": [{"system": SNOMED, "code": code[0], "display": code[1]}], "text": code[1]},
        "subject": subj(key),
        "onsetDateTime": onset,
        "recordedDate": onset,
    }


def obs(
    key: str,
    oid: str,
    category: str,
    code: tuple[str, str],
    at: str,
    *,
    value: float | None = None,
    unit: str | None = None,
    ucum: str | None = None,
    value_cc: dict | None = None,
    ref_range: tuple[float, float] | None = None,
    interpretation: str | None = None,
    extra_codings: list[tuple[str, str]] = (),
    extensions: list[dict] | None = None,
    status: str = "final",
    issued: str | None = None,
    encounter_ref: bool = True,
) -> dict:
    codings = [{"system": LOINC, "code": code[0], "display": code[1]}]
    codings += [{"system": LOINC, "code": c, "display": d} for c, d in extra_codings]
    r: dict[str, Any] = {
        "resourceType": "Observation",
        "id": f"{key}-{oid}",
        "meta": meta(),
        "status": status,
        "category": [{"coding": [{"system": OBS_CAT, "code": category}]}],
        "code": {"coding": codings, "text": code[1]},
        "subject": subj(key),
        "effectiveDateTime": at,
        "issued": issued or at,
    }
    if encounter_ref:
        r["encounter"] = {"reference": f"Encounter/enc-{key}"}
    if extensions:
        r["extension"] = extensions
    if value is not None:
        r["valueQuantity"] = {"value": value, "unit": unit, "system": UCUM, "code": ucum or unit}
    if value_cc is not None:
        r["valueCodeableConcept"] = value_cc
    if ref_range:
        r["referenceRange"] = [
            {
                "low": {"value": ref_range[0], "unit": unit, "system": UCUM, "code": ucum or unit},
                "high": {"value": ref_range[1], "unit": unit, "system": UCUM, "code": ucum or unit},
            }
        ]
    if interpretation:
        disp = {"N": "Normal", "H": "High", "HH": "Critical high", "L": "Low"}[interpretation]
        r["interpretation"] = [{"coding": [{"system": INTERP, "code": interpretation, "display": disp}]}]
    return r


def stamp(at: str) -> str:
    """'2026-12-10T09:00:00+01:00' -> '20261210-0900' for ids."""
    return at[0:4] + at[5:7] + at[8:10] + "-" + at[11:13] + at[14:16]


def vital_set(
    key: str,
    at: str,
    *,
    rr: int,
    spo2: int,
    o2: float,
    sbp: int,
    dbp: int,
    hr: int,
    acvpu: str,
    temp: float,
    spo2_scale: int | None = None,
) -> list[dict]:
    s = stamp(at)
    v = VITALS
    spo2_ext = [{"url": SPO2_SCALE_EXT, "valueInteger": spo2_scale}] if spo2_scale else None
    cons = ACVPU_CODES[acvpu]
    return [
        obs(key, f"rr-{s}", "vital-signs", v["resp_rate"][:2], at, value=rr, unit=v["resp_rate"][2]),
        obs(
            key,
            f"spo2-{s}",
            "vital-signs",
            v["spo2"][:2],
            at,
            value=spo2,
            unit="%",
            extra_codings=[SPO2_VITALS_PROFILE_CODE],
            extensions=spo2_ext,
        ),
        obs(key, f"o2-{s}", "vital-signs", v["o2_flow"][:2], at, value=o2, unit="L/min"),
        obs(key, f"sbp-{s}", "vital-signs", v["sys_bp"][:2], at, value=sbp, unit="mmHg", ucum="mm[Hg]"),
        obs(key, f"dbp-{s}", "vital-signs", v["dia_bp"][:2], at, value=dbp, unit="mmHg", ucum="mm[Hg]"),
        obs(key, f"hr-{s}", "vital-signs", v["heart_rate"][:2], at, value=hr, unit="beats/min", ucum="/min"),
        obs(
            key,
            f"acvpu-{s}",
            "survey",
            v["acvpu"][:2],
            at,
            value_cc={
                "coding": [
                    {
                        "system": ACVPU,
                        "code": acvpu,
                        "display": {
                            "A": "Alert",
                            "C": "New confusion",
                            "V": "Voice",
                            "P": "Pain",
                            "U": "Unresponsive",
                        }[acvpu],
                    },
                    {"system": SNOMED, "code": cons[0], "display": cons[1]},
                ],
                "text": acvpu,
            },
        ),
        obs(key, f"temp-{s}", "vital-signs", v["temp"][:2], at, value=temp, unit="°C", ucum="Cel"),
    ]


def lab(
    key: str,
    name: str,
    at: str,
    value: float,
    *,
    interpretation: str | None = None,
    issued: str | None = None,
    seq: str = "",
    encounter_ref: bool = True,
) -> dict:
    code, display, unit, rr = LABS[name]
    short = LAB_TEXT.get(name, display)
    if interpretation is None and rr:
        interpretation = "H" if value > rr[1] else "L" if value < rr[0] else "N"
    r = obs(
        key,
        f"{name}-{stamp(at)}{seq}",
        "laboratory",
        (code, display),
        at,
        value=value,
        unit=unit,
        ref_range=rr,
        interpretation=interpretation,
        issued=issued,
        encounter_ref=encounter_ref,
    )
    r["code"]["text"] = short
    return r


def med_request(
    key: str,
    mid: str,
    drug: str,
    *,
    dose: float,
    dose_unit: str,
    route: str,
    text: str,
    authored: str,
    status: str = "active",
    period_h: int | None = None,
    status_reason: str | None = None,
    prn: bool = False,
) -> dict:
    atc = DRUGS[drug]
    di: dict[str, Any] = {
        "text": text,
        "route": {"coding": [{"system": ROUTE, "code": ROUTES[route][0], "display": ROUTES[route][1]}]},
        "doseAndRate": [
            {"doseQuantity": {"value": dose, "unit": dose_unit, "system": UCUM, "code": dose_unit}}
        ],
    }
    if period_h:
        di["timing"] = {"repeat": {"frequency": 1, "period": period_h, "periodUnit": "h"}}
    if prn:
        di["asNeededBoolean"] = True
    r = {
        "resourceType": "MedicationRequest",
        "id": f"{key}-medrx-{mid}",
        "meta": meta(),
        "status": status,
        "intent": "order",
        "medicationCodeableConcept": {
            "coding": [{"system": ATC, "code": atc[0], "display": atc[1]}],
            "text": text.split(" ")[0],
        },
        "subject": subj(key),
        "encounter": {"reference": f"Encounter/enc-{key}"},
        "authoredOn": authored,
        "dosageInstruction": [di],
    }
    if status_reason:
        r["statusReason"] = {"text": status_reason}
    return r


def med_admin(
    key: str,
    aid: str,
    req_id: str,
    drug: str,
    at: str,
    *,
    dose: float,
    dose_unit: str,
    route: str,
    status: str = "completed",
    period_start: bool = False,
) -> dict:
    atc = DRUGS[drug]
    r: dict[str, Any] = {
        "resourceType": "MedicationAdministration",
        "id": f"{key}-medadm-{aid}",
        "meta": meta(),
        "status": status,
        "medicationCodeableConcept": {"coding": [{"system": ATC, "code": atc[0], "display": atc[1]}]},
        "subject": subj(key),
        "context": {"reference": f"Encounter/enc-{key}"},
        "request": {"reference": f"MedicationRequest/{key}-medrx-{req_id}"},
        "dosage": {
            "route": {"coding": [{"system": ROUTE, "code": ROUTES[route][0], "display": ROUTES[route][1]}]},
            "dose": {"value": dose, "unit": dose_unit, "system": UCUM, "code": dose_unit},
        },
    }
    if period_start:
        r["effectivePeriod"] = {"start": at}
    else:
        r["effectiveDateTime"] = at
    return r


def allergy(
    key: str,
    aid: str,
    substance: tuple[str, str] | None,
    reaction: tuple[str, str] | None,
    recorded: str,
    *,
    nka: bool = False,
) -> dict:
    r: dict[str, Any] = {
        "resourceType": "AllergyIntolerance",
        "id": f"{key}-allergy-{aid}",
        "meta": meta(),
        "clinicalStatus": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical",
                    "code": "active",
                }
            ]
        },
        "verificationStatus": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification",
                    "code": "confirmed",
                }
            ]
        },
        "patient": subj(key),
        "recordedDate": recorded,
    }
    if nka:
        r["code"] = {"coding": [{"system": SNOMED, "code": ALLERGY["nka"][0], "display": ALLERGY["nka"][1]}]}
        return r
    r |= {
        "type": "allergy",
        "category": ["medication"],
        "criticality": "high",
        "code": {
            "coding": [{"system": SNOMED, "code": substance[0], "display": substance[1]}],
            "text": substance[1].lower(),
        },
    }
    if reaction:
        r["reaction"] = [
            {
                "manifestation": [
                    {
                        "coding": [{"system": SNOMED, "code": reaction[0], "display": reaction[1]}],
                        "text": "rash",
                    }
                ],
                "severity": "moderate",
            }
        ]
    return r


def diagnostic_report(
    key: str,
    rid: str,
    code: tuple[str, str],
    at: str,
    results: list[dict],
    *,
    category: str = "LAB",
    status: str = "final",
    conclusion: str | None = None,
    issued: str | None = None,
) -> dict:
    r: dict[str, Any] = {
        "resourceType": "DiagnosticReport",
        "id": f"{key}-dr-{rid}",
        "meta": meta(),
        "status": status,
        "category": [
            {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": category}]}
        ],
        "code": {"coding": [{"system": LOINC, "code": code[0], "display": code[1]}], "text": code[1]},
        "subject": subj(key),
        "encounter": {"reference": f"Encounter/enc-{key}"},
        "effectiveDateTime": at,
        "issued": issued or at,
    }
    if results:
        r["result"] = [{"reference": f"Observation/{o['id']}"} for o in results]
    if conclusion:
        r["conclusion"] = conclusion
    return r


def bundle(bid: str, resources: list[dict]) -> dict:
    return {
        "resourceType": "Bundle",
        "id": bid,
        "meta": {"lastUpdated": LAST_UPDATED, "tag": [SYNTHETIC_TAG]},
        "type": "collection",
        "timestamp": LAST_UPDATED,
        "entry": [{"fullUrl": f"{BASE}/{r['resourceType']}/{r['id']}", "resource": r} for r in resources],
    }


# ─────────────────────────── the patients ───────────────────────────
def maria_rossi() -> list[dict]:
    """Bed 7, 74 F, CKD 3 + hypertension on ramipril. Vomiting, then sepsis overnight, AKI stage 2."""
    k = "rossi-maria"
    res: list[dict] = [
        patient(k, "Maria", "Rossi", "female", "1952-05-14", "448210"),
        encounter(k, 7, ts(9, "21:15"), CONDITIONS["vomiting"]),  # ER arrival; on the ward from 10 Dec
        condition(k, "ckd3", CONDITIONS["ckd3"], "2021-03-02T00:00:00+01:00"),
        condition(k, "htn", CONDITIONS["htn"], "2009-06-15T00:00:00+02:00"),
        condition(k, "vomiting", CONDITIONS["vomiting"], ts(9, "21:40"), category="encounter-diagnosis"),
        allergy(k, "penicillin", ALLERGY["penicillin"], ALLERGY["rash"], "2015-09-21T00:00:00+02:00"),
        obs(
            k, "weight-20261210-0200", "vital-signs", LABS["weight"][:2], ts(10, "02:00"), value=62, unit="kg"
        ),
    ]
    # Hourly vitals 10 Dec 09:00 .. 11 Dec 08:00, the mock-up's series (prototype/index.html).
    hours = [
        "09",
        "10",
        "11",
        "12",
        "13",
        "14",
        "15",
        "16",
        "17",
        "18",
        "19",
        "20",
        "21",
        "22",
        "23",
        "00",
        "01",
        "02",
        "03",
        "04",
        "05",
        "06",
        "07",
        "08",
    ]
    hr = [
        78,
        80,
        79,
        82,
        84,
        83,
        85,
        88,
        90,
        92,
        94,
        96,
        98,
        100,
        104,
        108,
        112,
        116,
        118,
        114,
        110,
        106,
        104,
        102,
    ]
    spo2 = [97, 97, 96, 96, 96, 96, 95, 95, 95, 95, 94, 94, 94, 93, 93, 92, 92, 91, 92, 93, 94, 94, 95, 95]
    temp = [
        37.0,
        37.1,
        37.1,
        37.2,
        37.3,
        37.3,
        37.5,
        37.6,
        37.8,
        37.9,
        38.0,
        38.2,
        38.3,
        38.4,
        38.6,
        38.7,
        38.9,
        38.9,
        38.8,
        38.5,
        38.2,
        38.2,
        38.1,
        38.1,
    ]
    rr = [16, 16, 16, 17, 17, 18, 18, 18, 19, 19, 20, 20, 21, 21, 22, 22, 23, 24, 24, 23, 22, 21, 21, 21]
    # BP charted every 2 h in the mock-up (09, 11, ... 07); the hours between are the mean of the neighbours.
    sys2 = [134, 130, 128, 126, 122, 118, 112, 104, 98, 102, 108, 108]
    dia2 = [80, 78, 76, 74, 72, 70, 66, 60, 56, 58, 62, 64]

    def bp(series: list[int], i: int) -> int:
        if i % 2 == 0:
            return series[i // 2]
        nxt = series[i // 2 + 1] if i // 2 + 1 < len(series) else series[i // 2]
        return round((series[i // 2] + nxt) / 2)

    for i, h in enumerate(hours):
        day = 10 if i < 15 else 11
        at = ts(day, f"{h}:00")
        res += vital_set(
            k,
            at,
            rr=rr[i],
            spo2=spo2[i],
            o2=0,
            sbp=bp(sys2, i),
            dbp=bp(dia2, i),
            hr=hr[i],
            acvpu="C" if h in ("01", "02", "03", "04") else "A",
            temp=temp[i],
        )

    # Labs
    res += [
        lab(k, "creatinine", ts(14, "10:20", month=11), 1.0, encounter_ref=False),  # outpatient baseline
        lab(k, "creatinine", ts(9, "21:40"), 1.1, interpretation="N"),  # ER
        lab(k, "creatinine", ts(10, "06:10"), 1.6),
        lab(k, "creatinine", ts(11, "07:30"), 2.4),
        lab(k, "lactate", ts(10, "22:00"), 1.4),
        lab(k, "lactate", ts(11, "03:41"), 4.1, interpretation="HH"),
        lab(k, "lactate", ts(11, "09:40"), 2.3),
        lab(k, "crp", ts(9, "21:40"), 24),
        lab(k, "crp", ts(10, "06:10"), 88),
        lab(k, "crp", ts(11, "07:30"), 186),
        lab(k, "potassium", ts(10, "06:10"), 4.4),
        lab(k, "potassium", ts(11, "07:30"), 4.9),
        lab(k, "wbc", ts(10, "06:10"), 11.8),
        lab(k, "wbc", ts(11, "07:30"), 16.2),
    ]
    # Hourly urine output (catheter from 10 Dec 08:00); each value is the volume for the hour ending at
    # effectiveDateTime. 6-hour blocks: 09-15 450, 15-21 380, 21-03 210, 03-09 320 mL (mock-up fluid chart).
    urine = [80, 75, 78, 72, 75, 70, 65, 66, 62, 64, 63, 60, 45, 40, 36, 33, 30, 26, 50, 60, 65, 60, 60, 25]
    for i, ml in enumerate(urine):
        end = datetime(2026, 12, 10, 10, 0) + timedelta(hours=i)
        at = end.strftime("%Y-%m-%dT%H:%M:00") + TZ
        res.append(obs(k, f"urine-{stamp(at)}", "vital-signs", LABS["urine"][:2], at, value=ml, unit="mL"))

    # Blood cultures: two sets at 03:20 and 03:25, before the first meropenem dose at 04:10.
    bc = []
    for n, hhmm in ((1, "03:20"), (2, "03:25")):
        bc.append(
            obs(
                k,
                f"bcx-{n}-{stamp(ts(11, hhmm))}",
                "laboratory",
                BLOOD_CULTURE,
                ts(11, hhmm),
                value_cc={
                    "coding": [
                        {
                            "system": SNOMED,
                            "code": MISC_SNOMED["no_growth"][0],
                            "display": MISC_SNOMED["no_growth"][1],
                        }
                    ],
                    "text": "No growth to date (preliminary, 5 h)",
                },
                status="preliminary",
                issued=ts(11, "08:30"),
            )
        )
    res += bc
    res.append(
        diagnostic_report(
            k,
            "bcx-20261211",
            BLOOD_CULTURE,
            ts(11, "03:20"),
            bc,
            category="MB",
            status="preliminary",
            conclusion="2 sets taken before antibiotics. No growth to date.",
            issued=ts(11, "08:30"),
        )
    )

    # Medicines
    res += [
        med_request(
            k,
            "ramipril",
            "ramipril",
            dose=5,
            dose_unit="mg",
            route="po",
            text="ramipril 5 mg oral once daily",
            authored="2025-01-10T09:00:00+01:00",
            status="on-hold",
            period_h=24,
            status_reason="Held for acute kidney injury (11 Dec 08:15)",
        ),
        med_admin(
            k,
            "ramipril-20261210",
            "ramipril",
            "ramipril",
            ts(10, "08:00"),
            dose=5,
            dose_unit="mg",
            route="po",
        ),
        med_request(
            k,
            "meropenem",
            "meropenem",
            dose=500,
            dose_unit="mg",
            route="iv",
            text="meropenem 500 mg IV every 12 h (dose for eGFR 21)",
            authored=ts(11, "03:12"),
            period_h=12,
        ),
        med_admin(
            k,
            "meropenem-20261211-0410",
            "meropenem",
            "meropenem",
            ts(11, "04:10"),
            dose=500,
            dose_unit="mg",
            route="iv",
        ),
        med_request(
            k,
            "nacl",
            "nacl",
            dose=1860,
            dose_unit="mL",
            route="iv",
            text="sodium chloride 0.9% 1,860 mL IV (30 mL/kg)",
            authored=ts(11, "03:12"),
        ),
        med_admin(
            k,
            "nacl-20261211-0350",
            "nacl",
            "nacl",
            ts(11, "03:50"),
            dose=1860,
            dose_unit="mL",
            route="iv",
            status="in-progress",
            period_start=True,
        ),
        med_request(
            k,
            "paracetamol",
            "paracetamol",
            dose=1,
            dose_unit="g",
            route="iv",
            text="paracetamol 1 g IV every 6 h if temperature > 38 °C",
            authored=ts(10, "14:00"),
            period_h=6,
            prn=True,
        ),
        med_admin(
            k,
            "paracetamol-20261211-0330",
            "paracetamol",
            "paracetamol",
            ts(11, "03:30"),
            dose=1,
            dose_unit="g",
            route="iv",
        ),
        med_request(
            k,
            "enoxaparin",
            "enoxaparin",
            dose=20,
            dose_unit="mg",
            route="sc",
            text="enoxaparin 20 mg SC once daily (reduced for kidney function)",
            authored=ts(10, "09:30"),
            period_h=24,
        ),
        med_admin(
            k,
            "enoxaparin-20261210-1800",
            "enoxaparin",
            "enoxaparin",
            ts(10, "18:00"),
            dose=20,
            dose_unit="mg",
            route="sc",
        ),
    ]
    return res


def giorgio_bianchi() -> list[dict]:
    """Bed 12, 81 M, other team. Heart failure on ramipril + spironolactone; potassium rising."""
    k = "bianchi-giorgio"
    res = [
        patient(k, "Giorgio", "Bianchi", "male", "1945-08-02", "451977"),
        encounter(k, 12, ts(8, "15:10"), CONDITIONS["hf"]),
        condition(k, "hf", CONDITIONS["hf"], "2019-11-04T00:00:00+01:00"),
        condition(k, "htn", CONDITIONS["htn"], "2004-02-01T00:00:00+01:00"),
        allergy(k, "nka", None, None, ts(8, "15:30"), nka=True),
        lab(k, "potassium", ts(9, "07:30"), 4.6),
        lab(k, "potassium", ts(10, "07:30"), 4.8),
        lab(k, "potassium", ts(10, "18:00"), 5.1),
        lab(k, "potassium", ts(11, "07:30"), 5.6),
        lab(k, "creatinine", ts(9, "07:30"), 1.4),
        lab(k, "creatinine", ts(11, "07:30"), 1.5),
        med_request(
            k,
            "ramipril",
            "ramipril",
            dose=10,
            dose_unit="mg",
            route="po",
            text="ramipril 10 mg oral once daily",
            authored=ts(8, "16:00"),
            period_h=24,
        ),
        med_request(
            k,
            "spironolactone",
            "spironolactone",
            dose=25,
            dose_unit="mg",
            route="po",
            text="spironolactone 25 mg oral once daily",
            authored=ts(8, "16:00"),
            period_h=24,
        ),
        med_request(
            k,
            "furosemide",
            "furosemide",
            dose=40,
            dose_unit="mg",
            route="iv",
            text="furosemide 40 mg IV twice daily",
            authored=ts(8, "16:00"),
            period_h=12,
        ),
    ]
    for day, hhmm, v in (
        (10, "20:00", (19, 96, 112, 66, 88, 36.8)),
        (11, "02:00", (20, 95, 108, 64, 92, 36.9)),
        (11, "08:00", (21, 95, 104, 62, 96, 36.8)),
    ):
        rr, spo2, sbp, dbp, hr, t = v
        res += vital_set(k, ts(day, hhmm), rr=rr, spo2=spo2, o2=0, sbp=sbp, dbp=dbp, hr=hr, acvpu="A", temp=t)
    return res


def paolo_ricci() -> list[dict]:
    """Bed 4, 77 M, COPD with hypercapnic respiratory failure: SpO2 scale 2 (target 88-92%) on oxygen."""
    k = "ricci-paolo"
    res = [
        patient(k, "Paolo", "Ricci", "male", "1949-01-23", "447305"),
        encounter(k, 4, ts(8, "11:00"), CONDITIONS["hypercapnic"]),
        condition(k, "copd", CONDITIONS["copd"], "2014-10-10T00:00:00+02:00"),
        condition(
            k, "hypercapnic", CONDITIONS["hypercapnic"], ts(8, "11:00"), category="encounter-diagnosis"
        ),
        allergy(k, "nka", None, None, ts(8, "11:20"), nka=True),
        lab(k, "pco2", ts(9, "06:10"), 7.4),
        lab(k, "pco2", ts(10, "06:10"), 6.6),
        lab(k, "pco2", ts(11, "06:10"), 6.1),
        med_request(
            k,
            "tiotropium",
            "tiotropium",
            dose=18,
            dose_unit="ug",
            route="inh",
            text="tiotropium 18 microgram inhaled once daily",
            authored=ts(8, "12:00"),
            period_h=24,
        ),
        med_request(
            k,
            "salbutamol",
            "salbutamol",
            dose=2.5,
            dose_unit="mg",
            route="inh",
            text="salbutamol 2.5 mg nebulised every 4 h as needed",
            authored=ts(8, "12:00"),
            period_h=4,
            prn=True,
        ),
    ]
    for day, hhmm, v in (
        (10, "20:00", (22, 89, 2, 126, 92, 37.3)),
        (11, "02:00", (21, 90, 2, 124, 90, 37.2)),
        (11, "08:00", (21, 90, 2, 124, 88, 37.2)),
    ):
        rr, spo2, o2, sbp, hr, t = v
        res += vital_set(
            k, ts(day, hhmm), rr=rr, spo2=spo2, o2=o2, sbp=sbp, dbp=72, hr=hr, acvpu="A", temp=t, spo2_scale=2
        )
    return res


def anna_conti() -> list[dict]:
    """Bed 3, 66 F, right lower lobe pneumonia improving on ceftriaxone."""
    k = "conti-anna"
    wbc = [
        lab(k, "wbc", ts(9, "06:50"), 16.4),
        lab(k, "wbc", ts(10, "06:50"), 13.9),
        lab(k, "wbc", ts(11, "06:50"), 11.2),
    ]
    res = [
        patient(k, "Anna", "Conti", "female", "1960-07-30", "449118"),
        encounter(k, 3, ts(7, "19:40"), CONDITIONS["pneumonia"]),
        condition(k, "pneumonia", CONDITIONS["pneumonia"], ts(7, "19:40"), category="encounter-diagnosis"),
        condition(k, "t2dm", CONDITIONS["t2dm"], "2017-04-12T00:00:00+02:00"),
        allergy(k, "nka", None, None, ts(7, "20:00"), nka=True),
        *wbc,
        med_request(
            k,
            "ceftriaxone",
            "ceftriaxone",
            dose=2,
            dose_unit="g",
            route="iv",
            text="ceftriaxone 2 g IV once daily",
            authored=ts(7, "21:00"),
            period_h=24,
        ),
        diagnostic_report(
            k,
            "cxr-20261211",
            ("36643-5", "XR Chest 2 Views"),
            ts(11, "08:10"),
            [],
            category="RAD",
            conclusion="Right lower lobe consolidation, improving since 7 Dec.",
            issued=ts(11, "08:58"),
        ),
    ]
    for day, hhmm, v in ((10, "20:00", (20, 95, 118, 92, 37.6)), (11, "08:00", (19, 95, 122, 92, 38.1))):
        rr, spo2, sbp, hr, t = v
        res += vital_set(k, ts(day, hhmm), rr=rr, spo2=spo2, o2=0, sbp=sbp, dbp=70, hr=hr, acvpu="A", temp=t)
    return res


def sara_greco() -> list[dict]:
    """Bed 15, 58 F, left leg cellulitis resolving; discharge planned today."""
    k = "greco-sara"
    res = [
        patient(k, "Sara", "Greco", "female", "1968-02-09", "446502"),
        encounter(k, 15, ts(5, "16:20"), CONDITIONS["cellulitis"]),
        condition(k, "cellulitis", CONDITIONS["cellulitis"], ts(5, "16:20"), category="encounter-diagnosis"),
        allergy(k, "nka", None, None, ts(5, "16:40"), nka=True),
        lab(k, "crp", ts(5, "17:00"), 142),
        lab(k, "crp", ts(7, "06:10"), 96),
        lab(k, "crp", ts(9, "06:10"), 61),
        lab(k, "crp", ts(11, "06:10"), 38),
        med_request(
            k,
            "amoxiclav",
            "amoxiclav",
            dose=1,
            dose_unit="g",
            route="po",
            text="amoxicillin/clavulanic acid 875/125 mg oral every 8 h",
            authored=ts(9, "10:00"),
            period_h=8,
        ),
    ]
    for day, hhmm, v in ((10, "20:00", (16, 97, 128, 78, 36.9)), (11, "08:00", (16, 97, 126, 76, 36.7))):
        rr, spo2, sbp, hr, t = v
        res += vital_set(k, ts(day, hhmm), rr=rr, spo2=spo2, o2=0, sbp=sbp, dbp=76, hr=hr, acvpu="A", temp=t)
    return res


PATIENT_BEDS = {"rossi-maria": 7, "bianchi-giorgio": 12, "ricci-paolo": 4, "conti-anna": 3, "greco-sara": 15}
PATIENT_FUNCS = {
    "rossi-maria": maria_rossi,
    "bianchi-giorgio": giorgio_bianchi,
    "ricci-paolo": paolo_ricci,
    "conti-anna": anna_conti,
    "greco-sara": sara_greco,
}


# ─────────────────────────── validation ───────────────────────────
NO_SUBJECT = {"Patient", "Location", "Organization", "Practitioner"}


def iter_refs(node: Any):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "reference" and isinstance(v, str):
                yield v
            else:
                yield from iter_refs(v)
    elif isinstance(node, list):
        for v in node:
            yield from iter_refs(v)


def validate(bundles: dict[str, dict]) -> list[str]:
    errors: list[str] = []
    index: dict[str, dict] = {}
    for name, b in bundles.items():
        if b.get("resourceType") != "Bundle" or b.get("type") != "collection":
            errors.append(f"{name}: not a collection Bundle")
        for e in b["entry"]:
            r = e["resource"]
            key = f"{r['resourceType']}/{r.get('id')}"
            if not r.get("id"):
                errors.append(f"{name}: resource without id: {r['resourceType']}")
            if not r.get("meta", {}).get("versionId"):
                errors.append(f"{name}: {key} has no meta.versionId")
            if r["resourceType"] not in NO_SUBJECT:
                link = r.get("subject") or r.get("patient")
                if not (link and link.get("reference", "").startswith("Patient/")):
                    errors.append(f"{name}: {key} has no subject/patient reference")
            if key in index:
                errors.append(f"{name}: duplicate {key}")
            index[key] = r
    for key, r in index.items():
        for ref in iter_refs(r):
            if ref not in index:
                errors.append(f"{key}: unresolved reference {ref}")
    return errors


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    bundles = {
        "ward-im2.json": bundle(
            "ward-im2", [ward_location(), *[bed_location(b) for b in sorted(PATIENT_BEDS.values())]]
        )
    }
    for key, fn in PATIENT_FUNCS.items():
        bundles[f"{key}.json"] = bundle(key, fn())
    errors = validate(bundles)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    for name, b in bundles.items():
        (OUT / name).write_text(json.dumps(b, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n = sum(len(b["entry"]) for b in bundles.values())
    print(f"wrote {len(bundles)} bundles, {n} resources to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
