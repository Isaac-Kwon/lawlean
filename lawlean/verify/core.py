# SPDX-License-Identifier: Apache-2.0
"""Shared helpers of the reference checks. Nothing here calls the extractor (lawlean/graph/refs.py): the checks
read the graph's edges and the statute text and judge them by their own patterns."""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from lawlean.llmops import lawgo

MOK = "가나다라마바사아자차카타파하"
RE_UNIT_REF = re.compile(r"제\s*(\d+)조(?:의\s*(\d+))?")
# an article range written out: 제a조[의b][…]부터 …까지 / 제a조 내지 제c조
RE_TEXT_RANGE = re.compile(r"제(\d+)조(?:의(\d+))?(?:제\d+[항호](?:의\d+)?)*\s*(?:\([^()]*\)\s*)?(?:부터|내지)\s*"
                           r"제(\d+)조(?:의(\d+))?")


def art_re(article: str) -> re.Pattern:
    """Pattern of one article number as cited: "15_2" -> 제15조의2, "15" -> 제15조 not followed by 의N."""
    n, _, b = article.partition("_")
    return re.compile(rf"제\s*{n}조의\s*{b}(?!\d)" if b else rf"제\s*{n}조(?!의\s*\d)")


def art_key(article: str) -> tuple[int, int]:
    n, _, b = article.partition("_")
    return int(n), int(b or 0)


def law_of(uid: str) -> str:
    return uid.split(".", 1)[0]


def article_of(uid: str) -> str:
    parts = uid.split(".")
    return parts[1][1:] if len(parts) > 1 and parts[1].startswith("A") else ""


def strip_parens(text: str) -> str:
    """The text without its balanced parentheticals (nested ones included); an unmatched "(" stays."""
    out: list[str] = []
    opens: list[int] = []
    for ch in text:
        if ch == "(":
            opens.append(len(out))
            out.append(ch)
        elif ch == ")" and opens:
            del out[opens.pop():]
        else:
            out.append(ch)
    return "".join(out)


def snippet(text: str, start: int, end: int, width: int = 60) -> str:
    a, b = max(0, start - width), min(len(text), end + width)
    return ("…" if a else "") + text[a:start] + "【" + text[start:end] + "】" + text[end:b] + ("…" if b < len(text) else "")


class Graph:
    """The graph run held by law: units in document order and the ref edges of each unit."""

    def __init__(self, graph: Path, say=lambda s: None):
        graph = Path(graph)
        say("reading laws and units")
        self.laws = lawgo.laws_of(graph)
        self.units: dict[str, list[tuple]] = defaultdict(list)   # law uid -> [(uid, text, deleted)]
        self.exists: dict[str, bool] = {}                        # uid -> deleted
        self.amendment_units = 0
        for u in lawgo.jsonl(graph / "units.jsonl"):
            law = law_of(u["uid"])
            self.exists[u["uid"]] = bool(u.get("deleted"))
            if u.get("amendment_text"):        # an amending act quoting another law's wording: not checked here
                self.amendment_units += 1
                continue
            self.units[law].append((u["uid"], u.get("text") or "", bool(u.get("deleted"))))
        say("reading edges")
        self.refs: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
        self.deleg: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
        self.nonref: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))  # text 02 read as no citation
        for e in lawgo.jsonl(graph / "edges.jsonl"):
            if e["kind"] == "ref":
                self.refs[law_of(e["src"])][e["src"]].append(e)
            elif e["kind"] == "delegation":
                self.deleg[law_of(e["src"])][e["src"]].append(e)
            elif e["kind"] == "nonref":
                self.nonref[law_of(e["src"])][e["src"]].append(e)

        self.fills: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
        fills = graph / "delegation_fills.jsonl"                 # quoted wording 02 takes for no delegation
        for e in lawgo.jsonl(fills) if fills.exists() else ():
            self.fills[law_of(e["src"])][e["src"]].append(e)

    def law_payload(self, law: str) -> dict:
        return {"law": law, "units": self.units.get(law, []), "refs": dict(self.refs.get(law, {})),
                "deleg": dict(self.deleg.get(law, {})), "nonref": dict(self.nonref.get(law, {})), "fills": dict(self.fills.get(law, {}))}


def span(edge: dict) -> tuple[int, int]:
    return edge["start"], edge["start"] + len(edge["surface"])


def covering(edges: list[dict], start: int, end: int) -> list[dict]:
    """Edges whose surface overlaps [start, end)."""
    return [e for e in edges if e["start"] < end and e["start"] + len(e["surface"]) > start]
