"""How the export points at statute text without carrying it (export.md §5): unit hashes and citation spans."""
from __future__ import annotations

import hashlib

HASH_LEN = 16


def unit_hash(kind: str, title: str, text: str) -> str:
    """First 16 hex digits of the SHA-256 of the parser's normalized text; an article's covers its heading too.

    Readers that locate the unit in the corpus file must produce the same string (lawlean/corpus/parse.py:
    amendment tags removed, backslash-dot unescaped, whitespace runs collapsed to one space)."""
    content = f"{title}\n{text}" if kind == "article" else text
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:HASH_LEN]


def spans(text: str, edges: list[dict]) -> list[list[int] | None]:
    """[start, end) in code points of each edge's `surface` in its source unit's text, in the given order.

    Edges of one kind with the same surface take successive occurrences (the last one repeats)."""
    seen: dict[tuple, int] = {}
    out: list[list[int] | None] = []
    for e in edges:
        surface = e.get("surface") or ""
        found, at = [], text.find(surface) if surface else -1
        while at >= 0:
            found.append(at)
            at = text.find(surface, at + len(surface))
        if not found:
            out.append(None)
            continue
        key = (e.get("kind"), surface)
        n = seen.get(key, 0)
        seen[key] = n + 1
        start = found[min(n, len(found) - 1)]
        out.append([start, start + len(surface)])
    return out
