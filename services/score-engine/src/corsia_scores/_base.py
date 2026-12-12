"""CalcRun (the result record of every calculation) and shared input validation.

A CalcRun is content-addressed: its ``run_id`` is derived from the calculation name, the
implementation version and the canonical JSON of the normalised inputs, so the same inputs
always give the same id, whatever order the keyword arguments were passed in.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable, Sequence
from typing import Any

from corsia_schemas import SourceKind, SourceRef
from pydantic import BaseModel, ConfigDict, Field, model_validator


def canonical_json(value: Any) -> str:
    """Deterministic JSON: sorted keys, no whitespace, UTF-8 kept, NaN/Infinity refused."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def compute_run_id(name: str, version: str, inputs: dict[str, Any]) -> str:
    digest = hashlib.sha256(f"{name}|{version}|{canonical_json(inputs)}".encode()).hexdigest()
    return f"calc:{name}:{digest[:16]}"


# name -> function producing the short human-readable result used in SourceRef labels.
_SHORT_RESULT: dict[str, Callable[[dict[str, Any]], str]] = {}


def register_short_result(name: str, fn: Callable[[dict[str, Any]], str]) -> None:
    _SHORT_RESULT[name] = fn


class CalcRun(BaseModel):
    """One deterministic calculation: what went in, what came out, and where the inputs came from."""

    model_config = ConfigDict(frozen=True)

    name: str
    version: str
    inputs: dict[str, Any]
    output: dict[str, Any]
    input_refs: list[SourceRef] = Field(default_factory=list)
    run_id: str
    """'calc:<name>:<sha256(name|version|canonical-json(inputs))[:16]>'. Filled in when omitted."""

    @model_validator(mode="before")
    @classmethod
    def _fill_run_id(cls, data: Any) -> Any:
        if isinstance(data, dict) and "run_id" not in data and {"name", "version", "inputs"} <= data.keys():
            data = {**data, "run_id": compute_run_id(data["name"], data["version"], data["inputs"])}
        return data

    @model_validator(mode="after")
    def _check_run_id(self) -> CalcRun:
        expected = compute_run_id(self.name, self.version, self.inputs)
        if self.run_id != expected:
            raise ValueError(f"run_id {self.run_id!r} does not match its inputs (expected {expected!r})")
        return self

    def short_result(self) -> str:
        fn = _SHORT_RESULT.get(self.name)
        return fn(self.output) if fn else canonical_json(self.output)

    def ref(self) -> SourceRef:
        return SourceRef(kind=SourceKind.CALC, ref=self.run_id, label=f"{self.name} {self.short_result()}")


def make_run(
    name: str, version: str, inputs: dict[str, Any], output: dict[str, Any], input_refs: Sequence[SourceRef]
) -> CalcRun:
    refs = list(input_refs)
    for r in refs:
        if not isinstance(r, SourceRef):
            raise ValueError(f"input_refs must contain SourceRef objects, got {type(r).__name__}")
    return CalcRun(name=name, version=version, inputs=inputs, output=output, input_refs=refs)


# ---------------------------------------------------------------------------------------------
# Input validation. Every helper returns the normalised value or raises ValueError.
# ---------------------------------------------------------------------------------------------


def req_int(name: str, value: Any, lo: int, hi: int) -> int:
    """An integer within [lo, hi]. Integral floats (26.0, as FHIR often stores them) are accepted;
    fractional values are refused because the score bands are defined on whole numbers."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    if isinstance(value, float):
        if not math.isfinite(value) or not value.is_integer():
            raise ValueError(f"{name} must be a whole number, got {value!r}")
        value = int(value)
    if not lo <= value <= hi:
        raise ValueError(f"{name}={value} is outside the plausible range {lo}-{hi}")
    return value


def req_float(name: str, value: Any, lo: float, hi: float) -> float:
    """A finite number within [lo, hi], returned as float."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{name} must be a number, got {value!r}")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")
    if not lo <= value <= hi:
        raise ValueError(f"{name}={value} is outside the plausible range {lo}-{hi}")
    return value


def opt_float(name: str, value: Any, lo: float, hi: float) -> float | None:
    return None if value is None else req_float(name, value, lo, hi)


def req_bool(name: str, value: Any) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be true or false, got {value!r}")
    return value


def req_choice(name: str, value: Any, choices: Sequence[Any]) -> Any:
    # bool is excluded so True cannot pass as 1 (e.g. spo2_scale).
    if isinstance(value, bool) or value not in choices:
        raise ValueError(f"{name} must be one of {list(choices)}, got {value!r}")
    return choices[list(choices).index(value)]  # canonical form, e.g. 1.0 -> 1
