# SPDX-License-Identifier: Apache-2.0
"""Typed annex tables (annex_tables.jsonl) turned into lookups, and queries answered from them. No model is called.

The rule is refuse rather than guess: a query gets a value, a range, or a refusal that says why.

A query is a JSON object::

    {"id": "q1", "annex": "L000001.T0", "unit": "원",
     "row": [words], "column": [words], "section": [words], "num": {unit: number},
     "of": amount or count a computed cell is taken of, "share": name of one share, "year": year of a period,
     "b": {...},          # a second lookup: the keys above that differ
     "compute": expr,     # case arithmetic over the looked-up values; default: "a"
     "facts": {...}}      # which general rules of the annex apply (lawlean/annex/calc_rules.py)

Words come from the source text; a word matches a label that starts with it (blanks ignored; digits must be the whole
label). Consecutive row words may also match one label that joins them. A range label that the query gives no number
for is matched as text. An all-range value column is a bracket key only when a column of other values stands to its
right. A value that is a range gives both ends; a range with an open end or no upper end, a duration or rate in an
unknown unit, an unknown value type or unit, and matching rows or tables that disagree are all refused.

The lookup follows `Lawlean.Effect.Table.lookup` (lean/Lawlean/Effect.lean): a row stays while no key condition of it
is false; a key that is left open refuses; exactly one row must be left; its unit must be the unit asked for. This is
the same rule written twice, not a proved equivalence.
"""
from __future__ import annotations

import calendar
import json
import re
from fractions import Fraction

from .values import DURATION, QUANTITY
from . import calc_except, calc_valid, values as cell_values

# units a query may ask in; anything else is refused
# the unit of an amount in a foreign currency: the words a query may write, and the currency each one names
CURRENCY = {"달러": "USD", "엔": "JPY", "유로": "EUR", "파운드": "GBP", "위안": "CNY", "런민비": "CNY", "크로나": "SEK",
            "크로네": "NOK", "프랑": "CHF",
            **{c: c for c in ("USD", "JPY", "EUR", "GBP", "CNY", "SEK", "NOK", "CHF", "CAD", "AUD", "NZD", "TWD", "SGD",
                              "HKD")}}
UNITS = {"원", "ratio", "action", "susp", "날짜", "num", *CURRENCY, *DURATION, *QUANTITY}
# units a duration may be written in, as a multiple of the unit asked for
SPANS = {"개월": {"개월": 1, "년": 12}, "일": {"일": 1, "주": 7}}
RATES = {"%": 100, "‰": 1000, "ratio": 1, None: 1}
PLAIN = ("money", "rate", "duration", "quantity", "number", "range", "action", "suspension", "sum_capped")
COMPUTED = ("product", "linear", "shares", "period", "per_unit", "stepped")
# cells stated as their words only
WORDS = ("action", "shares", "period", "alternatives", "combined", "several", "sanction_span",
         "suspension_by_reference", "per_excess", "by_case", "times_previous")
# cells that name two sanctions: one of them is chosen (alternatives), or both apply (combined)
TWO = {"alternatives": "the annex names two sanctions and does not say which: neither is chosen",
       "combined": "the annex names two measures that both apply",
       "several": "the annex names several measures and does not say whether all apply or one is chosen",
       "sanction_span": "the annex names a span of disciplinary grades and not which of them applies"}
# cells with no number to give: a number asked of them is answered with their words
UNNUMBERED = {"suspension_by_reference": "the annex says the period by reference; there is no number to give",
              "per_excess": "the charge grows with every step over a threshold and how a part of a step counts is not "
                            "said: the terms are given, not an amount",
              "times_previous": "the value is a factor of the one before the violation"}


class Refuse(Exception):
    """The query cannot be answered; the message says why."""


class ByCase(Refuse):
    """The cell lists a value for each of its cases and the query names none; `cases`: their names."""

    def __init__(self, cases: list) -> None:
        super().__init__("the cell lists a value for each case (" + ", ".join(f'"{c}"' for c in cases)
                         + ") and the case is not named")
        self.cases = cases


def chosen(v: dict, query: dict) -> dict:
    """The value of a cell for the query: the result of the case it names, the one period of a cell of several
    measures that is asked for (`_measure`), the base charge of a per-excess cell whose quantity is within the
    threshold."""
    if v["type"] == "by_case" and "_case" in query:
        return next((c["result"] for c in v["cases"] if c["case"] == query["_case"]), v)
    if v["type"] == "combined" and query.get("_measure"):
        periods = [m for m in v["measures"] if m["type"] == "suspension"]
        return periods[0] if len(periods) == 1 else v
    if v["type"] == "per_excess" and query.get("unit") == "원" and v.get("over"):
        amount = query.get("num", {}).get(v["over"]["unit"])
        if amount is not None and number(amount) <= number(v["over"]["value"]):
            return {"type": "money", "value": v["base"], "unit": "원"}
    return v


def sq(x) -> str:
    return "".join(str(x).split())


def number(x) -> Fraction:
    try:
        return Fraction(str(x).replace(",", ""))
    except (ValueError, ZeroDivisionError):
        raise Refuse(f"not a number: {x!r}") from None


def show(q: Fraction) -> str:
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def show_span(v: tuple) -> str:
    return show(v[0]) if v[0] == v[1] else f"{show(v[0])}..{show(v[1])}"


# ---- the converter: typed cells -> (keys, value) rows ----------------------------------------------------------
def _bracket_columns(tb: dict) -> set:
    """The columns of ranges that stand before the value columns: they bracket the rows."""
    cols: dict = {}
    for c in tb["cells"]:
        if c["role"] == "value" and c.get("value"):
            cols.setdefault(c["c"], []).append(c["value"]["type"])
    others = [k for k, ts in cols.items() if not all(t == "range" for t in ts)]
    return {k for k, ts in cols.items() if all(t == "range" for t in ts) and any(o > k for o in others)}


class Doubts(list):
    """The doubts of one cell, and the cell and table they are of: the row marks of the cell are read from them."""

    def __init__(self, tb: dict, c: dict) -> None:
        super().__init__(_cell_doubts(tb, c))
        self.tb, self.cell = tb, c


MARKS = ("row_key_above", "row_runs_on", "parent_label")


def _alone(record: dict, c: dict) -> bool:
    """No other value row of the annex has every label of the key of this one."""
    own = {sq(k) for k in c.get("row_key") or [] if str(k).strip()}
    rows = set()
    for n, tb in enumerate(record.get("tables") or []):
        for x in tb.get("cells", []):
            if x["role"] == "value" and own <= {sq(k) for k in x.get("row_key") or []}:
                rows.add((n, x["r"]))
    return bool(own) and len(rows) == 1


def _lost_label(tb: dict, c: dict) -> str:
    """The label of the first column over the nearest row above that has one: the one this row may have lost."""
    above = [x for x in tb.get("cells", []) if x["role"] == "value" and x["r"] < c["r"] and x.get("row_key")
             and "parent_label" not in (x.get("context_missing") or []) and x["row_key"][0] != c["row_key"][0]]
    return str(max(above, key=lambda x: x["r"])["row_key"][0]) if above else ""


def _above(tb: dict, c: dict) -> str:
    """The label above a row that has lost one, as a message names it: nothing where there is none."""
    got = _lost_label(tb, c)
    return f" (above it: \"{got[:120]}\")" if got.strip() else ""


def _parent_doubts(record: dict, rows: list) -> list:
    return [f"the row may stand under a label of the first column that it has lost{_above(r[2].tb, r[2].cell)}: given "
            "because no other row of the annex has its key"
            for r in rows if isinstance(r[2], Doubts) and "parent_label" in (r[2].cell.get("context_missing") or [])]


def _amount_rows(rows: list, match: list) -> list:
    """The matching rows without the unprinted cells of a row that prints an amount for the words asked."""
    def at(r):
        return (id(r[2].tb), r[2].cell["r"]) if isinstance(r[2], Doubts) else None
    printed = {at(r) for r in match if r[1]["type"] != "not_printed"}
    return [r for r in match if r[1]["type"] != "not_printed" or at(r) not in printed]


def _row_of(tb: dict, r: int) -> str:
    """The value cells of one row as they stand, for a refusal to quote."""
    cells = sorted((c for c in tb["cells"] if c["role"] == "value" and c["r"] == r), key=lambda c: c["c"])
    got = " | ".join(x for c in cells if (x := " ".join(str(c.get("literal", "")).split())))
    return got if len(got) <= 200 else got[:200] + "…"


