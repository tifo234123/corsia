"""CKD-EPI 2021 creatinine eGFR, checked against values worked out by hand.

eGFR = 142 x min(Scr/k,1)^a x max(Scr/k,1)^-1.200 x 0.9938^age x 1.012 [female]
female k=0.7 a=-0.241; male k=0.9 a=-0.302.
"""

from __future__ import annotations

import pytest
from corsia_scores import creatinine_umol_l_to_mg_dl, egfr_ckd_epi_2021
from corsia_scores.calcs.egfr_ckd_epi_2021 import egfr_value


def egfr(scr, age, sex):
    return egfr_ckd_epi_2021(creatinine_mg_dl=scr, age=age, sex=sex).output["egfr"]


def test_female_74_creatinine_2_4():
    # Scr/k = 2.4/0.7 = 3.428571 -> min term = 1, max term = 3.428571^-1.2
    #   ln 3.428571 = 1.232144; x -1.2 = -1.478573; e^-1.478573 = 0.227963
    # 0.9938^74: ln 0.9938 = -0.0062193; x 74 = -0.460227; e^-0.460227 = 0.631141
    # 142 x 0.227963 = 32.3707; x 0.631141 = 20.4305; x 1.012 (female) = 20.6757 -> 20.7
    run = egfr_ckd_epi_2021(creatinine_mg_dl=2.4, age=74, sex="female")
    assert run.output == {"egfr": 20.7, "unit": "mL/min/1.73m2"}
    assert 20.0 <= run.output["egfr"] <= 21.0


def test_male_50_creatinine_1_0():
    # Scr/k = 1.0/0.9 = 1.111111 -> max term = 1.111111^-1.2 = e^(-1.2 x 0.105361) = e^-0.126433 = 0.881234
    # 0.9938^50 = e^(50 x -0.0062193) = e^-0.310965 = 0.732773
    # 142 x 0.881234 x 0.732773 = 91.70 -> 91.7
    assert egfr(1.0, 50, "male") == 91.7


def test_female_50_creatinine_at_kappa():
    # Scr/k = 0.7/0.7 = 1 -> both creatinine terms = 1
    # 142 x 0.732773 (0.9938^50) x 1.012 = 105.30 -> 105.3
    assert egfr(0.7, 50, "female") == 105.3


def test_female_30_low_creatinine_uses_alpha():
    # Scr/k = 0.5/0.7 = 0.714286 -> min term = 0.714286^-0.241
    #   = e^(-0.241 x -0.336472) = e^0.081090 = 1.084469
    # 0.9938^30 = e^(30 x -0.0062193) = e^-0.186579 = 0.829791
    # 142 x 1.084469 x 0.829791 x 1.012 = 129.32 -> 129.3
    assert egfr(0.5, 30, "female") == 129.3


def test_male_40_low_creatinine_uses_alpha():
    # Scr/k = 0.6/0.9 = 0.666667 -> min term = 0.666667^-0.302
    #   = e^(-0.302 x -0.405465) = e^0.122450 = 1.130263
    # 0.9938^40 = e^(40 x -0.0062193) = e^-0.248772 = 0.779771
    # 142 x 1.130263 x 0.779771 = 125.15 -> 125.1
    assert egfr(0.6, 40, "male") == 125.1


def test_male_60_creatinine_3_0():
    # Scr/k = 3.0/0.9 = 3.333333 -> max term = e^(-1.2 x 1.203973) = e^-1.444767 = 0.235800
    # 0.9938^60 = e^(60 x -0.0062193) = e^-0.373158 = 0.688545
    # 142 x 0.235800 x 0.688545 = 23.055 -> 23.1
    assert egfr(3.0, 60, "male") == 23.1


def test_female_factor_is_1_012_at_same_normalised_creatinine():
    # Same Scr/k ratio (1.0) and age: only the 1.012 factor differs.
    f, m = egfr(0.7, 60, "female"), egfr(0.9, 60, "male")
    assert f == pytest.approx(m * 1.012, abs=0.1)


def test_egfr_falls_with_age_and_creatinine():
    assert egfr(1.0, 40, "male") > egfr(1.0, 70, "male")
    assert egfr(1.0, 60, "female") > egfr(1.5, 60, "female") > egfr(3.0, 60, "female")


