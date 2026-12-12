"""Small, dependency-free helpers for reading FHIR R4 JSON resources (dicts)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

EPOCH = datetime(1900, 1, 1, tzinfo=UTC)

# LOINC codes the runtime understands. Several codes are accepted per concept because feeds differ.
LOINC_RESP_RATE = ("9279-1",)
LOINC_HEART_RATE = ("8867-4",)
LOINC_SYS_BP = ("8480-6",)
LOINC_DIA_BP = ("8462-4",)
LOINC_BP_PANEL = ("85354-9", "55284-4")
LOINC_SPO2 = ("59408-5", "2708-6", "20564-1")
LOINC_TEMP = ("8310-5", "8331-1")
LOINC_CONSCIOUSNESS = ("67775-7", "80288-4", "11454-6")  # level of responsiveness / consciousness (ACVPU)
LOINC_O2_FLOW = ("3151-8",)  # inhaled oxygen flow rate
LOINC_FIO2 = ("3150-0", "19996-8")  # inhaled oxygen concentration
LOINC_CREATININE = ("2160-0", "38483-4")
LOINC_LACTATE = ("2524-7", "32693-4", "2519-7")
LOINC_POTASSIUM = ("2823-3", "6298-4")
LOINC_CRP = ("1988-5", "30522-7")

VITAL_CODES: frozenset[str] = frozenset(
    LOINC_RESP_RATE
    + LOINC_HEART_RATE
    + LOINC_SYS_BP
    + LOINC_DIA_BP
    + LOINC_BP_PANEL
    + LOINC_SPO2
    + LOINC_TEMP
    + LOINC_CONSCIOUSNESS
    + LOINC_O2_FLOW
    + LOINC_FIO2
)


def parse_ref(ref: str) -> tuple[str, str, str | None]:
    """'Observation/abc' or 'Observation/abc/_history/2' -> (type, id, version|None)."""
    parts = ref.strip().strip("/").split("/")
    if len(parts) == 2 and all(parts):
        return parts[0], parts[1], None
    if len(parts) == 4 and parts[2] == "_history" and all(parts):
        return parts[0], parts[1], parts[3]
    raise ValueError(f"not a FHIR reference: {ref!r}")


def patient_key_of(resource: dict) -> str | None:
    """The patient a resource belongs to (Patient.id for a Patient), else None."""
    if resource.get("resourceType") == "Patient":
        return resource.get("id")
    for field in ("subject", "patient", "beneficiary"):
        value = resource.get(field)
        if isinstance(value, dict):
            reference = value.get("reference") or ""
            if reference.startswith("Patient/"):
                return reference.split("/", 1)[1]
    return None


def normalize_patient(patient: str) -> str:
    return patient.split("/", 1)[1] if patient.startswith("Patient/") else patient


def codes_of(concept: dict | None) -> list[str]:
    if not isinstance(concept, dict):
        return []
    return [c.get("code") for c in concept.get("coding", []) if isinstance(c, dict) and c.get("code")]


def all_codes(resource: dict) -> set[str]:
    """Codes of resource.code plus every component code (so a BP panel matches the systolic code)."""
    found = set(codes_of(resource.get("code")))
    for comp in resource.get("component", []) or []:
        found.update(codes_of(comp.get("code")))
    return found


def display(concept: dict | None, default: str = "") -> str:
    if not isinstance(concept, dict):
        return default
    if concept.get("text"):
        return str(concept["text"])
    for coding in concept.get("coding", []) or []:
        if coding.get("display"):
            return str(coding["display"])
    codes = codes_of(concept)
    return codes[0] if codes else default


def parse_dt(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    text = value.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        try:
            dt = datetime.fromisoformat(text[:10])
        except ValueError:
            return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def effective_time(resource: dict) -> datetime | None:
    """Clinically relevant time of a resource (when it happened, not when it was stored)."""
    for path in (
        ("effectiveDateTime",),
        ("effectivePeriod", "start"),
        ("effectiveInstant",),
        ("issued",),
        ("authoredOn",),
        ("recordedDate",),
        ("onsetDateTime",),
        ("period", "start"),
        ("date",),
        ("meta", "lastUpdated"),
    ):
        value: Any = resource
        for key in path:
            value = value.get(key) if isinstance(value, dict) else None
        dt = parse_dt(value)
        if dt is not None:
            return dt
    return None


def _quantity(q: dict | None) -> tuple[float, str] | None:
    if isinstance(q, dict) and isinstance(q.get("value"), int | float) and not isinstance(q["value"], bool):
        return float(q["value"]), str(q.get("unit") or q.get("code") or "")
    return None


def obs_value(obs: dict, code: str | tuple[str, ...] | None = None) -> tuple[Any, str] | None:
    """Value and unit of an Observation, or of its component matching `code` (e.g. systolic in a BP panel).

    Quantities come back as float; coded values as their code (or text); strings and booleans as-is.
    """
    wanted = (code,) if isinstance(code, str) else code
    if wanted is None or set(codes_of(obs.get("code"))) & set(wanted):
        v = _value_of(obs)
        if v is not None:
            return v
    if wanted is not None:
        for comp in obs.get("component", []) or []:
            if set(codes_of(comp.get("code"))) & set(wanted):
                v = _value_of(comp)
                if v is not None:
                    return v
    return None


def _value_of(element: dict) -> tuple[Any, str] | None:
    q = _quantity(element.get("valueQuantity"))
    if q is not None:
        return q
    if isinstance(element.get("valueInteger"), int):
        return float(element["valueInteger"]), ""
    concept = element.get("valueCodeableConcept")
    if isinstance(concept, dict):
        codes = codes_of(concept)
        return (codes[0] if codes else display(concept)), ""
    if isinstance(element.get("valueString"), str):
        return element["valueString"], ""
    if isinstance(element.get("valueBoolean"), bool):
        return element["valueBoolean"], ""
    return None


def fmt_num(value: float) -> str:
    """Format a number the way it is shown in claims: no trailing .0, at most 2 decimals."""
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def human_name(patient: dict) -> str:
    for name in patient.get("name", []) or []:
        if name.get("text"):
            return str(name["text"])
        given = " ".join(name.get("given", []) or [])
        family = name.get("family") or ""
        full = f"{given} {family}".strip()
        if full:
            return full
    return patient.get("id", "unknown")


def age_on(birth_date: str | None, on: datetime) -> int | None:
    born = parse_dt(birth_date)
    if born is None:
        return None
    years = on.year - born.year - ((on.month, on.day) < (born.month, born.day))
    return years
