# SPDX-License-Identifier: Apache-2.0
"""The periods an annex says it holds in: "[적용일자: … 까지]", "[시행일: …]", a 부칙 expiry, a title or a heading of a
table, a row or a column that says "… 까지 적용" or "… 부터 적용". The date comes from the query (`as_of`), never from
the clock of the machine.

Read: a statement over the whole annex and one over the cells of the answer are `valid_from` / `valid_until` of the
answer, a first-place warning without `as_of` and a refusal outside the period with it. The instrument's 시행일자 (`in_force` of the record) and the amendment marks of the annex ("<개정 …>") are the
earliest date the pinned text speaks for: an `as_of` before either is refused. A statement over a part that
is not identified ("[시행일: …] 제2호카목", a 부칙 expiry of one item) is warned of, and refused where `as_of` is outside
it. A sentence of the notes that states a period is warned of only.

A row of a table may have a period of its own: a "평가기간" (head counts of organisations under evaluation) or
"존속기한" column, or a heading over the rows that says "(존속기한: …)" (temporary posts). It is held like a validity
date of the annex; one that is missing or cannot be read is said, and refused with `as_of`.

The tables the values were taken from are named in the answer (`from_table`) where the annex has several."""
from __future__ import annotations

import calendar
import datetime as dt
import re
from contextvars import ContextVar

# the day the corpus was pinned: a text in force from a later day is not yet in force
CORPUS_DATE = dt.date(2026, 12, 9)
RE_MARK = re.compile(
    r"[<〈＜]\s*(?:(?:전문|일부)?\s*(?:개정|게정|신설|삭제)|(?=\d{4}\s*\.))([^<>〈〉＜＞]{0,200})[>〉＞]"
    r"|\[\s*(?:전문개정|개정|신설)([^\[\]]{0,200})\]")
RE_DAY = re.compile(r"((?:19|20)\d\d)\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})")

_SEEN: ContextVar[list | None] = ContextVar("calc_valid_seen", default=None)
_TABLES: ContextVar[list | None] = ContextVar("calc_valid_tables", default=None)

_YMD = r"\d{4}\s*(?:년|\.)\s*\d{1,2}\s*(?:월|\.)\s*\d{1,2}(?:\s*일|\s*\.)?"
_DATE = rf"(?:{_YMD}|\d{{4}}\s*년(?:\s*\d{{1,2}}\s*월)?(?:\s*도)?)"
_END = rf"(?:{_DATE}|\d{{1,2}}\s*월\s*\d{{1,2}}\s*일)"
# "2026년 1월 1일부터 3월 31일까지 관세율을 인하하여 적용하는", "2022년 12월 31일까지 적용되는 기준"
RE_PERIOD = re.compile(
    rf"(?:(?P<from>{_DATE})\s*부터\s*)?(?:(?P<until>{_END})\s*까지(?:의)?\s*)?(?:관세율을\s*(?:인하|인상)하여\s*)?(?:만\s*)?"
    r"적용(?!\s*(?:하지|되지|을\s*제외|\s*제외))")
RE_BRACKET = re.compile(r"\[([^\[\]]*(?:적용일자|시행일|유효|시행미지정)[^\[\]]*)\]")
RE_TEMPORARY = re.compile(r"한시\s*(?:정원|조직)")
RE_FROM = re.compile(rf"({_DATE})\s*부터")
RE_UNTIL = re.compile(rf"({_END})\s*까지")
RE_ONE = re.compile(_DATE)


def date_of(s: str, start: bool, year: int | None = None) -> dt.date | None:
    """The first (`start`) or last day the words name; a day without a year takes `year`."""
    n = [int(x) for x in re.findall(r"\d+", s)]
    if n and n[0] < 1000:
        n = [year, *n] if year else []
    if not n:
        return None
    y, m, d = n[0], (n[1:2] or [1 if start else 12])[0], n[2:3]
    try:
        return dt.date(y, m, d[0] if d else 1 if start else calendar.monthrange(y, m)[1])
    except (ValueError, IndexError):
        return None


def _statement(start, end, quote: str, part: bool = False, unset: bool = False) -> dict:
    return {"from": start, "until": end, "quote": " ".join(quote.split())[:160], "part": part, "unset": unset}


# the columns that date a row, and the words of a heading that dates the rows under it
RE_TERM_COLUMN = re.compile(r"평가기간|존속기한")
RE_TERM = re.compile(r"존속\s*기한")
RE_TERM_DAY = re.compile(rf"존속\s*기한\s*[:：]?\s*({_YMD})")
RE_TERM_CELL = re.compile(rf"(?:({_YMD})\s*부터\s*)?({_YMD})(?:\s*까지)?")


def _flat(x) -> str:
    return "".join(str(x).split())


