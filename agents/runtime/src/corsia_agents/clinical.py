"""Deterministic extraction of score inputs from FHIR Observations (no model involved).

Turns the latest vitals into NEWS2 / qSOFA inputs, each tied to the exact resource version it came
from, and says which inputs are missing rather than guessing them.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from corsia_schemas import SourceKind, SourceRef

from corsia_agents.fhir import (
    EPOCH,
    LOINC_CONSCIOUSNESS,
    LOINC_FIO2,
    LOINC_HEART_RATE,
    LOINC_O2_FLOW,
    LOINC_RESP_RATE,
    LOINC_SPO2,
    LOINC_SYS_BP,
    LOINC_TEMP,
    all_codes,
    effective_time,
    fmt_num,
    obs_value,
)
from corsia_agents.store import version_ref

ACVPU_MAP = {
    "a": "A",
    "alert": "A",
    "c": "C",
    "confusion": "C",
    "new confusion": "C",
    "confused": "C",
    "v": "V",
    "voice": "V",
    "responds to voice": "V",
    "p": "P",
    "pain": "P",
    "responds to pain": "P",
    "u": "U",
    "unresponsive": "U",
    "acute confusion": "C",
    # SNOMED CT codes commonly used for ACVPU
    "248234008": "A",
    "130987000": "C",
    "300202002": "V",
    "450847001": "P",
    "422768004": "U",
}


@dataclass
class Reading:
    name: str
    value: Any
    unit: str
    when: datetime | None
    resource: dict

    @property
    def ref(self) -> SourceRef:
        return SourceRef(
            kind=SourceKind.FHIR, ref=version_ref(self.resource), label=f"{self.name} {self.text}"
        )

    @property
    def text(self) -> str:
        if isinstance(self.value, bool):
            return "yes" if self.value else "no"
        v = fmt_num(self.value) if isinstance(self.value, float) else str(self.value)
        return f"{v} {self.unit}".strip()


@dataclass
class VitalsSnapshot:
    readings: dict[str, Reading] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)

    def refs(self, *names: str) -> list[SourceRef]:
        chosen = names or tuple(self.readings)
        seen, out = set(), []
        for n in chosen:
            r = self.readings.get(n)
            if r is not None and r.ref.ref not in seen:
                seen.add(r.ref.ref)
                out.append(r.ref)
        return out

    @property
    def spo2_scale(self) -> int:
        """NEWS2 SpO2 scale set by a clinician on the SpO2 Observation (extension), default scale 1."""
        r = self.readings.get("spo2")
        if r is None:
            return 1
        for ext in r.resource.get("extension", []) or []:
            if str(ext.get("url", "")).endswith(SPO2_SCALE_EXTENSION_SUFFIX) and ext.get("valueInteger") == 2:
                return 2
        return 1

    def news2_inputs(self, spo2_scale: int | None = None) -> dict[str, Any] | None:
        if self.missing:
            return None
        r = self.readings
        spo2_scale = spo2_scale or self.spo2_scale
        return {
            "resp_rate": int(round(r["resp_rate"].value)),
            "spo2": int(round(r["spo2"].value)),
            "spo2_scale": spo2_scale,
            "on_oxygen": bool(r["on_oxygen"].value) if "on_oxygen" in r else False,
            "sys_bp": int(round(r["sys_bp"].value)),
            "heart_rate": int(round(r["heart_rate"].value)),
            "consciousness": r["consciousness"].value,
            "temp_c": float(r["temp_c"].value),
        }

    def qsofa_inputs(self) -> dict[str, Any] | None:
        r = self.readings
        if not {"resp_rate", "sys_bp", "consciousness"} <= r.keys():
            return None
        return {
            "resp_rate": int(round(r["resp_rate"].value)),
            "sys_bp": int(round(r["sys_bp"].value)),
            "altered_mentation": r["consciousness"].value != "A",
        }


_UNITS = {"resp_rate": "/min", "heart_rate": "/min", "sys_bp": "mmHg", "spo2": "%", "temp_c": "Cel"}
_LABELS = {
    "resp_rate": "Respiratory rate",
    "heart_rate": "Heart rate",
    "sys_bp": "Systolic BP",
    "spo2": "SpO2",
    "temp_c": "Temperature",
    "consciousness": "Consciousness (ACVPU)",
    "on_oxygen": "Supplemental oxygen",
}
NEWS2_PARAMS = ("resp_rate", "spo2", "sys_bp", "heart_rate", "consciousness", "temp_c")


def label(name: str) -> str:
    return _LABELS.get(name, name)


SPO2_SCALE_EXTENSION_SUFFIX = "news2-spo2-scale"


def _acvpu(obs: dict, value: Any) -> str | None:
    """ACVPU letter from any coding or the value text.

    Feeds put local and SNOMED codings in any order.
    """
    candidates: list[Any] = [value]
    elements = [obs] + [c for c in obs.get("component", []) or [] if all_codes(c) & set(LOINC_CONSCIOUSNESS)]
    for element in elements:
        concept = element.get("valueCodeableConcept")
        if isinstance(concept, dict):
            candidates += [c.get("code") for c in concept.get("coding", []) or []]
            candidates += [c.get("display") for c in concept.get("coding", []) or []]
            candidates.append(concept.get("text"))
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip().lower() in ACVPU_MAP:
            return ACVPU_MAP[candidate.strip().lower()]
    return None


def _latest(observations: Iterable[dict], codes: tuple[str, ...]) -> tuple[dict, tuple[Any, str]] | None:
    """Newest observation (input is newest first) carrying one of `codes` with a usable value."""
    for obs in observations:
        if obs.get("status") in ("entered-in-error", "cancelled"):
            continue
        if all_codes(obs) & set(codes):
            value = obs_value(obs, codes)
            if value is not None:
                return obs, value
    return None


def vitals_snapshot(observations: list[dict]) -> VitalsSnapshot:
    """Latest value of each NEWS2 parameter from a newest-first observation list."""
    obs = sorted(observations, key=lambda o: effective_time(o) or EPOCH, reverse=True)
    snap = VitalsSnapshot()
    numeric = {
        "resp_rate": LOINC_RESP_RATE,
        "heart_rate": LOINC_HEART_RATE,
        "sys_bp": LOINC_SYS_BP,
        "spo2": LOINC_SPO2,
        "temp_c": LOINC_TEMP,
    }
    for name, codes in numeric.items():
        found = _latest(obs, codes)
        if found and isinstance(found[1][0], float):
            res, (value, unit) = found
            if name == "temp_c" and unit in ("[degF]", "degF", "°F"):
                snap.missing.append(f"{label(name)} recorded in °F; not converted automatically")
                continue
            snap.readings[name] = Reading(label(name), value, unit or _UNITS[name], effective_time(res), res)
        else:
            snap.missing.append(label(name))
    found = _latest(obs, LOINC_CONSCIOUSNESS)
    level = _acvpu(found[0], found[1][0]) if found else None
    if found and level:
        snap.readings["consciousness"] = Reading(
            label("consciousness"), level, "", effective_time(found[0]), found[0]
        )
    else:
        snap.missing.append(label("consciousness"))
    flow = _latest(obs, LOINC_O2_FLOW)
    fio2 = _latest(obs, LOINC_FIO2)
    o2 = max((f for f in (flow, fio2) if f), key=lambda f: effective_time(f[0]) or EPOCH, default=None)
    if o2 is not None:
        res, (value, unit) = o2
        if isinstance(value, bool):
            on = value
        elif o2 is fio2 and isinstance(value, float):
            on = value > (0.21 if value <= 1 else 21)
        else:
            on = isinstance(value, float) and value > 0
        snap.readings["on_oxygen"] = Reading(label("on_oxygen"), on, "", effective_time(res), res)
    else:
        snap.assumptions.append("No oxygen record: scored as breathing room air")
    return snap


def oxygen_text(snap: VitalsSnapshot) -> str:
    r = snap.readings.get("on_oxygen")
    if r is None:
        return "room air (assumed: not recorded)"
    value, unit = obs_value(r.resource, LOINC_O2_FLOW + LOINC_FIO2) or (None, "")
    if r.value and isinstance(value, float):
        return f"on oxygen {fmt_num(value)} {unit}".strip()
    return "on oxygen" if r.value else "room air"
