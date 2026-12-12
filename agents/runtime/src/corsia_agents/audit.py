"""Append-only, hash-chained audit log (plan/02-security-compliance.md §4).

Each record's hash is ``sha256(prev_hash + canonical_json(record body))``. Changing, removing or
reordering any record breaks every hash after it, which ``verify()`` detects. With a path, records are
appended to a JSONL file (one event per line) and ``verify()`` re-reads the file, so edits made on disk
are caught too. The log never exposes a way to update or delete a record.
"""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from corsia_schemas import AuditEvent

GENESIS_HASH = "0" * 64


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _body(seq: int, at: str, actor: str, action: str, patient_key: str | None, detail: dict) -> dict:
    return {
        "seq": seq,
        "at": at,
        "actor": actor,
        "action": action,
        "patient_key": patient_key,
        "detail": detail,
    }


def _hash(prev_hash: str, body: dict) -> str:
    return hashlib.sha256((prev_hash + canonical_json(body)).encode("utf-8")).hexdigest()


def _event_hash(event: AuditEvent) -> str:
    body = _body(event.seq, event.at.isoformat(), event.actor, event.action, event.patient_key, event.detail)
    return _hash(event.prev_hash, body)


class AuditLog:
    def __init__(self, path: Path | str | None = None) -> None:
        self._lock = threading.Lock()
        self._path = Path(path) if path is not None else None
        self._events: list[AuditEvent] = []
        if self._path is not None and self._path.exists():
            self._events = self._read_file()

    @property
    def path(self) -> Path | None:
        return self._path

    def append(
        self, *, actor: str, action: str, patient_key: str | None = None, detail: dict | None = None
    ) -> AuditEvent:
        # Round-trip detail through JSON so what is stored is exactly what was hashed.
        clean_detail = json.loads(canonical_json(detail or {}))
        with self._lock:
            prev = self._events[-1].hash if self._events else GENESIS_HASH
            seq = len(self._events) + 1
            at = datetime.now(UTC)
            body = _body(seq, at.isoformat(), actor, action, patient_key, clean_detail)
            event = AuditEvent(
                seq=seq,
                at=at,
                actor=actor,
                action=action,
                patient_key=patient_key,
                detail=clean_detail,
                prev_hash=prev,
                hash=_hash(prev, body),
            )
            if self._path is not None:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with self._path.open("a", encoding="utf-8") as fh:
                    fh.write(event.model_dump_json() + "\n")
                    fh.flush()
            self._events.append(event)
            return event.model_copy(deep=True)

    def events(self, *, patient_key: str | None = None) -> list[AuditEvent]:
        with self._lock:
            chosen = [e for e in self._events if patient_key is None or e.patient_key == patient_key]
            return [e.model_copy(deep=True) for e in chosen]

    def verify(self) -> bool:
        """True when the chain is intact: contiguous seq, linked prev_hash, every hash recomputes."""
        with self._lock:
            if self._path is not None:
                try:
                    events = self._read_file()
                except (ValueError, OSError):
                    return False
                if len(events) != len(self._events):
                    return False
            else:
                events = list(self._events)
        return verify_chain(events)

    def __len__(self) -> int:
        return len(self._events)

    def _read_file(self) -> list[AuditEvent]:
        assert self._path is not None
        lines = self._path.read_text(encoding="utf-8").splitlines()
        return [AuditEvent.model_validate_json(line) for line in lines if line.strip()]


def verify_chain(events: list[AuditEvent]) -> bool:
    prev = GENESIS_HASH
    for i, event in enumerate(events, start=1):
        if event.seq != i or event.prev_hash != prev or _event_hash(event) != event.hash:
            return False
        prev = event.hash
    return True
