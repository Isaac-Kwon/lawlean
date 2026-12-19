# SPDX-License-Identifier: Apache-2.0
"""Typed Quantity values (lean/Lawlean/Quantity.lean) in Korean wording: 3년, 100분의 5, 과반수, 3,000만원.

Lean terms are first collapsed into one-token forms by `compact` (so the formula parser sees them as plain
arguments); `value_ko` reads such a token back. Nothing is converted: 1년 stays 1년, never 12개월.
"""
from __future__ import annotations

import re
from fractions import Fraction

from .particles import josa

CMP = {"le": "이내", "lt": "미만", "ge": "이상", "gt": "초과", "eq": ""}
_PKEYS = ("years", "months", "weeks", "days", "hours", "minutes")
_PUNIT = {"years": "년", "months": "개월", "weeks": "주", "days": "일", "hours": "시간", "minutes": "분"}
_PERIOD = re.compile(r"\{\s*(?:(?:years|months|weeks|days|hours|minutes) := \d+(?:,\s*)?)*\s*\}")
_RAT = re.compile(r"\(mkRat (\d+) (\d+)\)")
_DATE = re.compile(r"⟨(\d+), (\d+), (\d+)⟩")
_VAL = re.compile(r"\(\.(period|age|money|count|ratio|times|freq|amount|dayOfYear|date|ref|bound)((?:\s+[^()\s]+)*)\)")


def compact(text: str) -> str:
    """Collapse `{ days := 30 }`, `(mkRat 5 100)`, `⟨2027, 12, 31⟩` and `(.money 5)` terms into single tokens."""
    text = _PERIOD.sub(lambda m: "PERIOD[" + "+".join(f"{k}~{v}" for k, v in re.findall(r"(\w+) := (\d+)", m[0])) + "]", text)
    text = _RAT.sub(lambda m: f"RAT[{m[1]}/{m[2]}]", text)
    text = _DATE.sub(lambda m: f"DATE[{m[1]}-{m[2]}-{m[3]}]", text)
    prev = None
    while prev != text:
        prev = text
        text = _VAL.sub(lambda m: f"VAL[{m[1]}|" + "|".join(m[2].replace(chr(34), "").split()) + "]", text)
    return text


def _split(body: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in body:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        if ch == "|" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return out + [cur]


def period_ko(tok: str) -> str:
    kv = dict(re.findall(r"(\w+)~(\d+)", tok))
    return " ".join(f"{int(kv[k])}{_PUNIT[k]}" for k in _PKEYS if int(kv.get(k, 0))) or "0일"


def money_ko(won: int) -> str:
    parts = []
    for size, name in ((10 ** 12, "조"), (10 ** 8, "억"), (10 ** 4, "만")):
        q, won = divmod(won, size)
        if q:
            parts.append(f"{q:,}{name}")
    if won or not parts:
        parts.append(f"{won:,}")
    return " ".join(parts) + "원"


def _ratio_word(tok: str, cmp: str | None = None) -> str:
    m = re.match(r"RAT\[(\d+)/(\d+)\]", tok)
    num, den = int(m[1]), int(m[2])
    if cmp == "gt" and Fraction(num, den) == Fraction(1, 2):
        return "과반수"
    if den == 100 or Fraction(num, den).denominator == 1:
        return f"100분의 {num}" if den == 100 else f"{num // den}"
    f = Fraction(num, den)
    return f"{f.denominator}분의 {f.numerator}"


def _num(tok: str) -> str:
    m = re.match(r"RAT\[(\d+)/(\d+)\]", tok)
    f = Fraction(int(m[1]), int(m[2]))
    return str(f.numerator) if f.denominator == 1 else f"{float(f):g}"


def uid_ko(uid: str) -> str:
    """L011357.A15_2.P1.I2.S1 → 제15조의2제1항제2호가목 (the law id is dropped)."""
    out = []
    for part in uid.split("."):
        m = re.match(r"([APIS])(\d+)(?:_(\d+))?$", part)
        if not m:
            continue
        n = f"{int(m[2])}" + (f"의{int(m[3])}" if m[3] else "")
        if m[1] == "A":
            out.append(f"제{int(m[2])}조" + (f"의{int(m[3])}" if m[3] else ""))
        elif m[1] == "P":
            out.append(f"제{n}항")
        elif m[1] == "I":
            out.append(f"제{n}호")
        else:
            out.append("가나다라마바사아자차카타파하"[int(m[2]) - 1] + "목" if int(m[2]) <= 14 else f"{n}목")
    return "".join(out) or uid


def value_ko(tok: str, cmp: str | None = None) -> str:
    """One compacted value token → Korean. `cmp` is a comparison attached from outside."""
    if not tok.startswith("VAL["):
        return tok
    kind, *args = _split(tok[4:-1])
    word = CMP.get(cmp or "", "")
    if kind == "bound":
        return value_ko(args[1], args[0].lstrip("."))
    join = lambda s: s + (" " + word if word else "")
    if kind == "period":
        return join(period_ko(args[0]))
    if kind == "age":
        return join(f"만 {args[0]}세")
    if kind == "money":
        return join(money_ko(int(args[0])))
    if kind == "count":
        return join(f"{args[0]}{args[1].strip(chr(34))}")
    if kind == "ratio":
        r = _ratio_word(args[0], cmp)
        return r if r == "과반수" else join(r)
    if kind == "times":
        return join(f"{_num(args[0])}배")
    if kind == "freq":
        return join(f"{period_ko(args[1])}마다 {args[0]}회")
    if kind == "amount":
        return join(f"{_num(args[0])}{args[1].strip(chr(34))}")
    if kind == "dayOfYear":
        return join(f"{args[0]}월 말" if args[1] == "0" else f"{args[0]}월 {args[1]}일")
    if kind == "date":
        y, m, d = args[0][5:-1].split("-")
        return join(f"{y}년 {m}월 {d}일")
    if kind == "ref":
        return uid_ko(args[0].strip('"'))
    return tok
