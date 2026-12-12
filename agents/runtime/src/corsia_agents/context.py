"""Citation-tagged context for one patient and one intent (plan/01-architecture.md §3.4).

Every line carries the exact resource versions (or calc runs) it was built from, rendered as ⟦ref⟧
tags, so anything the model repeats can be traced and checked by the verifier. No cross-patient and
no conversational memory: the pack is rebuilt for each run through the ToolGateway, so it only ever
contains what the principal may read.
"""

from __future__ import annotations

from collections import defaultdict

from corsia_schemas import SourceKind, SourceRef
from pydantic import BaseModel, Field

from corsia_agents.clinical import NEWS2_PARAMS, label, oxygen_text, vitals_snapshot
from corsia_agents.fhir import (
    EPOCH,
    LOINC_CREATININE,
    VITAL_CODES,
    all_codes,
    codes_of,
    display,
    effective_time,
    fmt_num,
    human_name,
    obs_value,
)
from corsia_agents.store import version_ref
from corsia_agents.tools import ToolGateway

SECTIONS = ("HEADER", "PROBLEMS", "MEDS", "VITALS", "LABS", "GAPS")


class ContextLine(BaseModel):
    section: str
    text: str
    refs: list[SourceRef] = Field(default_factory=list)


class ContextPack(BaseModel):
    patient_key: str
    intent: str
    lines: list[ContextLine] = Field(default_factory=list)

    def render(self) -> str:
        out: list[str] = []
        for section in SECTIONS:
            chosen = [ln for ln in self.lines if ln.section == section]
            if not chosen:
                continue
            out.append(f"## {section}")
            for ln in chosen:
                tags = " ".join(f"⟦{r.ref}⟧" for r in ln.refs)
                out.append(f"- {ln.text} {tags}".rstrip())
        return "\n".join(out)

    def refs(self) -> set[str]:
        return {r.ref for ln in self.lines for r in ln.refs}

    def add(self, section: str, text: str, refs: list[SourceRef] | None = None) -> None:
        self.lines.append(ContextLine(section=section, text=text, refs=list(refs or [])))


def _fhir_ref(resource: dict, text: str | None = None) -> SourceRef:
    return SourceRef(kind=SourceKind.FHIR, ref=version_ref(resource), label=text)


def _when(resource: dict) -> str:
    dt = effective_time(resource)
    return dt.strftime("%Y-%m-%d %H:%M") if dt else "time unknown"


def _is_active(resource: dict) -> bool:
    status = resource.get("status") or display(resource.get("clinicalStatus"), "active")
    return str(status).lower() in ("active", "in-progress", "on-hold", "recurrence", "relapse", "draft", "")


def build_context_pack(
    gw: ToolGateway, patient_key: str, intent: str, *, max_lab_codes: int = 12
) -> ContextPack:
    pack = ContextPack(patient_key=patient_key, intent=intent)

    # HEADER: demographics, bed, allergies
    patient = gw.fhir_get(f"Patient/{patient_key}")
    if patient is None:
        pack.add("GAPS", "No Patient resource found for this key")
    else:
        bits = [human_name(patient)]
        if patient.get("gender"):
            bits.append(str(patient["gender"]))
        if patient.get("birthDate"):
            bits.append(f"born {patient['birthDate']}")
        pack.add("HEADER", ", ".join(bits), [_fhir_ref(patient)])
    for enc in gw.fhir_search("Encounter", patient=patient_key)[:1]:
        places = [
            display(loc.get("location"), "") or (loc.get("location") or {}).get("display", "")
            for loc in enc.get("location", []) or []
        ]
        places = [p for p in places if p]
        text = f"Encounter {enc.get('status', '')}".strip()
        if places:
            text += f", location {', '.join(places)}"
        pack.add("HEADER", text, [_fhir_ref(enc)])
    allergies = gw.fhir_search("AllergyIntolerance", patient=patient_key)
    for allergy in allergies:
        reactions = [
            display(m) for r in allergy.get("reaction", []) or [] for m in r.get("manifestation", []) or []
        ]
        text = f"Allergy: {display(allergy.get('code'), 'unspecified')}"
        if reactions:
            text += f" (reaction: {', '.join(reactions)})"
        pack.add("HEADER", text, [_fhir_ref(allergy)])
    if not allergies:
        pack.add("GAPS", "No allergy record (neither allergies nor 'no known allergies' documented)")

    # PROBLEMS
    for cond in gw.fhir_search("Condition", patient=patient_key):
        if _is_active(cond):
            pack.add("PROBLEMS", display(cond.get("code"), "unnamed condition"), [_fhir_ref(cond)])

    # MEDS
    meds = gw.fhir_search("MedicationRequest", patient=patient_key) + gw.fhir_search(
        "MedicationStatement", patient=patient_key
    )
    for med in meds:
        if not _is_active(med):
            continue
        name = display(med.get("medicationCodeableConcept"), "") or (
            med.get("medicationReference") or {}
        ).get("display", "medication")
        dosage = "; ".join(
            d.get("text", "")
            for d in med.get("dosageInstruction", med.get("dosage", [])) or []
            if d.get("text")
        )
        pack.add(
            "MEDS",
            f"{name}{f' — {dosage}' if dosage else ''} ({med.get('status', 'status unknown')})",
            [_fhir_ref(med)],
        )

    # VITALS and LABS from one observation search
    observations = gw.fhir_search("Observation", patient=patient_key)
    vitals = [o for o in observations if all_codes(o) & VITAL_CODES]
    labs = [o for o in observations if not (all_codes(o) & VITAL_CODES)]
    _add_vitals(gw, pack, vitals)
    _add_labs(pack, labs, max_lab_codes)
    return pack


