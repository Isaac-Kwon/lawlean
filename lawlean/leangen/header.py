# SPDX-License-Identifier: Apache-2.0
"""Header block of every generated Lean file: law name, 법령ID, MST and corpus pin.

Line comments, so the block can stand before `import`. Law metadata comes from a `laws.jsonl` of 01_enumerate
(`LAWLEAN_LAWS`, else the nearest `out/` of this checkout or workspace); the pin from corpus.lock.json.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS = {"L": "legalize-kr", "R": "admrule-kr", "O": "ordinance-kr"}


def lock() -> dict:
    return json.loads((ROOT / "corpus.lock.json").read_text(encoding="utf-8"))


def _laws_path() -> Path | None:
    env = os.environ.get("LAWLEAN_LAWS")
    if env:
        return Path(env)
    for base in (ROOT, *ROOT.parents):
        for p in (base / "out" / "laws.jsonl", base / "lawlean" / "out" / "laws.jsonl"):
            if p.is_file():
                return p
    return None


@lru_cache(maxsize=4)
def _laws(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return {r["uid"]: r for r in map(json.loads, fh)}


def law_meta(uid: str) -> dict:
    base, _, version = uid.partition("@")
    path = _laws_path()
    row = _laws(str(path)).get(base, {}) if path and path.is_file() else {}
    return {"name": row.get("title") or "unknown",
            "law_id": row.get("law_id") or (base[1:] if base.startswith("L") else base),
            "mst": version or row.get("mst") or "unknown"}


def header_lines(uids: list[str]) -> list[str]:
    """Comment lines for a file generated from these laws (first one = the law the file is about)."""
    lk = lock()
    pins = {c["name"]: c["commit"] for c in lk["corpora"]}
    out, seen = [], []
    for uid in uids:
        m = law_meta(uid)
        out.append(f"-- law: {m['name']} | 법령ID: {m['law_id']} | MST: {m['mst']}")
        c = CORPUS.get(uid[:1])
        if c and c not in seen:
            seen.append(c)
    out += [f"-- corpus: {c} @ {pins.get(c, 'unknown')} (pinned {lk.get('pinned_at')})" for c in seen]
    return out
