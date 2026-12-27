# SPDX-License-Identifier: Apache-2.0
"""The periods an annex says it holds in: "[적용일자: … 까지]", "[시행일: …]", a 부칙 expiry, a title or a heading of a
table, a row or a column that says "… 까지 적용" or "… 부터 적용". The date comes from the query (`as_of`), never from
the clock of the machine.

Read: a statement over the whole annex and one over the cells of the answer are `valid_from` / `valid_until` of the
answer, a first-place warning without `as_of` and a refusal outside the period with it. The instrument's 시행일자 (`in_force` of the record) and the amendment marks of the annex ("<개정 …>") are the
earliest date the pinned text speaks for: an `as_of` before either is refused. A statement over a part that
is not identified ("[시행일: …] 제2호카목", a 부칙 expiry of one item) is warned of, and refused where `as_of` is outside
it. A sentence of the notes that states a period is warned of only."""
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

_YMD = r"\d{4}\s*(?:년|\.)\s*\d{1,2}\s*(?:월|\.)\s*\d{1,2}(?:\s*일|\s*\.)?"
_DATE = rf"(?:{_YMD}|\d{{4}}\s*년(?:\s*\d{{1,2}}\s*월)?(?:\s*도)?)"
_END = rf"(?:{_DATE}|\d{{1,2}}\s*월\s*\d{{1,2}}\s*일)"
# "2026년 1월 1일부터 3월 31일까지 관세율을 인하하여 적용하는", "2022년 12월 31일까지 적용되는 기준"
RE_PERIOD = re.compile(
    rf"(?:(?P<from>{_DATE})\s*부터\s*)?(?:(?P<until>{_END})\s*까지(?:의)?\s*)?(?:관세율을\s*(?:인하|인상)하여\s*)?(?:만\s*)?"
    r"적용(?!\s*(?:하지|되지|을\s*제외|\s*제외))")
RE_BRACKET = re.compile(r"\[([^\[\]]*(?:적용일자|시행일|유효|시행미지정)[^\[\]]*)\]")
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
    """The statements in the heading of the table and in the row and column labels of a cell."""
    words = [table.get("section")]
    if cell:
        words += [*(cell.get("row_key") or []), *(cell.get("columns") or [])]
    return [p for w in words if w for p in periods(w)]


def start() -> None:
    _SEEN.set([])


def seen(table: dict, cell: dict | None) -> None:
    """A cell (or table) a looked-up value was taken from."""
    if (now := _SEEN.get()) is not None:
        now.extend(of_cell(table, cell))


def asked(query: dict) -> dt.date | None:
    """`as_of` of the query as a date; ValueError where it is not one."""
    v = query.get("as_of")
    if v is None:
        return None
    if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        raise ValueError(v)
    return dt.date.fromisoformat(v)


def _named(s: dict) -> str:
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
    if day:
        if why := _older_than_the_text(record, day):
            return _refuse(out, why)
        if s := next((s for s in whole if _outside(s, day)), None):
            return _refuse(out, f"what is asked holds only {_named(s)} (\"{s['quote']}\"), and the query asks as of {day}")
        if s := next((s for s in parts if not s.get("warn_only") and _outside(s, day)), None):
            return _refuse(out, f"a part of the annex holds only {_named(s)} (\"{s['quote']}\"), outside {day}: which "
                                "rows that part is is not read")
    early = []
    if not day and pinned.get("date") and dt.date.fromisoformat(pinned["date"]) > CORPUS_DATE:
        early = [f"the text is not yet in force on {CORPUS_DATE}, the date of the corpus: it is in force from "
                 f"{pinned['date']}"]
    warned = [] if day else [f"holds only {_named(s)}: \"{s['quote']}\"" for s in whole]
    warned += [f"a part of the annex, which is not identified, holds only {_named(s)}: \"{s['quote']}\""
               for s in parts if not day or s.get("warn_only")][:3]
    if warned := early + warned:
        out["doubts"] = [*dict.fromkeys(warned), *(d for d in out.get("doubts") or [] if d not in warned)]
    return out


def _refuse(out: dict, why: str) -> dict:
    return {**{k: x for k, x in out.items() if k != "passages"}, "status": "refused", "value": None, "unit": None, "reason": why, "cases": [], "established": None,
            **({"disposition": None} if "disposition" in out else {}),
            **({"otherwise": None} if "otherwise" in out else {})}
