"""KDIGO 2012 AKI staging: every creatinine and urine-output path, highest stage wins."""

from __future__ import annotations

import pytest
from corsia_scores import kdigo_aki
from corsia_scores.calcs.kdigo_aki import (
    CRIT_ABS_4,
    CRIT_ANURIA,
    CRIT_RATIO_1,
    CRIT_RATIO_2,
    CRIT_RATIO_3,
    CRIT_RISE_48H,
    CRIT_RRT,
    CRIT_UO_1,
    CRIT_UO_2,
    CRIT_UO_3,
)


def aki(**kw):
    kw.setdefault("baseline_creatinine_mg_dl", 1.0)
    kw.setdefault("current_creatinine_mg_dl", 1.0)
    return kdigo_aki(**kw).output


def test_no_aki():
    assert aki() == {"stage": 0, "criteria": [], "ratio": 1.0}


@pytest.mark.parametrize(
    ("current", "stage", "criteria"),
    [
        (1.49, 0, []),
        (1.5, 1, [CRIT_RATIO_1]),
        (1.99, 1, [CRIT_RATIO_1]),
        (2.0, 2, [CRIT_RATIO_2]),
        (2.99, 2, [CRIT_RATIO_2]),
        (3.0, 3, [CRIT_RATIO_3]),
        (3.9, 3, [CRIT_RATIO_3]),
    ],
)
def test_creatinine_ratio_bands(current, stage, criteria):
    out = aki(current_creatinine_mg_dl=current)
    assert out["stage"] == stage
    assert out["criteria"] == criteria
    assert out["ratio"] == round(current, 2)


def test_ratio_boundary_survives_floating_point():
    # 0.45 / 0.3 is 1.4999999999999998 in binary floating point; KDIGO says this is 1.5x.
    out = aki(baseline_creatinine_mg_dl=0.3, current_creatinine_mg_dl=0.45)
    assert out["stage"] == 1
    assert out["criteria"] == [CRIT_RATIO_1]
    # 0.6 / 0.2 -> 2.9999999999999996, still 3.0x
    assert aki(baseline_creatinine_mg_dl=0.2, current_creatinine_mg_dl=0.6)["stage"] == 3


@pytest.mark.parametrize(("rise", "stage"), [(0.29, 0), (0.3, 1), (0.5, 1), (-0.2, 0)])
def test_rise_within_48h(rise, stage):
    # Ratio stays < 1.5 (1.0 -> 1.3) so only the absolute 48 h rise can fire.
    out = aki(current_creatinine_mg_dl=1.3, rise_48h_mg_dl=rise)
    assert out["stage"] == stage
    assert out["criteria"] == ([CRIT_RISE_48H] if stage else [])


def test_rise_and_ratio_both_reported():
    out = aki(current_creatinine_mg_dl=2.1, rise_48h_mg_dl=0.8)
    assert out["stage"] == 2
    assert out["criteria"] == [CRIT_RATIO_2, CRIT_RISE_48H]


def test_creatinine_4_with_acute_rise_48h_is_stage_3():
    # Baseline 2.5 -> 4.0 is only 1.6x, but SCr >= 4.0 with a >= 0.3 rise in 48 h is stage 3.
    out = aki(baseline_creatinine_mg_dl=2.5, current_creatinine_mg_dl=4.0, rise_48h_mg_dl=0.5)
    assert out["stage"] == 3
    assert out["criteria"] == [CRIT_ABS_4, CRIT_RATIO_1, CRIT_RISE_48H]


def test_creatinine_4_with_ratio_1_5_is_stage_3():
    out = aki(baseline_creatinine_mg_dl=2.6, current_creatinine_mg_dl=4.2)  # 1.62x, no 48 h data
    assert out["stage"] == 3
    assert out["criteria"] == [CRIT_ABS_4, CRIT_RATIO_1]


def test_creatinine_4_without_acute_rise_is_not_stage_3():
    # Chronic kidney disease with stable SCr 4.2 (baseline 3.8, rise 0.1): no AKI.
    out = aki(baseline_creatinine_mg_dl=3.8, current_creatinine_mg_dl=4.2, rise_48h_mg_dl=0.1)
    assert out["stage"] == 0
    assert out["criteria"] == []


def test_creatinine_just_below_4_with_rise_is_stage_1():
    out = aki(baseline_creatinine_mg_dl=3.0, current_creatinine_mg_dl=3.99, rise_48h_mg_dl=0.4)
    assert out["stage"] == 1
    assert out["criteria"] == [CRIT_RISE_48H]


