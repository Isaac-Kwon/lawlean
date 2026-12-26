# SPDX-License-Identifier: Apache-2.0
"""Imports a finished reading of general-rule sentences by a language model into the records of `rules`.

No model is called here. A reading run holds `key.jsonl` (id, annex, text, and `where`: every place of the same
sentence) and `out/*.jsonl` ({id, calc, rules, left, sure}; each rule {kind, number, of, conditions, except, limit,
quote, ...}). The model says which rules a sentence holds and which of its words belong to them; every parameter is
read again from the Korean words, and checks refuse a record or leave it partial. A sentence the patterns read in
full keeps the pattern records only.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from . import rules, rules_lost

KINDS = ("reduction", "aggravation", "repeat_window", "repeat_count_basis", "heaviest", "sum_of_several", "cap", "floor",
         "per_unit_addition", "unit_conversion", "rounding", "proportional_formula", "replacement", "base_amount",
         "exclusion", "reference", "other")
CONTEXT_NOTES = ("the sentence it qualifies was not read", "the rule it limits was not read")
RE_CONTEXT = re.compile(r"^(?:다만|이 경우|그 |위 |이 )")          # a sentence that means little outside its place


# ---- numbers --------------------------------------------------------------------------------------------------------
_CITE = re.compile(r"「[^」]*」|별표 ?\d+(?:의 ?\d+)?|제 ?\d+(?:조의 ?\d+|조|항|호의 ?\d+|호|목|장|절|편)")
_SCALE = {"억": 10**8, "천만": 10**7, "백만": 10**6, "십만": 10**5, "만": 10**4, "천": 10**3, "백": 100}
_UNIT = r"(?:억|천만|백만|십만|만|천|백)"
_DEN = r"\d[\d,]*(?: ?(?:백|천|만|억))?"
_FRACTION = re.compile(r"(?<![\d,])(" + _DEN + r")분의 ?(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?) ?(?:%|퍼센트|프로(?![가-힣]))")
_FRAC = r"(?<![\d,])(?:" + _DEN + r"분의 ?\d+(?:\.\d+)?|\d+(?:\.\d+)? ?(?:%|퍼센트))"
_AMOUNT = re.compile(r"\d[\d,]*(?:\.\d+)?(?: ?" + _UNIT + r"(?: ?\d[\d,]*(?: ?" + _UNIT + r")?)*)?")
_WORDS = (("절반", Fraction(1, 2)), ("무료", Fraction(0)), ("전액", Fraction(1)))
_COUNT_WORDS = ((r"(?<![가-힣])(?:두|둘)(?= |배|가지|개|$)", 2), (r"(?<![가-힣])(?:세|셋)(?= |배|가지|개)", 3),
                (r"(?<![가-힣])(?:네|넷)(?= |배|가지|개)", 4), (r"(?<![가-힣])(?:한 |하나)", 1))


def _amount_value(text: str) -> Fraction:
    total = Fraction(0)
    for n, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?) ?(" + _UNIT + r")?", text):
        total += Fraction(n.replace(",", "")) * _SCALE.get(unit, 1)
    return total


def _fraction_value(m: re.Match) -> Fraction:
    if m[3]:
        return Fraction(m[3]) / 100
    den = _amount_value(m[1])
    return Fraction(m[2]) / den if den else Fraction(-1)


def _fraction_text(text: str) -> str:
    """"1/2", "50/100": as `rules` writes a fraction (not reduced)."""
    m = _FRACTION.fullmatch(text)
    num, den = (m[3], 100) if m[3] else (m[2], _amount_value(m[1]))
    if "." in num:
        v = Fraction(num) / int(den)
        return f"{v.numerator}/{v.denominator}"
    return f"{int(num)}/{int(den)}"


def sentence_numbers(text: str, words: bool = True) -> set[Fraction]:
    """The values a sentence states; numbers of cited provisions are not among them."""
    t = _CITE.sub(" ", text)
    out: set[Fraction] = set()

    def take(value):
        def sub(m):
            out.add(value(m))
            return " "
        return sub

    t = _FRACTION.sub(take(_fraction_value), t)
    out.update(_amount_value(m[0]) for m in _AMOUNT.finditer(t))
    out.update(v for w, v in _WORDS if w in t)
    if words:                                                 # 두, 하나: left out where only figures are asked
        out.update(Fraction(v) for p, v in _COUNT_WORDS if re.search(p, t))
    return out


def record_number(text: str) -> Fraction | None:
    """One entry of a model record's `number` ("1/2", "50%", "6 months", "1000000 won"); None if not a number."""
    t = text.strip().replace(",", "")
    if t in ("무료", "free"):
        return Fraction(0)
    if (m := _FRACTION.match(t)) and not m[3]:
        return _fraction_value(m)
    if m := re.match(r"(\d+(?:\.\d+)?) ?/ ?(\d+)", t):
        return Fraction(m[1]) / int(m[2]) if int(m[2]) else None
    if m := re.match(r"(\d+(?:\.\d+)?) ?(?:%|percent|퍼센트)", t):
        return Fraction(m[1]) / 100
    if m := re.match(r"(\d+(?:\.\d+)?) ?(thousand|million|billion)\b", t):
        return Fraction(m[1]) * {"thousand": 10**3, "million": 10**6, "billion": 10**9}[m[2]]
    if re.match(r"\d[\d.]* ?" + _UNIT, t):
        return _amount_value(_AMOUNT.match(t)[0])
    if m := re.match(r"\d+(?:\.\d+)?", t):
        return Fraction(m[0])
    return None


# ---- clauses that no record accounts for ----------------------------------------------------------------------------
_MARKER = re.compile(r"(?<![이그각] )경우|(?<=[가-힣] )때(?=에|는|,| |\)|$)|제외(?=한다|하며|하고|하되|\)|함)")
_ASIDE = re.compile(r"\((?:[^()]|\([^()]*\))*?(?:하나의 [^()]*(?:말한다|한다)|이하[^()]*(?:한다|같다)|높은 차수를 말한다)\)")
_GAP = re.compile(r"(?:인|일|한|할|는|은|된|될|하는|되는|있는|없는|의)? ?")


def uncovered(text: str, phrases: list[str]) -> list[str]:
    """The "...경우/때" and "제외" clauses of the sentence that none of the phrases holds."""
    spans = [(m.start(), m.end()) for p in phrases if p for m in re.finditer(re.escape(p), text)]
    spans += [m.span() for m in _ASIDE.finditer(text)]
    out = []
    for m in _MARKER.finditer(text):
        if not any(a <= m.start() < b or (b <= m.start() and _GAP.fullmatch(text[b:m.start()])) for a, b in spans):
            out.append(text[max(0, m.start() - 30):m.end()])
    return out


# ---- parameters from the Korean words -------------------------------------------------------------------------------
def _one(pattern: str, quote: str, text: str, group: int = 0) -> str | None:
    """The single value of a pattern in the quote, else in the sentence; None when absent or not unique."""
    for where in (quote, text):
        got = {m.group(group) for m in re.finditer(pattern, where)}
        if got:
            return got.pop() if len(got) == 1 else None
    return None


_PERIOD = r"\d+ ?(?:개월|년|일)"
_MONEY = r"\d[\d,]*(?: ?(?:억|천만|백만|만|천)(?: ?\d[\d,]*(?: ?(?:천만|백만|만|천))?)*)? ?원"


