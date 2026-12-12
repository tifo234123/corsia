"""NEWS2 — National Early Warning Score 2.

Source: Royal College of Physicians. National Early Warning Score (NEWS) 2: Standardising the
assessment of acute-illness severity in the NHS. Updated report of a working party. London: RCP,
December 2017. Chart 1 (the NEWS2 scoring system) and Chart 2 (clinical response thresholds).

Implementation version: 1.0.0

Parameter bands (score in brackets):
  Respiration rate /min    <=8 (3) | 9-11 (1) | 12-20 (0) | 21-24 (2) | >=25 (3)
  SpO2 scale 1 %           <=91 (3) | 92-93 (2) | 94-95 (1) | >=96 (0)
  SpO2 scale 2 %           <=83 (3) | 84-85 (2) | 86-87 (1) | 88-92 or >=93 on air (0)
                           93-94 on O2 (1) | 95-96 on O2 (2) | >=97 on O2 (3)
  Air or oxygen            air (0) | oxygen (2)
  Systolic BP mmHg         <=90 (3) | 91-100 (2) | 101-110 (1) | 111-219 (0) | >=220 (3)
  Pulse /min               <=40 (3) | 41-50 (1) | 51-90 (0) | 91-110 (1) | 111-130 (2) | >=131 (3)
  Consciousness            Alert (0) | new Confusion, Voice, Pain, Unresponsive (3)
  Temperature °C           <=35.0 (3) | 35.1-36.0 (1) | 36.1-38.0 (0) | 38.1-39.0 (1) | >=39.1 (2)

SpO2 scale 2 is only for patients with confirmed hypercapnic respiratory failure and a prescribed
target range of 88-92 %, as decided by a clinician; the caller chooses the scale.

Temperature is compared against the chart's one-decimal limits directly: a value between two chart
rows (for example 38.04) falls into the higher-risk row, which never under-scores.

Clinical risk (RCP Chart 2): aggregate 0-4 low, but "low-medium" when any single parameter scores 3
(the red score); 5-6 medium; 7 or more high.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

from corsia_schemas import SourceRef

from corsia_scores._base import (
    CalcRun,
    make_run,
    register_short_result,
    req_bool,
    req_choice,
    req_float,
    req_int,
)

NAME = "news2"
VERSION = "1.0.0"

CONSCIOUSNESS_LEVELS = ("A", "C", "V", "P", "U")


def score_resp_rate(rr: int) -> int:
    if rr <= 8:
        return 3
    if rr <= 11:
        return 1
    if rr <= 20:
        return 0
    if rr <= 24:
        return 2
    return 3


def score_spo2_scale1(spo2: int) -> int:
    if spo2 <= 91:
        return 3
    if spo2 <= 93:
        return 2
    if spo2 <= 95:
        return 1
    return 0


def score_spo2_scale2(spo2: int, on_oxygen: bool) -> int:
    if spo2 <= 83:
        return 3
    if spo2 <= 85:
        return 2
    if spo2 <= 87:
        return 1
    if spo2 <= 92 or not on_oxygen:  # 88-92, or >=93 breathing air
        return 0
    if spo2 <= 94:
        return 1
    if spo2 <= 96:
        return 2
    return 3


def score_sys_bp(sbp: int) -> int:
    if sbp <= 90:
        return 3
    if sbp <= 100:
        return 2
    if sbp <= 110:
        return 1
    if sbp <= 219:
        return 0
    return 3


def score_heart_rate(hr: int) -> int:
    if hr <= 40:
        return 3
    if hr <= 50:
        return 1
    if hr <= 90:
        return 0
    if hr <= 110:
        return 1
    if hr <= 130:
        return 2
    return 3


def score_consciousness(level: str) -> int:
    return 0 if level == "A" else 3


def score_temperature(t: float) -> int:
    if t <= 35.0:
        return 3
    if t <= 36.0:
        return 1
    if t <= 38.0:
        return 0
    if t <= 39.0:
        return 1
    return 2


def risk_band(total: int, red_score: bool) -> str:
    if total >= 7:
        return "high"
    if total >= 5:
        return "medium"
    return "low-medium" if red_score else "low"


def news2(
    *,
    resp_rate: int,
    spo2: int,
    spo2_scale: Literal[1, 2] = 1,
    on_oxygen: bool,
    sys_bp: int,
    heart_rate: int,
    consciousness: Literal["A", "C", "V", "P", "U"],
    temp_c: float,
    input_refs: Sequence[SourceRef] = (),
) -> CalcRun:
    """Compute NEWS2 from one set of observations. Raises ValueError on invalid input."""
    inputs: dict[str, Any] = {
        "resp_rate": req_int("resp_rate", resp_rate, 0, 80),
        "spo2": req_int("spo2", spo2, 0, 100),
        "spo2_scale": req_choice("spo2_scale", spo2_scale, (1, 2)),
        "on_oxygen": req_bool("on_oxygen", on_oxygen),
        "sys_bp": req_int("sys_bp", sys_bp, 20, 300),
        "heart_rate": req_int("heart_rate", heart_rate, 0, 300),
        "consciousness": req_choice("consciousness", consciousness, CONSCIOUSNESS_LEVELS),
        "temp_c": req_float("temp_c", temp_c, 25.0, 45.0),
    }

    if inputs["spo2_scale"] == 1:
        spo2_points = score_spo2_scale1(inputs["spo2"])
    else:
        spo2_points = score_spo2_scale2(inputs["spo2"], inputs["on_oxygen"])

    components = {
        "resp_rate": score_resp_rate(inputs["resp_rate"]),
        "spo2": spo2_points,
        "air_or_oxygen": 2 if inputs["on_oxygen"] else 0,
        "sys_bp": score_sys_bp(inputs["sys_bp"]),
        "heart_rate": score_heart_rate(inputs["heart_rate"]),
        "consciousness": score_consciousness(inputs["consciousness"]),
        "temperature": score_temperature(inputs["temp_c"]),
    }
    total = sum(components.values())
    red_score = any(points == 3 for points in components.values())
    output = {
        "total": total,
        "components": components,
        "risk": risk_band(total, red_score),
        "red_score": red_score,
    }
    return make_run(NAME, VERSION, inputs, output, input_refs)


def _short(output: dict[str, Any]) -> str:
    red = ", red score" if output.get("red_score") else ""
    return f"{output['total']} ({output['risk']}{red})"


register_short_result(NAME, _short)
