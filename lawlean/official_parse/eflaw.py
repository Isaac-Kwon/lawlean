# SPDX-License-Identifier: Apache-2.0
"""An eflaw body (law.go.kr, one version of one statute) as units with the ids and the normalized text of stage 01.

The pinned parser (lawlean/corpus/parse.py) reads Markdown; this reads the structured answer. Both give each unit a uid
(`L{id}.A{조}[_{가지}].P{항}.I{호}[_{가지}].S{목}`) and a text with amendment tags removed and whitespace collapsed, so the
two can be compared unit by unit. Nothing here changes the corpus parser.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Iterator

from lawlean.corpus import parse as corpus_parse
from lawlean.corpus.ids import make_uid

CIRCLED, MOK = corpus_parse.CIRCLED, corpus_parse.MOK_ORDER
RE_ARTICLE_HEAD = re.compile(r"^\s*제\s*\d+\s*조(?:\s*의\s*\d+)?\s*(?:\(([^)]*)\))?\s*")
RE_PARA_MARK = re.compile(r"^\s*(?:[" + CIRCLED + r"]|<\d+>|\(\d+\)|\d+\))\s*")
RE_ITEM_MARK = re.compile(r"^\s*\d+(?:의\d+)?\s*[.\\]*\s*")
RE_MOK_MARK = re.compile(r"^\s*[" + MOK + r"](?:의\d+)?\s*[.\\]*\s*")
RE_NUM = re.compile(r"(\d+)(?:\s*의\s*(\d+))?")


def as_list(x) -> list:
    return [] if x in (None, "") else x if isinstance(x, list) else [x]


def text_of(x) -> str:
    """A field that is a string or (for amended wording) nested lists of lines."""
    if isinstance(x, str):
        return x
    if isinstance(x, (list, tuple)):
        return " ".join(t for t in (text_of(v) for v in x) if t)
    return "" if x is None else str(x)


def normalize(s: str) -> tuple[str, list[str]]:
    """The parser's own normalization of a unit's text: (text, amendment tags)."""
    s = unicodedata.normalize("NFC", s or "")
    return corpus_parse._clean(s)


def fold(s: str) -> str:
    """Wording without spacing, quotes or middle-dot variants: two texts equal after it differ only in layout."""
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("ㆍ", "·").replace("‧", "·").replace("・", "·")
    return re.sub(r"[\s\"'“”‘’「」『』]+", "", s)


def para_number(label: str, fallback: int) -> int:
    for ch in label or "":
        if ch in CIRCLED:
            return CIRCLED.index(ch) + 1
    m = re.search(r"\d+", label or "")
    return int(m.group(0)) if m else fallback


def number_branch(label: str, fallback: int) -> tuple[int, int]:
    m = RE_NUM.search(label or "")
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (fallback, 0)


def mok_number(label: str, fallback: int) -> tuple[int, int]:
    s = (label or "").strip()
    if s and s[0] in MOK:
        m = re.search(r"의\s*(\d+)", s)
        return MOK.index(s[0]) + 1, int(m.group(1)) if m else 0
    return fallback, 0


def unit(law_id: str, parts: list[tuple[str, int, int]], kind: str, title: str, text: str, raw: str) -> dict:
    norm, tags = normalize(text)
    deleted = bool(corpus_parse.RE_DELETED.match(norm)) or (kind == "article" and not title and norm.startswith("삭제"))
    return {"uid": make_uid(law_id, parts), "kind": kind, "title": title, "text": norm, "deleted": deleted,
            "tags": tags, "raw": raw}


def units(law_id: str, body: dict) -> Iterator[dict]:
    """The units of the articles (조문) of an eflaw answer: article, paragraph, item, subitem; no 부칙, no 별표."""
    law = body.get("법령", body)
    for a in as_list((law.get("조문") or {}).get("조문단위")):
        if not isinstance(a, dict) or str(a.get("조문여부", "조문")) != "조문":
            continue
        n, b = int(re.sub(r"\D", "", str(a.get("조문번호") or "0")) or 0), int(re.sub(r"\D", "", str(a.get("조문가지번호") or "0")) or 0)
        if not n:
            continue
        head = text_of(a.get("조문내용"))
        m = RE_ARTICLE_HEAD.match(head)
        title = (m.group(1) if m and m.group(1) is not None else a.get("조문제목") or "").strip()
        title = normalize(title)[0]
        body_text = head[m.end():] if m else head
        art = [("article", n, b)]
        yield unit(law_id, art, "article", title, body_text, head)
        paras = a.get("항")
        if isinstance(paras, dict) and "항내용" not in paras and "항번호" not in paras:
            paras = [{"호": paras.get("호")}] if paras.get("호") else []      # items directly under the article
            direct = True
        else:
            paras, direct = as_list(paras), False
        for i, p in enumerate(paras, 1):
            if not isinstance(p, dict):
                continue
            base = art
            if not direct:
                num = para_number(text_of(p.get("항번호")) or text_of(p.get("항내용")), i)
                base = art + [("paragraph", num, 0)]
                raw = text_of(p.get("항내용"))
                yield unit(law_id, base, "paragraph", "", RE_PARA_MARK.sub("", raw, count=1), raw)
            for j, h in enumerate(as_list(p.get("호")), 1):
                if not isinstance(h, dict):
                    continue
                hn, hb = number_branch(text_of(h.get("호번호")) or text_of(h.get("호내용")), j)
                hp = base + [("item", hn, hb)]
                raw = text_of(h.get("호내용"))
                yield unit(law_id, hp, "item", "", RE_ITEM_MARK.sub("", raw, count=1), raw)
                for k, mk in enumerate(as_list(h.get("목")), 1):
                    if not isinstance(mk, dict):
                        continue
                    mn, mb = mok_number(text_of(mk.get("목번호")) or text_of(mk.get("목내용")), k)
                    raw = text_of(mk.get("목내용"))
                    yield unit(law_id, hp + [("subitem", mn, mb)], "subitem", "", RE_MOK_MARK.sub("", raw, count=1), raw)


def header(body: dict) -> dict:
    """The facts of an eflaw answer used to match it with a pinned law."""
    info = (body.get("법령", body) or {}).get("기본정보") or {}
    return {"law_id": str(info.get("법령ID", "")), "title": str(info.get("법령명_한글", "")),
            "effective": re.sub(r"\D", "", str(info.get("시행일자", "")))[:8],
            "promulgated": re.sub(r"\D", "", str(info.get("공포일자", "")))[:8]}
