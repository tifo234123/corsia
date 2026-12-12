"""NEWS2 (RCP 2017): every band edge of every parameter, SpO2 scale 2, red score, risk bands."""

from __future__ import annotations

import pytest
from corsia_scores import news2
from corsia_scores.calcs.news2 import scoring_integer

# A fully normal set of observations: every component scores 0.
NORMAL = dict(
    resp_rate=16,
    spo2=97,
    spo2_scale=1,
    on_oxygen=False,
    sys_bp=120,
    heart_rate=70,
    consciousness="A",
    temp_c=37.0,
)


def calc(**overrides):
    return news2(**{**NORMAL, **overrides})


def test_normal_observations_score_zero():
    out = calc().output
    assert out["total"] == 0
    assert set(out["components"].values()) == {0}
    assert out["risk"] == "low"
    assert out["red_score"] is False
    assert list(out["components"]) == [
        "resp_rate",
        "spo2",
        "air_or_oxygen",
        "sys_bp",
        "heart_rate",
        "consciousness",
        "temperature",
    ]


@pytest.mark.parametrize(
    ("rr", "points"),
    [(0, 3), (8, 3), (9, 1), (11, 1), (12, 0), (20, 0), (21, 2), (24, 2), (25, 3), (60, 3)],
)
def test_resp_rate_bands(rr, points):
    assert calc(resp_rate=rr).output["components"]["resp_rate"] == points


@pytest.mark.parametrize(
    ("spo2", "points"),
    [(70, 3), (91, 3), (92, 2), (93, 2), (94, 1), (95, 1), (96, 0), (100, 0)],
)
@pytest.mark.parametrize("on_oxygen", [False, True])
def test_spo2_scale1_bands(spo2, points, on_oxygen):
    # Scale 1 does not depend on oxygen for the SpO2 component.
    out = calc(spo2=spo2, spo2_scale=1, on_oxygen=on_oxygen).output
    assert out["components"]["spo2"] == points


@pytest.mark.parametrize(
    ("spo2", "points"),
    [
        (75, 3),
        (83, 3),
        (84, 2),
        (85, 2),
        (86, 1),
        (87, 1),
        (88, 0),
        (92, 0),
        (93, 0),
        (94, 0),
        (96, 0),
        (97, 0),
        (100, 0),
    ],
)
def test_spo2_scale2_bands_on_air(spo2, points):
    # On air, scale 2 scores >= 93 as 0 (the "88-92, >=93 on air" column).
    out = calc(spo2=spo2, spo2_scale=2, on_oxygen=False).output
    assert out["components"]["spo2"] == points
    assert out["components"]["air_or_oxygen"] == 0


@pytest.mark.parametrize(
    ("spo2", "points"),
    [
        (75, 3),
        (83, 3),
        (84, 2),
        (85, 2),
        (86, 1),
        (87, 1),
        (88, 0),
        (92, 0),
        (93, 1),
        (94, 1),
        (95, 2),
        (96, 2),
        (97, 3),
        (100, 3),
    ],
)
def test_spo2_scale2_bands_on_oxygen(spo2, points):
    # On oxygen, scale 2 penalises saturations above the 88-92 % target.
    out = calc(spo2=spo2, spo2_scale=2, on_oxygen=True).output
    assert out["components"]["spo2"] == points
    assert out["components"]["air_or_oxygen"] == 2


def test_scale2_differs_from_scale1_only_where_expected():
    # 90 % on air: scale 1 -> 3 (red), scale 2 -> 0 (within target).
    assert calc(spo2=90, spo2_scale=1).output["components"]["spo2"] == 3
    assert calc(spo2=90, spo2_scale=2).output["components"]["spo2"] == 0
    # 98 % on oxygen: scale 1 -> 0, scale 2 -> 3 (over-oxygenation in hypercapnic failure).
    assert calc(spo2=98, spo2_scale=1, on_oxygen=True).output["components"]["spo2"] == 0
    s2 = calc(spo2=98, spo2_scale=2, on_oxygen=True).output
    assert s2["components"]["spo2"] == 3
    assert s2["total"] == 5  # 3 (SpO2) + 2 (oxygen)
    assert s2["red_score"] is True


