from __future__ import annotations

import json

from corsia_agents.audit import GENESIS_HASH, AuditLog


def _fill(log: AuditLog) -> None:
    log.append(actor="user:dr.ferri", action="read", patient_key="rossi-maria", detail={"fields": ["vitals"]})
    log.append(
        actor="agent:copilot@1.0.0 for user:dr.ferri",
        action="tool.fhir_search",
        patient_key="rossi-maria",
        detail={"count": 3, "when": "x"},
    )
    log.append(actor="user:rn.esposito", action="read", patient_key="conti-anna")


def test_chain_links_and_verifies():
    log = AuditLog()
    _fill(log)
    events = log.events()
    assert [e.seq for e in events] == [1, 2, 3]
    assert events[0].prev_hash == GENESIS_HASH
    assert events[1].prev_hash == events[0].hash
    assert log.verify()


def test_events_filter_by_patient_and_are_copies():
    log = AuditLog()
    _fill(log)
    assert [e.seq for e in log.events(patient_key="rossi-maria")] == [1, 2]
    copy = log.events()[0]
    copy.detail["fields"] = ["everything"]
    assert log.verify()  # mutating a returned copy does not touch the log


def test_detects_in_memory_tampering():
    log = AuditLog()
    _fill(log)
    log._events[1].detail["count"] = 99  # an insider edits a stored record
    assert not log.verify()


def test_detects_removed_record():
    log = AuditLog()
    _fill(log)
    del log._events[1]
    assert not log.verify()


def test_jsonl_file_round_trip_and_continues_chain(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path)
    _fill(log)
    assert log.verify()
    reopened = AuditLog(path)
    assert reopened.verify()
    reopened.append(actor="user:dr.ferri", action="approve", patient_key="rossi-maria")
    assert reopened.verify()
    assert len(path.read_text(encoding="utf-8").splitlines()) == 4


def test_detects_tampering_in_file(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path)
    _fill(log)
    lines = path.read_text(encoding="utf-8").splitlines()
    record = json.loads(lines[0])
    record["actor"] = "user:someone-else"
    lines[0] = json.dumps(record)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert not log.verify()
    assert not AuditLog(path).verify()


def test_detects_truncated_file(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path)
    _fill(log)
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
    assert not log.verify()


def test_detail_is_normalised_to_json():
    from datetime import datetime

    log = AuditLog()
    event = log.append(actor="a", action="b", detail={"at": datetime(2026, 12, 11), "n": (1, 2)})
    assert event.detail == {"at": "2026-12-11 00:00:00", "n": [1, 2]}
    assert log.verify()
