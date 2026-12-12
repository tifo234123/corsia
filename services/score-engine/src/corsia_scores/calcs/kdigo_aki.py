"""KDIGO acute kidney injury (AKI) staging.

Source: Kidney Disease: Improving Global Outcomes (KDIGO) Acute Kidney Injury Work Group. KDIGO
Clinical Practice Guideline for Acute Kidney Injury. Kidney Int Suppl 2012;2:1-138, Table 2
(staging of AKI) and recommendation 2.1.1-2.1.2.

Implementation version: 1.0.0

Serum creatinine (SCr, mg/dL) criteria:
  stage 1  rise >= 0.3 mg/dL within 48 h, or SCr 1.5-1.9 x baseline
  stage 2  SCr 2.0-2.9 x baseline
  stage 3  SCr >= 3.0 x baseline, or SCr >= 4.0 mg/dL with an acute rise
           (acute rise = >= 0.3 mg/dL within 48 h or >= 1.5 x baseline), or renal replacement therapy
Urine output (UO, mL/kg/h sustained for `urine_hours`):
  stage 1  < 0.5 for 6-12 h
  stage 2  < 0.5 for >= 12 h
  stage 3  < 0.3 for >= 24 h, or anuria (0) for >= 12 h

The patient is given the highest stage reached by any criterion. Every criterion that fired is
listed (one entry per creatinine band, urine band and other rule), each prefixed with its stage.

The "x baseline" comparisons are made as SCr >= k x baseline with a 1e-9 tolerance, so exact
boundary values (e.g. 0.45 vs 0.3 x 1.5) are not lost to binary floating point rounding.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from corsia_schemas import SourceRef

from corsia_scores._base import CalcRun, make_run, opt_float, register_short_result, req_bool, req_float

NAME = "kdigo_aki"
VERSION = "1.0.0"

_EPS = 1e-9

CRIT_RATIO_1 = "stage 1: creatinine 1.5-1.9x baseline"
CRIT_RISE_48H = "stage 1: creatinine rise >=0.3 mg/dL within 48 h"
CRIT_RATIO_2 = "stage 2: creatinine 2.0-2.9x baseline"
CRIT_RATIO_3 = "stage 3: creatinine >=3.0x baseline"
CRIT_ABS_4 = "stage 3: creatinine >=4.0 mg/dL with an acute rise"
CRIT_RRT = "stage 3: renal replacement therapy"
CRIT_UO_1 = "stage 1: urine output <0.5 mL/kg/h for 6-12 h"
CRIT_UO_2 = "stage 2: urine output <0.5 mL/kg/h for >=12 h"
CRIT_UO_3 = "stage 3: urine output <0.3 mL/kg/h for >=24 h"
CRIT_ANURIA = "stage 3: anuria for >=12 h"


def _ge(a: float, b: float) -> bool:
    return a >= b - _EPS


def kdigo_aki(
    *,
    baseline_creatinine_mg_dl: float,
    current_creatinine_mg_dl: float,
    rise_48h_mg_dl: float | None = None,
    urine_ml_kg_h: float | None = None,
    urine_hours: float | None = None,
    on_rrt: bool = False,
    input_refs: Sequence[SourceRef] = (),
) -> CalcRun:
    """Stage AKI by KDIGO 2012. Raises ValueError on invalid input."""
    inputs: dict[str, Any] = {
        "baseline_creatinine_mg_dl": req_float(
            "baseline_creatinine_mg_dl", baseline_creatinine_mg_dl, 0.1, 20.0
        ),
        "current_creatinine_mg_dl": req_float(
            "current_creatinine_mg_dl", current_creatinine_mg_dl, 0.1, 30.0
        ),
        "rise_48h_mg_dl": opt_float("rise_48h_mg_dl", rise_48h_mg_dl, -30.0, 30.0),
        "urine_ml_kg_h": opt_float("urine_ml_kg_h", urine_ml_kg_h, 0.0, 50.0),
        "urine_hours": opt_float("urine_hours", urine_hours, 0.0, 720.0),
        "on_rrt": req_bool("on_rrt", on_rrt),
    }
    if (inputs["urine_ml_kg_h"] is None) != (inputs["urine_hours"] is None):
        raise ValueError(
            "urine_ml_kg_h and urine_hours must be given together (rate and the hours it lasted)"
        )

    base = inputs["baseline_creatinine_mg_dl"]
    cur = inputs["current_creatinine_mg_dl"]
    rise = inputs["rise_48h_mg_dl"]
    ratio = cur / base

    fired: list[tuple[int, str]] = []

    # Creatinine ratio: exactly one band applies.
    if _ge(cur, 3.0 * base):
        fired.append((3, CRIT_RATIO_3))
    elif _ge(cur, 2.0 * base):
        fired.append((2, CRIT_RATIO_2))
    elif _ge(cur, 1.5 * base):
        fired.append((1, CRIT_RATIO_1))

    rise_fired = rise is not None and _ge(rise, 0.3)
    if rise_fired:
        fired.append((1, CRIT_RISE_48H))

    acute_rise = rise_fired or _ge(cur, 1.5 * base)
    if _ge(cur, 4.0) and acute_rise:
        fired.append((3, CRIT_ABS_4))

    if inputs["on_rrt"]:
        fired.append((3, CRIT_RRT))

    uo, hours = inputs["urine_ml_kg_h"], inputs["urine_hours"]
    if uo is not None and hours is not None:
        if uo == 0.0 and _ge(hours, 12.0):
            fired.append((3, CRIT_ANURIA))
        if uo < 0.3 and _ge(hours, 24.0):
            fired.append((3, CRIT_UO_3))
        elif uo < 0.5 and _ge(hours, 12.0):
            fired.append((2, CRIT_UO_2))
        elif uo < 0.5 and _ge(hours, 6.0):
            fired.append((1, CRIT_UO_1))

    fired.sort(key=lambda item: -item[0])  # highest stage first; stable within a stage
    output = {
        "stage": max((stage for stage, _ in fired), default=0),
        "criteria": [text for _, text in fired],
        "ratio": round(ratio, 2),
    }
    return make_run(NAME, VERSION, inputs, output, input_refs)


def _short(output: dict[str, Any]) -> str:
    return f"stage {output['stage']} ({output['ratio']}x baseline)"


register_short_result(NAME, _short)
