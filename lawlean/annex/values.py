# SPDX-License-Identifier: Apache-2.0
"""Exact values of annex table cells.

`parse(text)` types a cell only when the whole text is one value, range or sanction; anything else is None. Numbers are
exact decimals or fractions given as strings. Ranges keep which end is closed (이상 lower closed, 초과 lower open,
이하 upper closed, 미만 upper open, 이내 upper closed) and the word used; "a~b" does not say, so `closed` is null."""
from __future__ import annotations

import re
from fractions import Fraction

from . import amounts

MONEY_SCALE = {"원": 1, "천원": 10 ** 3, "만원": 10 ** 4, "십만원": 10 ** 5, "백만원": 10 ** 6, "천만원": 10 ** 7,
               "억원": 10 ** 8}
DURATION = ("개월", "일", "년", "주", "시간", "분")
QUANTITY = ("㎢", "㎡", "㎥", "㎞", "km/h", "km", "cm", "mm", "m", "㎏", "kg", "mg", "g", "톤", "t", "ℓ", "L", "㎖", "mL", "kW", "㎾",
            "kV", "V", "㎃", "mA", "A", "㏁", "Ω", "㏈", "dB", "℃", "ppm", "㎎", "마력", "명", "개소", "개", "대", "회", "점", "세",
            "배", "건", "호", "장", "척", "마리", "두", "주", "학점", "세대", "실", "층", "곳", "종", "급", "단", "칸", "면", "부", "권", "편")
RATE_WORDS = {"%": "%", "％": "%", "퍼센트": "%", "‰": "‰", "퍼밀": "‰"}
PARTS_OF = {"100": "%", "백": "%", "1천": "‰", "1000": "‰", "1,000": "‰", "천": "‰"}
BOUND_WORDS = {"이상": ("lower", True), "초과": ("lower", False), "이하": ("upper", True), "미만": ("upper", False),
               "이내": ("upper", True)}

NUM = r"(?:\d[\d,]*(?:\.\d+)?|[일이삼사오육칠팔구](?=\s?[십백천만억]))?(?:\s?[십백천만억조](?:\s?\d[\d,]*(?:\.\d+)?)?)*"
UNIT = "|".join(sorted({re.escape(u) for u in (*MONEY_SCALE, *DURATION, *QUANTITY, *RATE_WORDS)}, key=len, reverse=True))
RE_ATOM = re.compile(rf"^(?P<num>{NUM})\s?(?P<unit>{UNIT})?$")
RE_PARTS = re.compile(r"^(?P<whole>1,000|1000|100|1천|백|천|[1-9]\d*(?:만|억)?|1만|10만|100만)\s?분의\s?(?P<n>\d[\d,]*(?:\.\d+)?)$")
ATOM = rf"(?:(?:100|1천|1,000|\d+(?:만|억)?)\s?분의\s?\d[\d,.]*|(?:\d[\d,.]*|[십백천만억])(?:\s?[십백천만억조]|(?:\s|(?<![\d,.]))\d[\d,.]*)*\s?(?:{UNIT})?)"
BW = "이상|초과|이하|미만|이내"
RE_RANGE = re.compile(rf"^(?P<of>[^\d]{{0,30}}?)\s*(?P<a>{ATOM})\s*(?P<aw>{BW})"
                      rf"(?:\s*(?:[~∼～]\s*)?(?P<b>{ATOM})\s*(?P<bw>{BW}))?(?P<tail>\s*(?:인\s*(?:경우|것|자|사람)|일\s*때|의\s*경우)?)$")
RE_SPAN = re.compile(rf"^(?P<a>{ATOM})\s*[~∼～]\s*(?P<b>{ATOM})$")
# "40년 (30년∼50년)": a value with the span it may be chosen from
RE_ALLOWED = re.compile(rf"^(?P<a>{ATOM})\s?\(\s?(?P<lo>{ATOM})\s?[~∼～]\s?(?P<hi>{ATOM})\s?\)$")
RE_ACTION = re.compile(r"^(?:(?:등록|허가|지정|인가|면허|승인|자격|신고|인증)(?:의)?\s?(?:취소|말소)|경고|주의|시정\s?명령|개선\s?명령|"
                       r"시정\s?권고|(?:영업소?\s?|시설\s?)?폐쇄(?:\s?명령)?|견책|감봉|정직|강등|해임|파면)$")
RE_WITHDRAW = re.compile(r"^(?:(?:[가-힣]{1,6}\s?){0,2}(?:등록|허가|지정|인가|면허|승인|자격|인증)(?:의)?\s?(?:취소|말소)|감차\s?명령|"
                         r"시정\s?조치\s?명령)$")
