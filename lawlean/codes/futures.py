# SPDX-License-Identifier: Apache-2.0
"""부칙 start dates and the `future:<date>` tag of a unit (F6.1).

A statute file of the corpus holds the text as amended up to the pin, including amendments whose 부칙 sets a start
date after the pin date. The 부칙 does not say which units change, so the tag is derived in two steps:

1. Per 부칙 block (one per amending act): its default start date (first sentence of 제1조 시행일) and the exceptions
   ("제N조의 개정규정은 YYYY년 M월 D일부터"), each with the articles it names. Dates are absolute, or relative to the
   promulgation date ("공포 후 1년이 경과한 날"), or `decree` (to be set by a decree, no date).
2. Per unit: the latest block whose amendment mark (`<개정 2026.3.17>`) the unit carries decides. An article named in
   an exception takes the exception's date, any other unit of the block takes the default date.

A unit is future when that date is after the pin date (or `decree`). Basis strings: `buchik-default` (the unit carries
the block's mark), `buchik-named` (the article is named by an exception of the block). The tag is a review candidate:
the 부칙 can have rules this reader does not parse (the unit then simply shows no tag; see `unparsed` in the summary).

[한국어]
부칙 시행일과 단위의 `future:<날짜>` 표지. 부칙은 어느 단위가 바뀌는지 말하지 않으므로, 개정 표지와 부칙의 조문 지정으로 추정한다.
"""
from __future__ import annotations

import calendar
import re
from datetime import date

