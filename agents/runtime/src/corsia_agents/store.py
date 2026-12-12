"""FHIR R4 store. Dev/test: in memory, with full version history.

Every resource is kept per version so a citation like ``Observation/abc/_history/2`` always resolves to
the exact text the agent saw, even after the resource was corrected.
"""

from __future__ import annotations

import copy
import json
import threading
import uuid
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol, runtime_checkable

from corsia_agents.fhir import all_codes, as_utc, effective_time, normalize_patient, parse_ref, patient_key_of


@runtime_checkable
class FhirStore(Protocol):
    def get(self, ref: str) -> dict | None: ...

    def search(
        self,
        resource_type: str,
        *,
        patient: str | None = None,
        code: str | None = None,
        since: datetime | None = None,
    ) -> list[dict]: ...

    def put(self, resource: dict) -> dict: ...


def version_ref(resource: dict) -> str:
    """'Observation/abc/_history/3' for a stored resource (version 1 when meta.versionId is missing)."""
    rtype, rid = resource.get("resourceType"), resource.get("id")
    if not rtype or not rid:
        raise ValueError("resource needs resourceType and id to have a version reference")
    vid = (resource.get("meta") or {}).get("versionId") or "1"
    return f"{rtype}/{rid}/_history/{vid}"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


class InMemoryFhirStore:
    """Thread-safe in-memory FHIR store with version history. Returned resources are copies."""

    def __init__(self, resources: Iterable[dict] = ()) -> None:
        self._lock = threading.RLock()
        self._history: dict[str, dict[str, dict]] = {}  # "Type/id" -> versionId -> resource
        self._current: dict[str, str] = {}  # "Type/id" -> current versionId
        for resource in resources:
            self.load(resource)

    @classmethod
    def from_bundles(cls, paths: Iterable[Path | str]) -> InMemoryFhirStore:
        """Load FHIR Bundles of type 'collection'. Versions given in meta.versionId are kept as-is."""
        store = cls()
        for path in paths:
            bundle = json.loads(Path(path).read_text(encoding="utf-8"))
            if bundle.get("resourceType") != "Bundle" or bundle.get("type") != "collection":
                raise ValueError(f"{path}: expected a FHIR Bundle of type 'collection'")
            for entry in bundle.get("entry", []) or []:
                resource = entry.get("resource")
                if isinstance(resource, dict):
                    store.load(resource)
        return store

    # -- writes -------------------------------------------------------------------------------------

    def load(self, resource: dict) -> dict:
        """Import a resource keeping its meta.versionId (default '1'). Used for seeding, not for edits."""
        res = copy.deepcopy(resource)
        rtype, rid = res.get("resourceType"), res.get("id")
        if not rtype or not rid:
            raise ValueError("resource needs resourceType and id")
        meta = res.setdefault("meta", {})
        meta["versionId"] = str(meta.get("versionId") or "1")
        key = f"{rtype}/{rid}"
        with self._lock:
            versions = self._history.setdefault(key, {})
            versions[meta["versionId"]] = res
            current = self._current.get(key)
            if current is None or _vkey(meta["versionId"]) >= _vkey(current):
                self._current[key] = meta["versionId"]
        return copy.deepcopy(res)

    def put(self, resource: dict) -> dict:
        """Create or update. Bumps meta.versionId and keeps every earlier version in history."""
        res = copy.deepcopy(resource)
        rtype = res.get("resourceType")
        if not rtype:
            raise ValueError("resource needs a resourceType")
        res.setdefault("id", uuid.uuid4().hex)
        key = f"{rtype}/{res['id']}"
        with self._lock:
            current = self._current.get(key)
            next_vid = str(_vkey(current) + 1) if current is not None else "1"
            meta = res.setdefault("meta", {})
            meta["versionId"] = next_vid
            meta["lastUpdated"] = _now_iso()
            self._history.setdefault(key, {})[next_vid] = res
            self._current[key] = next_vid
        return copy.deepcopy(res)

    # -- reads --------------------------------------------------------------------------------------

    def get(self, ref: str) -> dict | None:
        try:
            rtype, rid, vid = parse_ref(ref)
        except ValueError:
            return None
        key = f"{rtype}/{rid}"
        with self._lock:
            versions = self._history.get(key)
            if not versions:
                return None
            res = versions.get(vid if vid is not None else self._current[key])
            return copy.deepcopy(res) if res is not None else None

    def history(self, ref: str) -> list[dict]:
        """All versions of 'Type/id', oldest first."""
        rtype, rid, _ = parse_ref(ref)
        with self._lock:
            versions = self._history.get(f"{rtype}/{rid}", {})
            return [copy.deepcopy(versions[v]) for v in sorted(versions, key=_vkey)]

    def search(
        self,
        resource_type: str,
        *,
        patient: str | None = None,
        code: str | None = None,
        since: datetime | None = None,
    ) -> list[dict]:
        """Current versions matching all filters, newest first (by clinical time).

        `code` matches resource.code or any component code (LOINC), so a blood-pressure panel is found
        by the systolic code. `since` compares against the clinical time (effective/issued/recorded).
        """
        patient_key = normalize_patient(patient) if patient else None
        since_utc = as_utc(since) if since else None
        with self._lock:
            candidates = [
                self._history[key][vid]
                for key, vid in self._current.items()
                if key.startswith(f"{resource_type}/")
            ]
        out: list[tuple[datetime | None, dict]] = []
        for res in candidates:
            if patient_key is not None and patient_key_of(res) != patient_key:
                continue
            if code is not None and code not in all_codes(res):
                continue
            when = effective_time(res)
            if since_utc is not None and (when is None or when < since_utc):
                continue
            out.append((when, res))
        out.sort(
            key=lambda item: (item[0] is not None, item[0] or datetime.min.replace(tzinfo=UTC)), reverse=True
        )
        return [copy.deepcopy(res) for _, res in out]

    def __len__(self) -> int:
        with self._lock:
            return len(self._current)


def _vkey(vid: str) -> int:
    try:
        return int(vid)
    except (TypeError, ValueError):
        return 0
