"""KDIGO 2012 AKI staging: every creatinine and urine-output path, highest stage wins."""

from __future__ import annotations

import pytest
from corsia_scores import creatinine_umol_l_to_mg_dl, kdigo_aki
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
    NOT_ASSESSED_RISE_48H,
    NOT_ASSESSED_RRT,
    NOT_ASSESSED_URINE,
)


def aki(**kw):
    kw.setdefault("baseline_creatinine_mg_dl", 1.0)
    kw.setdefault("current_creatinine_mg_dl", 1.0)
    return kdigo_aki(**kw).output


def test_no_aki():
    assert aki() == {
        "stage": 0,
        "criteria": [],
        "ratio": 1.0,
        "not_assessed": [NOT_ASSESSED_RISE_48H, NOT_ASSESSED_URINE, NOT_ASSESSED_RRT],
    }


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
    out = aki(
        baseline_creatinine_mg_dl=1.0,
        current_creatinine_mg_dl=4.5,
        rise_48h_mg_dl=1.0,
        urine_ml_kg_h=0.0,
        urine_hours=30,
        on_rrt=True,
    )
    assert out["stage"] == 3
    assert all(c.startswith(("stage 1:", "stage 2:", "stage 3:")) for c in out["criteria"])
    assert set(out["criteria"]) == {CRIT_RATIO_3, CRIT_RISE_48H, CRIT_ABS_4, CRIT_RRT, CRIT_ANURIA, CRIT_UO_3}


def test_rossi_creatinine_1_0_to_2_4_is_stage_2():
    out = aki(baseline_creatinine_mg_dl=1.0, current_creatinine_mg_dl=2.4)
    assert out == {
        "stage": 2,
        "criteria": [CRIT_RATIO_2],
        "ratio": 2.4,
        "not_assessed": [NOT_ASSESSED_RISE_48H, NOT_ASSESSED_URINE, NOT_ASSESSED_RRT],
    }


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
    ],
)
def test_invalid_inputs(kwargs, message):
    with pytest.raises(ValueError, match=message):
        aki(**kwargs)


# ---- KDIGO 2012 worked examples: Table 7 (diagnosis) and Table 10 (staging), chapter 2.4 ---------
# Creatinine series in mg/dl (umol/l): baseline/reference, then the value staged and the change from the
# value 48 h earlier where the table has one. Expected = "Max AKI stage" in Table 10.

KDIGO_TABLE_10 = [
    # case, reference, peak, rise within 48 h (None: no value 48 h before the peak), max stage
    ("A", 1.0, 2.0, 2.0 - 1.3, 2),  # day 1 1.3 -> day 3 2.0
    ("B", 1.0, 1.4, 1.4 - 1.1, 1),  # 1.4x only, but +0.3 in 48 h (criterion 2)
    ("C", 0.4, 0.7, 0.7 - 0.5, 1),  # 1.75x (criterion 1); +0.2 in 48 h is not enough
    ("D", 1.0, 1.5, None, 1),  # day 7 1.5 = 1.5x; day 3 is 4 days earlier
    ("E", 1.0, 2.2, None, 2),  # day 7 2.2 = 2.2x
    ("F", 1.0, 3.0, None, 3),  # reference is the lowest value (day 7); day 1 3.0 = 3.0x
    ("G", 1.6, 2.2, 2.2 - 1.8, 1),  # "may be as mild as stage 1 if the baseline is the nadir on day 7"
]


@pytest.mark.parametrize(("case", "reference", "peak", "rise", "stage"), KDIGO_TABLE_10)
def test_kdigo_table_10_worked_examples_mg_dl(case, reference, peak, rise, stage):
    out = aki(baseline_creatinine_mg_dl=reference, current_creatinine_mg_dl=peak, rise_48h_mg_dl=rise)
    assert out["stage"] == stage, case


KDIGO_TABLE_10_SI = [
    # the same cases in umol/l, as printed in the table
    ("A", 88, 177, 177 - 115, 2),
    ("B", 88, 124, 124 - 97, 1),
    ("C", 35, 62, 62 - 44, 1),
    ("D", 88, 133, None, 1),
    ("E", 88, 195, None, 2),
    ("F", 88, 265, None, 3),
    ("G", 141, 195, 195 - 159, 1),
]


@pytest.mark.parametrize(("case", "reference", "peak", "rise", "stage"), KDIGO_TABLE_10_SI)
def test_kdigo_table_10_worked_examples_umol_l(case, reference, peak, rise, stage):
    out = aki(
        baseline_creatinine_mg_dl=creatinine_umol_l_to_mg_dl(reference),
        current_creatinine_mg_dl=creatinine_umol_l_to_mg_dl(peak),
        rise_48h_mg_dl=None if rise is None else creatinine_umol_l_to_mg_dl(rise),
    )
    assert out["stage"] == stage, case


@pytest.mark.parametrize(("umol_l", "fires"), [(353, False), (354, True)])
def test_si_threshold_353_6_umol_l(umol_l, fires):
    # KDIGO stage 3: SCr >= 4.0 mg/dl (>= 353.6 umol/l), with an acute rise first.
    out = aki(
        baseline_creatinine_mg_dl=creatinine_umol_l_to_mg_dl(300),
        current_creatinine_mg_dl=creatinine_umol_l_to_mg_dl(umol_l),
        rise_48h_mg_dl=creatinine_umol_l_to_mg_dl(50),
    )
    assert (CRIT_ABS_4 in out["criteria"]) is fires


