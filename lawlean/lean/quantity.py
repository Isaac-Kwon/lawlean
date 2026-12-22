# SPDX-License-Identifier: Apache-2.0
"""Numbers in statutes as typed values (N1.1): Korean wording and sym names → values → Lean terms.

Deterministic and conservative: a number is a value only when its unit or marker says what it is (일, 개월, 년, 세,
원, 명, 회, N분의 M, 퍼센트, 배, ㎡ …, 제N조). A bare number, an ordinal (제3자, 제1심, 5급) or a trailing index
(사유2) is not a value. What is not understood stays as it was and is counted; nothing is guessed.

Value (JSON form, also used in reports; Lean form in lean/Lawlean/Quantity.lean):

    {"t": "period", "years": 1, "months": 6}     components as written, never normalised (1년 ≠ 12개월)
    {"t": "age", "years": 18}                     {"t": "money", "won": 30000000}
    {"t": "count", "n": 3, "unit": "명"}          {"t": "ratio", "num": 5, "den": 100}   (100분의 5, as written)
    {"t": "times", "num": 15, "den": 10}          (1.5배)
    {"t": "freq", "n": 1, "per": {period}}        (연 1회)
    {"t": "amount", "num": 300, "den": 1, "unit": "㎡"}
    {"t": "day", "month": 3, "day": 31}           (3월 31일; day 0 = 말일)    {"t": "date", "year": …, "month": …, "day": …}
    {"t": "ref", "uid": "L011357.A28"}            {"t": "bound", "cmp": "le", "v": {value}}

Names: `parse_name("30일이내")` → stem "□" and one value; `parse_name("임기3년")` → stem "임기□". Article references
in names are kept as unresolved specs and resolved where they are used (`resolve_ref`), since "제1항" means the
first paragraph of the article that uses it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction
from functools import lru_cache

SLOT = "□"
_P_KEYS = ("years", "months", "weeks", "days", "hours", "minutes")
_CMP = {"이내": "le", "이하": "le", "내": "le", "안": "le", "까지": "le", "넘지아니하는": "le", "넘지않는": "le",
        "미만": "lt", "이상": "ge", "초과": "gt", "넘는": "gt"}
_GANADA = "가나다라마바사아자차카타파하"

# ── numbers ─────────────────────────────────────────────────────────────────────────────────────────────────────
_DIG = r"\d+(?:,\d{3})*(?:\.\d+)?"
NUMBER = rf"(?<![\d.,]){_DIG}(?:\s?[억만천백십](?:\s?{_DIG})?)*"
_NTOK = re.compile(rf"({_DIG})|([억만천백십])")
_SMALL = {"천": 1000, "백": 100, "십": 10}


def number(text: str) -> Fraction:
    """'1억5천만' → 150000000, '2천500' → 2500, '1.5' → 3/2."""
    total = section = Fraction(0)
    num = None
    for digits, unit in _NTOK.findall(text):
        if digits:
            num = Fraction(digits.replace(",", ""))
        elif unit in _SMALL:
            section += (1 if num is None else num) * _SMALL[unit]
            num = None
        else:
            total += ((section + (num or 0)) or 1) * (10 ** 4 if unit == "만" else 10 ** 8)
            section, num = Fraction(0), None
    return total + section + (num or 0)


def _int(f: Fraction) -> int | None:
    return int(f) if f.denominator == 1 else None


def _frac(f: Fraction, written: str) -> tuple[int, int]:
    """num/den as written: '1.5' → 15/10, '5' → 5/1."""
    if "." in written:
        dec = written.split(".")[1]
        dec = re.match(r"\d+", dec).group(0)
        den = 10 ** len(dec)
        return int(f * den), den
    return int(f), 1


# ── units ───────────────────────────────────────────────────────────────────────────────────────────────────────
# after a number; order matters (longest first). Lookaheads keep words such as 세대, 배상, 대상 out.
_AFTER_END = r"(?=\s|$|[^가-힣]|이상|이하|이내|미만|초과|을|를|이|가|의|에|으로|로|까지|부터|만|씩|당|마다|째|이며|이고|과|와|도|은|는)"
PERIOD_UNITS = [("개월", "months"), ("년", "years"), ("주일", "weeks"), ("주", "weeks"), ("일", "days"),
                ("시간", "hours"), ("분", "minutes")]
COUNT_UNITS = ["개소", "개국", "개사", "차례", "세대", "가구", "필지", "마리", "그루", "명", "인", "회", "건", "개", "번", "촌", "좌",
               "척", "대", "곳", "표", "석", "층"]
AMOUNT_UNITS = [("제곱킬로미터", "㎢"), ("제곱미터", "㎡"), ("평방미터", "㎡"), ("㎡", "㎡"), ("㎢", "㎢"), ("킬로미터", "km"),
                ("㎞", "km"), ("km", "km"), ("센티미터", "cm"), ("㎝", "cm"), ("cm", "cm"), ("밀리미터", "mm"), ("㎜", "mm"),
                ("mm", "mm"), ("미터", "m"), ("m", "m"), ("킬로그램", "kg"), ("㎏", "kg"), ("kg", "kg"), ("톤", "t"),
                ("리터", "L"), ("ℓ", "L"), ("헥타르", "ha"), ("㏊", "ha"), ("데시벨", "dB"), ("㏈", "dB"), ("dB", "dB"),
                ("킬로와트", "kW"), ("㎾", "kW"), ("kW", "kW"), ("마력", "hp"), ("킬로볼트", "kV"), ("볼트", "V")]
_NO_AFTER = {"년": r"(?!도|월|분|생|차|째|제|수)", "주": r"(?!식|주|택|권|소|요|민|된|로|체|관|장|의\s*주식)",
             "일": r"(?!반|자|대|정|체|련|괄|시|용|선|원|치|종|단|상)", "분": r"(?!의|기|할|야|류|리|배|담|쟁|석|만)",
             "시간": "", "개월": "",
             "인": r"(?!정|가|상|하|수|지|증|원|력|권|공|도|접|출|근|별|적|용|터|천|명|구|사|격|건|과|한|계|식|쇄|센|자)",
             "회": r"(?!사|계|원|장|기|복|피|수|담|신|부|생|칙|람|합|교|견|전|비|차|분)",
             "번": r"(?!호|지|째|역|식|복|창|성|안)", "대": r"(?!상|통|학|한|리|표|법|체|신|가|금|출|응|비|규|행|책|하|외|회|기|조|화|여|국|로|안|수|주|부|도|형|우|장|별|폭|략)",
             "표": r"(?!시|준|본|지|결|현|기|명|창|절|제|를|에|로)", "석": r"(?!방|유|탄|재|사|면|좌)",
             "층": r"(?!간|별|수)", "곳": "", "건": r"(?!축|설|강|전|물|조|당|수|별)",
             "개": r"(?!월|인|별|정|발|선|시|최|설|입|방|편|요|념|소|국|사|척|폐|업|간|체|략|조|통|량|봉|재|성)",
             "명": r"(?!령|칭|시|단|부|확|예|백|함|목|세|분|복|소|사)",
             "척": r"(?!도)", "세대": "", "가구": "", "필지": "", "마리": "", "그루": "", "차례": "", "개소": "",
             "개국": "", "개사": "", "주일": "", "세": r"(?!대|금|액|율|무|입|출|기|법|부|목|외|관|제|수|입|월|계|칙|탁)"}

_P_ALT = "|".join(u for u, _ in PERIOD_UNITS)
_C_ALT = "|".join(COUNT_UNITS)
_A_ALT = "|".join(re.escape(u) for u, _ in AMOUNT_UNITS)
_CMP_RE = r"(?:\s?(이내|이하|미만|이상|초과|내(?!지|용|부|역|외|국|년|에서)|안(?=에|으로|\s|$)|까지|넘(?:지\s?(?:아니하|않)는|는)|(?:을|를)\s?넘(?:지\s?(?:아니하|않)는|는)))?"


@dataclass
class Match:
    start: int
    end: int
    value: dict | None = None          # a value, or None for a reference (see `ref`)
    ref: dict | None = None            # unresolved reference spec
    kind: str = "value"                # value | ref | ordinal | index

    @property
    def span(self) -> tuple[int, int]:
        return self.start, self.end


def _period(unit: str, n: int) -> dict:
    return {"t": "period", dict(PERIOD_UNITS)[unit]: n}


def _bound(v: dict, word: str | None) -> dict:
    if not word:
        return v
    w = re.sub(r"\s|을|를", "", word)
    return {"t": "bound", "cmp": _CMP.get(w, "gt" if w.startswith("넘는") else "le"), "v": v}


# compound periods "1년 6개월", "2년6개월"
_COMPOUND = re.compile(rf"(?<![\d.,])(\d+)\s?년\s?(\d+)\s?개월{_CMP_RE}")
_FRACTION = re.compile(rf"({NUMBER})\s?분의\s?({NUMBER}){_CMP_RE}")
_PERCENT = re.compile(rf"({NUMBER})\s?(?:퍼센트|%|％|프로(?!그|세|젝|토))(?:\s?포인트)?{_CMP_RE}")
_TIMES = re.compile(rf"({NUMBER})\s?배(?![상치정출제우당분려포송관기아심경임서역율양추열])(?:수)?{_CMP_RE}")
_MAJORITY = re.compile(r"과반수")
_HALF = re.compile(r"(?<![가-힣])반수" + _CMP_RE)                  # 반수 이상: half or more (과반수 is more than half)
_HALF_TIMES = re.compile(r"(?<![\d.,])(\d+)\s?할(?!인|부|당|애|지)" + _CMP_RE)   # 5할 = 5/10 (a tenth is one 할)
_SINO = {"일": 1, "이": 2, "삼": 3, "사": 4, "오": 5, "육": 6, "칠": 7, "팔": 8, "구": 9}
_SINO_NUM = r"(?:[일이삼사오육칠팔구]?십)?[일이삼사오육칠팔구]|[일이삼사오육칠팔구]?십"
_SINO_FRACTION = re.compile(rf"(?<![가-힣])({_SINO_NUM})\s?분의\s?({_SINO_NUM}){_CMP_RE}")   # 삼분의 이
# a period read against an event: 7일 전까지 (at least 7 days before), 180일을 지나면 (more than), 3년이 지나지 아니한
_BEFORE = re.compile(r"(?<![가-힣])전(까지|에|의)?(?![가-힣])")
_ELAPSED = re.compile(r"\s?(?:이|가|을|를)?\s?(지나지\s?(?:아니한|아니하는|아니하|않은|않는|않)|지나면|지난|지나서|경과하지\s?(?:아니한|아니하는|아니하|않은|않는|않)|경과한|경과하면|경과)")
_BASE = re.compile(r"(재적|출석)\s?(?:위원|의원|이사|사원|주주|구성원|인원|회원|대의원|심사위원)?(?:의|\s)?[^.;,]{0,10}$")
_ANCHOR = re.compile(r"(날|때|다음\s?날)부터\s?$")
_DATE = re.compile(r"(?<![\d.,])(\d{4})\s?년\s?(\d{1,2})\s?월\s?(\d{1,2})\s?일" + _CMP_RE)
_DAY = re.compile(r"(?<![\d.,])(\d{1,2})\s?월\s?(?:(\d{1,2})\s?일|말(?:일)?)" + _CMP_RE)
_OLD_MONTHS = re.compile(r"(?<![\d.,])(\d{1,2})\s?월(?=\s?(?:이내|이하|이상|미만|초과|간|경과|마다|내(?!지)))" + _CMP_RE)
_NATIVE = {"한": 1, "두": 2, "세": 3, "네": 4, "다섯": 5, "여섯": 6, "일곱": 7, "여덟": 8, "아홉": 9, "열": 10}
_NAT = "|".join(_NATIVE)
_OLD_MONTHS_FROM = re.compile(r"부터\s?(\d{1,2})\s?월(?!\s?\d|\s?말)")     # 안 날부터 3월: three months
_FREQ = re.compile(rf"(매(?:년|월|주|일|분기|반기)|연|년|월|주|1일|하루|분기|반기|(\d+)\s?(년|개월|주|일)(?:에|마다|간)?)\s?(?:에\s?)?"
                   rf"(\d+|{_NAT})\s?(?:회|번){_CMP_RE}")
_NATIVE_CNT = re.compile(rf"(?<![가-힣])({_NAT})\s?(번|명|차례|사람|개)(?![가-힣]*(?:월|사|년))" + _CMP_RE)
_AGE = re.compile(rf"(?:만\s?)?(?<![\d.,])(\d+)\s?세{_NO_AFTER['세']}{_CMP_RE}")
_MONEY = re.compile(rf"({NUMBER})\s?원(?![칙인장자본고래격조활회료형천])" + _CMP_RE)
_PER = re.compile(rf"({NUMBER})\s?({_P_ALT})(?:간|동안)?" + _CMP_RE)
_CNT = re.compile(rf"({NUMBER})\s?({_C_ALT})" + _CMP_RE)
_AMT = re.compile(rf"({NUMBER})\s?({_A_ALT})(?![a-zA-Z])" + _CMP_RE)
_FREQ_PER = {"년": {"years": 1}, "연": {"years": 1}, "매년": {"years": 1}, "월": {"months": 1}, "매월": {"months": 1},
             "주": {"weeks": 1}, "매주": {"weeks": 1}, "일": {"days": 1}, "매일": {"days": 1}, "1일": {"days": 1},
             "하루": {"days": 1}, "분기": {"months": 3}, "매분기": {"months": 3}, "반기": {"months": 6},
             "매반기": {"months": 6}}

# references: 제15조의2제1항제3호가목, 제1항, 제2호, (law name)18조
_REF = re.compile(r"제\s?(\d+)\s?조(?:\s?의\s?(\d+))?(?:\s?(?:제\s?)?(\d+)\s?항)?(?:\s?(?:제\s?)?(\d+)\s?호(?:\s?의\s?(\d+))?)?"
                  r"(?:\s?([가나다라마바사아자차카타파하])\s?목)?"
                  r"|제\s?(\d+)\s?항(?:\s?(?:제\s?)?(\d+)\s?호(?:\s?의\s?(\d+))?)?(?:\s?([가나다라마바사아자차카타파하])\s?목)?"
                  r"|제\s?(\d+)\s?호(?:\s?의\s?(\d+))?(?:\s?([가나다라마바사아자차카타파하])\s?목)?")
_LAWREF = re.compile(r"(?<![제\d_~～\-])(\d+)\s?조(?!\s?원)(?:\s?의\s?(\d+))?(?:\s?(?:제\s?)?(\d+)\s?항)?(?:\s?(?:제\s?)?(\d+)\s?호)?")
# ordinals are terms, not quantities: 제3자, 제1심, 제2종, 5급, 2차
_ORDINAL = re.compile(r"제\s?\d+(?=[가-힣])(?![조항호])"
                      r"|(?<![\d.,])\d+\s?(?:급|등급|차|종|단계|순위|호선|기)(?!간|한|준|금|초|일|년|월)"
                      r"|\d+(?:\s?[ㆍ·,]\s?\d+)+\s?(?:운동|민주|혁명|사태|사건)|\d+\s?(?:ㆍ|·)\s?\d+")
_THIS_LAW = re.compile(r"(?:이|본)\s?(?:법|영|규칙)$")


def _add(out: list[Match], m: Match) -> None:
    if not any(m.start < x.end and x.start < m.end for x in out):
        out.append(m)


def parse_text(text: str, names: bool = False, laws=None) -> list[Match]:
    """Values in Korean wording, left to right. `names` allows the compact spellings of sym names (no spaces,
    '벌금7천만' as money). `laws(name) → law uid | None` lets a statute name before a reference resolve it
    (정부조직법18조); without it such a reference is not read."""
    out: list[Match] = []
    for m in _ORDINAL.finditer(text):
        _add(out, Match(m.start(), m.end(), kind="ordinal"))
    for m in _REF.finditer(text):
        g = m.groups()
        if g[0]:
            spec = {"art": int(g[0]), "branch": int(g[1]) if g[1] else None, "para": _i(g[2]), "item": _i(g[3]),
                    "item_branch": _i(g[4]), "sub": g[5]}
        elif g[6]:
            spec = {"art": None, "para": int(g[6]), "item": _i(g[7]), "item_branch": _i(g[8]), "sub": g[9]}
        else:
            spec = {"art": None, "para": None, "item": int(g[10]), "item_branch": _i(g[11]), "sub": g[12]}
        start = m.start()
        if g[0]:
            start = _other_law(text, m.start(), spec, laws)
        _add(out, Match(start, m.end(), ref=spec, kind="ref"))
    if names:      # 정부조직법18조, 준용38조: an article number without 제 in a compact name
        for m in _LAWREF.finditer(text):
            g = m.groups()
            spec = {"art": int(g[0]), "branch": _i(g[1]), "para": _i(g[2]), "item": _i(g[3]), "item_branch": None,
                    "sub": None}
            _add(out, Match(_other_law(text, m.start(), spec, laws), m.end(), kind="ref", ref=spec))
    for m in _DATE.finditer(text):
        _add(out, Match(m.start(), m.end(), _bound({"t": "date", "year": int(m[1]), "month": int(m[2]),
                                                    "day": int(m[3])}, m[4])))
    for m in _DAY.finditer(text):
        mon = int(m[1])
        if 1 <= mon <= 12:
            _add(out, Match(m.start(), m.end(), _bound({"t": "day", "month": mon, "day": int(m[2] or 0)}, m[3])))
    for m in _OLD_MONTHS.finditer(text):       # 3월 이내: months in older statutes (a month name cannot be "within")
        _add(out, Match(m.start(), m.end(), _bound({"t": "period", "months": int(m[1])}, m[2])))
    for m in _FREQ.finditer(text):
        if m[2]:
            per = _period(m[3], int(m[2]))
            per.pop("t")
        else:
            per = dict(_FREQ_PER[m[1].replace(" ", "")])
        n = _NATIVE.get(m[4]) or int(m[4])
        _add(out, Match(m.start(), m.end(), _bound({"t": "freq", "n": n, "per": {"t": "period", **per}}, m[5])))
    for m in _OLD_MONTHS_FROM.finditer(text):
        _add(out, Match(m.start(1), m.end(), {"t": "period", "months": int(m[1])}))
    if not names:
        for m in _NATIVE_CNT.finditer(text):       # 두 번, 세 명 (wording only; names use digits)
            _add(out, Match(m.start(), m.end(), _bound({"t": "count", "n": _NATIVE[m[1]], "unit": m[2]}, m[3])))
    for m in _COMPOUND.finditer(text):
        _add(out, Match(m.start(), m.end(), _bound({"t": "period", "years": int(m[1]), "months": int(m[2])}, m[3])))
    for m in _FRACTION.finditer(text):
        den, num = number(m[1]), number(m[2])
        if _int(den) and _int(num) is not None:
            _add(out, Match(m.start(), m.end(), _bound({"t": "ratio", "num": _int(num), "den": _int(den)}, m[3])))
    for m in _PERCENT.finditer(text):
        n, d = _frac(number(m[1]), m[1])
        _add(out, Match(m.start(), m.end(), _bound({"t": "ratio", "num": n, "den": 100 * d}, m[2])))
    for m in _SINO_FRACTION.finditer(text):
        den, num = _sino(m[1]), _sino(m[2])
        if den and num:
            _add(out, Match(m.start(), m.end(), _bound({"t": "ratio", "num": num, "den": den}, m[3])))
    for m in _HALF.finditer(text):
        _add(out, Match(m.start(), m.end(), _bound({"t": "ratio", "num": 1, "den": 2}, m[1])))
    for m in _HALF_TIMES.finditer(text):
        _add(out, Match(m.start(), m.end(), _bound({"t": "ratio", "num": int(m[1]), "den": 10}, m[2])))
    for m in _MAJORITY.finditer(text):
        _add(out, Match(m.start(), m.end(), {"t": "bound", "cmp": "gt", "v": {"t": "ratio", "num": 1, "den": 2}}))
    for m in _TIMES.finditer(text):
        n, d = _frac(number(m[1]), m[1])
        _add(out, Match(m.start(), m.end(), _bound({"t": "times", "num": n, "den": d}, m[2])))
    for m in _AGE.finditer(text):
        _add(out, Match(m.start(), m.end(), _bound({"t": "age", "years": int(m[1])}, m[2])))
    for m in _MONEY.finditer(text):
        w = _int(number(m[1]))
        if w is not None:
            _add(out, Match(m.start(), m.end(), _bound({"t": "money", "won": w}, m[2])))
    if names:   # 벌금7천만, 과징금상한5억: a large number without unit after a money word
        for m in re.finditer(rf"(?:벌금|과태료|과징금|상한|금액|원금|보상금|이행강제금|부담금|가산금|가격|가액|매출액|자본금|자산|"
                             rf"소득|보수|연봉|출연금|기금|예산|대금|[가-힣]액)(?:액|상한|한도|총액)?({NUMBER})"
                             rf"(?!\s?(?:{_P_ALT}|세|{_C_ALT}|원|\d|달러|유로|엔|위안|파운드|불|미화|외화))" + _CMP_RE, text):
            if re.search(r"[억만]", m[1]) and _int(number(m[1])) is not None:
                _add(out, Match(m.start(1), m.end(), _bound({"t": "money", "won": _int(number(m[1]))}, m[2])))
    for m in _PER.finditer(text):
        unit, tail = m[2], text[m.end(2):]
        if not re.match(_NO_AFTER.get(unit, ""), tail) or "." in m[1] or not _plain_int(m[1]):
            continue
        if unit == "년" and int(number(m[1])) >= 1000:
            continue      # 2024년: a calendar year, not a period
        if unit == "일" and re.search(r"(?:매월|매달|월|달)\s?$", text[:m.start()]):
            continue      # 매월 10일: a day of the month
        if unit == "주" and not re.match(r"(?:간|일|\s?(?:이내|내(?!지)|안|전|후|경과|마다|동안|이\s?지|가\s?지|이\s?경과|가\s?경과)|$)", tail):
            continue      # 1주 = one share unless a period word follows
        if unit == "분" and not re.match(r"(?:간|\s?(?:이내|내|안|전|후|경과|마다|동안|이상|이하|미만|초과)|$)", tail):
            continue
        v, word, end = _period(unit, int(number(m[1]))), m[3], m.end()
        if not names and not word:
            v, word, end = _event_relation(text, m, v)
        _add(out, Match(m.start(), end, _bound(v, word)))
    for m in _AMT.finditer(text):
        n, d = _frac(number(m[1]), m[1])
        _add(out, Match(m.start(), m.end(), _bound({"t": "amount", "num": n, "den": d, "unit": dict(AMOUNT_UNITS)[m[2]]}, m[3])))
    for m in _CNT.finditer(text):
        unit, tail = m[2], text[m.end(2):]
        if not re.match(_NO_AFTER.get(unit, ""), tail) or not _plain_int(m[1]):
            continue
        if unit in ("인", "대", "표", "석", "층", "곳", "번") and not re.match(_AFTER_END, tail):    # 4대강, 1인당
            continue
        _add(out, Match(m.start(), m.end(), _bound({"t": "count", "n": int(number(m[1])), "unit": unit}, m[3])))
    out.sort(key=lambda x: x.start)
    _inherit(text, out)
    if not names:
        _annotate(text, out)
    return out


def _sino(s: str) -> int:
    """삼 → 3, 십이 → 12, 이십오 → 25 (up to 99); 0 when not a numeral."""
    tens, _, ones = s.partition("십")
    if "십" not in s:
        return _SINO.get(s, 0)
    return (_SINO.get(tens, 1) if tens else 1) * 10 + (_SINO.get(ones, 0) if ones else 0)


def _event_relation(text: str, m: re.Match, v: dict) -> tuple[dict, str | None, int]:
    """(period, comparison word, end of match) after reading what follows a period: 전/전까지 puts it before the
    event (7일 전까지: at least 7 days before); 지나면, 지난, 경과 puts it after it (180일을 지나면: more than; 3년이
    지나지 아니한: less than; 경과한: at least). `rel` is optional metadata and takes no part in `canon`."""
    tail = text[m.end():]
    b = _BEFORE.match(tail.lstrip(" ")) if re.match(r"\s?전", tail) else None
    if b:
        end = m.end() + len(tail) - len(tail.lstrip(" ")) + b.end()
        return {**v, "rel": "before"}, ("이상" if b[1] == "까지" else None), end
    e = _ELAPSED.match(tail)
    if e:
        w = e[1].replace(" ", "")
        word = "미만" if w.startswith(("지나지", "경과하지")) else "초과" if w == "지나면" else "이상"
        return {**v, "rel": "after"}, word, m.end() + e.end()
    return v, None, m.end()


def _annotate(text: str, ms: list[Match]) -> None:
    """Optional fields on values: `base` of a ratio (재적/출석: of whom), `anchor` of a period (the event it runs
    from: the words before 날부터). Metadata only; `canon` and the Lean terms ignore them."""
    for m in ms:
        if m.kind != "value" or not m.value:
            continue
        v = strip_bound(m.value)
        if v["t"] == "ratio":
            b = _BASE.search(text[max(0, m.start - 24):m.start])
            if b:
                v["base"] = b[1]
        elif v["t"] == "period":
            head = text[max(0, m.start - 40):m.start]
            a = _ANCHOR.search(head)
            if a:       # the clause that ends in 날부터: "그 사유가 발생한 날"
                clause = re.split(r"[.;,()「」]", head[:a.end(1)])[-1].strip()
                if len(clause) >= 2:
                    v["anchor"] = clause


_JOIN = re.compile(r"^\s?(?:부터|내지|또는|및|이나|와|과|[,ㆍ·_~～\-])?\s?$")


def _inherit(text: str, ms: list[Match]) -> None:
    """'제51조제1항부터 제4항까지', '제3조제1호ㆍ제2호': a reference that follows another one and lacks the article
    (or paragraph) takes it from the one before."""
    prev = None
    for m in ms:
        if m.kind != "ref":
            prev = None
            continue
        if prev is not None and _JOIN.match(text[prev.end:m.start]):
            a, b = prev.ref, m.ref
            if b.get("art") is None and a.get("art") is not None:
                for k in ("art", "branch", "law", "law_unresolved"):
                    if a.get(k) is not None:
                        b[k] = a[k]
                if b.get("para") is None and b.get("item") is not None:
                    b["para"] = a.get("para")
            elif b.get("art") is None and b.get("para") is None and b.get("item") is not None \
                    and a.get("para") is not None and a.get("item") is not None:
                b["para"] = a["para"]          # 제1항제1호 및 제2호
            if b.get("art") is not None and b.get("law") is None and not b.get("law_unresolved"):
                for k in ("law", "law_unresolved"):    # 「산지관리법」 제14조ㆍ제25조제1항: the list stays in that law
                    if a.get(k) is not None:
                        b[k] = a[k]
        prev = m


def _i(s):
    return int(s) if s else None


def _plain_int(s: str) -> bool:
    return _int(number(s)) is not None


_LAW_END = re.compile(r"(?:법률|법|령|규칙|규정)$")


def _other_law(text: str, pos: int, spec: dict, laws) -> int:
    """Look for a statute name before the reference at `pos`. Sets spec['law'] when one resolves, and
    spec['law_unresolved'] when the text before names a statute that does not resolve (형법제129조 without a
    statute list): such a reference is never read as one to the citing statute. Returns the match start."""
    head = text[:pos].rstrip()
    if _THIS_LAW.search(head):
        return pos
    law = _law_before(text, pos, laws) if laws else None
    if law:
        spec["law"] = law[0]
        return law[1]
    if re.search(r"(?:법률|법|령|규칙|규정)」?$", head):
        spec["law_unresolved"] = True
    return pos


def _law_before(text: str, pos: int, laws) -> tuple[str, int] | None:
    """(law uid, start) of a statute name written right before a reference: 「…」, or the longest end of the run of
    Hangul before `pos` that names a statute in the list (위반정부조직법 → 정부조직법)."""
    head = text[:pos].rstrip()
    m = re.search(r"「([^」]+)」\s*$", head)
    if m:
        uid = laws(m[1])
        return (uid, m.start()) if uid else None
    m = re.search(r"([가-힣ㆍ·]+)$", head)
    if not m:
        return None
    word = m[1]
    for i in range(len(word) - 2):
        cand = word[i:]
        if _LAW_END.search(cand):
            uid = laws(cand)
            if uid:
                return uid, m.start() + i
    return None


# ── names ───────────────────────────────────────────────────────────────────────────────────────────────────────
@dataclass
class NameParse:
    name: str
    stem: str                                       # the name with each value replaced by SLOT
    parts: list[Match] = field(default_factory=list)  # value and reference matches, in order
    status: str = "typed"                           # typed | ordinal | index | unparsed | none
    reason: str = ""

    @property
    def values(self) -> list[Match]:
        return [p for p in self.parts if p.kind in ("value", "ref")]


_INDEX = re.compile(r"(?:\(\d+\)|(?<![\d.])\d+)$")


def parse_name(name: str, laws=None) -> NameParse:
    """Typed reading of a sym symbol name. status: 'typed' when every digit is in a value, a reference, an ordinal
    or a trailing index and at least one value or reference was found; 'ordinal'/'index' when the digits are only
    those; 'none' without digits; 'unparsed' otherwise (the name is kept as it is)."""
    if not re.search(r"\d", name):
        return NameParse(name, name, status="none")
    ms = parse_text(name, names=True, laws=laws)
    covered = [False] * len(name)
    for m in ms:
        for i in range(m.start, m.end):
            covered[i] = True
    idx = _INDEX.search(name)
    loose = [i for i, ch in enumerate(name) if ch.isdigit() and not covered[i]]
    if loose and idx and all(idx.start() <= i for i in loose) and not any(covered[idx.start():idx.end()]) \
            and idx.start() > 0 and not name[idx.start() - 1].isdigit():
        loose = []                      # 사유2, 대통령령정함2: an index that tells two names apart
        ms.append(Match(idx.start(), idx.end(), kind="index"))
    vals = [m for m in ms if m.kind in ("value", "ref")]
    if loose:
        return NameParse(name, name, sorted(ms, key=lambda m: m.start), "unparsed",
                         f"digits not understood: {name[min(loose):max(loose) + 1]!r}")
    if not vals:
        kinds = {m.kind for m in ms}
        return NameParse(name, name, ms, "index" if kinds == {"index"} else "ordinal")
    stem, last = "", 0
    for m in sorted(vals, key=lambda m: m.start):
        stem += name[last:m.start] + SLOT
        last = m.end
    stem += name[last:]
    return NameParse(name, stem, sorted(vals, key=lambda m: m.start))


# ── references ──────────────────────────────────────────────────────────────────────────────────────────────────
_RESOLVERS: dict = {}


def law_resolver(path=None):
    """name → law uid from laws.jsonl (LAWLEAN_LAWS or the default enumerate output); None without the file.
    A title used by several statutes goes to the one in force with the most articles (as lawlean.extract.units)."""
    import json
    from pathlib import Path

    from lawlean.corpus.ids import normalize_title
    from lawlean.leangen.header import _laws_path
    path = Path(path) if path else _laws_path()
    if not path or not path.is_file():
        return None
    key = str(path.resolve())
    if key not in _RESOLVERS:
        with path.open(encoding="utf-8") as fh:
            rows = [json.loads(ln) for ln in fh if ln.strip()]
        names: dict[str, str] = {}
        for r in sorted(rows, key=lambda x: (x.get("status") == "시행", x.get("n_articles") or 0)):
            title = r.get("title_norm") or normalize_title(r.get("title") or "")
            if title and r.get("uid"):
                names[title] = r["uid"]
        _RESOLVERS[key] = lambda name: names.get(normalize_title(name))
    return _RESOLVERS[key]



def _art_key(src: str) -> tuple[str, str | None, str | None]:
    """(law, 'A15'/'A22_3', 'P2') of a source uid."""
    parts = src.split(".")
    art = next((p for p in parts[1:] if p.startswith("A")), None)
    para = next((p for p in parts[1:] if p.startswith("P")), None)
    item = next((p for p in parts[1:] if p.startswith("I")), None)
    return parts[0], art, para, item


def resolve_ref(spec: dict, src: str, uids=None) -> str | None:
    """Uid of a reference read at unit `src`; None when it does not resolve or (with `uids`) does not exist.
    A reference to another statute carries its law uid (`spec['law']`)."""
    law, art, para, item = _art_key(src or "")
    if not law or not art and spec.get("art") is None:
        return None
    if spec.get("law_unresolved"):
        return None
    law = spec.get("law") or law
    out = [law]
    if spec.get("art") is not None:
        out.append(f"A{spec['art']}" + (f"_{spec['branch']}" if spec.get("branch") else ""))
        if spec.get("para"):
            out.append(f"P{spec['para']}")
    else:
        if not art:
            return None
        out.append(art)
        if spec.get("para"):
            out.append(f"P{spec['para']}")
        elif para:
            out.append(para)
        elif spec.get("item") is None and spec.get("sub"):
            return None
    if spec.get("item"):
        out.append(f"I{spec['item']}" + (f"_{spec['item_branch']}" if spec.get("item_branch") else ""))
    elif spec.get("sub"):
        if not item:
            return None
        out.append(item)
    if spec.get("sub"):
        out.append(f"S{_GANADA.index(spec['sub']) + 1}")
    uid = ".".join(out)
    if uids is not None and uid not in uids:
        # an article without paragraphs numbers its items directly under the article
        alt = re.sub(r"\.P1(?=\.I)", "", uid)
        if alt in uids:
            return alt
        return None
    return uid


def _ref_key(spec: dict) -> tuple:
    return tuple(spec.get(k) or None for k in ("art", "branch", "para", "item", "item_branch", "sub"))


@lru_cache(maxsize=4096)
def _text_refs(text: str, laws) -> tuple:
    return tuple(m.ref for m in parse_text(text, laws=laws) if m.kind == "ref")


def other_law_only(spec: dict, text: str, laws=None, own: str | None = None) -> bool:
    """True when a reference written without a statute name (a name like '제25조제1항') is cited in the statute
    `text` of its unit only as an article of another statute (「산지관리법」 제14조ㆍ제25조제1항): the name then
    dropped the statute, and reading it as the citing statute's own article would be wrong."""
    if spec.get("law") or spec.get("law_unresolved") or spec.get("art") is None or not text:
        return False
    key = _ref_key(spec)
    hits = [r for r in _text_refs(text, laws) if _ref_key(r) == key]
    return bool(hits) and all(h.get("law_unresolved") or h.get("law") and h["law"] != own for h in hits)


