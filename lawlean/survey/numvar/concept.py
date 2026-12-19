# SPDX-License-Identifier: Apache-2.0
"""The concept a number belongs to: the noun the clause measures ("임기", "담보조달비율", "대법관의 수").

Rules, in order, on the clause of the value (the sentence cut at commas, semicolons and 하며/하고/하되 ...):
1. the nearest head noun BEFORE the value (a word ending in 기간, 기한, 비율, 금액, 한도, 횟수, 수, 액 ... , see HEADS), with
   one genitive modifier when the head stands alone ("대법관의 수" -> "대법관 수");
2. a head noun within 40 characters AFTER the value ("3년 이내의 기간");
3. the verbal noun of the predicate after the value ("30일 이내에 신청하여야" -> "신청");
4. nothing: the concept is empty and the value stays out of the cross-law tables (it is still kept in the item list).
`how` says which rule gave the concept. The head list is a pinned list of Korean measure nouns, not a model.
"""
from __future__ import annotations

import re

HEAD_WORDS = ("기간", "기한", "연한", "임기", "비율", "비례", "금액", "한도액", "한도", "상한액", "상한", "하한", "횟수", "연령", "나이",
              "면적", "거리", "길이", "정원", "인원", "수량", "개월수", "일수", "연수", "액", "율", "수")
GENERIC = frozenset(HEAD_WORDS)
_END = r"(?=[은는이가을를의에와과도만로으\s,.()\"'”’」]|$)(?!\s*(?:있|없))"
_HEAD = re.compile(rf"(?:([가-힣]{{1,10}})의\s+)?([가-힣ㆍ]{{0,10}}(?:{'|'.join(HEAD_WORDS)})){_END}")
_CLAUSE_END = re.compile(r"(?:하며|하고|하되|이며|이고|으며|으나|하거나|이거나),?\s+|[;,]\s*")
_VERBAL = re.compile(r"([가-힣]{2,8}?)(?:하여야|하여|해야|하는|할\s*수|한다|하며|하고|하도록|하게)")
_PARTICLE_END = re.compile(r"[은는이가을를에도만로과와의]$")


def clause_bounds(sentence: str, start: int, end: int) -> tuple[int, int]:
    lo, hi = 0, len(sentence)
    for m in _CLAUSE_END.finditer(sentence):
        if m.end() <= start:
            lo = m.end()
        elif m.start() >= end:
            hi = m.start()
            break
    return lo, hi


def _head(text: str, last: bool) -> str:
    hits = list(_HEAD.finditer(text))
    if not hits:
        return ""
    m = hits[-1] if last else hits[0]
    mod, head = m.group(1), m.group(2)
    if head in GENERIC:
        if mod:
            return f"{mod} {head}"
        before = text[:m.start()].rstrip().split(" ")
        w = before[-1] if before and before[-1] else ""
        if len(w) >= 2 and not _PARTICLE_END.search(w):
            return f"{w} {head}"
    return head


def concept_of(sentence: str, start: int, end: int) -> tuple[str, str]:
    """-> (concept, how) for the value at sentence[start:end]."""
    lo, hi = clause_bounds(sentence, start, end)
    c = _head(sentence[max(lo, start - 70):start], last=True)
    if c:
        return c, "head_before"
    c = _head(sentence[end:min(hi, end + 40)], last=False)
    if c:
        return c, "head_after"
    m = _VERBAL.search(sentence[end:min(hi, end + 60)])
    if m:
        return m.group(1), "predicate"
    return "", "none"


def head_word(text: str) -> str:
    """The needle to look for in another text: the last word of a phrase when it ends in a measure noun, cut down to
    that noun when the noun is two characters or more ('담보조달비율' -> '비율'; '대법관 수' -> '대법관 수')."""
    toks = re.sub(r"\([^)]*\)", "", text or "").split()
    if not toks:
        return ""
    last = toks[-1]
    for w in sorted(HEAD_WORDS, key=len, reverse=True):
        if last.endswith(w):
            return w if len(w) >= 2 else " ".join(toks[-2:])
    return ""
