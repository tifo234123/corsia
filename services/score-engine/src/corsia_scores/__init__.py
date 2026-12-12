"""Corsia score engine: deterministic clinical calculations (contract A in docs/architecture/CONTRACTS.md).

No LLM and no I/O, ever. Every calculation validates its inputs (ValueError with a clear message),
returns a frozen `CalcRun` with a content-addressed `run_id`, and can be cited via `CalcRun.ref()`.

Calculations:
- `news2`              RCP NEWS2 (2017), incl. SpO2 scale 2          -> corsia_scores.calcs.news2
- `egfr_ckd_epi_2021`  CKD-EPI 2021 race-free creatinine eGFR        -> corsia_scores.calcs.egfr_ckd_epi_2021
- `kdigo_aki`          KDIGO 2012 AKI staging (creatinine + urine)   -> corsia_scores.calcs.kdigo_aki
- `qsofa`              Sepsis-3 qSOFA                                -> corsia_scores.calcs.qsofa

Every result supports a clinician's decision; none of them is a decision or a diagnosis by itself.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any

from corsia_scores._base import CalcRun, canonical_json, compute_run_id
from corsia_scores.calcs.egfr_ckd_epi_2021 import egfr_ckd_epi_2021
from corsia_scores.calcs.kdigo_aki import kdigo_aki
from corsia_scores.calcs.news2 import news2
from corsia_scores.calcs.qsofa import qsofa
from corsia_scores.units import creatinine_umol_l_to_mg_dl

CALCS: dict[str, Callable[..., CalcRun]] = {
    "news2": news2,
    "egfr_ckd_epi_2021": egfr_ckd_epi_2021,
    "kdigo_aki": kdigo_aki,
    "qsofa": qsofa,
}


def run(name: str, **inputs: Any) -> CalcRun:
    """Run a calculation by name. Unknown name -> KeyError; invalid inputs -> ValueError."""
    try:
        fn = CALCS[name]
    except KeyError:
        raise KeyError(f"unknown calculation {name!r}; known: {sorted(CALCS)}") from None
    try:
        inspect.signature(fn).bind(**inputs)
    except TypeError as exc:  # missing or unexpected keyword: report it as an input error
        raise ValueError(f"{name}: {exc}") from None
    return fn(**inputs)


__all__ = [
    "CALCS",
    "CalcRun",
    "canonical_json",
    "compute_run_id",
    "creatinine_umol_l_to_mg_dl",
    "egfr_ckd_epi_2021",
    "kdigo_aki",
    "news2",
    "qsofa",
    "run",
]
