"""The list of citations that ends right before a verb phrase ("제3조, 제5조 또는 제7조를 위반")."""
from __future__ import annotations

import re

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
    if first.law_id != last.law_id:
        return []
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


def targets(art, plain: str, found: list, live_articles: list | None = None) -> list[dict]:
    """[{uid, law: self|other|unresolved}] of a chain; "A부터 B까지" of this law is expanded to its articles."""
    out: list[dict] = []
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
