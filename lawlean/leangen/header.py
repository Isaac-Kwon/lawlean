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


def _cc_rows() -> list[dict]:
    """Rows of the cc_status.jsonl named by LAWLEAN_CC_STATUS (XK3); none when unset or absent."""
    env = os.environ.get("LAWLEAN_CC_STATUS")
    if not env or not Path(env).is_file():
        return []
    with open(env, encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def court_status_lines(uids: list[str], rows: list[dict]) -> list[str]:
    """One `-- court:` comment per Constitutional Court note on an article of these laws (review candidates, not
    verdicts): article, kind, case, decision date, deadline, legislative action."""
    laws = {u.partition("@")[0] for u in uids}
    out = []
    for r in sorted(rows, key=lambda r: (r.get("target") or "", r.get("decided") or "", r.get("raw") or "")):
        if r.get("law_uid") not in laws and (r.get("target") or "").partition(".")[0] not in laws:
            continue
        parts = [f"{r['target']} {r.get('kind')}"]
        for label, key in (("case", "case_no"), ("decided", "decided"), ("deadline", "deadline"),
                           ("action", "legislative_action")):
            if r.get(key):
                parts.append(f"{label} {r[key]}")
        out.append("-- court: " + " | ".join(parts))
    return out


def header_lines(uids: list[str], court_status: list[dict] | None = None) -> list[str]:
    """Comment lines for a file generated from these laws (first one = the law the file is about). Court notes
    (`court_status` rows, else the file of LAWLEAN_CC_STATUS) add `-- court:` lines."""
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
    out += court_status_lines(uids, _cc_rows() if court_status is None else court_status)
    return out
