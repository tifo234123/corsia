"""Copilot through the orchestrator: result + verdict, citations resolve to stored resources."""

from __future__ import annotations

from bff_testkit import BIANCHI, COLOMBO, ESPOSITO, FERRI, ROSSI, VITALE, h


def _ask(client, user, patient, question):
    return client.post(f"/api/patients/{patient}/copilot", json={"question": question}, headers=h(user))


def test_copilot_returns_result_and_verdict_with_resolvable_citations(client, state):
    r = _ask(client, ESPOSITO, ROSSI, "What was her potassium this morning?")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["result"]["agent"] == "copilot"
    assert body["verdict"]["verdict"] in ("pass", "partial", "fail")
    claims = body["result"]["claims"]
    if body["verdict"]["verdict"] != "fail":
        assert claims, "a verified answer should carry claims"
    fhir_refs = [c["ref"] for claim in claims for c in claim["citations"] if c["kind"] == "fhir"]
    for ref in fhir_refs:
        res = state.store.get(ref)
        assert res is not None, ref
        owner = (res.get("subject") or res.get("patient") or {}).get("reference")
        assert owner == f"Patient/{ROSSI}" or (res["resourceType"] == "Patient" and res["id"] == ROSSI)
        assert body["sources"][ref]["resolved"] is True
    for claim in claims:
        if claim["kind"] in ("fact", "calculation"):
            assert claim["citations"]
    # struck claims never come back as shown claims
    shown = {c["text"] for c in claims}
    assert not shown & {c["text"] for c in body["struck_claims"]}


def test_copilot_answer_is_audited(client, state):
    before = len(state.audit.events(patient_key=ROSSI))
    _ask(client, FERRI, ROSSI, "What is her creatinine?")
    assert len(state.audit.events(patient_key=ROSSI)) > before
    assert state.audit.verify()


def test_copilot_on_other_team_patient_is_allowed_read(client):
    assert _ask(client, FERRI, BIANCHI, "What is his potassium?").status_code == 200
    assert _ask(client, COLOMBO, ROSSI, "Which antibiotic is she on?").status_code == 200


def test_copilot_denied_for_director_and_validates_input(client):
    assert _ask(client, VITALE, ROSSI, "potassium?").status_code == 403
    assert (
        client.post(f"/api/patients/{ROSSI}/copilot", json={"question": ""}, headers=h(FERRI)).status_code
        == 422
    )
