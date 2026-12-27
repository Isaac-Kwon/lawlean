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
               "이내": ("upper", True),
               "까지": ("upper", True)}              # of money only: "매월 10일까지" is a date

NUM = r"(?:\d[\d,]*(?:\.\d+)?|[일이삼사오육칠팔구](?=\s?[십백천만억]))?(?:\s?[십백천만억조](?:\s?\d[\d,]*(?:\.\d+)?)?)*"
UNIT = "|".join(sorted({re.escape(u) for u in (*MONEY_SCALE, *DURATION, *QUANTITY, *RATE_WORDS)}, key=len, reverse=True))
RE_ATOM = re.compile(rf"^(?P<num>{NUM})\s?(?P<unit>{UNIT})?$")
RE_PARTS = re.compile(r"^(?P<whole>1,000|1000|100|1천|백|천|[1-9]\d*(?:만|억)?|1만|10만|100만)\s?분의\s?(?P<n>\d[\d,]*(?:\.\d+)?)$")
ATOM = rf"(?:(?:100|1천|1,000|\d+(?:만|억)?)\s?분의\s?\d[\d,.]*|(?:\d[\d,.]*|[십백천만억])(?:\s?[십백천만억조]|(?:\s|(?<![\d,.]))\d[\d,.]*)*\s?(?:{UNIT})?)"
BW = "이상|초과|이하|미만|이내|까지"
RE_RANGE = re.compile(rf"^(?P<of>[^\d]{{0,30}}?)\s*(?P<a>{ATOM})\s*(?P<aw>{BW})"
                      rf"(?:\s*(?:[~∼～〜]\s*)?(?P<b>{ATOM})\s*(?P<bw>{BW}))?(?P<tail>\s*(?:인\s*(?:경우|것|자|사람)|일\s*때|의\s*경우)?)$")
RE_SPAN = re.compile(rf"^(?P<a>{ATOM})\s*[~∼～〜]\s*(?P<b>{ATOM})$")
# "40년 (30년∼50년)": a value with the span it may be chosen from
RE_ALLOWED = re.compile(rf"^(?P<a>{ATOM})\s?\(\s?(?P<lo>{ATOM})\s?[~∼～〜]\s?(?P<hi>{ATOM})\s?\)$")
RE_ACTION = re.compile(r"^(?:(?:등록|허가|지정|인가|면허|승인|자격|신고|인증)(?:의)?\s?(?:취소|말소)|경고|주의|시정\s?명령|개선\s?명령|"
                       r"시정\s?권고|(?:영업소?\s?|시설\s?)?폐쇄(?:\s?명령)?|견책|감봉|정직|강등|해임|파면)$")
# two measures of one rank side by side, for businesses that are registered and ones that only report
RE_WITHDRAW_CLOSE = re.compile(r"^(?:등록|허가|지정|신고)\s?(?:취소|말소)\s?[ㆍ·/]?\s?영업소?\s?폐쇄(?:\s?명령)?$")
# "제조업 (수입업) 허가취소": the business named twice, the other kind in brackets
# what is cancelled besides a permit: a selection, a recognition, a certificate, a finding, an entrusted office
CANCELLED = "등록|허가|지정|인가|면허|승인|자격|인증|선정|인정|증명|판정|대행|위탁|임명|영업"
RE_WITHDRAW = re.compile(r"^(?:(?:[가-힣]{1,6}\s?(?:\(\s?[가-힣]{1,6}업\s?\)\s?)?){0,2}(?:" + CANCELLED + r")(?:의)?\s?(?:취소|말소)|감차\s?명령|"
                         r"시정\s?조치\s?명령)$")
