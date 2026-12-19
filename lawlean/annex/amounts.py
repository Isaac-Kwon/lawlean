# SPDX-License-Identifier: Apache-2.0
"""Korean money amounts in won, with Hangul numerals: 3백만원, 1천6백만원, 4백 만원, 이백만원, 일억오천만원, 1,000만원.

`lawlean/extract/money.py` reads only the Arabic-digit forms ("500만원", "2천500만원"). Annex tables and ordinances
also write "2백만원", "이천만원" and "천만원"; this module reads those too, and the plain numbers of a table column whose
header or caption names a unit ("단위: 만원"). A run of Sino-Korean digits is accepted only when it reaches 1,000 won, so
that 사원, 일원, 오원 are not read as 4, 1 or 5 won."""
from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

SINO = {"일": 1, "이": 2, "삼": 3, "사": 4, "오": 5, "육": 6, "칠": 7, "팔": 8, "구": 9}
SMALL = {"십": 10, "백": 100, "천": 1000}
LARGE = {"만": 10 ** 4, "억": 10 ** 8, "조": 10 ** 12}
UNIT_WON = {"원": 1, "천원": 1000, "만원": 10 ** 4, "백만원": 10 ** 6, "천만원": 10 ** 7, "억원": 10 ** 8}
TOKEN = re.compile(r"(\d[\d,]*(?:\.\d+)?)|([일이삼사오육칠팔구])|([십백천])|([만억조])")
RUN = re.compile(r"(?<![0-9가-힣,.])([0-9일이삼사오육칠팔구십백천만억조][0-9일이삼사오육칠팔구십백천만억조,.\s]{0,40}?)\s?원"
                 r"(?![칙인장자본고래격조활회료형천수])")
BOUND = re.compile(r"\s?(이하|이상|미만|초과|이내)")
UNIT_NOTE = re.compile(r"(?:단위\s*[:：]?\s*|\(\s*)(백만원|천만원|만원|천원|억원|원)\s*\)?")
PLAIN = re.compile(r"^\(?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:[~∼～-]\s*(\d[\d,]*(?:\.\d+)?))?\s*\)?$")


@dataclass(frozen=True)
class Amount:
    won: int
    surface: str
    start: int
    end: int
    bound: str | None
    numerals: str            # "arabic" (10,000,000원), "unit_words" (1천만원), "hangul" (이천만원, 천만원), "mixed"


def value(run: str) -> tuple[Fraction, str] | None:
    """The value of a numeral run, or None when it is not a well-formed number; the second item says which kind."""
    toks = [(m.group(0), m.lastindex) for m in TOKEN.finditer(run)]
    if not toks or "".join(t for t, _ in toks) != re.sub(r"\s", "", run):
        return None
    total = section = Fraction(0)
    num: Fraction | None = None
    last_large = 10 ** 13
    prev = None
    arabic = hangul = False
    for t, kind in toks:
        if kind in (1, 2):
            if prev in (1, 2):
                return None
            if kind == 1:
                num, arabic = Fraction(t.replace(",", "")), True
            else:
                num, hangul = Fraction(SINO[t]), True
        elif kind == 3:
            section += (1 if num is None else num) * SMALL[t]
            num = None
        else:
            if LARGE[t] >= last_large:
                return None
            total += ((section + (num or 0)) or 1) * LARGE[t]
            last_large = LARGE[t]
            section, num = Fraction(0), None
        prev = kind
    v = total + section + (num or 0)
    kind = ("hangul" if not arabic else "mixed" if hangul else "unit_words" if re.search(r"[십백천만억조]", run) else "arabic")
    return v, kind


def parse_won(text: str) -> list[Amount]:
    """Every amount in won in `text`, with the bound word that follows it ("이하" ...)."""
    out = []
    for m in RUN.finditer(text):
        run = m.group(1)
        for i in range(len(run)):
            cand = run[i:]
            if i and run[i - 1] not in " \t,":
                continue
            r = value(cand.strip())
            if r is None:
                continue
            v, kind = r
            if v.denominator != 1 or v < 1 or (kind == "hangul" and v < 1000) or re.fullmatch(r"[만억조]", cand.strip()):
                break          # a lone unit word ("만원" in a header) is a unit, not a sum
            b = BOUND.match(text, m.end())
            out.append(Amount(int(v), text[m.start(1) + i:m.end()].strip(), m.start(1) + i, m.end(), b.group(1) if b else None, kind))
            break
    return out


def unit_of(text: str) -> int | None:
    """The unit a caption or header names ("(단위: 만원)", "금액(천원)"), in won."""
    m = UNIT_NOTE.search(text or "")
    return UNIT_WON.get(m.group(1)) if m else None


def plain(cell: str, unit: int) -> list[int]:
    """The numbers of a cell that holds only a number (or a range) in the column's unit."""
    m = PLAIN.match((cell or "").strip())
    if not m:
        return []
    return [int(Fraction(g.replace(",", "")) * unit) for g in m.groups() if g]