def _bare(text: str) -> str:
    """Without bracketed asides: what stands in one is not the factor, period or quantity of the rule."""
    while True:
        out = re.sub(r"\([^()]*\)", "", text)
        if out == text:
            return out
        text = out


_QUANTITY = r"(?:기간|일수|물량|수량|면적|가격|금액|횟수|중량|비율|지분율|요율|점수|액|수입|매출|양|량|수|율|\d배|퍼센트를 가산한 금액)"


# "the heaviest standard", however the thing measured is called: an addition to it is not an ordinary aggravation
_HEAVIEST = (r"(?<!가)(?:무거운|중한|높은|큰|많은|긴) ?(?:[가-힣]{0,4} ?정지 ?(?:처분)? ?)?(?:행정)?"
             r"(?:처분|부과|과태료|과징금|금액|기간)")


# "X에도 불구하고" sets X aside: the opposite of a reference to it
_DEROGATION = re.compile(r"(?:" + rules.REF + r")(?:(?:와|과) ?(?:" + rules.REF + r"))*(?:\([^()]*\))?"
                         r"(?:의 (?:규정|개별 ?기준|기준))?(?:에도|에) ?불구하고")


def _actor(text: str) -> str:
    m = re.match(r"(?:다만,? |이 경우,? )?(" + rules.ACTOR + r") ", text)
    return re.sub(r"(?:은|는)$", "", m[1]) if m else ""


# which way a clause moves the amount
_UP = re.compile(r"늘[리릴려린림]|가중|가산|더하|더한|더할|증액|높[이일여]")
_DOWN = re.compile(r"줄[이일여인임]|감경|경감|감액|감면|면제|낮[추출춰]|뺀|뺄|빼|차감|공제")
_BOUND = r"(?:의)? ?(?:(?:기간|금액)(?:의)? ?)?(?:이하|이내|범위|까지|한도)|(?:을|를) (?:넘지|초과하지)"


def _direction(kind: str, text: str, m: re.Match) -> tuple[bool, bool]:
    """(the number at `m` belongs to a rule of this kind, one coordination gives it to both directions)."""
    after = re.split(r"[,.]|다만", text[m.end():])[0]
    if other := re.search(_FRAC + "|" + _PERIOD + "|" + _MONEY, after):
        after = after[:other.start()]
    up, down = bool(_UP.search(after)), bool(_DOWN.search(after))
    if up or down:
        return down if kind == "reduction" else up, up and down
    before = re.split(r"[,.]", text[:m.start()])[-1]
    seen = [(x.start(), k) for k, rx in (("aggravation", _UP), ("reduction", _DOWN)) for x in rx.finditer(before)]
    return not seen or max(seen)[1] == kind, False


def _mode(value: re.Match, words: str) -> tuple[str, str]:
    """(up_to or exact, why not certain) of the number matched; `words` is the quote without its conditions."""
    after = value.string[value.end():]
    if re.match(_BOUND, after):
        return "up_to", ""
    if re.match(r"(?:의|을|를)? ?(?:이상|초과|넘(?:는|게))", after):
        return "exact", "a lower bound, not an amount"
    return "exact", "exact or up to is not clear" if re.search(r"이하|이내|범위", _bare(words)) else ""


def _fraction_params(kind: str, raw: dict, quote: str, text: str) -> tuple[dict, str]:
    p: dict = {}

    def own(pattern: str) -> list[re.Match]:
        """The matches of the sentence that are this rule's: in its quote, or shared by "가중하거나 감경"."""
        out = []
        for m in re.finditer(pattern, _bare(text)):          # a number in a bracketed aside is not the rule's
            fits, shared = _direction(kind, m.string, m)
            if fits and (m[0] in quote or shared):
                out.append(m)
        return out

    words = quote
    for phrase in [*(raw.get("conditions") or []), *(raw.get("except") or [])]:
        words = words.replace(phrase, " ") if phrase else words
    found = own(_FRAC)
    values = {_fraction_text(m[0]) for m in found}
    obj_named = re.search(r"(?:" + rules.OBJ + r")(?:의|에서) ?" + _FRAC, quote)
    lead = text[:max(text.find(quote), 0)]            # "... 무거운 처분기준에 따르되 | 2분의 1 범위에서 가중"
    heavy = bool(re.search(_HEAVIEST, quote) or re.search(_HEAVIEST, of_words := str(raw.get("of") or ""))
                 or (not obj_named and re.search(_HEAVIEST, lead)))
    obj = re.search(r"(" + rules.OBJ + r")(?:의|에서) ?" + _FRAC, quote) or \
        re.search(_FRAC + r"[^.,]{0,12}?(" + rules.OBJ + r")(?:을|를)", quote)
    of = str(raw.get("of") or "")
    p["object"] = "heaviest standard" if heavy else obj[1] if obj else of if of and of in text else ""
    p["actor"] = _actor(text)
    if len(values) > 1:
        return p, "several fractions"
    if values:
        p["fraction"] = values.pop()
        p["mode"], why = _mode(found[0], words)
        if heavy:
            may = "수 있" in quote
            up_to = p["mode"] == "up_to"
            p["fraction_of"] = "each other standard" if "나머지" in quote else "heaviest standard"
            p["mode"], why = "up_to" if may else "add_within" if up_to else "add", ""
        return p, why
    amounts = own(_PERIOD + "|" + _MONEY)
    if len({m[0] for m in amounts}) == 1:
        p["value"] = amounts[0][0]
        p["mode"], why = _mode(amounts[0], words)
        return p, why
    return p, "" if not sentence_numbers(text) else "no fraction or amount of its own"


def _ref(text: str) -> str:
    found = [*re.finditer(r"(" + rules.REF + r")(?:에 따른|의) [^.]{0,30}?(?:상한|한도)", text),
             *re.finditer(r"(" + rules.REF + r")", text)]
    return next((m[1] for m in found if re.search(r"\d", m[1])), "")      # "영" alone is also the start of 영업


