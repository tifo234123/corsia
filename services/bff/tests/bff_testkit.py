"""Shared constants and helpers for the BFF tests (a unique module name, so it never clashes with
other packages' test helpers when the whole repo runs)."""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DATA_DIR = REPO / "tests" / "fixtures" / "synthetic"
BUNDLES = sorted(DATA_DIR.glob("*.json"))

PINS = {"dr.ferri": "2468", "rn.esposito": "1357", "pharm.colombo": "8642", "dir.vitale": "9753"}
FERRI, ESPOSITO, COLOMBO, VITALE = "dr.ferri", "rn.esposito", "pharm.colombo", "dir.vitale"
ROSSI, BIANCHI, RICCI = "rossi-maria", "bianchi-giorgio", "ricci-paolo"


def h(user: str) -> dict[str, str]:
    return {"X-Corsia-User": user}


def raw_resources() -> list[dict]:
    out = []
    for path in BUNDLES:
        out += [e["resource"] for e in json.loads(path.read_text(encoding="utf-8"))["entry"]]
    return out