def _unproven_row(record: dict, tb: dict, c: dict) -> str:
    """Why nothing is taken from the row of this cell, or "". `row_key_above`: the row has no key of its own and
    nothing shows that it goes on from the row above. `row_runs_on`: rows of that kind follow it, so the row found by
    its key may be only the first part of its item. The query language has no word for a row beyond its key (a row
    word starts a label of the key), so nothing in a query can show that the first part is the whole."""
    marks = c.get("context_missing") or []
    if not any(m in marks for m in MARKS):
        return ""
    tables = record.get("tables") or [tb]
    at = next((i for i, x in enumerate(tables) if x is tb), 0)
    if "row_key_above" not in marks and "row_runs_on" not in marks:
        if _alone(record, c):
            return ""
        return (f"the row has lost a label of the first column{_above(tb, c)}, and another row has its key: which of "
                f"them is asked is not shown; the row says \"{_row_of(tb, c['r'])}\"")
    if "row_key_above" in marks:
        above = ""
        for n in range(at, -1, -1):
            keyed = [x for x in tables[n].get("cells", []) if x["role"] == "value"
                     and any(str(k).strip() for k in x.get("row_key") or []) and (n < at or x["r"] < c["r"])]
            if keyed:
                last = max(keyed, key=lambda x: x["r"])
                above = " > ".join(str(k) for k in last["row_key"] if str(k).strip())
                break
        return (f"the row the words fit has no proven key: it stands under \"{above[:120] or '(no keyed row)'}\" and "
                f"nothing shows that it goes on from there; the row says \"{_row_of(tb, c['r'])}\"")
    follow = []
    for n in range(at, len(tables)):
        rows: dict = {}
        for x in tables[n].get("cells", []):
            if x["role"] == "value" and (n > at or x["r"] > c["r"]):
                rows.setdefault(x["r"], []).append(x)
        for r in sorted(rows):
            if not any("row_key_above" in (x.get("context_missing") or []) or x.get("row_key_from")
                       for x in rows[r]):
                break
            follow.append(_row_of(tables[n], r))
        else:
            continue
        break
    listed = "; ".join(f"\"{x[:80]}\"" for x in follow[:3]) + (f" and {len(follow) - 3} more" if len(follow) > 3 else "")
    return (f"the row found by its key (\"{_row_of(tb, c['r'])}\") may be only the first part of its item: "
            f"{len(follow) or 'other'} row(s) with no proven key of their own follow it"
            + (f": {listed}" if follow else ""))


def _cell_doubts(tb: dict, c: dict) -> list:
    """The doubts of the table and what the cell says about its own context."""
    out = list(tb.get("doubt") or [])
    # `context_hint` is raised on cells that lost nothing about as often as not: a doubt, never a refusal
    if "column" in (c.get("context_hint") or []):
        out.append("the column of this value has no name in the table")
    if "section_title" in (c.get("context_missing") or []):
        out.append("the title over this value is a picture and is not read: what it limits the value to is not known")
    if c.get("section_unsure"):
        out.append("a note stands between the title of the section and this value: the title may not reach it")
    if c.get("joined_by") == "printed_once":
        out.append(f"the amount is printed once for a group of {c.get('rs', 1)} numbered rows and read for "
                   "every row of the group")
    for key, what in (("row_key_from", "row"), ("column_from", "column")):
        if c.get(key):
            out.append(f"the {what} key of the value was taken from {str(c[key]).replace('_', ' ')}")
    return out


# the units a quantity of one kind is stated in: a price per one of them is not a price per another
FAMILIES = (("㎎", "g", "㎏", "kg", "톤"), ("㎖", "ℓ", "L", "㎘", "㎥"), ("㎡", "㎢", "㏊", "헥타르"), ("㎾", "㎿"),
            ("㎾h", "㎿h"), ("㎝", "m", "㎞"))


def _priced_per(matched: list, labels: list, query: dict) -> list:
    """The doubts about a price per unit: what the looked-up money is charged per, a price per unit left in a label of
    a bare number. A quantity of the case in another unit of the same kind refuses."""
    out = []
    if any(not any(str(x).strip() for x in row) for row in labels):
        out.append("a matching value has no row key: nothing in the table says which row it belongs to")
    for per in sorted({str(v["per"]) for v in matched if v.get("type") == "money" and v.get("per")}):
        unit = re.sub(r"^.*\d\s*", "", per).rstrip("당").strip()
        for family in FAMILIES:
            if other := [u for u in query.get("num", {}) if unit in family and u in family and u != unit]:
                raise Refuse(f"the amount is per {per} and the case states its quantity in {other[0]}: no unit is "
                             "converted")
        out.append(f"the amount is charged per {per}: the answer is for one, unless the computation multiplies it by "
                   "a quantity counted that way")
    if any(v.get("type") == "number" for v in matched) \
            and any(re.search(r"[(（]\s?[가-힣]{0,3}원\s?/", str(x)) for x in sum(labels, [])):
        out.append("a price per unit is written in a label of the row and is not read into the value")
    return out


# ---- what the table says outside its row labels ------------------------------------------------------------------
RE_RULE_SENTENCE = re.compile(r"(?:한다|않는다|아니한다|본다|없다|있다)\.")


def rule_cells(tb: dict, labels: list) -> list:
    """The sentences a table states in a cell of its own, beside the rows they are about, that govern one of the rows
    with these labels. Such a cell is the label of no value, so no row carries it: a reader of the row does not see the
    condition under which its value is taken. It governs the rows under the labels it stands under itself."""
    def flat(x) -> str:
        return " ".join(str(x).split())
    carried = {flat(k) for c in tb["cells"] if c["role"] == "value" for k in c.get("row_key") or []}
    rows = [[flat(x) for x in row] for row in labels]
    out = []
    for c in tb["cells"]:
        text = flat(c.get("literal", ""))
        if c["role"] != "key" or len(text) <= 40 or text in carried or not RE_RULE_SENTENCE.search(text):
            continue
        above = [w for w in (flat(x) for x in c.get("row_key") or []) if w != text]
        if any(row[:len(above)] == above for row in rows):
            out.append(text)
    return list(dict.fromkeys(out))


def _outside(brackets: list, nums: dict) -> bool:
    """Is a figure of the question outside the bracket the row states beside its key (`row_bracket`)? Only one
    bracket, or a lower and an upper end, is read; more are the steps of a scale and no bracket of the row. A figure is
    held against a bracket of its own unit."""
    if not nums or not 0 < len(brackets) <= 2:
        return False
    read = [cell_values.parse(str(x)) for x in brackets]
    if any(not v or v.get("type") != "range" or v.get("unit") not in nums for v in read):
        return False
    try:
        return any(not inside(v, number(nums[v["unit"]])) for v in read)
    except (Refuse, KeyError, TypeError, ValueError):
        return False


# a sanction cell that runs two entries of the source together: nothing says which of the two it states
_TERM = r"(?:[가-힣]*(?:취소|경고|폐쇄|폐쇄명령|개선명령|시정명령)|(?:조업|사용|영업|업무)(?:정지|중지)(?: ?명령)?)"
RE_RUN_TOGETHER = re.compile(rf"(?<![가-힣]){_TERM} (?!또는|및){_TERM}(?![가-힣])")
# a sanction that follows another step or holds only in some case: the words are the value, not the last measure
RE_IN_SEQUENCE = re.compile(r"(?<![가-힣])(?:후|뒤)(?![가-힣])|미 ?시정|미 ?이행|않[는으]|아니하[는면]|경우|(?<![가-힣])시(?![가-힣])|"
                            r"완료|한정")


def action_guard(word: str) -> str:
    """"run_together", "sequence", "marked" (a bullet or a heading stands before the words) or ""."""
    text = " ".join(str(word).split()).replace("명 령", "명령")
    if re.fullmatch(r"(.{2,}?) \1", text) or RE_RUN_TOGETHER.search(text):
        return "run_together"
    if RE_IN_SEQUENCE.search(text):
        return "sequence"
    return "marked" if re.match(r"[-○●ㆍ·<〈]", text) else ""


ACTION_DOUBTS = {"sequence": "the cell states a sequence or a condition with the measure: the words are the value, "
                             "whole, and not the measure they end in",
                 "marked": "the words of the cell are given as they stand, with the mark or heading before them"}


def table_rows(tb: dict, untyped: bool = False, nums: dict | None = None) -> list:
    """[(keys, value, doubt)] for every typed value cell, merged positions included. With `untyped`, the cells of a
    value column that nothing was read from stand among them."""
    cells = tb["cells"]
    typed = {}
    for c in cells:
        v = c.get("value")
        if v and v["type"] == "range" and c["role"] in ("key", "header"):
            typed[c["literal"]] = {**v, "literal": c["literal"]}
    bracket = _bracket_columns(tb)
    halves = tb.get("bracket_columns") or {}
    # laid out in halves: a value is bracketed by the column of its own half
    own = {v: x["c"] for x in halves.get("columns", []) for v in x.get("value_columns", [])} \
        if halves.get("relation") == "side_by_side" else {}
    at = {}
    for c in cells:
        if c["role"] == "value" and c["c"] in bracket:
            for r in range(c["r"], c["r"] + c["rs"]):
                at[(r, c.get("part"), c["c"])] = c
    out = []
    valued = {c["c"] for c in cells if c["role"] == "value" and c.get("value")} if untyped else set()
    read = [c for c in cells if c["role"] == "value" and c.get("value")] if untyped else []
    for c in cells:
        if c["role"] != "value" or c["c"] in bracket or _outside(c.get("row_bracket") or [], nums or {}):
            continue
        if not c.get("value"):
            if c["c"] not in valued or not str(c.get("literal", "")).strip() or any(
                    x["r"] == c["r"] and x.get("columns") == c.get("columns") and x.get("part") == c.get("part")
                    and sq(x.get("literal", "")) and sq(x["literal"]) in sq(c["literal"]) for x in read):
                continue
            c = {**c, "value": {"type": "untyped", "value": c["literal"]}}
        rps = c.get("row_keys_covered") or [c["row_key"]]
        # a merged cell that covers no named position keeps the name it was given (`column_from`)
        cps = [x for x in c.get("columns_covered") or [] if x] or [c["columns"]]
        for n, rp in enumerate(rps):
            r = c["r"] + (n if c["rs"] > 1 else 0)
            for cp in cps:
                keys = []
                for i, lab in enumerate(rp):
                    keys.append(("range", f"r{i}", typed[lab]) if lab in typed else ("is", f"r{i}", lab))
                for b in sorted(bracket):
                    if c["c"] in own and b != own[c["c"]] and b in own.values():
                        continue
                    bc = at.get((r, c.get("part"), b)) or at.get((r, None, b)) or at.get((c["r"], c.get("part"), b))
                    if bc is not None:
                        v = bc.get("value")
                        keys.append(("range", f"b{b}", {**v, "literal": bc["literal"]}) if v
                                    else ("is", f"b{b}", bc["literal"]))
                words = [x for x in cp if x not in typed]
                if words:
                    keys.append(("is", "col", " / ".join(words)))
                keys += [("range", "colr", typed[x]) for x in cp if x in typed]
                out.append((keys, c["value"], Doubts(tb, c)))
    return out


