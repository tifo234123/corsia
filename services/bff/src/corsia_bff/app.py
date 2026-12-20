"""FastAPI app: ``corsia_bff.app:app`` (or ``create_app(...)`` for tests and embedding).

Run:  .venv/Scripts/python.exe -m uvicorn corsia_bff.app:app --reload
"""

from __future__ import annotations

import logging
from pathlib import Path

from corsia_agents.audit import AuditLog
from corsia_agents.llm import LLMClient, OpenAICompatibleClient, client_from_env
from corsia_agents.orchestrator import ActionStore
from corsia_agents.store import FhirStore, InMemoryFhirStore
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from corsia_bff.auth import Authenticator, DevHeaderAuthenticator, OidcAuthenticator
from corsia_bff.chart import WardIndex
from corsia_bff.deps import AppState, PinGate
from corsia_bff.events import EventBus
from corsia_bff.routes import actions, agents, feedback, patients, system
from corsia_bff.settings import Settings

log = logging.getLogger("corsia_bff")


def load_store(data_dir: Path | None) -> InMemoryFhirStore:
    if data_dir is None:
        log.info("CORSIA_DATA_DIR is not set; starting with an empty store (no patient data)")
        return InMemoryFhirStore.from_bundles([])
    paths = sorted(data_dir.glob("*.json")) if data_dir.is_dir() else []
    if not paths:
        log.warning("no FHIR bundles found in %s; starting with an empty store", data_dir)
    return InMemoryFhirStore.from_bundles(paths)


def make_llm(settings: Settings) -> LLMClient:
    if settings.llm_base_url:
        return OpenAICompatibleClient(
            settings.llm_base_url, settings.llm_model or "medgemma", api_key=settings.llm_api_key or "none"
        )
    return client_from_env()  # the labelled dev model unless CORSIA_LLM_* is set


def make_authenticator(settings: Settings, ward: WardIndex) -> Authenticator:
    if settings.auth_mode == "oidc":
        return OidcAuthenticator(settings.oidc_issuer)
    if settings.auth_mode != "dev":
        raise RuntimeError(f"unknown CORSIA_AUTH_MODE {settings.auth_mode!r}")
    if settings.env == "production":
        raise RuntimeError("dev header auth is not allowed with CORSIA_ENV=production")
    return DevHeaderAuthenticator(ward.keys_in_beds)


def create_app(
    settings: Settings | None = None,
    *,
    store: FhirStore | None = None,
    llm: LLMClient | None = None,
    audit: AuditLog | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    if settings.env == "production" and settings.clinical_now is not None:
        raise RuntimeError("CORSIA_CLINICAL_NOW (a fixed clinical clock) is not allowed in production")
    store = store if store is not None else load_store(settings.data_dir)
    ward = WardIndex(store)
    state = AppState(
        settings=settings,
        store=store,
        audit=audit if audit is not None else AuditLog(settings.audit_path),
        actions=ActionStore(settings.safety),
        llm=llm if llm is not None else make_llm(settings),
        bus=EventBus(),
        ward=ward,
        authenticator=make_authenticator(settings, ward),
        pins=PinGate(
            settings.dev_pins,
            max_failures=settings.pin_max_failures,
            lockout_seconds=settings.pin_lockout_seconds,
        ),
    )

    app = FastAPI(
        title="Corsia BFF",
        version="0.1.0",
        description=(
            "Synthetic data only. Agents draft; people approve. Every endpoint is policy-checked. "
            "Not a medical device: see docs/safety/human-decisions.md."
        ),
    )
    app.state.corsia = state
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["X-Corsia-User", "Content-Type", "Last-Event-ID", "Authorization"],
    )
    for module in (system, patients, agents, actions, feedback):
        app.include_router(module.router)

    @app.get("/healthz", tags=["system"])
    def healthz() -> dict[str, object]:
        return {
            "ok": True,
            "resources": len(store) if hasattr(store, "__len__") else None,
            "audit_chain_ok": state.audit.verify(),
        }

    return app


app = create_app()
