"""The synthetic bundles: shape, invariants, and that every reference resolves once loaded in the store."""

from __future__ import annotations

import json

from bff_testkit import BUNDLES, ROSSI, raw_resources
from corsia_agents.store import InMemoryFhirStore, version_ref

NO_SUBJECT = {"Patient", "Location", "Organization", "Practitioner"}


def _refs(node):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "reference" and isinstance(v, str):
                yield v
            else:
                yield from _refs(v)
    elif isinstance(node, list):
        for v in node:
            yield from _refs(v)


def test_bundles_are_collections_with_expected_files():
    names = {p.name for p in BUNDLES}
    assert {
        "rossi-maria.json",
        "bianchi-giorgio.json",
        "ricci-paolo.json",
        "conti-anna.json",
        "greco-sara.json",
        "ward-im2.json",
    } <= names
    for path in BUNDLES:
        b = json.loads(path.read_text(encoding="utf-8"))
        assert b["resourceType"] == "Bundle" and b["type"] == "collection"


def test_every_resource_has_id_version_subject_and_synthetic_tag():
    seen = set()
    for r in raw_resources():
        key = f"{r['resourceType']}/{r['id']}"
        assert key not in seen, f"duplicate {key}"
        seen.add(key)
        assert r["meta"]["versionId"]
        assert any(t["code"] == "synthetic" for t in r["meta"]["tag"])
        if r["resourceType"] not in NO_SUBJECT:
            link = r.get("subject") or r.get("patient")
            assert link and link["reference"].startswith("Patient/"), key


def test_all_references_resolve_in_store():
    store = InMemoryFhirStore.from_bundles(BUNDLES)
    resources = raw_resources()
    assert len(store) == len(resources)
    for r in resources:
        assert store.get(version_ref(r)) is not None
        for ref in _refs(r):
            assert store.get(ref) is not None, f"{r['resourceType']}/{r['id']} -> {ref} does not resolve"


def test_rossi_story_values():
    store = InMemoryFhirStore.from_bundles(BUNDLES)
    creat = [o["valueQuantity"]["value"] for o in store.search("Observation", patient=ROSSI, code="2160-0")]
    assert creat == [2.4, 1.6, 1.1, 1.0]  # newest first
    lact = [o["valueQuantity"]["value"] for o in store.search("Observation", patient=ROSSI, code="2524-7")]
    assert lact == [2.3, 4.1, 1.4]
    crp = [o["valueQuantity"]["value"] for o in store.search("Observation", patient=ROSSI, code="1988-5")]
    assert crp == [186, 88, 24]
    assert store.search("Observation", patient=ROSSI, code="2823-3")[0]["valueQuantity"]["value"] == 4.9
    assert len(store.search("Observation", patient=ROSSI, code="9279-1")) == 24  # hourly resp rate
    allergy = store.search("AllergyIntolerance", patient=ROSSI)[0]
    assert allergy["code"]["coding"][0]["display"] == "Penicillin"
    meds = {
        m["medicationCodeableConcept"]["coding"][0]["code"]: m["status"]
        for m in store.search("MedicationRequest", patient=ROSSI)
    }
    assert meds["J01DH02"] == "active" and meds["C09AA05"] == "on-hold"
    cultures = store.search("Observation", patient=ROSSI, code="600-7")
    assert len(cultures) == 2 and all(c["effectiveDateTime"] < "2026-12-11T04:10" for c in cultures)