def _params(kind: str, raw: dict, quote: str, text: str) -> tuple[dict, str, str]:
    """(params, scope, why they are not complete)."""
    p: dict = {}
    scope = ""
    why = ""
    if kind in ("reduction", "aggravation"):
        p, why = _fraction_params(kind, raw, quote, text)
    elif kind == "repeat_window":
        m = re.search(r"최근 ?(\d+) ?(년|개월)", quote) or re.search(r"최근 ?(\d+) ?(년|개월)", text)
        if m:
            p = {"years" if m[2] == "년" else "months": m[1],
                 "same": "same type of violation" if re.search(r"유형의 위반", text) else "same violation"}
        why = "" if m else "no period"
        if len(set(re.findall(r"(\d+ ?(?:년|개월))", text))) > 1:
            why = "several periods"
    elif kind == "repeat_count_basis":
        if "다음 차수" in quote:
            # the item the sentence opens with; "가목 또는 나목에 따라" names no single one
            w = re.match(r"(?:비고 ?[:：]? ?)?([가-하]목|제\d+호|\d+\))에 따(?:라|른)", text)
            p = {"next": "highest_prior_in_window_plus_1" if "높은 차수" in quote else "prior_plus_1",
                 "window_item": w[1] if w else ""}
        elif "적발" in quote:
            m = re.search(r"(?P<first>최초로 |처음으로 )?[^.,]{0,20}?(?P<v>받은 ?날|받은 ?일|한 ?날|처분일)(?:과|부터)", quote)
            if m:
                p = {"start": ("first_" if m["first"] else "") +
                     ("disposition_received" if "받" in m["v"] else "disposition"), "end": "detected_again"}
        why = "" if p else "no step or dates"
    elif kind == "heaviest":
        scope = "several violations"
        big = re.search(r"(?:금액|과태료|과징금)[^.,]{0,10}?(?:큰|많은|높은)", quote)
        heavy = re.search(r"무거운|중한|중(?:한|하)|높은", quote)
        p = {"by": "largest amount" if big else "heaviest standard"}
        why = "" if big or heavy else "which standard is not said"
    elif kind == "sum_of_several":
        scope = "several violations"
        added_to_heaviest = bool(re.search(_HEAVIEST + r"[^.]{0,60}(?:더하|더한|가산)", _bare(quote)))
        mode = "" if added_to_heaviest else "summed" if re.search(r"합산|합한|더한|더하", quote) else \
            "imposed separately" if re.search(r"각각 ?(?:처분|부과)(?:한|하)|(?:행위|사항)마다|"
                                              r"각각의 (?:처분|부과) ?기준에 따라", quote) else ""
        p = {"mode": mode}
        why = "" if mode else "neither summed nor separate"
        if mode and not (re.search(r"(?:둘|2|두) ?(?:개|가지|건)? ?이상|각각|각 |같이 발생|마다|(?:행위|사항)별", text)
                         and re.search(r"처분|과태료|과징금|(?:정지|제한) ?기간|벌점", text)):
            why = "not a sum over several violations"
    elif kind == "cap":
        obj = re.search(r"(" + rules.OBJ + r"|총 ?(?:금액|액|기간))(?:의 (?:총액|합))?(?:은|는|이)", quote)
        p = {"object": obj[1] if obj else str(raw.get("of") or "") if str(raw.get("of") or "") in text else ""}
        if re.search(r"(?:합산한|합한|더한) ?(?:기간|금액|범위)?(?:을|를)? ?(?:넘|초과)", quote):
            p["value"] = "sum of the separate standards"
        elif m := re.search(r"(" + _PERIOD + "|" + _MONEY + r")(?:을|를|의)? ?(?:넘|초과|이내|범위|한도|이하)", quote):
            p["value"] = m[1]
        elif "상한" in quote or "한도" in quote:
            p["ref"] = _ref(quote) or _ref(text)
        why = "" if p.get("value") or p.get("ref") else "no ceiling"
        if re.search(r"중 (?:더 )?(?:짧은|적은|낮은|작은|큰|많은|긴)", text):
            why = "the lesser or greater of two ceilings"
    elif kind == "floor":
        m = re.search(r"(" + _PERIOD + "|" + _MONEY + r")(?: 이상|보다|에 미달|미만)", quote)
        p = {"value": m[1] if m else ""}
        why = "" if m else "no floor"
    elif kind == "per_unit_addition":
        m = re.search(r"(\d[\d,]*(?:\.\d+)?) ?([가-힣㎡㎥㎞㎏a-zA-Z%]{1,8}?)(?:마다|당|을 초과할 때마다|을 초과하는 매 )"
                      r"[^.]{0,30}?(" + _MONEY + r"|\d+점|" + rules.FRAC + r"|" + _PERIOD + r")(?:씩)?(?:을|를)? ?"
                      r"(?:가산|추가|더)", quote)
        p = {"per": m[1], "unit": m[2], "add": m[3]} if m else {}
        why = "" if m else "no unit and addition"
    elif kind == "unit_conversion":
        m = re.search(r"1(?:개)?월[^.\d]{0,12}?(\d+)일", quote)
        p = {"month_days": m[1]} if m else {}
        why = "" if m else "not a month of days"
    elif kind == "rounding":
        unit = re.search(r"(" + _MONEY + r"|1일|1개월|1점|1년) 미만", quote)
        below = unit[1] if unit else "decimal point" if "소수점" in quote else ""
        mode = "half_up" if "반올림" in quote else "up" if re.search(r"올림|올려|절상|1(?:일|원)?로 (?:본|계산)", quote) else \
            "down" if re.search(r"버리|버린|절사|산입하지", quote) else ""
        pos = re.search(r"(첫째|둘째|셋째) ?자리", quote)
        p = {"below": below, "mode": mode, "position": pos[1] if pos else ""}
        why = "" if below and mode else "no unit or direction"
    elif kind == "proportional_formula":
        bare = _bare(quote)
        m = re.search(r"(?:(?P<what>[^.,]*?)(?:은|는) )?(?P<a>[^.,]*?" + _QUANTITY + r")에 (?P<b>[^.,]*?" + _QUANTITY +
                      r")(?:을|를) 곱", bare) if bare.count("곱") == 1 else None
        if m:
            p = {k: re.sub(r"^.*(?:경우|때)(?:에는|에)? ", "", m[g]).strip() for k, g in (("factor_a", "a"),
                                                                                  ("factor_b", "b"))}
            scope = m["what"] or ""
        why = "" if m else "formula not read"
    elif kind == "replacement":
        to = re.search(r"((?:(?:영업|업무|자격) ?정지 (?:또는|및) )?(?:업무|영업|자격|사업|효력|지정|업종|활동|허가|등록|면허|인증|운영|운행|조업|표시|사용)?(?:일부|전부)? ?(?:정지|제한|취소|말소)(?: ?처분)?|과징금(?: ?부과)?|과태료(?: ?부과)?|경고|시정 ?명령)"
                       r"(?:으로|로) ", quote)
        before = _bare(quote[:to.start()]) if to else ""
        # the sanction replaced is the one the words name as the case or the object
        was = re.findall(r"((?:등록|허가|지정|면허|인가|자격|승인|인증|인정) ?취소|(?:업무|영업|자격|사업|효력) ?정지|등록 ?말소|폐쇄|[가-힣]{0,8}취소)"
                         r"(?: ?처분)?(?=(?:인|일) ?(?:경우|때)|에 해당|(?:을|를) )", before)
        p = {"from": was[-1] if was else "", "to": to[1] if to else ""}
        amount = r"(?:" + _PERIOD + r"|" + _MONEY + r"|\d+배)"
        span = to and re.search(r"(" + amount + r") ?이상 ?(" + amount + r") ?이하(?:의)? ?(?:[가-힣]{1,6} ?)?$", before)
        value = to and re.search(r"(" + amount + r")(?:의)? ?(?P<bound>이상|이하|이내)?(?:의)? ?(?:[가-힣]{1,6})?$", before)
        if span:
            p.update(min=span[1], max=span[2], mode="range")
        elif value:
            p["value"] = value[1]
            p["mode"] = {"이상": "at_least", "이하": "up_to", "이내": "up_to", None: "exact"}[value["bound"]]
            if p["mode"] == "at_least":
                p["upper"] = "not stated"
        why = "no replacement sanction" if not to else ""
        if to and to[1] in ("정지", "제한", "취소") and re.search(r"(?<![의한는은])(?<=[가-힣]) $", quote[:to.start()]):
            why = "the sanction it becomes is not read whole"       # "… 운행 제한": the word before is part of it
        if to and "전 차수" in quote:       # the case of the earlier offence is not the sanction replaced
            why = "what is replaced depends on an earlier disposition"
    elif kind == "base_amount":
        m = re.search(r"(?P<of>[^.,]*?(?:금액|액|량|수입|매출|가격|면적|수))(?:은|는|이란) (?P<basis>[^.]+?)(?:을|를) "
                      r"(?:기준으로|말한다|말하며)", _bare(quote))
        if m:
            p = {"of": m["of"], "basis": m["basis"]}
            y = re.search(r"(?:직전|최근) ?(\d+) ?(?:개 ?)?(?:사업 ?연도|년)", m["basis"])
            p["years"] = y[1] if y else ""
            p["average"] = "yes" if "평균" in m["basis"] else ""
        why = "" if m else "basis not read"
    elif kind == "exclusion":
        of = re.search(r"(?:경우|때)(?:에는)?,? (?P<of>[^,.]{2,60}?)에 (?:대하여|대해서)는 [^,.]{0,20}?(?:아니한다|않는다)", quote)
        # "줄일 수 없다" bars the reduction; "…미만으로 줄일 수 없다" is a floor, not a bar
        barred = re.search(r"(?:(?:감경|경감)(?:할|하여 (?:부과|처분)할)?|줄일|줄여 (?:부과|처분)할) ?수(?:는)? ?없", quote) \
            and not re.search(r"(?:미만|이하)(?:으?로)", quote)
        if barred or re.search(r"그렇지 않|그러하지", quote) and re.search(r"체납|미납", text):
            what = "no reduction"
        elif re.search(r"대상에서 (?:제외|뺀)", quote):
            what = "not subject to the table"
        else:
            what = "excluded"
        p = {"what": what, "of": of["of"] if of else ""}
        if m := re.search(r"(?:에는|경우,?) (?P<g>[^,.]{1,30}?)(?:을|를) 사유로 (?:한 )?감경(?:을)? ?(?:받|할) 수 ?없", quote):
            p = {"what": "no reduction on one ground", "ground": m["g"]}     # other grounds are not barred
        # "…에만 …한다" says when a rule applies, not when it does not; a bracketed "(…는 제외한다)" is not the clause
        if not _excluding(quote, text):
            why = "no words that exclude"
    elif kind == "reference":
        rest = _DEROGATION.sub(" ", quote)
        ref = r"(" + rules.REF + r"(?: ?\[?별표(?: ?\d+)?(?:의 ?\d+)?\]?(?: 제\d+호)?)?)"
        m = re.search(ref + r"(?:을|를)? ?(?:준용|에 따|의 예|에서 정)", rest) or re.search(ref, rest)
        p = {"ref": m[1]} if m else {}
        why = "" if m else "no provision named"
    else:
        p = {"text": quote}
        why = "kept as text, not computed"
    p = {k: v.strip() for k, v in p.items() if v and v.strip()}
    return p, scope.strip(), why


