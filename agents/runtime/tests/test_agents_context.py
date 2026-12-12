from __future__ import annotations

import re

import pytest
from corsia_agents.context import ContextLine, ContextPack, build_context_pack


def test_pack_for_rossi_has_sections_and_refs(gateway):
    gw = gateway(pinned_patient="rossi-maria")
    pack = build_context_pack(gw, "rossi-maria", "copilot")
    sections = {ln.section for ln in pack.lines}
    assert {"HEADER", "PROBLEMS", "MEDS", "VITALS", "LABS"} <= sections
    text = pack.render()
    assert (
        text.index("## HEADER") < text.index("## PROBLEMS") < text.index("## VITALS") < text.index("## LABS")
    )
    assert "Maria Rossi" in text and "Bed 7" in text and "Penicillin" in text
    # every non-gap line ends with at least one ⟦ref⟧ tag
    section = ""
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:]
        elif section != "GAPS":
            assert re.search(r"⟦[^⟧]+⟧$", line), line
    assert all(ln.refs for ln in pack.lines if ln.section != "GAPS")
    assert "⟦Observation/rossi-maria-creat-20261211-0730/_history/1⟧" in text


def test_pack_computes_news2_through_calc(gateway):
    gw = gateway(pinned_patient="rossi-maria")
    pack = build_context_pack(gw, "rossi-maria", "copilot")
    news2 = [ln for ln in pack.lines if ln.text.startswith("NEWS2")]
    assert len(news2) == 1
    assert news2[0].text.startswith("NEWS2 11 (high risk")
    assert news2[0].refs[0].ref.startswith("calc:news2:")
    assert gw.calc_run(news2[0].refs[0].ref).output["total"] == 11


def test_pack_lists_gaps(gateway):
    gw = gateway(pinned_patient="conti-anna")
    pack = build_context_pack(gw, "conti-anna", "copilot")
    gaps = [ln.text for ln in pack.lines if ln.section == "GAPS"]
    assert any("allergy" in g.lower() for g in gaps)
    assert any("laboratory" in g.lower() for g in gaps)
    assert all(not ln.refs for ln in pack.lines if ln.section == "GAPS")


def test_pack_goes_through_policy(gateway, director):
    with pytest.raises(PermissionError):
        build_context_pack(gateway(director), "rossi-maria", "copilot")


def test_render_format():
    from corsia_schemas import SourceKind, SourceRef

    pack = ContextPack(
        patient_key="p",
        intent="i",
        lines=[
            ContextLine(
                section="LABS",
                text="K 5.6 mmol/L",
                refs=[SourceRef(kind=SourceKind.FHIR, ref="Observation/k/_history/1")],
            ),
            ContextLine(
                section="HEADER",
                text="Test Patient",
                refs=[SourceRef(kind=SourceKind.FHIR, ref="Patient/p/_history/1")],
            ),
            ContextLine(section="GAPS", text="No allergy record"),
        ],
    )
    assert pack.render() == (
        "## HEADER\n- Test Patient ⟦Patient/p/_history/1⟧\n"
        "## LABS\n- K 5.6 mmol/L ⟦Observation/k/_history/1⟧\n"
        "## GAPS\n- No allergy record"
    )
    assert pack.refs() == {"Observation/k/_history/1", "Patient/p/_history/1"}