def inside(v: dict, x: Fraction) -> bool:
    lo, hi = v.get("lower"), v.get("upper")
    if lo is not None:
        a = number(lo["value"])
        if x < a or (x == a and lo["closed"] is False):
            return False
    if hi is not None:
        b = number(hi["value"])
        if x > b or (x == b and hi["closed"] is False):
            return False
    return True


# a count of violations, and the list marker a row label may carry before it ("4) 4차 이상 위반")
RE_COUNT_WORD = re.compile(r"\d+[차회]")
RE_MARKER = re.compile(r"^(?:\d+|[가-힣])[).]")
RE_SUBMARK = re.compile(r"^(?:\(?(?:\d+|[가-힣])\)|[가나다라마바사아자차카타파하]\.)")
RE_BEFORE_SUBMARK = re.compile(r"(?<=\S) (?=(?:\(?(?:\d+|[가-힣])\)|[가나다라마바사아자차카타파하]\.) )")


# a column header that is a range of percentages ("4% 이상 5% 미만"), held against a ratio of the query
_PERCENT = r"(\d+(?:\.\d+)?)\s?(?:%|퍼센트)\s?(이상|초과|이하|미만)"
RE_PERCENT_RANGE = re.compile(rf"^{_PERCENT}(?:\s?{_PERCENT})?$")


def _percent_range(text: str) -> dict | None:
    m = RE_PERCENT_RANGE.match(" ".join(text.split()))
    if not m:
        return None
    out: dict = {}
    for n, word in ((m[1], m[2]), (m[3], m[4])):
        if n:
            out["lower" if word in ("이상", "초과") else "upper"] = {"value": str(Fraction(n) / 100),
                                                                     "closed": word in ("이상", "이하")}
    return out


def _has(labels: list, word: str) -> bool:
    w = sq(word)
    if RE_SUBMARK.match(w):     # "2) 시설기준" inside a label that joins two levels ("다. … 2) 시설기준 …")
        labels = [*labels, *(part for x in labels for part in RE_BEFORE_SUBMARK.split(str(x))[1:])]
    if RE_COUNT_WORD.match(w) or re.match(r"\d", w) and not w.isdigit():     # "10퍼센트 …" after "나)"
        labels = [*labels, *(RE_MARKER.sub("", sq(x)) for x in labels)]
    return any((sq(x) == w) if w.isdigit() else sq(x).startswith(w) for x in labels)


def _has_path(labels: list, words: list) -> bool:
    """Every word starts a label; a run of consecutive words may together start one joined label."""
    if not words:
        return True
    return any(_has(labels, "".join(words[:n])) and _has_path(labels, words[n:]) for n in range(1, len(words) + 1))


def _as_text(keys: list, nums: dict) -> list:
    """Range keys the query gives no number for become text keys."""
    return [("is", k[1], k[2]["literal"]) if k[0] == "range" and k[2].get("unit") not in nums else k for k in keys]


def _fits(keys: list, query: dict) -> bool:
    rowlabels = [k[2] if k[0] == "is" else k[2]["literal"] for k in keys if k[1] not in ("col", "colr")]
    col = [p for k in keys if k[1] == "col" for p in k[2].split(" / ")]
    if not _has_path(rowlabels, query.get("row", [])):
        return False
    if not all(_has(col, w) for w in query.get("column", [])):
        return False
    nums = query.get("num", {})
    if "ratio" in nums and not all(inside(r, number(nums["ratio"])) for p in col if (r := _percent_range(p))):
        return False
    return all(inside(v, number(nums[v.get("unit")])) for kind, _, v in keys
               if kind == "range" and v.get("unit") in nums)


def _matching(rows: list, query: dict) -> tuple:
    rows = [(_as_text(k, query.get("num", {})), v, d) for k, v, d in rows]
    return rows, [r for r in rows if _fits(r[0], query)]


def _of_one_bracket(tb: dict, rows: list, query: dict) -> tuple:
    """(rows, matching rows). Bracket columns under different headers bracket the rows for different cases (one per
    kind of business, per year): a number or a row word belongs to one of them. A column word of the query that stands
    in the header of one names it; where none is named and the columns do not give the same answer, the query is
    refused and the columns are listed. Columns under the same header (a lower and an upper end) hold together."""
    bracket = _bracket_columns(tb)
    relation = (tb.get("bracket_columns") or {}).get("relation")
    if relation in ("both_ends", "side_by_side"):
        return _matching(rows, query)
    heads: dict = {}
    for c in tb["cells"]:
        if c["role"] == "value" and c["c"] in bracket:
            head = tuple(c.get("columns") or [])
            if relation == "unknown" and any(n != f"b{c['c']}" for n in heads.get(head, ())):
                head = (*head, f"column {c['c']}")          # nothing says they hold together
            heads.setdefault(head, set()).add(f"b{c['c']}")
    if len(heads) < 2:
        return _matching(rows, query)
    names = set().union(*heads.values())

    def only(chosen: list) -> list:
        keep = set().union(*(heads[h] for h in chosen))
        return [([k for k in keys if k[1] not in names - keep], v, d) for keys, v, d in rows
                if {k[1] for k in keys} & keep]
    values = [sq(" / ".join(k[2].split(" / "))) for keys, _, _ in rows for k in keys if k[1] == "col"]
    chosen, words = [], []
    for w in query.get("column", []):
        said = sq(w)
        under = [h for h in heads if any(said == sq(x) for x in h)] or [h for h in heads if said in sq(" ".join(h))]
        if len(under) == 1 and len(said) > 1 and not any(said in x for x in values):
            chosen += [h for h in under if h not in chosen]
        else:
            words.append(w)
    if chosen:
        return _matching(only(chosen), {**query, "column": words})
    joint = _matching(rows, query)
    literals = [sq(k[2]["literal"] if k[0] == "range" else k[2]) for keys, _, _ in rows for k in keys if k[1] in names]
    units = {k[2].get("unit") for keys, _, _ in rows for k in keys if k[1] in names and k[0] == "range"}
    if not (units & set(query.get("num", {}))
            or any(x.startswith(sq(w)) for w in query.get("row", []) if not sq(w).isdigit() for x in literals)):
        return joint

    def said_by(match: list) -> set:
        return {json.dumps(v, ensure_ascii=False, sort_keys=True) for _, v, _ in match}
    each = [said_by(_matching(only([h]), query)[1]) for h in heads]
    if any(got and got != said_by(joint[1]) for got in each):
        listed = " | ".join(f"\"{h[-1] if h else ''}\"" for h in heads)
        raise Refuse(f"the table brackets its rows in {len(heads)} columns and the query names none of them; name "
                     f"one in \"column\": {listed}")
    return joint


RE_INNER_ITEM = re.compile(r"(?<=\S) (?=(?:\(?(?:\d+|[가-힣])\)|[가나다라마바사아자차카타파하]\.|\d{1,2}\.) )")


def _inside_items(record: dict, query: dict, untyped: bool) -> dict:
    """No label begins with the words: they may name an item inside a label that joins an item and the ones above it.
    Taken only where exactly one row has such an item; with two, nothing fits."""
    def items(labels):
        parts = [p for x in labels for p in RE_INNER_ITEM.split(" ".join(str(x).split()))]
        return [*parts, *(re.sub(r"^(?:\d{1,2}\.|\S{1,3}\)|[가-힣]\.) ", "", p) for p in parts)]
    words = query.get("row", [])
    if not words or any(len(sq(w)) < 4 for w in words):
        return {}
    hit, seen = {}, set()
    for ti, tb in enumerate(record.get("tables", [])):
        if not all(sq(w) in sq(tb.get("section") or "") for w in query.get("section", [])):
            continue
        rows = [(k, chosen(v, query), d) for k, v, d in table_rows(tb, untyped, query.get("num"))]
        rows = _matching(rows, {**query, "row": []})[1]
        match = []
        for r in rows:
            labels = [k[2] if k[0] == "is" else k[2]["literal"] for k in r[0] if k[1] not in ("col", "colr")]
            inner = items(labels)
            if all(_has(inner, w) for w in words):
                match.append(r)
                seen.add((ti, tuple(labels)))
        if match:
            hit[ti] = (_matching([(k, chosen(v, query), d) for k, v, d in table_rows(tb, untyped, query.get("num"))],
                                 {**query, "row": []})[0], match)
    return hit if len(seen) == 1 else {}


