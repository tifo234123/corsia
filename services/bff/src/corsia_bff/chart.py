"""Read-side helpers over the FHIR store: the ward index, chart views and the NEWS2 series.

No clinical arithmetic happens here: every score comes from corsia_scores, with the exact resource
versions it used as input refs.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import corsia_scores
from corsia_agents.fhir import (
    LOINC_CONSCIOUSNESS,
    LOINC_HEART_RATE,
    LOINC_O2_FLOW,
    LOINC_RESP_RATE,
    LOINC_SPO2,
    LOINC_SYS_BP,
    LOINC_TEMP,
    age_on,
    all_codes,
    codes_of,
    display,
    effective_time,
    fmt_num,
    human_name,
    obs_value,
    parse_ref,
)
from corsia_agents.store import FhirStore, version_ref
from corsia_schemas import SourceKind, SourceRef
from corsia_scores.calcs.news2 import scoring_integer

BED_SYSTEM = "https://corsia.example/fhir/sid/bed"
MRN_SYSTEM = "https://corsia.example/fhir/sid/mrn"
SPO2_SCALE_EXT = "https://corsia.example/fhir/StructureDefinition/news2-spo2-scale"
ACVPU_SYSTEM = "https://corsia.example/fhir/CodeSystem/acvpu"
ACVPU_SNOMED = {"248234008": "A", "130987000": "C", "300202002": "V", "450847001": "P", "422768004": "U"}

NEWS2_INPUTS: dict[str, tuple[str, ...]] = {
    "resp_rate": LOINC_RESP_RATE,
    "spo2": LOINC_SPO2,
    "o2_flow": LOINC_O2_FLOW,
    "sys_bp": LOINC_SYS_BP,
    "heart_rate": LOINC_HEART_RATE,
    "consciousness": LOINC_CONSCIOUSNESS,
    "temp_c": LOINC_TEMP,
}
REQUIRED = ("resp_rate", "spo2", "sys_bp", "heart_rate", "consciousness", "temp_c")


# ─────────────────────────── ward index ───────────────────────────
@dataclass(frozen=True)
class BedAssignment:
    patient_key: str
    bed: int | None
    ward: str | None
    location_ref: str | None
    encounter_ref: str


class WardIndex:
    """Which patient is in which bed, from in-progress Encounters and their bed Locations."""

    def __init__(self, store: FhirStore) -> None:
        self._by_patient: dict[str, BedAssignment] = {}
        for enc in store.search("Encounter"):
            if enc.get("status") != "in-progress":
                continue
            key = _patient_of(enc)
            if not key or key in self._by_patient:
                continue  # newest first: keep the most recent encounter
            loc_ref = next(
                (
                    loc["location"]["reference"]
                    for loc in enc.get("location", [])
                    if loc.get("status", "active") == "active" and loc.get("location", {}).get("reference")
                ),
                None,
            )
            loc = store.get(loc_ref) if loc_ref else None
            bed = _bed_number(loc)
            ward_ref = ((loc or {}).get("partOf") or {}).get("reference")
            ward = parse_ref(ward_ref)[1] if ward_ref else None
            self._by_patient[key] = BedAssignment(key, bed, ward, loc_ref, f"Encounter/{enc['id']}")

    def patients(self) -> list[BedAssignment]:
        return sorted(self._by_patient.values(), key=lambda a: (a.bed is None, a.bed or 0, a.patient_key))

    def get(self, patient_key: str) -> BedAssignment | None:
        return self._by_patient.get(patient_key)

    def ward_of(self, patient_key: str) -> str | None:
        a = self._by_patient.get(patient_key)
        return a.ward if a else None

    def keys_in_beds(self, beds: Iterable[int]) -> frozenset[str]:
        wanted = set(beds)
        return frozenset(a.patient_key for a in self._by_patient.values() if a.bed in wanted)


def _patient_of(resource: dict) -> str | None:
    for field in ("subject", "patient"):
        ref = (resource.get(field) or {}).get("reference", "")
        if ref.startswith("Patient/"):
            return ref.split("/", 1)[1]
    return None


def _bed_number(location: dict | None) -> int | None:
    for ident in (location or {}).get("identifier", []) or []:
        if ident.get("system") == BED_SYSTEM:
            try:
                return int(ident["value"])
            except (KeyError, ValueError):
                return None
    return None


# ─────────────────────────── chart views ───────────────────────────
def iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


def observation_view(obs: dict) -> dict[str, Any]:
    value = obs_value(obs)
    val, unit = value if value is not None else (None, "")
    if isinstance(val, float) and val.is_integer():
        val = int(val)
    interp = [c for i in obs.get("interpretation", []) or [] for c in codes_of(i)]
    return {
        "ref": version_ref(obs),
        "code": (codes_of(obs.get("code")) or [None])[0],
        "display": display(obs.get("code")),
        "value": val,
        "unit": unit,
        "effective": iso(effective_time(obs)),
        "status": obs.get("status"),
        "interpretation": interp[0] if interp else None,
    }


def patient_header(
    store: FhirStore, key: str, bed: BedAssignment | None, now: datetime
) -> dict[str, Any] | None:
    patient = store.get(f"Patient/{key}")
    if patient is None:
        return None
    mrn = next(
        (i.get("value") for i in patient.get("identifier", []) or [] if i.get("system") == MRN_SYSTEM), None
    )
    return {
        "key": key,
        "ref": version_ref(patient),
        "name": human_name(patient),
        "gender": patient.get("gender"),
        "birth_date": patient.get("birthDate"),
        "age": age_on(patient.get("birthDate"), now),
        "mrn": mrn,
        "bed": bed.bed if bed else None,
        "ward": bed.ward if bed else None,
        "encounter_ref": bed.encounter_ref if bed else None,
    }


def chart_lists(store: FhirStore, key: str) -> dict[str, list[dict[str, Any]]]:
    allergies = []
    for a in store.search("AllergyIntolerance", patient=key):
        reactions = [
            display(m) for r in a.get("reaction", []) or [] for m in r.get("manifestation", []) or []
        ]
        allergies.append(
            {
                "ref": version_ref(a),
                "substance": display(a.get("code")),
                "criticality": a.get("criticality"),
                "reactions": reactions,
            }
        )
    conditions = [
        {
            "ref": version_ref(c),
            "display": display(c.get("code")),
            "code": (codes_of(c.get("code")) or [None])[0],
            "status": (codes_of(c.get("clinicalStatus")) or [None])[0],
        }
        for c in store.search("Condition", patient=key)
    ]
    meds = []
    for m in store.search("MedicationRequest", patient=key):
        dosage = (m.get("dosageInstruction") or [{}])[0]
        meds.append(
            {
                "ref": version_ref(m),
                "medication": display(m.get("medicationCodeableConcept")),
                "atc": (codes_of(m.get("medicationCodeableConcept")) or [None])[0],
                "status": m.get("status"),
                "dosage": dosage.get("text"),
                "status_reason": (m.get("statusReason") or {}).get("text"),
            }
        )
    return {"allergies": allergies, "conditions": conditions, "medications": meds}


# ─────────────────────────── NEWS2 series ───────────────────────────
def _concept(obs: dict) -> str | None:
    codes = all_codes(obs)
    for name, wanted in NEWS2_INPUTS.items():
        if codes & set(wanted):
            return name
    return None


def _acvpu(obs: dict) -> str | None:
    concept = obs.get("valueCodeableConcept") or {}
    for coding in concept.get("coding", []) or []:
        if coding.get("system") == ACVPU_SYSTEM and coding.get("code") in ("A", "C", "V", "P", "U"):
            return coding["code"]
        if coding.get("code") in ACVPU_SNOMED:
            return ACVPU_SNOMED[coding["code"]]
    text = (concept.get("text") or "").strip().upper()
    return text if text in ("A", "C", "V", "P", "U") else None


def _spo2_scale(obs: dict) -> int:
    for ext in obs.get("extension", []) or []:
        if ext.get("url") == SPO2_SCALE_EXT and ext.get("valueInteger") in (1, 2):
            return int(ext["valueInteger"])
    return 1


def news2_series(store: FhirStore, key: str) -> dict[str, Any]:
    """NEWS2 for every observation time that has a complete vital-sign set, oldest first.

    A set is the observations sharing one effectiveDateTime. Sets missing a parameter are reported, not
    scored. Oxygen: an inhaled-O2 flow > 0 means on oxygen; no flow record means room air (stated as an
    assumption on that point). SpO2 scale 2 only when the SpO2 Observation carries the scale extension.
    """
    groups: dict[datetime, dict[str, dict]] = defaultdict(dict)
    for obs in store.search("Observation", patient=key):
        if obs.get("status") in ("entered-in-error", "cancelled"):
            continue
        name = _concept(obs)
        when = effective_time(obs)
        if name is None or when is None:
            continue
        groups[when].setdefault(name, obs)  # newest version per concept and time (store gives current only)

    points, incomplete = [], []
    for when in sorted(groups):
        g = groups[when]
        missing = [p for p in REQUIRED if p not in g]
        cons = _acvpu(g["consciousness"]) if "consciousness" in g else None
        if "consciousness" in g and cons is None:
            missing.append("consciousness")
        if missing:
            incomplete.append({"at": iso(when), "missing": missing})
            continue
        num = {
            p: obs_value(g[p], NEWS2_INPUTS[p])
            for p in ("resp_rate", "spo2", "sys_bp", "heart_rate", "temp_c")
        }
        flow = obs_value(g["o2_flow"], LOINC_O2_FLOW) if "o2_flow" in g else None
        on_oxygen = bool(flow and isinstance(flow[0], float) and flow[0] > 0)
        used = [g[p] for p in (*REQUIRED, "o2_flow") if p in g]
        refs = [
            SourceRef(kind=SourceKind.FHIR, ref=version_ref(o), label=display(o.get("code"))) for o in used
        ]
        scale = _spo2_scale(g["spo2"])
        # A fractional reading is scored as the neighbouring whole number in the higher-risk row (never
        # Python's round(), which rounds half to even: 20.5 -> 20 but 21.5 -> 22) and the point says so.
        fractional = [
            p for p in ("resp_rate", "spo2", "sys_bp", "heart_rate") if not float(num[p][0]).is_integer()
        ]
        whole = {
            p: scoring_integer(p, num[p][0], spo2_scale=scale, on_oxygen=on_oxygen)
            for p in ("resp_rate", "spo2", "sys_bp", "heart_rate")
        }
        inputs = {
            "resp_rate": whole["resp_rate"],
            "spo2": whole["spo2"],
            "spo2_scale": scale,
            "on_oxygen": on_oxygen,
            "sys_bp": whole["sys_bp"],
            "heart_rate": whole["heart_rate"],
            "consciousness": cons,
            "temp_c": float(num["temp_c"][0]),
        }
        run = corsia_scores.news2(**inputs, input_refs=refs)
        assumptions = [] if "o2_flow" in g else ["no oxygen record at this time: scored as room air"]
        assumptions += [
            f"{p} {fmt_num(num[p][0])} is not a whole number: scored as {whole[p]} (higher-risk row)"
            for p in fractional
        ]
        points.append(
            {
                "at": iso(when),
                "total": run.output["total"],
                "risk": run.output["risk"],
                "red_score": run.output["red_score"],
                "components": run.output["components"],
                "inputs": run.inputs,
                "assumptions": assumptions,
                "calc": {"name": run.name, "version": run.version, "run_id": run.run_id},
                "calc_ref": run.ref().model_dump(mode="json"),
                "input_refs": [r.model_dump(mode="json") for r in run.input_refs],
            }
        )
    latest = points[-1] if points else None
    peak = max(points, key=lambda p: p["total"]) if points else None  # first (earliest) maximum
    return {
        "patient_key": key,
        "score": "news2",
        "computed_by": "corsia_scores (deterministic rules, no model)",
        "series": points,
        "latest": latest,
        "peak": {"at": peak["at"], "total": peak["total"]} if peak else None,
        "incomplete_sets": incomplete,
        "computed_at": datetime.now(UTC).isoformat(),
    }
