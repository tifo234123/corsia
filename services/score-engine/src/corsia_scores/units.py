"""Unit conversions the calculations rely on. Each factor is quoted from the guideline it serves."""

from __future__ import annotations

import math

# KDIGO 2012 AKI guideline, "Conversion factors of metric units to SI units": creatinine (serum)
# mg/dL x 88.4 = umol/L. The same factor links the guideline's paired thresholds (4.0 mg/dL = 353.6 umol/L).
CREATININE_UMOL_L_PER_MG_DL = 88.4


def creatinine_umol_l_to_mg_dl(umol_l: float) -> float:
    """Serum creatinine in umol/L -> mg/dL (divide by 88.4). Not rounded: rounding happens only on output."""
    if isinstance(umol_l, bool) or not isinstance(umol_l, int | float) or not math.isfinite(umol_l):
        raise ValueError(f"creatinine must be a finite number, got {umol_l!r}")
    if umol_l <= 0:
        raise ValueError(f"creatinine must be positive, got {umol_l!r}")
    return umol_l / CREATININE_UMOL_L_PER_MG_DL
