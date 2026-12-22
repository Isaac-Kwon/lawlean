# SPDX-License-Identifier: Apache-2.0
"""Rate tables of the "base amount + (the part over a threshold x rate)" form, parsed with exact numbers.

A table in the corpus is box-drawing text, often next to an image copy of the same table. The text is the only
source read; an image without text is reported as unparsed. Money is an integer number of won, rates are exact
fractions (numerator and denominator kept apart, never a float). Brackets are written "N 초과 M 이하": the lower
bound is exclusive, the upper bound inclusive, the first bracket has no lower bound and the last no upper bound.
"""
from __future__ import annotations

import re
from fractions import Fraction

from lawlean.lean.quantity import number

BOX = re.compile(r"[┌├└]")
IMG = re.compile(r"<img\b", re.I)
_MONEY = r"(\d[\d,]*(?:\.\d+)?(?:\s?[억만천백십](?:\s?\d[\d,]*)?)*)\s*원"
_RE_UPPER = re.compile(_MONEY + r"\s*이하")
_RE_LOWER = re.compile(_MONEY + r"\s*초과")
_RE_BASE_EXCESS = re.compile(r"^\s*(?:" + _MONEY + r"\s*[+＋]\s*)?[(\[]?\s*" + _MONEY
                             + r"(?:[을를]\s*초과하는\s*금액|\s*초과금액|\s*초과액|\s*초과분)\s*[)\]]?\s*(?:의|[×x*])\s*(?P<rate>[^)\]]+?)\s*[)\]]?\s*$")
_MINUS = r"[－\-−]"
# "base ＋ [(subject － threshold) × rate]": the same line as "base + the part over threshold x rate", written as arithmetic
_RE_BASE_FORMULA = re.compile(r"^\s*(?:" + _MONEY + r"\s*[+＋]\s*)?[(\[]\s*[(（]\s*(?P<subject>[^\d－\-−()（）]+?)\s*" + _MINUS + r"\s*" + _MONEY
                              + r"\s*[)）]\s*[×x*]\s*(?P<rate>[^)\]]+?)\s*[)\]]\s*$")
_RE_MONEY_START = re.compile(r"^\s*(?:[가-힣]\.\s*)?\d[\d,]*(?:\.\d+)?(?:\s?[억만천백십](?:\s?\d[\d,]*)?)*\s*원")
_RE_UPPER_ONLY = re.compile(r"^\s*" + _MONEY + r"\s*이하\s*$")
_RE_FLAT = re.compile(r"^\s*(?:(?P<subject>[^\d+＋()][^+＋()]*?)의\s*)?(?P<rate>\d.*?)\s*$")
_RE_RATE_PCT = re.compile(r"^(\d+(?:\.\d+)?)\s*(?:퍼센트|%)$")
_RE_RATE_FRAC = re.compile(r"^(\d[\d,]*(?:\s?[천만백])?)분의\s*(\d+(?:\.\d+)?)$")


def won(text: str) -> int:
    v = number(text)
    if v.denominator != 1:
        raise ValueError(f"not a whole number of won: {text}")
    return int(v)


def rate(text: str) -> Fraction:
    t = text.strip()
    m = _RE_RATE_PCT.match(t)
    if m:
        return Fraction(m.group(1)) / 100
    m = _RE_RATE_FRAC.match(t)
    if m:
        return Fraction(m.group(2)) / number(m.group(1))
    raise ValueError(f"not a rate: {text}")


