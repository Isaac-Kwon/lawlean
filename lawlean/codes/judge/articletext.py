# SPDX-License-Identifier: Apache-2.0
"""Article text for judge packets, assembled from a units listing (F6.1 `units_<code>.jsonl`).

Interpretation records are per article, but an article's own `text` is often empty and its 항/호 children hold the
words. The packet shows the article as the F6B brief shows it to the interpreter (lawlean.codes.build.brief.render_units:
document order over the subtree, one line per unit), with the units' own labels (①, 1.) instead of unit ids.

The record's `unit_text_hash` is the listing's `subtree_sha256` (F6A units.py): sha256 of the own texts of the article
and all its descendants, depth-first in document order, joined by "\\n" (an empty own text counts as an empty piece).
`subtree_hash` recomputes exactly that, so the check compares like with like.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

DEPTH = {"article": 0, "paragraph": 1, "item": 2, "subitem": 3}


class EmptyStatuteText(ValueError):
    """A packet would carry no statute text."""


class UnitIndex:
    def __init__(self, rows: list[dict]):
        self.by_id = {r["unit_id"]: r for r in rows}

    def subtree(self, uid: str) -> list[dict]:
        out, stack = [], [uid]
        while stack:
            r = self.by_id[stack.pop(0)]
            out.append(r)
            stack = list(r.get("children") or []) + stack
        return out

    def subtree_hash(self, uid: str) -> str:
        return hashlib.sha256("\n".join(r.get("text") or "" for r in self.subtree(uid)).encode("utf-8")).hexdigest()

    def article_text(self, uid: str) -> str:
        lines = []
        for r in self.subtree(uid):
            text = (r.get("text") or "").strip()
            if not text:
                continue
            kind = r.get("kind", "article")
            if kind == "article":
                lines.append(text)
                continue
            label = str(r.get("label") or "")
            if label.isascii() and label.isdigit() or (label and "가" <= label[0] <= "힣"):
                label += "."
            lines.append("  " * (DEPTH.get(kind, 1) - 1) + (f"{label} " if label else "") + text)
        return "\n".join(lines)


def load_texts(path) -> tuple[dict[str, str], dict[str, str], dict]:
    """(unit_id -> text to show, unit_id -> recomputed subtree hash, info). Rows with `children` are assembled,
    others (plain {unit_id, text}) are used as they are."""
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    idx = UnitIndex(rows)
    texts: dict[str, str] = {}
    hashes: dict[str, str] = {}
    stale = []
    for r in rows:
        uid = r["unit_id"]
        if r.get("kind") == "article" or r.get("children"):
            texts[uid] = idx.article_text(uid)
            hashes[uid] = idx.subtree_hash(uid)
            if r.get("subtree_sha256") and r["subtree_sha256"] != hashes[uid]:
                stale.append(uid)
        else:
            texts[uid] = r.get("text") or ""
    return texts, hashes, {"rows": len(rows), "articles_assembled": len(hashes), "listing_subtree_hash_mismatch": stale}
