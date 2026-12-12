from __future__ import annotations

from pathlib import Path

import pytest
from bff_testkit import DATA_DIR, PINS
from fastapi.testclient import TestClient


@pytest.fixture
def audit_path(tmp_path: Path) -> Path:
    return tmp_path / "audit.jsonl"


@pytest.fixture
def client(audit_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    # Always the labelled dev model in tests, whatever the developer's shell has set.
    for var in ("CORSIA_LLM_BASE_URL", "CORSIA_LLM_MODEL"):
        monkeypatch.delenv(var, raising=False)
    from corsia_bff.app import create_app
    from corsia_bff.settings import Settings

    settings = Settings(
        env="test", data_dir=DATA_DIR, audit_path=audit_path, dev_pins=dict(PINS), sse_heartbeat_seconds=0.5
    )
    with TestClient(create_app(settings)) as c:
        yield c


@pytest.fixture
def state(client: TestClient):
    return client.app.state.corsia