def box_rows(raw: str) -> list[list[str]]:
    """Cells of each table row (the lines between two ├ separators), one string per column."""
    rows: list[list[list[str]]] = []
    cur: list[list[str]] | None = None
    for line in raw.splitlines():
        s = line.strip()
        if s.startswith(("┌", "├")):
            if cur:
                rows.append(cur)
            cur = []
            continue
        if s.startswith("└"):
            if cur:
                rows.append(cur)
            cur = None
            continue
        if s.startswith("│") and cur is not None:
            cells = [c.strip() for c in s.strip("│").split("│")]
            if len(cells) < 2:
                pass  # one-column boxes (formulas, notes) are never split into bracket rows
            elif not any(cells):
                # a blank line inside a block separates rows of a table drawn without ├ lines
                if cur and any(cur):
                    rows.append(cur)
                    cur = []
                continue
            first = " ".join(cur[0]) if cur and cur[0] else ""
            if len(cells) >= 2 and first and cells[0] and _RE_MONEY_START.match(cells[0]) and not (
                    first.endswith("초과") and _RE_UPPER_ONLY.match(cells[0])):
                # a new bracket starts on this line (the previous one is complete): rows drawn without separators
                rows.append(cur)
                cur = []
            for i, c in enumerate(cells):
                while len(cur) <= i:
                    cur.append([])
                if c:
                    cur[i].append(c)
    return [[" ".join(c) for c in r] for r in rows]


def parse(raw: str) -> dict:
    """{"status": "parsed"|"unparsed"|"not_a_rate_table"|"image_only", "reason": str, "rows": [...]}"""
    if not BOX.search(raw):
        if IMG.search(raw):
            return {"status": "image_only", "reason": "the table is an image without text", "rows": []}
        return {"status": "not_a_rate_table", "reason": "no table", "rows": []}
    rows = box_rows(raw)
    if len(rows) < 2:
        return {"status": "not_a_rate_table", "reason": "single-cell box (formula or note)", "rows": []}
    header, data = rows[0], rows[1:]
    out = []
    for r in data:
        if len(r) < 2:
            why = "formula box without brackets (rate or amount delegated or non-numeric)" if len(header) < 2 else "row with a single column"
            return {"status": "unparsed", "reason": f"{why}: {' | '.join(r)}", "rows": []}
        left, right = r[0], r[1]
        up, lo = _RE_UPPER.search(left), _RE_LOWER.search(left)
        if not (up or lo):
            return {"status": "not_a_rate_table", "reason": f"first column is not a bracket: {left}", "rows": []}
        try:
            row = {"lower": won(lo.group(1)) if lo else None, "upper": won(up.group(1)) if up else None,
                   "text": {"bracket": left, "tax": right}}
            m = _RE_BASE_FORMULA.match(right)
            if m:
                rr = rate(m.group("rate"))
                base = m.group(1)
                row.update(base=won(base) if base else 0, threshold=won(m.group(3)), rate_num=rr.numerator, rate_den=rr.denominator,
                           subject=m.group("subject").strip())
                out.append(row)
                continue
            m = _RE_BASE_EXCESS.match(right)
            if m:
                rr = rate(m.group("rate"))
                base = m.group(1)
                row.update(base=won(base) if base else 0, threshold=won(m.group(2)), rate_num=rr.numerator, rate_den=rr.denominator)
            else:
                if header and right.strip() == header[0].strip() and right.strip():
                    # the amount itself ("총연금액" under the column headed "총연금액"): rate 1
                    row.update(base=0, threshold=0, rate_num=1, rate_den=1, subject=right.strip())
                    out.append(row)
                    continue
                m = _RE_FLAT.match(right)
                if not m or "+" in right or "＋" in right:
                    return {"status": "unparsed", "reason": f"tax column not understood: {right}", "rows": []}
                rr = rate(m.group("rate"))
                row.update(base=0, threshold=0, rate_num=rr.numerator, rate_den=rr.denominator, subject=m.group("subject") or None)
        except ValueError as e:
            return {"status": "unparsed", "reason": str(e), "rows": []}
        out.append(row)
    return {"status": "parsed", "reason": "", "rows": out, "header": header}


def tax_at(rows: list[dict], x: int) -> Fraction:
    """Tax for taxable amount x under the parsed table (exact)."""
    for r in rows:
        if (r["lower"] is None or x > r["lower"]) and (r["upper"] is None or x <= r["upper"]):
            return r["base"] + (x - r["threshold"]) * Fraction(r["rate_num"], r["rate_den"])
    return Fraction(0)