# "지정ㆍ등록 취소": one sanction over two kinds of permission
RE_WITHDRAW_BOTH = re.compile(r"^(?:등록|허가|지정|인가|면허|승인|자격|인증)\s?(?:[ㆍ·]\s?(?:등록|허가|지정|인가|면허|승인|자격|인증)\s?)+(?:의\s?)?(?:취소|말소)$")
RE_COMPARE = re.compile(rf"^(?P<sign>≤|≥|<|>)\s?(?P<a>{ATOM})$")
COMPARE = {"≤": "이하", "≥": "이상", "<": "미만", ">": "초과"}
RE_PER = re.compile(r"^(?P<per>(?:[가-힣㎏㎡㎥ℓ]{1,6}|kg|m|t|\d+\s?(?:KB|MB|GB|TB))\s?(?:\d[\d,]*\s?(?:[가-힣㎏㎡㎥ℓ]{1,3}|kg|m|t)?)?)\s?당\s?(?P<a>\S.*?원)$")
# the period may stand in brackets: "효력정지(180일)"
# words that end the name of a sanction that lasts a time: "영업정지", "사용중지", "판매금지", "재정지원 제한"
LASTING = "정지|중단|중지|금지|배제|제한|감봉|정직"
RE_SUSPEND = re.compile(rf"^(?P<action>(?:[가-힣]{{1,8}}\s?){{0,3}}?(?:{LASTING}))\s*(?P<open>\(\s?)?(?P<a>\d+)\s?(?P<au>개월|월|일|년)"
                        r"(?:\s*(?P<b>\d+)\s?(?P<bu>개월|일))?(?(open)\s?\))$")
# an action of a suspension that holds a whole measure before it, or a word joining two, is not one suspension:
# "경고 영업정지 10일" (two lines run together), "자격취소 또는 자격정지 6개월" (a choice)
# "제조 또는 판매업무 정지" names two businesses and stays one suspension: nothing before "또는" is a measure
RE_NOT_ONE = re.compile("(?:취소|말소|폐쇄|폐지|경고|주의|명령|정지|중단|중지|금지|배제)(?:또는|및)|^(?:경고|주의|시정명령|개선명령)(?=.)"
                        "|(?:취소|폐쇄).*(?:정지|중단|중지|금지|배제|제한)")
# "시정명령 승인취소": a correction order, then a cancellation; two lines of one cell, one per count of violations
RE_ORDER_THEN_CANCEL = re.compile(r"^(?:시정|개선|보완)\s?명령\s(?:등록|허가|지정|인가|승인|자격|인증)\s?(?:취소|말소)$")
# "지정취소 지정취소": the measures of two items run together in one cell, not one measure
RE_SAID_TWICE = re.compile(r"((?:취소|말소|폐쇄)(?:\s?명령)?)$")


def _twice(s: str) -> bool:
    words = s.split(" ")
    return len(words) in (2, 3) and len(set(words)) == 1 and bool(RE_SAID_TWICE.search(words[0]))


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


FOREIGN = {"달러"}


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


# "6개월 미만의 기간을 단위로 하여 총 1년 이내": up to the total, granted in steps
RE_IN_STEPS = re.compile(r"^(?P<step>\d+\s?(?:년|개월|일))\s?(?P<w>미만|이하|이내)의? ?기간을 단위로 (?:하여 )?"
                         r"총 ?(?P<total>\d+\s?(?:년|개월|일)) ?이내$")


# "000,000.0", "0000원", "0 0 0": zeros that stand where a form's figure is to be written. "0" and "0.00" are figures.
RE_PLACEHOLDER = re.compile(r"(?:0(?:[,\s]?0)+(?:\.0+)?|[○〇◯](?:[,\s.]?[○〇◯])*)\s?(?:천원|만원|원|%|명|점|개|건|㎡|㎥|m|㎞|kg|㎏)?")


