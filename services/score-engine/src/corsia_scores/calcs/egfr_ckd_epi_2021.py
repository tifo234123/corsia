"""eGFR — CKD-EPI 2021 creatinine equation (race-free).

Source: Inker LA, Eneanya ND, Coresh J, et al. New creatinine- and cystatin C-based equations to
estimate GFR without race. N Engl J Med 2021;385:1737-1749. doi:10.1056/NEJMoa2102953.
Endorsed by the NKF-ASN Task Force (Delgado C, et al. Am J Kidney Dis 2022;79:268-288).

Implementation version: 1.0.0

    eGFR = 142 x min(Scr/k, 1)^a x max(Scr/k, 1)^-1.200 x 0.9938^age x 1.012 [if female]

    female: k = 0.7, a = -0.241        male: k = 0.9, a = -0.302

Scr is serum creatinine in mg/dL (IDMS-traceable), age in years; result in mL/min/1.73 m2,
rounded to one decimal place. Creatinine in umol/L is converted first with
`corsia_scores.creatinine_umol_l_to_mg_dl` (divide by 88.4). Valid for adults (age >= 18) in steady
state; it is not a measure of kidney function during acute kidney injury, which callers must state
alongside the number. The estimate informs, and does not replace, a clinician's judgement (e.g. before
dosing a drug by kidney function).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

from corsia_schemas import SourceRef

from corsia_scores._base import CalcRun, make_run, register_short_result, req_choice, req_float, req_int

NAME = "egfr_ckd_epi_2021"
VERSION = "1.0.0"
UNIT = "mL/min/1.73m2"

_PARAMS = {  # sex -> (kappa, alpha, sex factor)
    "female": (0.7, -0.241, 1.012),
    "male": (0.9, -0.302, 1.0),
}


def egfr_value(creatinine_mg_dl: float, age: int, sex: str) -> float:
    """Unrounded CKD-EPI 2021 eGFR."""
    kappa, alpha, sex_factor = _PARAMS[sex]
    ratio = creatinine_mg_dl / kappa
    return 142.0 * min(ratio, 1.0) ** alpha * max(ratio, 1.0) ** -1.200 * 0.9938**age * sex_factor


def egfr_ckd_epi_2021(
    *,
    creatinine_mg_dl: float,
    age: int,
    sex: Literal["female", "male"],
    input_refs: Sequence[SourceRef] = (),
) -> CalcRun:
    """Estimate GFR with the CKD-EPI 2021 creatinine equation. Raises ValueError on invalid input."""
    inputs: dict[str, Any] = {
        "creatinine_mg_dl": req_float("creatinine_mg_dl", creatinine_mg_dl, 0.1, 30.0),
        "age": req_int("age", age, 0, 120),
        "sex": req_choice("sex", sex, ("female", "male")),
    }
    if inputs["age"] < 18:
        raise ValueError(f"age={inputs['age']}: CKD-EPI 2021 is validated for adults only (age >= 18)")
    value = egfr_value(inputs["creatinine_mg_dl"], inputs["age"], inputs["sex"])
    output = {"egfr": round(value, 1), "unit": UNIT}
    return make_run(NAME, VERSION, inputs, output, input_refs)


def _short(output: dict[str, Any]) -> str:
    return f"{output['egfr']} {output['unit']}"


register_short_result(NAME, _short)