def _add_vitals(gw: ToolGateway, pack: ContextPack, vitals: list[dict]) -> None:
    if not vitals:
        pack.add("GAPS", "No vital signs recorded")
        return
    snap = vitals_snapshot(vitals)
    for name in NEWS2_PARAMS:
        reading = snap.readings.get(name)
        if reading is not None:
            pack.add("VITALS", f"{label(name)} {reading.text} ({_when(reading.resource)})", [reading.ref])
    if "on_oxygen" in snap.readings:
        reading = snap.readings["on_oxygen"]
        pack.add("VITALS", f"Oxygen: {oxygen_text(snap)} ({_when(reading.resource)})", [reading.ref])
    for item in snap.missing:
        pack.add("GAPS", f"No recent {item} (NEWS2 cannot be computed)")
    for item in snap.assumptions:
        pack.add("GAPS", item)
    inputs = snap.news2_inputs()
    if inputs is not None:
        try:
            run = gw.calc("news2", **inputs, input_refs=snap.refs())
        except ValueError as exc:
            pack.add("GAPS", f"NEWS2 not computed: {exc}")
        else:
            pack.add(
                "VITALS", f"NEWS2 {run.output['total']} ({run.output['risk']} risk, calculated)", [run.ref()]
            )


def _add_labs(pack: ContextPack, labs: list[dict], max_codes: int) -> None:
    by_code: dict[str, list[dict]] = defaultdict(list)
    for obs in labs:
        if obs.get("status") in ("entered-in-error", "cancelled") or obs_value(obs) is None:
            continue
        codes = codes_of(obs.get("code"))
        if codes:
            by_code[codes[0]].append(obs)
    if not by_code:
        pack.add("GAPS", "No laboratory results recorded")
        return
    # newest code groups first
    ordered = sorted(by_code.values(), key=lambda group: effective_time(group[0]) or EPOCH, reverse=True)
    for group in ordered[:max_codes]:
        latest = group[0]
        name = display(latest.get("code"), "lab")
        value, unit = obs_value(latest)  # type: ignore[misc]
        shown = fmt_num(value) if isinstance(value, float) else str(value)
        text = f"{name} {shown} {unit}".rstrip() + f" ({_when(latest)})"
        refs = [_fhir_ref(latest)]
        flag = display((latest.get("interpretation") or [{}])[0], "") if latest.get("interpretation") else ""
        if flag:
            text += f", flagged {flag}"
        if len(group) > 1:
            first = group[-1]
            first_value, first_unit = obs_value(first)  # type: ignore[misc]
            if isinstance(first_value, float):
                text += f"; earliest {fmt_num(first_value)} {first_unit}".rstrip() + f" ({_when(first)})"
                refs.append(_fhir_ref(first))
        pack.add("LABS", text, refs)
    if len(ordered) > max_codes:
        # Never let a truncated context look complete: the model must know results were left out.
        left_out = [display(g[0].get("code"), "lab") for g in ordered[max_codes:]]
        pack.add("GAPS", f"{len(left_out)} older laboratory tests not included here: {', '.join(left_out)}")
    if not any(set(LOINC_CREATININE) & set(codes_of(g[0].get("code"))) for g in by_code.values()):
        pack.add("GAPS", "No creatinine result (renal function unknown)")