def parse(text: str) -> dict | None:
    s = " ".join((text or "").split())
    if not s or len(s) > 80 or RE_PLACEHOLDER.fullmatch(s):
        return None
    a = atom(s)
    if a:
        return a
    if _twice(s):
        return None
    if RE_ORDER_THEN_CANCEL.match(s):
        return None
    if RE_ACTION.match(s) or RE_WITHDRAW.match(s) or RE_WITHDRAW_BOTH.match(s) or RE_WITHDRAW_CLOSE.match(s):
        return {"type": "action", "value": s.replace(" ", "")}
    m = RE_IN_STEPS.match(s)
    if m:
        total, step = atom(m["total"]), atom(m["step"])
        return {"type": "range", "of_kind": "duration", "unit": total["unit"], "lower": None,
                "upper": _end(total, "이내"), "in_steps": {"value": step["value"], "unit": step["unit"], "word": m["w"]}}
    m = RE_ALLOWED.match(s)
    if m:
        a, lo, hi = atom(m["a"]), atom(m["lo"]), atom(m["hi"])
        if a and lo and hi and a.get("unit") == lo.get("unit") == hi.get("unit") \
                and Fraction(lo["value"]) <= Fraction(a["value"]) <= Fraction(hi["value"]):
            return dict(a, allowed={"lower": lo["value"], "upper": hi["value"]})
        return None
    m = RE_SUSPEND.match(s)
    if m and not RE_NOT_ONE.search(m["action"].replace(" ", "")):
        parts = [{"value": m["a"], "unit": "개월" if m["au"] == "월" else m["au"]}] + ([{"value": m["b"], "unit": m["bu"]}] if m["b"] else [])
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
        if "까지" in (m["aw"], m["bw"]) and ref["type"] != "money":
            return None
        out = {"type": "range", "of_kind": ref["type"], "unit": ref["unit"], "lower": None, "upper": None}
        out[BOUND_WORDS[m["aw"]][0]] = _end(first, m["aw"])
        if second:
            out[BOUND_WORDS[m["bw"]][0]] = _end(second, m["bw"])
        if m["of"].strip():
            out["of"] = m["of"].strip()
        return out
    return None


# a label that states its bracket in a sentence: "... 재산 피해가 50억원 이상 100억원 미만인 경우"
# (a figure in the words before it is allowed only where it numbers something: "제3자", "법 제16조의3제3항")
RE_SENTENCE = re.compile(rf"^(?P<pre>(?:[^\d]|(?<=제)\d+|(?<=조의)\d+)*?)(?<![\d,.])(?P<range>{ATOM}\s?(?:을|를)?\s?(?:{BW})"
                         rf"(?:\s*{ATOM}\s?(?:을|를)?\s?(?:{BW}))?)\s?(?:인|일|의|하는|한)?\s?(?:경우|때|것|자|사람)\.?$")
# the list marker before it ("10)", "(2)", "다.")
RE_LIST_MARKER = re.compile(r"^(?:\(?\d{1,3}\)|\d{1,3}\.(?!\d)|\(?[가-힣]\)|[가-힣]\.|[①-⑳])\s*")
# words that give the label a second branch or turn the range round: the number then does not decide the row
RE_BRANCHED = re.compile("거나|(?:경우|때) 또는|제외|아닌|이외|외의|다만|각각|마다|않는 범위")


def sentence_range(text: str) -> dict | None:
    """The bracket a row label states in a sentence that ends with it ("…피해가 1억원 이상 10억원 미만인 경우"): one
    range with its unit, no other figure in the label and no second branch. None for anything else."""
    s = " ".join((text or "").split())
    while m := RE_LIST_MARKER.match(s):
        s = s[m.end():]
    m = RE_SENTENCE.match(s)
    if not m or not m["pre"].strip() or RE_BRANCHED.search(m["pre"]):
        return None
    got = parse(re.sub(rf"\s?(?:을|를)\s?(?=(?:{BW}))", " ", m["range"]))
    if not got or got["type"] != "range" or got.get("unit") is None or got.get("of"):
        return None
    return dict(got, of=m["pre"].strip())