# ── sanction ceilings from the rule records ─────────────────────────────────────────────────────────────────────
_BOUND_WORD = {"이하": "le", "미만": "lt", "이상": "ge", "초과": "gt"}


def ceiling_values(rec: dict) -> list[tuple[str, dict]]:
    """[(sort, value)] of one sanction record of lawlean.extract.sanction (rule sanction/1): amounts in won, prison
    terms, ratios (100분의 N) and multiples (N배). Life imprisonment and death are not values and are left out."""
    cat = rec.get("category") or ""
    won_sort = {"과태료": "과태료", "과징금": "과징금", "형벌": "벌금"}.get(cat, cat)
    out = []
    for a in rec.get("amounts") or []:
        cmp = _BOUND_WORD.get(a.get("bound") or "")
        if a["kind"] == "won":
            v, sort = {"t": "money", "won": a["won"]}, won_sort
        elif a["kind"] == "term":
            m = a["months"]
            v, sort = ({"t": "period", "years": m // 12} if m % 12 == 0 else {"t": "period", "months": m}), a["sort"]
        elif a["kind"] == "ratio":
            v, sort = {"t": "ratio", "num": a["ratio"][0], "den": a["ratio"][1]}, cat
        elif a["kind"] == "multiple":
            v, sort = {"t": "times", "num": a["times"], "den": 1}, cat
        else:
            continue
        item = (sort, {"t": "bound", "cmp": cmp, "v": v} if cmp else v)
        if item not in out:
            out.append(item)
    return out


def load_ceilings(path, laws: set | None = None) -> dict[str, list]:
    """unit uid → [(sort, value)] from sanctions.jsonl of an extract_rules run (lane Y data); only decided
    records with amounts."""
    import json
    out: dict[str, list] = {}
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            if r.get("type") != "sanction" or not r.get("amounts") or (laws and r.get("law") not in laws):
                continue
            vals = ceiling_values(r)
            if vals:
                out.setdefault(r["unit"], [])
                out[r["unit"]] += [v for v in vals if v not in out[r["unit"]]]
    return out


# ── canonical form, comparison, Lean ───────────────────────────────────────────────────────────────────────────
def canon(v: dict):
    """Hashable value for comparisons: ratios reduced; periods compared as written (no unit conversion)."""
    t = v["t"]
    if t == "bound":
        return ("bound", v["cmp"], canon(v["v"]))
    if t == "period":
        return ("period",) + tuple(v.get(k, 0) for k in _P_KEYS)
    if t in ("ratio", "times", "amount"):
        return (t, Fraction(v["num"], v["den"]), v.get("unit"))
    if t == "freq":
        return ("freq", v["n"], canon(v["per"]))
    if t == "count":            # the same count word written two ways
        return ("count", v["n"], _SAME_COUNT.get(v["unit"], v["unit"]))
    return (t,) + tuple(sorted((k, x) for k, x in v.items() if k != "t"))


_SAME_COUNT = {"번": "회", "차례": "회", "인": "명", "사람": "명"}


def strip_bound(v: dict) -> dict:
    return strip_bound(v["v"]) if v["t"] == "bound" else v


def lean_period(v: dict) -> str:
    fields = [f"{k} := {v[k]}" for k in _P_KEYS if v.get(k)]
    return "{ " + ", ".join(fields) + " }" if fields else "{}"


def _rat(num: int, den: int) -> str:
    return f"(mkRat {num} {den})"


def _str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def lean_value(v: dict) -> str:
    """Lean term of type Lawlean.Quantity.Value (the expected type must be known: `.period …` notation)."""
    t = v["t"]
    if t == "period":
        return f"(.period {lean_period(v)})"
    if t == "age":
        return f"(.age {v['years']})"
    if t == "money":
        return f"(.money {v['won']})"
    if t == "count":
        return f"(.count {v['n']} {_str(v['unit'])})"
    if t == "ratio":
        return f"(.ratio {_rat(v['num'], v['den'])})"
    if t == "times":
        return f"(.times {_rat(v['num'], v['den'])})"
    if t == "freq":
        return f"(.freq {v['n']} {lean_period(v['per'])})"
    if t == "amount":
        return f"(.amount {_rat(v['num'], v['den'])} {_str(v['unit'])})"
    if t == "day":
        return f"(.dayOfYear {v['month']} {v['day']})"
    if t == "date":
        return f"(.date ⟨{v['year']}, {v['month']}, {v['day']}⟩)"
    if t == "ref":
        return f"(.ref {_str(v['uid'])})"
    if t == "bound":
        return f"(.bound .{v['cmp']} {lean_value(v['v'])})"
    raise ValueError(f"unknown value {v}")


def show(v: dict) -> str:
    """Short Korean-free text of a value for reports: '≤ 30 days', '2/3', '₩30,000,000'."""
    t = v["t"]
    if t == "bound":
        return {"lt": "<", "le": "≤", "eq": "=", "ge": "≥", "gt": ">"}[v["cmp"]] + " " + show(v["v"])
    if t == "period":
        return " ".join(f"{v[k]} {k}" for k in _P_KEYS if v.get(k)) or "0"
    if t == "age":
        return f"age {v['years']}"
    if t == "money":
        return f"₩{v['won']:,}"
    if t == "count":
        return f"{v['n']} {v['unit']}"
    if t in ("ratio", "times"):
        return f"{v['num']}/{v['den']}" + (" times" if t == "times" else "")
    if t == "freq":
        return f"{v['n']} per {show(v['per'])}"
    if t == "amount":
        return f"{v['num']}/{v['den']} {v['unit']}"
    if t == "day":
        return f"{v['month']}-{v['day'] or 'end'}"
    if t == "date":
        return f"{v['year']}-{v['month']}-{v['day']}"
    if t == "ref":
        return v["uid"]
    return str(v)


def values_in(text: str) -> set:
    """Canonical forms of every value in a text, with and without the comparison word."""
    out = set()
    text = re.sub(r"\([⺀-鿿豈-﫿·ㆍ, ]+\)", "", text)       # 반기(半期)에 → 반기에
    for m in parse_text(text):
        if m.kind == "value":
            out.add(canon(m.value))
            base = strip_bound(m.value)
            out.add(canon(base))
            if base["t"] == "freq":                  # 5년마다 1회: the period and the count also stand alone
                out.add(canon(base["per"]))
                out.add(canon({"t": "count", "n": base["n"], "unit": "회"}))
    return out


def literal(text: str) -> dict:
    """The one value of a sym/v2 literal ('30일 이내', '3분의 2 이상'); ValueError when there is not exactly one.
    In a literal, '경과' after a period is the comparison 'at least' (the period has run)."""
    t = text.strip()
    elapsed = re.search(r"\s?(?:이\s?|가\s?)?(?:경과|지난|지나)$", t)
    if elapsed:
        t = t[:elapsed.start()]
    ms = [m for m in parse_text(t) if m.kind == "value"]
    if len(ms) != 1 or (ms[0].start, ms[0].end) != (0, len(t)):
        raise ValueError(f"not one value: {text!r}")
    v = ms[0].value
    if elapsed:
        if v["t"] != "period":
            raise ValueError(f"'경과' needs a period: {text!r}")
        v = {"t": "bound", "cmp": "ge", "v": v}
    return v


# ── typed predicates: where the statute's quantity and the translation's atom agree (XK6 step 2) ─────────────────
SHARE_BASES = {"재적": "enrolled", "출석": "present"}
_BEFORE_STEMS = {"□전", "□전까지", "□전에", "□전의"}
_BASE_STEM = re.compile(r"^(재적|출석)[가-힣]{0,6}□$")
_MAJORITY_NAME = re.compile(r"^(재적|출석)(?:위원|의원|이사|사원|주주|구성원|인원|회원|대의원)?(?:의)?과반수$")
_HALF_NAME = re.compile(r"^(재적|출석)(?:위원|의원|이사|사원|주주|구성원|인원|회원|대의원)?(?:의)?반수(이상|이하|미만|초과)$")
_HALF_CMP = {"이상": "ge", "이하": "le", "미만": "lt", "초과": "gt"}


def majority_facts(name: str) -> AtomFacts | None:
    """과반수 has no digit, so `parse_name` skips it: `재적위원과반수` is read here as more than 1/2 of 재적."""
    m = _MAJORITY_NAME.match(name)
    if m:
        return AtomFacts({"t": "ratio", "num": 1, "den": 2}, "gt", None, m[1])
    m = _HALF_NAME.match(name)       # 반수 이상: one half or more (not 과반수); the name's comparison word must be there
    return AtomFacts({"t": "ratio", "num": 1, "den": 2}, _HALF_CMP[m[2]], None, m[1]) if m else None


@dataclass
class AtomFacts:
    """What a symbol name says about its number: the value as written (comparison word out), the comparison word,
    the relation to an event (`before`) and the base of a share (`재적` / `출석`), each None when the name is silent."""
    value: dict
    cmp: str | None = None
    rel: str | None = None
    base: str | None = None


def atom_facts(stem: str, v: dict) -> AtomFacts:
    base = strip_bound(v)
    m = _BASE_STEM.match(stem)
    return AtomFacts({k: x for k, x in base.items() if k not in ("base", "anchor", "rel")},
                     v["cmp"] if v["t"] == "bound" else None,
                     "before" if stem in _BEFORE_STEMS else None, m[1] if m else None)


def text_quantities(text: str) -> list[dict]:
    """The typed values (with their comparison word and `base` / `anchor` / `rel` metadata) of a statute text."""
    text = re.sub(r"\([⺀-鿿豈-﫿·ㆍ, ]+\)", "", text)
    return [m.value for m in parse_text(text) if m.kind == "value"]


def span_facts(stem: str, v: dict) -> AtomFacts | None:
    """N일 이내 / N일 이상 as read from a name: a period with a comparison word and no event relation (None otherwise)."""
    base = strip_bound(v)
    if v["t"] != "bound" or base["t"] != "period" or v["cmp"] == "eq":
        return None
    return AtomFacts({k: x for k, x in base.items() if k not in ("base", "anchor", "rel")}, v["cmp"])


def agree(facts: AtomFacts, text_values: list[dict]) -> tuple[dict | None, str]:
    """(the text value the atom agrees with, reason). An atom agrees with a text quantity when the value is equal as
    written (never converted: 1년 is not 12개월), the comparison word is the same, the relation to an event is the
    same and the base is the same; an `anchor` only the text names is the first argument of the predicate and is
    not a disagreement. A reason other than "agree" means the atom is kept as it was."""
    same = [v for v in text_values if canon(strip_bound(v)) == canon(facts.value)]
    if not same:
        return None, "no_text_value"
    why = "comparator"
    for tv in same:
        b = strip_bound(tv)
        cmp = tv["cmp"] if tv["t"] == "bound" else None
        if facts.rel == "before" or b.get("rel") == "before":
            ok = facts.rel == b.get("rel") and facts.cmp is None and cmp == "ge"
            why = "relation" if facts.rel != b.get("rel") else "comparator"
        else:
            ok = facts.cmp == cmp and facts.cmp is not None
        if not ok:
            continue
        if (SHARE_BASES.get(facts.base) if facts.base else None) != (SHARE_BASES.get(b.get("base", "")) or None):
            why = "base"
            continue
        return tv, "agree"
    return None, why


def typed_predicate(facts: AtomFacts, tv: dict, nargs: int, argv: str) -> tuple[str, str] | None:
    """(Lean term, kind) for an agreed atom, or None when the wording has no typed predicate (the atom is kept).
    `before` periods → `Quantity.lead` (args: the reference event, the timed event); shares of a base →
    `Quantity.shareIs` (args: the body, the persons); 과반수 is the share `.gt 1/2`; an amount of won with a
    comparison word over one entity → `Quantity.moneyIs`."""
    v = facts.value
    if facts.rel == "before" and v["t"] == "period" and nargs == 2:
        return f"(Quantity.lead ({lean_period(v)}) w {argv})", "lead"
    if v["t"] == "ratio" and facts.cmp and facts.base in SHARE_BASES and nargs == 2:
        return (f"(Quantity.shareIs .{facts.cmp} .{SHARE_BASES[facts.base]} {v['num']} {v['den']} w {argv})", "share")
    if v["t"] == "money" and facts.cmp and facts.rel is None and nargs == 1:
        return f"(Quantity.moneyIs .{facts.cmp} {v['won']} w {argv})", "money"
    return None
