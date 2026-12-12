"""BFF settings, read from the environment (``CORSIA_*``). Nothing secret is ever logged or repr'd."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# Dev step-up PINs. Synthetic users only; override with CORSIA_DEV_PINS="dr.ferri:1111,rn.esposito:2222".
DEFAULT_DEV_PINS = {
    "dr.ferri": "2468",
    "rn.esposito": "1357",
    "pharm.colombo": "8642",
    "dir.vitale": "9753",
}


def _find_data_dir() -> Path:
    """The repo's data/synthetic, found by walking up from this file; falls back to ./data/synthetic."""
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "data" / "synthetic"
        if candidate.is_dir():
            return candidate
    return Path.cwd() / "data" / "synthetic"


def _parse_pins(raw: str) -> dict[str, str]:
    pins: dict[str, str] = {}
    for item in raw.split(","):
        user, sep, pin = item.strip().partition(":")
        if sep and user.strip() and pin.strip():
            pins[user.strip()] = pin.strip()
    return pins


@dataclass(frozen=True)
class Settings:
    env: str = "dev"
    """'dev', 'test' or 'production'. Dev header auth is refused in production."""
    auth_mode: str = "dev"
    """'dev' (X-Corsia-User header) or 'oidc' (Keycloak bearer token; not finished, see auth.py)."""
    data_dir: Path = field(default_factory=_find_data_dir)
    audit_path: Path | None = None
    """JSONL audit file. None keeps the audit chain in memory (tests, quick demos)."""
    llm_base_url: str | None = None
    llm_model: str | None = None
    oidc_issuer: str | None = None
    cors_origins: tuple[str, ...] = ("http://localhost:5173",)
    dev_pins: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_DEV_PINS), repr=False)
    pin_max_failures: int = 5
    pin_lockout_seconds: int = 300
    agent_max_tool_calls: int = 60
    sse_heartbeat_seconds: float = 15.0

    @classmethod
    def from_env(cls) -> Settings:
        e = os.environ
        audit = e.get("CORSIA_AUDIT_PATH", "").strip()
        data = e.get("CORSIA_DATA_DIR", "").strip()
        pins = _parse_pins(e.get("CORSIA_DEV_PINS", ""))
        origins = tuple(o.strip() for o in e.get("CORSIA_CORS_ORIGINS", "").split(",") if o.strip())
        return cls(
            env=e.get("CORSIA_ENV", "dev").strip() or "dev",
            auth_mode=e.get("CORSIA_AUTH_MODE", "dev").strip() or "dev",
            data_dir=Path(data) if data else _find_data_dir(),
            audit_path=Path(audit) if audit else None,
            llm_base_url=e.get("CORSIA_LLM_BASE_URL", "").strip() or None,
            llm_model=e.get("CORSIA_LLM_MODEL", "").strip() or None,
            oidc_issuer=e.get("CORSIA_OIDC_ISSUER", "").strip() or None,
            cors_origins=origins or ("http://localhost:5173",),
            dev_pins=pins or dict(DEFAULT_DEV_PINS),
        )
