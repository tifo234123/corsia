"""qSOFA — quick Sequential (Sepsis-related) Organ Failure Assessment.

Source: Singer M, Deutschman CS, Seymour CW, et al. The Third International Consensus Definitions
for Sepsis and Septic Shock (Sepsis-3). JAMA 2016;315(8):801-810. Criteria derived in Seymour CW,
et al. JAMA 2016;315(8):762-774.

Implementation version: 1.0.0

One point each for: respiratory rate >= 22 /min; systolic blood pressure <= 100 mmHg; altered
mentation (GCS < 15). Positive when the score is >= 2. qSOFA is a prompt to look for organ
dysfunction, not a diagnosis of sepsis, and a negative qSOFA does not rule sepsis out.

The inputs are whole numbers. The thresholds are plain inequalities, so a fractional reading converts
exactly: respiratory rate rounds down (21.5 is not >= 22) and systolic BP rounds up (100.5 is not <= 100).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from corsia_schemas import SourceRef

from corsia_scores._base import CalcRun, make_run, register_short_result, req_bool, req_int

NAME = "qsofa"
VERSION = "1.0.0"


def qsofa(
    *,
    resp_rate: int,
    sys_bp: int,
    altered_mentation: bool,
    input_refs: Sequence[SourceRef] = (),
) -> CalcRun:
    """Compute qSOFA. Raises ValueError on invalid input."""
    inputs: dict[str, Any] = {
        "resp_rate": req_int("resp_rate", resp_rate, 0, 80),
        "sys_bp": req_int("sys_bp", sys_bp, 20, 300),
        "altered_mentation": req_bool("altered_mentation", altered_mentation),
    }
    score = int(inputs["resp_rate"] >= 22) + int(inputs["sys_bp"] <= 100) + int(inputs["altered_mentation"])
    output = {"score": score, "positive": score >= 2}
    return make_run(NAME, VERSION, inputs, output, input_refs)


def _short(output: dict[str, Any]) -> str:
    return f"{output['score']}/3 ({'positive' if output['positive'] else 'negative'})"


register_short_result(NAME, _short)
