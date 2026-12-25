# SPDX-License-Identifier: Apache-2.0
"""Which pinned annex files are not held, for scripts/annex_fetch.py."""
from __future__ import annotations

import html
from collections import Counter
from pathlib import Path

from . import pinned, store, text
from .build import commit_of

__all__ = ["wanted", "outcome", "commit_of"]


def wanted(corpus: Path, cache: Path, include_deleted: bool = False) -> tuple[dict[str, dict], dict[str, int]]:
    """(file stem -> {id, law, title, link}, counts): pinned annexes with no usable file, taken from the pinned link.
    An annex is covered when the official list has it under the same (법령MST, number) with an agreeing title and that
    file is held, or when the pinned link's own file is held."""
    index, files = pinned.licbyl_index(cache), Path(cache) / "files"
    out: dict[str, dict] = {}
    counts: Counter = Counter()
    for a in pinned.pinned_annexes(corpus):
        counts["annexes"] += 1
        rows = index.get(a.key)
        src = text.source_of(a, index, files)
        if src["path"] is not None:
            counts["held"] += 1
            continue
        if rows and src["title_match"] in text.GOOD:
            counts["listed_file_not_held"] += 1            # the collector's job, not this one
            continue
        if text.RE_GONE.match(html.unescape(a.title)) and not include_deleted:
            counts["deleted_skipped"] += 1
            continue
        got = store.seq_of(a.link)
        if got is None:
            counts["no_link"] += 1
            continue
        counts["not_listed" if not rows else "listed_title_differs"] += 1
        stem = f"ELIS-{got[0]}" if got[1] else got[0]       # the name store.locate looks for
        out[stem] = {"id": a.id, "law": a.law, "title": a.title, "link": a.link}
    counts["wanted"] = len(out)
    return out, dict(counts)


def outcome(wanted_files: dict[str, dict], files: Path) -> list[dict]:
    out = []
    for stem, row in sorted(wanted_files.items()):
        path = store.locate(files, row["link"])
        rec = {"flSeq": stem, **row, "status": "missing"}
        if path:
            _, sha, size = store.read_file(path)
            rec.update(status="held", file=f"{path.parent.name}/{path.name}", size=size, sha256=sha)
        out.append(rec)
    return out
