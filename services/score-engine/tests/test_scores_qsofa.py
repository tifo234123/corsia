"""qSOFA (Sepsis-3): RR >= 22, SBP <= 100, altered mentation; positive at >= 2."""

from __future__ import annotations

import itertools

import pytest
from corsia_scores import qsofa


@pytest.mark.parametrize(("rr", "point"), [(21, 0), (22, 1), (40, 1)])
def test_resp_rate_threshold(rr, point):
    assert qsofa(resp_rate=rr, sys_bp=120, altered_mentation=False).output["score"] == point


@pytest.mark.parametrize(("sbp", "point"), [(101, 0), (100, 1), (70, 1)])
def test_sys_bp_threshold(sbp, point):
    assert qsofa(resp_rate=16, sys_bp=sbp, altered_mentation=False).output["score"] == point


def test_altered_mentation():
    assert qsofa(resp_rate=16, sys_bp=120, altered_mentation=True).output["score"] == 1


@pytest.mark.parametrize(("rr_hit", "sbp_hit", "mentation"), list(itertools.product([False, True], repeat=3)))
def test_all_combinations(rr_hit, sbp_hit, mentation):
    out = qsofa(
        resp_rate=24 if rr_hit else 18, sys_bp=95 if sbp_hit else 125, altered_mentation=mentation
    ).output
    expected = rr_hit + sbp_hit + mentation
    assert out == {"score": expected, "positive": expected >= 2}


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        (dict(resp_rate=-1, sys_bp=120, altered_mentation=False), "resp_rate"),
        (dict(resp_rate=16, sys_bp=400, altered_mentation=False), "sys_bp"),
        (dict(resp_rate=16, sys_bp=120, altered_mentation=1), "altered_mentation"),
        (dict(resp_rate=16.5, sys_bp=120, altered_mentation=False), "resp_rate"),
    ],
)
def test_invalid_inputs(kwargs, message):
    with pytest.raises(ValueError, match=message):
        qsofa(**kwargs)


# ---- Sepsis-3 (Singer et al., JAMA 2016, Box 4): RR >= 22/min, altered mentation, SBP <= 100 mmHg ---


@pytest.mark.parametrize(
    ("rr", "sbp", "mentation", "score", "positive"),
    [
        (22, 100, False, 2, True),  # both thresholds exactly: positive
        (21, 101, True, 1, False),  # one step inside each threshold: only mentation
        (22, 101, True, 2, True),
        (21, 100, True, 2, True),
        (21, 101, False, 0, False),
        (22, 100, True, 3, True),
    ],
)
def test_threshold_edges_and_positivity(rr, sbp, mentation, score, positive):
    out = qsofa(resp_rate=rr, sys_bp=sbp, altered_mentation=mentation).output
    assert out == {"score": score, "positive": positive}
