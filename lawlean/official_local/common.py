# SPDX-License-Identifier: Apache-2.0
"""What the three analyses of this package share: streaming the pinned unit tables with a recorded hash, the per-class
sample and the result files (rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, sample.jsonl, view.json)."""
from __future__ import annotations

import hashlib
import json
import random
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Iterator

from lawlean.official_net.article_dates import C, Scope, add_scope, bar, patch_view  # noqa: F401  (re-exported)
from lawlean.official_net.common import SEED, Board, Cache, MissingData, Result, jsonl_write  # noqa: F401

PER_CLASS = 30                  # sample rows per class (sample.jsonl)
INPUT_KEY = "input/"            # snapshot.jsonl lists the unit tables read, next to any cache file


def add_sample(ap) -> None:
    """`--sample N`: rows per class in sample.jsonl (the default is 30; 0 writes none). `--laws` as in the other analyses."""
    add_scope(ap)
    for act in ap._actions:
        if "--sample" in act.option_strings:
            act.default, act.help = PER_CLASS, "rows per class written to sample.jsonl for hand judgement (default 30; 0: none)"


def sample_per_class(rows: list[dict], n: int) -> list[dict]:
    """Up to `n` rows of every class, picked with the lane seed; the same input gives the same rows."""
    if n <= 0:
        return []
    by: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by[str(r.get("class"))].append(i)
    keep: set[int] = set()
    for cls, idx in by.items():
        keep |= set(idx if len(idx) <= n else random.Random(f"{SEED}:{cls}").sample(idx, n))
    return [r for i, r in enumerate(rows) if i in keep]


def emit(res: Result, a, dest: Path, cache: Cache, rows: list[dict], columns: list[dict], counts: dict,
         method: list[str], meta: dict, chart: dict | None = None, extra: dict[str, list] | None = None,
         charts: list[dict] | None = None, scope: Scope | None = None) -> None:
    """Result.write, then the seeded per-class sample and the extra tables and charts in view.json."""
    extra = dict(extra or {})
    n = int(getattr(a, "sample", PER_CLASS) or 0)
    if n:
        extra["sample"] = sample_per_class(rows, n)
    meta = {**meta, "laws_filter": scope.wanted if scope else [], "sample_per_class": n, "sample_seed": SEED}
    method = [*method, "`--laws` restricts the run; sample.jsonl holds up to `--sample` rows per class (default 30), picked with a fixed seed.",
              "Rows are review candidates: legal discretion or an interpretation can make any of them valid."]
    res.write(dest, cache, rows, columns, counts, method, meta, chart, extra)
    patch_view(dest, {k: len(v) for k, v in extra.items()}, charts)


def read_lines(path: Path, cache: Cache) -> Iterator[str]:
    """The lines of a unit table; its size and sha256 go to snapshot.jsonl once it is read to the end."""
    if not path.is_file():
        raise MissingData(f"no {path.name} in {path.parent}")
    h, size = hashlib.sha256(), 0
    with path.open("rb") as fh:
        for raw in fh:
            h.update(raw)
            size += len(raw)
            yield raw.decode("utf-8")
    cache.read[INPUT_KEY + path.name] = (size, h.hexdigest())


def read_jsonl(path: Path, cache: Cache) -> Iterator[dict]:
    for line in read_lines(path, cache):
        if line.strip():
            yield json.loads(line)


def uid_of(line: str) -> str:
    """The uid of a unit line without parsing it (`{"uid": "R1.A5", ...`)."""
    i = line.find('"uid": "') + 8
    return line[i:line.index('"', i)] if i > 7 else ""


def split_uid(uid: str) -> tuple[str, str]:
    """('R123', 'A5') of 'R123.A5.P1'; the second part is '' for a document uid."""
    parts = uid.split(".")
    return parts[0], parts[1] if len(parts) > 1 else ""


def parse_date(text) -> date | None:
    s = str(text or "").strip().replace("-", "").replace(".", "")[:8]
    try:
        return datetime.strptime(s, "%Y%m%d").date() if len(s) == 8 else None
    except ValueError:
        return None


def share(n: int, total: int) -> float:
    return round(n / total, 4) if total else 0.0
