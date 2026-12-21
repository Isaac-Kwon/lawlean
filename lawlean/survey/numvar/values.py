# SPDX-License-Identifier: Apache-2.0
"""Typed quantities of a sentence as comparable occurrences, and the comparison of two of them.

An occurrence is a plain dict: the value without its comparison word (`v`), the comparison (`cmp`: eq | lt | le | ge | gt),
the kind (`vtype`), the optional metadata `base` (ratio of whom), `anchor` and `rel` (period against an event) and the
span in the sentence. Quantity parsing is `lawlean.lean.quantity.parse_text`; nothing is converted there and nothing is
converted here either: 1년 stays 1년 and 12개월 stays 12개월. Two periods meet as intervals of days (a year is 365 to 366
days, a month 28 to 31, a week 7, a day 1), so that a comparison never claims more than the calendar allows.

`compare(range, value)` -> in_range | partial_overlap | out_of_range | not_comparable (with a reason). Only DISJOINT
intervals are out_of_range; an interval that sticks out of the range on one side is partial_overlap and is not flagged.
Ratios, money, counts, ages and multiples are exact (Fraction); there are no floats in a comparison.
"""
from __future__ import annotations

import math
import re
from fractions import Fraction

from lawlean.lean import quantity as QT

COMPARABLE = ("period", "ratio", "money", "count", "age", "times", "amount")
_DAYS = {"years": (365, 366), "months": (28, 31), "weeks": (7, 7), "days": (1, 1),
         "hours": (Fraction(1, 24), Fraction(1, 24)), "minutes": (Fraction(1, 1440), Fraction(1, 1440))}
INF = math.inf


def occurrences(sentence: str) -> list[dict]:
    """Comparable values of one sentence, left to right (dates, days of the year, frequencies and references are not)."""
    out = []
    for m in QT.parse_text(sentence):
        if m.kind != "value" or not m.value:
            continue
        v = m.value
        cmp = "eq"
        if v["t"] == "bound":
            cmp, v = v["cmp"], v["v"]
        if v["t"] not in COMPARABLE:
            continue
        out.append({"v": v, "cmp": cmp, "vtype": v["t"], "base": v.get("base", ""), "anchor": v.get("anchor", ""),
                    "rel": v.get("rel", ""), "start": m.start, "end": m.end, "surface": sentence[m.start:m.end],
                    "show": QT.show({"t": "bound", "cmp": cmp, "v": v}) if cmp != "eq" else QT.show(v)})
    return out


def unit_key(v: dict) -> str:
    """What must be equal before two values of one kind are compared: the count word, the amount unit."""
    if v["t"] == "count":
        return QT.canon(v)[2]
    if v["t"] == "amount":
        return v.get("unit") or ""
    return ""


def span(v: dict) -> tuple:
    """(low, high) of the quantity itself: exact except for years and months, which are intervals of days."""
    t = v["t"]
    if t == "period":
        lo = hi = Fraction(0)
        for k, (a, b) in _DAYS.items():
            n = v.get(k, 0)
            lo, hi = lo + n * a, hi + n * b
        return lo, hi
    if t == "money":
        return Fraction(v["won"]), Fraction(v["won"])
    if t == "age":
        return Fraction(v["years"]), Fraction(v["years"])
    if t == "count":
        return Fraction(v["n"]), Fraction(v["n"])
    f = Fraction(v["num"], v["den"])                 # ratio, times, amount
    return f, f


def interval(o: dict) -> tuple:
    """(lo, hi, lo_open, hi_open): every value the occurrence allows. For `at most V` that is 0 to the top of V, for `at
    least V` from the bottom of V up: a value that could be inside is not called outside."""
    a, b = span(o["v"])
    c = o["cmp"]
    if c == "eq":
        return a, b, False, False
    if c == "le":
        return Fraction(0), b, False, False
    if c == "lt":
        return Fraction(0), b, False, True
    if c == "ge":
        return a, INF, False, True
    return a, INF, True, True                         # gt


def intersect(x: tuple, y: tuple) -> tuple:
    lo, lo_o = (x[0], x[2]) if (x[0], x[2]) >= (y[0], y[2]) else (y[0], y[2])
    hi, hi_o = (x[1], x[3]) if (x[1], not x[3]) <= (y[1], not y[3]) else (y[1], y[3])
    return lo, hi, lo_o, hi_o


def disjoint(x: tuple, y: tuple) -> bool:
    for a, b in ((x, y), (y, x)):
        if a[1] < b[0] or (a[1] == b[0] and (a[3] or b[2])):
            return True
    return False


def inside(x: tuple, y: tuple) -> bool:
    """x lies within y."""
    lo_ok = x[0] > y[0] or (x[0] == y[0] and (not y[2] or x[2]))
    hi_ok = x[1] < y[1] or (x[1] == y[1] and (not y[3] or x[3]))
    return lo_ok and hi_ok


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def compatible(a: dict, b: dict) -> str:
    """'' when the two occurrences can be compared, else the reason."""
    if a["vtype"] != b["vtype"]:
        return f"value_type_differs:{a['vtype']}/{b['vtype']}"
    if unit_key(a["v"]) != unit_key(b["v"]):
        return f"unit_differs:{unit_key(a['v'])}/{unit_key(b['v'])}"
    if a["base"] and b["base"] and a["base"] != b["base"]:
        return f"base_differs:{a['base']}/{b['base']}"
    if a["rel"] and b["rel"] and a["rel"] != b["rel"]:
        return f"event_relation_differs:{a['rel']}/{b['rel']}"
    if a["anchor"] and b["anchor"] and _norm(a["anchor"]) != _norm(b["anchor"]):
        return "anchor_differs"
    return ""


def compare(rng: dict, occ: dict) -> tuple[str, str]:
    """rng: {'interval', 'proto'} where proto is an occurrence-shaped dict naming kind, unit, base, anchor of the range;
    occ: an occurrence of the lower instrument. -> (result, reason). The lower instrument's number is what is delegated
    ("3개월 이내" delegates 3 months), so its own comparison word is not applied: only the range of the statute is an interval.
    The number is itself an interval only for years and months (calendar length), hence partial_overlap at an edge."""
    why = compatible(rng["proto"], occ)
    if why:
        return "not_comparable", why
    iv = span(occ["v"]) + (False, False)       # the number the lower instrument states, whatever its comparison word
    if disjoint(rng["interval"], iv):
        return "out_of_range", "disjoint"
    if inside(iv, rng["interval"]):
        return "in_range", ""
    return "partial_overlap", "overlaps_the_range_edge"


def scalar(o: dict) -> float:
    """Position on a line for ordering and fences only (middle of the quantity); never used for equality."""
    a, b = span(o["v"])
    return float((a + b) / 2)


def vkey(o: dict) -> str:
    """Equality key of a value: canonical form of the value (no comparison word), as text."""
    return repr(QT.canon(o["v"]))