RE_NTH_WORD = re.compile(r"(\d+) ?([차회])( ?위반)?")


def _counted_as(tb: dict, words: list) -> list:
    """The column words with "N차" written "N회", or the other way, where the table counts violations only the other
    way: both name the offence number."""
    heads = sq(json.dumps([c.get("columns") for c in tb.get("cells", [])], ensure_ascii=False))
    out = []
    for w in words:
        m = RE_NTH_WORD.fullmatch(" ".join(str(w).split()))
        other = m and {"차": "회", "회": "차"}[m[2]]
        if m and not re.search(rf"\d{m[2]}", heads) and re.search(rf"\d{other}(?:이상)?위반", heads):
            w = f"{m[1]}{other}{m[3] or ''}"
        out.append(w)
    return out


def _by_title(record: dict, query: dict) -> dict:
    """The query with a row word that is the numbered title of a table ("2. 안전인증") read as a `section` word."""
    titles = [sq(tb.get("section") or "") for tb in record.get("tables", [])]
    named = [w for w in query.get("row", []) if re.match(r"\s*\d{1,2}\.\s*[^\d\s]", str(w)) and len(sq(w)) >= 4
             and any(t.startswith(sq(w)) for t in titles)]
    rest = [w for w in query.get("row", []) if w not in named]
    if not named or not rest:
        return query
    return {**query, "row": rest, "section": [*query.get("section", []), *named]}


def find(record: dict, query: dict, untyped: bool = False) -> dict:
    """{table index: (all rows, matching rows)} of the tables with a row that fits the query."""
    hit = {}
    for ti, tb in enumerate(record.get("tables", [])):
        if not all(sq(w) in sq(tb.get("section") or "") for w in query.get("section", [])):
            continue
        asked = {**query, "column": _counted_as(tb, query["column"])} if query.get("column") else query
        rows, match = _of_one_bracket(tb, [(k, chosen(v, query), d)
                                          for k, v, d in table_rows(tb, untyped, query.get("num"))], asked)
        if match:
            hit[ti] = (rows, _amount_rows(rows, match))
    hit = hit or _inside_items(record, query, untyped)
    # the last resort; not for "action", which would give back whatever words the cell has
    if not hit and query.get("unit") != "action" and (titled := _by_title(record, query)) is not query:
        return find(record, titled, untyped)
    return hit


# ---- cell values ------------------------------------------------------------------------------------------------
def span(periods, unit: str) -> Fraction | None:
    """A suspension period in "개월" or "일"; None if there is no period, a unit is unknown, or the unit asked for is not
    one of a period."""
    if unit not in SPANS or not periods or any(p.get("unit") not in SPANS["개월"] and p.get("unit") not in SPANS["일"] for p in periods):
        return None
    return sum((number(p["value"]) * SPANS[unit][p["unit"]] for p in periods if p["unit"] in SPANS[unit]), Fraction(0))


def _scalar(kind: str, x, u, unit: str):
    """One number of a cell -> (number, unit of the cell); None for a unit that is not known."""
    if kind == "money":
        return number(x), "원"
    if kind == "rate":
        return (number(x) / RATES[u], "ratio") if u in RATES else None
    if kind == "duration" and u in SPANS.get(unit, {}):
        return number(x) * SPANS[unit][u], unit
    return number(x), u or "num"


RE_BRACKETED = re.compile(r"[(（][^()（）]*[)）]")


def _tables_fitting(record: dict, query: dict, hit: dict) -> list:
    """The tables the query could mean: those with a matching row, and those that have one once the unit a column word
    brackets ("제동초속도(㎞/h)") is left out, since another table may write the same header without it."""
    fits = list(hit)
    words = query.get("column") or []
    bare = [RE_BRACKETED.sub("", w).strip() or w for w in words]
    if bare != words and not query.get("section"):
        fits += [n for n in find(record, {**query, "column": bare}) if n not in fits]
    return sorted(fits)


def _choices(record: dict, fits: list) -> str:
    """The names of the tables a query fits, for a refusal; "" where they are one by name."""
    names = list(dict.fromkeys(x for n in fits if (x := calc_valid.name_of(record["tables"][n]))))
    if len(names) < 2:
        return ""
    titled = all(record["tables"][n].get("section") for n in fits)
    return (("; name the table in \"section\": " if titled else "; the tables are titled or headed: ") + " | ".join(f"\"{x}\"" for x in names[:8])
            + (f" and {len(names) - 8} more" if len(names) > 8 else ""))


def cell_value(v: dict, unit: str):
    """(lower, upper, unit of the cell); lower == upper unless the cell is a range; None if it cannot be said."""
    t = v["type"]
    if t == "sum_capped":            # the amount of one violation; `total_cap` holds what several may come to
        return cell_value(v["each"], unit)
    if t == "suspension":
        x = span(v.get("period"), unit)
        return None if x is None else (x, x, unit)
    if t == "range":
        lo, hi = v.get("lower"), v.get("upper")
        # an open end would be shown as a closed one, and a missing upper end cannot be shown at all
        if hi is None or hi["closed"] is False or (lo is not None and lo["closed"] is False):
            return None
        kind, u = v.get("of_kind"), v.get("unit")
        a = _scalar(kind, lo["value"] if lo else 0, u, unit)
        b = _scalar(kind, hi["value"], u, unit)
        return None if a is None or b is None else (a[0], b[0], b[1])
    if t in ("money", "rate", "duration", "quantity", "number"):
        got = _scalar(t, v["value"], v.get("unit"), unit)
        return None if got is None else (got[0], got[0], got[1])
    return None


# ---- the lookup (as Lawlean.Effect.Table.lookup) ---------------------------------------------------------------
def _holds(key: tuple, facts: dict) -> bool | None:
    kind, name, v = key
    x = facts.get(name)
    if kind == "is":
        return x == v if isinstance(x, str) else None
    return inside(v, x) if isinstance(x, Fraction) else None


def lookup(rows: list, facts: dict, unit: str, ref: str) -> Fraction:
    """rows [(keys, value, unit of the cell)] -> the one value left by the facts."""
    live = [r for r in rows if all(_holds(k, facts) is not False for k in r[0])]
    need = sorted({k[1] for r in live for k in r[0] if _holds(k, facts) is None})
    if need:
        raise Refuse(f"the query does not fix {', '.join(need)} of {ref}")
    if not live:
        raise Refuse(f"no row of {ref} applies")
    if len(live) > 1:
        raise Refuse(f"more than one row of {ref} applies")
    if live[0][2] != unit:
        raise Refuse(f"the cell of {ref} is in {live[0][2]}, not {unit}" + (
            "; it is a bare number and no heading names what it counts: ask it as \"num\""
            if live[0][2] == "num" else ""))
    return live[0][1]


# ---- computed cells ---------------------------------------------------------------------------------------------
def _date_range(v: dict, year: int) -> str:
    """The two days of a period that falls in the given year."""
    def day(side, last):
        y, m, d = year + side["year_after"], side["month"], side["day"]
        if d == "end" or d is None and last:
            d = calendar.monthrange(y, m)[1]
        return f"{y:04d}-{m:02d}-{d or 1:02d}"
    return day(v["from"], False) + ".." + day(v["to"], True)


def _parts(v: dict, query: dict, unit: str) -> tuple:
    """(shape, {name: number}) of a computed value."""
    t = v["type"]
    if t == "product":
        cap, floor = v.get("cap"), v.get("floor")
        if unit == "원":
            if "of" not in query:
                raise Refuse(f"product: needs the amount or count of '{v['of']}'")
        elif unit != "ratio" or v.get("unit") or cap or floor:
            raise Refuse(f"product of '{v['of']}': not a {unit}")
        got = {"f": number(v["factor"]), **({"cap": number(cap)} if cap else {}),
               **({"floor": number(floor)} if floor else {})}
        return ("product", v["of"] if unit == "원" else None, bool(v.get("at_most")), tuple(sorted(got))), got
    if t == "per_unit":
        if unit != "원" or "of" not in query:
            raise Refuse(f"per_unit: needs the quantity of '{v['of']}' as \"of\" and gives money")
        return ("per_unit", v["of"]), {"f": number(v["factor"])}
    if t == "stepped":
        if unit != "원" or "of" not in query:
            raise Refuse("stepped: needs the count of days as \"of\" and gives money")
        got = {"base": number(v["base"]), "from": number(v["from_day"]), "per": number(v["per_day"]),
               **({"cap": number(v["cap"])} if v.get("cap") else {})}
        return ("stepped", tuple(sorted(got))), got
    if t == "linear":
        if unit != "원" or "of" not in query:
            raise Refuse(f"linear: needs the amount of '{v['of']}' and gives money")
        return ("linear", v["of"]), {"base": number(v["base"]), "over": number(v["over"]), "f": number(v["factor"])}
    if t == "shares":
        rate = {x["of"]: x["rate"] for x in v["shares"]}.get(query.get("share"))
        if rate is None:
            raise Refuse("shares: name one of " + ", ".join(x["of"] for x in v["shares"]))
        if unit == "원" and "of" not in query or unit not in ("원", "ratio"):
            raise Refuse("shares: needs the total for an amount")
        return ("shares", unit), {"f": number(rate) / 100}
    raise Refuse(f"period: asked as {unit}, only as words or with a year as 날짜")


