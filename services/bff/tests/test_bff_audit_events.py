"""Audit trail (hash chain, patient filter) and the SSE stream (filtered by policy)."""

from __future__ import annotations

import asyncio
import json

from bff_testkit import BIANCHI, ESPOSITO, FERRI, ROSSI, VITALE, h
from corsia_bff.events import EventBus


def _sse(text: str) -> list[dict]:
    events = []
    for block in text.split("\n\n"):
        fields = dict(
            line.split(": ", 1) for line in block.splitlines() if ": " in line and not line.startswith(":")
        )
        if "event" in fields:
            events.append(
                {"id": int(fields["id"]), "event": fields["event"], "data": json.loads(fields["data"])}
            )
    return events


def _stream(client, user, query):
    with client.stream("GET", f"/api/events?{query}", headers=h(user)) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        return _sse("".join(r.iter_text()))


def test_audit_chain_ok_and_patient_filter(client, state):
    client.get(f"/api/patients/{ROSSI}", headers=h(FERRI))
    client.get(f"/api/patients/{BIANCHI}", headers=h(FERRI))
    client.post("/api/agents/sepsis_sentinel/run", json={"patient_key": ROSSI}, headers=h(FERRI))
    body = client.get(f"/api/audit?patient={ROSSI}", headers=h(FERRI)).json()
    assert body["chain_ok"] is True
    assert body["events"] and all(e["patient_key"] == ROSSI for e in body["events"])
    actions = {e["action"] for e in body["events"]}
    assert "read.patient" in actions
    assert any(e["actor"].startswith("agent:sepsis_sentinel") for e in body["events"])
    # hash chain fields are there and linked
    evs = client.get("/api/audit?limit=5000", headers=h(FERRI)).json()["events"]
    for prev, cur in zip(evs, evs[1:], strict=False):
        if cur["seq"] == prev["seq"] + 1:
            assert cur["prev_hash"] == prev["hash"]


def test_audit_patient_filter_needs_read_access(client):
    assert client.get(f"/api/audit?patient={ROSSI}", headers=h(VITALE)).status_code == 403
    assert client.get(f"/api/audit?patient={BIANCHI}", headers=h(FERRI)).status_code == 200  # same ward


def test_audit_detects_tampering(client, audit_path):
    client.get(f"/api/patients/{ROSSI}", headers=h(FERRI))
    assert client.get("/api/audit", headers=h(FERRI)).json()["chain_ok"] is True
    lines = audit_path.read_text(encoding="utf-8").splitlines()
    lines[0] = lines[0].replace("dr.ferri", "dr.other")
    audit_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert client.get("/api/audit", headers=h(FERRI)).json()["chain_ok"] is False


def test_sse_emits_action_proposed(client):
    run = client.post("/api/agents/sepsis_sentinel/run", json={"patient_key": ROSSI}, headers=h(FERRI)).json()
    n = len(run["actions"])
    assert n >= 1
    events = _stream(client, ESPOSITO, f"since=0&max_events={n + 1}&idle_timeout=2")
    kinds = [e["event"] for e in events]
    assert kinds[0] == "agent.run" and kinds.count("action.proposed") == n
    proposed = [e["data"] for e in events if e["event"] == "action.proposed"]
    assert {p["action_id"] for p in proposed} == {a["action_id"] for a in run["actions"]}
    assert all(p["patient_key"] == ROSSI for p in proposed)


def test_sse_emits_action_decided(client):
    from bff_testkit import PINS

    run = client.post("/api/agents/sepsis_sentinel/run", json={"patient_key": ROSSI}, headers=h(FERRI)).json()
    action = run["actions"][0]
    r = client.post(
        f"/api/actions/{action['action_id']}/reject", json={"reason": "seen already"}, headers=h(FERRI)
    )
    assert r.status_code == 200
    events = _stream(client, FERRI, "since=0&idle_timeout=1")
    decided = [e for e in events if e["event"] == "action.decided"]
    assert (
        decided and decided[-1]["data"]["state"] == "rejected" and decided[-1]["data"]["decided_by"] == FERRI
    )
    assert PINS[FERRI] not in json.dumps(events)


def test_sse_hides_events_the_caller_cannot_read(client):
    client.post("/api/agents/sepsis_sentinel/run", json={"patient_key": ROSSI}, headers=h(FERRI))
    assert _stream(client, VITALE, "since=0&idle_timeout=0.5") == []


def test_event_bus_follows_live_events():
    bus = EventBus()

    async def scenario():
        async def consume():
            return [
                chunk
                async for chunk in bus.stream(visible=lambda e: True, last_id=0, max_events=1, poll=0.01)
            ]

        task = asyncio.create_task(consume())
        await asyncio.sleep(0.05)
        bus.publish("action.proposed", {"action_id": "a1"}, patient_key=ROSSI)
        return await asyncio.wait_for(task, 2)

    chunks = asyncio.run(scenario())
    assert any("event: action.proposed" in c for c in chunks)