RE_COMPARE = re.compile(rf"^(?P<sign>≤|≥|<|>)\s?(?P<a>{ATOM})$")
COMPARE = {"≤": "이하", "≥": "이상", "<": "미만", ">": "초과"}
RE_PER = re.compile(r"^(?P<per>(?:[가-힣㎏㎡㎥ℓ]{1,6}|kg|m|t)\s?(?:\d[\d,]*\s?(?:[가-힣㎏㎡㎥ℓ]{1,3}|kg|m|t)?)?)\s?당\s?(?P<a>\S.*?원)$")
RE_SUSPEND = re.compile(rf"^(?P<action>(?:[가-힣]{{1,8}}\s?){{0,3}}?(?:정지|감봉|정직))\s*(?P<a>\d+)\s?(?P<au>개월|일|년)"
                        r"(?:\s*(?P<b>\d+)\s?(?P<bu>개월|일))?$")


def fmt(v: Fraction) -> str:
    """A decimal string where it is exact, else "n/d"."""
    if v.denominator == 1:
        return str(v.numerator)
    d, k = v.denominator, 0
    for p in (2, 5):
        while d % p == 0:
            d //= p
    if d != 1:
        return f"{v.numerator}/{v.denominator}"
    while (v * 10 ** k).denominator != 1:
        k += 1
    n = int(abs(v) * 10 ** k)
    return ("-" if v < 0 else "") + f"{n // 10 ** k}.{n % 10 ** k:0{k}d}"


def _number(s: str) -> Fraction | None:
    s = s.strip()
    if re.fullmatch(r"\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?", s):
        return Fraction(s.replace(",", ""))
    got = amounts.value(s) if s and re.search(r"[십백천만억조]", s) else None
    return got[0] if got else None


def unit_kind(unit: str) -> str:
    return "money" if unit in MONEY_SCALE else "rate" if unit in RATE_WORDS.values() else \
        "duration" if unit in DURATION else "quantity"


def atom(text: str) -> dict | None:
    """One number with its unit: money in won, rates in % or ‰, fractions as "ratio", bare numbers without unit."""
    s = text.strip()
    m = RE_PARTS.match(s)
    if m:
        n = Fraction(m["n"].replace(",", ""))
        if m["whole"] in PARTS_OF:
            return {"type": "rate", "value": fmt(n), "unit": PARTS_OF[m["whole"]]}
        whole = _number(m["whole"])
        return {"type": "rate", "value": fmt(n / whole), "unit": "ratio"} if whole else None
    m = RE_ATOM.match(s)
    if not m or not m["num"]:
        return None
    unit = m["unit"] or ""
    num = m["num"].strip()
    if not unit and re.search(r"[십백천만억조]", num):      # "1조" is one set, not a trillion
        return None
    if "조" in num and unit not in MONEY_SCALE:
        return None
    if unit == "년" and re.fullmatch(r"(?:19|20)\d\d", num):   # a calendar year, not a period
        return None
    if unit in MONEY_SCALE:                           # "3백만원": the scale words belong to the number
        v = _number(num) if not re.fullmatch(r"[십백천만억조]", num) else None
        if v is None:
            return None
        return {"type": "money", "value": fmt(v * MONEY_SCALE[unit]), "unit": "원", "scale": MONEY_SCALE[unit]}
    v = _number(num)
    if v is None:
        return None
    if unit in RATE_WORDS:
        return {"type": "rate", "value": fmt(v), "unit": RATE_WORDS[unit]}
    if unit:
        return {"type": "duration" if unit in DURATION else "quantity", "value": fmt(v), "unit": unit}
    return {"type": "number", "value": fmt(v), "unit": None}


def _end(a: dict, word: str) -> dict:
    return {"value": a["value"], "closed": BOUND_WORDS[word][1], "word": word}