@pytest.mark.parametrize(("on_oxygen", "points"), [(False, 0), (True, 2)])
def test_air_or_oxygen(on_oxygen, points):
    out = calc(on_oxygen=on_oxygen).output
    assert out["components"]["air_or_oxygen"] == points
    assert out["total"] == points


def test_oxygen_alone_is_not_a_red_score():
    out = calc(on_oxygen=True).output
    assert out["red_score"] is False
    assert out["risk"] == "low"


@pytest.mark.parametrize(
    ("sbp", "points"),
    [(20, 3), (90, 3), (91, 2), (100, 2), (101, 1), (110, 1), (111, 0), (219, 0), (220, 3), (300, 3)],
)
def test_sys_bp_bands(sbp, points):
    assert calc(sys_bp=sbp).output["components"]["sys_bp"] == points


@pytest.mark.parametrize(
    ("hr", "points"),
    [
        (0, 3),
        (40, 3),
        (41, 1),
        (50, 1),
        (51, 0),
        (90, 0),
        (91, 1),
        (110, 1),
        (111, 2),
        (130, 2),
        (131, 3),
        (220, 3),
    ],
)
def test_heart_rate_bands(hr, points):
    assert calc(heart_rate=hr).output["components"]["heart_rate"] == points


@pytest.mark.parametrize(("level", "points"), [("A", 0), ("C", 3), ("V", 3), ("P", 3), ("U", 3)])
def test_consciousness_acvpu(level, points):
    out = calc(consciousness=level).output
    assert out["components"]["consciousness"] == points
    assert out["red_score"] is (points == 3)


@pytest.mark.parametrize(
    ("temp", "points"),
    [
        (30.0, 3),
        (35.0, 3),
        (35.1, 1),
        (36.0, 1),
        (36.1, 0),
        (38.0, 0),
        (38.1, 1),
        (39.0, 1),
        (39.1, 2),
        (42.0, 2),
    ],
)
def test_temperature_bands(temp, points):
    assert calc(temp_c=temp).output["components"]["temperature"] == points


@pytest.mark.parametrize(
    ("temp", "points"),
    [
        # Above normal: between 38.0 and 38.1 -> row 38.1-39.0; between 39.0 and 39.1 -> row >=39.1.
        (38.01, 1),
        (38.04, 1),
        (38.09, 1),
        (39.01, 2),
        (39.05, 2),
        # Below normal: between 36.0 and 36.1 -> row 35.1-36.0 (1); between 35.0 and 35.1 -> row <=35.0 (3).
        # Version 1.0.0 put these in the lower-risk row (36.05 -> 0, 35.05 -> 1), contradicting its own
        # "falls into the higher-risk row, never under-scores" rule.
        (36.09, 1),
        (36.05, 1),
        (36.01, 1),
        (35.09, 3),
        (35.05, 3),
        (35.01, 3),
    ],
)
def test_temperature_between_chart_rows_takes_higher_risk_row(temp, points):
    assert calc(temp_c=temp).output["components"]["temperature"] == points


def test_temperature_between_rows_below_normal_is_a_red_score():
    out = calc(temp_c=35.05).output
    assert (out["total"], out["risk"], out["red_score"]) == (3, "low-medium", True)


def test_integer_temperature_equals_float_temperature():
    a, b = calc(temp_c=37), calc(temp_c=37.0)
    assert a.output == b.output
    assert a.run_id == b.run_id
    assert isinstance(a.inputs["temp_c"], float)


# ---- red score and risk bands ------------------------------------------------------------------


@pytest.mark.parametrize(
    "overrides",
    [
        dict(resp_rate=25),
        dict(spo2=91),
        dict(sys_bp=90),
        dict(heart_rate=131),
        dict(consciousness="V"),
        dict(temp_c=35.0),
    ],
)
def test_any_single_3_is_red_score_low_medium(overrides):
    out = calc(**overrides).output
    assert out["total"] == 3
    assert out["red_score"] is True
    assert out["risk"] == "low-medium"