RE_YMD = re.compile(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일")
RE_REL = re.compile(r"공포\s*후\s*(\d+)\s*(개월|년)이?\s*(?:이\s*)?경과한\s*날|공포한\s*날부터\s*(\d+)\s*(개월|년)")
RE_DECREE = re.compile(r"대통령령으로\s*정하는\s*날|대통령령으로\s*정하는\s*시기")
RE_PUBDAY = re.compile(r"공포한\s*날")
RE_ART_REF = re.compile(r"제(\d+)조(?:의(\d+))?")
RE_PROM_DATE = re.compile(r"(\d{4})\.(\d{1,2})\.(\d{1,2})")


def add_months(d: date, n: int) -> date:
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def prom_date_of(header: str) -> date | None:
    """`제22009호,2026.9.29` -> date(2026, 9, 29)."""
    m = RE_PROM_DATE.search(header or "")
    return date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def date_expr(text: str, prom: date | None) -> str | None:
    """ISO date, `decree`, or None when the text names no start date. The first expression of the text wins."""
    best = None
    for rx, kind in ((RE_YMD, "ymd"), (RE_REL, "rel"), (RE_DECREE, "decree"), (RE_PUBDAY, "pub")):
        m = rx.search(text)
        if m and (best is None or m.start() < best[0].start()):
            best = (m, kind)
    if not best:
        return None
    m, kind = best
    if kind == "ymd":
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    if kind == "decree":
        return "decree"
    if prom is None:
        return None
    if kind == "pub":
        return prom.isoformat()
    n, unit = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
    return add_months(prom, int(n) * (12 if unit == "년" else 1)).isoformat()


def _named_articles(segment: str, code: str = "") -> set[tuple[int, int]]:
    """Articles of this statute named before the first `개정규정` of the segment (other laws and 부칙 articles dropped)."""
    head = segment.split("개정규정", 1)[0]
    if "개정규정" not in segment:
        return set()
    head = re.sub(r"「[^」]*」[^「」]*$", "", head) if "「" in head else head      # an amendment of another law
    head = re.sub(r"부칙\s*제\d+조(?:의\d+)?(?:제\d+항)?(?:[ㆍ,]\s*(?:부칙\s*)?제\d+항)*", "", head)
    other = re.search(r"법률\s*제\d+호\s*(\S+?)\s*(?:일부|전부)?개정법률", head)
    if other and code and other.group(1) != code:
        return set()                                        # an amendment of another law's act
    head = re.sub(r"법률\s*제\d+호\s*\S+\s*(?:일부|전부)?개정법률", "", head)
    return {(int(m.group(1)), int(m.group(2) or 0)) for m in RE_ART_REF.finditer(head)}


def block_rule(block: dict, code: str = "") -> dict | None:
    """{prom_no, prom_date, mark, default, exceptions: [(articles, date)]} of one parsed 부칙 block, or None
    when the block has no 제N호 header."""
    header = block.get("promulgation") or ""
    mno = re.search(r"제(\d+)호", header)
    prom = prom_date_of(header)
    if not mno or prom is None:
        return None
    arts = block.get("articles") or []
    if arts and arts[0]["label"] == "제1조" and "시행" in (arts[0].get("title") or ""):
        text = arts[0]["text"]
    else:
        text = block.get("text") or ""
    lines = [ln.rstrip() for ln in text.split("\n") if ln.strip()]
    first, rest = (lines[0] if lines else ""), lines[1:]
    main, _, proviso = first.partition("다만")
    default = date_expr(main, prom)
    exceptions: list[tuple[set, str]] = []
    pending: set[tuple[int, int]] = set()

    def take(segment: str) -> None:
        nonlocal pending
        named = _named_articles(segment, code)
        d = date_expr(segment.split("개정규정", 1)[1], prom) if "개정규정" in segment else None
        if named and d:
            exceptions.append((named, d))
            pending = set()
        elif named:
            pending = named                       # the date follows on the 목 lines ("다음 각 목의 구분에 따른 날")
        elif pending and (d := date_expr(segment, prom)):
            exceptions.append((pending, d))

    if proviso:
        for seg in re.split(r"시행하고,\s*", proviso):
            take(seg)
    for ln in rest:
        if re.match(r"^\s*\d+(?:의\d+)?\.", ln):
            pending = set()
            take(re.sub(r"^\s*(?:\d+(?:의\d+)?|[가-힣])\.\s*", "", ln))
        elif re.match(r"^\s*[가-힣]\.", ln) and pending:
            take(re.sub(r"^\s*(?:\d+(?:의\d+)?|[가-힣])\.\s*", "", ln))
    return {"prom_no": int(mno.group(1)), "prom_date": prom.isoformat(), "mark": f"{prom.year}.{prom.month}.{prom.day}",
            "default": default, "exceptions": [(sorted(a), d) for a, d in exceptions]}


def future_rules(buchik: list[dict], code: str = "") -> list[dict]:
    return [r for b in buchik if (r := block_rule(b, code))]


DECREE_WINDOW_DAYS = 3 * 366     # a start "set by decree" is bounded by a few years; an older block is long settled


def is_future(d: str | None, pin_date: str, prom_date: str = "") -> bool:
    if d == "decree":
        return bool(prom_date) and (date.fromisoformat(pin_date) - date.fromisoformat(prom_date)).days < DECREE_WINDOW_DAYS
    return bool(d and d > pin_date)


def has_mark(tags: list[str], mark: str) -> bool:
    for t in tags:
        if t.startswith("<종전"):
            continue
        if re.search(r"(?<![\d.])" + re.escape(mark) + r"(?!\d)", t):
            return True
    return False


def tag_article(article: dict, rules: list[dict], pin_date: str) -> dict[int, dict | None]:
    """Future tag per node of the article, keyed by `id(node)`: {"date", "basis", "block"} or None.
    A node carries the date of the latest block whose mark it has; a named article takes the exception's date."""
    key = (article["num"], article["branch"])
    out: dict[int, dict | None] = {}
    named_any = {i for i, r in enumerate(rules) for arts, _ in r["exceptions"] if key in {tuple(a) for a in arts}}

    def decide(node: dict, force: bool) -> dict | None:
        latest = None
        for i, r in enumerate(rules):
            if has_mark(node.get("tags") or [], r["mark"]):
                latest = i
        if latest is None and force and named_any:
            latest = max(named_any)
        if latest is None:
            return None
        r = rules[latest]
        d, basis = r["default"], "buchik-default"
        named = [ed for arts, ed in r["exceptions"] if key in {tuple(a) for a in arts}]
        if named:                      # several dates for one article (per kind of body): the earliest dated one
            dated = sorted(x for x in named if x != "decree")
            d, basis = (dated[0] if dated else "decree"), "buchik-named"
        if not is_future(d, pin_date, r["prom_date"]):
            return None
        return {"date": d, "basis": basis, "block": r["prom_no"]}

    def rec(node: dict, force: bool) -> None:
        out[id(node)] = decide(node, force)
        for c in node["children"]:
            rec(c, force)

    # a named article is future as a whole when none of its nodes carries a mark of the naming block
    marks = []

    def collect(node: dict) -> None:
        marks.append(node.get("tags") or [])
        for c in node["children"]:
            collect(c)
    collect(article)
    force = bool(named_any) and not any(has_mark(t, rules[i]["mark"]) for t in marks for i in named_any)
    rec(article, force)
    return out
