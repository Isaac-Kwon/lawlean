# SPDX-License-Identifier: Apache-2.0
"""XK1b: 항/호-level in-force dates from 부칙 clauses ("제N조제M항의 개정규정은 ...부터 시행한다").

`조문시행일자` is per article (unitdates.py). A 부칙 block of an amending act can give one paragraph or item of an article its
own date: "제9조제2항 및 제3항의 개정규정은 2027년 1월 1일부터 시행한다", "제5조제1항제2호부터 제4호까지의 개정규정은 공포 후
6개월이 경과한 날부터 시행한다". This module reads such clauses and gives the units below the article their flag
(`basis` "clause"). Pure functions on text; nothing is fetched.

  parse_clause   one line of a 부칙 block -> clause rows
  parse_buchik   a 부칙 text (blocks `부칙 <제8793호,2007.12.21>`) -> clause rows, relative dates resolved with the block's
                 promulgation date
  flag_clause_units   {unit uid: flag} for units under a clause target

Clause row: {"law_uid", "path": ["A9", "P2", "I3"], "date": "YYYY-MM-DD" | None, "relative": bool, "intro": bool,
"block": "B8793" | None, "raw": str}. `path` holds unit-id segments (lawlean/corpus/ids.py). `intro` = "각 호 외의 부분": the
clause dates the paragraph's own text, not its items. `date` None = a date the text gives only relative to a promulgation date
that is not known. Relative dates: 공포 후 N개월/년/일/주가 경과한 날 = the promulgation day + 1, plus N units (the period starts
on the next day, 민법 제157조 and 제160조 the last day ends it, the day after is the day that has passed).

Flag: {"in_force": bool, "effective": "YYYY-MM-DD", "basis": "clause", "clause": raw}. Review candidates, not verdicts: a clause
can name a provision that a later act replaced, and the 부칙 of a later act can re-date it; the latest date among clauses of the
same specificity wins here.
"""
from __future__ import annotations

import calendar
import datetime as dt
import re
from typing import Iterable

from . import buchik, ids, unitdates
from .ids import MOK_ORDER

RE_TOKEN = re.compile(r"제\s*(?P<a>\d+)\s*조(?:\s*의\s*(?P<ab>\d+))?|제\s*(?P<p>\d+)\s*항|제\s*(?P<i>\d+)\s*호(?:\s*의\s*(?P<ib>\d+))?"
                      r"|(?P<m>[가-하])\s*목|(?P<from>부터)|(?P<to>까지)")
RE_HEAD = re.compile(r"^제\s*\d+\s*조(?:\s*의\s*\d+)?\s*(?:\([^)]*\))?\s*")      # the 부칙 article's own head
RE_MARK = re.compile(r"개정\s*규정")
RE_INTRO = re.compile(r"각\s*호\s*외의\s*부분")
RE_ABS = re.compile(r"(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일|(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.?")
RE_REL = re.compile(r"공포\s*(?:한\s*날\s*부터|후)\s*(\d+)\s*(개월|년|일|주)\s*(?:이\s*)?(?:경과한|지난)\s*날")
RE_REL0 = re.compile(r"공포한\s*날(?!\s*부터\s*\d)")
MAX_RANGE = 60
LEVEL = {"a": 0, "p": 1, "i": 2, "m": 3}


def _add_months(d: dt.date, n: int) -> dt.date:
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def resolve_relative(promulgated: str | None, amount: int, unit: str) -> str | None:
    """Date of "공포 후 N <unit>이 경과한 날" (see the module note), or None without a promulgation date."""
    if not promulgated:
        return None
    start = dt.date.fromisoformat(promulgated) + dt.timedelta(days=1)
    if unit == "일":
        d = start + dt.timedelta(days=amount)
    elif unit == "주":
        d = start + dt.timedelta(days=7 * amount)
    else:
        d = _add_months(start, amount * (12 if unit == "년" else 1))
    return d.isoformat()


def find_date(text: str, promulgated: str | None) -> tuple[str | None, bool, bool]:
    """(date, relative, found) of the first date expression of `text`; found False when there is none."""
    best = None
    for m in RE_ABS.finditer(text):
        g = [x for x in m.groups() if x]
        best = (m.start(), (dt.date(int(g[0]), int(g[1]), int(g[2])).isoformat(), False))
        break
    r = RE_REL.search(text)
    if r and (best is None or r.start() < best[0]):
        best = (r.start(), (resolve_relative(promulgated, int(r.group(1)), r.group(2)), True))
    r0 = RE_REL0.search(text)
    if r0 and (best is None or r0.start() < best[0]):
        best = (r0.start(), (promulgated, True))
    return (best[1][0], best[1][1], True) if best else (None, False, False)


def seg(kind: str, n: int, b: int = 0) -> str:
    return ids.seg(kind, n, b)