@pytest.mark.parametrize(
    ("overrides", "total", "risk"),
    [
        (dict(), 0, "low"),
        (dict(heart_rate=95), 1, "low"),
        (dict(heart_rate=95, temp_c=38.5), 2, "low"),
        (dict(heart_rate=95, temp_c=38.5, sys_bp=105), 3, "low"),
        (dict(resp_rate=22, heart_rate=115), 4, "low"),
        (dict(resp_rate=22, heart_rate=115, temp_c=38.5), 5, "medium"),
        (dict(resp_rate=22, heart_rate=115, on_oxygen=True), 6, "medium"),
        (dict(resp_rate=22, heart_rate=115, on_oxygen=True, temp_c=38.5), 7, "high"),
        (dict(resp_rate=22, heart_rate=115, on_oxygen=True, temp_c=39.5, sys_bp=95), 10, "high"),
    ],
)
def test_risk_bands_without_red_score(overrides, total, risk):
    out = calc(**overrides).output
    assert out["red_score"] is False
    assert out["total"] == total
    assert out["risk"] == risk


def test_red_score_does_not_lower_medium_or_high():
    medium = calc(consciousness="C", heart_rate=115).output  # 3 + 2
    assert (medium["total"], medium["risk"], medium["red_score"]) == (5, "medium", True)
    high = calc(consciousness="C", heart_rate=115, temp_c=39.5).output  # 3 + 2 + 2
    assert (high["total"], high["risk"], high["red_score"]) == (7, "high", True)


def test_red_score_with_total_four_is_low_medium():
    out = calc(consciousness="U", heart_rate=95).output
    assert (out["total"], out["risk"], out["red_score"]) == (4, "low-medium", True)


def test_maximum_score():
    out = calc(
        resp_rate=5, spo2=80, on_oxygen=True, sys_bp=80, heart_rate=30, consciousness="U", temp_c=34.0
    ).output
    assert out["total"] == 20  # 3+3+2+3+3+3+3
    assert out["risk"] == "high"


# ---- input validation --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        (dict(resp_rate=-1), "resp_rate"),
        (dict(resp_rate=81), "resp_rate"),
        (dict(resp_rate=20.5), "whole number"),
        (dict(resp_rate="20"), "resp_rate"),
        (dict(resp_rate=True), "resp_rate"),
        (dict(spo2=101), "spo2"),
        (dict(spo2=-1), "spo2"),
        (dict(spo2_scale=3), "spo2_scale"),
        (dict(spo2_scale=True), "spo2_scale"),
        (dict(on_oxygen=1), "on_oxygen"),
        (dict(on_oxygen="no"), "on_oxygen"),
        (dict(sys_bp=19), "sys_bp"),
        (dict(sys_bp=301), "sys_bp"),
        (dict(heart_rate=301), "heart_rate"),
        (dict(consciousness="X"), "consciousness"),
        (dict(consciousness="a"), "consciousness"),
        (dict(temp_c=24.9), "temp_c"),
        (dict(temp_c=45.1), "temp_c"),
        (dict(temp_c=float("nan")), "temp_c"),
        (dict(temp_c=None), "temp_c"),
    ],
)
def test_invalid_inputs_raise_value_error(overrides, message):
    with pytest.raises(ValueError, match=message):
        calc(**overrides)


def test_integral_float_observations_are_accepted_and_normalised():
    run = calc(resp_rate=16.0, spo2=97.0, sys_bp=120.0, heart_rate=70.0, spo2_scale=1.0)
    assert run.run_id == calc().run_id
    for key in ("resp_rate", "spo2", "sys_bp", "heart_rate", "spo2_scale"):
        assert type(run.inputs[key]) is int


def test_missing_required_argument_is_type_error():
    with pytest.raises(TypeError):  # on_oxygen has no default: the caller must say air or oxygen
        news2(resp_rate=16, spo2=97, sys_bp=120, heart_rate=70, consciousness="A", temp_c=37.0)


def test_arguments_are_keyword_only():
    with pytest.raises(TypeError):
        news2(16, 97, 1, False, 120, 70, "A", 37.0)  # type: ignore[misc]