_LIST_JOIN = re.compile(r"(?:\s|,|ㆍ|·|및|또는|과|와|부터|까지|내지|의 규정|\d)*")


def _listed_ref(ref: str, text: str) -> str:
    """The whole list of provisions that `ref` is one of ("법 제32조제1항과 제2항", "제26조 내지 제28조, 제41조")."""
    bare = rules_lost.unbracketed(text)
    found = [m for m in re.finditer(rules.REF, bare) if re.search(r"\d", m[0])]
    runs: list[list] = []
    for m in found:
        if runs and _LIST_JOIN.fullmatch(bare[runs[-1][-1].end():m.start()]):
            runs[-1].append(m)
        else:
            runs.append([m])
    for run in runs:
        whole = bare[run[0].start():run[-1].end()].strip()
        if len(run) > 1 and ref in whole and rules_lost.articles(whole):
            return whole
    return ref


def _part_ref(ref: str, raw: dict, text: str) -> str:
    """The provisions the words name for this ceiling: those after its own case, all of them when several are listed."""
    if not rules_lost.articles(ref):
        return ref
    part = rules_lost.ceiling_part(text, raw.get("conditions") or [])
    if not rules_lost.articles(part) or rules_lost.articles(part) == rules_lost.articles(ref):
        return ref
    found = [m for m in re.finditer(rules.REF, part) if re.search(r"\d", m[0])]
    return part[found[0].start():found[-1].end()].strip() if found else ref


# ---- one sentence ---------------------------------------------------------------------------------------------------
_NUMERIC = ("fraction", "value", "min", "max", "years", "months", "month_days", "per", "add", "below")


def _check_numbers(text: str, mapped: list[tuple[dict, str]]) -> None:
    """A numeric parameter stands in the words of its rule; the numbers of a sanction rule end up in a parameter."""
    def numbers(params: dict) -> set[Fraction]:
        return set().union(set(), *({record_number(v)} if "/" in v else sentence_numbers(v, words=False)
                                    for k, v in params.items() if k in _NUMERIC))

    held = set().union(set(), *(numbers(r["params"]) for r, _ in mapped))
    for rec, quote in mapped:
        kind, p = rec["kind"], rec["params"]
        written = {k: v for k, v in p.items() if k in _NUMERIC and v not in quote}
        absent = numbers(written) - sentence_numbers(quote)
        if absent and not (kind in ("reduction", "aggravation") and p.get("mode")):   # a shared number: checked there
            rec["_note"].append(("quote", "a number is not in the words of the rule"))
        if kind not in ("reduction", "aggravation", "replacement"):
            continue
        rest = _ASIDE.sub(" ", quote)
        for phrase in [c["text"] for c in rec["conditions"] + rec.get("unless", [])]:
            rest = rest.replace(phrase, " ")
        figures = sentence_numbers(re.sub(r"\d+차", " ", rest), words=False)      # "1차" names a step
        if figures - held:
            rec["_note"].append(("unplaced", "a number of the rule is in no parameter"))
        elif figures and kind != "replacement" and not (p.get("fraction") or p.get("value")) and not rec["_note"]:
            rec["_note"].append(("unplaced", "the rule has no amount although its words state one"))
def _phrases(raw: dict) -> list[str]:
    return [*(raw.get("conditions") or []), *(raw.get("except") or []), raw.get("limit") or ""]


_STATED_SHARE = re.compile(r"\d+분의 ?\d+|\d+(?:\.\d+)? ?(?:%|퍼센트)")


def _lost_share(text: str, records: list[dict]) -> str:
    """Why the records do not hold what the sentence states by a share; "" if they do. A record that only says "summed"
    or "the heaviest" for "the heaviest plus half of each other" would be computed as the whole."""
    if not _STATED_SHARE.search(text):
        return ""
    held = json.dumps([[r["params"], r.get("limit"), r.get("conditions"), r.get("unless")] for r in records], ensure_ascii=False)
    if re.search(r'"(?:fraction|rate|percent|multiplier|factor)', held) or _STATED_SHARE.search(held):
        return ""
    return "a share the sentence states is held by no record"


# ---- the record against the words of its own sentence -------------------------------------------------------------
# A predicate of a clause: "may" ("할 수 있다") or "must" (everything that ends a statement, "할 수 없다" included).
# "수 있는", "수 있도록" describe a noun or an aim and permit nothing.
_PREDICATE = re.compile(
    r"(?P<may>수(?:도|는|가)? ?있(?!는|도록|을)(?:다|으며|고|되|으나|으되|음)?)|"
    r"수(?:는|가)? ?없(?:다|으며|고|음)|(?:아니|안) ?(?:된다|되며)|(?:하여야|해야|되어야|어야) ?(?:한다|하며|하고|함)|"
    r"따르고|따르되|따르며|하되(?![가-힣])|하며(?![가-힣])|하고(?=,)|보며(?![가-힣])|[가-힣]다(?=\.(?:\s|$)|\s*$)|"
    r"(?<![가-힣])함(?![가-힣])")