def _heading(text: str) -> dict:
    """The period a heading "… (존속기한: D)" states; one with no readable day is said to be unread."""
    found = RE_TERM_DAY.findall(str(text))
    if len(found) == 1 and (end := date_of(found[0], False)):
        return _statement(None, end, str(text))
    return {**_statement(None, None, str(text), unset=True),
            "why": f"the heading names a 존속기한 that cannot be read as a date: \"{' '.join(str(text).split())[:120]}\""}


def terms(table: dict, cell: dict) -> list[dict]:
    """The periods of the row of a cell: its "평가기간" / "존속기한" column, and the heading it stands under."""
    cells, r, out = table.get("cells") or [], cell.get("r"), []
    if r is None:
        return out
    dated: dict = {}
    for x in cells:
        if x.get("role") != "header":
            for name in x.get("columns") or []:
                if RE_TERM_COLUMN.fullmatch(_flat(name)):
                    dated[x["c"]] = _flat(name)
    for c, name in sorted(dated.items()):
        said = next((" ".join(str(x.get("literal", "")).split()) for x in cells
                     if x["c"] == c and x.get("role") != "header" and x["r"] <= r < x["r"] + (x.get("rs") or 1)), "")
        m = RE_TERM_CELL.fullmatch(said)
        end = date_of(m[2], False) if m else None
        start = date_of(m[1], True) if m and m[1] else None
        if end and (start or not (m and m[1])):
            out.append(_statement(start, end, f"{name}: {said}"))
        else:
            label = " > ".join(" ".join(str(k).split()) for k in cell.get("row_key") or [])[:80]
            why = (f"the {name} of the row \"{label}\" is written \"{said[:60]}\", which cannot be read as a date" if said
                   else f"the table has a column \"{name}\" and the row \"{label}\" states nothing in it")
            out.append({**_statement(None, None, f"{name}: {said}", unset=True), "why": why})
    heads = [x for x in cells if x.get("role") != "value" and x["r"] <= r and RE_TERM.search(str(x.get("literal", "")))
             and _flat(x.get("literal", "")) not in dated.values()]
    section = str(table.get("section") or "")
    # a heading row of the table is nearer than its section title, which is nearer than the (inherited) column header
    if rows := [x for x in heads if x.get("role") != "header"]:
        out.append(_heading(max(rows, key=lambda x: x["r"])["literal"]))
    elif RE_TERM.search(section):
        out.append(_heading(section))
    elif heads and not table.get("header_inherited"):
        out.append(_heading(max(heads, key=lambda x: x["r"])["literal"]))
    return out


def periods(text: str) -> list[dict]:
    """The periods a title or a heading states with "… 까지 / 부터 … 적용"."""
    out = []
    for m in RE_PERIOD.finditer(str(text)):
        if not (m["from"] or m["until"]):
            continue
        start = date_of(m["from"], True) if m["from"] else None
        end = date_of(m["until"], False, start.year if start else None) if m["until"] else None
        if start or end:
            out.append(_statement(start, end, str(text)[m.start():m.end() + 10]))
    return out


def brackets(block: str, title: str) -> list[dict]:
    """The bracketed statements of a block of text over or beside the tables."""
    out = []
    for m in RE_BRACKET.finditer(block):
        inside, rest = m[1], block[m.end():]
        quote = f"[{inside}]"
        if "시행미지정" in inside:
            out.append(_statement(None, None, f"{quote} {rest[:100]}", part=True, unset=True))
            continue
        flat = re.sub(r"\([^()]*\)", " ", inside)            # "(2018. 6. 26.)" dates the decree, not the period
        first = RE_FROM.search(flat)
        last = RE_UNTIL.search(flat)
        start = date_of(first[1], True) if first else None
        end = date_of(last[1], False, start.year if start else None) if last else None
        expiry = "유효" in inside
        if expiry and not end and (one := RE_ONE.search(flat)):
            end = date_of(one[0], False)
        part = bool(re.search(r"\d+호|[가-힣]목|란|부분", inside))
        if "시행일" in inside and not (start or end):
            if one := RE_ONE.search(inside):
                start = date_of(one[0], True)
                tail = " ".join(rest.split())
                # what follows the date names the part it is about, unless it is only the title
                part = part or bool(tail) and not (title and tail.replace(" ", "").startswith(title.replace(" ", "")))
                quote = f"{quote} {tail[:80]}"
            else:                                             # "[시행일] … 다음 각 호의 구분에 따른 날": the latest
                named = [d for x in RE_ONE.findall(rest) if (d := date_of(x, True))]
                start, part, quote = max(named, default=None), True, f"{quote} {rest[:100]}"
        if start or end:
            out.append(_statement(start, end, quote, part))
        else:
            out.append(_statement(None, None, quote, part=True, unset=True))
    return out