# ---- RCP 2017 report: chart values cross-checked cell by cell -----------------------------------
# Chart 1 (NEWS2 final report, p.28), column by column. Each row is (parameter, value, score).

CHART_1_EDGES = [
    ("resp_rate", 8, 3),
    ("resp_rate", 9, 1),
    ("resp_rate", 11, 1),
    ("resp_rate", 12, 0),
    ("resp_rate", 20, 0),
    ("resp_rate", 21, 2),
    ("resp_rate", 24, 2),
    ("resp_rate", 25, 3),
    ("sys_bp", 90, 3),
    ("sys_bp", 91, 2),
    ("sys_bp", 100, 2),
    ("sys_bp", 101, 1),
    ("sys_bp", 110, 1),
    ("sys_bp", 111, 0),
    ("sys_bp", 219, 0),
    ("sys_bp", 220, 3),
    ("heart_rate", 40, 3),
    ("heart_rate", 41, 1),
    ("heart_rate", 50, 1),
    ("heart_rate", 51, 0),
    ("heart_rate", 90, 0),
    ("heart_rate", 91, 1),
    ("heart_rate", 110, 1),
    ("heart_rate", 111, 2),
    ("heart_rate", 130, 2),
    ("heart_rate", 131, 3),
]


@pytest.mark.parametrize(("param", "value", "points"), CHART_1_EDGES)
def test_chart_1_edges_and_total(param, value, points):
    out = calc(**{param: value}).output
    assert out["components"][param] == points
    assert out["total"] == points  # every other parameter is normal
    assert out["red_score"] is (points == 3)


# ---- scoring_integer: fractional readings go to the higher-risk neighbouring row ----------------


@pytest.mark.parametrize(
    ("param", "value", "expected"),
    [
        ("resp_rate", 8.5, 8),
        ("resp_rate", 11.5, 11),
        ("resp_rate", 15.5, 15),
        ("resp_rate", 16.5, 17),
        ("resp_rate", 20.5, 21),
        ("resp_rate", 24.5, 25),
        ("resp_rate", 18.0, 18),
        ("resp_rate", 18, 18),
        ("heart_rate", 40.5, 40),
        ("heart_rate", 50.5, 50),
        ("heart_rate", 90.5, 91),
        ("heart_rate", 130.5, 131),
        ("sys_bp", 90.5, 90),
        ("sys_bp", 100.5, 100),
        ("sys_bp", 110.5, 110),
        ("sys_bp", 219.5, 220),
        ("spo2", 91.5, 91),
        ("spo2", 95.5, 95),
        ("spo2", 99.9, 99),
    ],
)
def test_scoring_integer_picks_higher_risk_neighbour(param, value, expected):
    assert scoring_integer(param, value) == expected


@pytest.mark.parametrize(
    ("value", "on_oxygen", "expected"),
    [(87.5, False, 87), (92.5, False, 92), (87.5, True, 87), (92.5, True, 93), (96.5, True, 97)],
)
def test_scoring_integer_spo2_scale_2(value, on_oxygen, expected):
    assert scoring_integer("spo2", value, spo2_scale=2, on_oxygen=on_oxygen) == expected


def test_scoring_integer_never_scores_lower_than_either_neighbour():
    import math

    bands = {"resp_rate": (1, 79), "heart_rate": (1, 299), "sys_bp": (21, 299), "spo2": (1, 99)}
    for param, (lo, hi) in bands.items():
        for whole in range(lo, hi):
            value = whole + 0.5
            chosen = calc(**{param: scoring_integer(param, value)}).output["components"][param]
            floor_pts = calc(**{param: math.floor(value)}).output["components"][param]
            ceil_pts = calc(**{param: math.ceil(value)}).output["components"][param]
            assert chosen == max(floor_pts, ceil_pts), (param, value)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), "20", None, True])
def test_scoring_integer_rejects_non_numbers(value):
    with pytest.raises(ValueError):
        scoring_integer("resp_rate", value)


def test_scoring_integer_rejects_unknown_parameter():
    with pytest.raises(ValueError, match="temp_c"):
        scoring_integer("temp_c", 37.5)


def test_version_is_1_1_0():
    assert calc().version == "1.1.0"