def test_rrt_is_stage_3():
    out = aki(on_rrt=True)
    assert out["stage"] == 3
    assert out["criteria"] == [CRIT_RRT]


@pytest.mark.parametrize(
    ("rate", "hours", "stage", "criteria"),
    [
        (0.4, 5.9, 0, []),
        (0.4, 6, 1, [CRIT_UO_1]),
        (0.49, 11.9, 1, [CRIT_UO_1]),
        (0.5, 12, 0, []),  # 0.5 is not < 0.5
        (0.4, 12, 2, [CRIT_UO_2]),
        (0.4, 30, 2, [CRIT_UO_2]),  # < 0.5 but not < 0.3: stays stage 2 however long
        (0.29, 23.9, 2, [CRIT_UO_2]),
        (0.29, 24, 3, [CRIT_UO_3]),
        (0.3, 24, 2, [CRIT_UO_2]),  # 0.3 is not < 0.3
        (0.0, 11.9, 1, [CRIT_UO_1]),
        (0.0, 12, 3, [CRIT_ANURIA, CRIT_UO_2]),
        (0.0, 24, 3, [CRIT_ANURIA, CRIT_UO_3]),
    ],
)
def test_urine_output_paths(rate, hours, stage, criteria):
    out = aki(urine_ml_kg_h=rate, urine_hours=hours)
    assert out["stage"] == stage
    assert out["criteria"] == criteria


def test_highest_stage_wins_across_criteria():
    # Creatinine says stage 1, urine says stage 2 -> stage 2, both listed, highest first.
    out = aki(current_creatinine_mg_dl=1.6, urine_ml_kg_h=0.4, urine_hours=14)
    assert out["stage"] == 2
    assert out["criteria"] == [CRIT_UO_2, CRIT_RATIO_1]
    # Creatinine stage 3, urine stage 1 -> stage 3.
    out = aki(current_creatinine_mg_dl=3.2, urine_ml_kg_h=0.4, urine_hours=7, on_rrt=True)
    assert out["stage"] == 3
    assert out["criteria"] == [CRIT_RATIO_3, CRIT_RRT, CRIT_UO_1]


def test_every_criterion_names_its_stage():
    out = aki(baseline_creatinine_mg_dl=1.0, current_creatinine_mg_dl=4.5, rise_48h_mg_dl=1.0,
              urine_ml_kg_h=0.0, urine_hours=30, on_rrt=True)
    assert out["stage"] == 3
    assert all(c.startswith(("stage 1:", "stage 2:", "stage 3:")) for c in out["criteria"])
    assert set(out["criteria"]) == {CRIT_RATIO_3, CRIT_RISE_48H, CRIT_ABS_4, CRIT_RRT, CRIT_ANURIA, CRIT_UO_3}


def test_rossi_creatinine_1_0_to_2_4_is_stage_2():
    out = aki(baseline_creatinine_mg_dl=1.0, current_creatinine_mg_dl=2.4)
    assert out == {"stage": 2, "criteria": [CRIT_RATIO_2], "ratio": 2.4}


def test_creatinine_fall_is_no_aki():
    assert aki(baseline_creatinine_mg_dl=2.0, current_creatinine_mg_dl=1.0)["stage"] == 0


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        (dict(baseline_creatinine_mg_dl=0.0), "baseline_creatinine_mg_dl"),
        (dict(baseline_creatinine_mg_dl=21.0), "baseline_creatinine_mg_dl"),
        (dict(current_creatinine_mg_dl=-1.0), "current_creatinine_mg_dl"),
        (dict(current_creatinine_mg_dl=None), "current_creatinine_mg_dl"),
        (dict(rise_48h_mg_dl=float("nan")), "rise_48h_mg_dl"),
        (dict(urine_ml_kg_h=-0.1, urine_hours=6), "urine_ml_kg_h"),
        (dict(urine_ml_kg_h=0.4, urine_hours=-1), "urine_hours"),
        (dict(urine_ml_kg_h=0.4), "given together"),
        (dict(urine_hours=8), "given together"),
        (dict(on_rrt="yes"), "on_rrt"),
        (dict(on_rrt=None), "on_rrt"),
    ],
)
def test_invalid_inputs(kwargs, message):
    with pytest.raises(ValueError, match=message):
        aki(**kwargs)
