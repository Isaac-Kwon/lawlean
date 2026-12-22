# SPDX-License-Identifier: Apache-2.0
"""Stage index per law and track, with diff stats against the previous stage of the same law and track."""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from .scan import TEXT_EXT, FileRec, RunRec, entry_files
from .stagemap import StageMap

MAX_DIFF_BYTES = 50 * 1024 * 1024
SCHEMA = "lawlean.interp-export-stages/v1"


def _lines(path: Path) -> Counter | None:
    if path.suffix.lower() not in TEXT_EXT or path.stat().st_size > MAX_DIFF_BYTES:
        return None
    with path.open("rb") as fh:
        return Counter(fh.read().splitlines())


def diff_stats(prev: list[FileRec], cur: list[FileRec]) -> dict:
    """Files by relative path: added, removed, changed (sha256 differs), unchanged. Lines: multiset difference of the
    lines of added, removed and changed files (order-insensitive); `lines_exact` is false when a file was too large
    or not text and so left out of the line counts."""
    a, b = {f.rel: f for f in prev}, {f.rel: f for f in cur}
    added, removed = sorted(b.keys() - a.keys()), sorted(a.keys() - b.keys())
    changed = sorted(r for r in a.keys() & b.keys() if a[r].sha256 != b[r].sha256)
    unchanged = len(a.keys() & b.keys()) - len(changed)
    la = lr = 0
    exact = True

    def count(f: FileRec):
        nonlocal exact
        c = _lines(f.path)
        if c is None:
            exact = False
        return c

    for r in added:
        c = count(b[r])
        la += sum(c.values()) if c else 0
    for r in removed:
        c = count(a[r])
        lr += sum(c.values()) if c else 0
    for r in changed:
        ca, cb = count(a[r]), count(b[r])
        if ca is not None and cb is not None:
            la += sum((cb - ca).values())
            lr += sum((ca - cb).values())
    return {"added": len(added), "removed": len(removed), "changed": len(changed), "unchanged": unchanged,
            "added_files": added, "removed_files": removed, "changed_files": changed,
            "lines_added": la, "lines_removed": lr, "lines_exact": exact}


def build_indexes(recs: list[RunRec], smap: StageMap) -> dict[tuple[str, str], dict]:
    """{(law, track): stage index document}. Runs are in chronological order; one entry per run and law."""
    groups: dict[tuple[str, str], list[tuple[RunRec, list[FileRec]]]] = defaultdict(list)
    for r in recs:
        if r.placement.scope != "in":
            continue
        for law in r.laws or ["_run"]:
            groups[(law, r.placement.producer)].append((r, entry_files(r, law)))
    docs = {}
    for (law, track), items in sorted(groups.items()):
        entries, prev = [], None
        for r, files in items:
            man = next((f for f in files if f.rel == "manifest.json"), None)
            body = [f for f in files if f.rel != "manifest.json"]
            e = {"stage": r.placement.stage, "run_id": r.run_id, "producer": track, "model": r.placement.model or None,
                 "date": r.created, "status": r.status or None, "placed_by": r.placement.reason,
                 "manifest": {"sha256": man.sha256, "size": man.size} if man else None,
                 "files": [{"path": f.rel, "sha256": f.sha256, "size": f.size, "lines": f.lines} for f in body],
                 "counts": {"files": len(body), "bytes": sum(f.size for f in body),
                            "lines": sum(f.lines or 0 for f in body)},
                 "diff": None}
            if prev is not None:
                d = diff_stats(prev[1], body)
                d["prev_run"], d["prev_stage"] = prev[0].run_id, prev[0].placement.stage
                e["diff"] = d
            entries.append(e)
            prev = (r, body)
        docs[(law, track)] = {"schema": SCHEMA, "law": law, "track": track, "entries": entries}
    return docs