# kinds where "may" and "must" differ in what is computed; a ceiling, a floor or a definition binds as written
_PERMISSIBLE = ("reduction", "aggravation", "replacement", "heaviest", "sum_of_several", "per_unit_addition",
                "proportional_formula")


def _no_asides(text: str) -> str:
    while True:
        out = re.sub(r"\[[^\[\]]*\]", "", _bare(text))
        if out == text:
            return out
        text = out


_RANGE_OF = (r"(?:(?:그|해당) )?(?:(?:처분 ?기준|정지 ?처분 ?기간|처분 ?기간|금액)(?:의)? )?{amount}(?:의)?(?: 이하의?)? ?"
             r"(?:기간 )?(?:범위(?: ?안)?(?:에서| 내에서)?|까지)")


def _restates(ceiling: str, kind: str, params: dict) -> bool:
    """The "limit" a reading gives a share or an amount is only its own "…의 범위에서": no separate ceiling."""
    if kind not in ("reduction", "aggravation") or params.get("mode") != "up_to":
        return False
    words = ceiling.strip(" .,")
    for m in _FRACTION.finditer(words):
        if _fraction_text(m[0]) == params.get("fraction"):
            return bool(re.fullmatch(_RANGE_OF.format(amount=re.escape(m[0])), words))
    value = params.get("value")
    return bool(value and re.fullmatch(_RANGE_OF.format(amount=re.escape(value)), words))


# "각 처분기준을 합산한 기간을 넘지 않는 범위에서": the ceiling is the standards added up
_UP_TO_THE_SUM = re.compile(r"각 (?:각의 )?(?:처분|부과) ?기준(?:에 따른 [가-힣]{2,4})?(?:을|를) (?:합산한|합한|더한) (?:기간|금액)(?:을|를)? ?"
                            r"(?:넘지|초과하지) (?:않는|아니하는|아니한) 범위(?: ?안)?(?:에서)?")


def _ceiling_record(kind: str, params: dict, ceiling: str, scope: str, conditions: list[dict]) -> dict | None:
    """The `cap` record of the ceiling a reading put beside a rule for several violations, where the words are one of
    the two plain ones: the standards added up, or a figure "의 범위에서"."""
    words = ceiling.strip(" .,")
    added = kind == "aggravation" and params.get("object") == "heaviest standard" and _UP_TO_THE_SUM.fullmatch(words)
    figure = kind == "sum_of_several" and re.fullmatch(r"(\d+ ?(?:개월|년|일))(?:의)? 범위(?: ?안)?(?:에서)?", words)
    if added:
        return rules._rec("cap", scope=scope, conditions=list(conditions), value="sum of the separate standards",
                          limit={"kind": "sum_of_parts"})
    if figure:
        return rules._rec("cap", scope=scope, conditions=list(conditions), value=figure[1],
                          limit={"kind": "fixed", "value": figure[1]})
    return None


_OF_THE_STEP = re.compile(r"에 따(?:라|른) [^.()]{0,30}?(?:처분|부과)[가-힣]{0,2}(?:을|를)? ?(?:하는|받는) 경우(?:에는?)?$|"
                          r"둘 이상 있었던 경우(?:에는(?: 높은 차수를 말한다)?)?$")


_EXCLUDING = re.compile(r"제외|않[는다고아]|아니[한하]|수 없|면제|뺀|빼|없다|그렇지|그러하지")


def _in_aside(quote: str, text: str) -> bool:
    """`quote` stands inside brackets in its sentence."""
    words = _no_asides(quote).strip(" .,")
    return quote in text and (not words or words not in _no_asides(text))


def _excluding(quote: str, text: str) -> bool:
    return not _in_aside(quote, text) and bool(_EXCLUDING.search(_no_asides(quote)))


def _into_the_count(records: list[dict], text: str) -> list[dict]:
    """"위반행위(X는 제외한다)의 횟수에 따른 … 적용한다": what such brackets leave out is left out of the count, so it is an
    exception of that rule. Without such a rule the exclusion record stays, marked as not read."""
    left_out = [b for b in re.findall(r"\((?:[^()]|\([^()]*\))*\)|\[[^\[\]]*\]", text) if "제외" in b]
    counts = [r for r in records if r["kind"] == "repeat_window"]
    out = []
    for r in records:
        said = r["conditions"]
        if counts and said and r["kind"] == "exclusion" and r["params"].get("what") == "excluded" \
                and not _excluding(r["quote"], text) \
                and all(any(c["text"] in b for b in left_out) for c in said):
            for c in counts:
                have = {x["text"] for x in c.get("unless") or []}
                c["unless"] = [*(c.get("unless") or []), *(x for x in said if x["text"] not in have)]
            continue
        out.append(r)
    return out


def _predicates(text: str, quote: str) -> list[str]:
    """"may"/"must" of every predicate from the start of `quote` to the first one at or after its end."""
    bare, words = _no_asides(text), _no_asides(quote).strip(" .,")
    start = bare.find(words)
    if start < 0 or not words:
        return []
    out = []
    for m in _PREDICATE.finditer(bare, start):
        out.append("may" if m["may"] else "must")
        if m.end() >= start + len(words) - 1:
            break
    return out


# a share said as the most something may come to: "그 합은 100분의 75의 범위를 초과할 수 없다", "2분의 1을 넘을 수 없다",
# "100분의 2를 초과하지 않는 범위에서 해당 금액의 2배를 더한다"
_BANNED = re.compile(r"(?:의)? ?(?:범위)?(?:를|을|는)? ?(?:(?:초과|넘)(?:할 수 없|을 수 없|하여서는|해서는|어서는|길 수 없)|"
                     r"(?:초과하여|넘어) [^.,]{0,20}?수 ?없|(?:초과하지|넘지) (?:않는|아니하는) 범위[^.]{0,30}?\d ?배)")
_SUM_BEFORE = re.compile(r"합(?:은|이|계는|계가)[^.,]{0,30}$")


def _is_ceiling(share: str, text: str) -> bool:
    """Every place the sentence says `share` says it as a ceiling, so no reduction or raise is by that share."""
    at = [(m.start(), m.end()) for m in _FRACTION.finditer(text) if _fraction_text(m[0]) == share]
    return bool(at) and all(_BANNED.match(text, b) or _SUM_BEFORE.search(text[:a]) for a, b in at)


_OF_THE_SUM = re.compile(r"(?:합산한|합한|더한) ?(?:기간|금액)의 ?$")


def _of_the_sum(share: str, text: str) -> bool:
    """"각각의 처분기준을 합산한 기간의 2분의 1까지": a share of the sum, which a share of the standard does not say."""
    at = [m.start() for m in _FRACTION.finditer(text) if _fraction_text(m[0]) == share]
    return bool(at) and all(_OF_THE_SUM.search(text[:a]) for a in at)


