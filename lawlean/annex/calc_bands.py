# SPDX-License-Identifier: Apache-2.0
"""A rate whose rows are bands of the amount it applies to. No model is called.

"1억원 이하 15퍼센트 / 1억원 초과 3억원 이하 13퍼센트" can mean the rate of the band for the whole amount, or each rate
for the part of the amount in its band. The annex is computed by band only where its text says so (누진, or the parts
of the bands are summed); it is read as the whole amount only where the text denies that. Otherwise the query is refused
and both amounts are named."""
from __future__ import annotations

import re
from fractions import Fraction

from . import values
from .calc import Refuse, cell_value, inside, number, show, sq, table_rows

RE_PROGRESSIVE = re.compile(r"누진|구간별?[^.]{0,40}(?:비율|요율|부과율)[^.]{0,30}(?:곱|적용)[^.]{0,30}합(?:산|한)")
RE_DENIED = re.compile(r"누진[^.]{0,20}(?:아니|않)")
RE_MONEY_BAND = re.compile(r"원\s*(?:이상|초과|이하|미만)")


def band_of(key: tuple) -> dict | None:
    """The money range a row key states, typed or still in words; None for another key."""
    kind, _, v = key
    if kind == "range":
        return v if v.get("unit") == "원" else None
    if key[1] == "col" or not RE_MONEY_BAND.search(str(v)):
        return None
    got = values.atom(" ".join(str(v).split()))
    return got if got and got.get("type") == "range" and got.get("unit") == "원" else None


def rate_of(v: dict) -> Fraction | None:
    """The rate of a value cell: a product of an amount or a plain ratio."""
    if v.get("type") == "product" and not v.get("unit"):
        return number(v["factor"])
    if v.get("type") == "rate":
        got = cell_value(v, "ratio")
        return None if got is None or got[0] != got[1] else got[0]
    return None


def _rest(keys: list) -> list:
    """The keys of a row that are not its band (and not the number of the grade)."""
    return sorted((k[1] if k[1] == "col" else "", str(k[2]["literal"] if k[0] == "range" else k[2])) for k in keys
                  if band_of(k) is None and not (k[0] == "is" and k[1] != "col" and str(k[2]).strip().isdigit()))


def bands(table: dict, matched: list) -> tuple | None:
    """([(band, rate, value)] of the sibling rows from low to high, the band of the looked-up row); None when the
    looked-up cell is not a rate in a band of money, or every band has the same rate."""
    rows = table_rows(table)
    wanted = {id(v) for v in matched}
    mine = next(((k, v) for k, v, _ in rows if id(v) in wanted), None)
    if mine is None or rate_of(mine[1]) is None:
        return None
    at = next((b for k in mine[0] if (b := band_of(k))), None)
    if at is None:
        return None
    rest, got = _rest(mine[0]), []
    for keys, v, _ in rows:
        b = next((x for k in keys if (x := band_of(k))), None)
        if b and rate_of(v) is not None and _rest(keys) == rest and (b, rate_of(v), v) not in got:
            got.append((b, rate_of(v), v))
    if len({r for _, r, _ in got}) < 2:
        return None
    got.sort(key=lambda x: number(x[0]["lower"]["value"]) if x[0].get("lower") else Fraction(0))
    return got, at


def by_band(found: list, amount: Fraction) -> Fraction:
    """Each rate on the part of the amount in its band; refused when the bands do not cover 0..amount."""
    total, below = Fraction(0), Fraction(0)
    for band, rate, _ in found:
        lo = number(band["lower"]["value"]) if band.get("lower") else Fraction(0)
        hi = number(band["upper"]["value"]) if band.get("upper") else None
        if lo != below:
            break
        if amount <= lo:
            return total
        total += rate * ((amount if hi is None else min(amount, hi)) - lo)
        if hi is None or amount <= hi:
            return total
        below = hi
    raise Refuse("a rate by bands of an amount: the bands of the table do not cover the amount from 0 without a gap")


def statement(texts: list) -> tuple:
    """(True: by band | False: the whole amount | None: not said, the words that say it)."""
    for text in texts:
        if m := RE_DENIED.search(text):
            return False, m[0]
    for text in texts:
        if m := RE_PROGRESSIVE.search(text):
            return True, m[0]
    return None, ""


def _amounts(query: dict) -> list:
    """The amounts of money the computation of a query takes the rate of."""
    out: list = []

    def walk(e):
        if isinstance(e, dict) and "given" in e and e.get("unit") in ("원", ""):
            out.append(sum((number(x) for x in (e["given"] if isinstance(e["given"], list) else [e["given"]])),
                           Fraction(0)))
        elif isinstance(e, list):
            for x in e[1:]:
                walk(x)
        elif isinstance(e, (int, float)) or isinstance(e, str) and e.replace(",", "").isdigit():
            out.append(number(e))
    walk(query.get("compute"))
    return [x for x in out if x > 1000]


def check(table: dict, query: dict, matched: list, texts: list) -> tuple | None:
    """For a looked-up rate that stands in a band of the amount it applies to: (value by band, the words of the annex)
    where the annex says it is by band, None where the rate on the whole amount is right, else a refusal."""
    got = bands(table, matched)
    if got is None:
        return None
    found, at = got
    product = next((v for v in matched if v.get("type") == "product"), None)
    money = product is not None and query.get("unit") == "원"
    num = query.get("num", {}).get("원")
    given = [number(query["of"])] if money else _amounts(query)
    if num is not None:
        amount = number(num)
        if amount not in given:
            return None                                 # the band is of another amount than the rate is taken of
    else:
        fit = [x for x in given if inside(at, x)]
        if not fit:
            return None
        amount = fit[0]
    whole = next(r for b, r, _ in found if b == at) * amount
    said, words = statement(texts)
    if said is False:
        return None
    parts = by_band(found, amount)
    if parts == whole:
        return None
    if said is None:
        raise Refuse(f"the rate stands beside bands of the amount it applies to and the annex does not say which part "
                     f"each rate is for: {show(whole)} if the rate of the band is taken on the whole "
                     f"{show(amount)}, {show(parts)} if each rate is taken on the part in its band")
    if not money:
        raise Refuse(f"the annex says the rates are applied by band (\"{words}\"): {show(parts)} on {show(amount)}; ask "
                     "the cell as \"원\" with the amount as \"of\"")
    if product.get("cap") or product.get("floor"):
        raise Refuse("a rate applied by band with a bound of its own in the cell is not computed")
    low = Fraction(0) if product.get("at_most") else parts
    return (low, parts), words