# units of measure read only where they cannot move the line between the keys and the values of a table: in the labels
# that bracket rows and columns, and in cells already known to hold what a row gives
MEASURES = ("W", "kW", "㎾", "인", "차로", "학급", "병상", "필지", "호봉", "Hz", "kHz", "MHz", "GHz", "㎐", "㎑", "㎒", "㎓", "MW", "GW",
            "kWh", "MWh", "㎾h", "kVA", "MVA", "㎸", "t/h", "톤/일", "㎥/일", "㎥/h", "m/s", "㎞/h", "g/km", "g/㎞", "g/kWh",
            "g/㎾h", "g/㎾H", "g/테스트", "㎉/㎏", "㎫", "MPa", "kPa", "㎘", "㎤", "㏄", "cc", "㎜", "㎝", "㎠", "㎍", "lx", "룩스",
            "데시벨", "베크렐", "테라베크렐", "미터", "밀리미터", "센티미터", "킬로미터", "제곱미터", "세제곱미터",
            "제곱킬로미터", "리터", "그램", "킬로그램", "와트", "킬로와트", "메가와트", "볼트", "킬로볼트")
RE_MEASURE = re.compile(r"(?<=[\d십백천만억])\s?(%s)(?![A-Za-z/㎞㎥])" % "|".join(
    re.escape(u) for u in sorted(MEASURES, key=len, reverse=True)))


def parse_measured(text: str, label: bool = False) -> dict | None:
    """A quantity or a range in one of the MEASURES, the unit as written. With `label`, a sentence that states the
    bracket of its row is read too. None where two units or a count in "개" stand in the text."""
    s = " ".join((text or "").split())
    units = set(RE_MEASURE.findall(s))
    if len(units) != 1 or re.search(r"\d\s?개(?!월)", s):
        return None
    stand = RE_MEASURE.sub("개", s)
    got = parse(stand) or (sentence_range(stand) if label else None)
    if not got or got["type"] not in ("quantity", "range") or got.get("unit") != "개":
        return None
    return dict(got, unit=units.pop())


# ---- units that a caption or a header declares ----------------------------------------------------------------
RE_DECLARED = re.compile(r"단위\s*[:：]?\s*([^)）\]〉>\n]{1,20})")
RE_PAREN = re.compile(r"[(（]\s*((?:%s))\s*[)）]" % "|".join(sorted({re.escape(u) for u in (
    *MONEY_SCALE, *RATE_WORDS, "일", "개월", "년", "명", "점", "개", "대", "㎡", "시간")}, key=len, reverse=True)))


RE_LEGEND = re.compile(r"(?<![A-Za-z가-힣\d])[A-Za-z][A-Za-z\d]?\s*[:：]")


def in_legend(text: str, at: int) -> bool:
    """"L: 로우터의 길이 (단위: m)": the line explains a symbol of a formula, and the unit is the symbol's, not the
    table's."""
    return bool(RE_LEGEND.search(text[:at].rsplit("\n", 1)[-1]))


def declared_unit(text: str) -> tuple[str, str] | None:
    """(unit, the words that declare it) of "(단위: 만원)" or "금액(원)"; None when none or several are named."""
    m = RE_DECLARED.search(text or "")
    if m and in_legend(text, m.start()):
        return None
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
    if unit in FOREIGN:
        # money, but not won: a type of its own, so that no reader of "money" answers it as won
        return {"type": "foreign_money", "value": value["value"], "unit": unit}      # which dollar: `context.currencies`
    unit = RATE_WORDS.get(unit, unit)
    return {"type": unit_kind(unit), "value": value["value"], "unit": unit}


def apply_to_range(value: dict, unit: str) -> dict:
    """A range of bare numbers read in the declared unit."""
    scale = MONEY_SCALE.get(unit)
    out = dict(value, unit="원" if scale else RATE_WORDS.get(unit, unit))
    out["of_kind"] = unit_kind(out["unit"])
    if unit in FOREIGN:
        out["of_kind"] = "foreign_money"
    if scale:
        out["scale"] = scale
        for side in ("lower", "upper"):
            if out[side]:
                out[side] = dict(out[side], value=fmt(Fraction(out[side]["value"]) * scale))
    return out