def _computed(rows: list, pool: list, query: dict, unit: str, facts: dict, pad, ref: str) -> tuple:
    shapes = {_parts(r[1], query, unit)[0] for r in pool}
    if len(shapes) != 1:
        raise Refuse("rows of different formulas fit")
    shape = shapes.pop()
    same_kind = []
    for keys, v, _ in rows:
        try:
            got = _parts(v, query, unit) if v["type"] == shape[0] else None
        except Refuse:
            got = None
        if got is not None and got[0] == shape:
            same_kind.append((pad(keys), got[1]))

    def tab(name: str) -> Fraction:
        return lookup([(k, p[name], unit) for k, p in same_kind], facts, unit, ref)
    of = number(query["of"]) if "of" in query else None
    if shape[0] == "per_unit":
        return of * tab("f"), of * tab("f")
    if shape[0] == "stepped":
        start = tab("from")
        if of < start - 1:
            raise Refuse(f"stepped: the formula starts at day {show(start)}, the count is under it")
        x = tab("base") + max(Fraction(0), of - start + 1) * tab("per")
        if "cap" in shape[1]:
            x = min(x, tab("cap"))
        return x, x
    if shape[0] == "linear":
        over = tab("over")
        if of < over:
            raise Refuse("the amount is under the sum the formula starts from")
        x = tab("base") + (of - over) * tab("f")
        return x, x
    x = of * tab("f") if unit == "원" else tab("f")
    if shape[0] == "product":
        if "floor" in shape[3]:
            x = max(x, tab("floor"))
        if "cap" in shape[3]:
            x = min(x, tab("cap"))
        if shape[2]:                                    # "… 이하": discretion from 0 up to the product
            return Fraction(0), x
    return x, x


# ---- one lookup of a query --------------------------------------------------------------------------------------
def _signature(v: dict, unit: str, units: tuple) -> str:
    if unit == "action":
        return json.dumps([v.get("value") if v["type"] in WORDS else v.get("action"),
                           period_words(v)], ensure_ascii=False)
    if v["type"] in COMPUTED or v["type"] not in PLAIN:
        kept = {k: x for k, x in v.items() if k != "value"} if v["type"] in ("product", "linear") else v
        return json.dumps(kept, ensure_ascii=False, sort_keys=True)
    return str([cell_value(v, u) for u in units])


RE_BRACKET_WORDS = re.compile(r"\d[^/]{0,20}?(?:이상|초과|이하|미만)")
# one "sanction" that is two, typed together: "경고 영업정지 10일", "등록취소 또는 사업정지"
RE_GLUED = re.compile(r"(?:경고|주의|시정명령|개선명령|시정권고).|(?:취소|폐쇄).*정지")


def _below_bands(record: dict, query: dict) -> str:
    """Why `num` picked nothing: it lies below every band of the table. "" if that is not so."""
    for unit, given in (query.get("num") or {}).items():
        lowest = []
        for tb in record.get("tables", []):
            for keys, _, _ in table_rows(tb):
                bands = [k[2] for k in keys if k[0] == "range" and k[2].get("unit") == unit]
                if any(not b.get("lower") for b in bands):
                    return ""
                lowest += [(number(b["lower"]["value"]), not b["lower"].get("closed"), b["literal"]) for b in bands]
        if lowest:
            floor, above, words = min(lowest)
            if number(given) < floor or above and number(given) == floor:
                return (f"; {show(number(given))}{unit} lies below the lowest band of the table (\"{words}\") and the "
                        "annex does not say what applies below it")
    return ""


def _unread_brackets(record: dict, query: dict) -> str:
    """Why `num` picked nothing: the annex has bracket labels that were kept as words. "" if that is not so."""
    if not query.get("num"):
        return ""
    for tb in record.get("tables", []):
        for keys, _, _ in table_rows(tb):
            for k in keys:
                if k[0] == "is" and k[1] != "col" and RE_BRACKET_WORDS.search(str(k[2])):
                    return (f"; the bracket labels (such as \"{' '.join(str(k[2]).split())[:40]}\") were not read as "
                            "ranges, so num cannot pick one")
    return ""


def period_words(v: dict) -> str:
    """The period of a suspension cell as words ("3개월", "1개월 15일"); "" for another cell."""
    if v.get("type") != "suspension":
        return ""
    return " ".join(f"{p.get('value')}{p.get('unit')}" for p in v.get("period") or [])


def _per_bracket(pool: list, labels: list) -> str:
    """The quantity of a rate per unit that is also the quantity its rows are bracketed by ("1GB당 10원" in the row
    "100GB 이상 ～ 1TB 미만"): the cell does not say whether it is charged on the whole or on the part above the floor."""
    for _, v, _ in pool:
        unit = re.sub(r"^.*\d\s*", "", str(v.get("per") or "")).strip()
        if unit and any(re.search(rf"\d\s*{re.escape(unit)}\s*(?:이상|초과|이하|미만)", str(x)) for x in sum(labels, [])):
            return unit
    return ""


def _summed(query: dict) -> dict:
    """A number of the query given as a list is the sum of the amounts the case states; {"average": [...]} is their
    mean."""
    def total(x):
        if isinstance(x, dict) and set(x) == {"average"} and isinstance(x["average"], list):
            if not x["average"]:
                raise Refuse("an empty list of amounts")
            return show(sum((number(y) for y in x["average"]), Fraction(0)) / len(x["average"]))
        if not isinstance(x, list):
            return x
        if not x:
            raise Refuse("an empty list of amounts")
        return show(sum((number(y) for y in x), Fraction(0)))
    out = dict(query)
    if "of" in out:
        out["of"] = total(out["of"])
    if isinstance(out.get("num"), dict):
        out["num"] = {k: total(x) for k, x in out["num"].items()}
    return out


