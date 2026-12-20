"""BFF settings, read from the environment (``CORSIA_*``). Nothing secret is ever logged or repr'd."""

from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from corsia_agents.safety import DEFAULT_SAFETY, SafetyConfig
from corsia_schemas import Risk

# Dev step-up PINs. Synthetic users only; override with CORSIA_DEV_PINS="dr.ferri:1111,rn.esposito:2222".
DEFAULT_DEV_PINS = {
    "dr.ferri": "2468",
    "rn.esposito": "1357",
    "pharm.colombo": "8642",
    "dir.vitale": "9753",
}


def _parse_pins(raw: str) -> dict[str, str]:
    pins: dict[str, str] = {}
    for item in raw.split(","):
        user, sep, pin = item.strip().partition(":")
        if sep and user.strip() and pin.strip():
            pins[user.strip()] = pin.strip()
    return pins


def _parse_safety(env: dict[str, str] | os._Environ[str]) -> SafetyConfig:
    """``CORSIA_SAFETY_<FIELD>`` overrides for SafetyConfig (risk fields: low/medium/high/none).

    Each one is a clinical-governance setting; see docs/safety/human-decisions.md before changing it.
    """
    changes: dict[str, object] = {}
    for f in dataclasses.fields(SafetyConfig):
        raw = env.get(f"CORSIA_SAFETY_{f.name.upper()}", "").strip()
        if not raw or f.name == "min_risk_by_kind":
            continue
        default = getattr(DEFAULT_SAFETY, f.name)
        if isinstance(default, bool):
            changes[f.name] = raw.lower() in ("1", "true", "yes", "on")
        elif isinstance(default, float):
            changes[f.name] = float(raw)
        else:  # Risk | None
            changes[f.name] = None if raw.lower() == "none" else Risk(raw.lower())
    return dataclasses.replace(DEFAULT_SAFETY, **changes)


@dataclass(frozen=True)
class Settings:
    env: str = "dev"
    """'dev', 'test' or 'production'. Dev header auth is refused in production."""
    auth_mode: str = "dev"
    """'dev' (X-Corsia-User header) or 'oidc' (Keycloak bearer token; not finished, see auth.py)."""
    data_dir: Path | None = None
    """Folder of FHIR R4 bundles to load (``CORSIA_DATA_DIR``). None starts with an empty store: no patient
    data is ever loaded unless you point this somewhere. The synthetic test ward is in
    tests/fixtures/synthetic."""
    audit_path: Path | None = None
    """JSONL audit file. None keeps the audit chain in memory (tests, quick demos)."""
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_api_key: str | None = field(default=None, repr=False)
    """Key for the model provider (``CORSIA_LLM_API_KEY``). Read from the environment only; never logged."""
    oidc_issuer: str | None = None
    cors_origins: tuple[str, ...] = ("http://localhost:5173",)
    dev_pins: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_DEV_PINS), repr=False)
    pin_max_failures: int = 5
    pin_lockout_seconds: int = 300
    agent_max_tool_calls: int = 60
    sse_heartbeat_seconds: float = 15.0
    safety: SafetyConfig = DEFAULT_SAFETY
    """Human-oversight settings (corsia_agents.safety). Defaults are the safe choice."""
    disabled_agents: frozenset[str] = frozenset()
    """Kill switch: agents switched off (``CORSIA_DISABLED_AGENTS=copilot,results_reader`` or ``*``).
    Deterministic scores and the NEWS2 alert flag keep working; the UI is told the AI is off."""
    clinical_now: datetime | None = None
    """Fixed clinical clock for demos on dated synthetic data (``CORSIA_CLINICAL_NOW``). Refused in
    production, where staleness is always measured against the real clock."""
    unresolved_ward_read: bool = False
    """Whether a patient whose ward cannot be resolved (no current bed) is readable outside the care team.
    False fails closed: only the care team sees them."""

    @classmethod
    def from_env(cls) -> Settings:
        e = os.environ
        audit = e.get("CORSIA_AUDIT_PATH", "").strip()
        data = e.get("CORSIA_DATA_DIR", "").strip()
        pins = _parse_pins(e.get("CORSIA_DEV_PINS", ""))
        origins = tuple(o.strip() for o in e.get("CORSIA_CORS_ORIGINS", "").split(",") if o.strip())
        clock = e.get("CORSIA_CLINICAL_NOW", "").strip()
        return cls(
            env=e.get("CORSIA_ENV", "dev").strip() or "dev",
            auth_mode=e.get("CORSIA_AUTH_MODE", "dev").strip() or "dev",
            data_dir=Path(data) if data else None,
            audit_path=Path(audit) if audit else None,
            llm_base_url=e.get("CORSIA_LLM_BASE_URL", "").strip() or None,
            llm_model=e.get("CORSIA_LLM_MODEL", "").strip() or None,
            llm_api_key=e.get("CORSIA_LLM_API_KEY", "").strip() or None,
            oidc_issuer=e.get("CORSIA_OIDC_ISSUER", "").strip() or None,
            cors_origins=origins or ("http://localhost:5173",),
            dev_pins=pins or dict(DEFAULT_DEV_PINS),
            safety=_parse_safety(e),
            disabled_agents=frozenset(
                a.strip() for a in e.get("CORSIA_DISABLED_AGENTS", "").split(",") if a.strip()
            ),
            clinical_now=datetime.fromisoformat(clock) if clock else None,
            unresolved_ward_read=e.get("CORSIA_UNRESOLVED_WARD_READ", "").strip().lower() in ("1", "true"),
        )

    def agent_enabled(self, name: str) -> bool:
        return "*" not in self.disabled_agents and name not in self.disabled_agents
