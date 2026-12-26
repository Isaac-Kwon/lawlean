# SPDX-License-Identifier: Apache-2.0
"""A ceiling or floor on the amount a rate is taken of, not on what comes out, and a ceiling of named items.

"매각금액이 12억원을 초과하는 경우에는 12억원으로 한다" holds the base of "매각금액 x 2.6%": the rate is taken of 12억원 at
most. Which of the two a limit is on is read from the subject of its sentence. No model is called."""
from __future__ import annotations

import re
from fractions import Fraction

from . import values
from .calc import number, sq

# "N원", "5천만원", "1억 5천만원"
AMOUNT = r"\d[\d,]*(?:\.\d+)? ?(?:[십백천]?[만억]? ?)*원"
RE_LIMIT = re.compile(rf"(?P<subject>[^\s,.()]+)(?:이|가) (?P<at>{AMOUNT})(?:을|를)? ?(?P<way>초과|넘|미만)[^.]{{0,12}}?"
                      rf"(?:경우|때)(?:에는|에)?,? ?(?:[^.]{{0,20}}?(?:은|는|을|를) )?(?P<to>{AMOUNT})(?:으)?로 ?"
                      r"(?:한다|본다|하여|계산)")
# what a rate is taken of
RE_BASE = re.compile(r"(?:매출액|수입액|수입금액|거래금액|매각금액|기준금액|가액|사업비|공사금액|공사비|계약금액|대금|"
                     r"보수월액|보수총액|세액)$")
# what comes out of a computation
RE_RESULT = re.compile(r"(?:산정금액|부과금액|산정액|총액|합산액|과징금|과태료|수수료|포상금|부담금|점용료|사용료|강제금|"
                       r"기본금액|^금액)$")
# an item of the standards that a ceiling is on: "제2호라목에 대한 과태료의 금액은", "위 표의 카목에 따른"
ITEM = "[가나다라마바사아자차카타파하]목"
RE_OWN_ITEM = re.compile(rf"((?:제\d+호|표의 ){ITEM})(?:\d+\)|[가나다라마바사아자차카타파하]\))*(?:에 대한|에 따른 |에 해당(?:하는|되는))")


RE_STATUTE_ITEM = re.compile(rf"제\d+조(?:의\d+)?(?:제\d+항)?(?:제\d+호(?:의\d+)?)?{ITEM}")


def amount_of(words: str) -> Fraction | None:
    got = values.atom(" ".join(words.split()))
    return number(got["value"]) if got and got.get("type") == "money" else None


def limit_of(r: dict) -> tuple | None:
    """(on: "base" | "unknown", subject, amount, is a floor) of a limit whose sentence clamps something that is not
    named as the result; None for a limit on the result and for a sentence of another shape."""
    m = RE_LIMIT.search(r.get("source", ""))
    if not m or amount_of(m["at"]) is None or amount_of(m["at"]) != amount_of(m["to"]):
        return None
    subject = m["subject"]
    if RE_RESULT.search(subject):
        return None
    before = r["source"][:m.start("subject")].rstrip()
    joined = sq(before.split()[-1] + subject) if before else subject        # "매각 금액", "거래 금액"
    base = RE_BASE.search(subject) or RE_BASE.search(joined)
    if not base and subject == "금액":
        return None                                             # "그 금액": the amount just worked out
    return "base" if base else "unknown", base[0] if base else subject, amount_of(m["at"]), m["way"] == "미만"


def own_items(source: str) -> list:
    """The items of the standards a ceiling's sentence names as what it limits."""
    return [x.replace("표의 ", "") for x in RE_OWN_ITEM.findall(RE_STATUTE_ITEM.sub(" ", source))]