def test_rossi_baseline_vs_current():
    # Synthetic sample patient (74 F): baseline creatinine 1.0 -> 2.4 mg/dL.
    assert egfr(1.0, 74, "female") == 59.1
    assert egfr(2.4, 74, "female") == 20.7


def test_integer_creatinine_normalised_to_float():
    a = egfr_ckd_epi_2021(creatinine_mg_dl=2, age=70, sex="male")
    b = egfr_ckd_epi_2021(creatinine_mg_dl=2.0, age=70, sex="male")
    assert a.run_id == b.run_id
    assert a.output == b.output


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        (dict(creatinine_mg_dl=0.0, age=50, sex="male"), "creatinine_mg_dl"),
        (dict(creatinine_mg_dl=-1.0, age=50, sex="male"), "creatinine_mg_dl"),
        (dict(creatinine_mg_dl=31.0, age=50, sex="male"), "creatinine_mg_dl"),
        (dict(creatinine_mg_dl="1.0", age=50, sex="male"), "creatinine_mg_dl"),
        (dict(creatinine_mg_dl=float("inf"), age=50, sex="male"), "creatinine_mg_dl"),
        (dict(creatinine_mg_dl=1.0, age=17, sex="male"), "adults only"),
        (dict(creatinine_mg_dl=1.0, age=121, sex="male"), "age"),
        (dict(creatinine_mg_dl=1.0, age=50.5, sex="male"), "age"),
        (dict(creatinine_mg_dl=1.0, age=50, sex="F"), "sex"),
        (dict(creatinine_mg_dl=1.0, age=50, sex="other"), "sex"),
    ],
)
def test_invalid_inputs(kwargs, message):
    with pytest.raises(ValueError, match=message):
        egfr_ckd_epi_2021(**kwargs)


# ---- NKF published test cases ----------------------------------------------------------------------
# National Kidney Foundation, "Example IT ticket: implement the 2021 CKD-EPI equation to calculate eGFR
# from creatinine", table "Age, sex and creatinine combinations to use for testing" (results in whole
# numbers, as NKF reports them). They exercise both sides of kappa for each sex at ages 18 and 90.

NKF_TEST_CASES = [
    (18, "male", 0.90, 127),
    (18, "male", 0.91, 125),
    (18, "female", 0.70, 128),
    (18, "female", 0.71, 126),
    (90, "male", 0.50, 97),
    (90, "male", 1.50, 44),
    (90, "female", 0.50, 89),
    (90, "female", 1.50, 33),
]


@pytest.mark.parametrize(("age", "sex", "scr", "expected"), NKF_TEST_CASES)
def test_nkf_published_test_cases(age, sex, scr, expected):
    value = egfr_value(scr, age, sex)
    assert round(value) == expected
    assert egfr(scr, age, sex) == round(value, 1)


@pytest.mark.parametrize("sex", ["female", "male"])
def test_under_18_is_not_calculated(sex):
    # NKF: "<18 ... do not calculate"; the 18th birthday is the first age calculated.
    with pytest.raises(ValueError, match="adults only"):
        egfr_ckd_epi_2021(creatinine_mg_dl=0.8, age=17, sex=sex)
    assert egfr_ckd_epi_2021(creatinine_mg_dl=0.8, age=18, sex=sex).output["egfr"] > 0


@pytest.mark.parametrize(("sex", "kappa"), [("female", 0.7), ("male", 0.9)])
def test_curve_is_continuous_at_kappa(sex, kappa):
    # Both branches give the same value at Scr = kappa (the two creatinine terms are 1).
    below, at, above = (egfr_value(kappa + d, 50, sex) for d in (-1e-9, 0.0, 1e-9))
    assert below == pytest.approx(at, rel=1e-8) and above == pytest.approx(at, rel=1e-8)


def test_umol_l_input_via_conversion():
    # 212 umol/L = 2.398 mg/dL; same patient as test_female_74_creatinine_2_4.
    scr = creatinine_umol_l_to_mg_dl(212)
    assert egfr(scr, 74, "female") == pytest.approx(20.7, abs=0.1)
