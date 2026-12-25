# SPDX-License-Identifier: Apache-2.0
"""Modality wording of the official English text of an article (cached law.go.kr `elaw` answers only; no request).

The translation has no official status and may translate an older Korean text: it is evidence, not truth. Articles
are paired by uid as in lawlean.official_terms.parallel; the same pairs are excluded (deleted, other article number).
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from lawlean.official_net.common import Cache
from lawlean.official_terms.common import MissingData, article_uid, english_latest
from lawlean.official_terms.parallel import RE_DEL, RE_NO
from lawlean.llmops import lawgo

# ordered: the first pattern that covers a place wins
PATTERNS = (
    ("shall_not", r"\bshall\s+(?:not|neither|in\s+no\s+case)\b|\bno\s+(?:\w+[\s,]+){1,6}?shall\b"),
    ("must_not", r"\bmust\s+not\b"),
    ("may_not", r"\bmay\s+not\b|\bno\s+(?:\w+[\s,]+){1,6}?may\b"),
    ("cannot", r"\bcan\s*not\b|\bcan't\b"),
    ("is_not", r"\b(?:is|are)\s+not\s+(?:permitted|allowed|entitled|eligible|required|obliged|liable|valid)\b"),
    ("shall", r"\bshall\b"),
    ("must", r"\bmust\b"),
    ("may", r"\bmay\b"),
)
RX = [(k, re.compile(p, re.I)) for k, p in PATTERNS]
RE_PARAGRAPH = re.compile(r"(?:^|(?<=[.:;)\n>]))\s*(?:\((\d{1,2})\)|([①-⑳]))\s*", re.M)


def phrases(text: str) -> list[dict]:
    """[{class, text, start}] of the modal wordings of an English text, without overlap."""
    taken: list[tuple[int, int]] = []
    out = []
    for kind, rx in RX:
        for m in rx.finditer(text):
            if any(m.start() < b and a < m.end() for a, b in taken):
                continue
            taken.append((m.start(), m.end()))
            out.append({"class": kind, "text": " ".join(m.group().split()), "start": m.start()})
    return sorted(out, key=lambda x: x["start"])


def paragraphs(text: str) -> dict[int, str]:
    """Paragraph number -> text, from the "(1)" or "①" marks at sentence boundaries; empty when there are none."""
    marks = list(RE_PARAGRAPH.finditer(text))
    out: dict[int, str] = {}
    for n, m in enumerate(marks):
        num = int(m[1]) if m[1] else ord(m[2]) - 0x2460 + 1
        if num in out or (not out and num != 1):
            continue
        out[num] = text[m.end():marks[n + 1].start() if n + 1 < len(marks) else len(text)]
    return out


def feature(uid: str, articles: dict[str, dict]) -> dict | None:
    """English evidence for the unit `uid`: the paragraph of the article when both sides mark it, else the whole
    article (then it does not say which sentence the wording translates)."""
    art = articles.get(".".join(uid.split(".")[:2]))
    if art is None:
        return None
    text, level = art["text"], "article"
    para = next((int(p[1:]) for p in uid.split(".")[2:] if p[:1] == "P" and p[1:].isdigit()), None)
    if para is not None and para in (ps := paragraphs(text)):
        text, level = ps[para], "paragraph"
    found = phrases(text)
    return {"level": level, "counts": dict(Counter(p["class"] for p in found)), "phrases": [p["text"] for p in found],
            "mst": art["mst"], "announced": art["announced"], "status": "unofficial_translation"}


def aligned_articles(law_uid: str, version: dict) -> dict[str, dict]:
    """article uid -> {text, mst, announced} of one English version, without headings, deleted or renumbered ones."""
    out = {}
    for jo in version["jos"]:
        if jo.get("joYn") == "N":
            continue
        text = str(jo.get("joCts", ""))
        if RE_DEL.search(text) and len(text) < 220:
            continue
        m = RE_NO.match(text)
        if m and (int(m[1]), int(m[2] or 0)) != (lawgo.number(jo.get("joNo")), lawgo.number(jo.get("joBrNo"))):
            continue
        out[article_uid(law_uid, jo.get("joNo"), jo.get("joBrNo"))] = {
            "text": text, "mst": version["mst"], "announced": version["announced"]}
    return out


class _Quiet:
    def tick(self, done, total=None) -> None:
        pass


def load(cache_dir: Path, law_uids: set[str]) -> tuple[dict[str, dict], dict]:
    """(article uid -> English article, status). status.state is "read" or "absent"; absent is not an error."""
    cache = Cache(Path(cache_dir))
    missing = [t for t in ("elawList", "elaw") if not cache.files(t, "*.json")]
    if missing:
        return {}, {"state": "absent", "missing": missing, "files": {}}
    try:
        versions = english_latest(cache, _Quiet(), {u: {} for u in law_uids})
    except MissingData as e:
        return {}, {"state": "absent", "missing": [str(e)], "files": {}}
    articles: dict[str, dict] = {}
    for uid, v in versions.items():
        articles.update(aligned_articles(uid, v))
    return articles, {"state": "read", "laws": len(versions), "articles": len(articles),
                      "files": {name: sha for name, (_, sha) in sorted(cache.read.items())}}
