"""Authentication and the visibility rules per role (corsia_agents.policy on every endpoint)."""

from __future__ import annotations

import pytest
from bff_testkit import BIANCHI, COLOMBO, ESPOSITO, FERRI, RICCI, ROSSI, VITALE, h

PATIENT_ENDPOINTS = [
    ("GET", "/api/patients", None),
    ("GET", f"/api/patients/{ROSSI}", None),
    ("GET", f"/api/patients/{ROSSI}/observations", None),
    ("GET", f"/api/patients/{ROSSI}/scores/news2", None),
    ("POST", f"/api/patients/{ROSSI}/copilot", {"question": "potassium?"}),
    ("POST", "/api/agents/sepsis_sentinel/run", {"patient_key": ROSSI}),
    ("GET", "/api/actions", None),
    ("GET", f"/api/audit?patient={ROSSI}", None),
]


def test_health_needs_no_auth(client):
    assert client.get("/healthz").json()["ok"] is True


@pytest.mark.parametrize(
    "method,url,body",
    PATIENT_ENDPOINTS + [("GET", "/api/me", None), ("GET", "/api/agents", None), ("GET", "/api/audit", None)],
)
def test_401_without_header(client, method, url, body):
    r = client.request(method, url, json=body)
    assert r.status_code == 401
    assert "WWW-Authenticate" in r.headers


def test_401_for_unknown_user(client):
    assert client.get("/api/me", headers=h("dr.nobody")).status_code == 401


def test_me_per_role(client):
    me = client.get("/api/me", headers=h(FERRI)).json()
    assert me["role"] == "doctor" and me["ward"] == "im2"
    assert set(me["care_team_patients"]) == {ROSSI, RICCI, "conti-anna", "greco-sara"}
    assert me["care_team_beds"] == [3, 4, 7, 15]
    assert client.get("/api/me", headers=h(COLOMBO)).json()["care_team_patients"] == []
    d = client.get("/api/me", headers=h(VITALE)).json()
    assert d["role"] == "director" and d["patient_level_access"] is False


def test_doctor_sees_ward_with_other_team_read_only(client):
    pts = {p["key"]: p for p in client.get("/api/patients", headers=h(FERRI)).json()["patients"]}
    assert set(pts) == {ROSSI, BIANCHI, RICCI, "conti-anna", "greco-sara"}
    assert pts[ROSSI]["access"]["read_only"] is False and pts[ROSSI]["bed"] == 7
    assert pts[BIANCHI]["access"]["read_only"] is True and pts[BIANCHI]["bed"] == 12
    assert pts[ROSSI]["news2"]["calc_ref"]["kind"] == "calc"


def test_other_team_patient_readable_but_cannot_draft(client, state):
    r = client.get(f"/api/patients/{BIANCHI}", headers=h(FERRI))
    assert r.status_code == 200
    body = r.json()
    assert body["access"] == {"can_read": True, "can_draft": False, "read_only": True, "in_care_team": False}
    assert (
        client.get(f"/api/patients/{BIANCHI}/observations?code=2823-3", headers=h(FERRI)).status_code == 200
    )
    # Copilot only reads, so it is allowed; running an agent drafts actions, so it is not.
    r = client.post("/api/agents/results_reader/run", json={"patient_key": BIANCHI}, headers=h(FERRI))
    assert r.status_code == 403
    denied = [e for e in state.audit.events(patient_key=BIANCHI) if e.action == "access.denied"]
    assert denied and denied[-1].actor == "user:dr.ferri"


def test_own_patient_detail(client):
    body = client.get(f"/api/patients/{ROSSI}", headers=h(ESPOSITO)).json()
    assert body["name"] == "Maria Rossi" and body["age"] == 74 and body["mrn"] == "448210"
    assert body["access"]["read_only"] is False
    assert [a["substance"] for a in body["allergies"]] == ["penicillin"]
    meds = {m["ref"].split("/")[1]: m["status"] for m in body["medications"]}
    assert meds["rossi-maria-medrx-ramipril"] == "on-hold"
    assert meds["rossi-maria-medrx-meropenem"] == "active"  # 500 mg every 12 h
    assert meds["rossi-maria-medrx-meropenem-first"] == "completed"  # 1 g first dose at 02:55
    assert {c["code"] for c in body["conditions"]} >= {"433144002", "38341003"}


@pytest.mark.parametrize("method,url,body", PATIENT_ENDPOINTS)
def test_director_gets_403_on_patient_endpoints(client, method, url, body):
    assert client.request(method, url, json=body, headers=h(VITALE)).status_code == 403


def test_director_can_use_non_patient_endpoints(client):
    assert client.get("/api/me", headers=h(VITALE)).status_code == 200
    assert client.get("/api/agents", headers=h(VITALE)).status_code == 200
    audit = client.get("/api/audit", headers=h(VITALE)).json()
    assert all(e["patient_key"] is None for e in audit["events"])


def test_pharmacist_reads_every_ward_patient_read_only(client):
    pts = client.get("/api/patients", headers=h(COLOMBO)).json()["patients"]
    assert len(pts) == 5 and all(p["access"]["read_only"] for p in pts)
    assert client.get(f"/api/patients/{ROSSI}/scores/news2", headers=h(COLOMBO)).status_code == 200
    r = client.post("/api/agents/sepsis_sentinel/run", json={"patient_key": ROSSI}, headers=h(COLOMBO))
    assert r.status_code == 403


def test_unknown_patient_and_agent(client):
    assert client.get("/api/patients/nobody-here", headers=h(FERRI)).status_code in (403, 404)
    r = client.post("/api/agents/not_an_agent/run", json={"patient_key": ROSSI}, headers=h(FERRI))
    assert r.status_code == 404


def test_observations_filter_and_refs(client):
    obs = client.get(f"/api/patients/{ROSSI}/observations?code=2160-0", headers=h(FERRI)).json()[
        "observations"
    ]
    assert [o["value"] for o in obs] == [2.4, 2.2, 1.6, 1.1, 1.0]
    assert obs[0]["ref"].startswith("Observation/") and "/_history/" in obs[0]["ref"]
    assert obs[0]["unit"] == "mg/dL" and obs[0]["interpretation"] == "H"
