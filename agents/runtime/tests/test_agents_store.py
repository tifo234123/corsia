from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest
from corsia_agents.store import FhirStore, InMemoryFhirStore, version_ref

FIXTURES = Path(__file__).parent / "fixtures"


def test_loads_collection_bundle(store):
    assert isinstance(store, FhirStore)
    patient = store.get("Patient/rossi-maria")
    assert patient["name"][0]["family"] == "Rossi"
    assert patient["meta"]["versionId"] == "1"


def test_rejects_non_collection_bundle(tmp_path):
    path = tmp_path / "b.json"
    path.write_text(json.dumps({"resourceType": "Bundle", "type": "transaction", "entry": []}))
    with pytest.raises(ValueError, match="collection"):
        InMemoryFhirStore.from_bundles([path])


def test_put_bumps_version_and_keeps_history(store):
    original = store.get("Observation/rossi-maria-k-20261211-0730")
    assert version_ref(original) == "Observation/rossi-maria-k-20261211-0730/_history/1"
    corrected = dict(original, valueQuantity={"value": 5.0, "unit": "mmol/L"})
    saved = store.put(corrected)
    assert saved["meta"]["versionId"] == "2"
    assert store.get("Observation/rossi-maria-k-20261211-0730")["valueQuantity"]["value"] == 5.0
    old = store.get("Observation/rossi-maria-k-20261211-0730/_history/1")
    assert old["valueQuantity"]["value"] == 4.9
    assert [h["meta"]["versionId"] for h in store.history("Observation/rossi-maria-k-20261211-0730")] == [
        "1",
        "2",
    ]
    assert store.get("Observation/rossi-maria-k-20261211-0730/_history/9") is None


def test_put_assigns_id_and_version_one():
    store = InMemoryFhirStore()
    saved = store.put({"resourceType": "Task", "status": "draft"})
    assert saved["id"] and saved["meta"]["versionId"] == "1"


def test_returned_resources_are_copies(store):
    store.get("Patient/rossi-maria")["gender"] = "male"
    assert store.get("Patient/rossi-maria")["gender"] == "female"


def test_search_filters_and_orders_newest_first(store):
    creat = store.search("Observation", patient="rossi-maria", code="2160-0")
    assert [o["valueQuantity"]["value"] for o in creat] == [2.4, 1.6, 1.0]
    assert store.search("Observation", patient="Patient/rossi-maria", code="2160-0") == creat
    since = datetime.fromisoformat("2026-12-10T00:00:00+01:00")
    assert [
        o["valueQuantity"]["value"]
        for o in store.search("Observation", patient="rossi-maria", code="2160-0", since=since)
    ] == [2.4, 1.6]
    assert store.search("Observation", patient="nobody") == []
    assert all(
        o["subject"]["reference"] == "Patient/bianchi-giorgio"
        for o in store.search("Observation", patient="bianchi-giorgio")
    )


def test_search_matches_component_codes():
    store = InMemoryFhirStore(
        [
            {
                "resourceType": "Observation",
                "id": "bp",
                "subject": {"reference": "Patient/p"},
                "code": {"coding": [{"code": "85354-9"}]},
                "effectiveDateTime": "2026-12-11T08:00:00Z",
                "component": [{"code": {"coding": [{"code": "8480-6"}]}, "valueQuantity": {"value": 100}}],
            }
        ]
    )
    assert len(store.search("Observation", patient="p", code="8480-6")) == 1


def test_bundle_fixture_is_a_collection():
    data = json.loads((FIXTURES / "ward_min.json").read_text(encoding="utf-8"))
    assert data["type"] == "collection"
