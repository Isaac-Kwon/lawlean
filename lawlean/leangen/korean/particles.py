# SPDX-License-Identifier: Apache-2.0
"""Korean particles chosen by the final sound of the preceding word."""
from __future__ import annotations

import re

_DIGIT_FINAL = {"0": True, "1": True, "2": False, "3": True, "4": False, "5": False, "6": True, "7": True,
                "8": True, "9": False}      # 영 일 이 삼 사 오 육 칠 팔 구: has a final consonant (받침)?


def _last(word: str) -> str:
    return re.sub(r"[^가-힣0-9A-Za-z]", "", word)[-1:]


def has_final(word: str) -> bool:
    ch = _last(word)
    if not ch:
        return False
    if "가" <= ch <= "힣":
        return (ord(ch) - 0xAC00) % 28 != 0
    return _DIGIT_FINAL.get(ch, False)


def is_rieul(word: str) -> bool:
    ch = _last(word)
    return "가" <= ch <= "힣" and (ord(ch) - 0xAC00) % 28 == 8 or ch in ("1", "8")


def josa(word: str, with_final: str, without: str) -> str:
    return word + (with_final if has_final(word) else without)


def eun(w: str) -> str:
    return josa(w, "은", "는")


def i_ga(w: str) -> str:
    return josa(w, "이", "가")


def eul(w: str) -> str:
    return josa(w, "을", "를")


def wa(w: str) -> str:
    return josa(w, "과", "와")


def euro(w: str) -> str:
    """으로/로 (a final ㄹ takes 로)."""
    return w + ("로" if not has_final(w) or is_rieul(w) else "으로")


def ida(w: str, ending: str = "") -> str:
    """copula: 이다 → 이며/인/이면 after a final consonant, 며/ㄴ/면 style after a vowel (the caller picks `ending`)."""
    return w + (("이" if has_final(w) else "") + ending)