def parse(text: str) -> dict | None:
    s = " ".join((text or "").split())
    if not s or len(s) > 80:
        return None
    a = atom(s)
    if a:
        return a
    if RE_ACTION.match(s) or RE_WITHDRAW.match(s):
        return {"type": "action", "value": s.replace(" ", "")}
    m = RE_ALLOWED.match(s)
    if m:
        a, lo, hi = atom(m["a"]), atom(m["lo"]), atom(m["hi"])
        if a and lo and hi and a.get("unit") == lo.get("unit") == hi.get("unit") \
                and Fraction(lo["value"]) <= Fraction(a["value"]) <= Fraction(hi["value"]):
            return dict(a, allowed={"lower": lo["value"], "upper": hi["value"]})
        return None
    m = RE_SUSPEND.match(s)
    if m:
        parts = [{"value": m["a"], "unit": m["au"]}] + ([{"value": m["b"], "unit": m["bu"]}] if m["b"] else [])
        return {"type": "suspension", "action": m["action"].replace(" ", ""), "period": parts}
    m = RE_PER.match(s)
    if m:
        a = atom(m["a"])
        return dict(a, per=m["per"].strip()) if a and a["type"] == "money" else None
    m = RE_COMPARE.match(s)
    if m:
        a = atom(m["a"])
        if not a:
            return None
        word = COMPARE[m["sign"]]
        out = {"type": "range", "of_kind": a["type"], "unit": a["unit"], "lower": None, "upper": None}
        out[BOUND_WORDS[word][0]] = dict(_end(a, word), word=m["sign"])
        return out
    m = RE_SPAN.match(s)
    if m:
        lo, hi = atom(m["a"]), atom(m["b"])
        if not lo or not hi:
            return None
        if lo["type"] == "number":                    # "3∼5일": the unit is written once
            lo = {**hi, "value": lo["value"]}
        if lo["unit"] != hi["unit"] or lo["type"] != hi["type"]:
            return None
        return {"type": "range", "of_kind": hi["type"], "unit": hi["unit"], "lower": {"value": lo["value"], "closed": None,
                "word": "~"}, "upper": {"value": hi["value"], "closed": None, "word": "~"}}
    m = RE_RANGE.match(s)
    if m and not m["of"].rstrip().endswith(("-", "−", "－", "+", "±", "~", "∼", "～", "<", ">", "≤", "≥")):   # a sign
        first = atom(m["a"])
        second = atom(m["b"]) if m["b"] else None
        if not first or (m["b"] and not second):
            return None
        if second and (BOUND_WORDS[m["aw"]][0] == BOUND_WORDS[m["bw"]][0] or
                       (first["unit"] != second["unit"] and first["type"] != "number")):
            return None
        ref = second or first
        out = {"type": "range", "of_kind": ref["type"], "unit": ref["unit"], "lower": None, "upper": None}
        out[BOUND_WORDS[m["aw"]][0]] = _end(first, m["aw"])
        if second:
            out[BOUND_WORDS[m["bw"]][0]] = _end(second, m["bw"])
        if m["of"].strip():
            out["of"] = m["of"].strip()
        return out
    return None


# ---- units that a caption or a header declares ----------------------------------------------------------------
RE_DECLARED = re.compile(r"단위\s*[:：]?\s*([^)）\]〉>\n]{1,20})")
RE_PAREN = re.compile(r"[(（]\s*((?:%s))\s*[)）]" % "|".join(sorted({re.escape(u) for u in (
    *MONEY_SCALE, *RATE_WORDS, "일", "개월", "년", "명", "점", "개", "대", "㎡", "시간")}, key=len, reverse=True)))


def declared_unit(text: str) -> tuple[str, str] | None:
    """(unit, the words that declare it) of "(단위: 만원)" or "금액(원)"; None when none or several are named."""
    m = RE_DECLARED.search(text or "")
    if m:
        words = [w for w in re.split(r"[,ㆍ·/\s]+", m[1].strip()) if w]
        known = {*MONEY_SCALE, *RATE_WORDS, *DURATION, *QUANTITY}
        if len(words) == 1 and words[0] in known:
            return words[0], m[0].strip()
        return None
    found = {x[1] for x in RE_PAREN.finditer(text or "")}
    return (next(iter(found)), f"({next(iter(found))})") if len(found) == 1 else None


NOT_MONEY = re.compile(r"인원|정원|수량|횟수|점수|배점|등급|연도|년도|번호|비율|율$|기간|개월|일수|면적|거리|중량|용량|시간|연령|나이|차수")


def apply_unit(value: dict, unit: str, header: str) -> dict | None:
    """A bare number read in the declared unit; None when the header says the column measures something else."""
    if unit in MONEY_SCALE:
        if NOT_MONEY.search(header) and not re.search(r"금액|과태료|과징금|수수료|수당|액", header):
            return None
        return {"type": "money", "value": fmt(Fraction(value["value"]) * MONEY_SCALE[unit]), "unit": "원",
                "scale": MONEY_SCALE[unit]}
    unit = RATE_WORDS.get(unit, unit)
    return {"type": unit_kind(unit), "value": value["value"], "unit": unit}


def apply_to_range(value: dict, unit: str) -> dict:
    """A range of bare numbers read in the declared unit."""
    scale = MONEY_SCALE.get(unit)
    out = dict(value, unit="원" if scale else RATE_WORDS.get(unit, unit))
    out["of_kind"] = unit_kind(out["unit"])
    if scale:
        out["scale"] = scale
        for side in ("lower", "upper"):
            if out[side]:
                out[side] = dict(out[side], value=fmt(Fraction(out[side]["value"]) * scale))
    return out