def annex(record: dict) -> list[dict]:
    """The statements over the annex as a whole, or over a part of it that is not identified."""
    title = str(record.get("title") or "")
    out = periods(title)
    for o in record.get("other_text") or []:
        text = str(o.get("text") or "")
        found = brackets(text, title)
        out += found
        if not found:                                        # a sentence of its own: which part it is about is not read
            out += [{**p, "part": True, "warn_only": True} for p in periods(text)]
    for n in [*(record.get("general_rules") or []), *(record.get("notes") or [])]:
        out += [{**p, "part": True, "warn_only": True} for p in periods(n if isinstance(n, str) else n.get("text", ""))]
    # the heading the title repeats is one statement over the whole annex, not a second sentence about a part
    whole = {(s["from"], s["until"]) for s in out if not s["part"]}
    kept: dict = {}
    for s in out:
        if not (s.get("warn_only") and (s["from"], s["until"]) in whole):
            kept.setdefault((s["from"], s["until"], s["quote"]), s)
    return list(kept.values())


def amended(record: dict) -> tuple:
    """(the latest day an amendment mark of the annex names, the mark), or (None, "")."""
    latest, mark = None, ""

    def walk(x) -> None:
        nonlocal latest, mark
        if isinstance(x, str):
            if "20" not in x and "19" not in x:
                return
            for m in RE_MARK.finditer(x):
                for y, mo, d in RE_DAY.findall(m[0]):
                    try:
                        day = dt.date(int(y), int(mo), int(d))
                    except ValueError:
                        continue
                    if latest is None or day > latest:
                        latest, mark = day, " ".join(m[0].split())[:80]
        elif isinstance(x, dict):
            for y in x.values():
                walk(y)
        elif isinstance(x, list):
            for y in x:
                walk(y)

    walk({k: record.get(k) for k in ("title", "other_text", "tables", "notes", "general_rules")})
    return latest, mark


def _older_than_the_text(record: dict, day: dt.date) -> str:
    """Why the pinned text does not speak for `day`; "" where it does."""
    stated = record.get("in_force") or {}
    if not stated.get("date"):
        return (f"the day the pinned text of this instrument is in force from (시행일자) is not in the records of the "
                f"run: \"as_of\" {day} cannot be checked")
    if day < dt.date.fromisoformat(stated["date"]):
        return (f"the pinned text of this instrument is in force from {stated['date']} and the query asks as of {day}: "
                "the text of that date is not in the corpus")
    latest, mark = amended(record)
    if latest and day < latest:
        return (f"the annex was amended on {latest} (\"{mark}\"), after {day} the query asks as of: the text of that "
                "date is not in the corpus")
    return ""


def of_cell(table: dict, cell: dict | None) -> list[dict]:
    """The statements in the heading of the table and in the row and column labels of a cell, and the period of the
    row of the cell."""
    words = [table.get("section")]
    if cell:
        words += [*(cell.get("row_key") or []), *(cell.get("columns") or [])]
    out = [p for w in words if w for p in periods(w)]
    if cell:
        return out + terms(table, cell)
    section = str(table.get("section") or "")
    return out + ([_heading(section)] if RE_TERM.search(section) else [])


def start() -> None:
    _SEEN.set([])
    _TABLES.set([])


def seen(table: dict, cell: dict | None) -> None:
    """A cell (or table) a looked-up value was taken from."""
    if (now := _SEEN.get()) is not None:
        now.extend(of_cell(table, cell))
        _TABLES.get().append(table)


def _bare(name) -> str:
    """A column name without the unit it brackets ("제동초속도(㎞/h)")."""
    return _flat(re.sub(r"[(（][^()（）]*[)）]", "", str(name)))


def alike(table: dict, other: dict) -> bool:
    """Do two tables share row labels or column names, so that one can be taken for the other?"""
    def labels(t: dict) -> set:
        return {(n, _bare(x)) for c in t.get("cells") or [] if c.get("role") == "value"
                for n in ("row_key", "columns") for x in (c.get(n) or [])[-1:] if _bare(x)}
    mine, theirs = labels(table), labels(other)
    return bool(mine & theirs)


def name_of(table: dict) -> str:
    """The words a table of an annex goes by: its section title, else its first header row; "" where it has neither."""
    head = (table.get("header") or [[]])[0]
    words = str(table.get("section") or "") or " | ".join(dict.fromkeys(str(x) for x in head if str(x).strip()))
    return " ".join(words.split())[:120]


def caption(table: dict, n: int) -> str:
    return name_of(table) or f"table {n + 1} of the annex"


