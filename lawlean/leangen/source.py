# SPDX-License-Identifier: Apache-2.0
"""Statute text of the units a sym document cites (units.jsonl of 01_enumerate, pinned corpus)."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .header import _laws_path


def units_path() -> Path | None:
    env = os.environ.get("LAWLEAN_UNITS")
    if env:
        return Path(env)
    laws = _laws_path()
    p = laws.with_name("units.jsonl") if laws else None
    return p if p and p.is_file() else None


def load_units(laws: list[str], path: Path | None = None) -> dict[str, dict]:
    """uid → unit record of these laws; empty when no units file is available."""
    path = path or units_path()
    if not path:
        return {}
    needles = tuple(f'"uid": "{law}.' for law in laws)
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if any(n in line for n in needles):
                r = json.loads(line)
                out[r["uid"]] = r
    return out


def chain(units: dict, uid: str) -> list[dict]:
    """The unit and its ancestors below the article, outermost first."""
    out = []
    while uid in units:
        out.append(units[uid])
        uid = units[uid].get("parent") or ""
    return out[::-1]


def article_of(uid: str) -> str:
    return ".".join(uid.split(".")[:2])