def _carried_on(record: dict, query: dict) -> dict | None:
    """A scale that a note carries on past the table ("5% 이상인 경우에는 초과 1%마다 … 3일씩 가산"): the value of the
    last column below the point, with the addition for each step over it."""
    nums = query.get("num", {})
    given = nums.get("%") if "%" in nums else number(nums["ratio"]) * 100 if "ratio" in nums else None
    for note in record.get("beyond_table") or []:
        if given is None or note.get("unit") != "%" or query.get("unit") != note.get("add_unit") \
                or number(given) < number(note["from"]):
            continue
        steps = (number(given) - number(note["from"])) / number(note["every"])
        if steps.denominator != 1 and not note.get("round_up"):
            raise Refuse(f"the table is carried on per whole step (\"{note['source']}\") and how a part of one counts "
                         "is not said")
        under = {k: x for k, x in nums.items() if k != "ratio"}
        under["%"] = show(number(note["from"]) - Fraction(1, 10 ** 6))
        try:
            got = resolve({**record, "beyond_table": []}, {**query, "num": under})
        except Refuse:
            continue
        more = -(-steps.numerator // steps.denominator) * number(note["add"])
        got["value"] = tuple(None if x is None else x + more for x in got["value"])
        got["doubts"] = sorted({*got["doubts"], f"past the table: \"{note['source']}\""})
        return got
    return None


RE_PER_IN_LABEL = re.compile(r"원\s*/\s*[^\s,)\]]+")


def _left_out(out: dict, rows: list) -> list:
    """What the table says about a value and its cell does not hold: named, so that the value is not read as bare."""
    said = []
    labels = [str(k[2] if k[0] == "is" else k[2]["literal"]) for keys in rows for k in keys if k[1].startswith("r")]
    if any(not x.strip() for x in labels):
        said.append("a label of the looked-up row is empty: what tells this row from the others is not read")
    if per := next((m[0] for x in labels if (m := RE_PER_IN_LABEL.search(x))), None):
        said.append(f"a label of the row says \"{per}\": the amount may be for one unit of it")
    for v in out["matched"]:
        if v.get("type") == "number" and not v.get("unit"):
            said.append("the cell states a number with no unit: the unit is not read from the table")
        for end in (v, v.get("upper") or {}, v.get("lower") or {}):
            if step := end.get("in_steps"):
                said.append(f"granted in steps: each for a term of {step.get('value')}{step.get('unit')} "
                            f"({step.get('word')}), the value is the total")
                break
    return said


def resolve(record: dict, query: dict) -> dict:
    """One lookup: {"value": (lo, hi) | str | {"mo": …, "day": …}, "doubts": […], "table": index}; raises Refuse."""
    query = _summed(query)
    unit = query.get("unit")
    if unit not in UNITS:
        raise Refuse(f"unknown unit {unit!r}")
    if unit == "susp":
        matched = [r for _, m in find(record, query).values() for r in m]
        if matched and all(r[1]["type"] == "duration" for r in matched):     # a bare duration: months, or days
            zero = (Fraction(0), Fraction(0))
            days = {r[1].get("unit") for r in matched} == {"일"}
            got = resolve(record, {**query, "unit": "일" if days else "개월"})
            return {**got, "value": {"mo": zero, "day": got["value"]} if days
                    else {"mo": got["value"], "day": zero}}
    hit = find(record, query)
    if not hit:
        if unit not in CURRENCY and (got := _carried_on(record, query) or _text_cell(record, query)):
            if isinstance(n := got.get("table"), int) and got.get("kinds") != ["text"]:
                calc_valid.seen(record["tables"][n], None)
            return got
        if not record.get("tables"):
            raise Refuse("no row fits: the annex has no table, and only rows of tables are looked up"
                         + _in_words(record, query))
        raise Refuse("no row fits" + (_below_bands(record, query) or _unread_brackets(record, query))
                     + _in_words(record, query))
    if unread := next((r[1] for _, m in find(record, query, True).values() for r in m if r[1]["type"] == "untyped"),
                      None):
        raise Refuse(f"the words also fit a cell nothing was read from (\"{str(unread['value'])[:60]}\"): the answer "
                     "is not taken from the other rows")
    if blank := next((r for _, m in hit.values() for r in m if r[1]["type"] == "not_printed"), None):
        stands = _row_of(blank[2].tb, blank[2].cell["r"])
        raise Refuse("the amount is not printed in this row: \""
                     + " > ".join(str(k) for k in blank[2].cell.get("row_key") or [])[:200] + "\""
                     + (f", whose other cells say \"{stands}\"" if stands.strip(" |") else ", with no other value"))
    minimum = None
    if query.get("_minimum"):
        hit, minimum = _minimums(hit)
    if unit in QUANTITY:
        hit = _counted(hit, unit, str(record.get("title") or ""))
    every = [r for _, m in hit.values() for r in m]
    units = ("개월", "일") if unit == "susp" else (unit,)
    fits = _tables_fitting(record, query, hit)
    ti = next(iter(hit))
    rows, match = hit[ti]
    signatures = {_signature(r[1], unit, units) for r in every}
    longer = ""
    if len(signatures) > 1 and (exact := _exact(hit, query)):
        only = [r for _, m in exact.values() for r in m]
        if len(found := {_signature(r[1], unit, units) for r in only}) == 1:
            left = dict.fromkeys(str(r[2].cell.get("row_key", [""])[-1]) for r in every
                                 if isinstance(r[2], Doubts) and not any(r is x for x in only))
            longer = ("a row is named exactly as asked and is taken; rows whose labels only begin so are left out: "
                      + ", ".join(list(left)[:5]))
            hit, every, signatures = exact, only, found
            ti = next(iter(hit))
            rows, match = hit[ti]
    same = len(signatures) == 1
    if not same:
        raise Refuse(f"{len(signatures)} values fit" + (f" in {len(hit)} tables" if len(hit) > 1 else "")
                     + _choices(record, fits) + _unread_brackets(record, query))
    # one value, but more than one table could be meant: it is not picked by how a header happens to be written
    if len({x for n in fits if (x := calc_valid.name_of(record["tables"][n]))}) > 1:
        raise Refuse(f"the query fits rows of {len(fits)} tables" + _choices(record, fits))
    if why := next((w for r in every if isinstance(r[2], Doubts) and (w := _unproven_row(record, r[2].tb, r[2].cell))),
                   None):
        raise Refuse(why)
    # the lines of several cells of the row were left unpaired: none of the figures of such a cell is the answer alone
    if left := next((r[2].cell for r in every if isinstance(r[2], Doubts) and r[2].cell.get("unpaired_lines")), None):
        raise Refuse(f"the cell lists {left['unpaired_lines']} lines that were not paired with the lines beside them "
                     f"(\"{left.get('literal', '')[:120]}\"): none of them is stated alone")
    # the reader marked that the unit of the figure is stated somewhere it was not taken from
    if lost := next((r[2].cell for r in every if isinstance(r[2], Doubts) and r[1]["type"] not in WORDS
                     and "unit" in (r[2].cell.get("context_missing") or [])), None):
        raise Refuse(f"the unit of the figure is stated outside the cell and was not read "
                     f"(\"{str(lost.get('literal', ''))[:80]}\"): the number alone is not the answer")
    # the title over the value is a picture: which of several alike tables is the one asked about cannot be told
    if any(isinstance(r[2], Doubts) and _unnamed_section(record, r[2].tb, r[2].cell) for r in every):
        raise Refuse("the title over this value is a picture and is not read, and another table of the annex has the "
                     "same row or columns: which section the value belongs to is not established")
    pool = match
    if unit in CURRENCY or any(_foreign(r[1]) for r in every):
        return _in_currency(record, query, hit, every, unit)
    for v in (r[1] for r in pool):
        if v["type"] == "at_cost":
            raise Refuse(f"at_cost: actual cost, capped at {v.get('cap')}; the amount is not in the annex")
        if v["type"] == "by_case":
            raise ByCase([c["case"] for c in v["cases"]])
        if v["type"] in TWO and unit != "action":
            raise Refuse(f"the cell names several sanctions (\"{v.get('value')}\"): {TWO[v['type']]}: ask it as \"action\"")
        if v["type"] in UNNUMBERED and unit != "action":
            raise Refuse(f"\"{v.get('value')}\": {UNNUMBERED[v['type']]}")
        if v["type"] == "action" and action_guard(v.get("value") or "") == "run_together":
            raise Refuse(f"the cell runs two entries together (\"{v.get('value')}\"): which of them it states is not "
                         "said")
        if v["type"] == "suspension" and RE_GLUED.search(str(v.get("action"))):
            raise Refuse(f"the cell is typed as one sanction \"{v.get('action')}\" and is two: it is not read yet")
        if v["type"] not in PLAIN + COMPUTED + tuple(TWO) + tuple(UNNUMBERED):
            raise Refuse(f"unknown value type {v['type']}")
    calc = False
    if unit not in ("action", "susp") and any(r[1]["type"] in COMPUTED for r in pool):
        if unit == "날짜":
            if any(r[1]["type"] != "period" for r in pool) or "year" not in query:
                raise Refuse("period: needs a year")
        elif any(r[1]["type"] not in COMPUTED for r in pool):
            raise Refuse("plain and computed values both fit")
        else:
            calc = True
    if unit == "날짜" and any(r[1]["type"] != "period" for r in pool):
        raise Refuse("not a period")
    if unit not in ("action", "날짜") and not calc:
        asked = [r[1] for r in pool if unit != "susp" or r[1]["type"] == "suspension"]
        bad = next((v for v in asked for u in units if cell_value(v, u) is None), None)
        if bad is not None:
            raise Refuse(f"value cannot be said: {bad['type']} {json.dumps(bad, ensure_ascii=False)[:90]}")
        if unit == "susp" and not asked:
            raise Refuse("no suspension period in the matching cells")
    depth = max(sum(1 for k in r[0] if k[1].startswith("r")) for r in rows)

    def pad(keys):
        have = {k[1] for k in keys}
        return keys + [("is", f"r{i}", "") for i in range(depth) if f"r{i}" not in have]
    facts: dict = {}
    nums = query.get("num", {})
    for kind, name, v in pad(match[0][0]):
        if kind == "range":
            if v.get("unit") in nums:
                facts[name] = number(nums[v.get("unit")])
        elif all(any(k[1] == name and k[2] == v for k in pad(r[0])) for r in pool):
            facts[name] = v
    doubts = sorted({*(d for _, _, dd in match for d in (dd or [])), *([longer] if longer else []),
                     *(d for r in every if (d := _taken_over(r[1]))),
                     *(d for r in every if isinstance(r[2], Doubts) and (d := _marked(r[2].cell)))})
    for r in every:
        if isinstance(r[2], Doubts):
            calc_valid.seen(r[2].tb, r[2].cell)
    out = {"doubts": doubts, "table": ti, "matched": [r[1] for r in every], "period": "",
           "labels": [[k[2] if k[0] == "is" else k[2]["literal"] for k in r[0] if k[1].startswith("r")]
                      for r in (x for _, m in hit.values() for x in m)],
           "actions": sorted({r[1].get("action") or "" for r in pool if r[1]["type"] == "suspension"}),
           "kinds": sorted({r[1]["type"] for r in pool})}
    # what is written about the looked-up rows: their labels, column headers and section titles (`calc_except`)
    notes = [str(record["tables"][n].get("section") or "") for n in hit]
    for keys, _, _ in (x for _, m in hit.values() for x in m):
        notes += calc_except.own([k[2] if k[0] == "is" else k[2]["literal"] for k in keys if k[1].startswith("r")])
        notes += [p for k in keys if not k[1].startswith("r")
                  for p in (k[2].split(" / ") if k[1] == "col" else [k[2] if k[0] == "is" else k[2]["literal"]])]
    out["notes"] = [n for n in dict.fromkeys(notes) if n]
    out["doubts"] = sorted({*out["doubts"], *_left_out(out, [keys for _, m in hit.values() for keys, _, _ in m])})
    out["doubts"] = sorted({*out["doubts"], *_priced_per(out["matched"], out["labels"], query)})
    out["doubts"] = sorted({*out["doubts"], *(ACTION_DOUBTS[g] for r in pool if r[1]["type"] == "action"
                                              if (g := action_guard(r[1].get("value") or "")))})
    out["rule_cells"] = [x for n, (_, m) in hit.items() for x in rule_cells(
        record["tables"][n], [[k[2] if k[0] == "is" else k[2]["literal"] for k in keys if k[1].startswith("r")]
                              for keys, _, _ in m])]
    out["doubts"] = sorted({*out["doubts"], *(f"the table states a sentence in a cell of its own, over this row, that "
                                              f"is not applied: \"{x[:200]}\"" for x in out["rule_cells"])})
    out["doubts"] = sorted({*out["doubts"], *_parent_doubts(record, every)})
    out["per_bracket"] = _per_bracket(pool, out["labels"])
    out["conditions"] = _open_conditions(every, nums)
    if minimum:
        out["doubts"] = sorted({*out["doubts"], f"the minimum required is read from \"{minimum}\""})
    out["row_tables"] = [n for n, (_, m) in hit.items() for _ in m]    # the table of each of `labels`
    ref = f"{record['id']}#{ti}"

    if unit in ("action", "날짜"):
        out["value"], out["period"] = _word(rows, match, query, unit, facts, pad, ref)
        return out
    if calc:
        out["value"] = _computed(rows, pool, query, unit, facts, pad, ref)
        return out
    values = {}
    for u in units:
        two = unit != "susp" and any(r[1]["type"] == "range" for r in pool)
        ends = []
        for side in (0, 1) if two else (0,):
            body = []
            for keys, v, _ in rows:
                if unit == "susp" and v["type"] != "suspension" or v["type"] not in PLAIN:
                    continue
                if v["type"] == "range" and not two:            # a range is never written as one number
                    continue
                got = cell_value(v, u)
                if got is not None:
                    body.append((pad(keys), got[side], got[2]))
            ends.append(lookup(body, facts, u, ref))
        values[u] = (ends[0], ends[-1])
    out["value"] = {"mo": values["개월"], "day": values["일"]} if unit == "susp" else values[unit]
    return out


# where a unit came from when neither the cell nor its column header writes it (`unit_from` of the tables)
UNIT_PLACES = {"title": "the title of the table", "caption": "the lines above the table",
               "caption_uniform": "the lines above the table", "row": "the row label"}


def _taken_over(v: dict) -> str:
    """The doubt of a figure whose unit is taken over from elsewhere, with the words it was taken from; else ""."""
    said = v.get("unit_from") or {}
    if said.get("source") not in UNIT_PLACES:
        return ""
    return (f"the unit is not written in the cell or its column header: it is taken over from "
            f"{UNIT_PLACES[said['source']]} (\"{str(said.get('text', ''))[:80]}\")")


def _marked(cell: dict) -> str:
    """The doubt of a figure that carries the mark of a note (`footnotes` of the tables)."""
    marks = cell.get("footnotes")
    if not marks:
        return ""
    return (f"the cell carries the mark of note {', '.join(map(str, marks))} (\"{str(cell.get('literal', ''))[:40]}\"): "
            "the note may limit or change the figure and is not applied")


def _unnamed_section(record: dict, table: dict, cell: dict) -> bool:
    """A cell whose section title was not read, in an annex where another table has a value with its row labels or
    its columns: more than one section could hold the row."""
    if "section_title" not in (cell.get("context_missing") or []):
        return False
    return any((cell.get("row_key") and x.get("row_key") == cell["row_key"])
               or (cell.get("columns") and x.get("columns") == cell["columns"])
               for t in record.get("tables") or [] if t is not table and t != table
               for x in t.get("cells") or [] if x.get("role") == "value")


def _foreign(v: dict) -> bool:
    return "foreign_money" in (v.get("type"), v.get("of_kind"))


def _in_currency(record: dict, query: dict, hit: dict, every: list, unit: str) -> dict:
    """An amount in a foreign currency, asked in that currency: the figure of the cell, no general rule, no
    conversion. A currency the table does not establish is never taken for the one asked."""
    if not all(r[1]["type"] == "foreign_money" for r in every):
        raise Refuse("the matching cells are not all single amounts in a foreign currency"
                     + (f": {unit} is not answered from them" if unit in CURRENCY else ""))
    said = {}
    for r in every:
        v, cell = r[1], r[2].cell if isinstance(r[2], Doubts) else {}
        if not v.get("currency") or "currency" in (cell.get("context_missing") or []):
            raise Refuse(f"the amount is in a foreign currency (\"{v.get('unit')}\") and which currency is not "
                         f"established: \"{str(cell.get('literal', ''))[:80]}\" is not said to be {unit}")
        said[(number(v["value"]), v["currency"])] = v
    codes = sorted({c for _, c in said})
    if unit not in CURRENCY or codes != [CURRENCY[unit]]:
        raise Refuse(f"the amount is in {', '.join(codes)}, not {unit}: it is not converted, ask it in its currency")
    if len(said) > 1:
        raise Refuse(f"{len(said)} values fit")
    (amount, code), = said
    ti = next(iter(hit))
    labels = [[k[2] if k[0] == "is" else k[2]["literal"] for k in r[0] if k[1].startswith("r")]
              for r in (x for _, m in hit.values() for x in m)]
    doubts = {d for _, m in hit.values() for _, _, dd in m for d in (dd or [])}
    doubts |= {d for r in every if (d := _taken_over(r[1]))}
    for r in every:
        if isinstance(r[2], Doubts):
            calc_valid.seen(r[2].tb, r[2].cell)
    return {"value": (amount, amount), "currency": code, "table": ti, "labels": labels,
            "doubts": sorted(doubts)}


def _exact(hit: dict, query: dict) -> dict:
    """The matching rows that have a label equal to every row word of the query, where some are only longer."""
    words = [sq(w) for w in query.get("row", [])]

    def named(r) -> bool:
        labels = [k[2] if k[0] == "is" else k[2]["literal"] for k in r[0] if k[1].startswith("r")]
        have = {sq(x) for x in labels} | {sq(RE_MARKER.sub("", str(x).strip())) for x in labels}
        return all(w in have for w in words)
    out = {t: (rows, [r for r in m if named(r)]) for t, (rows, m) in hit.items()}
    return {t: v for t, v in out.items() if v[1]} if words else {}


def _minimums(hit: dict) -> tuple:
    """A requirement stated as "5천만원 이상" asked for as the amount of a shortfall: the minimum is its lower bound.
    Only where every matching cell is money, closed below ("이상") and open above. (the rows, the cell's words)"""
    def bound(v: dict) -> bool:
        lo = v.get("lower") or {}
        return v["type"] == "range" and v.get("of_kind") == "money" and v.get("upper") is None \
            and lo.get("closed") is True and lo.get("word") == "이상"
    values = [r[1] for _, m in hit.values() for r in m]
    if not values or not all(map(bound, values)):
        return hit, None

    def turn(r):
        return (r[0], {"type": "money", "value": r[1]["lower"]["value"], "unit": "원"}, *r[2:])
    said = f"{show(number(values[0]['lower']['value']))}원 이상"
    return {t: ([turn(r) for r in rows], [turn(r) for r in m]) for t, (rows, m) in hit.items()}, said


def _counted(hit: dict, unit: str, title: str) -> dict:
    """A bare number whose column heading names what is counted ("추출 개수", "지점(마리)"), or under a title that
    states the unit, is in that unit."""
    named = re.compile(rf"(?:\(|단위 ?: ?){re.escape(unit)}\)|(?<![가-힣]){re.escape(unit)} ?수(?= ?(?:$|\())")
    stated_ = re.compile(rf"단위 ?: ?{re.escape(unit)}\)")

    def bare(v: dict) -> bool:
        return v["type"] == "number" and not v.get("unit")
    rows = [r for _, m in hit.values() for r in m]
    if not rows or not all(bare(v) and (stated_.search(title) or any(
            k[1] == "col" and named.search(str(k[2]).split(" / ")[-1]) for k in keys)) for keys, v, _ in rows):
        return hit

    def turn(r):
        return (r[0], {**r[1], "type": "quantity", "unit": unit}, *r[2:]) if bare(r[1]) else r
    return {t: ([turn(r) for r in every], [turn(r) for r in m]) for t, (every, m) in hit.items()}


def _open_conditions(rows: list, nums: dict) -> list:
    """The conditions the matching cells state beside their value and no bracket of the row has tested."""
    out = []
    for keys, v, _ in rows:
        said = v.get("condition")
        if said and not any(k[0] == "range" and k[2].get("literal") == said and k[2].get("unit") in nums for k in keys):
            out.append(said)
    return list(dict.fromkeys(out))


RE_LETTERS = re.compile(r"[가-힣A-Za-z]{2}")
# where a block of prose goes on to its next sentence or numbered item
RE_ITEM_BREAK = re.compile(r"\n|(?<=다\.) +|(?<!제) (?=(?:\d{1,2}|[가-하])\. |[①-⑳])")


def _in_words(record: dict, query: dict) -> str:
    """What a refusal for "no row fits" adds where the annex answers in words: nothing is read from them here, and the
    cell or the sentence is named only where exactly one fits the words of the query."""
    words = query.get("row", [])
    found, stuck = [], False
    for tb in record.get("tables", []):
        if not all(sq(w) in sq(tb.get("section") or "") for w in query.get("section", [])) \
                or tb.get("doubt") and _in_strips(tb):
            continue
        for c in tb.get("cells", []):
            if c["role"] != "value" or c.get("value"):
                continue
            keys = [("is", f"r{i}", x) for i, x in enumerate(c.get("row_key") or [])]
            keys += [("is", "col", " / ".join(c.get("columns") or []))]
            if (words or query.get("column")) and _fits(keys, query):
                if "footnote" in (c.get("context_missing") or []):   # its words are not quoted as a figure
                    stuck = True
                    continue
                found.append(" ".join(str(c.get("literal", "")).split()))
    if stuck:
        return ("; a cell that fits carries the mark of a note stuck to its figure, which is not separated: the figure "
                "is not given")
    head = "; the annex answers this in words, and no value or answer is read from them"
    if found:
        return (f"{head}; the one cell that fits says \"{found[0][:300]}\"" if len(found) == 1
                else f"{head}; {len(found)} cells of words fit") if query.get("unit") == "action" or len(found) == 1 else ""
    if query.get("unit") != "action":
        return ""
    if not record.get("tables") and words:
        lines = [line for key in ("general_rules", "notes", "other_text") for e in record.get(key) or []
                 for line in RE_ITEM_BREAK.split(str(e.get("text", "") if isinstance(e, dict) else e))
                 if all(sq(w) in sq(line) for w in words)]
        if len(lines) == 1 and len(line := " ".join(lines[0].split())) <= 300:   # longer is a block, not a sentence
            return f"{head}; the one sentence or item of the annex with these words is \"{line}\""
    return head


def _runs_on(tb: dict, c: dict) -> bool:
    """Do rows with no key of their own stand under the row of this cell (a table broken over pages)? What they say
    may belong to it, so the one cell is not the whole answer."""
    below: dict = {}
    for x in tb["cells"]:
        if x["role"] == "value" and x["r"] > c["r"]:
            below.setdefault(x["r"], []).append(x)
    return bool(below) and not any(str(k).strip() for x in below[min(below)] for k in x.get("row_key") or [])


def _one_entry(text: str) -> bool:
    """Is the cell one short entry (a mark, a name, one sentence), not a list of several?"""
    return len(text) <= 60 and not re.search(r"(?:^|\s)(?:\d+\)|[가-하]\)|\(\d+\)|[①-⑳])", text)


def _in_strips(tb: dict) -> bool:
    """Does a column name come back further on in the header? Then strips may stand side by side, and a row key of the
    first strip says nothing about the cells of the others."""
    for row in tb.get("header") or []:
        names = [sq(str(x)) for x in row]
        runs = [x for n, x in enumerate(names) if x and (not n or names[n - 1] != x)]
        if len(runs) != len(set(runs)):
            return True
    return False


def _text_cell(record: dict, query: dict) -> dict | None:
    """A cell of words nothing typed, given as it stands: asked for as words ("action"), with a row and a column named,
    where exactly one cell of the annex fits both. A mark (○), a cell that only repeats the label of its row, or a cell
    of a table or row with a doubt about what belongs to what says nothing on its own and is not given."""
    if query.get("unit") != "action" or not query.get("row") or not query.get("column") or query.get("num"):
        return None
    found = []
    for ti, tb in enumerate(record.get("tables", [])):
        if not all(sq(w) in sq(tb.get("section") or "") for w in query.get("section", [])):
            continue
        for c in tb["cells"]:
            if c["role"] != "value" or c.get("value"):
                continue
            keys = [("is", f"r{i}", x) for i, x in enumerate(c.get("row_key") or [])]
            keys += [("is", "col", " / ".join(c.get("columns") or []))]
            if _fits(keys, query):
                found.append((ti, tb, c))
    if len(found) != 1:
        return None
    ti, tb, c = found[0]
    text = " ".join(str(c.get("literal", "")).split())
    labels = [str(x) for x in c.get("row_key") or []]
    # one capital under a column of grades is the grade; elsewhere it may be a mark
    grade = re.fullmatch("[A-Z]", text) and any("등급" in str(x) for x in c.get("columns") or [])
    if not (RE_LETTERS.search(text) or grade) or "⟦" in text or any(sq(text) in sq(x) or sq(x) in sq(text) for x in labels) \
            or set(tb.get("doubt") or []) - {"keys_unproven"} or c.get("section_unsure") \
            or tb.get("doubt") and (not tb.get("header") or _in_strips(tb) or not _one_entry(text)):
        return None
    if why := _unproven_row(record, tb, c):
        raise Refuse(why)
    if c.get("context_missing") or _runs_on(tb, c):
        return None
    calc_valid.seen(tb, c)
    notes = [str(tb.get("section") or ""), *calc_except.own(labels), *(c.get("columns") or [])]
    cells = rule_cells(tb, [labels])
    doubts = [*_cell_doubts(tb, c), "the answer is the text of one cell as it stands: nothing was read from it as a "
              "value", *(f"the table states a sentence in a cell of its own, over this row, that is not applied: "
                         f"\"{x[:200]}\"" for x in cells)]
    return {"value": text, "period": "", "doubts": sorted(set(doubts)), "table": ti,
            "matched": [{"type": "text", "value": text}], "labels": [labels], "row_tables": [ti], "actions": [],
            "kinds": ["text"], "notes": [n for n in notes if n], "per_bracket": "", "rule_cells": cells}


def _word(rows, match, query, unit, facts, pad, ref) -> tuple[str, str]:
    """An action or a period as words: every row that shares the first row label and is not excluded by the facts must
    be decided, and those that hold must say the same."""
    said, open_keys, plain = set(), set(), set()
    first = match[0][0]
    for keys, v, d in rows:
        if unit == "날짜":
            word = _date_range(v, int(number(query["year"]))) if v["type"] == "period" else None
        else:
            word = (v.get("value") if v["type"] in WORDS
                    else v.get("action") if v["type"] == "suspension" else None)
        # a figure asked for as words ("3.5㎠ 이상" beside "14포인트 이상"): the cell as it stands, where no words are
        literal = " ".join(str(d.cell.get("literal", "")).split()) \
            if word is None and unit == "action" and v["type"] in PLAIN and isinstance(d, Doubts) else ""
        if literal and any(r[0] is keys for r in match) and not any(_holds(k, facts) is False for k in pad(keys)):
            plain.add((literal, ""))
        if word is None or not (keys and first and keys[0][2] == first[0][2]):
            continue
        got = [(_holds(k, facts), k[1]) for k in pad(keys)]
        if any(h is False for h, _ in got):
            continue
        if any(h is None for h, _ in got):
            open_keys |= {name for h, name in got if h is None}
            continue
        said.add((word, period_words(v) if unit == "action" else ""))
    if open_keys:
        raise Refuse(f"the query does not fix {', '.join(sorted(open_keys))} of {ref}")
    if not said and len(plain) == 1:
        return plain.pop()
    if not said:
        raise Refuse(f"no row of {ref} applies")
    if len(said) > 1:
        raise Refuse(f"rows of {ref} say different things")
    return said.pop()


# ---- expressions over the looked-up values ----------------------------------------------------------------------
def evaluate(e, vals: dict, rule=None):
    """(lo, hi) or a word. `rule(name)` gives a number a general rule of the annex states (["month_days"])."""
    if isinstance(e, str):
        if e in vals:
            got = vals[e]
            if isinstance(got, Refuse):
                raise got
            return got
        x = number(e)
        return x, x
    op, *args = e
    if op == "text":
        return args[0]
    if op == "missing":
        raise Refuse(args[0])
    if op == "month_days":
        if rule is None:
            raise Refuse("the days of a month are not given")
        x = rule("month_days")
        return x, x
    if op == "ite":
        return evaluate(args[1] if _condition(args[0], vals, rule) else args[2], vals, rule)

    def num(x):
        got = evaluate(x, vals, rule)
        if isinstance(got, str):
            raise Refuse("a number was expected, the cell is words")
        return got
    if op == "unstated":                                # an amount the case does not state: from 0, no upper end
        return Fraction(0), None

    def closed(x):
        got = num(x)
        if got[1] is None:
            raise Refuse("an amount that is not stated can only be added to another")
        return got
    if op == "choose":
        return closed(args[0])[0], closed(args[1])[1]
    if op == "round_down":
        u = closed(args[0])[0]
        if u <= 0:
            raise Refuse("round_down needs a positive step")
        lo, hi = closed(args[1])
        return (lo // u) * u, (hi // u) * u
    if op == "add":
        (al, ah), (bl, bh) = num(args[0]), num(args[1])
        return al + bl, None if ah is None or bh is None else ah + bh
    (al, ah), (bl, bh) = closed(args[0]), closed(args[1])
    if op == "sub":
        return al - bh, ah - bl
    if op == "min":
        return min(al, bl), min(ah, bh)
    if op == "max":
        return max(al, bl), max(ah, bh)
    if op == "div" and bl <= 0:
        raise Refuse("division needs a positive divisor")
    if op in ("mul", "div"):
        ys = [a * b if op == "mul" else a / b for a in (al, ah) for b in (bl, bh)]
        return min(ys), max(ys)
    raise Refuse(f"unknown operation {op!r}")


def _condition(c, vals: dict, rule) -> bool:
    op, a, b = c
    if op == "is":
        got = evaluate(a, vals, rule)
        if not isinstance(got, str):
            raise Refuse("words were expected, the cell is a number")
        return sq(got) == sq(b)
    x, y = evaluate(a, vals, rule), evaluate(b, vals, rule)
    if op not in ("lt", "le") or isinstance(x, str) or isinstance(y, str) or None in (x[1], y[1]):
        raise Refuse("values cannot be compared")
    if (x[1] < y[0]) if op == "lt" else (x[1] <= y[0]):
        return True
    if (y[1] <= x[0]) if op == "lt" else (y[1] < x[0]):
        return False
    raise Refuse("the condition depends on a choice within discretion")