# ---- cells that say how a value is computed -------------------------------------------------------------------
# Typed apart from `parse`, for value cells only: they name no key and no header. "value" keeps the words, so a reader
# that knows no such type finds no number in it.
WON = r"\d[\d,]*(?:\s?[십백천만억]+(?:\s?\d[\d,]*)?)*\s?원"
PART = r"(?:100|1000|1,000|1천|백|천|1만)\s?분의\s?\d+(?:\.\d+)?"
RE_MULTIPLE = re.compile(rf"^(?:(?P<cap>{WON})(?:의\s?(?:범위|범위\s?내)|\s?한도)에서\s)?(?P<of>.{{2,60}}?)"
                         rf"(?:의\s?(?P<of_f>\d+(?:\.\d+)?\s?배|{PART}|\d+/\d+|\d+(?:\.\d+)?\s?(?:[%％]|퍼센트))"
                         rf"|\s?(?:×|\s[xX]\s)\s?(?P<x_f>\d+(?:\.\d+)?\s?배|{PART}|\d+/\d+|\d+(?:\.\d+)?\s?[%％]|0\.\d+))"
                         r"(?P<most>\s?(?:이하|이내)(?:의\s?(?:금액|과태료))?)?(?:에\s?(?:해당|상당)하는\s?금액)?$")
RE_BASE = re.compile(r"(?:액|가액|가격|원가|정가|요금|사용료|수수료|임대료|대가|비용|임금|사업비|공사비|수익)(?:\([^()]*\))?$")
RE_NOT_BASE = re.compile(r"\d\s?[십백천만억]*원|[×÷+＋=\[\]]|\s[-−]\s|중\s|,|\d\s?배|분의|[%％]|^\(")
RE_PER_COUNT = re.compile(rf"^(?P<of>.{{2,90}}?)에\s?(?P<per>{WON})을\s?곱한\s?금액(?:과\s?(?P<floor>{WON})\s?중\s?(?:큰|많은)\s?금액)?"
                          rf"(?:\s?\((?P<cap>{WON})을\s?한도로\s?한다\))?$")
RE_LINEAR = re.compile(rf"^(?P<base>{WON})\s?\+\s?[\[{{]?\s?\((?P<of>[가-힣 ]{{1,20}}?)\s?[-−–]\s?(?P<over>{WON})\)"
                       rf"\s?[×xX]\s?(?P<f>{PART}|\d+/\d+|\d+(?:\.\d+)?\s?[%％]|0\.\d+)\s?[\]}}]?$")
SHARE = r"(?:[가-하][)\.]\s?)?([가-힣][가-힣ㆍ·]{0,11})\s?(\d+(?:\.\d+)?)\s?[%％]"
RE_SHARES = re.compile(rf"^(?:{SHARE}\s?,?\s?){{2,}}$")
NEXT = r"(?:다음\s?(?:연도|해)\s)"
RE_PERIOD = re.compile(rf"^(?P<y>{NEXT})?(?P<m>\d{{1,2}})월(?:\s?(?P<d>\d{{1,2}})일)?\s?부터\s?(?P<y2>{NEXT})?"
                       r"(?P<m2>\d{1,2})월(?:\s?(?:(?P<d2>\d{1,2})일|(?P<end>말일)))?\s?까지$")
# "1일 과징금 금액: 생산능력(수입량) 1톤당 1,500원": the amount for one of a named quantity
RE_PER_ONE = re.compile(rf"^(?:(?P<label>(?:1일\s?(?:당\s?)?)?[가-힣 ]{{0,12}}?(?:금액|과징금|과태료|수수료|사용료))\s?[:：]\s?)?"
                        rf"(?P<of>[가-힣()][가-힣()ㆍ· ]{{1,24}}?)\s1\s?(?P<u>톤|㎏|kg|건|명|개|대|㎡|마리|회)당\s?(?P<per>{WON})$")
