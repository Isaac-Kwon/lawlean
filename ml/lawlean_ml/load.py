# SPDX-License-Identifier: Apache-2.0
"""Read recovered batch result files and pair each answer with its article.

The article is taken from the ids the answer itself names (vocab / sanctions / deemings "src"): the position
encoded in custom_id is unreliable for retry rounds. Answers naming no article are left unmapped.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from .bridge import Store, results_from_file

_UID = re.compile(r"\b([A-Z]\d+)\.(A\d+(?:_\d+)?)")


def named_article(answer: dict) -> str | None:
    """Most frequent article uid among the "src" fields; None without one or on a tie."""
    c: Counter = Counter()
    for coll in ("vocab", "sanctions", "deemings"):
        rows = answer.get(coll)
        for row in rows if isinstance(rows, list) else []:
            m = _UID.search(str(row.get("src") or "")) if isinstance(row, dict) else None
            if m:
                c[f"{m.group(1)}.{m.group(2)}"] += 1
    top = c.most_common(2)
    return None if not top or (len(top) > 1 and top[0][1] == top[1][1]) else top[0][0]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def answers(run: Path, max_files: int = 0, limit: int = 0):
    """Yield (answer dict | None, provenance) from <run>/batches/*.jsonl; nothing else in the run is read."""
    files = sorted((run / "batches").glob("*.jsonl"))
    n = 0
    for p in files[:max_files or None]:
        for cid, parsed, meta, err in results_from_file(p, "claude-haiku-5-5"):
            yield (parsed if isinstance(parsed, dict) and not err else None,
                   {"run_id": run.name, "batch": p.stem, "custom_id": cid, "model": meta.get("model")})
            n += 1
            if limit and n >= limit:
                return


class Articles:
    """Article lookup in a lawlean out/ directory (laws.jsonl + parsed/)."""

    def __init__(self, out: Path) -> None:
        self.store = Store(out)
        self._cache: dict[str, dict] = {}

    def get(self, uid: str) -> tuple[str, dict] | None:
        """→ (law_id for unit ids, article tree)."""
        law = uid.split(".")[0]
        if law not in self.store.laws:
            return None
        if law not in self._cache:
            try:
                self._cache[law] = dict(self.store.articles(law))
            except (FileNotFoundError, json.JSONDecodeError):
                self._cache[law] = {}
        art = self._cache[law].get(uid)
        return (self.store.base(law), art) if art else None
