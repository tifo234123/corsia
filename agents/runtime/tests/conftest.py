from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import pytest
from corsia_agents.audit import AuditLog
from corsia_agents.store import InMemoryFhirStore
from corsia_agents.tools import ToolGateway
from corsia_schemas import AgentTask, Principal, Role

FIXTURES = Path(__file__).parent / "fixtures"
CLINICAL_NOW = datetime.fromisoformat("2026-12-11T09:00:00+01:00")
WARD = "IM2"
OWN_TEAM = frozenset({"rossi-maria", "conti-anna", "edge-patient"})


@pytest.fixture
def store() -> InMemoryFhirStore:
    return InMemoryFhirStore.from_bundles([FIXTURES / "ward_min.json"])


@pytest.fixture
def audit() -> AuditLog:
    return AuditLog()


@pytest.fixture
def doctor() -> Principal:
    return Principal(
        user_id="dr.ferri",
        display_name="Dr. L. Ferri",
        role=Role.DOCTOR,
        ward=WARD,
        care_team_patients=OWN_TEAM,
    )


@pytest.fixture
def nurse() -> Principal:
    return Principal(
        user_id="rn.esposito",
        display_name="RN G. Esposito",
        role=Role.NURSE,
        ward=WARD,
        care_team_patients=OWN_TEAM,
    )


@pytest.fixture
def pharmacist() -> Principal:
    return Principal(user_id="pharm.colombo", display_name="Dr. S. Colombo", role=Role.PHARMACIST, ward=WARD)


@pytest.fixture
def director() -> Principal:
    return Principal(user_id="dir.vitale", display_name="Dr. P. Vitale", role=Role.DIRECTOR, ward=WARD)


@pytest.fixture
def other_doctor() -> Principal:
    """A doctor of the other team on the same ward (treats Bianchi, not Rossi)."""
    return Principal(
        user_id="dr.marino",
        display_name="Dr. A. Marino",
        role=Role.DOCTOR,
        ward=WARD,
        care_team_patients=frozenset({"bianchi-giorgio"}),
    )


@pytest.fixture
def gateway(store, doctor, audit) -> Callable[..., ToolGateway]:
    def make(principal: Principal | None = None, agent: str = "test@0", **kwargs) -> ToolGateway:
        return ToolGateway(store, principal or doctor, audit, agent, **kwargs)

    return make


@pytest.fixture
def task() -> Callable[..., AgentTask]:
    def make(
        agent: str, principal: Principal, patient_key: str | None = "rossi-maria", **inputs
    ) -> AgentTask:
        return AgentTask(
            agent=agent,
            intent=agent,
            patient_key=patient_key,
            principal=principal,
            inputs=inputs,
            as_of=CLINICAL_NOW,  # the fixtures' "now": vitals at 08:00 are current
        )

    return make


def _obs(
    pid: str, slug: str, when: str, code: str, value=None, unit: str | None = None, coded: str | None = None
) -> dict:
    res = {
        "resourceType": "Observation",
        "id": f"{pid}-{slug}",
        "status": "final",
        "code": {"coding": [{"system": "http://loinc.org", "code": code}]},
        "subject": {"reference": f"Patient/{pid}"},
        "effectiveDateTime": when,
    }
    if coded is not None:
        res["valueCodeableConcept"] = {"coding": [{"code": coded}], "text": coded}
    else:
        res["valueQuantity"] = {"value": value, "unit": unit}
    return res


@pytest.fixture
def add_vitals(store) -> Callable[..., str]:
    """Add a patient with one set of vitals; returns the patient key."""

    def add(
        pid: str = "edge-patient",
        *,
        rr=16,
        spo2=97,
        o2=0,
        sbp=128,
        hr=78,
        acvpu="A",
        temp=37.0,
        when: str = "2026-12-11T08:00:00+01:00",
        spo2_scale: int | None = None,
    ) -> str:
        store.put(
            {
                "resourceType": "Patient",
                "id": pid,
                "gender": "female",
                "birthDate": "1970-01-01",
                "name": [{"family": "Edge", "given": ["Test"]}],
            }
        )
        spo2_res = _obs(pid, "spo2", when, "59408-5", spo2, "%")
        if spo2_scale:
            spo2_res["extension"] = [
                {
                    "url": "https://corsia.example/fhir/StructureDefinition/news2-spo2-scale",
                    "valueInteger": spo2_scale,
                }
            ]
        for res in (
            _obs(pid, "rr", when, "9279-1", rr, "/min"),
            spo2_res,
            _obs(pid, "o2", when, "3151-8", o2, "L/min"),
            _obs(pid, "sbp", when, "8480-6", sbp, "mm[Hg]"),
            _obs(pid, "hr", when, "8867-4", hr, "/min"),
            _obs(pid, "acvpu", when, "67775-7", coded=acvpu),
            _obs(pid, "temp", when, "8310-5", temp, "Cel"),
        ):
            store.put(res)
        return pid

    return add
