"""Authentication: who is calling. Authorization (what they may do) is corsia_agents.policy, per endpoint.

Dev mode trusts the ``X-Corsia-User`` header and maps it to a synthetic user. It is refused when
``CORSIA_ENV=production``. The OIDC path is an interface with a clear TODO, to be finished against the
Keycloak realm in infra/compose/keycloak.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Protocol

from corsia_schemas import Principal, Role
from fastapi import Request

DEV_USER_HEADER = "X-Corsia-User"

CareTeamResolver = Callable[[Iterable[int]], frozenset[str]]
"""Bed numbers -> patient keys currently in those beds (from the ward index)."""


@dataclass(frozen=True)
class DevUser:
    user_id: str
    display_name: str
    role: Role
    ward: str
    care_team_beds: frozenset[int]


DEV_USERS: dict[str, DevUser] = {
    u.user_id: u
    for u in (
        DevUser("dr.ferri", "Dr. L. Ferri", Role.DOCTOR, "im2", frozenset({*range(1, 9), 15})),
        DevUser("rn.esposito", "G. Esposito, RN", Role.NURSE, "im2", frozenset({*range(1, 9), 15})),
        # Ward pharmacist on duty for IM2: reads every patient on the ward (read-only), approves nothing.
        DevUser("pharm.colombo", "Dr. S. Colombo, PharmD", Role.PHARMACIST, "im2", frozenset()),
        # Hospital management: aggregate views only, never patient-level data.
        DevUser("dir.vitale", "Dott.ssa M. Vitale", Role.DIRECTOR, "management", frozenset()),
    )
}


class Authenticator(Protocol):
    def authenticate(self, request: Request) -> Principal | None:
        """The calling person, or None when the request is not authenticated (-> 401)."""
        ...


class DevHeaderAuthenticator:
    """Synthetic users picked by header. Care team = patients currently in the user's beds."""

    def __init__(self, care_team_of: CareTeamResolver, users: dict[str, DevUser] | None = None) -> None:
        self._care_team_of = care_team_of
        self._users = users or DEV_USERS

    def authenticate(self, request: Request) -> Principal | None:
        user_id = (request.headers.get(DEV_USER_HEADER) or "").strip()
        user = self._users.get(user_id)
        if user is None:
            return None
        return self.principal_for(user)

    def principal_for(self, user: DevUser) -> Principal:
        return Principal(
            user_id=user.user_id,
            display_name=user.display_name,
            role=user.role,
            ward=user.ward,
            care_team_patients=self._care_team_of(user.care_team_beds),
        )


class OidcAuthenticator:
    """Keycloak / OIDC bearer tokens. Not implemented in this slice.

    TODO(auth): implement against infra/compose/keycloak/corsia-realm.json:
      1. read ``Authorization: Bearer <jwt>``; verify signature with the issuer's JWKS (cache, rotate),
         ``iss`` == settings.oidc_issuer, ``aud`` contains ``corsia-bff``, ``exp``/``nbf`` with small skew;
      2. role = the single realm role in {doctor, nurse, pharmacist, director}; ward = ``ward`` claim;
      3. care_team_patients from the roster service (care_team_assignment, plan/04 §2), never from the token;
      4. for agent calls, accept RFC 8693 down-scoped tokens (``act`` claim) pinned to one patient.
    Until then the app refuses to start in oidc mode rather than fall back to the dev header.
    """

    def __init__(self, issuer: str | None) -> None:
        if not issuer:
            raise RuntimeError("CORSIA_AUTH_MODE=oidc needs CORSIA_OIDC_ISSUER")
        raise NotImplementedError("OIDC authentication is not implemented yet (see OidcAuthenticator TODO)")

    def authenticate(self, request: Request) -> Principal | None:  # pragma: no cover - not implemented
        raise NotImplementedError