def _misread(rec: dict, text: str, quote: str) -> tuple[str, str]:
    """(check, detail) when a record says something else than the words of its sentence; ("", "") otherwise."""
    kind, p = rec["kind"], rec["params"]
    if kind in ("reduction", "aggravation") and (share := p.get("fraction")) and _is_ceiling(share, text):
        return "ceiling", f"{share} is the most it may come to there, not a share it is changed by"
    if kind in ("reduction", "aggravation") and (share := p.get("fraction")) and _of_the_sum(share, text):
        return "base", f"{share} is a share of the sum of the standards there, which the record does not say"
    said = _predicates(text, quote)
    waiver = kind == "exclusion" and re.search(r"면제(?:하거나|할 수)", text)
    if said and (kind in _PERMISSIBLE or waiver):
        if rec["modality"] == "may" and "may" not in said:
            return "modality", "may, although the clause does not say \"할 수 있다\""
        if rec["modality"] == "must" and "must" not in said:
            return "modality", "must, although the clause says \"할 수 있다\""
    if kind in ("reduction", "aggravation"):
        for key in ("fraction", "value"):
            if not (v := p.get(key)):
                continue
            found = [m[0] for m in _FRACTION.finditer(text) if _fraction_text(m[0]) == v] if key == "fraction" else [v]
            for f in found:
                after = text[text.find(f) + len(f):] if f in text else ""
                if re.match(r"(?:씩)?(?:의)? ?(?:(?:기간|금액)(?:의)? ?)?(?:을|를)? ?(?:이상|미만|초과(?!하지))", after):
                    return "bound", f"{f} is a lower or an open bound there, not the amount"
    if kind in ("reduction", "aggravation") and re.fullmatch(r"\d+ ?(?:년|개월|일)", v := str(p.get("value") or "")):
        after = [text[m.end():] for m in re.finditer(re.escape(v), text)]
        if after and all(re.match(r"분|간 ?(?:적용|유효)", a) for a in after):
            return "bound", f"{v} is which years or how long it applies there, not an amount taken off or added"
        if after and all(re.match(r"(?:으)?로 (?:한다|하며|하되|정한다)", a) for a in after):
            return "kind", f"the period is set to {v} there, not changed by it"
    if kind == "reduction" and (v := str(p.get("value") or "")) \
            and re.search(re.escape(v) + r"(?:을|를) 제외한 나머지[^.]{0,20}?추가로", text):
        return "kind", f"{v} is what is not paid again there, not a reduction by it"
    if kind == "repeat_window":
        stated = re.findall(r"(\d+) ?(년|개월)", quote)
        for key, unit in (("years", "년"), ("months", "개월")):
            if p.get(key) and stated and (p[key], unit) not in stated:
                return "period", f"{p[key]}{unit} is not the period these words state"
        if not re.search(r"적용|횟수|차수|가중|산정|처분 ?기준|부과 ?기준|기산", text):
            return "kind", "a period of a case, not the period earlier violations are counted in"
    if kind == "reference" and (ref := p.get("ref")):
        bare = _bare(text)
        at = [m.start() for m in re.finditer(re.escape(ref), bare)]
        if at and not re.search(r"\d", ref) and all(i and re.match(r"[가-힣]", bare[i - 1]) for i in at):
            return "reference", f"\"{ref}\" is part of another word"
        aside = [m.span() for m in re.finditer(
            re.escape(ref) + r"(?:[\s,ㆍ]|및|\d\)|[가-하]\))*(?:의 (?:규정|개별 ?기준|기준))?(?:에도|에) ?불구하고", bare)]
        if at and all(any(a <= i < b for a, b in aside) for i in at):
            return "derogation", f"\"{ref}\" is set aside, not referred to"
    return "", ""


def _without_bare_twins(records: list[dict]) -> list[dict]:
    """A reading that gives one rule twice, once with its conditions and once without any: the bare one would apply the
    rule in every case."""
    def same(a: dict, b: dict) -> bool:
        return (a["kind"], a["modality"], a["params"]) == (b["kind"], b["modality"], b["params"]) \
            and (a["quote"] in b["quote"] or b["quote"] in a["quote"])

    return [r for r in records
            if r["conditions"] or r.get("unless") or not any(same(r, x) and x["conditions"] for x in records)]


def map_sentence(text: str, reading: dict) -> tuple[list[dict], list[str], list[dict]]:
    """(records, reasons the sentence is not wholly read, refused records) of one model reading of `text`."""
    records, refused = [], []
    stated = sentence_numbers(text)
    left = (reading.get("left") or "").strip()
    mapped: list[tuple[dict, str]] = []                    # record, its quote
    aside: list[str] = []                                  # what "X에도 불구하고" sets aside
    for raw in reading.get("rules") or []:
        kind, quote = raw.get("kind"), raw.get("quote") or ""
        numbers = [(n, record_number(str(n))) for n in raw.get("number") or []]
        absent = [n for n, v in numbers if v is None or v not in stated]
        if kind not in KINDS:
            refused.append({"check": "unknown_kind", "kind": kind, "detail": str(kind)})
        elif absent:
            refused.append({"check": "number", "kind": kind, "detail": ", ".join(map(str, absent))})
        elif not quote or any(x not in text for x in [quote, *_phrases(raw)]):
            refused.append({"check": "not_copied", "kind": kind, "detail": quote[:80]})
        elif kind == "reference" and _DEROGATION.search(quote) \
                and not re.search(rules.REF, _DEROGATION.sub(" ", quote)):
            aside.append(_DEROGATION.search(quote)[0])
        else:
            params, scope, why = _params(kind, raw, quote, text)
            limit, note = None, []
            if kind == "cap" and params.get("ref"):
                params["ref"] = _part_ref(params["ref"], raw, text)
            if kind in ("cap", "reference") and params.get("ref"):
                params["ref"] = _listed_ref(params["ref"], text)
            if why:
                note.append(("other" if kind == "other" else "params", why))
            conditions = [{"mark": "", "text": c, "of": "inline"} for c in raw.get("conditions") or [] if c]
            if kind == "repeat_count_basis" and params.get("next") and rules_lost.STEP.search(text):
                # "가목에 따라 가중된 처분을 하는 경우 … (… 둘 이상 있었던 경우에는 높은 차수를 말한다)의 다음 차수" says how
                # the offence number is counted: the parameters hold it, and nothing is left for a query to answer
                conditions = [c for c in conditions if not _OF_THE_STEP.search(c["text"])]
            ceiling = raw.get("limit") or ""
            if kind == "cap":
                if params.get("value") == "sum of the separate standards":
                    limit = {"kind": "sum_of_parts"}
                elif params.get("ref"):
                    limit = {"kind": "statutory_maximum", "ref": params["ref"]}
                elif params.get("value"):
                    limit = {"kind": "fixed", "value": params["value"]}       # the conditions say whom it binds
            elif ceiling and "상한" in ceiling and _ref(ceiling):
                limit = {"kind": "statutory_maximum", "ref": _ref(ceiling)}
            elif ceiling and kind not in ("other", "replacement", "floor") and not _restates(ceiling, kind, params):
                note.append(("params", "the limit is not expressed"))
            extra = None
            unexpressed = ("params", "the limit is not expressed")
            if unexpressed in note and (extra := _ceiling_record(kind, params, ceiling, scope, conditions)):
                note.remove(unexpressed)
                limit = extra["limit"] if kind == "aggravation" else limit
            where = quote if "수 " in quote else text
            # a waiver the authority may give ("면제하거나 ... 할 수 있다") is not one it must give
            waiver = kind == "exclusion" and re.search(r"면제(?:하거나|할 수)", where)
            may = "수 있" in where if kind in ("reduction", "aggravation", "replacement") or waiver else \
                bool(re.search(r"수 있(?:다|으며|고|되)\.?$", quote))
            if kind == "replacement" and not params.get("from") and not params.get("to") \
                    and not re.search(r"감경|경감|줄[이여일]|갈음", quote):
                kind = "other"                                  # nothing is said to take anything's place
            check, detail = _misread({"kind": kind, "params": params, "modality": "may" if may else "must"}, text, quote)
            if check:
                refused.append({"check": check, "kind": kind, "detail": detail})
                continue
            rec = rules._rec(kind, "may" if may else "must", scope=scope,
                             conditions=conditions, limit=limit)
            rec["params"] = params
            rec.update(source=text, quote=quote, unless=[{"mark": "", "text": c, "of": "inline"}
                                                         for c in raw.get("except") or [] if c], _note=note)
            if not rec["unless"]:
                del rec["unless"]
            records.append(rec)
            mapped.append((rec, quote))
            if extra:
                extra.update(source=text, quote=quote, _note=[])
                records.append(extra)
                mapped.append((extra, quote))
    records = _into_the_count(_without_bare_twins(records), text)
    mapped = [(r, q) for r, q in mapped if any(r is x for x in records)]
    _check_numbers(text, mapped)
    rules_lost.item_scope(records, text)
    for rec in records:
        if m := _DEROGATION.search(text):
            rec["sets_aside"] = m[0]
    refused += [{"check": "derogation", "kind": "reference", "detail": d} for d in aside]
    reasons: list[tuple[str, str]] = []
    if records and _lost_share(text, records):
        reasons.append(("share", text))     # the sentence stands as unread; the check name says why
    if left:
        reasons.append(("left", left))
    if records or refused:
        held = [x for raw in reading.get("rules") or [] for x in _phrases(raw)] + [left]
        reasons += [("clause", c) for c in uncovered(text, held)]
    if any(r["check"] != "derogation" for r in refused):
        reasons.append(("refused", "a record of the sentence was refused"))
    return records, reasons, refused