@pytest.mark.parametrize(("rise_umol_l", "fires"), [(26, False), (27, True)])
def test_si_threshold_26_5_umol_l(rise_umol_l, fires):
    # KDIGO: >= 0.3 mg/dl (>= 26.5 umol/l) within 48 h. Lab values in umol/l are whole numbers.
    out = aki(
        baseline_creatinine_mg_dl=creatinine_umol_l_to_mg_dl(100),
        current_creatinine_mg_dl=creatinine_umol_l_to_mg_dl(100 + rise_umol_l),
        rise_48h_mg_dl=creatinine_umol_l_to_mg_dl(rise_umol_l),
    )
    assert (CRIT_RISE_48H in out["criteria"]) is fires


def test_umol_l_conversion_factor_is_88_4():
    assert creatinine_umol_l_to_mg_dl(88.4) == 1.0
    assert creatinine_umol_l_to_mg_dl(353.6) == pytest.approx(4.0, abs=1e-12)
    for bad in (0, -5, float("nan"), float("inf"), "88", None, True):
        with pytest.raises(ValueError):
            creatinine_umol_l_to_mg_dl(bad)


# ---- "stage 0" must say what could not be checked ------------------------------------------------


@pytest.mark.parametrize(
    ("kwargs", "not_assessed"),
    [
        (dict(), [NOT_ASSESSED_RISE_48H, NOT_ASSESSED_URINE, NOT_ASSESSED_RRT]),
        (dict(rise_48h_mg_dl=0.1), [NOT_ASSESSED_URINE, NOT_ASSESSED_RRT]),
        (dict(urine_ml_kg_h=0.8, urine_hours=12), [NOT_ASSESSED_RISE_48H, NOT_ASSESSED_RRT]),
        (dict(on_rrt=False), [NOT_ASSESSED_RISE_48H, NOT_ASSESSED_URINE]),
        (dict(rise_48h_mg_dl=0.1, urine_ml_kg_h=0.8, urine_hours=12, on_rrt=False), []),
    ],
)
def test_not_assessed_lists_unchecked_criteria(kwargs, not_assessed):
    out = aki(current_creatinine_mg_dl=1.1, **kwargs)
    assert out["stage"] == 0
    assert out["not_assessed"] == not_assessed


def test_not_assessed_is_reported_even_when_staged():
    out = aki(current_creatinine_mg_dl=2.4)
    assert out["stage"] == 2
    assert out["not_assessed"] == [NOT_ASSESSED_RISE_48H, NOT_ASSESSED_URINE, NOT_ASSESSED_RRT]


def test_rrt_unknown_is_not_recorded_as_no_rrt():
    unknown, no = (
        kdigo_aki(baseline_creatinine_mg_dl=1.0, current_creatinine_mg_dl=1.0),
        kdigo_aki(baseline_creatinine_mg_dl=1.0, current_creatinine_mg_dl=1.0, on_rrt=False),
    )
    assert unknown.inputs["on_rrt"] is None and no.inputs["on_rrt"] is False
    assert unknown.run_id != no.run_id


# ---- the ratio shown never crosses a threshold the stage did not ---------------------------------


@pytest.mark.parametrize(
    ("baseline", "current", "ratio", "stage"),
    [
        (2.0, 2.99, 1.49, 0),  # 1.495x: rounding would show 1.5 next to "stage 0"
        (2.0, 3.99, 1.99, 1),  # 1.995x: rounding would show 2.0 next to "stage 1"
        (1.0, 2.995, 2.99, 2),  # 2.995x: rounding would show 3.0 next to "stage 2"
        (0.3, 0.45, 1.5, 1),  # exact 1.5x stays 1.5 despite binary floating point
        (0.2, 0.6, 3.0, 3),
        (1.0, 2.4, 2.4, 2),
    ],
)
def test_ratio_is_truncated_not_rounded(baseline, current, ratio, stage):
    out = aki(baseline_creatinine_mg_dl=baseline, current_creatinine_mg_dl=current)
    assert out["ratio"] == ratio
    assert out["stage"] == stage


# ---- impossible combinations --------------------------------------------------------------------


@pytest.mark.parametrize("rise", [1.3, 2.0, -29.5])
def test_rise_implying_impossible_earlier_value_is_refused(rise):
    # current 1.3: a rise of 1.3 means the earlier value was 0.0 mg/dL; -29.5 means 30.8 mg/dL.
    with pytest.raises(ValueError, match="earlier creatinine"):
        aki(current_creatinine_mg_dl=1.3, rise_48h_mg_dl=rise)


def test_rise_to_lowest_plausible_earlier_value_is_accepted():
    assert aki(current_creatinine_mg_dl=1.3, rise_48h_mg_dl=1.2)["stage"] == 1


def test_version_is_1_1_0():
    assert kdigo_aki(baseline_creatinine_mg_dl=1.0, current_creatinine_mg_dl=1.0).version == "1.1.0"