def _taken_from(record: dict, out: dict) -> dict:
    """`from_table` of an answer out of an annex with several tables, and a doubt where another is like it."""
    tables = record.get("tables") or []
    used = [n for n, t in enumerate(tables) if any(t is x for x in _TABLES.get() or [])]
    if len(tables) < 2 or not used:
        return out
    out = {**out, "from_table": [caption(tables[n], n) for n in used]}
    named = {caption(tables[n], n) for n in used}
    others = [caption(t, n) for n, t in enumerate(tables)
              if caption(t, n) not in named and any(alike(tables[u], t) for u in used)]
    if others:
        said = (f"taken from the table \"{'\" and \"'.join(named if len(named) < 2 else sorted(named))}\"; the annex has "
                f"{len(others)} more with labels of the same kind (\"{others[0]}\"): see that it is the one meant")
        out["doubts"] = [*(out.get("doubts") or []), said]
    return out


def asked(query: dict) -> dt.date | None:
    """`as_of` of the query as a date; ValueError where it is not one."""
    v = query.get("as_of")
    if v is None:
        return None
    if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        raise ValueError(v)
    return dt.date.fromisoformat(v)


def _named(s: dict) -> str:
    if s.get("why"):
        return "for a period that is not read"
    if s["unset"]:
        return "a date of force that is not set or not read"
    return " ".join(x for x in (s["from"] and f"from {s['from']}", s["until"] and f"until {s['until']}") if x)


def _outside(s: dict, day: dt.date) -> bool:
    return bool(s["unset"] or s["from"] and day < s["from"] or s["until"] and day > s["until"])


def apply(query: dict, record: dict | None, out: dict) -> dict:
    """The answer with the periods it holds in: `valid_from`, `valid_until`, warnings put first, or a refusal."""
    try:
        day = asked(query)
    except ValueError:
        return _refuse(out, f"\"as_of\" is a date written YYYY-MM-DD, not {query.get('as_of')!r}")
    if record is None:
        return out
    pinned = record.get("in_force") or {}
    if pinned.get("date"):
        out = {**out, "in_force_from": pinned["date"], "in_force_source": pinned.get("source")}
    cells = list({(s["from"], s["until"], s["quote"]): s for s in _SEEN.get() or []}.values())
    stated = annex(record)
    whole = [s for s in stated if not s["part"]] + cells
    parts = [s for s in stated if s["part"]]
    span = {}
    if starts := [s["from"] for s in whole if s["from"]]:
        span["valid_from"] = str(max(starts))
    if ends := [s["until"] for s in whole if s["until"]]:
        span["valid_until"] = str(min(ends))
    out = {**out, **span}
    if out.get("status") == "refused":
        return out
    out = _taken_from(record, out)
    if day:
        if why := _older_than_the_text(record, day):
            return _refuse(out, why)
        if s := next((s for s in whole if _outside(s, day)), None):
            return _refuse(out, f"{s['why']}: whether it holds on {day} is not established" if s.get("why") else
                           f"what is asked holds only {_named(s)} (\"{s['quote']}\"), and the query asks as of {day}")
        if s := next((s for s in parts if not s.get("warn_only") and _outside(s, day)), None):
            return _refuse(out, f"a part of the annex holds only {_named(s)} (\"{s['quote']}\"), outside {day}: which "
                                "rows that part is is not read")
    early = []
    if not day and pinned.get("date") and dt.date.fromisoformat(pinned["date"]) > CORPUS_DATE:
        early = [f"the text is not yet in force on {CORPUS_DATE}, the date of the corpus: it is in force from "
                 f"{pinned['date']}"]
    warned = [] if day else [s.get("why") or (f"holds only {_named(s)}: \"{s['quote']}\""
                             + (f" (over before {CORPUS_DATE}, the date of the corpus)"
                                if s["until"] and s["until"] < CORPUS_DATE else "")) for s in whole]
    title = str(record.get("title") or "")
    if (RE_TEMPORARY.search(title) and _SEEN.get() is not None and not any(s["until"] or s.get("why") for s in cells)):
        warned.append("the annex is a table of temporary posts and no 존속기한 is read for what is asked: how long the "
                      "posts last is not established")
    warned += [f"a part of the annex, which is not identified, holds only {_named(s)}: \"{s['quote']}\""
               for s in parts if not day or s.get("warn_only")][:3]
    if warned := early + warned:
        out["doubts"] = [*dict.fromkeys(warned), *(d for d in out.get("doubts") or [] if d not in warned)]
    return out


def _refuse(out: dict, why: str) -> dict:
    return {**{k: x for k, x in out.items() if k != "passages"}, "status": "refused", "value": None, "unit": None, "reason": why, "cases": [], "established": None,
            **({"disposition": None} if "disposition" in out else {}),
            **({"otherwise": None} if "otherwise" in out else {})}