# ---- reading runs ---------------------------------------------------------------------------------------------------
def _jsonl(path: Path):
    with open(path, encoding="utf-8") as f:
        yield from (json.loads(line) for line in f if line.strip())


class Readings:
    """The sentences of one or more reading runs, looked up by annex and text. The first run given wins."""

    def __init__(self, dirs: list[Path]) -> None:
        self.here: dict[tuple[str, str], dict] = {}
        self.anywhere: dict[str, dict] = {}
        self.entries: dict[tuple[str, str], str] = {}       # (run, sentence id) -> group
        self.used: set[tuple[str, str]] = set()
        self.files: list[Path] = []
        self.controls: list[dict] = []
        for d in dirs:
            d = Path(d)
            run, key = d.name, d / "key.jsonl"
            parts = sorted((d / "out").glob("*.jsonl"))
            if not key.is_file() or not parts:
                raise SystemExit(f"{d}: not a reading run (key.jsonl and out/*.jsonl)")
            self.files += [key, *parts]
            got = {r["id"]: r for p in parts for r in _jsonl(p)}
            for k in _jsonl(key):
                if k["id"] not in got:
                    continue
                entry = {"run": run, "id": k["id"], "reading": got[k["id"]]}
                self.entries[run, k["id"]] = k.get("group", "")
                text = k["text"].strip()
                if k.get("group") == "control":
                    self.controls.append({**entry, "key": k})
                for annex in {w[0] for w in k.get("where") or [[k["annex"]]]}:
                    self.here.setdefault((annex, text), entry)
                if not k.get("where") and not RE_CONTEXT.match(text):
                    self.anywhere.setdefault(text, entry)

    def get(self, annex: str, text: str) -> dict | None:
        entry = self.here.get((annex, text.strip())) or self.anywhere.get(text.strip())
        if entry:
            self.used.add((entry["run"], entry["id"]))
        return entry


def _note(rec: dict, text: str) -> None:
    rec["unparsed"] = f"{rec['unparsed']} / {text}" if rec["unparsed"] else text


