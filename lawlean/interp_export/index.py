# SPDX-License-Identifier: Apache-2.0
"""Stage index per law and track, with diff stats against the previous stage of the same law and track."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

from . import par
from .scan import NO_LAW, SHARED, TEXT_EXT, FileRec, RunRec, entry_files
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


def make_entry(r: RunRec, files: list[FileRec], track: str, splits: dict | None, with_law: bool = False,
               law: str | None = None) -> tuple[dict, list[FileRec]]:
    man = next((f for f in files if f.rel == "manifest.json"), None)
    body = [f for f in files if f.rel != "manifest.json"]
    dom = "studies" if r.placement.scope == "study" else track

    def fe(f: FileRec) -> dict:
        d = {"path": f.rel, "sha256": f.sha256, "size": f.size, "lines": f.lines}
        if f.redacted:
            d["redacted"] = True
            d["orig_sha256"] = f.orig_sha256
        if with_law:
            d["law"] = None if f.law in ("", SHARED) else f.law
        sp = (splits or {}).get((dom, f.sha256))
        if sp:
            d["split"] = sp
        return d

    e = {"stage": r.placement.stage, "run_id": r.run_id, "producer": track, "model": r.placement.model or None,
         "date": r.created, "status": r.status or None, "placed_by": r.placement.reason,
         "manifest": ({"sha256": man.sha256, "size": man.size, **({"redacted": True, "orig_sha256": man.orig_sha256} if man.redacted else {})}
                      if man else None),
         "files": [fe(f) for f in body],
         **({"laws": list(r.laws)} if len(r.laws) > 1 and not r.many else {}),
         **_many_fields(r, law),
         "counts": {"files": len(body), "bytes": sum(f.size for f in body), "lines": sum(f.lines or 0 for f in body)},
         "diff": None}
    return e, body


def _many_fields(r: RunRec, law: str | None) -> dict:
    """A run over many laws: `law_count`; the `_run` entry holds its run-level files (`run_level`), each law's entry points at it (`run_files`)."""
    if not r.many:
        return {}
    return {"law_count": r.law_count, **({"run_level": True} if law == NO_LAW else {"run_files": NO_LAW})}


_X: dict = {}


def _init(splits) -> None:
    _X["splits"] = splits


def _slim(r: RunRec) -> RunRec:
    """The run without its file list (an entry gets its files separately), the cheap form to send to a worker."""
    return replace(r, files=[])


def _chain(task: tuple) -> dict:
    """The index document of one group: a chronological list of (run, files), each entry diffed against the previous."""
    head, items, with_law = task
    try:
        entries, prev = [], None
        for r, files, track in items:
            e, body = make_entry(r, files, track, _X["splits"], with_law=with_law, law=head.get("law"))
            if prev is not None:
                d = diff_stats(prev[1], body)
                d["prev_run"], d["prev_stage"] = prev[0].run_id, prev[0].placement.stage
                e["diff"] = d
            entries.append(e)
            prev = (r, body)
        return {**head, "entries": entries}
    except Exception as ex:
        raise par.fail(f"index of {head.get('law') or head.get('stage')}/{head.get('track', '')}", ex) from None


def _documents(tasks: list[tuple], splits: dict | None, workers: int) -> list[dict]:
    return list(par.omap(_chain, tasks, workers, initializer=_init, initargs=(splits,), chunksize=0))


def build_study_indexes(recs: list[RunRec], smap: StageMap, splits: dict | None = None, workers: int = 1) -> dict[str, dict]:
    """{stage: stage index} of the studies section (not filed by law; a file carries `law` only when its path names one)."""
    groups: dict[str, list[RunRec]] = defaultdict(list)
    for r in recs:
        if r.placement.scope == "study":
            groups[r.placement.stage].append(r)
    stages = sorted(groups)
    tasks = [({"schema": SCHEMA, "section": "studies", "stage": st},
              [(_slim(r), list(r.files), r.placement.producer) for r in groups[st]], True) for st in stages]
    return dict(zip(stages, _documents(tasks, splits, workers)))


def build_indexes(recs: list[RunRec], smap: StageMap, splits: dict | None = None, workers: int = 1) -> dict[tuple[str, str], dict]:
    """{(law, track): stage index document}. Runs are in chronological order; one entry per run and law."""
    groups: dict[tuple[str, str], list[tuple[RunRec, list[FileRec]]]] = defaultdict(list)
    for r in recs:
        if r.placement.scope != "in":
            continue
        for law in r.laws or ["_run"]:
            groups[(law, r.placement.producer)].append((r, entry_files(r, law)))
    keys = sorted(groups)
    tasks = [({"schema": SCHEMA, "law": law, "track": track}, [(_slim(r), files, track) for r, files in groups[(law, track)]], False)
             for law, track in keys]
    return dict(zip(keys, _documents(tasks, splits, workers)))
