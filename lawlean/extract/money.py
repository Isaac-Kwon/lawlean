# SPDX-License-Identifier: Apache-2.0
"""Korean money amounts ("1억5천만원", "1천500만원", "1천 500만원", "일천만원", "백만원", "500만원") in won.

Digit arithmetic is delegated to `lawlean.lean.quantity.number` (one table for both parsers); this module only finds the
amount spans (including Hangul numerals before 천/백/십/만/억) and converts Hangul numerals to digits first.
"""
from __future__ import annotations

import re
from fractions import Fraction

from lawlean.lean.quantity import number as _number

_D = r"\d[\d,]*(?:\.\d+)?"          # "1.5억원" is 150,000,000, not the 5억원 after the point
_S = "[일이삼사오육칠팔구]"
_U = "[억만천백십]"
# Head: digits, a Hangul digit directly before a unit (not in the middle of a word), or a bare 억/천/백/십.
_HEAD = rf"(?:{_D}|(?<![가-힣]){_S}(?=\s*{_U})|[억천백십])"
# Tail pieces after the head: more units, digits-before-unit (1천 500만), Hangul digit before unit.
_PIECE = rf"(?:{_D}|{_S}(?={_U}))?\s*{_U}"
AMOUNT = re.compile(rf"(?<![\d,.]){_HEAD}(?:\s*{_U}|\s*{_PIECE})*(?:\s*{_D})?\s*원")
_TOKEN = re.compile(r"(\d[\d,]*(?:\.\d+)?)|([억만천백십])")
_SINO = {"일": 1, "이": 2, "삼": 3, "사": 4, "오": 5, "육": 6, "칠": 7, "팔": 8, "구": 9}
_SINO_RE = re.compile(rf"({_S})(?=\s*{_U})")


def won(text: str) -> int:
    text = _SINO_RE.sub(lambda m: str(_SINO[m[1]]), text)
    # '일천' leaves a '1' before 천, which `number` reads as 1 x 1000; a bare '백'/'천' reads as 100/1000.
    return int(_number(text))


def amounts(text: str) -> list[tuple[int, int, int]]:
    """[(start, end, won)]."""
    return [(m.start(), m.end(), won(m.group(0)[:-1])) for m in AMOUNT.finditer(text)]