def targets(text: str) -> list[tuple[list[str], int]]:
    """Unit paths named in `text` as [(segments, position of its last token)]. `제5조제2항 및 제3항` gives two paths;
    `제2호부터 제4호까지` expands the range; a level that follows a deeper one starts a sibling (`제1항제2호 및 제2항`)."""
    toks = []
    for m in RE_TOKEN.finditer(text):
        if m["a"]:
            toks.append(("a", int(m["a"]), int(m["ab"] or 0), m.start()))
        elif m["p"]:
            toks.append(("p", int(m["p"]), 0, m.start()))
        elif m["i"]:
            toks.append(("i", int(m["i"]), int(m["ib"] or 0), m.start()))
        elif m["m"]:
            toks.append(("m", MOK_ORDER.index(m["m"]) + 1 if m["m"] in MOK_ORDER else 0, 0, m.start()))
        else:
            toks.append(("range" if m["from"] else "end", 0, 0, m.start()))
    kind_of = {"a": "article", "p": "paragraph", "i": "item", "m": "subitem"}
    out, path = [], []
    seq = []                                   # tokens with the range markers resolved into explicit tokens
    k = 0
    while k < len(toks):
        t = toks[k]
        if t[0] in LEVEL:
            seq.append(t)
            if k + 2 < len(toks) and toks[k + 1][0] == "range" and toks[k + 2][0] == t[0]:
                lo, hi = t[1], toks[k + 2][1]
                if t[0] in "pim" and t[2] == 0 and toks[k + 2][2] == 0 and 0 < hi - lo <= MAX_RANGE:
                    seq.extend((t[0], n, 0, toks[k + 2][3]) for n in range(lo + 1, hi + 1))
                else:
                    seq.append(toks[k + 2])
                k += 2
                if k + 1 < len(toks) and toks[k + 1][0] == "end":
                    k += 1
        k += 1
    for idx, (lv, n, b, pos) in enumerate(seq):
        path = path[:LEVEL[lv]] + [seg(kind_of[lv], n, b)]
        nxt = seq[idx + 1][0] if idx + 1 < len(seq) else None
        if nxt is None or LEVEL[nxt] <= LEVEL[lv]:
            out.append((list(path), pos))
    return out


def parse_clause(line: str, law_uid: str = "", promulgated: str | None = None, block: str | None = None) -> list[dict]:
    """Clause rows of one line of a 부칙 block: every `... 개정규정` marker with the targets before it and the date after it."""
    marks = list(RE_MARK.finditer(line))
    rows, prev = [], 0
    for i, m in enumerate(marks):
        tg = targets(line[prev:m.start()])
        if not tg:
            prev = m.end()
            continue
        nxt_start = marks[i + 1].start() if i + 1 < len(marks) else len(line)
        nxt_tg = targets(line[m.end():nxt_start])
        region_end = m.end() + (nxt_tg and _first_token_pos(line[m.end():nxt_start]) or nxt_start - m.end())
        date, rel, found = find_date(line[m.end():region_end], promulgated)
        if found:
            intro = bool(RE_INTRO.search(line[prev:m.start()]))
            for path, _ in tg:
                rows.append({"law_uid": law_uid, "path": path, "date": date, "relative": rel, "intro": intro and len(path) == 2,
                             "block": block, "raw": line.strip()[:300]})
        prev = m.end()
    return rows


def _first_token_pos(text: str) -> int:
    m = RE_TOKEN.search(text)
    return m.start() if m else len(text)


def parse_buchik(text: str, law_uid: str = "") -> list[dict]:
    """Clause rows of a 부칙 text with blocks `부칙 <제8793호,2007.12.21>`; text before the first block has no promulgation date."""
    rows, prom, block = [], None, None
    for ln in text.splitlines():
        s = ln.strip().lstrip("#").strip()
        b = buchik.RE_BLOCK.match(s)
        if b:
            n = buchik.promulgation_no(b.group(2))
            block = f"B{n}" if n else None
            d = RE_ABS.search(b.group(2))
            g = [x for x in d.groups() if x] if d else []
            prom = dt.date(int(g[0]), int(g[1]), int(g[2])).isoformat() if g else None
            continue
        if "개정규정" in s.replace(" ", ""):
            rows += parse_clause(RE_HEAD.sub("", s, count=1), law_uid, prom, block)
    return rows


def buchik_text(blocks: Iterable[dict]) -> str:
    """Rebuild the `부칙 <제N호,YYYY.M.D>` text from the parse.py block list (`doc["buchik"]`)."""
    out = []
    for b in blocks:
        out.append(f"부칙{'(' + b['name'] + ')' if b.get('name') else ''} <{b.get('promulgation', '')}>")
        if b.get("text"):
            out.append(b["text"])
        for a in b.get("articles", []):
            out.append(f"{a['label']}({a['title']}) {a['text']}")
    return "\n".join(out)


def clauses_of_doc(doc: dict, law_uid: str) -> list[dict]:
    """XK1c: clause rows of a parsed law file (`parse_file` result); [] when it has no 부칙 or no clause."""
    blocks = doc.get("buchik") or []
    return parse_buchik(buchik_text(blocks), law_uid) if blocks else []


def flag_clause_units(units: Iterable[dict], clauses: Iterable[dict], date: str = unitdates.DATE) -> dict[str, dict]:
    """Flags of the units that sit under a clause target. Most specific path wins, then the later date. A clause with no
    resolved date gives no flag. An `intro` clause dates only the paragraph itself."""
    by_law: dict[str, list[dict]] = {}
    for c in clauses:
        if c.get("date") and len(c["path"]) >= 2:
            by_law.setdefault(c["law_uid"], []).append(c)
    out = {}
    for u in units:
        uid = u["uid"]
        segs = uid.split(".")
        law = segs[0]
        if len(segs) < 3 or segs[1].startswith("B") or law not in by_law:
            continue
        best = None
        for c in by_law[law]:
            p = c["path"]
            if segs[1:1 + len(p)] == p and (not c["intro"] or len(segs) - 1 == len(p)):
                key = (len(p), c["date"])
                if best is None or key > best[0]:
                    best = (key, c)
        if best:
            c = best[1]
            st = unitdates.flag_status(c["date"], date)
            if st is not None:
                out[uid] = {"in_force": st, "effective": c["date"], "basis": "clause", "clause": c["raw"]}
    return out
