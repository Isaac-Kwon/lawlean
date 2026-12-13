# SPDX-License-Identifier: Apache-2.0
"""Routable units of the three statute corpora: main-body articles and 부칙 articles (or whole 부칙 blocks
that have no article headings). Parsing is lawlean.corpus.parse; document IDs follow scripts 01 / 01b."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterator

from lawlean.corpus.ids import law_uid, make_uid
from lawlean.corpus.parse import RE_ARTICLE, RE_BUCHIK_HEAD, parse_buchik, parse_text, split_frontmatter

CORPORA = {"legalize-kr": "kr/*/*.md", "admrule-kr": "**/본문.md", "ordinance-kr": "**/본문.md"}
# "부칙 <…>", also spaced out ("부      칙 (2013.12.30. 규칙 제1223호)"), with the text on the same line
_HEAD = re.compile(r"^\s*(?:\*\*)?부\s*칙(?:\*\*)?\s*(?P<pre>\([^()]*\))?\s*(?P<date><[^<>]*>|[\(〈\[][^()〈〉\[\]]*\d[^()〈〉\[\]]*[\)〉\]])"
                   r"\s*(?P<post>\((?:[^()]|\([^()]*\))*\))?\s*(?P<rest>.*)$")


def files(data: Path, corpus: str) -> list[Path]:
    return sorted(data.joinpath(corpus).glob(CORPORA[corpus]))


def addenda_lines(body: str) -> list[str]:
    """Lines after "## 부칙", with each block heading brought to the form parse_buchik reads."""
    lines = body.splitlines()
    start = next((i for i, l in enumerate(lines) if RE_BUCHIK_HEAD.match(l)), None)
    if start is None:
        return []
    out: list[str] = []
    for line in lines[start + 1:]:
        if RE_BUCHIK_HEAD.match(line):
            continue
        m = _HEAD.match(line)
        if not m:
            out.append(line)
            continue
        name = (m["pre"] or m["post"] or "")[1:-1].replace("(", " ").replace(")", " ").strip()
        date = m["date"][1:-1].replace("<", "").replace(">", "")
        out.append(f"부칙({name}) <{date}>")
        if m["rest"].strip():
            out.append(m["rest"].strip())
    return out


def heading_rests(body: str) -> list[str]:
    """Per main-body article heading: the text after the number and title, which parse_text drops."""
    out = []
    for line in body.splitlines():
        if RE_BUCHIK_HEAD.match(line):
            break
        if m := RE_ARTICLE.match(line):
            out.append(m.group(4) or "")
    return out


def doc_id(corpus: str, meta: dict) -> str:
    if corpus == "legalize-kr":
        return law_uid(str(meta.get("법령ID", "")).strip())
    key, serial, prefix = (("행정규칙ID", "행정규칙일련번호", "R") if corpus == "admrule-kr"
                           else ("자치법규ID", "자치법규일련번호", "O"))
    return prefix + (str(meta.get(key) or "").strip() or "S" + str(meta.get(serial, "")).strip())


def _block_article(block: dict) -> dict:
    """A 부칙 block without article headings, as one article-shaped unit."""
    return {"label": "본문", "title": "", "text": block["text"]}


def units(corpus: str, src: str) -> tuple[str, list[dict[str, Any]]]:
    """(document ID, units). A unit: {uid, section, article, heading_rest}."""
    doc = parse_text(src)
    did = doc_id(corpus, doc["meta"])
    body = split_frontmatter(src)[1]
    arts = doc["articles"]
    rests = heading_rests(body)
    if not arts and doc.get("preamble") and corpus != "legalize-kr":
        arts = [{"num": 0, "branch": 0, "title": "", "text": doc["preamble"], "children": []}]
        rests = [""]
    out = [{"uid": make_uid(did, [("article", a["num"], a["branch"])]), "section": "main", "article": a,
            "heading_rest": r} for a, r in zip(arts, rests, strict=True)]
    for b, block in enumerate(parse_buchik(addenda_lines(body))):
        parts = block["articles"] or ([_block_article(block)] if block["text"] else [])
        for a in parts:
            # parse_buchik keeps the text after the title and the following lines in one string
            out.append({"uid": f"{did}#B{b}.{a['label']}", "section": "addenda",
                        "article": {"title": a["title"], "text": a["text"].strip(), "children": []},
                        "heading_rest": ""})
    return did, out


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def iter_files(data: Path, names: tuple[str, ...]) -> Iterator[tuple[str, Path]]:
    for c in names:
        for f in files(data, c):
            yield c, f
