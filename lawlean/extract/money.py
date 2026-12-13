# SPDX-License-Identifier: Apache-2.0
"""Korean money amounts ("1억5천만원", "2천500만원", "500만원", "1,000만원") in won."""
from __future__ import annotations

import re

AMOUNT = re.compile(r"(?<![\d,])(?:\d[\d,]*\s*(?:(?:억|만|천|백|십)\s*)*|(?:억|천|백)\s*(?:(?:억|만|천|백|십)\s*)*)원")
_TOKEN = re.compile(r"(\d[\d,]*)|([억만천백십])")
_SMALL = {"천": 1000, "백": 100, "십": 10}


def won(text: str) -> int:
    total = section = 0
    num = None
    for digits, unit in _TOKEN.findall(text):
        if digits:
            num = int(digits.replace(",", ""))
        elif unit in _SMALL:
            section += (1 if num is None else num) * _SMALL[unit]
            num = None
        else:                       # 만, 억
            total += (section + (num or 0) or 1) * (10 ** 4 if unit == "만" else 10 ** 8)
            section, num = 0, None
    return total + section + (num or 0)


def amounts(text: str) -> list[tuple[int, int, int]]:
    """[(start, end, won)]."""
    return [(m.start(), m.end(), won(m.group(0)[:-1])) for m in AMOUNT.finditer(text)]
