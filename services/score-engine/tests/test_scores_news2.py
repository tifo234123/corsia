"""NEWS2 (RCP 2017): every band edge of every parameter, SpO2 scale 2, red score, risk bands."""

from __future__ import annotations

import pytest
from corsia_scores import news2

# A fully normal set of observations: every component scores 0.
NORMAL = dict(
    resp_rate=16, spo2=97, spo2_scale=1, on_oxygen=False, sys_bp=120, heart_rate=70,
    consciousness="A", temp_c=37.0,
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
        "resp_rate", "spo2", "air_or_oxygen", "sys_bp", "heart_rate", "consciousness", "temperature",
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
    [(75, 3), (83, 3), (84, 2), (85, 2), (86, 1), (87, 1), (88, 0), (92, 0),
     (93, 0), (94, 0), (96, 0), (97, 0), (100, 0)],
)
def test_spo2_scale2_bands_on_air(spo2, points):
    # On air, scale 2 scores >= 93 as 0 (the "88-92, >=93 on air" column).
    out = calc(spo2=spo2, spo2_scale=2, on_oxygen=False).output
    assert out["components"]["spo2"] == points
    assert out["components"]["air_or_oxygen"] == 0


@pytest.mark.parametrize(
    ("spo2", "points"),
    [(75, 3), (83, 3), (84, 2), (85, 2), (86, 1), (87, 1), (88, 0), (92, 0),
     (93, 1), (94, 1), (95, 2), (96, 2), (97, 3), (100, 3)],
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
    [(0, 3), (40, 3), (41, 1), (50, 1), (51, 0), (90, 0), (91, 1), (110, 1), (111, 2), (130, 2),
     (131, 3), (220, 3)],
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
    [(30.0, 3), (35.0, 3), (35.1, 1), (36.0, 1), (36.1, 0), (38.0, 0), (38.1, 1), (39.0, 1),
     (39.1, 2), (42.0, 2)],
)
def test_temperature_bands(temp, points):
    assert calc(temp_c=temp).output["components"]["temperature"] == points


def test_temperature_between_chart_rows_takes_higher_risk_row():
    assert calc(temp_c=38.04).output["components"]["temperature"] == 1
    assert calc(temp_c=35.05).output["components"]["temperature"] == 1
    assert calc(temp_c=35.0).output["components"]["temperature"] == 3


def test_integer_temperature_equals_float_temperature():
    a, b = calc(temp_c=37), calc(temp_c=37.0)
    assert a.output == b.output
    assert a.run_id == b.run_id
    assert isinstance(a.inputs["temp_c"], float)


# ---- red score and risk bands ------------------------------------------------------------------

@pytest.mark.parametrize(
    "overrides",
    [dict(resp_rate=25), dict(spo2=91), dict(sys_bp=90), dict(heart_rate=131), dict(consciousness="V"),
     dict(temp_c=35.0)],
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
    out = calc(resp_rate=5, spo2=80, on_oxygen=True, sys_bp=80, heart_rate=30, consciousness="U",
               temp_c=34.0).output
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
