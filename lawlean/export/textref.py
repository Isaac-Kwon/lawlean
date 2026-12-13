# SPDX-License-Identifier: Apache-2.0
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

    An edge's recorded `start` is used when it matches. Without one, edges of one kind take successive
    occurrences that no earlier edge of that kind covers ("제1항" is not the one inside "제3조제1항");
    when none is left the last occurrence repeats."""
    claimed: dict[str, list[tuple[int, int]]] = {}
    out: list[list[int] | None] = []
    for e in edges:
        surface = e.get("surface") or ""
        if not surface:
            out.append(None)
            continue
        start = e.get("start")
        if start is None or text[start:start + len(surface)] != surface:
            found, at = [], text.find(surface)
            while at >= 0:
                found.append(at)
                at = text.find(surface, at + len(surface))
            if not found:
                out.append(None)
                continue
            taken = claimed.get(e.get("kind"), [])
            start = next((a for a in found if not any(a < y and x < a + len(surface) for x, y in taken)),
                         found[-1])
        claimed.setdefault(e.get("kind"), []).append((start, start + len(surface)))
        out.append([start, start + len(surface)])
    return out