RE_NOT_PER = re.compile("초과|이상|이하|미만|마다|추가|가산")
RE_CAPPED_PER = re.compile(rf"^(?P<cap>{WON})(?:의\s?범위|\s?한도)에서\s(?P<of>.{{2,40}}?)\s?1\s?(?P<u>대|건|명|개|회)당\s?(?P<per>{WON})$")
RE_STEPPED = re.compile(rf"^(?P<base>{WON})에\s?(?P<from>\d+)일째부터\s?(?:계산|기산)하여\s?(?:매\s?)?1일(?:마다|당)\s?(?P<per>{WON})씩?을?"
                        rf"\s?(?:더한|가산한)\s?금액(?:\.?\s?다만,\s?(?:과태료의\s?)?총액은\s?(?P<cap_of>[^.]{{0,30}}?)(?P<cap>{WON})"
                        rf"(?:을\s?(?:넘지\s?못한다|넘을\s?수\s?없다|초과하지\s?못한다|초과할\s?수\s?없다)))?\.?$")
# "6개월간 유류세 보조금 지급정지", "1개월의 운항정지": a suspension written period first
RE_PERIOD_FIRST = re.compile(r"^(?P<a>\d+)\s?(?P<au>개월|월|년|일)(?:간)?(?:의)?\s?(?P<action>[가-힣][가-힣 ]{0,20}?(?:정지|중단|중지|금지|배제|제한))$")
RE_AT_COST = re.compile(r"^실비\s?\(\s?상한액?\s?[:：]?\s?(?P<n>\d[\d,]*)\s?(?P<won>원)?\s?\)$")


def _factor(s: str) -> str | None:
    s = s.replace(" ", "")
    if s.endswith("배"):
        v = _number(s[:-1])
    elif s.endswith(("%", "％", "퍼센트")):
        v = Fraction(s.rstrip("%％퍼센트").replace(",", "")) / 100
    elif "분의" in s:
        whole, n = s.split("분의")
        w = _number(whole)
        v = Fraction(n) / w if w else None
    elif "/" in s:
        n, d = s.split("/")
        v = Fraction(int(n), int(d)) if int(d) else None
    else:
        v = Fraction(s)
    return None if v is None else fmt(v)


def _won(s: str | None) -> str | None:
    got = atom(s) if s else None
    return got["value"] if got and got["type"] == "money" else None


# "상담소 업무의 폐지": closing a business, as a sanction (in value cells only)
RE_CLOSE_BUSINESS = re.compile(r"^(?:[가-힣]{1,12}(?:[ㆍ·][가-힣]{1,12})?\s?)?(?:업무|사업)의?\s?폐지$")


def range_in_won(text: str) -> dict | None:
    """A range of money whose amounts leave out "원" because the table declares it: "1억 초과 ~ 2억 이하"."""
    got = parse(re.sub(r"(?<=[십백천만억조])(?=\s*(?:이상|초과|이하|미만))", "원", text or ""))
    return got if got and got["type"] == "range" and got["unit"] == "원" else None


def _sanction(s: str) -> dict | None:
    if RE_CLOSE_BUSINESS.match(s):
        return {"type": "action", "value": s.replace(" ", "")}
    m = RE_PERIOD_FIRST.match(s)
    # "1개월 이내 사업정지" is at most that long, not a suspension of that length
    if m and re.match("이내|이상|이하|범위|미만|초과", m["action"]):
        return None
    if m:
        return {"type": "suspension", "action": m["action"].replace(" ", ""),
                "period": [{"value": m["a"], "unit": "개월" if m["au"] == "월" else m["au"]}]}
    got = parse(s)
    return got if got and got["type"] in ("action", "suspension") else None


