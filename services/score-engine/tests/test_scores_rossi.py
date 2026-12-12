"""Sample patient from the UI mock-up (synthetic): Maria Rossi, Bed 7.

The mock-up shows NEWS2 "peak 13, now 6". Scored strictly from the RCP 2017 chart, the vitals it
lists give 14 at 02:00 and 5 at 08:00, so these tests assert the chart values, not the mock-up's.

02:00  RR 26 -> 3 | SpO2 91 % scale 1 -> 3 | air -> 0 | SBP 98 -> 2 | HR 118 -> 2 |
       new confusion (C) -> 3 | 38.9 °C -> 1                                     = 14, high, red score
08:00  RR 21 -> 2 | SpO2 94 % scale 1 -> 1 | air -> 0 | SBP 112 -> 0 | HR 104 -> 1 |
       alert -> 0 | 38.1 °C -> 1                                                  = 5, medium
"""

from __future__ import annotations

from corsia_scores import news2, qsofa


def test_rossi_0200_news2():
    out = news2(resp_rate=26, spo2=91, spo2_scale=1, on_oxygen=False, sys_bp=98, heart_rate=118,
                consciousness="C", temp_c=38.9).output
    assert out["components"] == {
        "resp_rate": 3, "spo2": 3, "air_or_oxygen": 0, "sys_bp": 2, "heart_rate": 2, "consciousness": 3,
        "temperature": 1,
    }
    assert out["total"] == 14
    assert out["risk"] == "high"
    assert out["red_score"] is True


def test_rossi_0800_news2():
    out = news2(resp_rate=21, spo2=94, spo2_scale=1, on_oxygen=False, sys_bp=112, heart_rate=104,
                consciousness="A", temp_c=38.1).output
    assert out["components"] == {
        "resp_rate": 2, "spo2": 1, "air_or_oxygen": 0, "sys_bp": 0, "heart_rate": 1, "consciousness": 0,
        "temperature": 1,
    }
    assert out["total"] == 5
    assert out["risk"] == "medium"
    assert out["red_score"] is False


def test_rossi_qsofa():
    assert qsofa(resp_rate=26, sys_bp=98, altered_mentation=True).output == {"score": 3, "positive": True}
    assert qsofa(resp_rate=21, sys_bp=112, altered_mentation=False).output == {"score": 0, "positive": False}
