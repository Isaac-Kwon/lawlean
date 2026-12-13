# SPDX-License-Identifier: Apache-2.0
"""The list of citations that ends right before a verb phrase ("제3조, 제5조 또는 제7조를 위반")."""
from __future__ import annotations

import re
from dataclasses import replace

from lawlean.corpus.ids import make_uid

SEP = re.compile(r"^\s*(?:(?:의\s*규정|전단|후단|본문|단서|각\s*[호목](?:\s*외의\s*부분)?|외의\s*부분|,|ㆍ|및|또는|와|과|"
                 r"이나|나|부터|까지|내지|에서|의)\s*)*$")


def chain(plain: str, refs: list, last: int) -> list:
    """The refs joined by list words up to and including refs[last], in text order."""
    i = last
    while i > 0 and SEP.match(plain[refs[i - 1][1]:refs[i][0]]):
        i -= 1
    return refs[i:last + 1]


def _between(art, first, last, live_articles) -> list[dict]:
    """The units strictly inside a "부터 … 까지" range, where they can be listed: paragraphs and items of one unit
    by number, articles of this law from its article list. Articles of another law are left to "range_from"."""
    a, b = first.parts, last.parts
    if first.law_id != last.law_id or str(last.law_id).startswith("X「"):
        return []        # a law that is not in the corpus has no units to list
    law = "self" if last.law_id == art.law_id else "other"
    if len(a) == len(b) and a[:-1] == b[:-1] and a[-1][0] in ("paragraph", "item"):
        uids = [make_uid(last.law_id, b[:-1] + [(b[-1][0], n, 0)]) for n in range(a[-1][1] + 1, b[-1][1])]
    elif live_articles and law == "self":
        lo, hi = (a[0][1], a[0][2]), (b[0][1], b[0][2])
        uids = [f"{art.law}.A{x}" + (f"_{y}" if y else "") for x, y in live_articles if lo < (x, y) < hi]
    else:
        return []
    return [{"uid": u, "law": law, "surface": "(range)", **({"law_name": last.law_name} if law == "other" else {})}
            for u in uids]


def anchored(art, refs: list, found: list) -> list:
    """A bare "제N항" ("같은 조 제2항을 위반하여 … 제3항을 위반") is read at the sanctioned article by the reference
    resolver. When that article has no such paragraph, it continues the article cited just before it in the
    same text, as in the drafting of such lists; the ref is then re-hung on that article. Other refs stay as they are.
    "동조", "같은 조" and "제N조" forms are resolved by lawlean.graph.refs and are not touched."""
    out = []
    for start, end, r in found:
        p = r.parts
        if (r.via == "internal" and r.law_id == art.law_id and len(p) == 2 and p[0] == ("article", *art.num)
                and p[1][0] == "paragraph" and r.surface.startswith("제") and "조" not in r.surface
                and r.target_uid() not in art.by_uid):
            prev = next((x for _, _, x in reversed([y for y in refs if y[0] < start])
                         if x.law_id == art.law_id and x.parts and x.parts[0][0] == "article"
                         and x.parts[0][1:] != art.num), None)
            if prev is not None:
                r = replace(r, parts=[prev.parts[0], p[1]], via="anchored")
        out.append((start, end, r))
    return out


def targets(art, plain: str, found: list, live_articles: list | None = None, refs: list | None = None) -> list[dict]:
    """[{uid, law: self|other|unresolved}] of a chain; "A부터 B까지" of this law is expanded to its articles.
    `refs` (all refs of the text) lets a bare paragraph number take the article cited before it."""
    out: list[dict] = []
    if refs:
        found = anchored(art, refs, found)
    for n, (start, _, r) in enumerate(found):
        if not r.law_id:
            out.append({"uid": None, "law": "unresolved", "law_name": r.law_name, "surface": r.surface})
            continue
        law = "self" if r.law_id == art.law_id else "other"
        row = {"uid": r.target_uid(), "law": law, "surface": r.surface}
        if law == "other":
            row["law_name"] = r.law_name
            if r.law_id.startswith("X「"):
                row.update(uid=None, law="unresolved")
        gap = plain[found[n - 1][1]:start] if n else ""
        if n and ("부터" in gap or "내지" in gap) and r.parts and found[n - 1][2].parts:
            row["range_from"] = found[n - 1][2].target_uid()
            out += _between(art, found[n - 1][2], r, live_articles)
        out.append(row)
    return out


def article_of(uid: str) -> str:
    return ".".join(uid.split(".")[:2])