def merge(annex: str, got: dict, readings: Readings, stats: Counter, log: list[dict]) -> None:
    """Adds the model records of the unread and partly read sentences of one annex to `got` (of `parse_annex`)."""
    segments = got["segments"]
    added: dict[int, list[dict]] = {}
    whys: dict[int, list[tuple[str, str]]] = {}
    for i, s in enumerate(segments):
        if s["status"] not in ("none", "partial", "full"):
            continue
        entry = readings.get(annex, s["text"])
        if not entry:
            continue
        if s["status"] == "full":
            stats["model.sentences.kept_pattern"] += 1
            continue
        own = [r for r in got["rules"] if r["source"] == s["text"] and r["path"] == s["path"]]
        if own and all(r["kind"] == "repeat_window" and r["conditions"][:1] and r["conditions"][0]["of"] == "items"
                       for r in own):
            stats["model.sentences.kept_pattern"] += 1     # held on purpose, for the items it names only
            continue
        records, reasons, refused = map_sentence(s["text"], entry["reading"])
        stats["model.sentences.read"] += 1
        for r in refused:
            stats[f"model.refused.{r['check']}"] += 1
            log.append({"annex": annex, "run": entry["run"], "sentence_id": entry["id"], "outcome": "refused", **r,
                        "text": s["text"]})
        if not records:
            stats["model.sentences.no_record"] += 1
            s["model"] = {"run": entry["run"], "id": entry["id"], "records": 0}
            continue
        for r in records:
            r.update(origin="model", run=entry["run"], sentence_id=entry["id"], sure=entry["reading"].get("sure"),
                     path=s["path"], where=s["where"], slot=None)
        added[i], whys[i] = records, reasons
        s["model"] = {"run": entry["run"], "id": entry["id"], "records": len(records)}

    def _whole(s: dict) -> bool:
        """Every clause of the sentence matched a pattern: the context note did not replace an unread clause."""
        return rules.parse_sentence(s["text"])[0] == "full"

    def same_item(j: int, i: int) -> bool:
        return segments[j]["path"] == segments[i]["path"] and segments[j]["where"] == segments[i]["where"]

    # the listed grounds under a sentence that announces them
    for i, records in added.items():
        s = segments[i]
        if not rules.RE_ANNOUNCE.search(s["text"]):
            continue
        under = [j for j, x in enumerate(segments) if x["where"] == s["where"] and len(x["path"]) > len(s["path"])
                 and x["path"][:len(s["path"])] == s["path"] and x["status"] in ("none", "ground")
                 and rules._is_ground(x["text"])]
        below = [x for x in segments if x["where"] == s["where"] and len(x["path"]) > len(s["path"])
                 and x["path"][:len(s["path"])] == s["path"]]
        direct = [x for x in below if len(x["path"]) == len(s["path"]) + 1]
        if not under:
            whys[i].append(("list", "the listed grounds were not found"))
        elif rules.missing_marks(list(dict.fromkeys(x["path"][len(s["path"])] for x in below))):    # titles too
            whys[i].append(("list", "listed item missing"))
        elif any(not rules._is_ground(x["text"]) and x["status"] != "full" for x in direct):
            whys[i].append(("list", "a listed item was not read"))
        for r in records:
            r["conditions"] += [{"mark": segments[j]["path"][-1], "text": segments[j]["text"], "of": "listed"}
                                for j in under]

    # in order, so a proviso sees what became of the sentence before it
    for i, s in enumerate(segments):
        before = i - 1 if i and same_item(i - 1, i) else None
        unread_before = before is not None and segments[before]["status"] == "none" and not added.get(before)
        if i not in added:
            # a pattern sentence that was partial only for want of the sentence before it
            if s["status"] == "partial" and s["unparsed"] == CONTEXT_NOTES[0] and before is not None \
                    and segments[before]["status"] == "full" and _whole(s):
                s.update(status="full", unparsed="")
                for r in got["rules"]:
                    if r["source"] == s["text"] and r["path"] == s["path"] and r["unparsed"] == CONTEXT_NOTES[0]:
                        r["unparsed"] = ""
                stats["model.sentences.pattern_proviso_resolved"] += 1
            continue
        # a pattern sentence that was partial only for want of a sentence the model has now read
        if s["status"] == "partial" and s["unparsed"] == CONTEXT_NOTES[0] and before is not None \
                and segments[before]["status"] == "full" and _whole(s):
            s.update(status="full", unparsed="")
            for r in got["rules"]:
                if r["source"] == s["text"] and r["path"] == s["path"] and r["unparsed"] == CONTEXT_NOTES[0]:
                    r["unparsed"] = ""
            s.pop("model", None)
            stats["model.sentences.pattern_proviso_resolved"] += 1
            continue
        records, reasons = added[i], whys[i]
        if unread_before and (s["text"].startswith("다만") or (s["text"].startswith("이 경우") and
                              any(r["kind"] in ("cap", "exclusion") for r in records))):
            reasons.append(("proviso", CONTEXT_NOTES[0]))
        if s.get("lost"):
            reasons.append(("list", s["lost"]))
        shared = [(c, t) for c, t in reasons]
        clean = not shared
        for r in records:
            own = r.pop("_note")
            for _, t in own + shared:
                _note(r, t)
            stats[f"model.records.{'partial' if r['unparsed'] else 'full'}"] += 1
            stats[f"model.rules.{r['kind']}"] += 1
            clean = clean and not own
            log.append({"annex": annex, "run": r["run"], "sentence_id": r["sentence_id"], "kind": r["kind"],
                        "outcome": "partial" if r["unparsed"] else "added",
                        "check": ",".join(sorted({c for c, _ in own + shared})), "detail": r["unparsed"],
                        "text": s["text"]})
        for check in {c for c, _ in shared}:
            stats[f"model.partial_sentences.{check}"] += 1
        stats[f"model.sentences.{'full' if clean else 'partial'}"] += 1
        s["rules"] = s["rules"] + [r["kind"] for r in records]
        s["status"] = "full" if clean else "partial"
        s["unparsed"] = "" if clean else " / ".join(t for _, t in shared) or s["text"]
        s["read_by"] = "model"
        got["rules"] += records
    rules.qualify(segments, got["rules"])
    _check_lost(annex, got, stats, log)
    for i, s in enumerate(segments):              # listed grounds under an announcing sentence that is now read
        if s["status"] == "full" and s.get("read_by") == "model" and rules.RE_ANNOUNCE.search(s["text"]):
            for x in segments:
                if x["status"] == "none" and x["where"] == s["where"] and len(x["path"]) > len(s["path"]) \
                        and x["path"][:len(s["path"])] == s["path"] and rules._is_ground(x["text"]):
                    x.update(status="ground", unparsed="")


def _check_lost(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A sentence that counts as fully read and has a model record, of which the records do not hold everything, is
    partly read; the pieces are named on the sentence (`missing`) and on its records."""
    second = any(re.search(r"제[3-9]호(?:[가-하]목)?(?:의)? ?개별 ?기준", s["text"]) for s in got["segments"])
    for s in got["segments"]:
        if s["status"] != "full" or s.get("read_by") != "model":
            continue
        records = [r for r in got["rules"] if r["source"] == s["text"] and r["path"] == s["path"]]
        pieces = rules_lost.lost(s["text"], records, second)
        if not pieces:
            continue
        named = "; ".join(f"{kind}: {words}" for kind, words in pieces)
        s.update(status="partial", unparsed=s["text"], missing=[list(x) for x in pieces])
        for r in records:
            _note(r, f"not held: {named}")
        stats["model.sentences.full"] -= 1
        stats["model.sentences.partial"] += 1
        stats["model.lost.sentences"] += 1
        for kind in {k for k, _ in pieces}:
            stats[f"model.lost.{kind}"] += 1
        log.append({"annex": annex, "run": records[0].get("run"), "sentence_id": records[0].get("sentence_id"),
                    "outcome": "partial", "check": "lost", "detail": named, "text": s["text"]})


def check_patterns(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """The same comparison over the sentences the patterns read. A piece of a hard kind (`rules_lost.HARD`) makes the
    sentence partial; the others are only logged."""
    second = any(re.search(r"제[3-9]호(?:[가-하]목)?(?:의)? ?개별 ?기준", s["text"]) for s in got["segments"])
    for s in got["segments"]:
        if s["status"] != "full" or s.get("read_by") == "model":
            continue
        records = [r for r in got["rules"] if r["source"] == s["text"] and r["path"] == s["path"]]
        if not records:
            continue
        pieces = rules_lost.lost(s["text"], records, second, pattern=True)
        if not pieces:
            continue
        hard = [(k, w) for k, w in pieces if k in rules_lost.HARD]
        named = "; ".join(f"{k}: {w}" for k, w in hard or pieces)
        for k in {k for k, _ in pieces}:
            stats[f"pattern.flagged.{k}"] += 1
        if hard:
            s.update(status="partial", unparsed=s["text"], missing=[list(x) for x in hard])
            for r in records:
                _note(r, f"not held: {named}")
            stats["pattern.lost.sentences"] += 1
        log.append({"annex": annex, "outcome": "partial" if hard else "flagged",
                    "check": "lost_pattern" if hard else "flag_pattern", "detail": named, "text": s["text"]})


# ---- the control sentences ------------------------------------------------------------------------------------------
def _signature(r: dict) -> tuple:
    return (r["kind"], json.dumps(r["params"], ensure_ascii=False, sort_keys=True), r["modality"])


def compare_controls(readings: Readings) -> list[dict]:
    """One row per control sentence: its mapped model records against the pattern records of the same text."""
    rows = []
    for c in readings.controls:
        text = c["key"]["text"]
        _, pattern, _ = rules.parse_sentence(text)
        mapped, reasons, refused = map_sentence(text, c["reading"])
        a, b = Counter(map(_signature, pattern)), Counter(map(_signature, mapped))
        for r in mapped:
            r.pop("_note")
        rows.append({"run": c["run"], "sentence_id": c["id"], "text": text, "equal": sum((a & b).values()),
                     "pattern": len(pattern), "model": len(mapped),
                     "pattern_only": [list(x) for x in (a - b).elements()],
                     "model_only": [list(x) for x in (b - a).elements()],
                     "reasons": [t for _, t in reasons], "refused": [r["check"] for r in refused]})
    return rows