def parse_expression(text: str) -> dict | None:
    """A multiple or share of a named base, an amount per counted thing, a base plus a rate of an excess, shares that
    add to the whole, a period of the year, or actual cost under a cap: only when the whole cell is that and no more."""
    s = " ".join((text or "").split())
    if not s or len(s) > 200:
        return None
    one = _sanction(s)
    if one:
        return one
    options = [_sanction(x) for x in s.split(" 또는 ")]
    # "폐쇄 조업정지 30일" is two measures run together by the layout, not one suspension
    if len(options) > 1 and all(options) and not any(re.search("(?:취소|폐쇄).*(?:정지|중단)", o.get("action", ""))
                                                     for o in options):
        return {"type": "alternatives", "value": s, "options": options}
    measures = [_sanction(x) for x in s.split(" 및 ")]
    if len(measures) > 1 and all(measures):                  # both at once
        return {"type": "combined", "value": s, "measures": measures}
    m = RE_PER_ONE.match(s)
    if m and not RE_NOT_PER.search(m["of"]) and _won(m["per"]):
        # its own type, not a product: the bounds of such a charge ("과징금 하한은 150만원") stand in the general rules,
        # and a calculator must not take the cell for the whole amount before it reads them
        return {"type": "per_unit", "value": s, "of": f"{m['of'].strip()} ({m['u']})", "factor": _won(m["per"]), "unit": "원"}
    m = RE_CAPPED_PER.match(s)
    if m and not RE_NOT_PER.search(m["of"]) and _won(m["per"]) and _won(m["cap"]):
        return {"type": "product", "value": s, "of": f"{m['of'].strip()} ({m['u']})", "factor": _won(m["per"]),
                "cap": _won(m["cap"]), "floor": None, "at_most": False, "unit": "원"}
    m = RE_STEPPED.match(s)
    if m:
        got = {k: _won(m[k]) for k in ("base", "per", "cap")}
        if any(m[k] and got[k] is None for k in got):
            return None
        per = re.search(r"(\S+ 1\s?[대건명개곳]|\S+\s?1대|1대|1건|1명)당", m["cap_of"] or "")
        return {"type": "stepped", "value": s, "base": got["base"], "from_day": int(m["from"]), "per_day": got["per"],
                "cap": got["cap"], "unit": "원", **({"cap_per": per[1]} if per else {})}
    m = RE_MULTIPLE.match(s)
    if m:
        of, f = m["of"].strip(), _factor(m["of_f"] or m["x_f"])
        if f is None or not RE_BASE.search(of) or RE_NOT_BASE.search(of) or m["cap"] and _won(m["cap"]) is None:
            return None
        return {"type": "product", "value": s, "of": of, "factor": f, "cap": _won(m["cap"]), "floor": None,
                "at_most": bool(m["most"]), "unit": None}
    m = RE_PER_COUNT.match(s)
    if m:
        got = {k: _won(m[k]) for k in ("per", "floor", "cap")}
        if any(m[k] and got[k] is None for k in got):
            return None
        return {"type": "product", "value": s, "of": m["of"].strip(), "factor": got["per"], "cap": got["cap"],
                "floor": got["floor"], "at_most": False, "unit": "원"}
    m = RE_LINEAR.match(s)
    if m:
        base, over, f = _won(m["base"]), _won(m["over"]), _factor(m["f"])
        if None in (base, over, f):
            return None
        return {"type": "linear", "value": s, "base": base, "of": m["of"].strip(), "over": over, "factor": f, "unit": "원"}
    if RE_SHARES.match(s):
        shares = [(name, Fraction(v)) for name, v in re.findall(SHARE, s)]
        if sum(v for _, v in shares) != 100 or len({n for n, _ in shares}) != len(shares):
            return None
        return {"type": "shares", "value": s, "shares": [{"of": n, "rate": fmt(v)} for n, v in shares], "unit": "%"}
    m = RE_PERIOD.match(s)
    if m:
        first, last = int(m["m"]), int(m["m2"])
        days = [int(x) for x in (m["d"], m["d2"]) if x]
        if not (1 <= first <= 12 and 1 <= last <= 12 and all(1 <= d <= 31 for d in days)) \
                or bool(m["d"]) != bool(m["d2"] or m["end"]):
            return None
        ahead = 1 if m["y"] else 0
        return {"type": "period", "value": s, "unit": None,
                "from": {"year_after": ahead, "month": first, "day": int(m["d"]) if m["d"] else None},
                "to": {"year_after": 1 if m["y2"] else ahead, "month": last,
                       "day": "end" if m["end"] else int(m["d2"]) if m["d2"] else None}}
    m = RE_AT_COST.match(s)
    if m:
        return {"type": "at_cost", "value": s, "cap": fmt(Fraction(m["n"].replace(",", ""))),
                "unit": "원" if m["won"] else None}
    return None
