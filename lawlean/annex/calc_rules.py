# SPDX-License-Identifier: Apache-2.0
"""Answers a query: the lookups of lawlean/annex/calc.py, then the general rules of the annex (annex_rules records).

`query["facts"]` says which rules the case calls for; every amount, fraction and period of a rule comes from the
annex_rules record, never from the query (except `ceiling`, a ceiling the statute sets and the annex only names)::

    reduce, aggravate  true: a ground holds. The range up to the fraction of the reduction / aggravation rule
    ground             words that pick one of several reduction or aggravation rules
    arrears            true: an exclusion "no reduction" applies
    repetitions        n: the violation was repeated n times while a disposition was under way; only as a
                       per_repetition record states the addition
    grounds            n: the number of grounds that hold, where the annex adjusts by one amount per ground
    offence            {"count": n, "priors": [{"years_ago": x, "ordinal": k}]}: checked against the window rule.
                       count "unknown": computed from the priors and put into the query's "N차"/"N회" word; a prior
                       may then say "years_ago": "unknown" or "counts": "unknown" (whether it is counted)
    combine            "heaviest" or "sum" of the lookups "a" and "b" ("b" may be a list of lookups);
                       combine_extra: the case asks for the addition to the heaviest standard, so that rule has to be
                       read
    as                 "day" or "month": the unit of a suspension in the answer (needs the days of a month)
    ceiling            the statute's maximum, in the unit of the answer; it wins over a looked-up one, and a
                       difference is reported in `ceilings`
    round              true: cut as the rounding rule says
    unsupported        words: the case needs a rule this calculator does not apply, so it is refused
    reduce, aggravate, arrears may also be "unknown": the answer then lists the outcomes with and without
    holds, not_holds   conditions or exceptions that are true / false in the case: the whole phrase, the id the
                       answer prints, or words that fit only one condition of the annex (words that fit more refuse)
    disposition        the kind of suspension asked about ("업무정지"), where a rule is only for one kind
    grade_shift        {"sentence", "other"}: a sentence of the annex moves the looked-up grade one up or down (`calc_grade`)

No stated fact is dropped: a fact of another name refuses, a `holds`, `ground`, `reduce`, `aggravate`,
`combine_extra` or `repetitions` that no applied, ruled-out or conditional rule reads refuses and quotes the sentence it
seems to be about, and a `not_holds`, `arrears`, `disposition` or `as` that nothing reads is listed in `unused_facts`.
A sanction period is held to the maximum of the Act under the provision the row cites (annex_ceilings); a mandatory
aggravation excludes the bare standard (`open_below`, value ">lo..hi").

A record with `unparsed` words is never applied. A record with `conditions`, `unless`, a `scope` of several
violations, `applies_to` or `sets_aside` (a sentence that begins "…에도 불구하고") applies only when they are met.
Where the only obstacle is a condition the query neither states nor answers, the answer is `conditional`: `cases`
holds the answer under each outcome and none is a default. Conditions that change nothing are merged away and listed
in `not_material`; more than 16 remaining cases (or 64 explored) are refused.
A query silent about `reduce` / `aggravate` gets the standard without them, and `unadjusted` names the rules of the
annex that could still change it. Where the sentence of a replacement is a power ("감경할 수 있다"), `value` is what
it may be reduced to and `otherwise` what stands if the power is not used. A replacement with no upper bound gives
"X.." with `open_above`. A ceiling or floor that would not change the answer is listed in
`open_caps`. A floor on an amount binds whether or not it was reduced, unless its sentence speaks of lowering. A statutory ceiling is taken from `facts.ceiling`, else from the annex_ceilings rows of the annex
(lawlean/annex/ceilings.py; of several maxima only the one the looked-up row's legal basis picks); without either the
query is refused and the article is named in `needs_ceiling`. Each ceiling used is listed in `ceilings`. Every applied
record is named in `applied` with its sentence and origin (pattern / model).

A rule that is needed and was not read, or a sentence on the same subject that was only partly read, refuses the
query and is named. Where discretion is involved the answer is a review candidate, never a decision.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from fractions import Fraction

from . import ceilings as statute
from . import calc_bands, calc_base, calc_each, calc_except, calc_expr, calc_grade, calc_query, calc_scope, calc_steps, calc_valid, values
from .calc import CURRENCY, TWO, UNNUMBERED, ByCase, Refuse, _has, _has_path, _summed, action_guard, evaluate, find, inside, number, resolve, show, show_span, sq

# words by which a sentence not fully read may be about a rule
TOPICS = {"reduction": r"감경|줄[이여일]", "aggravation": r"가중|늘[리려릴]", "cap": r"상한|넘을 수 없|초과할 수 없|넘지 못",
          "heaviest": r"무거운|둘 이상", "sum_of_several": r"합산|둘 이상", "repeat_window": r"최근\s?\S{0,4}년",
          "rounding": r"끝수|버린|버리|절사", "unit_conversion": r"1개월.{0,10}30일",
          "floor": r"하한|미만으로 (?:할|줄|감경|낮)|낮출 수 없|이상으로 (?:한다|하여야|부과)",
          "per_repetition": r"횟수 ?마다|분의 ?\d+씩"}
# the facts a query may state; another name is refused, since nothing would read it
FACTS = {"reduce", "aggravate", "ground", "arrears", "offence", "combine", "combine_extra", "disposition", "holds",
         "not_holds", "as", "ceiling", "round", "unsupported", "repetitions", "grounds",
         "applied", "grade_shift"}
# a ceiling whose only reference is the provision it sets aside (`rules_forms`)
RE_ASIDE_ONLY = re.compile(r"the provision named is the one the sentence sets")
# a sentence that raises by its own force ("가중한다"), and one that only permits it ("가중할 수 있다")
RE_MAY_RAISE = re.compile(r"(?:가중|늘[리려릴]|더[하해할])[^.,]{0,30}?수 ?있")
# a condition that is only a citation ("법 제19조제4항제1호에 해당하는 경우")
RE_CITED = re.compile(r"(?P<law>[법영] )?(?P<cites>(?:제\d+[조항호](?:의\d+)?|부터|까지|및|또는| ?각 ?[목호]|(?:의 규정 중|의) 어느 하나|법 (?=제)|[ ㆍ,])+?)"
                      r"(?:의 규정)?"
                      r"(?:(?:의 [가-힣 ]{0,20}?사유)?(?:에|에 따른 경우에) ?해당(?:하는|되는) ?(?:(?:경우|때)(?:에는|에)?|자)"
                      r"|에 따른 (?:지정|등록|허가|면허|인가|승인)?의? ?(?:취소|말소)(?:인 경우)?)"
                      r"(?:는 제외한다\.?)?")
RE_CITE = re.compile(r"제(\d+)([조항호])(?:의(\d+))?|(부터)|(까지)|(및|또는|[ㆍ,])")
# the kinds of record that answer a fact
READS = {"reduce": {"reduction", "replacement", "step_replacement", "exclusion"}, "aggravate": {"aggravation", "exclusion"}}
# "가중 또는 감경처분하려는 경우": names the case another rule is for; it gives no power to reduce or raise
RE_OCCASION = re.compile(r"(?:가중|감경)(?: ?(?:또는|이나|ㆍ) ?(?:가중|감경))?(?: ?처분)?(?:을)? ?"
                         r"(?:하려|하려고 하|하|되)는 (?:경우|때)")
RE_DAY_CUT = re.compile(r"1일 ?미만[^.]{0,30}?(?:제외|버린|버리|산입하지)")
# words of a floor sentence that binds only a reduced amount, and an amount of money a sentence states
RE_LOWERING = re.compile(r"감경|경감|줄[이여인일]|낮추|낮출|낮춘|낮은")
RE_MONEY_WORDS = re.compile(r"\d[\d,.]*(?: ?[십백천]?[만억])* ?[십백천]?원")
# a sentence that imposes a sanction of its own ("…등록을 취소해야 한다"): it may replace what the table says
RE_IMPOSES = re.compile(r"(?:(?:취소|말소|폐쇄|해임|해지)(?: ?처분)?|정지(?: ?처분)?(?: ?\d+ ?(?:개월|일))?)(?:을|를|으로|로)? ?"
                        r"(?:해야|하여야|한다|하고|하며|하되|함(?![께가-힣])|할 수 (?:있|없)?|처분(?:한다|해야|하여야|할)|"
                        r"명(?:해야|하여야|한다|할)|부과한다)")
# a sentence that waives an amount ("수수료를 무료로 한다"): the answer may be nothing
RE_WAIVES = re.compile(r"(?:수수료|사용료|요금|점용료|과태료|과징금|부담금|통행료|입장료|관람료|이용료)[^.]{0,40}?"
                       r"(?:무료|면제|감면|징수하지 ?(?:아니|않)|부과하지 ?(?:아니|않)|받지 ?(?:아니|않))")
# a sentence that adds a second sanction to the one of the table ("경고를 함께 부과한다")
RE_ADDS = re.compile(r"(?:경고|주의|시정 ?명령|개선 ?명령|과태료|과징금)[^.]{0,20}?(?:함께|같이|병과|병행)\S* ?(?:부과|처분|명|할|한)")
RE_GRANTS_LOWERING = re.compile(r"(?:감경|경감|줄일|낮출)(?:하여)?(?:할)? ?(?:수 있|한다|해야|하여야|할 필요)")
RE_OF_SEVERAL = re.compile(r"둘 ?이상|2 ?이상의 (?:위반|처분)|각각의 (?:위반|처분)|가장 무거운|무거운 (?:위반|처분)")
RE_OF_ITEMS = re.compile(r"(?:위 표 )?(?P<items>제2호 ?[가-힣]목(?: ?\d+\))?)의 (?:위반|규정을 위반)")
MOST_CASES = 16             # outcomes of a conditional answer, after those that agree are merged
MOST_LEAVES = 64            # outcomes computed before merging
UNKNOWN = "unknown"
# the facts a query may leave unknown, and what is assumed true or false for each
TRISTATE = {"reduce": "a ground of reduction holds", "aggravate": "a ground of aggravation holds",
            "arrears": "the person is in arrears"}
MARK_ORDER = "가나다라마바사아자차카타파하거너더러머버서어저처커터퍼허고노도로모보소오조초코토포호"
RE_OFFENCE_WORD = re.compile(r"^\s*\d+(?=\s*(?:차|회))")
RE_ITEM_TOKEN = re.compile(r"(?:(?P<mok>[가-힣])목)?(?P<subs>(?:\d+\))*)")


# conditions that only restate what the query states; each is matched against the whole condition
_END = r"(?:\s*(?:경우|때)(?:에는|에도|에)?)"
RE_ANNOUNCED = re.compile(r"(?:위반행위(?:자)?(?:가|의 행위가)? )?다음(?: 각 [목호])?의 어느 하나에 해당(?:하는|되는)" + _END)
RE_SEVERAL = re.compile(r"(?:(?:(?:과태료|과징금|처분)(?: ?부과)?의? ?(?:사유|대상)에 해당하는 )?위반행위가 )?(?:동시에 )?"
                        r"둘 이상 ?(?:있는|인|일)" + _END + r"|(?:위반행위가 둘 이상인 경우로서 )?"
                        r"그에 해당하는 각각의 처분 ?(?:기준|내용)이 다른" + _END)
RE_ALL_OF = re.compile(r"(?:위반행위가 (?:둘|2) ?이상인 경우로서 (?:그에 해당하는 )?)?(?:(?:둘|2) ?이상의 )?(?:"
                       r"(?:각각의 )?처분 ?기준이 (?:모두|같은)|각각의 처분 ?기준이) ((?:[가-힣]+ ){0,2}[가-힣]*?정지)(?:인|일)" + _END)
# "그 처분기준이 모두 영업정지 또는 반입정지인 경우": every standard is one of the kinds named
# "둘 이상의 위반행위에 대한 처분기준이 검사중지인 경우에는": the standards of the violations themselves
RE_TWO_ON = re.compile(r"(?:위반행위가 (?:둘|2) ?이상인 경우로서 )?(?:둘|2) ?이상의 위반행위에 대한 (?:각각의 )?처분 ?기준이 "
                       r"(?:모두 )?(?P<kind>[가-힣]*?(?:정지|중지))(?:인|일)" + _END)
RE_ALL_KINDS = re.compile(r"(?:다만, )?(?:그 |(?:(?:둘|2) ?이상의 )?(?:각각의 )?)처분 ?기준이 모두 "
                          r"(?P<kinds>(?:[가-힣]*?정지)(?:(?: 또는 |[ㆍ,] ?)[가-힣]*?정지)+)(?:인|에 해당하는)" + _END)
RE_STANDARDS_CASE = re.compile(r"(?:위반행위가 (?:둘|2) ?이상인 경우로서 )?(?:그에 해당하는 )?(?:각각의 )?"
                               r"처분 ?(?:기준|내용)이 (?:각각 |서로 )?(?:다른|같은|동일한) ?(?:경우|때)(?:에는|에)?")
# a clause that names the standards anew as alike ("둘 이상이 같은 영업정지인", "둘 이상의 처분기준이 모두 업무정지인"): it is
# not inside the case of the standards that differ. "각각의 처분기준이 모두 …" after "다른 경우" is, and settles nothing more
RE_ALIKE_ANEW = re.compile(r"(?:둘|2) ?(?:(?:개|가지) )?이상(?:의)?(?:(?!다른)[^,.]){0,20}?(?:모두 |같은 |동일한 )")
# the case opened again after the standards that differ: "…다른 경우에는 …, 위반행위가 둘 이상인 경우로서 … 업무정지인 경우"
RE_ANEW_OPENING = re.compile(r"다른 ?(?:경우|때).*?(?:둘|2) ?이상인 (?:경우|때)로서 (?:그에 해당하는 )?(?:각각의 )?"
                             r"처분 ?(?:기준|내용)이 (?!다른)")
# a clause on a kind of standard that may or may not be inside the case of those that differ ("…다른 경우에는 …, 각각의
# 처분기준이 업무정지인 경우에는 …"): both readings are given
RE_DEPENDENT = re.compile(r"(?:각각의 |둘 ?이상의 |2 ?이상의 )처분 ?(?:기준|내용)이 (?:(?!다른)[^,.]){0,30}?"
                          r"(?:정지|제한|중지|금지)(?:(?!다른)[^,.]){0,8}?(?:인|에 해당하는|일) ?(?:경우|때)")
RE_OVER_ITSELF = re.compile(r"(?:[가-힣 ]*?(?:금액|기간)[이은] )?(?P<n>[\d,]+(?:억|만)?원|\d+(?:년|개월|일))[을를]? ?"
                            r"(?:초과하(?:면|는 (?:경우|때)(?:에는|에)?)|넘(?:으면|는 (?:경우|때)(?:에는|에)?))")
# the kinds of rule that adjust a standard: what `reduce` / `aggravate` false leaves out
ADJUSTING = ("reduction", "replacement", "aggravation", "cap", "floor")
RE_KINDS_JOINED = re.compile(r" ?또는 ?|이거나 ?|, ?|(?<=정지)[와과] ")
RE_RAISING = re.compile(r"(?:(?:과태료|과징금|처분)[을를]? )?(?:늘리는|늘려 (?:부과|처분)하는|가중(?:하여 (?:부과|처분))?하는)" + _END)
RE_ARREARS = re.compile(r"(?:(?:과태료|과징금)[를을] )?(?:체납|미납)하고 있는 (?:위반행위자|" + _END.strip() + r")")
RE_SAME = re.compile(r"같은 (?:유형의 )?위반행위로 [^,]{0,20}?(?:처분|부과)[^,]{0,8}?받은" + _END)
RE_FRACTIONAL = re.compile(r"[^,]*소수점 이하(?:로|가) (?:산출|계산)(?:되는|된)" + _END)
# the words that announce the listed grounds of a reduction or an aggravation
RE_GROUNDS = re.compile(r"(?:위반 ?행위의 동기[^,]{0,50}?)?다음(?:의|에)? ?[^,]{0,25}?(?:사유|어느 ?하나)[^,]{0,25}?"
                        r"(?:경우(?:에는|에)?|고려하여)")
# a list of what the authority weighs: it is what `reduce` / `aggravate` states, not a condition of its own
RE_WEIGHED = re.compile(r"(?P<what>.*?)(?:을|를)? ?(?:모두 |종합적으로 )?고려(?:하여|해서)(?P<rest>.*)")
# nothing but what is taken into account ("…등을 고려하여"): no case of its own
RE_ONLY_WEIGHING = re.compile(r"(?:(?!경우|때|인정).)*(?:을|를) ?(?:모두 |종합적으로 )?고려(?:하여|해서)")
# only the words over a list of grounds: no condition beside the grounds themselves
RE_LIST_LEAD = re.compile(r"(?:[^,]{0,40}?[은는] )?(?:위반행위자가 )?다음(?:의)? ?(?:각 ?[호목]의 )?어느 ?하나에 "
                          r"?해당(?:하는|되는) 경우(?:에는|에)?")
# the same words before a further condition ("… 사유가 있는 경우 행정처분기준이 업무정지에 해당하는 때에는"): the grounds meet the
# lead, and what follows is its own condition
RE_LEAD_OF_GROUNDS = re.compile(r"(?:위반행위[가는] )?다음(?:의)? ?(?:각 ?[호목]의 )?어느 ?하나에 ?"
                                r"(?:해당(?:하는|되는) (?:사유가 있는 )?)?경우(?:에는|에)? (?=\S)")
# "행정처분기준이 업무정지에 해당하는 때에는": the kind of the looked-up standard
RE_STANDARD_IS = re.compile(r"(?:그 )?(?:행정 ?)?처분 ?기준이 (?P<kinds>[가-힣]*정지)에 해당(?:하는|할|되는) (?:때|경우)(?:에는|에)?")
# words of a sentence that bind the reduction as well as the raise: a limit, or a further case of both
RE_REACHES_BOTH = re.compile(r"초과|넘[지어을는]|이 경우|가중(?:하거나|ㆍ| 또는 | 및 )?(?:감경|경감)(?:하는|한) (?:경우|때)|"
                             r"감경(?:하는|한) 경우|단위로|에도")
# the rows a listed ground leaves out of itself, or keeps to: "(제2호가목의 경우는 제외한다)"
RE_BRACKET = re.compile(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)|다만, ?([^.]*?제외(?:한다|함)?)")
# an item of the annex; "제2조제1호" is an item of an Article and no row
RE_ROW_REFERENCE = re.compile(r"(?<![조항])(?<![조항] )제\d+호(?!에 따른)|(?<![가-힣])[가-하]목")
RE_OF_AN_ACT = re.compile(r"법 |제\d+조|같은 조")          # its 호 are the Act's
# "제2호우목의 위반행위로 … 산정되는 경우": the rows named and something more about them
RE_ROWS_AND_MORE = re.compile(r"\s*((?:제2호)?[가-하]목(?: ?(?:ㆍ|,|및|또는) ?[가-하]목)*)의 위반행위로 ")
_OF_ROWS = r"\s*(?:의|에 ?해당(?:하는|되는))?\s*(?:위반 ?행위|경우)?\s*"
RE_ROWS_LEFT_OUT = re.compile(_OF_ROWS + r"(?:에는|는|은)?\s*제외(?:한다|함)?\.?\s*$")
RE_ROWS_KEPT = re.compile(_OF_ROWS + r"(?:에만|만)\s*(?:해당|적용)(?:한다|함)?\.?\s*$")
# the kinds whose listed grounds are the grounds of one measure
GROUND_MEASURE = {"reduction": "reduce", "replacement": "reduce", "aggravation": "aggravate"}
RE_WEIGHED_REST = re.compile(r"(?: ?[^,]{0,30}?(?:줄일|감경할|늘릴|가중할) ?필요가 있다고 ?인정(?:되|하)는" + _END + r")?")
_WEIGHED_WORDS = re.compile(r"[가-힣 ]{0,20}(?:권자|장관|교육감|기관|청장|지사|시장)[은는] |그 밖에|해당하는|해당|위반 ?행위|"
                            r"위반 ?상태|위반 ?사항|위반|동기|내용|정도|결과|횟수|기간|다음|아래|각 호|어느 하나|사유|사항|"
                            r"등|및|과|와|의|에|그|[ ㆍ⋅·,]")
# the disposition a replacement replaces, as its condition words it
RE_IS_DISPOSITION = re.compile(r"(?:(?:이 경우 )?(?:그 )?(?:위반행위가 )?(?:행정)?(?:처분이 )?)?(?P<from>[가-힣 ]*?(?:취소|말소|폐쇄))(?: ?처분)?(?: ?대상)?"
                               r"(?: ?\([^()]*\))?(?:인|일|의)" + _END)
# only names the provision this sentence overrides ("나목에도 불구하고"): nothing the case could make false
RE_NOTWITHSTANDING = re.compile(
    r"(?:(?:제\d+[조항호](?:의\d+)?|[가-힣]목)(?:(?:부터|내지) ?(?:제\d+[조항호]|[가-힣]목)까지)?(?:의)?"
    r"(?: 규정| 과징금(?: 기준|의? 산정 ?방법))?(?: ?(?:및|ㆍ|,|와|과) ?)?)+에도 불구하고")
# a sentence that speaks of raising: its ceiling binds only a raised value
RE_RAISE_WORDS = re.compile(r"(?:늘리|늘려|가중)\S*(?: (?:부과|처분)하\S*)? (?:경우|때)")


def item_paths(text: str) -> list | None:
    """The items a rule names ("제2호나목 및 다목") as mark paths; None if the words are not fully understood or are
    about another 호 than the individual standards."""
    t = sq(text)
    if any(n != "2" for n in re.findall(r"제(\d+)호", t)):
        return None
    t = re.sub(r"제\d+호(?:의)?|같은호", "", t)
    out: list = []
    mok, span = "", None
    for piece in re.split(r"(ㆍ|,|및|또는|부터|까지의|까지)", t):
        if piece == "부터":
            span = out.pop() if out else ()
            if len(span) != 1:
                return None
            continue
        if piece in ("", "ㆍ", ",", "및", "또는", "까지", "까지의"):
            continue
        m = RE_ITEM_TOKEN.fullmatch(piece)
        mok = m and m["mok"] or mok
        if not m or not mok or mok not in MARK_ORDER:
            return None
        got = (mok, *re.findall(r"\d+\)", m["subs"]))
        if span is None:
            out.append(got)
            continue
        a, b = MARK_ORDER.index(span[0]), MARK_ORDER.index(mok)
        if len(got) != 1 or a > b:
            return None
        out += [(x,) for x in MARK_ORDER[a:b + 1]]
        span = None
    return out if out and span is None else None


def _listed(entry: dict, ho: int | None, path: tuple | None, labels: list) -> bool | None:
    """Is a row one an entry of `items.list` names? None where the row does not show it."""
    if m := re.search(r"제 ?(\d+)호", entry.get("under") or ""):
        if ho is not None and int(m[1]) != ho:
            return False
        if ho is None and int(m[1]) != 2:
            return None
    ends = [entry.get("mark") or entry.get("from") or "", entry.get("to") or ""]
    if ends[0].startswith("제"):                 # rows that are numbered: "제5호의2"
        marks = [m for x in labels[:1] if (m := re.match(r"\s*(\d+)(?:의 ?(\d+))?\.", str(x)))]
        named = [m for e in ends if e and (m := re.fullmatch(r"제(\d+)호(?:의(\d+))?", e.replace(" ", "")))]
        if not marks or len(named) != len([e for e in ends if e]) or "sub" in entry:
            return None
        own = (int(marks[0][1]), int(marks[0][2] or 0))
        low, high = (int(named[0][1]), int(named[0][2] or 0)), (int(named[-1][1]), int(named[-1][2] or 0))
        return low <= own <= high
    if not path or path[0] not in MARK_ORDER:
        return None
    if "from" in entry:
        return MARK_ORDER.index(ends[0]) <= MARK_ORDER.index(path[0]) <= MARK_ORDER.index(ends[1])
    if path[0] != ends[0]:
        return False
    if "sub" not in entry and "sub_from" not in entry:
        return True
    if len(path) < 2:
        return None                              # the row is the whole item and the rule names a part of it
    if "sub" in entry:
        return path[1] in entry["sub"]
    numbers = [x[:-1] for x in (entry["sub_from"], path[1], entry["sub_to"])]
    return int(numbers[0]) <= int(numbers[1]) <= int(numbers[2]) if all(x.isdigit() for x in numbers) else None


def row_path(labels: list) -> tuple | None:
    """The item of a table row from the marks of its row labels: ("나", "1)"); None without a 목 mark."""
    mok, subs = "", []
    for label in labels:
        text = str(label).strip()
        if (m := re.match(r"([가-힣])\.", text)) and m[1] in MARK_ORDER:
            mok, subs = m[1], []
        elif m := re.match(r"(\d+\)|[가-힣]\))", text):
            subs.append(m[1])
    return (mok, *subs) if mok else None


class Branch(Exception):
    """A condition the answer depends on and the query leaves open: (key, text, source)."""


class NeedsCeiling(Refuse):
    def __init__(self, ref: str, why: str = "") -> None:
        super().__init__(f"the cap of {ref} is needed and the annex does not state its amount (give facts.ceiling)"
                         + (f"; not looked up: {why}" if why else ""))
        self.ref = ref


def cited(text: str) -> list | None:
    """[(article, paragraph, item)] of "제a조제b항제c호 및 제d호"; None where a range or a form is not understood."""
    t = "".join(text.split())
    out, at, start, ranged = [], [None, None, None], None, None
    pos = 0

    def close() -> bool:
        nonlocal ranged
        if at[0] is None:
            return False
        got = tuple(at)
        if ranged:
            a, b = ranged, got
            level = max(i for i in range(3) if b[i] is not None)
            if a[:level] != b[:level] or a[level] is None or not (a[level].isdigit() and b[level].isdigit()):
                return False
            out.extend((*a[:level], str(n), *a[level + 1:]) for n in range(int(a[level]), int(b[level]) + 1))
            ranged = None
        else:
            out.append(got)
        return True
    for m in RE_CITE.finditer(t):
        if m.start() != pos:
            return None
        pos = m.end()
        number_, level, branch, frm, to, sep = m.groups()
        if number_:
            i = "조항호".index(level)
            at[i] = number_ + (f"_{branch}" if branch else "")
            at[i + 1:] = [None] * (2 - i)
        elif frm:
            ranged = tuple(at)
        elif sep and not close():
            return None
    return out if pos == len(t) and close() else None


def numbered(text: str) -> str:
    """A citation with its 제 written as usual: "법19조의4" and "법 제 19조의4" are "법 제19조의4"."""
    text = re.sub(r"(?<![가-힣])([법영]) ?(?=\d+조)", r"\1 제", text)
    return re.sub(r"제 (?=\d+[조항호])", "제", text)


def act_basis(literal: str) -> list | None:
    """The provisions of the Act a 근거 법조문 cell cites (the decree's "영 …" aside); None if not fully read."""
    out = []
    for part in re.split(r"(?=(?<![가-힣])[법영] ?제)", numbered(" ".join(literal.split()))):
        part = part.strip(" ,ㆍ및")
        if not part or part.startswith("영"):
            continue
        got = cited(part.removeprefix("법").strip())
        if got is None:
            return None
        out += got
    return out or None


def _under(a: tuple, b: tuple) -> bool | None:
    """Is the provision `a` within `b`? None: `b` is within `a`, or one of them leaves the paragraph out."""
    for x, y in zip(a, b):
        if x != y:
            if y is None:
                return True
            return None if x is None else False
    return True


def key_of(text: str) -> str:
    return sq(text).rstrip(".,")


def id_of(key: str) -> str:
    return "c" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:8]


# what an authority weighs when it uses its discretion, listed as it likes: the motive, content and degree of the
# violation and more, up to "등을 고려하여" with no condition among it
RE_DISCRETION = re.compile(r"(?P<what>.*?위반 ?행위(?:자)?의 (?:[가-힣]+(?: 및 | ?[ㆍ,⋅·] ?))*(?:동기|내용|정도)"
                           r"(?:[ㆍ,⋅·]| 및 |와 |과 ).*?(?:등|사유))(?:을|를)? ?(?:모두 |종합적으로 )?고려(?:하여|해서)")
RE_SHARE_SUMMED = re.compile(r"나머지[^.]{0,30}?(?:\d+분의 ?\d+|%|퍼센트)(?:을|를)? ?합산")
RE_ON_LEVYING = re.compile(r"^(?:과징금|과태료)[을를] 부과하는 경우에는 ")
# a disposition condition that names suspensions only ("그 처분이 업무정지인 경우에는"): the looked-up cell decides it
# "처분이 골재채취중지인 경우": true where the looked-up cell states that very word, whatever kind of sanction it is
RE_OWN_KIND = re.compile(r"(?:이 경우 )?(?:그 )?(?:행정)?처분(?: ?기준)?이 (?P<kind>[가-힣]+(?: [가-힣]+)?)(?:의|인) ?"
                         r"(?:경우|때)(?:에는|에)?")
RE_SUSPENDING = re.compile(r"(?:(?:이 경우 )?(?:그 )?(?:행정)?처분(?: ?기준)?이 )?(?P<kinds>[가-힣]*? ?정지"
                           r"(?:(?: ?[ㆍ,] ?| 또는 )[가-힣]*?정지)*)(?:의|인) ?(?:경우|때)(?:에는|에)?")
# "영업정지처분의 경우에는", "등록취소의 경우": an item under a lead sentence, one per kind of sanction
_KIND = r"[가-힣]*?(?:정지|취소|말소|폐쇄)(?:처분)?"
RE_KIND_ITEM = re.compile(rf"(?P<kinds>{_KIND}(?:(?: ?[ㆍ,] ?| 및 | 또는 )(?:[가-힣]+ )?{_KIND})*)(?:의|인) ?(?:경우|때)(?:에는|에)?")
RE_ITEMS_LEAD = re.compile(r"다음(?: 각 목)?의 (?:기준|구분)에 따")
# "…경미하거나 … 특별한 사유가 있다고 인정되는 경우에는 그 처분기준을 다음의 구분에 따라 감경할 수 있다"
RE_GROUND_LEAD = re.compile(r"(?:경미|특별한 사유|고의성이 없)[^.]*?인정(?:되|될)[^.]*?다음의 (?:기준|구분)에 따라 "
                            r"(?:그 처분을 )?(?:감경|경감|낮출)[^.]{0,6}수 있다")
# the lead of the items of several violations, and the one that speaks only of standards that differ
RE_SEVERAL_LEAD = re.compile(r"둘 이상.{0,80}?(?:경우|때)(?:에는|에)? ?다음(?: 각 목)?의 (?:기준|구분)에 따(?:라|른)")
RE_DIFFER_LEAD = re.compile(r"처분 ?기준이 (?:서로 )?다른 (?:경우|때)")
# a heading of the table that says under which item of the Act its rows come
RE_HEADING_ITEM = re.compile(r"(?P<at>법 제\d+조(?:의\d+)?(?:제\d+항)?제\d+호(?:의\d+)?)에 해당하는 경우")
# a column that names the provision of each row under another header than 근거
_CITING = re.compile(r"근거|법 ?조문|관련 ?(?:법령|법 ?조[항문]|조[항문])|해 ?당 ?(?:법 ?)?조 ?[항문]")


def _cites(record: dict, got: dict) -> list | None:
    """The provisions under which the looked-up rows come, for a condition that only names provisions: their basis
    cells, else the headings of their rows."""
    named = statute.basis_of(record, got["matched"], _CITING)
    if named:
        return named
    out = []
    for labels in got["labels"]:
        found = [m["at"] for x in labels if (m := RE_HEADING_ITEM.search(str(x)))]
        if not found:
            return None
        out.append(found[-1])
    return out or None


def bare(word: str) -> str:
    """A cancellation without its particle: "허가 또는 승인의 취소" and "허가 또는 승인 취소" are one."""
    return re.sub(r"의(?=(?:취소|말소|폐쇄)$)", "", sq(word))


RE_OBJECT_NAMED = re.compile(r"^(?:해당(?:명칭의)?(?:비료|제품|품목|사료|농약)의?|시설의)")


def covers(general: str, word: str) -> bool:
    """Is the suspension `word` of the kind `general`? "영업전부정지" and "영업일부정지" are both 영업정지; a general word
    is not of a qualified kind."""
    return word == general or re.sub(r"전부|일부", "", word) == general and not re.search("전부|일부", general)


def one_sanction(named: str, word: str) -> bool:
    """Do two words for a suspension name one sanction, where the table knows no other? One is the other with a
    qualifier before it ("인증업무일부정지" and "업무일부정지"), or both say that the business stops."""
    short, long = sorted((named, word), key=len)
    return len(short) > 2 and long.endswith(short) or {named, word} == {"영업정지", "사업정지"}


def weighed(text: str) -> bool:
    if (d := RE_DISCRETION.fullmatch(RE_ON_LEVYING.sub("", text))) and not re.search("경우|때|인정|로서|아니|않", d["what"]):
        return True
    m = RE_WEIGHED.fullmatch(text)
    return bool(m) and not _WEIGHED_WORDS.sub("", m["what"]) and bool(RE_WEIGHED_REST.fullmatch(m["rest"]))


def _opened_again(record: dict | None) -> dict | None:
    """A raise of "처분기준" in a case opened again after the standards that differ ("…위반행위가 둘 이상인 경우로서 그에
    해당하는 각각의 처분기준이 업무정지인 경우에는 처분기준의 2분의 1까지 가중") raises the heaviest standard of it."""
    if not record:
        return record
    def read(r: dict) -> dict:
        source = r.get("source", "")
        if r.get("kind") != "aggravation" or r.get("scope") or r["params"].get("object") != "처분기준" \
                or not RE_ANEW_OPENING.search(source):
            return r
        kind = re.search(r"처분 ?기준이 ((?:[가-힣]+ )?[가-힣]*?정지)인", source[source.find("다른 "):])
        if not kind:
            return r
        return {**r, "scope": f"several violations all {kind[1]}",
                "params": {**r["params"], "object": "heaviest standard"}}
    return {**record, "rules": [read(r) for r in record.get("rules", [])]}


class Rules:
    """The annex_rules record of one annex (None: there is none, or no annex_rules run was given)."""

    def __init__(self, record: dict | None, given: bool, facts: dict | None = None,
                 assume: dict | None = None, ceilings: dict | None = None, consumed: set | None = None) -> None:
        self.record, self.given, self.facts = _opened_again(record), given, facts if isinstance(facts, dict) else {}
        self.applied: list[dict] = []
        self.applied_records: list[dict] = []
        self.money = False          # the answer is an amount of money
        self.actions: list = []     # per lookup, the kinds of suspension its cells state
        self.open_caps: list[dict] = []     # ceilings and floors left undecided because they change nothing
        self.calendar_cap: dict | None = None   # a ceiling of months that binds a number of days
        self.row_open: list[dict] = []      # exceptions the looked-up rows state about themselves, not settled
        self.assume = assume or {}          # {key: bool}: the outcome being computed
        self.words = ""                     # the looked-up words, when the answer is a disposition
        self.ceilings = ceilings            # {(ref, kind): annex_ceilings row} of the annex; None: not given
        self.basis: list | None = []        # the legal-basis texts of the looked-up rows; None: one shows none
        self.cites: list | None = []        # the same for conditions that only name provisions (`_cites`)
        self.suspensions: set = set()       # the words for a suspension in the cells of the table
        self.cancellations: set = set()     # the words for a cancellation or closure in them
        self.table_words = ""               # every cell of the table, squeezed
        self.denied = False                 # a rule that names another word for them is taken not to apply
        self.unreduced: tuple | None = None  # the value before any reduction, for a limit on how much they take
        self.daily: Fraction | None = None  # the looked-up amount for one day, where the cell states one
        self.used_ceilings: list[dict] = []
        self.checked_ceilings: list[dict] = []     # maxima of the Act that were read and do not cut the answer
        self.day_cut = ""           # an unread sentence that drops a fraction of a day from an adjusted period
        self.doubts: list[str] = []         # of the ceilings used
        self.month: int | None = None       # days of a month tried; 0: tried and they do not agree
        self.standards: str | None = ""     # the standards combined: "equal", "differ", None (unclear), "" (not)
        self.unsettled: list[dict] = []     # rules on several violations stated only for the other case
        self.ruled_out: list[dict] = []     # rules dropped because a condition of theirs is false
        self.rows: list = []                # the item of every looked-up row (None: not shown)
        self.places: list = []              # (호, 목 path) of every looked-up row (`calc_scope`)
        self.item_rows: list = []           # (호, 목 path, labels) of every looked-up row, for `items_hold`
        self.heads: list = []               # the column headers of every looked-up cell, for `except_of_measure`
        self.weighed: list[str] = []        # what a used rule says the authority weighs: no condition
        self.texts: list = []               # the text of the annex, for quoted constants
        self.lines: list = []               # its lines and cells, to show where a quoted number stands
        self.paragraphs: list = []          # the paragraphs of its annex_text record, not squeezed
        self.consumed = set() if consumed is None else consumed    # the stated facts some rule read
        self.taken: set = set()             # unread sentences that were applied all the same
        self.part_quotes: set = set()       # the amounts a computation quotes from the annex
        self.table_record: dict = {}        # the annex_tables record
        self.looked_labels: list = []       # the row labels of the looked-up rows
        self.kinds: list = []               # the kinds of the standards being combined
        self.table_basis: list = []         # every legal-basis cell of the annex
        self.open_below = False             # a mandatory aggravation: the lower bound is not a possible value
        self.found_grounds: list[dict] = []
        self.annex = ""                     # the annex id, for a note that names it
        self.sum_said = ""                  # the separate standards together, as said in a doubt

    def row_exceptions(self, notes: list) -> None:
        """Settles what the looked-up rows leave out or are limited to: by a `holds` / `not_holds` word, by the legal
        basis of the row, else it is kept open. A case the row leaves out refuses."""
        for note in notes:
            for c in calc_except.clauses(note):
                key = key_of(c["shown"])
                got = self._row_fact(key)
                if got is None and c["shown"] != c["condition"]:
                    got = self._row_fact(key_of(c["condition"]))
                if got is None and c["applies"]:            # "신선한 것으로 한정한다", said or denied as written
                    got = self._row_fact(key_of(re.sub(r"^[(\[［（]|[)\]］）.]+$", "", c["clause"].strip())))
                if got is None:
                    got = self._cited(c["condition"])
                if got is None and (m := RE_SUSPENDING.fullmatch(c["condition"])):
                    got = self._suspends(m["kinds"])
                item = {"id": id_of(key), "condition": c["shown"], "source": note, "holds": c["applies"]}
                if got is None:
                    if item not in self.row_open:
                        self.row_open.append(item)
                elif got != c["applies"]:
                    raise Refuse(f"the row does not cover this case: \"{c['clause']}\"")

    def _row_fact(self, key: str) -> bool | None:
        """`said` for the exception of a row: the whole phrase, its id, or six letters or more of it."""
        def names(w) -> bool:
            flat = key_of(str(w))
            return str(w) == id_of(key) or flat == key or len(flat) >= 6 and flat in key
        yes, no = ([w for w in self.facts.get(k, []) if names(w)] for k in ("holds", "not_holds"))
        self.consumed.update(yes + no)
        return None if bool(yes) == bool(no) else bool(yes)

    def cell_conditions(self, conditions: list, q: dict) -> None:
        """A value its cell states only under a condition ("(4년분부터 9년분까지)") is never given bare: the query
        says whether the condition holds, or gives the number it is a bracket of, or the answer is conditional on it."""
        for said in conditions:
            key = key_of(said)
            got = self._row_fact(key)
            if got is None and (rng := values.sentence_range(said)) and rng["unit"] in (nums := _summed(q).get("num") or {}):
                got = inside(rng, number(nums[rng["unit"]]))
            if got is False:
                raise Refuse(f"the cell states its value only for \"{said}\", and that is not the case")
            if got is None and not any(x["holds"] and (key_of(x["condition"]) in key or key in key_of(x["condition"]))
                                       for x in self.row_open):
                self.row_open.append({"id": id_of(key), "condition": said,
                                      "source": f"the cell states its value for \"{said}\"", "holds": True})

    def one_of_each(self, name: str, got: dict, q: dict, compute) -> None:
        """An amount per unit, where the case states how many of the unit there are and nothing multiplies by it, is
        not the total: refused."""
        same = {"kg": "㎏", "제곱미터": "㎡"}
        nums = {same.get(k, k): x for k, x in (_summed(q).get("num") or {}).items()}
        for v in got["matched"]:
            per = str(v.get("per") or "") if v.get("type") == "money" else ""
            words = re.sub(r"^.*\d\s*", "", per).rstrip("당").split()
            if not words or (word := same.get(words[-1], words[-1])) not in nums:
                continue
            lead = re.match(r"\s*(\d+)", per)
            if number(nums[word]) != number(lead[1] if lead else 1) and not _multiplied(compute, name):
                raise Refuse(f"the amount is per {per} and the case states {nums[word]} of them: the total is asked "
                             "with a computation that multiplies the two")

    def among(self, words: str) -> bool | None:
        """Is every looked-up row among the items `words` names (True), none of them (False), or unclear (None)?"""
        words = re.sub(r"\s*(?:의)?\s*위반 ?행위(?:(?:는|은)? ?제외(?:한다)?)?\.?$", "", words)      # "제2호파목의 위반행위는 제외한다"
        named = item_paths(re.sub(r"\s*(?:에 ?해당(?:하는|되는))?\s*(?:의)?\s*(?:경우|때)(?:에는|에)?(?:는 제외한다\.?)?$", "", words))
        if named is None or not self.rows:
            return None
        got = set()
        for row in self.rows:
            if row is None:
                return None
            if any(row[:len(x)] == x for x in named):
                got.add(True)
            elif any(x[:len(row)] == row for x in named):
                return None                 # the rule names a part of the row
            else:
                got.add(False)
        return got.pop() if len(got) == 1 else None

    def items_hold(self, r: dict) -> tuple | None:
        """(holds: True / False / None, words, "only" | "except") of a record that lists its items (`items.list`),
        over the looked-up rows; None where the record lists none."""
        items = r.get("items") or {}
        key = next((k for k in ("only", "except") if items.get(k)), None)
        if not key or not items.get("list"):
            return None
        entries = [e for e in items["list"] if e.get("names", "row") != "paragraph"]
        if not entries:                              # it names paragraphs of the annex: no row is limited
            return True, items[key], key
        rows = self.item_rows or [(None, row, []) for row in self.rows]
        got = set()
        for ho, path, labels in rows:
            listed = set()
            for entry in entries:
                held = _listed(entry, ho, path, labels)
                listed.add(None if held and entry.get("names") == "unsure" else held)
            got.add(True if True in listed else None if None in listed else False)
        among = got.pop() if len(got) == 1 else None
        return (None if among is None else among == (key == "only")), items[key], key

    def _items_left_open(self, r: dict) -> str | None:
        """The words of the items a record holds for, where the query left that open and it was taken as not met."""
        if not (held := self.items_hold(r)) or held[0] is not None:
            return None
        words = f"the row asked is {'one' if held[2] == 'only' else 'none'} of {held[1]}"
        return words if self.assume.get(key_of(words)) is False else None

    def carried(self, r: dict) -> list[dict]:
        """A "이 경우" sentence continues the reduction sentence of its item: that one's conditions hold for it too."""
        source = r.get("source", "")
        if r["kind"] not in ("reduction", "replacement") or not source.startswith("이 경우"):
            return []
        return [c for x in (self.record or {}).get("rules", [])
                if x["kind"] == "reduction" and x.get("path") == r.get("path") and x.get("where") == r.get("where")
                and x.get("source") != source and not x.get("source", "").startswith("이 경우")
                for c in x.get("conditions") or [] if c.get("of") == "inline" and c.get("text")]

    def looked_up(self, ref: str, unit: str) -> tuple:
        """(maximum in `unit` or None, the annex_ceilings row, its candidate, why there is none)."""
        if self.ceilings is None:
            return None, None, None, ""
        period = unit in ("개월", "일")
        if not period and unit != "원":
            return None, None, None, f"no ceiling is compared with a value in {unit}"
        rows = [r for (x, kind), r in self.ceilings.items()
                if x == ref and kind != statute.SANCTION and (kind == statute.PERIOD) == period]
        if len(rows) != 1:
            return None, None, None, "no ceiling row of this kind" if not rows else "maxima of two kinds of penalty"
        row = rows[0]
        if row["status"] == "refused":
            return None, row, None, row["reason"]
        for (x, kind), other in self.ceilings.items():
            if x != ref and kind != statute.SANCTION and (kind == statute.PERIOD) == period \
                    and other["status"] != "refused" \
                    and statute.maxima_of(other) != statute.maxima_of(row):
                return None, row, None, f"the annex also names {x}, with other maxima; which one binds the row is not read"
        if row["status"] == "per_provision":
            uids: list[str] = []
            for text in self.basis or []:
                got = row.get("basis", {}).get(statute.text_key(text))
                if not got:
                    uids = []
                    break
                uids += got
            found = statute.choose(row, uids) if self.basis else None
            if found is None:
                listed = ", ".join(f"{c['provision']} {_stated(c)}" for c in row["candidates"][:8])
                return None, row, None, f"several maxima and the row's legal basis does not pick one: {listed}"
        else:
            found = row["candidates"][0]
        if found.get("formula"):
            return None, row, found, f"the maximum is relative ({_stated(found)}), not an amount"
        if not period:
            return Fraction(found["value"]), row, found, ""
        got = _amount(found["value"] + found["unit"], unit, self)
        return got, row, found, "" if got is not None else f"a period in {found['unit']} is not one in {unit}"

    def note_ceiling(self, ref: str, unit: str, given: Fraction | None, got: tuple) -> None:
        looked, row, found, _ = got
        top = given if given is not None else looked
        entry = {"ref": ref, "value": show(top), "unit": unit, "source": "facts" if given is not None else "looked_up",
                 "looked_up": None if looked is None else show(looked),
                 "differs": given is not None and looked is not None and given != looked,
                 "uid": found["uid"] if found else None, "sentence": found["sentence"] if found else None}
        if entry not in self.used_ceilings:
            self.used_ceilings.append(entry)
        if given is None:
            self.doubts += [d for d in row["doubts"] if d not in self.doubts]

    def unread(self) -> list[str]:
        return [s["text"] for s in (self.record or {}).get("segments", [])
                if s["status"] in ("partial", "none") and " ".join(s["text"].split()) not in self.taken]

    def lost(self, named: str | None = None) -> list[str]:
        """"sentence: what no record holds of it" for the segments quoted in `named`, else for those applied although
        partly read."""
        out = []
        for s in (self.record or {}).get("segments", []):
            if not s.get("missing"):
                continue
            starts = [sq(t)[:40] for t in (s.get("text"), s.get("unparsed")) if t]
            if named is None and " ".join(s["text"].split()) not in self.taken or \
                    named is not None and not any(t in sq(named) for t in starts):
                continue
            got = "no record holds " + ", ".join(f"{kind} \"{words}\"" for kind, words in s["missing"])
            out += [got] if got not in out else []
        return out

    def excluded_by_query(self, text: str) -> bool:
        """Is the sentence only about an adjustment the query says there is none of?"""
        said = {"reduce": re.search(r"감경|경감|줄[이여일]", text), "aggravate": re.search(r"가중(?!평균)|늘[리려릴]", text)}
        if re.search(r"합산|더하여|둘 ?이상의 ?(?:위반|처분)", text):
            return False
        named = [flag for flag, found in said.items() if found]
        return bool(named) and all(self.facts.get(flag) is False for flag in named)

    def left_unread(self, text: str) -> None:
        note = f"a sentence not read in full is left out, the case stating no such ground: \"{text[:160]}\""
        if note not in self.doubts:
            self.doubts.append(note)

    def denied_sentence(self, text: str) -> bool:
        """Does the query deny the condition that heads a sentence not read in full? Every record read from the
        sentence has to state it, and the sentence has to begin with it, so that nothing of it stands without it."""
        def dotted(s: str) -> str:
            return key_of(s).replace("·", "ㆍ")         # one sentence writes the middle dot both ways
        flat = dotted(text)
        found = [r for r in (self.record or {}).get("rules", []) if dotted(r.get("source", "")) == flat]
        heads = [{c["text"] for c in r.get("conditions") or [] if c.get("text") and flat.startswith(dotted(c["text"]))}
                 for r in found]
        both = set.intersection(*heads) if heads else set()
        return any(self.said(c) is False for c in sorted(both))

    def set_aside_cap(self, text: str) -> bool:
        """Is the sentence a ceiling record whose reference was set aside (the only provision it names is the one it
        overrides)? It limits nothing; the sentence is quoted."""
        if not any(r["kind"] == "cap" and r.get("sets_aside") and RE_ASIDE_ONLY.search(str(r.get("unparsed") or ""))
                   and " ".join(r.get("source", "").split()) == " ".join(text.split())
                   for r in (self.record or {}).get("rules", [])):
            return False
        note = f"a sentence that states no ceiling of its own limits nothing here: \"{text}\""
        if note not in self.doubts:
            self.doubts.append(note)
        return True

    def check_read(self, kind: str) -> None:
        for text in self.unread():
            if re.search(TOPICS[kind], text):
                if kind == "cap" and self.set_aside_cap(text):
                    continue
                if self.denied_sentence(text):
                    note = f"a sentence not read in full is left out, the case denying its condition: \"{text[:160]}\""
                    if note not in self.doubts:
                        self.doubts.append(note)
                    continue
                if kind in ADJUSTING and self.excluded_by_query(text):
                    self.left_unread(text)
                    continue
                if kind in ADJUSTING and any(
                        " ".join(x["text"].split()) == " ".join(text.split())
                        and self._read_by_items(list(x.get("path") or []), text, "")
                        for x in (self.record or {}).get("segments", [])):
                    continue
                # a rule that drops a fraction of a day only when a period is reduced or raised is no rule of how
                # much; the period then has to be whole (`_whole_days`)
                if kind in ("reduction", "aggravation") and RE_DAY_CUT.search(text) \
                        and not re.search(TOPICS[kind], RE_OCCASION.sub("", text)):
                    self.day_cut = text
                    continue
                if kind in ADJUSTING and self._held_for(kind, text):
                    continue
                raise Refuse(f"the {kind} rule is only partly read: \"{text[:120]}\"")

    def _held_for(self, kind: str, text: str) -> bool:
        """"가중하거나 감경(… 제외한다)할 수 있다" read as a reduction and not as a raise: what the sentence lacks is of
        the raise only, a record holds the reduction whole, and no limit or further case in the sentence reaches it."""
        if kind != "reduction":
            return False
        flat = " ".join(text.split())
        got = [s for s in (self.record or {}).get("segments", []) if " ".join(s["text"].split()) == flat]
        rest = re.sub(r"가중\([^()]*\)", "가중", flat.removeprefix("이 경우 "))     # a bracket of the raise alone
        return bool(got) and all({k for k, _ in s.get("missing") or []} == {"aggravation"} for s in got) \
            and "가중하거나 감경" in re.sub(r"가중하거나 ?", "가중하거나 ", rest) and not RE_REACHES_BOTH.search(rest) \
            and any(not r.get("unparsed") and " ".join(r.get("source", "").split()) == flat for r in self.of(kind))

    def of(self, kind: str) -> list[dict]:
        return [self._windowed(self._of_measure(r)) for r in (self.record or {}).get("rules", []) if r["kind"] == kind]

    def _windowed(self, r: dict) -> dict:
        """A window read from the sentence of a repeat that brings another measure: the case is the replacement's, and
        the years are counted whether or not it holds."""
        if r["kind"] != "repeat_window" or not r.get("conditions") or not any(
                x["kind"] == "replacement" and x.get("source") == r.get("source")
                for x in (self.record or {}).get("rules", [])):
            return r
        return {**r, "conditions": []}

    def _of_measure(self, r: dict) -> dict:
        """"지급제한 기준(제2호가목은 제외한다) 또는 등록제한 기준의 2분의 1 범위에서": the named items are excepted from one
        measure only (`except_of_measure`). Asked about that measure the record excepts them; asked about the other it
        excepts none. The columns of the looked-up cells show which is asked."""
        e = r.get("except_of_measure")
        if not e or not e.get("list") or r["kind"] not in ADJUSTING or not self.heads:
            return r
        named = [bool(h) and all(e["measure"] in w for w in h) for h in self.heads]
        other = [bool(h) and not any(e["measure"] in w for w in h) for h in self.heads]
        if not (all(named) or all(other)):
            return {**r, "unparsed": f"the exception holds for the {e['measure']} measure only, and the looked-up cells "
                                     "do not show which measure is asked"}
        return {**r, "items": {"except": e.get("items") or e["words"], "list": e["list"]}} if all(named) else r

    def use(self, r: dict) -> None:
        got = {"kind": r["kind"], "origin": r.get("origin", "pattern"), "source": r.get("source", "")}
        if got not in self.applied:
            self.applied.append(got)
            self.applied_records.append(r)
        for words in (r.get("params") or {}).get("weighed") or []:
            note = f"the authority weighs this in applying the {r['kind']}; it is no condition: \"{words}\""
            if note not in self.weighed:
                self.weighed.append(note)

    def _disposition(self, kind: str) -> bool | None:
        if not self.facts.get("combine") or self.money:
            return False
        said = self.facts.get("disposition")
        if said:
            self.consumed.add("disposition")
            return kind in ([said] if isinstance(said, str) else said)
        if len(self.actions) > 1 and all(len(a) == 1 and a[0] for a in self.actions):     # what the cells say
            # "해당 명칭의 비료 영업정지": the words before the kind name what is stopped, not another kind
            # "업무정지 또는 영업정지": each standard is one of the kinds joined
            kinds = [sq(k) for k in RE_KINDS_JOINED.split(kind)]
            if not all(re.search(r"(?:정지|제한|중단|중지|금지)$", k) for k in kinds):
                kinds = [sq(kind)]
            return all(any(covers(k, RE_OBJECT_NAMED.sub("", a[0])) for k in kinds) for a in self.actions)
        return None

    def _other_word(self, kind: str) -> str | None:
        """The one word of the table for its suspensions, where a rule about several violations names another that no
        cell of the table has: read by its word the rule could apply to nothing in the annex, so both readings are
        given."""
        if not kind.endswith("정지") or len(self.suspensions) != 1 or kind in self.table_words:
            return None
        word = next(iter(self.suspensions))
        return word if self.actions and all(a == [word] for a in self.actions) else None

    def _texts(self) -> tuple[set, set]:
        """(keys of every condition and exception of the annex, keys of the sentences that set something aside)."""
        every = (self.record or {}).get("rules", [])
        clauses = {key_of(c["text"]) for r in every for k in ("conditions", "unless") for c in r.get(k) or []
                   if c.get("text") and c.get("of") != "deleted"}
        return clauses, {key_of(r.get("source", "")) for r in every if r.get("sets_aside")}

    def _named(self, name: str, key: str) -> bool:
        """Does a word of `holds` / `not_holds` name the condition with this key?"""
        flat = key_of(name)
        if len(flat) < 2:
            return False
        if flat == key or name == id_of(key):
            return True
        clauses, asides = self._texts()
        if flat in clauses or flat in asides or flat not in key:
            return False
        fits = {k for k in clauses if flat in k}
        fits |= {k for k in asides if flat in k and not any(x in k for x in fits)}
        if len(fits) > 1 and bool(self.facts.get("reduce")) != bool(self.facts.get("aggravate")):
            # a ground of a reduction and one of a raise: the adjustment the query states says which is meant
            def grounds(*kinds):
                return {key_of(c["text"]) for r in (self.record or {}).get("rules", []) if r["kind"] in kinds
                        for c in r.get("conditions") or [] if c.get("text")}
            down, up = grounds("reduction", "replacement"), grounds("aggravation")
            mine, other = (down, up) if self.facts.get("reduce") else (up, down)
            if len(fits & mine) == 1 and fits - mine <= other - mine:
                return fits & mine == {key}
        if len(fits) > 1:
            listed = " / ".join(f"{id_of(k)} \"{k[:60]}\"" for k in sorted(fits))
            raise Refuse(f"\"{name}\" fits {len(fits)} conditions of the annex ({listed}); give the whole phrase "
                         "or the id")
        return True

    def said(self, text: str) -> bool | None:
        """What the query (or the outcome being computed) says about a condition."""
        key = key_of(text)
        yes, no = ([w for w in self.facts.get(k, []) if self._named(w, key)] for k in ("holds", "not_holds"))
        self.consumed.update(yes + no)
        return None if bool(yes) == bool(no) else bool(yes)

    def rows_barred(self, ground: str) -> tuple:
        """(does the listed ground leave the looked-up rows out: True / False / None where unclear, the words that
        do)."""
        verdict, by = False, ""
        for m in RE_BRACKET.finditer(ground):
            text = m[1] or m[2]
            if not RE_ROW_REFERENCE.search(text) or RE_OF_AN_ACT.search(text):
                continue
            if (more := RE_ROWS_AND_MORE.match(text)) and self.among(more[1]) is False:
                continue
            for pattern, kept in ((RE_ROWS_LEFT_OUT, False), (RE_ROWS_KEPT, True)):
                if not (end := pattern.search(text)):
                    continue
                got = self.among(text[:end.start()].strip())
                if got is not None and got != kept:
                    return True, m[0]
                if got is None:
                    verdict, by = None, m[0]
        return verdict, by

    def _names_ground(self, ground: str, flag: str) -> bool:
        """Does the query name this listed ground: as `ground`, as the value of `reduce` / `aggravate`, or in
        `holds`?"""
        flat = sq(ground)
        for word in (self.facts.get("ground"), self.facts.get(flag)):
            if isinstance(word, str) and word != UNKNOWN and len(w := sq(word)) >= 4 \
                    and (w in flat or flat in w or word == id_of(key_of(ground))):
                return True
        return self.said(" ".join(ground.split()).rstrip(" .,")) is True

    def _grounds_of(self, flag: str) -> list:
        """The listed grounds of every record of one measure."""
        return [c["text"] for r in (self.record or {}).get("rules", []) if GROUND_MEASURE.get(r["kind"]) == flag
                for c in r.get("conditions") or [] if c.get("of") == "listed" and c.get("text")]

    def listed_hold(self, r: dict, grounds: list, open_: list) -> bool:
        """Any one of the listed grounds suffices; False where none can, so the record is not about the case. A ground
        that leaves the row out supports nothing. Where the query names grounds of the measure, only those count."""
        flag = GROUND_MEASURE.get(r["kind"])
        stated = bool(flag and self.facts.get(flag))
        barred = [(c, about, *self.rows_barred(c["text"])) for c, about in grounds]
        named = [x for x in barred if stated and self._names_ground(x[0]["text"], flag)]
        if stated and not named:
            # named in another list: where none of those survives, the measure does not apply at all
            elsewhere = [g for g in self._grounds_of(flag) if self._names_ground(g, flag)]
            if elsewhere and all(self.rows_barred(g)[0] is True or self.said(" ".join(g.split()).rstrip(" .,")) is False
                                 for g in elsewhere):
                self._note_grounds(f"the {r['kind']} listed under \"{r.get('source', '')[:120]}\" is not applied: every "
                                   "ground the query names is barred for the row or denied")
                return False
            word = self.facts.get("ground")
            if word and not elsewhere and any(out is not False or self.judge(c["text"], about, True) is False
                            for c, about, out, _ in barred):
                raise Refuse(f"the ground \"{word}\" is not matched to a listed ground, and some of them are barred "
                             "for the row or denied: give the ground in the words of the annex")
        got, why = [], []
        for c, about, out, by in named or barred:
            held = False if out else self.judge(c["text"], about, True)
            if out:
                self.said(" ".join(c["text"].split()).rstrip(" .,"))     # read, though it cannot support
                why.append(f"\"{c['text']}\" is barred for the row by its words \"{by}\"")
            elif held is False:
                why.append(f"\"{c['text']}\" is denied by the query")
            elif out is None:
                held = None
            got.append((c["text"], held))
        if named and any(x[2] for x in named):
            self._note_grounds("a ground the query names does not count: " + "; ".join(why))
        if any(held is True for _, held in got):
            return True
        left = [text for text, held in got if held is None]
        words = left[0] if len(left) == 1 else "one of these holds: " + " / ".join(left)
        held = None
        if len(left) > 1:
            held = self.said(words)
            if held is None:
                held = self.assume.get(key_of(words))
        if not left or held is False:
            if stated and why:
                self._note_grounds(f"the {r['kind']} is not applied: " + "; ".join(why))
            return False
        if held is None:
            open_.append((key_of(words), words, r.get("source", "")))
        return True

    def _note_grounds(self, note: str) -> None:
        if note not in self.doubts:
            self.doubts.append(note)

    def judge(self, cond: str, r: dict, listed: bool = False, exception: bool = False) -> bool | None:
        """Is the condition true in the case? None: it is open."""
        f, text = self.facts, " ".join(cond.split()).rstrip(" .,")
        got = self.said(text)
        if got is None:
            got = self._restated(text, r, listed, exception)
        return self.assume.get(key_of(text)) if got is None else got

    def _restated(self, text: str, r: dict, listed: bool, exception: bool) -> bool | None:
        f = self.facts
        flag = None if exception else {"reduction": "reduce", "replacement": "reduce",
                                       "aggravation": "aggravate"}.get(r["kind"])
        if flag and f.get(flag) and (listed or RE_ANNOUNCED.fullmatch(text) or RE_GROUNDS.fullmatch(text)
                                     or weighed(text) or RE_ONLY_WEIGHING.fullmatch(text)):
            return True                                    # the query says a ground of this rule holds
        if m := RE_STANDARD_IS.fullmatch(text):
            return self._suspends(m["kinds"])
        if (m := RE_IS_DISPOSITION.fullmatch(text)) and self._cancels(sq(m["from"])):
            return True
        # an exception for "지정취소의 경우" of a row whose every sanction is a suspension: the row is not in it
        if exception and m and self.actions and all(a and all("정지" in x and not re.search("취소|말소|폐쇄", x) for x in a)
                                      for a in self.actions):
            return False
        if r["kind"] == "replacement" and self.words and (m := RE_IS_DISPOSITION.fullmatch(text)):
            word, named = sq(self.words), sq(m["from"])
            if word.endswith(named):
                return True
            return None if named.endswith(word) else False     # "영업등록 취소" for a cell "등록취소": open
        if (m := RE_SUSPENDING.fullmatch(text)) and (got := self._suspends(m["kinds"])) is not None:
            return got
        if (m := RE_OWN_KIND.fullmatch(text)) and self.actions \
                and all(len(a) == 1 and sq(a[0]) == sq(m["kind"]) for a in self.actions):
            return True
        if (m := RE_KIND_ITEM.fullmatch(text)) and self._under_lead(r, RE_ITEMS_LEAD) \
                and (got := self._of_kind(m["kinds"])) is not None:
            return got
        if RE_NOTWITHSTANDING.fullmatch(text) and not exception:
            return True
        if (got := self._cited(text)) is not None:
            return got
        if RE_SEVERAL.fullmatch(text):
            return bool(f.get("combine"))
        # the case of the standards that differ (or are equal): `state` has held the rule against the looked-up values
        if RE_STANDARDS_CASE.fullmatch(text) and r["params"].get("standards") and f.get("combine"):
            return True
        if r["kind"] == "cap" and (m := RE_OVER_ITSELF.fullmatch(text)) and sq(m["n"]) == sq(str(r["params"].get("value"))):
            return True                 # "500만원을 초과하면 500만원": a ceiling changes nothing where it is not exceeded
        if m := RE_ALL_OF.fullmatch(text):
            return self._disposition(sq(m[1]))
        if m := RE_TWO_ON.fullmatch(text):
            # all of two: true; with three or more of which only some are of the kind, the words do not say
            got = self._disposition(sq(m["kind"]))
            return None if got is False and f.get("combine") and len(self.actions) > 2 else got
        if (m := RE_ALL_KINDS.fullmatch(text)) and f.get("combine"):
            named = [sq(x) for x in re.split(r" 또는 |[ㆍ,]", m["kinds"])]
            if self.actions and all(len(a) == 1 and a[0] for a in self.actions):
                return all(any(covers(n, RE_OBJECT_NAMED.sub("", a[0])) for n in named) for a in self.actions)
            return None
        if RE_RAISING.fullmatch(text):
            return bool(f.get("aggravate") or f.get("combine"))
        if RE_ARREARS.fullmatch(text) and "arrears" in f:
            return bool(f["arrears"])
        if RE_SAME.fullmatch(text) and "offence" in f:
            return True
        if RE_FRACTIONAL.fullmatch(text) and f.get("round"):
            return True
        return None

    def _of_kind(self, kinds: str) -> bool | None:
        """Is the looked-up sanction of one of the kinds an item is for? True where every cell states one of them by its
        word, False where every cell states a sanction of another family (a suspension, a cancellation), else None."""
        named = [sq(x).removesuffix("처분") for x in re.split(r"[ㆍ,]| 및 | 또는 ", kinds)]
        words = [sq(a[0]) for a in self.actions if len(a) == 1 and a[0]]
        if not words or len(words) != len(self.actions):
            return None

        def family(word: str) -> str:
            return "정지" if word.endswith("정지") else "취소" if re.search(r"(?:취소|말소|폐쇄)$", word) else ""
        if all(w in named for w in words):
            return True
        if all(family(w) and family(w) not in {family(n) for n in named} for w in words):
            return False
        return None

    def _lead(self, r: dict) -> str:
        """The condition of the lead sentence over the item of a record: "differ" (several violations whose standards
        differ), "several", or "" where there is no such lead."""
        said = self._under_lead(r, RE_SEVERAL_LEAD)
        return "" if not said else "differ" if RE_DIFFER_LEAD.search(said) else "several"

    def _under_lead(self, r: dict, pattern: re.Pattern) -> str:
        """The sentence of the pattern over the item of a record, "" where there is none."""
        path = list(r.get("path") or [])
        for seg in (self.record or {}).get("segments", []):
            at = list(seg.get("path") or [])
            if at and len(at) < len(path) and path[:len(at)] == at and pattern.search(seg.get("text", "")):
                return seg["text"]
        return ""

    def _read_by_items(self, path: list, text: str, scope: str) -> bool:
        """A lead sentence of a reduction on a ground the query asserts, whose items, one per kind of sanction, are all
        read: what it says is what they say. A lead that names other items of the table than all of them is not."""
        if self.facts.get("reduce") is not True or not path or not RE_GROUND_LEAD.search(text) \
                or re.sub(r"\s|제2호의|개별기준", "", scope or "") or re.search(r"제외|[가-하]목", text):
            return False
        under = [x for x in (self.record or {}).get("rules", [])
                 if len(x.get("path") or []) > len(path) and x["path"][:len(path)] == path]
        items = [s for s in (self.record or {}).get("segments", [])
                 if len(s.get("path") or []) > len(path) and s["path"][:len(path)] == path]
        read = bool(under) and all(s.get("status") == "full" for s in items) and all(
            x["kind"] in ("reduction", "replacement") and not x.get("unparsed")
            and any(RE_KIND_ITEM.fullmatch(" ".join(c.get("text", "").split()).rstrip(" .,"))
                    for c in x.get("conditions") or []) for x in under)
        said = ("this sentence is read by the items under it; that the case is as mild or special as it says is the "
                f"query's statement: \"{text}\"")
        if read and said not in self.doubts:
            self.doubts.append(said)
        return read

    def _cancels(self, named: str) -> bool:
        """Do the looked-up cells state the cancellation a condition names? The condition may word it more fully
        ("영업등록 취소" for a cell "등록취소") where the table knows one cancellation only."""
        words = {a[0] if len(a) == 1 else "" for a in self.actions}
        if len(words) != 1:
            return False
        word, named = bare(words.pop()), bare(named)
        return bool(re.search(r"(?:취소|말소|폐쇄)$", word)) and (
            word.endswith(named) or named.endswith(word) and {bare(x) for x in self.cancellations} == {word})

    def _suspends(self, kinds: str) -> bool | None:
        """Is the looked-up disposition one of these suspensions? True where every cell names one of them, False where
        every cell names a cancellation, closure, warning or order, else None (another word for a suspension may mean
        the same)."""
        named = [sq(x) for x in re.split(r"[ㆍ,]| 또는 ", kinds)]
        if not self.actions or not all(len(a) == 1 and a[0] for a in self.actions):
            return None
        # a table that only ever says "정지", under rules that only ever name one suspension, means that one
        if len(named) == 1 and self.suspensions == {"정지"} and all(a == ["정지"] for a in self.actions):
            spoken = {sq(k) for r in (self.record or {}).get("rules", [])
                      for t in [r.get("source", ""), *(c.get("text", "") for k in ("conditions", "unless")
                                                       for c in r.get(k) or [])]
                      for k in re.findall(r"([가-힣]{2} ?정지)(?:인|의)? ?(?:경우|때)", t)}
            if spoken <= set(named):
                said = f"the \"정지\" of the table is read as the \"{named[0]}\" of the rule"
                if said not in self.doubts:
                    self.doubts.append(said)
                return True
        got = {True if any(a[0].endswith(n) or covers(n, a[0]) for n in named) else
               False if re.search(r"(?:취소|말소|폐쇄|경고|명령)$", a[0]) else None for a in self.actions}
        return got.pop() if len(got) == 1 else None

    def _cited(self, text: str) -> bool | None:
        """A condition that only names provisions, decided by the provisions the looked-up rows cite as their basis:
        True if all of them are among the named, False if none is related, None where this does not settle it."""
        # "제1호 및 제4호, 같은 조 제2항제1호": `cited` carries the article on by itself
        text = re.sub(r"(?<=[ㆍ,] |및 |는 )같은 [조항] (?=제)", "", numbered(text))
        m = RE_CITED.fullmatch(text)
        if not m or m["law"] == "영 " or not self.cites:
            return None
        named = cited(re.sub(r" ?각 ?[목호]|(?:의 규정 중|의) 어느 하나|(?<![가-힣])법 (?=제)", "", m["cites"]).strip())
        rows = [act_basis(x) for x in self.cites]
        if not named or None in rows:
            return None
        if not m["law"]:            # a bare article has to be one the basis column of this annex speaks of
            articles = {c[0] for x in self.table_basis for c in act_basis(x) or []}
            if not all(n[0] in articles for n in named):
                return None
        got = set()
        for c in (c for row in rows for c in row):
            under = [_under(c, n) for n in named]
            got.add(True if True in under else None if None in under else False)
        return got.pop() if len(got) == 1 else None

    def clauses(self, r: dict, key: str) -> list[dict]:
        """The conditions or exceptions of a record. A model may state a clause on only one of the rules it reads
        from a sentence, so a model record without one takes those of the other rules of that sentence."""
        if r.get(key) or r.get("origin") != "model":
            return r.get(key) or []
        return [c for x in (self.record or {}).get("rules", [])
                if x.get("origin") == "model" and x.get("source") == r.get("source") for c in x.get(key) or []]

    def _ruled_out(self, r: dict) -> None:
        got = {"kind": r["kind"], "source": r.get("source", "")}
        if got not in self.ruled_out:
            self.ruled_out.append(got)

    def state(self, r: dict, seen: frozenset = frozenset()) -> list[tuple] | None:
        """None: the record is not about this case. Else its open conditions and exceptions, as (key, words, source)."""
        if r.get("not_this_case"):
            return None
        open_: list[tuple] = []
        source = r.get("source", "")
        if r.get("unparsed") and r["kind"] in ADJUSTING and self.excluded_by_query(source):
            self.left_unread(source)
            return None
        standards = r["params"].get("standards")
        if lead := self._lead(r):                # an item applies only under the condition of its lead sentence
            if not self.facts.get("combine"):
                return None
            standards = standards or ("differ" if lead == "differ" else None)
        # "이 경우 각각의 처분기준이 모두 …" refers back to the sentence before it: the case of the standards that differ
        if not standards and r["kind"] != "heaviest" and source.startswith("이 경우") and RE_DEPENDENT.search(source) \
                and any(x["params"].get("standards") == "differ" for x in self.of("heaviest")):
            standards = "differ"
        if standards and self.standards != "":
            if self.standards is None:
                words = f"the standards combined {'are equal' if standards == 'equal' else 'differ'}"
                got = self.said(words)
                if got is None:
                    got = self.assume.get(key_of(words))
                if got is None:
                    open_.append((key_of(words), words, source))
                elif not got:
                    self._ruled_out(r)
                    return None
            elif standards != self.standards:
                # a clause that names the standards anew speaks of this case too: a raise stands, and a clause not
                # read in full is not passed over with the rest of the sentence
                anew = standards == "differ" and bool(RE_ALIKE_ANEW.search(source) or RE_ANEW_OPENING.search(source))
                applies = anew and (r["kind"] != "heaviest" or bool(r.get("unparsed")))
                m = RE_DEPENDENT.search(source) if standards == "differ" and self.standards == "equal" else None
                if not anew and m and r["kind"] != "heaviest":
                    words = (f"the clause \"{m[0]}\" is a case of its own for several violations and covers equal "
                             "standards too (it does not depend on the \"다른 경우\" before it)")
                    got = self.said(words)
                    if got is None:
                        got = self.assume.get(key_of(words))
                    if got is None:
                        open_.append((key_of(words), words, source))
                    applies = got is not False
                if not applies:
                    self._ruled_out(r)
                    if r not in self.unsettled:
                        self.unsettled.append(r)
                    return None
        at = r.get("applies_to")
        if at is not None:
            every = (self.record or {}).get("rules", [])
            if not 0 <= at < len(every):
                raise Refuse(f"the rule that \"{r.get('source', '')[:120]}\" qualifies is not on record")
            target = every[at]
            need = {"reduction": ("reduce",), "aggravation": ("aggravate",), "heaviest": ("combine",),
                    "sum_of_several": ("combine",)}.get(target["kind"])
            if target["kind"] == "aggravation" and (target["params"].get("object") == "heaviest standard"
                                                    or (target.get("scope") or "").startswith("several")):
                need = ("aggravate", "combine")
            if need and not any(self.facts.get(k) for k in need):
                return None
            if at not in seen and self.state(target, seen | {at}) is None:
                return None
        if r.get("sets_aside"):
            got = self.said(source)
            if got is None:
                got = self.assume.get(key_of(source))
            if got is False:
                self._ruled_out(r)
                return None
            if got is None:
                open_.append((key_of(source), f"the case of the rule that sets aside {r['sets_aside']}", source))
        scope = r.get("scope") or ""
        if r["kind"] in calc_scope.SCOPED_KINDS or r["kind"] == "heavier_replacement":
            home = str((r.get("path") or [""])[0]).rstrip(".")
            # an annex without a table has no rows a scope could leave out
            got = not self.table_record.get("tables") or \
                calc_scope.covers(scope, int(home) if home.isdigit() else None, self.places)
            if got is not True:
                words = calc_scope.words(scope)
                if got is None:
                    got = self.said(words)
                    if got is None:
                        got = self.assume.get(key_of(words))
                    if got is None:
                        open_.append((key_of(words), words, source))
                if got is False:
                    self._ruled_out(r)
                    self.doubts += [d for d in [f"the {r['kind']} rule of \"{scope}\" is not applied: the row is "
                                                "not under it"] if d not in self.doubts]
                    return None
        if scope.startswith("several violations"):
            # "several violations all 업무정지"; "… with the same standard" names no kind (`params.standards` has it)
            every_one = scope.removeprefix("several violations all ") if scope.startswith("several violations all ") else ""
            every_one = every_one.strip() if RE_KINDS_JOINED.search(every_one) else sq(every_one)
            got = self._disposition(every_one) if every_one else bool(self.facts.get("combine"))
            every_one = sq(every_one)
            if got is False and (word := self._other_word(every_one)) and one_sanction(every_one, word):
                got = True
                self.doubts.append(f"the \"{every_one}\" of the rule is read as the \"{word}\" of the table, its "
                                   "only kind of suspension")
                self.doubts = list(dict.fromkeys(self.doubts))
            elif got is False and (word := self._other_word(every_one)):
                words = f"the \"{every_one}\" of the rule is the \"{word}\" of the table"
                got = self.said(words)
                if got is None:
                    got = self.assume.get(key_of(words))
                if got is None:
                    open_.append((key_of(words), words, source))
                self.denied = self.denied or got is False
            elif got is None:
                words = f"all of the violations are {every_one}"
                got = self.said(words)
                if got is None:
                    got = self.assume.get(key_of(words))
                if got is None:
                    open_.append((key_of(words), words, source))
            if got is False:
                return None
        if held := self.items_hold(r):
            got, listed, key = held
            self.said(listed)                        # the rows decide it; a fact in these words is read
            words = f"the row asked is {'one' if key == 'only' else 'none'} of {listed}"
            if got is None:
                got = self.said(words)
            if got is None:
                got = self.assume.get(key_of(words))
            if got is None:
                open_.append((key_of(words), words, source))
            elif not got:
                self._ruled_out(r)
                flag = {"reduction": "reduce", "aggravation": "aggravate"}.get(r["kind"])
                if flag and self.facts.get(flag):
                    note = (f"the {r['kind']} holds {'for' if key == 'only' else 'for all but'} {listed} only, and the "
                            f"row asked is outside it: \"{source}\"")
                    if note not in self.doubts:
                        self.doubts.append(note)
                return None
        own = [(c, r) for c in self.clauses(r, "conditions") if not (held and c.get("of") == "items")]
        have = {key_of(c.get("text", "")) for c, _ in own}
        own += [(c, {**r, "kind": "reduction"}) for c in self.carried(r) if key_of(c["text"]) not in have]
        grounds = [(c, about) for c, about in own if c.get("of") == "listed" and c.get("text")]
        for c, about in own:
            if c.get("of") in ("deleted", "listed") or not c.get("text") \
                    or grounds and RE_LIST_LEAD.fullmatch(" ".join(c["text"].split()).rstrip(" .,")):
                continue                             # the lead only announces the grounds, which decide
            if grounds and c.get("of") != "items" and (m := RE_LEAD_OF_GROUNDS.match(" ".join(c["text"].split()))):
                c = {**c, "text": " ".join(c["text"].split())[m.end():]}
            got = self.among(c["text"]) if c.get("of") == "items" else None
            if got is None:
                got = self.judge(c["text"], about)
            else:
                self.said(" ".join(c["text"].split()).rstrip(" .,"))
            if got is False:
                self._ruled_out(r)
                flag = {"reduction": "reduce", "aggravation": "aggravate"}.get(r["kind"])
                if c.get("of") == "items" and flag and self.facts.get(flag):
                    note = (f"the {r['kind']} holds for {c['text']} only, and the row asked is not one of them: "
                            f"\"{source}\"")
                    if note not in self.doubts:
                        self.doubts.append(note)
                return None
            if got is None:
                open_.append((key_of(c["text"]), c["text"], source))
        if grounds and not self.listed_hold(r, grounds, open_):
            self._ruled_out(r)
            return None
        for c in self.clauses(r, "unless"):
            if c.get("of") == "deleted" or not c.get("text"):
                continue
            got = self.among(c["text"])
            if got is None:
                got = self.judge(c["text"], r, exception=True)
            else:
                self.said(" ".join(c["text"].split()).rstrip(" .,"))      # decided by the row; the fact is read
            if got:
                self._ruled_out(r)
                return None
            if got is None:
                open_.append((key_of(c["text"]), c["text"], source))
        return open_

    @staticmethod
    def partial(r: dict) -> Refuse:
        return Refuse(f"the {r['kind']} rule is only partly read ({r['unparsed'][:60]}): "
                      f"\"{r.get('source', '')[:120]}\"")

    @staticmethod
    def undecided(r: dict, open_: list[tuple]) -> Branch:
        return Branch(*open_[0])

    def usable(self, kind: str, fits=None) -> list[dict]:
        """The records of a kind that apply to the case. One that may apply and cannot be decided refuses."""
        out = []
        for r in self.of(kind):
            open_ = self.state(r)
            if open_ is None:
                continue
            if kind == "repeat_window" and r["params"].get("counted_from") == FROM_END \
                    and r.get("unparsed") == UNREAD_FROM_END:
                r = {**r, "unparsed": ""}            # read by `_window`, from the years the query states
            if kind == "repeat_window" and RE_DATE_BASIS.fullmatch(" ".join(str(r.get("unparsed") or "").split())):
                r = {**r, "unparsed": ""}
            if r.get("unparsed") and self._read_by_items(list(r.get("path") or []), r.get("source", ""),
                                                         r.get("scope") or ""):
                continue
            if r.get("unparsed"):
                why = self.partial(r)
                if open_:
                    why = Refuse(f"{why}; it would apply only where \"{open_[0][1]}\" (facts.not_holds says it does "
                                 "not)")
                raise why
            if fits and not fits(r):
                continue
            if open_:
                raise self.undecided(r, open_)
            out.append(r)
        return out

    def excluded(self, words: str) -> list[dict]:
        """The exclusions about `words` (reducing or raising) that apply to the case."""
        def about(r):
            if r["params"].get("with_item"):
                return False                            # bars only a combination: `apart`
            if r["params"].get("waiver") and r.get("modality") == "may":
                return False                            # a power to exempt bars nothing: `_exemptions`
            return r["params"].get("what") == "no reduction" and "감경" in words or \
                bool(re.search(words, r.get("quote") or r.get("source", "")))
        out = []
        for r in filter(about, self.of("exclusion")):
            open_ = self.state(r)
            if open_ is None:
                continue
            if r.get("unparsed"):
                raise self.partial(r)
            if open_:
                raise self.undecided(r, open_)
            out.append(r)
        return out

    def apart(self, rules: list) -> list:
        """Rules of two items that an exclusion keeps from being combined ("가목 …과 중복하여 적용하지 않는다"): when
        both apply they are alternatives, each an outcome of its own."""
        for x in self.of("exclusion"):
            other = (x["params"].get("with_item") or "")[:1]
            path = x.get("path") or []
            own = path[-1][:1] if path else ""
            if not other or not own or own == other:
                continue
            sides = {mark: [r for r in rules if len(r.get("path") or []) >= len(path)
                            and r["path"][:len(path) - 1] == path[:-1] and r["path"][len(path) - 1][:1] == mark]
                     for mark in (own, other)}
            if not (sides[own] and sides[other]) or self.state(x) is None:
                continue
            if x.get("unparsed"):
                raise self.partial(x)
            words = f"the reduction of {own}목 is applied, not that of {other}목"
            named = self.facts.get("applied")
            named = {x.strip()[:1] for x in ([named] if isinstance(named, str) else named or [])
                     if re.fullmatch(r"\s*[가-하]목\s*", str(x))} & {own, other}
            if len(named) == 1:
                self.consumed.add("facts.applied")
                got = own in named
            else:
                got = self.said(words)
            if got is None:
                got = self.assume.get(key_of(words))
            if got is None:
                raise Branch(key_of(words), words, x.get("source", ""))
            self.use(x)
            drop = sides[other if got else own]
            rules = [r for r in rules if not any(r is d for d in drop)]
        return rules

    def missing(self, kind: str) -> Refuse:
        # a rule of the kind is read and was set aside only because a condition the query leaves open was taken as
        # not met: that case is not stated, and no rule read speaks of the other one
        for r in self.of(kind):
            if words := next((c["text"] for c in r.get("conditions") or []
                              if c.get("text") and c.get("of") != "items"
                              and self.assume.get(key_of(c["text"])) is False), None) or self._items_left_open(r):
                return NotRead(f"not stated: the query does not say whether \"{words}\"; the {kind} rule read holds "
                               "where it is so, and no rule read holds where it is not")
        why = ("no annex_rules run is given" if not self.given else
               "the annex has no general rules on record" if self.record is None else
               "no rule of the annex for this case was read from its general rules")
        return Refuse(f"the {kind} rule is needed and {why}")

    def one(self, kind: str, rules: list, value):
        """The single value that the matching rules state."""
        if not rules:
            raise self.missing(kind)
        got = {value(r) for r in rules}
        if len(got) > 1:
            raise Refuse(f"the {kind} rules of the annex disagree; say which ground holds")
        for r in rules:
            self.use(r)
        return got.pop()

    def not_settled(self) -> "NotSettled":
        """The annex states its rule only for standards that differ (or only for equal ones) and these are not."""
        other = {"differ": "standards that differ, and these are equal",
                 "equal": "equal standards, and these differ"}[self.unsettled[0]["params"]["standards"]]
        return NotSettled(f"the annex does not settle this case: its rule on several violations is stated for {other}: "
                      f"\"{self.unsettled[0].get('source', '')[:220]}\"")

    def month_days(self) -> Fraction:
        try:
            self.check_read("unit_conversion")
            return self.one("unit_conversion",
                            self.usable("unit_conversion", lambda r: r["params"].get("month_days")),
                            lambda r: number(r["params"]["month_days"]))
        except Refuse:
            if not self.month:
                raise
            return Fraction(self.month)     # one of the four lengths tried (`_solve`)

    def number_rule(self, name: str) -> Fraction:
        return self.month_days()

    def fraction(self, kind: str, rules: list, ground: str | None) -> Fraction:
        if ground:
            rules = [r for r in rules if ground in r.get("source", "") + str(r.get("conditions"))]
        return self.one(kind, rules, lambda r: number(r["params"]["fraction"]))


def _replaced_from(r: dict) -> str:
    if r["params"].get("from"):
        return r["params"]["from"]
    for c in r.get("conditions") or []:
        if m := RE_IS_DISPOSITION.fullmatch(" ".join(c.get("text", "").split()).rstrip(" .,")):
            return m["from"]
    return ""


# a sentence about the n-th violation or a later one, from its first words
RE_LATER_CASE = re.compile(r"^(?:[^.,]{0,25}? )?(?P<n>\d+)[차회](?:례)? ?(?:위반 )?이상 (?:위반|적발)")
# the cases a clause is about, by the sanction: "지정취소인 경우", "영업정지 또는 경고인 때"
_KIND_WORD = r"(?:취소|말소|폐쇄|정지|제한|경고|과태료|과징금)"
RE_KIND_CASE = re.compile(rf"(?P<list>(?:[가-힣 ]{{0,12}}?{_KIND_WORD}(?: ?[ㆍ,] ?| 또는 ))*[가-힣 ]{{0,12}}?{_KIND_WORD})"
                          r"(?: 처분)?(?:인|일|에 해당하는|에 해당할) ?(?:경우|때)")
_KINDS = {"취소": "end", "말소": "end", "폐쇄": "end", "정지": "stop", "제한": "stop", "경고": "warn",
          "과태료": "fine", "과징금": "fine"}


def _kinds_of(text: str) -> set:
    return {_KINDS[w] for w in re.findall(_KIND_WORD, text)}


def _offences(lookups: list) -> list | None:
    """The offence number each lookup asks for; None where one names none, or a number "or more"."""
    out = []
    for q in lookups:
        got = [m for w in [*q.get("column", []), *q.get("row", [])]
               if (m := re.fullmatch(r"(\d+)[차회](?: ?위반)?", " ".join(str(w).split())))]
        if len(got) != 1:
            return None
        out.append(int(got[0][1]))
    return out or None


def _own_case(rules: Rules, lookups: list, money: bool) -> None:
    """A sentence that is not read in full and says itself which case it is about does not stand in the way of another
    case: of a later violation than any looked up, or (`unread_when`) of a kind of disposition. A case of a disposition
    that the lookups do not settle is stated in the answer. Only what the query's `reduce` / `aggravate` would use is
    looked at."""
    record = rules.record or {}
    asked = {k for flag, kinds in READS.items() if rules.facts.get(flag) for k in kinds}
    if rules.facts.get("combine"):
        asked |= {"aggravation", "reduction", "replacement"}
    if not asked or not record:
        return
    offences = _offences(lookups)
    looked = [_kinds_of(a[0]) if len(a) == 1 and a[0] else set() for a in rules.actions]
    if money:
        looked = [k or {"fine"} for k in looked]

    def about(text: str) -> set:
        return set().union(set(), *(_kinds_of(m["list"]) for m in RE_KIND_CASE.finditer(text)))

    def elsewhere(segment: dict) -> bool:
        later = RE_LATER_CASE.match(segment["text"])
        if later and offences and max(offences) < int(later["n"]):
            return True
        when = segment.get("unread_when")
        if not when or not asked & set(segment.get("rules") or []):
            return False
        cases = [about(w["text"]) for w in when]
        # a sentence for a cancellation or closure alone, over rows that state a period of suspension
        if all(c == {"end"} for c in cases) and not rules.facts.get("aggravate") and rules.actions \
                and all(len(a) == 1 and re.search(r"(?:정지|제한|중단|중지)$", a[0]) for a in rules.actions):
            return True
        if not all(cases) or not looked or not all(looked):
            known = None
        else:
            met = [bool(k & set().union(*cases)) for k in looked]
            known = True if not any(met) else False if all(met) else None
        if known is False:
            return False
        if known is None:
            for w in when:
                got = rules._row_fact(key_of(w["when"]))
                if got:
                    return False
                if got is None:
                    item = {"id": id_of(key_of(w["when"])), "condition": w["when"], "source": w["text"], "holds": False}
                    if item not in rules.row_open:
                        rules.row_open.append(item)
        return True

    segments, past, partly = [], set(), set()
    for s in record.get("segments", []):
        if s["status"] in ("partial", "none") and elsewhere(s):
            later = RE_LATER_CASE.match(s["text"]) and not s.get("unread_when")
            (past if later else partly).add(" ".join(s["text"].split()))
            s = {**s, "status": "full"}
        segments.append(s)
    if not past and not partly:
        return
    rules.record = {**record, "segments": segments, "rules": [
        {**r, "unparsed": "", "not_this_case": True} if " ".join(str(r.get("source", "")).split()) in past else
        {**r, "unparsed": ""} if " ".join(str(r.get("source", "")).split()) in partly and r.get("unread_when") else r
        for r in record.get("rules", [])]}


def _variables(e, names: set) -> set:
    if isinstance(e, str):
        return {e} & names
    return set().union(set(), *(_variables(x, names) for x in e)) if isinstance(e, list) else set()


def _sum_cap(x: tuple, looked: list, compute, rules: Rules) -> tuple:
    """"…다만, 과태료 금액의 합산액은 1,000만원을 초과할 수 없다" in the cell: the amount of several violations of its row,
    however it was multiplied, is held to it. Added to the amount of another row, what it limits is not one number."""
    capped = {name: {number(v["total_cap"]["value"]) for v in got["matched"] if v.get("type") == "sum_capped"}
              for name, got in looked}
    capped = {k: v for k, v in capped.items() if v}
    if not capped:
        return x
    top = min(min(v) for v in capped.values())
    if x[1] <= top:
        return x
    used = _variables(compute, {name for name, _ in looked})
    if len(used) > 1:
        raise Refuse(f"a row limits the sum of its violations to {show(top)}원, and the amounts of several rows are "
                     "put together: what the limit holds is not said")
    rules.doubts.append(f"the cell limits the sum of the violations to {show(top)}원 and the amount is cut to it")
    return min(x[0], top), top


def _puts_in(e) -> bool:
    """Is a number of the question added to, or multiplied with, a looked-up value?"""
    def has(x, kind) -> bool:
        if isinstance(x, str):
            return kind == "name" and x in "abcdefgh"
        if isinstance(x, dict):
            return kind == "given" and "given" in x
        return isinstance(x, list) and any(has(y, kind) for y in x[1:])
    if not isinstance(e, list) or not e:
        return False
    if e[0] in ("add", "+", "mul", "*", "×") and has(e, "name") and has(e, "given"):
        return True
    return any(_puts_in(x) for x in e[1:])


def _added_to_a_part(record: dict, tables: set, compute) -> None:
    """A table whose title leaves a group out ("군인 제외") states nothing about that group: a number of the question put
    to its value may be of that group, and the result would be read as what the annex says."""
    if not _puts_in(compute):
        return
    titles = [record.get("title"), *(record["tables"][n].get("section") for n in tables)]
    for c in (c for t in titles for c in calc_except.clauses(t or "")):
        if c["applies"] is False:
            raise Refuse(f"the table leaves a group out (\"{c['clause']}\") and the computation puts a number of the "
                         "question to its value: what the annex excludes is not added; ask the value of the table alone")


RE_BOUND_AFTER = r"\s*(?P<u>[A-Za-z㎜㎝㎞㎎㎏㎖㎡㎥℃]+) ?(?P<b>이상)"


def _bounded_quote(compute, out: dict) -> None:
    """A value that is one quoted number with its bound ("12mm 이상으로 한다") is the least, not the number."""
    if out["status"] != "value" or not isinstance(compute, dict) or "quote" not in compute or out["unit"]:
        return
    n = re.escape(str(compute.get("value")))
    if m := re.search(rf"(?<![\d.,]){n}" + RE_BOUND_AFTER, str(compute["quote"])):
        out.update(value=f"{out['value']}..", unit=m["u"], open_above=True, status="range")
        out["doubts"] = [d for d in out["doubts"] if not d.startswith("the unit is not stated")]


def _other_row(record: dict, got: dict, note: str, out: dict) -> dict | None:
    """What holds where a row "…(단독계기에 한정한다)" does not: the row "그 밖의 …" beside it, where exactly one stands
    there, names the same thing, has no exception of its own and no other row beside them names what this one does."""
    rows = {tuple(x) for x in got.get("labels") or []}
    found = got.get("matched") or []
    if len(rows) != 1 or not found or out["status"] != "value":
        return None
    mine = next(iter(rows))
    level = next((i for i, x in enumerate(mine) if " ".join(x.split()) == " ".join(note.split())), None)
    if level is None:
        return None
    cells = [c for c in record["tables"][got["table"]]["cells"] if c.get("role") == "value" and c.get("row_key")]

    def bare(label: str) -> str:
        return sq(calc_except.RE_BRACKET.sub("", re.sub(r"^\S{1,3}[.)] ", "", " ".join(label.split()))))
    beside = [c for c in cells if len(c["row_key"]) > level and tuple(c["row_key"][:level]) == mine[:level]
              and c["row_key"][level] != mine[level]]
    rest = [c for c in beside if bare(c["row_key"][level]).startswith("그밖")]
    if not rest or any((c.get("value") or {}).get("condition") for c in rest) \
            or len({c["row_key"][level] for c in rest}) != 1 or any(len(c["row_key"]) != level + 1 for c in rest):
        return None
    label = rest[0]["row_key"][level]
    noun = re.sub(r"^그밖의?", "", bare(label))
    if not noun or noun not in bare(mine[level]) or calc_except.clauses(label) \
            or any(bare(c["row_key"][level]) == bare(mine[level]) for c in beside):
        return None
    columns = [c["columns"] for c in cells if tuple(c["row_key"]) == mine and c.get("value") == found[0]]
    values = [c.get("value") for c in rest if c["columns"] in columns]
    if not columns or len(values) != len(columns) or len({json.dumps(v, sort_keys=True) for v in values}) != 1 \
            or not values[0] or values[0]["type"] != found[0]["type"] \
            or values[0].get("unit") != found[0].get("unit") or "value" not in values[0] \
            or str(out["value"]) != str(found[0].get("value")):
        return None
    return {"value": str(values[0]["value"]), "label": label}


def _quotes(e) -> list:
    """The words of the annex a computation quotes."""
    if isinstance(e, dict):
        return [e["quote"]] if isinstance(e.get("quote"), str) else []
    return [q for x in e for q in _quotes(x)] if isinstance(e, list) else []


def _beside(record: dict, rules: Rules, tables: set, compute) -> None:
    """Names the exceptions of the annex title, of the notes below the looked-up tables and, where nothing is looked up,
    of the passages the computation quotes: the answer does not apply them."""
    found = calc_except.around(record, rules.record, tables, [] if tables else _quotes(compute))
    for where, clause in found[:calc_except.MOST_NAMED]:
        rules.found_grounds.append({"source": clause, "why": f"an exception written in {where}, which is not applied"})
    if len(found) > calc_except.MOST_NAMED:
        rules.found_grounds.append({"source": rules.annex, "why": f"{len(found) - calc_except.MOST_NAMED} further "
                                    "exceptions written beside the table are not applied"})


def _as_period(record: dict, q: dict, got: dict, rules: Rules) -> tuple | None:
    """A suspension asked as words and reduced or raised: a general rule changes its period, so the period is looked
    up, unless a rule of the annex puts another sanction in its place. (the query, the lookup) or None."""
    cells = got["matched"]
    if not cells or not all(v.get("type") == "suspension" and v.get("action") for v in cells):
        return None
    units = {p.get("unit") for v in cells for p in v.get("period") or []}
    if not units or not units <= {"일", "개월", "년"} or "일" in units and len(units) > 1:
        return None
    action = bare(cells[0]["action"])
    for r in (rules.record or {}).get("rules", []):
        was = _replaced_from(r) if r["kind"] == "replacement" else ""
        if was and (action.endswith(bare(was)) or bare(was).endswith(action)):
            return None
    asked = {**q, "unit": "일" if units == {"일"} else "개월"}
    try:
        return asked, _looked(record, asked, rules)
    except Refuse:
        return None


def _one_item(fit: list, rules: Rules) -> list:
    """Replacements of different items of the general rules that say different things, one of them for a case of its
    own: which item is applied is stated, or each is an outcome. Neither is picked."""
    items_ = sorted({str((r.get("path") or [""])[0]) for r in fit})
    said = {(str(r["params"].get("value")), str(r["params"].get("mode")), str(r["params"].get("to"))) for r in fit}
    if len(items_) != 2 or len(said) < 2 or not all(items_) or not any(r.get("conditions") for r in fit):
        return fit
    first, second = items_
    words = f"the replacement of item {second} is applied, not that of item {first}"
    got = rules.said(words)
    if got is None:
        got = rules.assume.get(key_of(words))
    if got is None:
        raise Branch(key_of(words), words, "; ".join(r.get("source", "")[:120] for r in fit))
    return [r for r in fit if str(r["path"][0]) == (second if got else first)]


def _replace(word: str, rules: Rules) -> tuple | None:
    """What a reduction puts in the place of a disposition: ((lower, upper) or words, unit, the new disposition,
    whether the sentence only permits it). A lower bound alone gives upper None.
    None: a replacement of this disposition is on record and its conditions or exceptions rule it out."""
    rules.words = word
    rules.check_read("reduction")
    fit, dropped = [], False
    for r in rules.of("replacement"):
        if r["params"].get("direction") == "heavier":
            continue
        was = _replaced_from(r)
        if was and not (bare(word).endswith(bare(was)) or bare(was).endswith(bare(word))):
            continue
        open_ = rules.state(r)
        if open_ is None:
            dropped = dropped or bool(was)
            continue
        if r.get("unparsed"):
            raise rules.partial(r)
        if not was:
            continue
        if open_:
            raise rules.undecided(r, open_)
        fit.append(r)
    if not fit:
        if dropped:
            return None
        raise Refuse(f"no rule of the annex replaces \"{word}\"; a general rule on an amount cannot apply to words")
    fit = rules.apart(fit)
    fit = _one_item(fit, rules)
    got = set()
    for r in fit:
        p = r["params"]
        ends = [p["min"], p["max"]] if p.get("min") and p.get("max") else [p["value"]] if p.get("value") else []
        if not ends:
            got.add((p.get("to", ""), None, p.get("to", "")))
            continue
        atoms = [values.atom(x) for x in ends]
        unit = "일" if all(a and a.get("unit") == "일" for a in atoms) else "개월"
        span = [_amount(x, unit, rules) for x in ends]
        if None in span or not p.get("to"):
            raise Refuse(f"the replacement cannot be read: \"{r.get('source', '')[:120]}\"")
        low = Fraction(0) if p.get("mode") == "up_to" else span[0]
        high = None if p.get("mode") == "at_least" else span[-1]       # None: the sentence states no upper bound
        got.add(((low, high), unit, p["to"]))
    if len(got) > 1:
        raise Refuse("the replacement rules of the annex disagree; say which ground holds")
    for r in fit:
        rules.use(r)
    new, unit, to = got.pop()
    if " 또는 " in to:          # two sanctions offered: which one takes the place of this disposition is not read
        rules.doubts.append(f"the sentence offers \"{to}\"; which of them replaces \"{word}\" is not decided")
    return new, unit, to, any(r.get("modality") == "may" for r in fit)


def _floor(x: tuple, unit: str, before: tuple, rules: Rules) -> tuple:
    """The floors of the annex on a reduced value; one that may bind and cannot be read refuses."""
    rules.check_read("floor")
    for r in rules.of("floor"):
        if (calc_base.limit_of(r) or ("",))[0] == "base":
            continue
        open_ = rules.state(r)
        if open_ is None:
            continue
        value = r["params"].get("value", "")
        if not _limit_kind(value):
            raise rules.partial({**r, "unparsed": r.get("unparsed") or "no usable floor"})
        low = _amount(value, unit, rules)
        if low is None:
            continue                                  # a floor of another kind of quantity
        if r.get("unparsed"):
            raise rules.partial(r)
        if x[0] >= low:
            if open_:
                rules.open_caps.append(_left_open(r, open_))
            continue
        if open_:
            raise rules.undecided(r, open_)
        if low > before[1]:
            raise Refuse(f"the floor is above the amount of the table: \"{r.get('source', '')[:120]}\"")
        rules.use(r)
        x = (max(x[0], low), max(x[1], low))
    return x


def _open_grounds(rules: Rules, words: list) -> list[dict]:
    """The sentences of the annex that may replace or add to the sanction and were not applied: a note or rule that is
    not read, or a replacement the query did not ask for. Each is named with its text, unless the query or the looked-up
    rows show that it is not about the case; one the query says holds refuses. `words`: the looked-up sanctions."""
    record = rules.record or {}
    # a sentence read for its window only ("3년 이내에 다시 … 처분을 해야 한다") is still unapplied as a replacement
    used = {sq(r["source"]) for r in rules.applied + rules.ruled_out if r["kind"] != "repeat_window"}
    found: dict = {}
    # a replacement a case orders may name a measure none of the words below knows ("수수료 수납 중단 처분")
    ordered = {sq(r["source"]) for r in record.get("rules", [])
               if r["kind"] == "replacement" and r.get("source") and r["params"].get("direction") == "heavier"}
    for text in rules.unread():
        found.setdefault(sq(text), (text, []))
    for r in record.get("rules", []):
        if r["kind"] in ("other", "replacement") and r.get("source"):
            entry = found.setdefault(sq(r["source"]), (r["source"], []))
            entry[1].extend(c["text"] for c in r.get("conditions") or [] if c.get("text") and c.get("of") != "deleted")
    out = []
    for flat, (text, conditions) in found.items():
        adds = bool(RE_ADDS.search(text))
        waives = rules.money and bool(RE_WAIVES.search(text))
        if flat in used or not (adds or waives or flat in ordered or RE_IMPOSES.search(text) and not RE_GRANTS_LOWERING.search(text)):
            continue
        if RE_OF_SEVERAL.search(text) and not rules.facts.get("combine"):
            continue
        if adds and words and not any(w in text for w in ("경고", "주의", "시정", "개선") if any(w in x for x in words)):
            continue                                    # no looked-up sanction is of the kind that is added
        if (m := RE_OF_ITEMS.match(text)) and rules.among(m["items"]) is False:
            continue
        said = [rules.said(t) for t in (text, *conditions)]
        if False in said:
            continue
        if said[0] or conditions and all(said[1:]):
            raise Refuse(f"a sentence that applies to the case is not read: \"{text[:200]}\"")
        out.append({"source": text, "why": ("may add a sanction" if adds else "may waive the amount" if waives
                                            else "may replace the sanction")
                    + "; it is not applied"})
    return out


def _amount_floor(x: tuple, rules: Rules) -> tuple:
    """The floors an annex states for an amount itself, reduced or not ("과징금 하한은 150만원으로 한다"). A read floor
    is applied; one that is not read refuses unless every amount its sentence names is at or under the value."""
    def top(text: str) -> Fraction | None:
        """The largest amount the sentence names; None if it names none."""
        got = [values.atom(sq(m)) for m in RE_MONEY_WORDS.findall(text)]
        if not got:
            return None
        return max(number(a["value"]) for a in got if a and a["type"] == "money")

    def about_the_amount(source: str) -> bool:
        return not RE_LOWERING.search(source)
    read = []
    for r in rules.of("floor"):
        source = r.get("source", "")
        if not about_the_amount(source):
            continue
        value = r["params"].get("value", "")
        low = _amount(value, "원", rules) if _limit_kind(value) == "money" else None
        if low is not None and not r.get("unparsed"):
            read.append(source)
        open_ = rules.state(r)
        if open_ is None or x[0] >= (low if low is not None else top(source) or 0):
            continue
        if low is None or r.get("unparsed"):
            raise rules.partial({**r, "unparsed": r.get("unparsed") or "no usable floor"})
        if open_:
            raise rules.undecided(r, open_)
        rules.use(r)
        x = (max(x[0], low), None if x[1] is None else max(x[1], low))
    for text in rules.unread():
        if re.search(TOPICS["floor"], text) and about_the_amount(text) and x[0] < (top(text) or 0) \
                and not any(sq(text) in sq(s) or sq(s) in sq(text) for s in read):
            raise Refuse(f"the floor rule is only partly read: \"{text[:120]}\"")
    return x


def _whole_days(x: tuple, unit: str, rules: Rules) -> None:
    """Where an unread sentence drops fractions of a day, an adjusted period is stated only if it has none."""
    per = {"일": 1, "개월": 30}.get(unit)
    if rules.day_cut and not isinstance(x, str) and (per is None or any(
            v is not None and (v * per).denominator != 1 for v in x)):
        raise Refuse(f"the rounding rule is only partly read: \"{rules.day_cut[:120]}\"")


def _stated(c: dict) -> str:
    """A candidate maximum of an annex_ceilings row in words."""
    f = c.get("formula")
    return f"{f['factor']} of {f['of'] or 'an amount the sentence names'}" if f else f"{c['value']}{c['unit']}"


def _left_open(r: dict, open_: list) -> dict:
    return {"kind": r["kind"], "origin": r.get("origin", "pattern"), "source": r.get("source", ""),
            "open": [o[1] if isinstance(o, tuple) else o for o in open_]}


ADDITIONS = ("add", "up_to", "add_within")


def _adds(r: dict) -> bool:
    """A surcharge of a fixed share of the standard ("50퍼센트를 가산한 금액으로 한다")."""
    return (r["kind"] == "aggravation" and r["params"].get("mode") == "add" and bool(r["params"].get("fraction"))
            and r["params"].get("object") != "heaviest standard" and r["params"].get("fraction_of") is None)


def _states_fraction(r: dict) -> bool:
    return r["params"].get("mode") in ("up_to", "add_within") and bool(r["params"].get("fraction"))


# which two dates a window is measured between: the query states the time between them ("years_ago")
RE_DATE_BASIS = re.compile(r"이 경우 [^.]*?행정처분을? ?(?:받은|한) 날[^.]*?적발(?:된|한)? ?날을? ?(?:각각 )?기준으로 "
                           r"(?:한다|하여 (?:위반(?:행위)?(?:의)? ?)?횟수를 (?:계산|산정)한다)\.?")
# a window counted from the end of the earlier measure ("이전의 참여제한 기간이 끝나는 날부터 5년 이내"): the query states the
# time from that end ("years_since_end")
FROM_END = "end_of_previous_measure"
UNREAD_FROM_END = "not read by the calculator: a window counted from the end of the earlier measure"
# only names what a ceiling overrides
RE_ONLY_OVERRIDES = re.compile(r"[^.]{0,30}?에도 ?불구하고 ?")
RE_CAPPED_AT = re.compile(r"([\d,.]+[십백천만억]*원)을 초과(?:하는|할) ?(?:경우|때)(?:에는)?[^.]*?(?<![\d,.])\1으로 한다")
RE_PERIOD_CAP = re.compile(r"이 경우 [가-힣 ]{0,30}?기간은 (\d+)(개월|년)을 (?:초과할|넘을) 수 없다\.?")


def _ago(prior: dict) -> Fraction:
    if "years_ago" not in prior:
        raise Refuse("an earlier disposition needs \"years_ago\"")
    return number(prior["years_ago"])


def _window(offence: dict, rules: Rules) -> int:
    """The offence number the priors give; refuses if the query states another."""
    if offence.get("priors") == [] and offence.get("count") in (1, UNKNOWN):
        return 1                            # no earlier disposition: whatever the window is
    rules.check_read("repeat_window")
    found = _without_longer(offence, rules) if any(r["params"].get("plus") for r in rules.of("repeat_window")) \
        else rules.usable("repeat_window")
    if any(not r["params"].get("other_items") for r in found if _of_items(r)):
        found = [r for r in found if not r["params"].get("other_items")]     # the window of these items is stated
    years, exact = rules.one("repeat_window", found, _years)

    ends = {r["params"].get("counted_from") == FROM_END for r in found}
    if len(ends) > 1:
        raise Refuse("one repeat window is counted from the end of the earlier measure and another is not")
    key = "years_since_end" if ends == {True} else "years_ago"

    def within(p) -> bool:
        if key not in p:
            raise Refuse(("the window is counted from the end of the earlier measure: give the years from that end to "
                          "this violation as \"years_since_end\" of each earlier disposition" if key == "years_since_end"
                          else "an earlier disposition needs \"years_ago\""))
        if key == "years_ago" and "years_since_end" in p:
            raise Refuse("the window of this annex is not counted from the end of the earlier measure: give "
                         "\"years_ago\" only")
        ago = number(p[key])
        if not exact and abs(ago - years) <= Fraction(1, 200):
            raise Refuse(f"an earlier disposition is at the end of a window counted in days or months, and \"{key}\" "
                         "does not say on which side")
        return ago <= years
    inside = [p.get("ordinal", 1) for p in offence.get("priors", []) if p.get("counts") is not False and within(p)]
    count = max(inside, default=0) + 1
    if offence.get("count") not in (count, UNKNOWN):
        raise Refuse(f"within {show(years)} years this is offence {count}, the query asks for {offence['count']}")
    return count


def _without_longer(offence: dict, rules: Rules) -> list:
    """The repeat windows where one of them is lengthened by the period of an earlier suspension (`plus`): that length
    is not known, so only priors within the plain window can be counted."""
    plain = [r for r in rules.of("repeat_window") if not r["params"].get("plus")]
    words = {c.get("text") for r in rules.of("repeat_window") if r["params"].get("plus")
             for c in r.get("conditions") or []}
    found = [{**r, "unless": [c for c in r.get("unless") or [] if c.get("text") not in words]} for r in plain]
    found = [r for r in found if rules.state(r) == []]
    if not found:
        raise Refuse("the window of repeated violations is lengthened by the period of a suspension, which is not known")
    years, _ = rules.one("repeat_window", found, _years)
    if any(p.get("counts") is not False and _ago(p) > years - Fraction(1, 200)
           for p in offence.get("priors", [])):
        raise Refuse(f"an earlier disposition is at or past {show(years)} years and the window is lengthened by the "
                     "period of a suspension, which is not known")
    return found


COUNTED_HOW = (
    ("counted_per", "violations are counted apart by field: the earlier ones given are taken to be of the same field"),
    ("once_per", "detections of one day count once: the earlier ones given are taken to be of different days"),
    ("include_found_later", "earlier violations found after a disposition are counted too: the number may be higher"),
    ("earlier_combined", "violations disposed of together each count: the number may be higher"),
)


def _numbered(lookup: dict, number_: int) -> dict:
    return {**lookup, **{k: [RE_OFFENCE_WORD.sub(str(number_), str(w)) for w in lookup.get(k, [])]
                         for k in ("row", "column") if k in lookup}}


def _step_sanction(lookups: list, offence, rules: Rules, query: dict) -> tuple:
    """(lookups, None | ("sanction", words) | ("times", n)) where the case is the violation a `step_sanction` names."""
    steps = [r for r in rules.of("step_sanction") if not r.get("unparsed")]
    highest = calc_steps.bound(offence, lookups)
    for r in steps:
        p = r["params"]
        at = int(p["count"])
        if highest is None or highest < at:
            continue
        if len(lookups) != 1 or highest > at and not p.get("or_more"):
            raise Refuse(f"a sanction of the numbered violation is not applied: \"{r.get('source', '')[:160]}\"")
        if isinstance(offence, dict):
            counted = [x for x in offence.get("priors", []) if x.get("counts") is not False]
            if not counted or any(_ago(x) > number(p["years"]) - Fraction(1, 200) for x in counted):
                raise Refuse(f"whether the earlier violations fall within {p['years']} years is not settled: "
                             f"\"{r.get('source', '')[:160]}\"")
        rules.record = {**rules.record, "segments": [s for s in rules.record.get("segments", [])
                                                     if sq(s.get("text", "")) != sq(r.get("source", ""))]}
        rules.use(r)
        if p.get("sanction"):
            return lookups, ("sanction", p["sanction"])
        lookups = [_numbered(lookups[0], int(p["use_step"]))]
        if not p.get("times"):
            return lookups, None
        try:
            got = _looked(rules.table_record, {**lookups[0], "unit": "action"}, rules)
        except Refuse as e:
            raise Refuse(f"the standard the sentence sends to is not found: {e}") from None
        kinds = got["actions"]
        if kinds != [sq(p["times_for"])]:
            if not kinds:
                return lookups, None
            raise Refuse(f"the multiple is for {p['times_for']} and the standard is another suspension")
        if "compute" in query or lookups[0].get("unit") == "action":
            raise Refuse("the standard is to be multiplied: ask the period itself, without a computation")
        return lookups, ("times", int(p["times"]))
    return lookups, None


def _within_period(p: dict, sanction: str, top: Fraction, unit: str) -> bool:
    """Is the replacement a suspension of one of the sanctions, of a period no longer than `top`?"""
    m = re.fullmatch(r"(\d+) ?(개월|일)", str(p.get("value") or ""))
    return bool(m) and m[2] == unit and Fraction(int(m[1])) <= top and \
        sq(p.get("to", "")) in {sq(x) for x in sanction.split("또는")}


def _step_replacement(word: str, record: dict, lookups: list, offence, rules: Rules) -> tuple | None:
    """"…전 차수의 행정처분이 정지이면 그 처분기준의 2배 이하의 정지로 감경": the replacement of a cancellation by a multiple of
    the step before it, as `_replace` gives one. None: no such rule is about this case."""
    steps = [r for r in rules.of("step_replacement") if not r.get("unparsed")
             and any(bare(word).endswith(bare(x)) for x in r["params"]["from"].split(" 또는 "))]
    if not steps:
        return None
    r = steps[0]
    p = r["params"]
    nth = [int(m[0]) for k in ("row", "column") for w in lookups[0].get(k, []) if (m := RE_OFFENCE_WORD.match(str(w)))]
    if isinstance(offence, dict) and isinstance(offence.get("count"), int):
        nth = [offence["count"]]
    elif isinstance(offence, dict):
        nth = [calc_steps.bound(offence, lookups)]
    if len(steps) != 1 or len(nth) != 1 or nth[0] < 2:
        raise Refuse(f"the number of the violation before this one is not known: \"{r.get('source', '')[:160]}\"")
    try:
        got = _looked(record, {**_numbered(lookups[0], nth[0] - 1), "unit": "susp"}, rules)
    except Refuse as e:
        raise Refuse(f"the standard of the violation before this one is not found: {e}") from None
    allowed = {sq(x) for x in p["previous"].split(" 또는 ")}
    if not got["actions"] or not set(got["actions"]) <= allowed:
        return None
    value = got["value"]
    months, days = value.get("mo"), value.get("day")
    if months is None or (months != (0, 0)) == (days != (0, 0)):
        raise Refuse("the period of the violation before this one is not one number of months or days")
    span, unit = (months, "개월") if months != (0, 0) else (days, "일")
    if span[0] != span[1]:
        raise Refuse("the period of the violation before this one is a range")
    open_ = rules.state({**r, "conditions": []})   # its condition is the clause itself, and the case is its case
    if open_ is None:
        return None
    if open_:
        raise rules.undecided(r, open_)
    others = [x for x in rules.of("replacement") if x["params"].get("direction") != "heavier"
              and (was := _replaced_from(x)) and bare(word).endswith(bare(was)) and rules.state(x) is not None]
    top = number(p["times"]) * span[0]
    for x in others:
        if pending := rules.state(x):
            raise rules.undecided(x, pending)
    # two powers over one cancellation: the authority may use either, and the answer holds both where the other's
    # period lies within what this one allows
    for x in others:
        if not (p["mode"] == "up_to" and r.get("modality") == "may" == x.get("modality") and not x.get("unparsed")
                and _within_period(x["params"], sq(p["to"]), top, unit)):
            raise Refuse(f"another rule also replaces \"{word}\": \"{x.get('source', '')[:160]}\"")
        rules.use(x)
        rules.doubts.append(f"a second rule may also replace \"{word}\" (\"{x['params']['to']} "
                            f"{x['params']['value']}\"); it lies within the range given, and whether the two add up "
                            "is not said")
    rules.use(r)
    low = Fraction(0) if p["mode"] == "up_to" else top
    return (low, None if p["mode"] == "at_least" else top), unit, p["to"], r.get("modality") == "may"


def _deemed_repeat(lookups: list, offence, rules: Rules) -> None:
    """A warning that was not obeyed counts as a repeat: said wherever the answer rests on the number of the offence."""
    if isinstance(offence, dict) and offence.get("priors"):
        for key, why in COUNTED_HOW:
            for r in rules.of("repeat_count_basis"):
                if r["params"].get(key):
                    rules.found_grounds.append({"source": r.get("source", ""), "why": why})
    records = [r for r in rules.of("repeat_count_basis") if r["params"].get("deemed_repeat")]
    if records and (isinstance(offence, dict) or any(RE_OFFENCE_WORD.match(str(w)) for q in lookups
                                                     for w in [*q.get("column", []), *q.get("row", [])])):
        rules.found_grounds.append({"source": records[0].get("source", ""),
                                    "why": "a warning that was not obeyed counts as a repeat: the offence number is "
                                           "higher where one was given"})


def _of_items(r: dict) -> bool:
    return bool((r.get("items") or {}).get("only")) or any(c.get("of") == "items" for c in r.get("conditions") or []) \
        or any(re.fullmatch(r"제2호 ?[가-힣]목.*", c.get("text", "")) for c in r.get("conditions") or [])


def _years(r: dict) -> tuple:
    """(the window of a repeat_window record in years, whether it is counted in years)."""
    p = r["params"]
    for key, per in (("years", 1), ("months", 12), ("days", 365)):
        if p.get(key):
            return number(p[key]) / per, key == "years"
    raise Rules.partial({**r, "unparsed": r.get("unparsed") or "no window"})


def _limit_kind(text: str) -> str | None:
    """"money" or "duration" where the words of a ceiling or floor are one."""
    got = values.atom(text) if text else None
    return got["type"] if got and got["type"] in ("money", "duration") else None


def _amount(text: str, unit: str, rules: Rules) -> Fraction | None:
    """A ceiling written in an annex ("3천만원", "6개월") in the unit of the answer; None if it is of another kind."""
    got = values.atom(text)
    if not got:
        return None
    if got["type"] == "money":
        return number(got["value"]) if unit == "원" else None
    if got["type"] == "duration" and unit in ("개월", "일") and got["unit"] in ("년", "개월"):
        months = number(got["value"]) * (12 if got["unit"] == "년" else 1)
        return months if unit == "개월" else months * rules.month_days()
    if got["type"] == "duration" and got["unit"] == unit:
        return number(got["value"])
    return None


def calendar_days(months: int) -> tuple[int, int]:
    """The fewest and the most days `months` calendar months can have: a month 28 to 31, six months 181 to 184."""
    days = [(date(y + (m + months - 1) // 12, (m + months - 1) % 12 + 1, 1) - date(y, m, 1)).days
            for y in range(2000, 2004) for m in range(1, 13)]
    return min(days), max(days)


def _calendar_top(x: tuple, unit: str, text: str, raised: bool, rules: Rules) -> int | None:
    """A ceiling of months on a number of days, where the annex says nothing about the days of a month: the fewest
    days of those months when every calendar count gives the same outcome (the days are all within it, or above it
    with the lower end clear of it), else a refusal. None: not this comparison, or the annex has a rule for it."""
    got = values.atom(text)
    if not raised or unit != "일" or not got or got["type"] != "duration" or got["unit"] not in ("년", "개월") \
            or rules.of("unit_conversion"):
        return None
    months = number(got["value"]) * (12 if got["unit"] == "년" else 1)
    if months.denominator != 1:
        return None
    lo, hi = calendar_days(int(months))
    counted = f"{text} is {lo} to {hi} days by the calendar"
    if x[1] <= lo:
        rules.doubts.append(f"the ceiling of {text} changes nothing: {counted} and the period is at most "
                            f"{show(x[1])}일 (no rule of the annex states the days of a month)")
    elif x[1] > hi and (x[0] <= lo or x[0] > hi):
        rules.calendar_cap = {"text": text, "lo": lo, "lower": x[0] if x[0] <= lo else None}
    else:
        raise Refuse(f"{counted}, and whether {show_span(x)}일 exceeds it depends on the count: no rule of the annex "
                     "states the days of a month")
    return lo


def _calendar_words(x: tuple, unit: str, rules: Rules) -> tuple[str, str | None] | None:
    """(value, unit) of a period whose upper end is a calendar ceiling; None where none binds (a later ceiling may
    have cut below it)."""
    cap = rules.calendar_cap
    if not cap or unit != "일" or x[1] != cap["lo"]:
        return None
    got = values.atom(cap["text"])
    rules.doubts.append(f"the upper end is the ceiling of {cap['text']}, which every calendar count of those months "
                        "puts below the days it cuts; no rule of the annex states the days of a month")
    if cap["lower"] is None:
        return str(got["value"]), got["unit"]
    return f"{show(cap['lower'])}일..{cap['text']}", None


RE_CAP_OF = re.compile(r"(?P<thing>[가-힣]{2,}?)의 (?:검사)?(?:수수료|과태료|과징금|부담금)(?:는|은) ")


def _of_other_rows(source: str, rules: Rules) -> bool:
    """"10㎥ 이상인 압력용기의 검사수수료는 … 25만원을 초과할 수 없다": a row of the annex is named, and the looked-up row is
    another one."""
    m = RE_CAP_OF.search(source)
    if not m or not rules.looked_labels:
        return False
    thing = m["thing"]
    cells = [c for tb in rules.table_record.get("tables", []) for c in tb.get("cells", [])]
    named = any(sq(k).startswith(thing) for c in cells for k in c.get("row_key") or [])
    return named and not any(thing in sq(x) for x in rules.looked_labels)


def _raise_on_grounds(r: dict) -> bool:
    """Is it the raise for circumstances of the case (`facts.aggravate`), and not the addition for several violations?"""
    return (r["kind"] == "aggravation" and r.get("scope") != "several violations"
            and r["params"].get("object") != "heaviest standard"
            and not re.search(r"합산|더하여|둘 ?이상", r.get("source", "")))


# the facts by which a case asks for a value other than the one of the table
ADJUSTED_BY = ("reduce", "aggravate", "combine", "combine_extra", "repetitions", "grounds", "round")


def _cap(x: tuple, unit: str, raised: bool, facts: dict, rules: Rules) -> tuple:
    """Ceilings of the annex: fixed ones on money always, on periods when the value was raised or combined; a
    statutory ceiling only when raised, and it has to be given. A ceiling with an open condition, or one only partly
    read, refuses where it could change the answer."""
    if raised:
        rules.check_read("cap")
    every = (rules.record or {}).get("rules", [])
    for i, r in enumerate(every):
        if r["kind"] == "cap" and (_of_other_rows(r.get("source", ""), rules)
                                   or rules.set_aside_cap(r.get("source", ""))
                                   or (calc_base.limit_of(r) or ("",))[0] == "base"):
            continue
        p, limit = r["params"], r.get("limit")
        if r["kind"] not in ("cap", "aggravation") or r["kind"] == "aggravation" and not (limit and raised):
            continue
        # the limit a partly read aggravation carries is also on record as a cap of its own, read in full
        if r["kind"] == "aggravation" and r.get("unparsed") and any(
                c["kind"] == "cap" and not c.get("unparsed") and c.get("applies_to") == i and c.get("limit") == limit
                for c in every):
            continue
        if p.get("part_cap"):                         # of each part, never of their sum
            top = _amount(p["part_cap"], unit, rules) if unit == "원" else None
            if top is not None and x[1] > top and top not in rules.part_quotes:
                raise Refuse(f"each part may not exceed {p['part_cap']} and whether this amount is of one part is not "
                             f"said: \"{r.get('source', '')[:160]}\"")
            continue
        if p.get("base_amount_cap"):                  # of a base amount, never of the amount charged
            top = _amount(p["base_amount_cap"], unit, rules) if unit == "원" else None
            if top is not None and x[1] > top:
                raise Refuse(f"the base amount may not exceed {p['base_amount_cap']}, and whether this is the base "
                             "amount or an amount worked out from it is not known")
            continue
        if p.get("times_period"):
            if raised and unit == "원":
                x = _cap_times_days(x, r, rules)
            continue
        if not limit and p.get("value"):             # a conditional ceiling of a model reading
            limit = {"kind": "fixed", "value": p["value"]}
        if not limit and p.get("ref"):
            limit = {"kind": "statutory_maximum", "ref": p["ref"]}
        if limit and (limit["kind"] == "sum_of_parts" or limit.get("value") == "sum of the separate standards"):
            continue                                 # `_combine` holds it to the separate standards together
        at = r.get("applies_to")
        of_raising = (p.get("object") == "가중" or at is not None and 0 <= at < len(every)
                      and every[at]["kind"] == "aggravation" or bool(RE_RAISE_WORDS.search(r.get("source", ""))))
        if r["kind"] == "cap" and of_raising and not raised:
            continue
        # the case denies a raise: the limit of that raise, and the limit its own record carries, limit nothing
        if facts.get("aggravate") is False and (
                _raise_on_grounds(r) or r["kind"] == "cap" and at is not None and 0 <= at < len(every)
                and _raise_on_grounds(every[at])
                or r["kind"] == "cap" and of_raising and facts.get("combine") != "heaviest"):
            continue
        # "X에도 불구하고 … N원을 초과하는 경우 … N원으로 한다": the whole sentence is the ceiling of N
        if r["kind"] == "cap" and limit and limit["kind"] == "fixed" and not r.get("unless") \
                and RE_ONLY_OVERRIDES.fullmatch(str(r.get("unparsed") or "")) \
                and (m := RE_CAPPED_AT.search(r.get("source", ""))) and sq(m[1]) == sq(limit["value"]):
            r = {**r, "unparsed": "", "conditions": [], "sets_aside": None, "origin": "pattern"}
        open_ = rules.state(r)
        if open_ is None:
            continue
        if limit and limit["kind"] == "reduction_at_most":
            if not facts.get("reduce"):
                continue                             # it bounds how far a value is reduced, not the value
            if not r.get("unparsed") and rules.unreduced is not None:
                x = _reduced_no_further(x, r, limit, rules)
                continue
        if limit and limit["kind"] not in ("fixed", "sum_of_parts") and not limit.get("ref"):
            raise Refuse(f"a ceiling of a kind that is not applied here: \"{r.get('source', '')[:160]}\"")
        fixed = bool(limit) and limit["kind"] == "fixed"
        kind_known = fixed and _limit_kind(limit["value"]) is not None
        top = None
        if kind_known and (unit == "원" or raised):
            top = _calendar_top(x, unit, limit["value"], raised, rules)
            top = _amount(limit["value"], unit, rules) if top is None else top
        on_subject = raised or unit == "원"
        # a limit no figure was read for, in the very sentence that reduces or raises, and the case asks for neither:
        # it cannot change the value of the table
        if not limit and not raised and not any(facts.get(k) for k in ADJUSTED_BY) \
                and any(x["kind"] in ("reduction", "aggravation") and sq(x.get("source", "")) == sq(r.get("source", ""))
                        for x in every):
            note = ("a limit of the sentence that reduces or raises is not read; the case states no ground for either: "
                    f"\"{r.get('source', '')[:200]}\"")
            if note not in rules.doubts:
                rules.doubts.append(note)
            continue
        if not limit or fixed and not kind_known:             # no usable limit: never skipped
            if on_subject:
                raise rules.partial({**r, "unparsed": r.get("unparsed") or "no usable limit"})
            continue
        if r.get("unparsed"):
            if raised or unit == "원" and top is not None and x[1] > top:
                raise rules.partial(r)
            if top is not None:
                rules.open_caps.append(_left_open(r, [f"partly read: {r['unparsed']}"]))
            continue
        if fixed:
            if not on_subject:
                continue
            if top is None:                                   # a ceiling on another kind of quantity
                if raised:
                    raise Refuse(f"the cap '{limit['value']}' cannot be read in {unit}")
                continue
        else:
            if not raised:
                continue
            given = number(facts["ceiling"]) if "ceiling" in facts else None
            got = rules.looked_up(limit["ref"], unit)
            top = given if given is not None else got[0]
            if top is None:
                if open_:
                    raise rules.undecided({**r, "kind": "cap"}, open_)
                raise NeedsCeiling(limit["ref"], got[3])
            rules.note_ceiling(limit["ref"], unit, given, got)
        if x[1] <= top:                                       # it changes nothing
            if open_:
                rules.open_caps.append(_left_open(r, open_))
            elif not fixed:
                rules.use(r)
            continue
        if open_:
            raise rules.undecided({**r, "kind": "cap"}, open_)
        if r["kind"] == "cap" and not r.get("items") and (named := calc_base.own_items(r.get("source", ""))) \
                and rules.among(" 및 ".join(named)) is not True:
            raise Refuse(f"the ceiling names items of the annex ({', '.join(named)}) and the record holds none: whether "
                         f"it limits this row is not decided: \"{r.get('source', '')[:200]}\"")
        rules.use(r)
        x = (min(x[0], top), min(x[1], top))
    return x


def _reduced_no_further(x: tuple, r: dict, limit: dict, rules: Rules) -> tuple:
    """`x` under a limit on how much all reductions may take ("감경의 범위는 … 2분의 1을 넘을 수 없다"). A reduction
    within it is left as it is; a larger one is cut back where it is of the item the limit stands in, and else
    refused: whether the limit of one item binds the reduction of another is not said."""
    least = rules.unreduced[0] * (1 - number(limit["value"]))
    if x[0] >= least:
        return x
    path = list(r.get("path") or [])
    if any(list(a.get("path") or [])[:len(path)] != path for a in rules.applied_records if a["kind"] == "reduction"):
        raise Refuse("the annex limits how much reductions may take, and whether that limit binds the reduction of "
                     f"another item is not said: \"{r.get('source', '')[:200]}\"")
    rules.use(r)
    return least, max(x[1], least)


def _cap_times_days(x: tuple, r: dict, rules: Rules) -> tuple:
    """A raised charge is held to a number of days of the amount for one day ("6개월(180일)에 … 1일에 해당하는 과징금의
    금액을 곱한 금액"). Where that amount is not the looked-up one, the ceiling is named and not applied."""
    open_ = rules.state(r)
    if open_ is None:
        return x
    if r.get("unparsed"):
        raise rules.partial(r)
    p = r["params"]
    days = re.fullmatch(r"(\d+)일", sq(p.get("days") or p["times_period"]))
    if days and rules.daily is not None and not open_:
        top = number(days[1]) * rules.daily
        if x[1] > top:
            rules.use(r)
            return min(x[0], top), top
        return x
    said = f"the charge may not exceed {p['times_period']} times the amount for one day"
    rules.found_grounds.append({"source": r.get("source", ""), "why": said + ", which is not applied"})
    rules.doubts.append(said + "; check the raised amount against it")
    return x


def mandatory(r: dict) -> bool:
    """Does the sentence raise by its own force? Then the bare standard is not one of the outcomes."""
    return r.get("modality") == "must" and not RE_MAY_RAISE.search(r.get("source", ""))


def _months(value: str, unit: str) -> tuple:
    """A period of an Act as (number, "개월" or "일")."""
    x = number(value)
    return (x * 12, "개월") if unit == "년" else (x, unit)


def _act_rows(rules: Rules) -> list:
    """The annex_ceilings rows of the Act for the looked-up sanction: one per legal-basis cell of its rows, else the
    one article the annex cites for all ("*"). A row that is missing stands as None."""
    rows = {ref: r for (ref, kind), r in (rules.ceilings or {}).items() if kind == statute.SANCTION}
    if not rows:
        return []
    got = [rows.get(statute.text_key(t)) for t in rules.basis or []]
    return got or [rows.get("*")]


def _act_ceiling(x: tuple, unit: str, rules: Rules, calendar: bool = True) -> tuple:
    """(lower, upper) of a suspension held to the maximum the Act states for it. An upper bound that is None (open)
    gets the maximum. Where the provision is not certain, nothing is applied and the candidates are named."""
    if unit not in ("개월", "일"):
        return x
    rows = _act_rows(rules)
    if not rows:
        _unread_maximum(rules, "no annex_ceilings run is given" if rules.ceilings is None else
                        "the annex names no legal basis the Act could be read from")
        return x
    found = [r for r in rows if r and r["status"] == "resolved"]
    maxima = {_months(r["value"], r["unit"]) for r in found}
    if len(found) < len(rows) or len(maxima) != 1:
        listed = sorted({f"{c['provision']} {_stated(c)}" for r in rows if r for c in r.get("candidates", [])})
        least = min((_months(c["value"], c["unit"]) for r in rows if r for c in r.get("candidates", [])
                     if c.get("value")), default=None, key=lambda m: m[0] * (30 if m[1] == "개월" else 1))
        over = least is not None and (x[1] is None or x[1] > least[0] * _per(least[1], unit, 28))
        _checked(x, unit, rows, rules)
        if all(r and r.get("reason_code") == "no_limit" for r in rows):
            pass                        # read, and the Act sets no limit: nothing was left unchecked
        elif over or x[1] is None or not (listed and all(r and r["status"] in ("resolved", "per_provision")
                                                          for r in rows)):
            why = sorted({r["reason"] if r else "the legal basis of the looked-up row was not found among those read"
                          for r in rows if not r or r["status"] == "refused"})
            _unread_maximum(rules, "; ".join(why + listed[:8]) or "the rows state different maxima")
        return x
    value, of = maxima.pop()
    row = found[0]
    if of == unit:
        top = value
    else:
        if x[1] is not None and x[1] <= value * _per(of, unit, 28):
            _checked(x, unit, rows, rules)
            return x
        try:
            top = value * _per(of, unit, rules.month_days())
        except Refuse:
            lo, hi = calendar_days(int(value)) if value.denominator == 1 else (0, 0)
            if calendar and unit == "일" and lo and not rules.of("unit_conversion") \
                    and (x[1] is None or x[1] > hi) and (x[0] <= lo or x[0] > hi):
                c = row["candidates"][0]
                rules.used_ceilings.append({"ref": row["ref"], "value": show(value), "unit": of, "source": "act",
                                            "looked_up": show(value), "differs": False, "uid": c["uid"],
                                            "sentence": c["sentence"]})
                rules.calendar_cap = {"text": f"{show(value)}{of}", "lo": lo, "lower": x[0] if x[0] <= lo else None}
                return min(x[0], lo), Fraction(lo)
            rules.found_grounds.append({"source": row["sentence"], "why": f"the Act allows at most {show(value)}{of} "
                                        f"and the answer is in {unit}; the days of a month are not stated"})
            return x
    if x[1] is not None and x[1] <= top:
        _checked(x, unit, rows, rules)
        return x
    c = row["candidates"][0]
    # what the annex gives without the Act's limit is said beside the answer
    alone = f"{show(x[0])}.." if x[1] is None else show_span(x)
    rules.used_ceilings.append({"ref": row["ref"], "value": show(top), "unit": unit, "source": "act",
                                "looked_up": show(top), "differs": False, "uid": c["uid"], "sentence": c["sentence"],
                                "cut_from": alone})
    rules.doubts += [d for d in row["doubts"] if d not in rules.doubts]
    note = (f"the annex alone gives {alone}{unit}; the Act ({row['ref']}) allows at most {show(value)}{of}, and the "
            f"answer is cut to it: \"{c['sentence']}\"")
    if x[0] <= top and note not in rules.doubts:     # wholly above the limit: the note below says both
        rules.doubts.append(note)
    if x[0] > top:
        rules.doubts.append(f"the annex goes above the {show(value)}{of} the Act allows: {show_span((x[0], x[1] or x[0]))}"
                            f"{unit} is cut to the maximum")
    return min(x[0], top), top


def _checked(x: tuple, unit: str, rows: list, rules: Rules) -> None:
    """Records the maxima of the Act that a suspension was held against and lies within, so that the answer does not
    read the same as one for which no maximum is known. Only where every row was read and the upper end is within
    every amount it states: where the provision is not certain, that is every candidate."""
    if x[1] is None or not all(r and r["status"] in ("resolved", "per_provision") and r.get("candidates") for r in rows):
        return
    found = [(r, c) for r in rows for c in r["candidates"]]
    if not all(c.get("value") and not c.get("formula") and c["unit"] in ("년", "개월", "월", "일") for _, c in found):
        return
    held = [_months(c["value"], c["unit"]) for _, c in found]
    if not all(x[1] <= value * _per(of, unit, 28) for value, of in held):
        return
    for (row, c), (value, of) in zip(found, held):
        entry = {"ref": row["ref"], "provision": c.get("provision"), "value": show(value), "unit": of, "source": "act",
                 "uid": c.get("uid"), "sentence": c.get("sentence"), "doubts": row.get("doubts", [])}
        said = (entry["uid"], entry["value"], entry["unit"])
        if all((e["uid"], e["value"], e["unit"]) != said for e in rules.checked_ceilings):   # one per sentence
            rules.checked_ceilings.append(entry)


def _unread_maximum(rules: Rules, why: str) -> None:
    """The answer says that no maximum of the Act was applied to it, so that it is not taken as checked."""
    if "ceiling" not in rules.facts:
        rules.found_grounds.append({
            "source": f"{rules.annex}: {why}",
            "why": "the maximum of the Act for this suspension is not certain; it is not applied"})


# "도매시장법인등에는 1억원 이하, 중도매인에게는 1천만원 이하": each maximum for its own kind of person
RE_ADDRESSED = re.compile(r"(?<![가-힣])(?P<who>[가-힣ㆍ]{2,})(?:에게는|에는|의 경우에는)\s?"
                          r"(?P<amount>\d[\d,]*(?: ?[십백천]?[만억])*[십백천]?원)\s?(?:이하|을 초과하지)")
# words that name nobody by themselves
NOBODY = ("경우", "사람", "법인", "개인")


def _addressed(amounts: list, named: str) -> tuple | None:
    """(candidate, maximum) where the sentence ties every maximum to a named addressee and the query or the section
    of the table names exactly one of them."""
    sentence = amounts[0][0].get("sentence") or ""
    tied = {}
    for m in RE_ADDRESSED.finditer(sentence):
        got = values.atom(sq(m["amount"]))
        if got and got["type"] == "money":
            tied[m["who"]] = number(got["value"])
    if len(tied) < 2 or set(tied) & set(NOBODY) or set(tied.values()) != {v for _, v in amounts} \
            or re.search("제외|아닌|외의", named):
        return None
    hit = [who for who in tied if re.search(rf"(?<![가-힣]){re.escape(who.removesuffix('등'))}등?"
                                            r"(?:의|인|은|는|에|에게)?(?![가-힣])", named)]
    if len(hit) != 1:
        return None
    return next(((c, v) for c, v in amounts if v == tied[hit[0]]), None)


def _act_money(x: tuple, rules: Rules, certain: bool, named: str = "") -> tuple:
    """An amount of money held against the maxima the Act states for the articles the annex names, as a suspension is:
    one within every amount stated is recorded as checked; above the one maximum of the provision it is cut to it,
    where the query is one charge (`certain`); else the maxima are named and none is applied."""
    used = {c["ref"] for c in rules.used_ceilings}
    for (ref, kind), row in sorted((rules.ceilings or {}).items()):
        if kind not in statute.MONEY or row["status"] == "refused" or ref in used or x[1] is None:
            continue
        cands = row.get("candidates") or []
        top, _, found, _ = rules.looked_up(ref, "원")   # the one maximum, where the row's legal basis picks it
        if top is not None:
            cands, amounts = [found], [(found, top)]
        else:
            amounts = [(c, Fraction(c["value"])) for c in cands
                       if c.get("value") and c.get("unit") == "원" and not c.get("formula")]
        if top is None and len(amounts) > 1 and (one := _addressed(amounts, named)):
            found, top = one
            cands, amounts = [found], [one]
        if not amounts:
            rules.found_grounds.append({"source": row.get("sentence") or (cands[0]["sentence"] if cands else ref),
                                        "why": f"the maximum of {ref} is not an amount; it is not checked"})
        elif x[1] <= min(v for _, v in amounts):
            if len(amounts) == len(cands):
                for c, v in amounts:
                    entry = {"ref": ref, "provision": c.get("provision"), "value": show(v), "unit": "원",
                             "source": "act", "uid": c.get("uid"), "sentence": c.get("sentence"),
                             "doubts": row.get("doubts", [])}
                    said = (entry["uid"], entry["value"], entry["unit"])
                    if all((e["uid"], e["value"], e["unit"]) != said for e in rules.checked_ceilings):
                        rules.checked_ceilings.append(entry)
        elif certain and top is not None:
            c = found
            rules.used_ceilings.append({"ref": ref, "value": show(top), "unit": "원", "source": "act",
                                        "looked_up": show(top), "differs": False, "uid": c.get("uid"),
                                        "sentence": c.get("sentence")})
            rules.doubts += [d for d in row.get("doubts", []) if d not in rules.doubts]
            rules.doubts.append(f"the amount of the annex ({show_span(x)}원) is above the maximum of {ref}; it is cut")
            x = (min(x[0], top), top)
        else:
            listed = ", ".join(sorted({f"{show(v)}원" for _, v in amounts}, key=lambda s: int(Fraction(s[:-1]))))
            rules.found_grounds.append({
                "source": amounts[0][0].get("sentence") or ref,
                "why": f"the answer is above a maximum of {ref} ({listed}); which one applies to this case is not "
                       "certain and none is applied"})
    return x


# the sentences not read in full that can change an answer, by what they speak of; the first that fits names them
RE_BEARING = (
    ("maximum", re.compile(r"상한|한도(?!액을 정)|넘을 수 없|초과할 수 없|넘지 (?:못|않|아니)|초과하지 (?:못|않|아니)"
                           r"|(?:넘|초과)(?:는|하는|할|한) ?(?:경우|때)[^.]{0,60}?(?:으로|로) (?:한다|본다)")),
    ("exclusion", re.compile(r"제외|적용하지 (?:아니|않)|(?:감경|가중|부과|처분)하지 (?:아니|않)|면제|줄여서는 안|할 수 없다")),
    ("floor", re.compile(TOPICS["floor"] + r"|하한|미달하")),
    ("adjustment", re.compile(r"감경|경감|가중(?!평균)|줄[이여일]|늘[리려릴]")),
    ("several violations", re.compile(TOPICS["sum_of_several"] + "|" + TOPICS["heaviest"])),
    ("rounding", re.compile(TOPICS["rounding"])),
)


def _bearing(rules: Rules, facts: dict, several: bool, constants: list) -> list[dict]:
    """The unread sentences that can bear on this answer: a maximum, an exclusion or a floor always; an adjustment
    unless the query says there is none; several violations and rounding only where the query has more than one lookup
    or asks to combine or round. A sentence quoted by the computation was used and is not named."""
    quotes = [sq(c["quote"]) for c in constants if c.get("quote")]
    none = facts.get("reduce") is False and facts.get("aggravate") is False
    out: list[dict] = []
    for text in rules.unread():
        if any(q in sq(text) for q in quotes):
            continue
        topic = next((t for t, words in RE_BEARING if words.search(text)), None)
        if topic is None or topic == "adjustment" and none or topic == "several violations" and not several \
                or topic == "rounding" and not facts.get("round"):
            continue
        out.append({"topic": topic, "text": text})
    return out


def _unread_money(rules: Rules) -> None:
    """An amount of money under a maximum the annex names by article and that was not read."""
    if "ceiling" in rules.facts:
        return
    for (ref, kind), r in sorted((rules.ceilings or {}).items()):
        if kind in statute.MONEY and r["status"] == "refused" and r.get("reason_code") != "not_a_sanction":
            rules.found_grounds.append({
                "source": f"{rules.annex}: {ref}: {r['reason']}",
                "why": "the maximum of the Act for this amount was not read; it is not checked"})


def _per(of: str, unit: str, month_days) -> Fraction:
    """One `of` in `unit`."""
    if of == unit:
        return Fraction(1)
    return Fraction(month_days) if of == "개월" else 1 / Fraction(month_days)


def _set_aside(rules: Rules, kinds: list, out: dict) -> list:
    """The indices of the standards that are combined: a warning that a rule only adds beside the rest
    (added_sanction) is taken out and named in `added_sanctions`."""
    every = list(range(len(kinds)))
    for r in rules.of("added_sanction"):
        p = r["params"]
        word = sq(p.get("sanction", ""))
        rest = [i for i in every if kinds[i] != word]
        if not word or word not in sq(p.get("included", "")) or not rest or len(rest) == len(kinds):
            continue
        if r.get("unparsed"):
            raise rules.partial(r)
        if any(c.get("text") for c in r.get("unless") or []):
            raise rules.partial({**r, "unparsed": "it has an exception"})
        rules.use(r)
        out["added_sanctions"] = [{"sanction": p["sanction"], "modality": r.get("modality"), "source": r.get("source")}]
        rules.actions = [rules.actions[i] for i in rest]
        return rest
    return every


def _band(labels: list) -> str:
    """The words of a row without its mark, figures and bounds: two bands of one measure read alike."""
    text = re.sub(r"^\s*[가-힣]\.|^\s*\d+[.)]", "", str(labels[-1]) if labels else "")
    return re.sub(r"[\d,.]+|[천만억조]|이상|이하|미만|초과|\s", "", text)


def _longer_of_two(parts: list, units: list, periods: list, kinds: list, facts: dict, rules: Rules) -> int | None:
    """"The whole suspension alone where it is at least as long as the partial one, else both, the partial one by what
    goes beyond" (`longer_and_excess`). None where the annex has no such sentence for the case; the index of the whole
    one where it stands alone; every other case of such a sentence is refused, never answered past it."""
    records = [r for r in rules.of("sum_of_several") if r["params"].get("mode") == "longer_and_excess"
               and rules.state({**r, "unparsed": ""}) is not None]
    if not records:
        return None
    r = records[0]
    refused = Refuse("the annex orders the longer of two measures and the excess of the other, which is read only for "
                     f"a whole suspension at least as long as a partial one: \"{r.get('source', '')[:220]}\"")
    lengths = []                             # (length, unit) of each: the number itself, or the period beside words
    for v, unit, period in zip(parts, units, periods):
        if not isinstance(v, str):
            lengths.append((v[0], unit) if v[0] == v[1] else None)
        else:
            m = re.fullmatch(r"(\d+)(개월|일)", period or "")
            lengths.append((Fraction(m[1]), m[2]) if m else None)
    if len(records) != 1 or len(parts) != 2 or r.get("conditions") or r.get("unless") or None in lengths \
            or len({unit for _, unit in lengths}) != 1 or lengths[0][1] not in ("개월", "일") \
            or "전부" not in r["params"].get("first", "") or "일부" not in r["params"].get("second", "") \
            or any(facts.get(k) for k in ("reduce", "aggravate", "combine_extra", "round", "repetitions")):
        raise refused
    whole = [i for i, k in enumerate(kinds) if "전부" in k and "일부" not in k]
    partly = [i for i, k in enumerate(kinds) if "일부" in k and "전부" not in k]
    if len(whole) != 1 or len(partly) != 1 or lengths[whole[0]][0] < lengths[partly[0]][0]:
        raise refused
    rules.use(r)
    rules.doubts.append("only the whole suspension is ordered: it is at least as long as the partial one, each taken "
                        "as the period of its own row")
    return whole[0]


def _combine(how: str, parts: list, facts: dict, rules: Rules) -> tuple:
    """The looked-up values of several violations (two or more)."""
    total = (sum((x[0] for x in parts), Fraction(0)), sum((x[1] for x in parts), Fraction(0)))
    if how == "sum" and not rules.of("sum_of_several") and any(
            r["params"].get("fraction_of") == "each other standard" and r["params"].get("mode") == "add"
            and "합산" in r.get("source", "") for r in rules.of("aggravation")):
        how = "heaviest"                        # "…에 나머지 처분기준의 각 2분의 1을 합산": the heaviest and a share of the others
        facts = {**facts, "combine_extra": True}
        rules.doubts.append("the sum the annex names is the heaviest standard and a share of each other one")
    if how == "sum":
        rules.check_read("sum_of_several")
        added = rules.usable("sum_of_several")
        # "나머지 처분기준의 각 2분의 1을 합산": the others are added by a share, which the record of a sum does not hold
        if shared := next((r for r in added if RE_SHARE_SUMMED.search(r.get("source", ""))), None):
            raise Refuse(f"the sentence adds a share of the others, not their whole: \"{shared['source'][:160]}\"")
        if apart := next((r for r in added if r["params"].get("how") == "separately" or not r["params"].get("how")
                          and "summed" not in (r["params"].get("mode") or "summed")), None):
            raise Refuse(f"the sentence does not say that the standards are added: \"{apart.get('source', '')[:200]}\"")
        both = next((r for r in added if any("같이 발생" in c.get("text", "") for c in r.get("conditions") or [])), None)
        if both and len(bands := [_band(labels) for _, _, labels in rules.item_rows]) != len(set(bands)):
            raise Refuse("two of the looked-up rows are bands of one measure, and the sentence adds what happens "
                         f"together: \"{both.get('source', '')[:200]}\"")
        rules.one("sum_of_several", added, lambda r: "sum")
        return total
    if how != "heaviest":
        raise Refuse(f"unknown way to combine: {how!r}")
    rules.check_read("heaviest")
    top = (max(x[0] for x in parts), max(x[1] for x in parts))
    whole = [x[1] for x, k in zip(parts, rules.kinds) if "전부" in k]
    partly = [x[1] for x, k in zip(parts, rules.kinds) if "일부" in k]
    if whole and partly and max(partly) > max(whole):
        raise Refuse("a suspension of a part is longer than one of the whole: which of them is the heavier is not said")
    heaviest = rules.usable("heaviest")

    def of_heaviest(r):
        return (_states_fraction(r) and r["params"].get("object") == "heaviest standard"
                and r["params"].get("fraction_of", "heaviest standard") == "heaviest standard")

    def of_others(r):
        return (r["params"].get("object") == "heaviest standard" and r["params"].get("mode") in ADDITIONS
                and r["params"].get("fraction_of") == "each other standard" and bool(r["params"].get("fraction")))

    def of_lighter(r):
        return (r["params"].get("object") == "heaviest standard" and r["params"].get("mode") in ADDITIONS
                and r["params"].get("fraction_of") == "lighter standard" and bool(r["params"].get("fraction")))

    def of_each(r):
        return (r["params"].get("object") == "heaviest standard" and r["params"].get("mode") == "up_to"
                and r["params"].get("fraction_of") == "each standard" and bool(r["params"].get("fraction")))

    def about_heaviest(r):
        if among := r["params"].get("among"):          # "둘 이상의 기준이 동일한 업무정지인 경우" of the standards combined
            same = sum(covers(sq(among), k) for k in rules.kinds)
            if same < 2:
                return False
            if same < len(rules.kinds):
                raise Refuse(f"an addition for standards of {among} and standards of other kinds together is not read")
        return r["params"].get("object") == "heaviest standard" or (r.get("scope") or "").startswith("several")
    more = rules.usable("aggravation", about_heaviest)
    if other := next((r for r in more if not (of_heaviest(r) or of_others(r) or of_each(r) or of_lighter(r) and len(parts) == 2)),
                     None):
        unsaid = "which amount is the base of the addition is not said: " \
            if str(other["params"].get("object", "")).startswith("one ") else ""
        raise Refuse(f"an addition to the heaviest standard is not applied: {unsaid}"
                     f"\"{other.get('source', '')[:160]}\"")
    if not more and facts.get("combine_extra") and rules.unsettled:
        raise rules.not_settled()
    if not heaviest and not more and rules.unsettled:
        raise rules.not_settled()
    if not more:
        if not heaviest or facts.get("combine_extra") and not rules.denied:
            raise rules.missing("heaviest" if not heaviest else "addition to the heaviest standard")
        for r in heaviest:
            rules.use(r)
        return top
    kinds = {("lighter" if of_lighter(r) else "others" if of_others(r) else "each" if of_each(r) else "heaviest",
              r["params"].get("mode") == "add" and not of_heaviest(r)) for r in more}
    if len(kinds) > 1:
        raise Refuse("the aggravation rules of the annex disagree; say which ground holds")
    f = rules.fraction("aggravation", more, None)
    for r in heaviest:
        rules.use(r)
    base, fixed = kinds.pop()
    if f and not (base != "heaviest" and fixed) and all(map(mandatory, more)):
        rules.open_below = True
    if base == "each":                  # "각각의 처분기준의 2분의 1 범위": is the heaviest one of "each"?
        without = _not_above_sum(top[1] + f * (total[1] - top[1]), total[1], rules)
        with_it = _not_above_sum(top[1] + f * total[1], total[1], rules)
        if without == with_it:
            return top[0], without
        words = "the heaviest standard is one of the \"each standard\" a share of which is added"
        got = rules.said(words)
        if got is None:
            got = rules.assume.get(key_of(words))
        if got is None:
            raise Branch(key_of(words), words, more[0].get("source", ""))
        return top[0], with_it if got else without
    if base == "lighter":               # of two violations only
        low, high = min(x[0] for x in parts), min(x[1] for x in parts)
        return top[0] + (f * low if fixed else 0), _not_above_sum(top[1] + f * high, total[1], rules)
    if base == "others":                          # the heaviest, plus that fraction of every other one, or up to it
        return top[0] + (f * (total[0] - top[0]) if fixed else 0), _not_above_sum(top[1] + f * (total[1] - top[1]), total[1], rules)
    return top[0], _not_above_sum(top[1] * (1 + f), total[1], rules)


# a sentence by which a result may not exceed the separate standards together: the sum is what the limit is, not the
# thing limited ("합산한 기간은 6개월을 넘을 수 없다" limits the sum and states none)
RE_SUM_LIMIT = re.compile(
    r"(?:합산|합|더)(?:한|하여 산정한)(?: ?(?:총 ?)?(?:기간|금액|처분 ?기간|처분 ?기준|기준|부과 ?금액|과징금(?: 금액)?|과태료(?: 금액)?|범위))"
    r"(?: ?또는 ?(?:기간|금액))?(?: ?\([^()]*(?:\([^()]*\))?[^()]*\))?(?! ?[은는])[^.]{0,30}?"
    r"(?:넘지|넘을 수 ?없|초과할 수 ?없|초과하지|초과해서는|이내|이하|한도)|"
    r"(?:합산|합|더)한 ?범위에서")


def _sum_is_stated(rules: Rules) -> bool:
    """Does a sentence of the annex bound a result by the sum of the separate standards?"""
    record = rules.record or {}
    every = record.get("rules", [])
    if any((r.get("limit") or {}).get("kind") == "sum_of_parts" for r in every):
        return True
    said = [r.get("source", "") for r in every]
    said += [s.get("text", "") for s in record.get("segments", [])] + list(rules.paragraphs)
    return any(RE_SUM_LIMIT.search(s) for s in said)


def _not_above_sum(high: Fraction, together: Fraction, rules: Rules) -> Fraction:
    """`high`, held to the sum of the separate standards only where the annex states that limit. The calculator adds no
    limit of its own: a result above the sum is named."""
    if high <= together:
        return high
    if _sum_is_stated(rules):
        return together
    rules.doubts.append(f"the result is above the separate standards together ({rules.sum_said or show(together)}); no "
                        "sentence of the annex states that sum as a limit, so it is not held to it")
    return high


def _sum_said(parts: list, units: list) -> str:
    """The separate standards added up: one number where they share a unit, else the terms."""
    if any(isinstance(v, str) or v[1] is None for v in parts):
        return ""
    if len(set(units)) == 1:
        return show_span((sum(x[0] for x in parts), sum(x[1] for x in parts))) + (units[0] or "")
    return " + ".join(show_span(v) + (u or "") for v, u in zip(parts, units))


def _words(v) -> str:
    return v if isinstance(v, str) else show_span(v)


def _scalar_duration(v: dict):
    """(value, unit) of a suspension looked up as months and days; a Refuse if both are set."""
    if v["day"] == (0, 0):
        return v["mo"], "개월"
    if v["mo"] == (0, 0):
        return v["day"], "일"
    return Refuse("the period has months and days; say how many days a month counts"), None


def _words_of(x) -> str:
    if isinstance(x, dict):
        return str(x.get("given", x.get("value", x.get("unstated", x))))
    return json.dumps(x, ensure_ascii=False) if isinstance(x, list) else str(x)


def _eithers(x, path: tuple = ()):
    """(path, node) of every {"either": [...]} in a query."""
    if isinstance(x, dict) and "either" in x:
        yield path, x
    elif isinstance(x, (dict, list)):
        for k, v in x.items() if isinstance(x, dict) else enumerate(x):
            yield from _eithers(v, (*path, k))


def _unknowns(query: dict) -> list[tuple]:
    """[(key, [(words, holds, value)])] of what the query says is not known."""
    facts = query.get("facts") if isinstance(query.get("facts"), dict) else {}
    out = [(name, [(words, True, True), (words, False, False)])
           for name, words in TRISTATE.items() if facts.get(name) == UNKNOWN]
    offence = facts.get("offence")
    if isinstance(offence, dict):
        for i, p in enumerate(offence.get("priors", [])):
            open_ = [k for k in ("years_ago", "counts") if p.get(k) == UNKNOWN]
            if not open_:
                continue
            if offence.get("count") != UNKNOWN:
                raise Refuse("an earlier disposition is not known: give the offence count as \"unknown\"")
            words = f"earlier disposition {i + 1} (offence {p.get('ordinal', 1)}) " + " and ".join(
                {"years_ago": "falls within the repeat window", "counts": "counts as the same violation"}[k]
                for k in open_)
            out.append((f"prior{i}", [(words, True, True), (words, False, False)]))
    for n, (path, node) in enumerate(_eithers(query)):
        choices = node.get("either")
        if not path or not isinstance(choices, list) or len(choices) < 2 or any(True for _ in _eithers(choices)):
            raise Refuse('{"either": [...], "name": "..."} stands for one value of the query and lists two or more, '
                         'none of them another "either"')
        name = node.get("name") or f"value {n + 1}"
        out.append((f"either{n}", [(f"{name} is {_words_of(x)}", True, i) for i, x in enumerate(choices)]))
    return out


def _patched(query: dict, filled: dict) -> dict:
    """The query with the unknown facts of one outcome filled in."""
    places = list(_eithers(query))
    if places:
        query = json.loads(json.dumps(query))
        for n, (path, node) in enumerate(places):
            at = query
            for k in path[:-1]:
                at = at[k]
            at[path[-1]] = node["either"][filled[f"either{n}"]]
    facts = dict(query.get("facts") or {})
    facts.update({k: v for k, v in filled.items() if k in TRISTATE})
    offence = facts.get("offence")
    if isinstance(offence, dict):
        priors = []
        for i, p in enumerate(offence.get("priors", [])):
            holds = filled.get(f"prior{i}")
            if holds is False or p.get("counts") is False:
                continue
            if holds and p.get("years_ago") == UNKNOWN:
                p = {**p, "years_ago": "0"}
            priors.append(p)
        facts["offence"] = {**offence, "priors": priors}
    return {**query, "facts": facts}


def _cell_run(block: dict) -> str:
    """The cells of a table in reading order, each once, with a mark at every break between two."""
    rows, first = block.get("rows") or [], block.get("anchor") or []
    return "\0".join(sq(str(v)) for i, row in enumerate(rows) for j, v in enumerate(row)
                     if str(v).strip() and (i >= len(first) or j >= len(first[i]) or first[i][j]))


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, (dict, list)):
        for v in x.values() if isinstance(x, dict) else x:
            yield from _strings(v)


def _money_only(query: dict) -> bool:
    """Every lookup of the query is an amount of money."""
    more = query.get("b")
    more = more if isinstance(more, list) else [more]
    return query.get("unit") == "원" and all(isinstance(x, dict) and x.get("unit", "원") == "원" for x in more)


def _paragraphs(text: dict | None) -> list:
    return [b["text"] for b in (text or {}).get("blocks", []) if b.get("t") == "p"]


def _solve(query: dict, record: dict | None, rule_record: dict | None = None, rules_given: bool = False,
           ceilings: dict | None = None, text: dict | None = None) -> dict:
    """The answer to one query; `record` is the annex_tables record of its annex, `rule_record` the annex_rules one,
    `ceilings` the annex_ceilings rows of the annex by (ref, kind)."""
    leaves: list[tuple] = []
    paragraphs = _paragraphs(text)
    raw = list(_strings([(text or {}).get("blocks"), record]))
    texts = [sq(s) for s in raw]
    texts += [t for s in raw for t in calc_expr.after_item_numbers(s)]
    texts += [_cell_run(b) for b in (text or {}).get("blocks", []) if b.get("t") == "tbl"]
    lines = _lines(record, text)
    consumed: set = set()

    def room() -> None:
        if len(leaves) >= MOST_LEAVES:
            raise Refuse(f"the answer depends on more conditions than {MOST_LEAVES} outcomes hold")

    month: int | None = None

    def explore(assume: dict, asked: list, filled: dict) -> None:
        out = {**_empty(query), "status": "refused", "value": None, "unit": None, "reason": None, "applied": [],
               "open_caps": [], "ruled_out": []}
        rules = Rules(rule_record, rules_given)
        try:
            q = _patched(query, filled) if filled else query
            rules = Rules(rule_record, rules_given, q.get("facts"), assume, ceilings, consumed)
            rules.texts, rules.paragraphs, rules.annex = texts, paragraphs, q.get("annex") or ""
            rules.lines = lines
            rules.month = month
            out["unread_rules"] = len(rules.unread())
            if record is None:
                raise Refuse("annex not in the tables")
            _answer(q, record, rules, out)
        except Branch as b:
            key, words, source = b.args
            if key in assume:
                raise Refuse(f"the condition \"{words[:80]}\" cannot be decided") from None
            room()
            for holds in (True, False):
                item = {"id": id_of(key), "condition": words, "source": source, "holds": holds}
                explore({**assume, key: holds}, [*asked, item], filled)
            return
        except Refuse as e:
            why = str(e)
            if "partly read" in why:
                why = "; ".join([why, *rules.lost(why)])
            out.update(status="refused", value=None, unit=None, reason=why,
                       needs_ceiling=getattr(e, "ref", None), unadjusted=[], otherwise=None)
            if isinstance(e, NotSettled):
                out["not_settled"] = why
            if isinstance(e, NotRead):
                out["not_read"] = why
        out["applied"] = sorted(rules.applied, key=lambda r: (r["kind"], r["source"]))
        if out["status"] != "refused":
            out["open_grounds"] = out["open_grounds"] + [g for g in rules.found_grounds
                                                         if g not in out["open_grounds"]]
            out["review_candidate"] = out["review_candidate"] or bool(rules.found_grounds)
        if out["status"] != "refused":
            out["row_conditions"] = rules.row_open
            out["open_caps"], out["ruled_out"] = rules.open_caps, rules.ruled_out
            out["ceilings"] = rules.used_ceilings
            out["checked_ceilings"] = rules.checked_ceilings
            out["doubts"] = sorted(set(out["doubts"]) | set(rules.doubts)
                                  | {f"a sentence applied although partly read: {x}" for x in rules.lost()})
            out["review_candidate"] = out["review_candidate"] or bool(rules.doubts or out["unadjusted"]) \
                or any(c["differs"] for c in rules.used_ceilings)
            out["doubts"] = sorted(set(out["doubts"]) | set(rules.weighed))
        leaves.append((asked, out))

    def facts_first(open_: list, asked: list, filled: dict) -> None:
        if not open_:
            explore({}, asked, filled)
            return
        (key, choices), rest = open_[0], open_[1:]
        for words, holds, value in choices:
            room()
            item = {"id": id_of(key), "condition": words, "source": "the query says this is not known",
                    "holds": holds, **({"choice": value, "of": len(choices)} if key.startswith("either") else {})}
            facts_first(rest, [*asked, item], {**filled, key: value})

    try:
        stated = query.get("facts") if isinstance(query.get("facts"), dict) else {}
        if unknown := sorted(set(stated) - FACTS):
            raise Refuse(f"the query states facts no rule reads: {', '.join(unknown)}")
        query = calc_query.normalise(query)
        unknowns = _unknowns(query)

        def whole(days: int | None) -> dict:
            nonlocal month
            month = days
            leaves.clear()
            facts_first(unknowns, [], {})
            return _on_row(_all_read(_together(leaves), stated, consumed, rule_record, paragraphs, query))
        try:
            return whole(None)
        except NeedsMonth:
            tried = []
            for days in MONTHS:
                try:
                    tried.append(whole(days))
                except Refuse:
                    break
            if len(tried) == len(MONTHS) and len({_outcome(x) for x in tried}) == 1 and tried[0]["status"] != "refused":
                got = tried[0]
                return {**got, "doubts": sorted({*got["doubts"], SAME_EVERY_MONTH}), "review_candidate": True}
            return whole(0)
    except Refuse as e:
        return {**{k: v for k, v in (leaves[0][1] if leaves else _empty(query)).items() if k != "row_conditions"},
                "status": "refused", "value": None, "unit": None,
                "reason": str(e), "applied": [], "open_caps": [], "ruled_out": [], "unadjusted": [], "cases": [],
                "otherwise": None}


def answer(query: dict, record: dict | None, rule_record: dict | None = None, rules_given: bool = False,
           ceilings: dict | None = None, text: dict | None = None) -> dict:
    """`_solve`, with the keys of the query that the answer does not depend on listed in `unused_facts`."""
    def solve(q: dict) -> dict:
        return _solve(q, record, rule_record, rules_given, ceilings, text)
    calc_valid.start()
    asked = _as_the_raise(query, rule_record)
    if asked is not query:
        got = answer(asked, record, rule_record, rules_given, ceilings, text)
        return got if got["status"] == "refused" else \
            {**got, "doubts": [*got["doubts"], "the aggravation the query states is read as the raise of the sentence "
                                               "about several violations: the annex has no other"]}
    said = isinstance(query.get("facts"), dict) and query["facts"].get("combine") and "b" in query \
        and calc_each.sentence(rule_record, _paragraphs(text), _money_only(query))
    got = None
    if said:
        try:
            normal = calc_query.normalise(query)
            got = calc_each.together(normal, _lookups(normal), said, rule_record, solve)
        except Refuse as e:
            got = {**_empty(query), "status": "refused", "value": None, "unit": None, "reason": str(e), "applied": [],
                   "open_caps": [], "ruled_out": [], "unread_rules": 0}
    out = got or calc_query.unused(query, solve(query), solve)
    out["established"] = established(query, out)
    return calc_valid.apply(query, record, out)


def _as_the_raise(query: dict, rule_record: dict | None) -> dict:
    """"Aggravate" of several violations where every aggravation of the annex is an addition to the heaviest standard:
    what is asked is that addition. Else the query as it is."""
    facts = query.get("facts")
    if not isinstance(facts, dict) or facts.get("aggravate") is not True or facts.get("combine") != "heaviest" \
            or "compute" in query or "b" not in query:
        return query
    raises = [r for r in (rule_record or {}).get("rules", []) if r["kind"] == "aggravation"]
    if not raises or not all(r["params"].get("object") == "heaviest standard"
                             or (r.get("scope") or "").startswith("several") for r in raises):
        return query
    return {**query, "facts": {**{k: v for k, v in facts.items() if k != "aggravate"}, "combine_extra": True}}


def established(query: dict, out: dict) -> str | None:
    """What the calculator itself established of an answer: "looked_up" (the value of a cell, with the general rules
    applied to it), "computed" (an expression the query wrote, over looked-up cells, numbers quoted from the annex and
    facts of the question: that these are the sentence that decides is not checked), "query_text" (a choice between
    texts the query wrote). None for a refusal."""
    if out["status"] == "refused":
        return None
    if "compute" not in query:
        return "looked_up"

    def texts(e) -> set:
        if not isinstance(e, list) or not e:
            return set()
        if e[0] == "text":
            return set(e[1:2])
        return set().union(*(texts(x) for x in e[1:]))
    written = texts(query["compute"])
    values = [out.get("value"), *(c.get("value") for c in out.get("cases") or [])]
    return "query_text" if any(isinstance(v, str) and v in written for v in values) else "computed"


def _about(word: str, rule_record: dict | None, paragraphs: list) -> str:
    """The sentence of the annex a stated fact seems to be about, "" if none."""
    sentences = [r.get("source", "") for r in (rule_record or {}).get("rules", [])]
    sentences += [s["text"] for s in (rule_record or {}).get("segments", []) if s["status"] in ("partial", "none")]
    sentences += [s for p in paragraphs for s in re.split(r"(?<=다\.)\s+", p)]
    flat = key_of(word)
    if hit := next((s for s in sentences if flat in sq(s)), None):
        return hit
    parts = [w for w in str(word).split() if len(w) > 1]
    best = max(sentences, key=lambda s: sum(w in s for w in parts), default="")
    return best if parts and sum(w in best for w in parts) * 2 > len(parts) else ""


# a sentence that deems a case an offence of a given number ("… 2차 위반한 것으로 본다")
RE_DEEMS = re.compile(r"(\d+) ?[차회] ?위반(?:한 것|행위)?(?:으)?로 (?:본다|보아|간주)")


def _deemed(word: str, query: dict, rule_record: dict | None, paragraphs: list) -> bool:
    """A fact that only makes the case the offence number the query already looks up."""
    looked = {m[1] for q in [query, *(query.get("b") if isinstance(query.get("b"), list) else [query.get("b")])]
              if isinstance(q, dict) for k in ("row", "column") for w in q.get(k, [])
              if (m := re.match(r"\s*(\d+) ?[차회]", str(w)))}
    offence = (query.get("facts") or {}).get("offence")
    if isinstance(offence, dict) and offence.get("count") == UNKNOWN:        # computed from the earlier ones
        looked = {str(max((p.get("ordinal", 1) for p in offence.get("priors", [])), default=0) + 1)}
    sentences = [r.get("source", "") for r in (rule_record or {}).get("rules", [])]
    sentences += [s["text"] for s in (rule_record or {}).get("segments", [])] + paragraphs
    return any(key_of(word) in sq(s) and (m := RE_DEEMS.search(s)) and m[1] in looked for s in sentences)


# "다음 각 목에 해당하는 사유를 고려하여 그 처분을 가볍게 할 수 있다": the items under it are its grounds
RE_ANNOUNCES = {"reduce": re.compile(r"다음[^.]*(?:가볍게|감경|경감|줄[이여일])"),
                "aggravate": re.compile(r"다음[^.]*(?:무겁게|가중|늘[리려릴])")}


def _announced_grounds(rule_record: dict | None, flag: str, applied: set) -> list:
    """The items listed under a sentence that announces the grounds of a reduction (an aggravation), where a rule of
    the same item was applied."""
    if flag not in RE_ANNOUNCES:
        return []
    segments = (rule_record or {}).get("segments", [])
    used = [s.get("path") for s in (rule_record or {}).get("rules", []) if s.get("source") in applied]
    heads = [s["path"] for s in segments if s.get("path") and s["path"] in used
             and RE_ANNOUNCES[flag].search(s.get("text", "")) and not re.search(r"아니|않|없|제외", s["text"])]
    return [s.get("text", "") for s in segments
            if any(len(s.get("path") or []) == len(h) + 1 and s["path"][:len(h)] == h for h in heads)]


def _all_read(out: dict, facts: dict, consumed: set, rule_record: dict | None, paragraphs: list,
              query: dict) -> dict:
    """The answer, or a refusal where a stated fact went into no rule; a fact that could not have changed it is
    listed in `unused_facts`."""
    if out["status"] == "refused":
        return out
    applied = {r["source"] for r in out["applied"]}
    used = {r["kind"] for r in out["applied"]} | {r["kind"] for r in out["ruled_out"]}
    records = (rule_record or {}).get("rules", [])
    read = [r.get("source", "") for r in out["applied"]]
    read += [c.get("text", "") for r in records if r.get("source") in applied
             for k in ("conditions", "unless") for c in r.get(k) or []]
    adjusted = [flag for flag, kinds in READS.items() if facts.get(flag) and used & kinds]
    for flag in adjusted:               # the listed grounds of the rules that were applied
        read += [c.get("text", "") for r in records if r["kind"] in READS[flag] for c in r.get("conditions") or []
                 if c.get("of") == "listed"]
        read += [s.get("text", "") for s in (rule_record or {}).get("segments", []) if s["status"] == "ground"]
        read += _announced_grounds(rule_record, flag, applied)
    flat = [sq(t) for t in read]

    def refuse(why: str, word: str = "") -> dict:
        about = _about(word, rule_record, paragraphs) if word else ""
        return {**out, "status": "refused", "value": None, "unit": None, "cases": [], "otherwise": None,
                "applied": [], "disposition": None, "open_above": False, "open_below": False,
                "reason": why + (f"; the annex says, and it is not applied: \"{about[:200]}\"" if about else "")}
    if facts.get("applied") and "facts.applied" not in consumed:
        return refuse("the case names the reduction that is applied (facts.applied) and no rule that bars combining "
                      "two reductions reads it")
    for flag in READS:
        if facts.get(flag) is True and flag not in adjusted:
            return refuse(f"the case states a ground for {flag}, and no rule of the annex that was applied or ruled out "
                          "answers it", str(facts.get("ground") or ""))
    if facts.get("ground") and not adjusted:
        return refuse(f"the case states the ground \"{facts['ground']}\" and no rule that was applied reads it",
                      str(facts["ground"]))
    for word in facts.get("holds", []):
        if word not in consumed and not any(key_of(word) in t for t in flat) \
                and not _deemed(word, query, rule_record, paragraphs):
            hint = "; the addition per repetition needs their number in facts.repetitions" if any(
                r["kind"] == "per_repetition" and key_of(word) in sq(r.get("source", "")) for r in records) else ""
            fits = {x["condition"] for x in out.get("row_conditions") or []
                    if len(key_of(word)) >= 6 and key_of(word) in key_of(x["source"])}
            full = fits.pop() if len(fits) == 1 else None
            if full:
                hint = (f"; the looked-up row has an exception to be named \"{full}\" (facts.holds: the case is that; "
                        "facts.not_holds: it is not)")
            return refuse(f"the case states \"{word}\" and no rule that was applied reads it" + hint,
                          "" if full else word)
    if facts.get("combine_extra") and not facts.get("combine"):
        return refuse("the case asks for the addition to the heaviest standard and states no combination")
    unused = [{"fact": "not_holds", "value": w} for w in facts.get("not_holds", [])
              if w not in consumed and not any(key_of(w) in t for t in flat)]
    if facts.get("arrears") is True and not facts.get("reduce"):
        unused.append({"fact": "arrears", "value": True})
    if facts.get("disposition") and "disposition" not in consumed:
        unused.append({"fact": "disposition", "value": facts["disposition"]})
    if facts.get("as") and out["unit"] != {"day": "일", "month": "개월"}.get(facts["as"]):
        unused.append({"fact": "as", "value": facts["as"]})
    return {**out, "unused_facts": unused}


def _on_row(out: dict) -> dict:
    other = out.pop("row_other", None)
    return _on_the_row(out, other)


def _on_the_row(out: dict, other: dict | None) -> dict:
    """An answer that passes an open exception of its own row is conditional on it: every case states that the row
    covers it. What holds otherwise is not in the row, so no other case is listed."""
    items = out.pop("row_conditions", None)
    if not items or out["status"] == "refused":
        return out
    if out["status"] == "conditional":
        cases = [{**c, "assume": [*c["assume"], *items]} for c in out["cases"]]
    else:
        cases = [{"assume": items, **{k: out[k] for k in ("value", "unit", "disposition", "open_above", "otherwise",
                                                          "open_below")}}]
    said = "the looked-up row states an exception that the query does not settle: the answer is for the case it covers"
    if other and out["status"] == "value" and len(items) == 1:
        cases.append({**cases[0], "assume": [{**items[0], "holds": False}], "value": other["value"]})
        said = ("the looked-up row covers only its own case; the other case is read from the row beside it, "
                f"\"{other['label']}\"")
    cases = [c for c in cases if not any(a["id"] == b["id"] and a["holds"] != b["holds"]
                                         for a in c["assume"] for b in c["assume"])]
    if not cases:
        return {**out, "status": "refused", "value": None, "unit": None, "cases": [],
                "reason": "every case would take one condition to be both true and false: "
                          + ", ".join(sorted({f"\"{x['condition']}\"" for x in items}))}
    return {**out, "status": "conditional", "value": None, "unit": None, "disposition": None, "open_above": False,
            "otherwise": None, "open_below": False, "cases": cases, "review_candidate": True,
            "doubts": sorted(set(out["doubts"]) | {said})}


def _empty(query: dict) -> dict:
    return {"id": query.get("id"), "annex": query.get("annex"), "review_candidate": False, "unread_rules": 0,
            "doubts": [], "cases": [], "not_material": [], "needs_ceiling": None, "ceilings": [],
            "checked_ceilings": [],
            "disposition": None, "otherwise": None, "unadjusted": [], "open_above": False, "constants": [],
            "sources": [], "formula_from_text": False, "open_grounds": [], "open_below": False, "unused_facts": [], "added_sanctions": [],
            "at_most": False, "unread": [], "parts": None}


def _result(leaf: dict) -> tuple:
    return leaf["value"], leaf["unit"], leaf["disposition"], leaf["open_above"], leaf["otherwise"]


def _merged(paths: list) -> list:
    """[(assumptions {id: item}, leaf)] with two outcomes that differ in one condition only and agree made one."""
    got = [({c["id"]: c for c in asked}, leaf) for asked, leaf in paths]

    def pair():
        for i, (a, x) in enumerate(got):
            for j in range(i + 1, len(got)):
                b, y = got[j]
                if a.keys() == b.keys() and _result(x) == _result(y):
                    differ = [k for k in a
                              if (a[k]["holds"], a[k].get("choice")) != (b[k]["holds"], b[k].get("choice"))]
                    if len(differ) == 1 and a[differ[0]].get("of", 2) == 2:
                        return i, j, differ[0]
        return None
    while found := pair():
        i, j, key = found
        got[i] = ({k: v for k, v in got[i][0].items() if k != key}, got[i][1])
        del got[j]
    return got


def _together(leaves: list[tuple]) -> dict:
    """One answer of the outcomes: the only one, their common value, or the differing ones as cases."""
    asked, out = leaves[0]
    if not asked:
        return out
    # an outcome the annex does not settle is listed beside the answered ones; with none answered the query is refused
    answered = [(conditions, leaf) for conditions, leaf in leaves if leaf["status"] != "refused"]
    if answered:
        out = answered[0][1]
    for conditions, leaf in leaves:
        if leaf["status"] == "refused" and not (answered and (leaf.get("not_settled") or leaf.get("not_read"))):
            why = "; ".join(f"\"{c['condition'][:60]}\" {'holds' if c['holds'] else 'does not hold'}"
                            for c in conditions)
            unsaid = "" if all(c["source"] == "the query says this is not known" for c in conditions) \
                else "not stated by the query; "
            return {**leaf, "reason": f"{unsaid}if {why}: {leaf['reason']}", "applied": []}
    gather = {k: [] for k in ("applied", "open_caps", "ruled_out", "doubts", "ceilings", "unadjusted",
                              "constants", "open_grounds", "added_sanctions", "unread", "row_conditions", "sources")}
    out["formula_from_text"] = any(leaf["formula_from_text"] for _, leaf in leaves)
    for _, leaf in leaves:
        for k, seen in gather.items():
            seen += [x for x in leaf.get(k) or [] if x not in seen]
    out = {**out, **gather, "review_candidate": True}
    # "within the maximum" is said of a conditional answer only where it holds for every outcome
    out["checked_ceilings"] = [c for c in answered[0][1]["checked_ceilings"]
                               if all(c in leaf["checked_ceilings"] for _, leaf in answered)]
    out["open_below"] = False
    every = {c["id"]: {k: c[k] for k in ("id", "condition", "source")} for conditions, _ in leaves for c in conditions}
    if len({_result(leaf) for _, leaf in leaves}) == 1:
        return {**out, "not_material": list(every.values())}
    merged = _merged(leaves)
    if len(merged) > MOST_CASES:
        raise Refuse(f"the answer depends on more conditions than {MOST_CASES} cases hold")
    used = {k for path, _ in merged for k in path}
    cases: dict = {}
    for path, leaf in merged:
        case = {"assume": list(path.values()), "value": leaf["value"], "unit": leaf["unit"],
                "disposition": leaf["disposition"], "open_above": leaf["open_above"],
                "otherwise": leaf["otherwise"], "open_below": leaf["open_below"],
                **{k: leaf[k] for k in ("not_settled", "not_read") if leaf.get(k)}}
        same = json.dumps({k: v for k, v in case.items() if k != "assume"}, ensure_ascii=False, sort_keys=True,
                          default=str)
        if same in cases:                       # an outcome under other conditions too is one case
            cases[same].setdefault("or_assume", []).append(case["assume"])
        else:
            cases[same] = case
    return {**out, "status": "conditional", "value": None, "unit": None, "disposition": None, "open_above": False,
            "otherwise": None, "not_material": [v for k, v in every.items() if k not in used],
            "cases": list(cases.values())}


def _kinds_order(record: dict) -> set:
    """{(lighter, heavier)} of the sanctions, as the rows of the annex grade them over the offence counts."""
    seen: dict = {}
    for tb in record.get("tables", []):
        for c in tb.get("cells", []):
            v = c.get("value") or {}
            word = v.get("action") if v.get("type") == "suspension" else v.get("value") if v.get("type") == "action" \
                else None
            count = next((int(m[1]) for x in c.get("columns") or [] if (m := re.search(r"(\d+)\s*(?:차|회)", str(x)))),
                         None)
            if c.get("role") == "value" and word and count:
                seen.setdefault((id(tb), str(c.get("row_key"))), []).append((count, sq(word)))
    order = {(a, b) for row in seen.values() for i, a in row for j, b in row if i < j and a != b}
    while more := {(a, d) for a, b in order for c, d in order if b == c and a != d} - order:
        order |= more
    return order


def _not_a_basis(record: dict, looked: list) -> None:
    """A looked-up amount that a formula of its own table takes as a term ("기본수수료 × 톤수계수") is not the amount
    asked for: the query has to give the computation."""
    for _, got in looked:
        tb = record["tables"][got["table"]]
        heads = {sq((c.get("columns") or [""])[-1]) for c in tb["cells"] if c.get("value") in got["matched"]}
        for c in tb["cells"]:
            text = str(c.get("literal", ""))
            term = next((h for h in heads if len(h) > 2 and re.search(rf"{re.escape(h)}[×*]|[×*]{re.escape(h)}",
                                                                       sq(text))), None)
            if c.get("role") == "value" and term:
                raise Refuse(f"the table computes with the looked-up \"{term}\" (\"{text[:60]}\"): give the "
                             "computation in \"compute\"")


def _heaviest_kind(kinds: list, record: dict) -> int:
    """The index of the heaviest of looked-up sanctions of different kinds."""
    order = _kinds_order(record)
    for i, k in enumerate(kinds):
        if all(j == k or (j, k) in order and (k, j) not in order for j in kinds):
            return i
    raise Refuse("the annex does not show which is heavier, " + " or ".join(sorted(set(kinds))))


def _longer(spans: list) -> int | None:
    """The index of the period that is longer whatever the length of a month (28 to 31 days); None if unclear."""
    ends = [(x[0] * (28 if u == "개월" else 1), x[1] * (31 if u == "개월" else 1)) for x, u in spans]
    for i, (low, _) in enumerate(ends):
        if all(j == i or low > ends[j][1] for j in range(len(ends))):
            return i
    return None


def _compared(parts: list, units: list, periods: list) -> str | None:
    """"equal" or "differ" for the standards combined; None where it depends on the days of a month."""
    if all(isinstance(v, str) for v in parts):
        if len({sq(v) for v in parts}) > 1:
            return "differ"
        said = {sq(str(p)) for p in periods}
        if len(said) == 1:
            return "equal"
        return None if len({re.sub(r"[\d ]", "", x) for x in said}) > 1 else "differ"
    if any(isinstance(v, str) for v in parts):
        return "differ"
    if len(set(units)) == 1:
        return "equal" if len(set(parts)) == 1 else "differ"
    if not set(units) <= {"일", "개월"}:
        return ""
    same = [len({(x[0] * (n if u == "개월" else 1), x[1] * (n if u == "개월" else 1)) for x, u in zip(parts, units)}) == 1
            for n in range(28, 32)]
    return None if any(same) else "differ"


class NotSettled(Refuse):
    """No rule of the annex speaks of this case: an outcome of its own where other outcomes are answered."""


class NotRead(Refuse):
    """A case the query does not state and no rule read speaks of: listed beside the answered ones."""


class NeedsMonth(Exception):
    """Standards in months and in days are combined and no rule of the annex states the days of a month."""


MONTHS = (28, 29, 30, 31)
SAME_EVERY_MONTH = "a month is not stated in days: the result is the same for every month of 28 to 31 days"


def _outcome(x: dict) -> str:
    """What has to agree between two assumed lengths of a month."""
    return json.dumps([x.get(k) for k in ("status", "value", "unit", "otherwise", "open_above", "open_below")]
                      + [[c.get("value"), c.get("unit"), [w.get("holds") for w in c.get("when") or []]]
                         for c in x.get("cases") or []], ensure_ascii=False, default=str)


def _no_addition(rules: Rules, why: str) -> None:
    """The heaviest standard alone: refused if an addition to it may still apply."""
    rules.check_read("heaviest")
    heaviest = rules.usable("heaviest")
    if not heaviest:
        raise rules.not_settled() if rules.unsettled else rules.missing("heaviest")
    if rules.usable("aggravation", lambda r: r["params"].get("object") == "heaviest standard"):
        raise Refuse(f"an addition to the heaviest standard may apply and {why}")
    for r in heaviest:
        rules.use(r)


# words of a bound on a computed amount, by the kind of record that has to read them
RE_BOUND = {"floor": re.compile(r"하한|최저|낮출 ?수 ?없"),
            "cap": re.compile(r"상한|최고|한도|넘을 ?수 ?없|넘지 ?못|초과할 ?수 ?없|초과하지")}


def _bounds_read(rules: Rules) -> None:
    """A charge per unit is stated only when every sentence of the annex about a bound was read as that bound."""
    if not rules.given:
        raise Refuse("a charge per unit may have a floor or a ceiling and no annex_rules run was given")
    for kind, words in RE_BOUND.items():
        records = rules.of(kind)
        if bad := next((r for r in records if r.get("unparsed")), None):
            raise Refuse(f"a charge per unit with a {kind} that is not read: \"{bad.get('source', '')[:120]}\"")
        read = [sq(r.get("source", "")) for r in records]
        for text in rules.unread() + rules.paragraphs:
            flat = sq(text)
            if words.search(flat) and not any(s and (s in flat or flat in s) for s in read):
                raise Refuse(f"a charge per unit with a {kind} that is not read: \"{text[:120]}\"")


def _unit_of(e, units: dict, query: dict) -> str:
    """The unit of what an expression computes. "" is a bare number."""
    if isinstance(e, (int, float)):
        e = str(e)
    if isinstance(e, str):
        if e in units:
            return "" if units[e] == "num" else units[e] or ""
        given = query.get("num", {}).get("원")
        return "원" if given is not None and not isinstance(given, list) and number(given) == number(e) else ""
    op, *args = e
    if op in ("text", "missing", "unstated"):
        return ""
    if op == "month_days":
        return "일/월"
    if op == "round_down":
        return _unit_of(args[1], units, query)
    if op == "ite":
        got = {_unit_of(x, units, query) for x in args[1:]}
    else:
        a, b = (_unit_of(x, units, query) for x in args[:2])
        if op == "mul":
            pair = {a, b}
            if "원" in pair:
                if a == b:
                    raise Refuse("an amount times an amount")
                return "원"
            if pair == {"개월", "일/월"}:
                return "일"
            if pair == {"ratio", ""}:
                raise Refuse("a ratio times a bare number: give the amount it is taken of in num")
            if a == b and a in ("", "ratio"):
                return a
            if a != b and ("" in pair or "ratio" in pair):
                return next(x for x in (a, b) if x not in ("", "ratio"))
            raise Refuse(f"the unit of {a or 'a number'} times {b or 'a number'} is not known")
        if op == "div":
            if a == b:
                return "" if a == "" else "ratio"
            if a == "일" and b == "일/월":
                return "개월"
            if a == "원" and b in ("일", "개월"):
                return "원"
            if b == "":
                return a
            raise Refuse(f"the unit of {a or 'a number'} divided by {b} is not known")
        got = {a, b}
    got = got - {""} or {""}
    if len(got) > 1:
        raise Refuse(f"values of different units are compared or added: {', '.join(sorted(got))}")
    return got.pop()


def _words_only(e, vals: dict) -> bool:
    """Can the expression only give words?"""
    if isinstance(e, str):
        return isinstance(vals.get(e), str)
    if not isinstance(e, list):
        return False
    return e[0] in ("text", "missing") or e[0] == "ite" and all(_words_only(x, vals) for x in e[2:])


# a rate or an amount the annex words as the most that may be charged
RE_AT_MOST = re.compile(r"(?:\d(?:[\d,.]*\d)? ?(?:/ ?[\d,]+|%|퍼센트|[십백천만억]*원)|분의 ?\d+(?:\.\d+)?) ?이내")
RE_FOREIGN = re.compile(r"\d[\d,.]*[만억]? ?(달러|센트|유로)")


def _subtracts(e) -> bool:
    return isinstance(e, list) and (e[0] in ("-", "sub") or any(map(_subtracts, e[1:])))


def _at_most(constants: list, compute, out: dict) -> None:
    """A computation from a rate "within" which a charge is set gives the most that may be charged, not the charge."""
    quotes = [c["quote"] for c in constants if c.get("quote") and RE_AT_MOST.search(c["quote"])]
    if not quotes:
        return
    out["at_most"] = not _subtracts(compute)
    out["doubts"].append(f"the annex words \"{quotes[0][:80]}\" as a most: "
                         + ("the value is at most that" if out["at_most"] else "check which way the value is bounded"))


def _currency(constants: list) -> str | None:
    """The foreign currency the quoted amounts are in; None where they quote none or mix it with another unit."""
    quotes = [c["quote"] for c in constants if c.get("quote")]
    found = {m for q in quotes for m in RE_FOREIGN.findall(q)}
    if not found or any(c.get("unit") not in (None, "", "ratio") for c in constants) \
            or {"유로"} < found:
        return None
    if "센트" in found and not any(number(c["value"]) in (Fraction(1, 100), 100) for c in constants):
        raise Refuse("an amount in cents is quoted and the computation does not turn it into dollars")
    if found == {"유로"}:
        return "유로"
    return "미화 달러" if any("미화" in q for q in quotes) else "달러"


WAIVERS = ("allowed", "allowed_except", "allowed_for_some_grounds")


def _exemptions(x, unit: str, rules: Rules, reduced: bool):
    """The exemptions of the reduction rules (`params.waiver`). One whose sentence also reduces, on the grounds of every
    reduction of the annex (`waiver_shares` "sentence", `own_grounds` false), takes the range down to nothing. Any other
    is a case of its own: nothing is charged where one of its grounds holds and no bar on it applies, and the answer is
    otherwise the one without it. A waiver of a value not known here exempts nothing."""
    sentences: dict = {}
    for r in (rules.record or {}).get("rules", []):
        if r["params"].get("waiver") and r["kind"] in ("reduction", "exclusion"):
            sentences.setdefault(sq(r.get("source", "")), []).append(r)
    exempt = False
    for records in sentences.values():
        if unknown := {r["params"]["waiver"] for r in records} - set(WAIVERS):
            if rules.state({**records[0], "unparsed": ""}) is not None:
                rules.doubts.append(f"an exemption of a form not read here ({', '.join(sorted(map(str, unknown)))}) "
                                    f"is not taken: \"{records[0].get('source', '')}\"")
                rules.doubts = list(dict.fromkeys(rules.doubts))
            continue
        shared = all(r["params"]["waiver"] != "allowed_for_some_grounds"
                     and r["params"].get("waiver_shares") == "sentence" and r["params"].get("own_grounds") is False
                     for r in records) and any(r["kind"] == "reduction" for r in records)
        if shared:
            if reduced and not _barred(records, rules):     # else: barred, and the exemption of the sentence with it
                x = _within_exemption(x, unit, records, rules)
        else:
            exempt = _exempt_apart(records, rules) or exempt
    if not exempt:
        return x
    return "면제" if isinstance(x, str) else (Fraction(0), Fraction(0))


def _barred(records: list, rules: Rules) -> bool:
    """A case in which the sentence may reduce and may not exempt (`waiver_unless`): none of them may hold."""
    for r in records:
        for words in r["params"].get("waiver_unless") or []:
            held = rules.judge(words, r, exception=True)
            if held is None:
                raise Branch(key_of(" ".join(words.split()).rstrip(" .,")), words, r.get("source", ""))
            if held:
                return True
    return False


def _within_exemption(x, unit: str, records: list, rules: Rules):
    """One sentence permits a reduction and an exemption on the same grounds: down to nothing."""
    for r in records:
        open_ = rules.state(r)
        if open_ is None:
            continue
        rules.use(r)
        where = f", where \"{open_[0][1]}\"" if open_ else ""
        if isinstance(x, str):
            said = "the authority may also exempt altogether: that is another possible outcome"
        else:
            said = "the authority may exempt altogether, so the answer reaches down to nothing" \
                   + (f" (a reduction short of that goes down to {show(x[0])}{unit})" if x[0] else "")
            x = (Fraction(0), x[1])
        rules.doubts.append(f"{said}{where}: \"{r.get('source', '')}\"")
        break
    rules.doubts = list(dict.fromkeys(rules.doubts))
    return x


def _exempt_apart(records: list, rules: Rules) -> bool:
    """Whether the case is the one of an exemption with grounds of its own. A ground of a reduction does not open it:
    each of its grounds is taken from `facts.holds` / `not_holds`, else the answer is conditional on them; and so for
    the exceptions its record states."""
    r = next((x for x in records if x["kind"] == "exclusion"), records[0])
    source = r.get("source", "")
    conditions = [c for c in rules.clauses(r, "conditions") if c.get("text") and c.get("of") != "deleted"]
    open_ = rules.state({**r, "conditions": [c for c in conditions if c.get("of") == "items"], "unless": [],
                         "unparsed": "", "applies_to": None})
    if open_ is None:
        return False                                     # its items or its scope leave the row out
    grounds = [c["text"] for c in conditions if c.get("of") == "listed"]
    lead = [c["text"] for c in conditions if c.get("of") not in ("listed", "items")]
    if some := next((x["params"]["waiver_grounds"] for x in records if x["params"].get("waiver_grounds")), None):
        grounds, lead = [g["text"] if isinstance(g, dict) else str(g) for g in some], []
    words = "the exemption's own ground holds: " + " / ".join([*lead, *grounds] or [source])
    said, barred = [], []
    for g in grounds:
        out, by = rules.rows_barred(g)
        held = rules.said(g)
        if out:
            barred.append((g, by))
        else:
            said.append(None if out is None and held is not False else held)
    if barred and (not said or any(rules.said(g) is True for g, _ in barred)):
        rules._note_grounds("a ground of the exemption does not count for the row: "
                            + "; ".join(f"\"{g}\" is barred by its words \"{by}\"" for g, by in barred))
    if barred and not said:
        return False
    if barred:
        grounds = [g for g in grounds if g not in [x for x, _ in barred]]
        words = "the exemption's own ground holds: " + " / ".join([*lead, *grounds])
    got = True if True in said else False if grounds and all(s is False for s in said) else None
    if got is None and any(rules.said(x) is False for x in lead):
        got = False
    if got is None:
        got = rules.said(words)
    stated = got is True
    if got is None:
        got = rules.assume.get(key_of(words))
    if got is None:
        raise Branch(key_of(words), words, source)
    if not got:
        return False
    for key, item_words, _ in open_:
        held = rules.assume.get(key)
        if held is None:
            raise Branch(key, item_words, source)
        if not held:
            return False
    if _barred(records, rules):
        return False
    for c in rules.clauses(r, "unless"):
        if c.get("text") and c.get("of") != "deleted":
            held = rules.judge(c["text"], r, exception=True)
            if held is None:
                raise Branch(key_of(c["text"]), c["text"], source)
            if held:
                return False
    rules.use(r)
    if rules.facts.get("arrears") and not any("체납" in c.get("text", "") for c in rules.clauses(r, "unless")):
        rules.doubts.append("arrears are stated and no bar on them is read for this exemption sentence: whether they "
                            f"bar it is not known: \"{source}\"")
    if r.get("unparsed"):
        rules.doubts.append(f"the exemption sentence is only partly read ({r['unparsed'][:60]}): \"{source}\"")
    rules.doubts.append(("the case states a ground of this exemption: " if stated else "where its own ground holds, ")
                        + f"the authority may exempt altogether: \"{source}\"")
    rules.doubts = list(dict.fromkeys(rules.doubts))
    return True


def _unadjusted(rules: Rules, facts: dict, word: str) -> list[dict]:
    """The reductions and aggravations of the annex that could still change the answer of a query silent on them."""
    out: list[dict] = []
    if "reduce" in facts or "aggravate" in facts:
        return out                          # the query has spoken of the adjustment
    for flag, kinds, topic in (("reduce", ("reduction", "replacement"), "reduction"),
                               ("aggravate", ("aggravation",), "aggravation")):
        probe = Rules(rules.record, rules.given, {**facts, flag: True}, rules.assume)
        probe.rows, probe.words, probe.actions = rules.rows, word, rules.actions
        probe.places, probe.item_rows, probe.heads = rules.places, rules.item_rows, rules.heads
        found = []
        may_exempt = [x for x in probe.of("exclusion") if x["params"].get("waiver") in WAIVERS] \
            if flag == "reduce" else []
        for r in (*(x for k in kinds for x in probe.of(k)), *may_exempt):
            if r["kind"] == "aggravation" and r["params"].get("object") == "heaviest standard":
                continue
            if r["params"].get("direction") == "heavier" or r["params"].get("mode") == "per_ground" and flag == "aggravate" \
                    and r["kind"] != "aggravation":
                continue
            if r["kind"] == "replacement":
                was = _replaced_from(r)
                if not word or was and not (sq(word).endswith(sq(was)) or sq(was).endswith(sq(word))):
                    continue
            try:
                if probe.state(r) is None:
                    continue
            except Refuse:
                pass                        # it cannot be decided, so it could apply
            found.append(r.get("source", ""))
        found += [t for t in probe.unread() if re.search(TOPICS[topic], t)]
        out += [{"adjust": flag, "source": s} for s in dict.fromkeys(found)]
    return out


def _repeated(x, unit: str, count, facts: dict, rules: Rules, kind: str) -> tuple:
    """The addition for each repetition of the violation while a disposition was under way (per_repetition). Stating
    the repetitions asserts the case the record's condition names; `kind`: the sanction looked up."""
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise Refuse("repetitions is the number of times the violation was repeated")
    if any(facts.get(k) for k in ("reduce", "aggravate", "combine")):
        raise Refuse("the order of the addition per repetition and another adjustment is not stated")
    rules.check_read("per_repetition")
    found = []
    for r in rules.of("per_repetition"):
        texts = [" ".join(c.get("text", "").split()).rstrip(" .,") for c in r.get("conditions") or []]
        if any(rules.said(t) is False for t in texts):
            continue
        only = [m[1] for t in [*texts, r.get("source", "")] for m in re.finditer(r"처분기준이 ([가-힣]{2} ?정지)인", t)]
        if only and kind not in {sq(w) for w in only}:
            continue
        if any(c.get("text") for c in r.get("unless") or []):
            raise rules.partial({**r, "unparsed": "it has an exception"})
        if m := RE_PERIOD_CAP.fullmatch(" ".join(str(r.get("unparsed") or "").split())):
            if not r["params"].get("cap"):
                rules.taken.add(m[0])
                r = {**r, "unparsed": "", "params": {**r["params"], "cap": m[1], "cap_unit": m[2]}}
        if r.get("unparsed"):
            raise rules.partial(r)
        found.append(r)

    def stated(r):
        p = r["params"]
        if not p.get("fraction") or (p.get("base") or "처분기준") != "처분기준" or p.get("mode", "add") not in ("add", "up_to"):
            raise rules.partial({**r, "unparsed": "no usable fraction of the standard"})
        return (number(p["fraction"]), str(p.get("cap") or ""), p.get("cap_unit") or "", p.get("mode", "add"),
                p.get("mode") == "up_to" and r.get("modality") == "must")
    f, cap, cap_unit, mode, above = rules.one("per_repetition", found, stated)
    if not count:
        return x
    if isinstance(x, str) or x[1] is None or unit not in ("개월", "일"):
        raise Refuse("the addition per repetition is to a period: ask the cell as \"susp\"")
    x = (x[0] if mode == "up_to" else x[0] * (1 + f * count), x[1] * (1 + f * count))
    rules.open_below = rules.open_below or above
    if cap:
        text = cap if any(u in cap for u in ("년", "개월", "일", "원")) else cap + cap_unit
        top = _amount(text, unit, rules)
        if top is None:
            raise Refuse(f"the cap '{text}' of the addition per repetition cannot be read in {unit}")
        x = (min(x[0], top), min(x[1], top))
    return x


def _per_ground(x, unit: str, kind: str, facts: dict, rules: Rules) -> tuple:
    """One amount added or taken off for each ground that holds (`facts.grounds`)."""
    count = facts.get("grounds")
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise Refuse(f"the {kind} is one amount for each ground: state their number as facts.grounds")
    if facts.get("reduce") and facts.get("aggravate"):
        raise Refuse("grounds of reduction and of aggravation by the ground: their numbers are not told apart")
    rules.check_read(kind)
    records = [r for r in rules.of(kind) if r["params"].get("mode") == "per_ground"]
    base, short = [], []
    for r in records:
        if r.get("unparsed"):
            raise rules.partial(r)
        if any(c.get("text") for c in r.get("unless") or []):
            raise rules.partial({**r, "unparsed": "it has an exception"})
        if r.get("instead_of"):                                                 # the amount for a short period instead
            m = re.search(r"(\d+) ?(개월|일)", r["instead_of"])
            if m and not isinstance(x, str) and x[0] == x[1] and _amount(m[1] + m[2], unit, rules) == x[0]:
                short.append(r)
        else:
            base.append(r)

    def stated(r):
        got = r["params"].get("money" if unit == "원" else "value") or ""
        amount = _amount(got.replace(" ", ""), unit, rules)
        if amount is None:
            raise rules.partial({**r, "unparsed": "no amount per ground in this unit"})
        return amount
    each = rules.one(kind, short or base, stated)
    if isinstance(x, str) or x[1] is None:
        raise Refuse("an amount per ground is added to a number")
    step = count * each if kind == "aggravation" else -count * each
    if x[0] + step <= 0:
        raise Refuse("the amounts per ground take off all of the standard or more")
    return x[0] + step, x[1] + step


# "영업정지처분에 해당하는 위반행위가 … 2회 영업정지처분을 받은 경우": the sanction such a case starts from
RE_REPEATED_OF = re.compile(r"(?P<of>[가-힣]*정지) ?처분(?:에 해당하는 위반행위|을 (?:\d+회 )?받은)")


def _replaced_sanction(r: dict) -> str:
    """The sanction an ordered replacement starts from: `from`, or for one that only states a cancellation the
    suspension its case speaks of."""
    p = r["params"]
    if p.get("from"):
        return sq(p["from"])
    if p.get("value") or not re.search(r"(?:취소|말소|폐쇄)$", p.get("to", "")):
        return ""
    got = [m["of"] for c in r.get("conditions") or [] if (m := RE_REPEATED_OF.search(c.get("text", "")))]
    return got[0] if got else ""


def _no_earlier_one(r: dict, rules: Rules) -> bool:
    """Every case of the record needs an earlier violation of the same kind, and the number of this offence, stated by
    the query or looked up by its column, leaves none."""
    texts = [c.get("text", "") for c in r.get("conditions") or [] if c.get("of") != "deleted"]
    if not texts or not all("같은 위반행위" in t for t in texts):
        return False
    offence = rules.facts.get("offence")
    count = offence.get("count") if isinstance(offence, dict) else None
    if not isinstance(count, int):
        found = {int(m[1]) for h in rules.heads for w in h
                 if (m := re.search(r"(\d+) ?(?:차|회)(?! ?이상)", w))}
        count = found.pop() if len(found) == 1 else None
    return count is not None and all(count < (3 if "2회" in t else 2) for t in texts)


def _asked_of(rules: Rules, r: dict) -> list | None:
    """What `state` leaves open for a record, before anything was assumed."""
    probe = Rules(rules.record, rules.given, rules.facts, {})
    probe.rows, probe.words, probe.actions = rules.rows, rules.words, rules.actions
    probe.places, probe.item_rows, probe.heads = rules.places, rules.item_rows, rules.heads
    return probe.state(r)


def _heavier(x, unit: str, rules: Rules, sanction: str) -> tuple:
    """(to, named): the sanction a note or rule puts in place of the looked-up one after earlier dispositions, where
    its case holds; and the sanction replaced, where the case was asked and does not hold, so that the period is named
    with it. An ordered replacement ("해야 한다") whose case is open makes the answer conditional; one that only may be
    applied is left to `_open_grounds`."""
    named = None
    for r in rules.of("replacement"):
        p = r["params"]
        must = r.get("modality") == "must" and bool(r.get("conditions"))
        of = _replaced_sanction(r) if must else sq(p.get("from", ""))
        cancels = not p.get("from") and bool(of)
        if not of or p.get("direction") != "heavier" and not cancels:
            continue
        # cells that state a period only: the column says what it is a period of
        by_column = not sanction and unit in ("개월", "일") and bool(rules.heads) \
            and all(h and all(of in sq(w) for w in h) for h in rules.heads)
        if of != sanction and not by_column:
            continue
        asked = {**r, "kind": "heavier_replacement"}
        if must:
            if (open_ := _asked_of(rules, asked)) is None or open_ and _no_earlier_one(r, rules):
                continue
            state = rules.state(asked)
            if state:
                raise rules.undecided(asked, state)
            if state is None:
                rules._ruled_out(r)
                if open_:                       # asked and not met: the period is named with its sanction
                    named = of
                continue
        elif rules.state(asked) != [] or not r.get("conditions"):
            continue
        # a record marked only for the sentence after it (the reduction of the cancellation) states its own sanction
        later = str(r.get("unparsed") or "")
        other = any(" ".join(t.get("text", "").split()) == " ".join(later.split())
                    for t in (rules.record or {}).get("segments", []) if later != r.get("source"))
        if r.get("unparsed") and not (other and not rules.facts.get("reduce")) or not p.get("to"):
            raise rules.partial({**r, "unparsed": r.get("unparsed") or "no sanction"})
        rules.use(asked)
        return p["to"], None
    return None, named


def _heads(record: dict, got: dict) -> set:
    """The column headers of the cells a lookup took its value from."""
    labels = [list(x) for x in got["labels"]]
    return {" / ".join(str(w) for w in c.get("columns") or []) for tb in record.get("tables", [])
            for c in tb.get("cells", []) if c.get("value") in got["matched"] and list(c.get("row_key") or []) in labels}


def _rows_of(record: dict, lookup: dict) -> list:
    """The items of the rows a lookup names, whatever offence it looks up."""
    probe = {**lookup, "column": [], "row": [w for w in lookup.get("row", []) if not RE_OFFENCE_WORD.match(w)]}
    probe.pop("num", None)
    got = {row_path([k[2] if k[0] == "is" else k[2]["literal"] for k in keys if k[1].startswith("r")])
           for _, match in find(record, probe).values() for keys, _, _ in match}
    return list(got) if len(got) == 1 else []


def _lookups(query: dict) -> list:
    lookups = [query]
    if "b" in query:
        more = query["b"] if isinstance(query["b"], list) else [query["b"]]
        if not all(isinstance(x, dict) for x in more):
            raise Refuse("\"b\" is an object with the keys that differ, or a list of such objects")
        lookups += [{**query, **x} for x in more]
    return lookups


def _is_formula(query: dict) -> bool:
    """A computation the query states itself: no row, column or section, and no looked-up value in it."""
    def names(e):
        if isinstance(e, str):
            return bool(calc_expr.NAME.fullmatch(e))
        return isinstance(e, list) and any(map(names, e[1:]))
    return "compute" in query and not any(k in query for k in ("row", "column", "section", "b")) \
        and not names(query["compute"])


def _count_words(offence: dict, lookups: list, record: dict) -> None:
    """The offence number the query states has to be the one its "N차" / "N회" words look up, or one a header
    "N차 이상" covers."""
    words = {int(m[0]) for q in lookups for k in ("row", "column") for w in q.get(k, [])
             if (m := re.match(r"\s*\d+(?=\s*(?:차|회))", w))}
    count = offence.get("count")
    if not words or not isinstance(count, int) or count in words:
        return
    labels = [sq(c.get("literal", "")) for tb in record.get("tables", []) for c in tb.get("cells", [])
              if c.get("role") != "value"]
    if not any(w < count and any(re.search(rf"(?<!\d){w}(?:차|회)[^\d]{{0,6}}이상", x) for x in labels) for w in words):
        raise Refuse(f"the case states offence {count} and the query looks up {', '.join(map(str, sorted(words)))}")


def _part_above(got: dict, q: dict) -> str:
    """The two readings of a rate per unit in a bracket of that unit, where the query gives the quantity."""
    unit = got["per_bracket"]
    amount = q.get("num", {}).get(unit)
    rates = {(v.get("factor"), v.get("per")) for v in got["matched"] if v.get("type") == "per_unit"}
    floors = {m[1] for row in got["labels"] for x in row
              if (m := re.search(rf"(\d[\d,]*)\s*{re.escape(unit)}\s*(?:이상|초과)", str(x)))}
    if amount is None or isinstance(amount, (list, dict)) or len(rates) != 1 or len(floors) != 1:
        return ""
    factor, per = rates.pop()
    each = re.match(r"\s*(\d+)", str(per or ""))
    rate = number(factor) / (number(each[1]) if each else 1)
    amount, floor = number(amount), number(floors.pop())
    return (f" (on the whole {show(amount)}{unit}: {show(rate * amount)}; on the part above {show(floor)}{unit}: "
            f"{show(rate * (amount - floor))})")


RELATION = {"alternatives": "one of", "combined": "all", "several": "not stated", "sanction_span": "span"}


RE_OTHERWISE = re.compile(r"\s*(?:그 ?밖|그 ?외|기타|이 ?외)")


def _held_to_base(record: dict, q: dict, got: dict, rules: Rules) -> tuple[dict, dict]:
    """(lookup, its result) with the amount a rate is taken of held to the ceiling or floor the annex puts on that
    amount; refused where the sentence does not show whether it limits that amount or what comes out."""
    if "of" not in q or q.get("unit") != "원":
        return q, got
    given = q["of"] if isinstance(q["of"], list) else [q["of"]]
    base = sum((number(x) for x in given), Fraction(0))
    for r in [*rules.of("cap"), *rules.of("floor")]:
        limit = calc_base.limit_of(r)
        if not limit:
            continue
        on, subject, top, floor = limit
        _heard(r, rules)
        if (base >= top) if floor else (base <= top):
            continue
        cell = {sq(str(v.get("of") or "")) for v in got["matched"]}
        if on != "base" or len(cell) != 1 or sq(subject) not in next(iter(cell)):
            raise Refuse(f"a limit of {show(top)}원 applies and whether it is on the amount the rate is taken of (here "
                         f"\"{', '.join(sorted(cell)) or '?'}\") or on the result is not shown: \"{r.get('source', '')}\"")
        q = {**q, "of": show(top)}
        got = _looked(record, q, rules)
        rules.use(r)
        rules.doubts.append(f"the rate is taken of {show(top)}원 and not of {show(base)}원: \"{r.get('source', '')}\"")
        base = top
    return q, got


def _amounts_taken(e, top: Fraction) -> list:
    """The amounts of the query a formula takes as they are: not those it holds to `top` itself (`["min", x, top]`)."""
    if isinstance(e, dict):
        return [x for g in (e["given"] if isinstance(e.get("given"), list) else [e.get("given")])
                if g is not None for x in [number(g)]] if e.get("unit", "원") in ("원", "") else []
    if isinstance(e, (int, float)) and not isinstance(e, bool):
        return [number(e)]
    if not isinstance(e, list) or not e:
        return []
    if e[0] == "min" and any(isinstance(x, dict) and "quote" in x and number(x["value"]) == top for x in e[1:]):
        return []
    return [x for y in e[1:] for x in _amounts_taken(y, top)]


def _heard(r: dict, rules: Rules) -> None:
    """The condition a limit's own sentence states ("…이 12억원을 초과하는 경우에는"), where the query states it, is read."""
    for c in r.get("conditions") or []:
        rules.said(" ".join(c.get("text", "").split()).rstrip(" .,"))


def _unheld_base(compute, rules: Rules) -> None:
    """A formula of the query that carries an amount beyond a limit on the base: which of its numbers is the base is
    not known."""
    for r in [*rules.of("cap"), *rules.of("floor")]:
        limit = calc_base.limit_of(r)
        if not limit or limit[3]:
            continue
        _heard(r, rules)
        for x in _amounts_taken(compute, limit[2]):
            if x > limit[2]:
                raise Refuse(f"the computation takes {show(x)} and the annex limits {limit[1]} to {show(limit[2])}원: "
                             f"give the amount as the lookup's \"of\", or hold it to that limit in the computation "
                             f"([\"min\", amount, the quoted limit]): \"{r.get('source', '')}\"")


def _lines(record: dict | None, text: dict | None) -> list:
    """The lines of the text of an annex: each line of a paragraph and of a cell; without the text, of the typed cells."""
    out: list = []
    for b in (text or {}).get("blocks", []):
        if b.get("t") == "p":
            out += str(b.get("text", "")).split("\n")
        elif b.get("t") == "tbl":
            paras = b.get("paras") or {}
            for i, row in enumerate(b.get("rows") or []):
                for j, v in enumerate(row):
                    out += paras.get(f"{i},{j}") or str(v).split("\n")
    if not out:
        out = [x for t in (record or {}).get("tables", []) for c in t["cells"]
               for x in str(c.get("literal", "")).split("\n")]
    return [x for x in out if x.strip()]


def _places(part: str, record: dict, rules: Rules) -> tuple[list, bool]:
    """([(what the place is under, its words)], is one of them in a drawing or a form) for every place of the annex the
    words of a quote stand in: a typed cell under its row and column labels, a label, a line of a paragraph."""
    edge, found, drawn = calc_expr.edged(part), {}, False
    for tb in record.get("tables", []):
        for c in tb.get("cells", []):
            rows = [" ".join(str(x).split()) for x in c.get("row_key") or []]
            columns = [" ".join(str(x).split()) for x in c.get("columns") or []]
            here = False
            if c.get("role") == "value" and re.search(edge, sq(c.get("literal", ""))):
                found[("cell", *rows, *columns)] = "under " + " and ".join(
                    f"the {n} \"{' / '.join(x)[:120]}\"" for n, x in (("row", rows), ("column", columns)) if x) \
                    if rows or columns else "in a cell under no label"
                here = True
            for label in [*rows, *columns]:
                if re.search(edge, sq(label)):
                    found[("label", label)] = f"in the label \"{label[:120]}\""
                    here = True
            drawn = drawn or here and "drawing_or_form" in [*(tb.get("doubt") or []), *(c.get("doubt") or [])]
    for line in (x for p in rules.paragraphs for x in str(p).split("\n")):
        if re.search(edge, sq(line)):
            found[("line", sq(line))] = f"in the line \"{' '.join(line.split())[:160]}\""
    return list(found.values()), drawn


def _alone_quotes(constants: list, record: dict, looked: list, lookups: list, rules: Rules, out: dict) -> None:
    """A quote that holds only a number, its unit and a bound does not say what the number measures. It is refused where
    that is really open and no cell is named: in a drawing or a form, or where the same words stand in several places
    under different labels. Elsewhere the labels the number stands under are said in a doubt."""
    named = [(record["tables"][got["table"]], got) for (_, got), q in zip(looked, lookups)
             if q.get("row") or q.get("column")]
    for c in constants:
        if not c.get("quote"):
            continue
        lines = calc_expr.holding(c["quote"], rules.lines)
        if lines:
            c["in"] = lines[:3]
        parts = re.split(r"\s+/\s+", c["quote"])
        alone = all(calc_expr.bare(p) for p in parts)
        given = c.get("row") or c.get("column")
        if given and (not re.search(r"[가-힣]{2}", " ".join([*c.get("row", []), *c.get("column", [])]))
                      or not _cell_of(c, record)):
            raise Refuse(f"the row and column given with the quote \"{c['quote']}\" show no cell that holds it, or name "
                         "it in no words")
        if not alone or any(sq(c["quote"]) in sq(x.get("literal", "")) and x.get("value") in got["matched"]
                            and list(x.get("row_key") or []) in got["labels"] for tb, got in named for x in tb["cells"]):
            continue
        places, drawn = _places(parts[0], record, rules)
        if drawn:
            raise Refuse(f"the quote \"{c['quote']}\" is a bare number of a drawing or a form: the annex does not say "
                         "in words what it measures")
        if given:
            out["doubts"] = sorted(set(out["doubts"]) | {
                f"what the quoted \"{c['quote']}\" measures is taken from the labels the query names for its cell: "
                f"{' / '.join([*c.get('row', []), *c.get('column', [])])}"})
            continue
        if len(places) > 1:
            raise Refuse(f"the quote \"{c['quote']}\" is a bare number that stands in {len(places)} places of the annex "
                         f"({'; '.join(places[:3])}): name its cell with \"row\" and \"column\" beside the quote")
        where = places[0] if places else f"in: \"{lines[0][:160]}\"" if lines else "in no typed cell"
        out["doubts"] = sorted(set(out["doubts"]) | {f"the quoted \"{c['quote']}\" is a bare number; it stands {where}"})


def _sources(record: dict, names: list, looked: list, constants: list) -> list[dict]:
    """Where each number of a computation was taken from: the cell of each lookup it uses, and the line or cell of each
    quote."""
    out = []
    for name, got in looked:
        cells = record["tables"][got["table"]]["cells"]
        found = [c for c in cells if c.get("value") in got["matched"] and list(c.get("row_key") or []) in got["labels"]]
        out += [{"name": name, "from": "a cell", "text": " ".join(str(c.get("literal", "")).split())[:300],
                 "row": [str(x) for x in c.get("row_key") or []], "column": [str(x) for x in c.get("columns") or []]}
                for c in found[:3]]
    out += [{"name": c["value"], "from": "a quote", "quote": c["quote"], "text": " / ".join(x[:300] for x in c.get("in") or [])}
            for c in constants if c.get("quote")]
    return out


def _cell_of(constant: dict, record: dict) -> bool:
    """Is there a typed cell, of the row and column words given with a quoted constant, that holds the quoted words in
    itself or in one of its labels?"""
    flat, rows, columns = sq(constant["quote"]), constant.get("row", []), constant.get("column", [])
    for tb in record.get("tables", []):
        for x in tb.get("cells", []):
            labels = [str(w) for w in x.get("row_key") or []]
            heads = [p for w in x.get("columns") or [] for p in str(w).split(" / ")]
            if x.get("role") == "value" and any(flat in sq(w) for w in [x.get("literal", ""), *labels, *heads]) \
                    and _has_path(labels, rows) and all(_has(heads, w) for w in columns):
                return True
    return False


def _looked(record: dict, q: dict, rules: Rules) -> dict:
    """`resolve`, with the case of a cell that lists one value per case decided: stated, assumed for an outcome, or
    (of several) the last one when the others are not the case. One case alone has to be stated."""
    try:
        return resolve(record, q)
    except ByCase as e:
        # "그 밖의 경우" is the case when the named ones are not: asked last, wherever the cell lists it
        cases = sorted(e.cases, key=lambda c: bool(RE_OTHERWISE.match(c)))
        for i, label in enumerate(cases):
            words = f"the case is \"{label}\""
            got = rules.said(label)
            if got is None:
                got = rules.said(words)
            if got is None:
                got = rules.assume.get(key_of(words))
            if got is None:
                if len(cases) == 1:
                    raise
                if i == len(cases) - 1:
                    got = True
                else:
                    raise Branch(key_of(words), words, "the cell lists a value for each of the cases "
                                 + ", ".join(f"\"{c}\"" for c in e.cases)) from None
            if got:
                return resolve(record, {**q, "_case": label})
        raise


def _parts_of(matched: list) -> dict | None:
    """The sanctions of a cell that names several, and how the annex relates them."""
    for v in matched:
        if v["type"] in RELATION:
            parts = v.get("options") or v.get("measures") or [x for x in (v.get("from"), v.get("to")) if x]
            said = [p if isinstance(p, str) else p.get("value") or p.get("action", "")
                    + "".join(f" {x['value']}{x['unit']}" for x in p.get("period") or []) for p in parts]
            return {"relation": RELATION[v["type"]], "parts": said} if said else None
    return None


RE_GOODS = re.compile("회수|폐기")          # what is done with the goods, beside the suspension


def _one_period(record: dict, q: dict, rules: Rules) -> tuple | None:
    """A cell of measures that all apply, one of them a suspension with a period: (the other measures, that one)."""
    try:
        got = _looked(record, q, rules)
    except Refuse:
        return None
    if got["kinds"] != ["combined"]:
        return None
    v = got["matched"][0]
    periods = [m for m in v.get("measures", []) if m["type"] == "suspension"]
    if len(periods) != 1 or len(periods[0].get("period") or []) != 1:
        return None
    return [m.get("value") for m in v["measures"] if m is not periods[0]], periods[0]


# an annex that states what has to be had: its "… 이상" cells are minimums
RE_REQUIREMENT = re.compile(r"요건|(?:등록|허가|지정|면허|인가|시설|인력) ?기준")


def _shortfall(compute) -> bool:
    """"a" less an amount of the case: what is still missing of a requirement."""
    return isinstance(compute, list) and len(compute) == 3 and compute[0] in ("-", "sub") and compute[1] == "a" \
        and isinstance(compute[2], dict) and "given" in compute[2]


def _multiplied(compute, name: str) -> bool:
    def uses(e) -> bool:
        return e == name or isinstance(e, list) and any(map(uses, e[1:]))
    if not isinstance(compute, list) or not compute:
        return False
    return compute[0] in ("*", "×", "mul") and uses(compute) or any(_multiplied(x, name) for x in compute[1:])


def _foreign_amount(query: dict, record: dict, rules: Rules, out: dict) -> None:
    """A lookup of an amount in a foreign currency. The general rules, the ceilings and computations are about won:
    a query that asks for any of them is refused."""
    if asked := [k for k in ("facts", "compute", "b") if query.get(k)]:
        raise Refuse(f"an amount in a foreign currency is looked up only: \"{asked[0]}\" is not applied to it")
    got = resolve(record, query)
    out.update(status="value", value=show(got["value"][0]), unit=got["currency"],
               doubts=[*got["doubts"], *(["no general rule of the annex is applied to an amount in a foreign currency"]
                                         if rules.unread() or (rules.record or {}).get("rules") else [])])


def _answer(query: dict, record: dict, rules: Rules, out: dict) -> None:
    facts = query.get("facts", {})
    if facts.get("unsupported"):
        raise Refuse(f"needs a rule this calculator does not apply: {facts['unsupported']}")
    if query.get("unit") in CURRENCY:
        _foreign_amount(query, record, rules, out)
        return
    formula = _is_formula(query)
    lookups = [] if formula else _lookups(query)
    names = "abcdefgh"
    if len(lookups) > len(names):
        raise Refuse("too many lookups")
    offence = facts.get("offence")
    if isinstance(offence, dict) and "count" not in offence:
        raise Refuse("facts.offence needs \"count\": the offence number, or \"unknown\" with the earlier ones")
    for q in [query, *lookups]:
        for key in ("row", "column", "section"):
            if key in q and not (isinstance(q[key], list) and all(isinstance(w, str) for w in q[key])):
                raise Refuse(f"\"{key}\" is a list of words, not {q[key]!r}")
    counted = isinstance(offence, dict) and offence.get("count") == UNKNOWN
    rules.record = calc_steps.released(rules.record, calc_steps.bound(offence, lookups))
    if isinstance(offence, dict) and not counted:
        _count_words(offence, lookups, record)
    if counted:
        at = offence.get("of", "a")
        if formula or at not in list(names[:len(lookups)]):
            raise Refuse("offence \"of\" names the lookup the earlier dispositions belong to: \"a\", \"b\", ...")
        n = names.index(at)
        words = [w for k in ("row", "column") for w in lookups[n].get(k, [])]
        if sum(bool(RE_OFFENCE_WORD.match(w)) for w in words) != 1:
            raise Refuse("an unknown offence count needs one \"N차\" or \"N회\" word in the query to set")
        rules.rows = _rows_of(record, lookups[n])
        count = str(_window(offence, rules))
        rules.rows = []
        lookups[n] = {**lookups[n], **{k: [RE_OFFENCE_WORD.sub(count, w) for w in lookups[n].get(k, [])]
                                       for k in ("row", "column")}}
    rules.table_record = record
    lookups, stepped = _step_sanction(lookups, offence, rules, query)
    if stepped and stepped[0] == "times":
        query = {**query, "compute": ["mul", stepped[1], "a"]}
    combining = facts.get("combine")
    vals: dict = {}
    units: dict = {}
    periods = []
    looked: list = []                       # (name, what the lookup found)
    suspends = False                        # a looked-up cell states a suspension
    rules.table_basis = [c["literal"] for tb in record.get("tables", []) for c in statute.basis_cells(tb)]
    cells = [c for tb in record.get("tables", []) for c in tb.get("cells", [])]
    rules.table_words = sq(" ".join(str(c.get("literal", "")) for c in cells))
    rules.suspensions = {sq(v["action"]) for c in cells
                         if (v := c.get("value")) and v.get("type") == "suspension" and v.get("action")}
    rules.cancellations = {sq(v["value"]) for c in cells if (v := c.get("value")) and v.get("type") == "action"
                           and re.search(r"(?:취소|말소|폐쇄)$", sq(v.get("value") or ""))}
    kinds = []                              # per lookup, the sanction: a cell's word or its suspension
    beside = None                           # measures beside the suspension whose period is computed
    if facts.get("repetitions") is not None and len(lookups) == 1 and lookups[0].get("unit") == "action" \
            and "compute" not in query and not combining \
            and not any(facts.get(k) for k in ("reduce", "aggravate", "combine")) \
            and (two := _one_period(record, lookups[0], rules)):
        beside = two
        lookups = [{**lookups[0], "unit": "susp", "_measure": True}]
    lookups = list(lookups)
    if len(lookups) == 1 and lookups[0].get("unit") == "원" and _shortfall(query.get("compute")) \
            and RE_REQUIREMENT.search(str(record.get("title") or "")):
        lookups[0] = {**lookups[0], "_minimum": True}
    if (said := facts.get("grade_shift")) is not None:
        if len(lookups) != 1 or combining or facts.get("reduce") or facts.get("aggravate"):
            raise Refuse("facts.grade_shift moves the row of one lookup: nothing is combined or adjusted beside it")
        lookups[0], sentence = calc_grade.shift(record, rules.record, lookups[0], said)
        rules.applied.append({"kind": "grade_shift", "origin": "query", "source": sentence})
        out["doubts"].append(f"the grade is moved by \"{sentence[:200]}\": that the case is one it speaks of is the "
                             "query's statement, not checked")
    together: list = []                     # (the other measures, the suspension) of cells that name several
    if not beside and not any(facts.get(k) for k in ("reduce", "aggravate")):
        for index, q in enumerate(lookups):
            if q.get("unit") in ("susp", "개월", "일") \
                    and (two := _one_period(record, {**q, "unit": "action"}, rules)) \
                    and all(RE_GOODS.search(str(x)) for x in two[0]):
                together.append(two)
                lookups = [*lookups[:index], {**q, "_measure": True}, *lookups[index + 1:]]
        if together:
            beside = (list(dict.fromkeys(x for others, _ in together for x in others)), together[0][1])
    for index, (name, q) in enumerate(zip(names, lookups)):
        word = False
        try:
            got = _looked(record, q, rules)
        except Refuse as e:
            # "unit" is the unit of the cell; a rate asked in the unit of the amount computed from it is still a rate
            rate = None
            if q.get("unit") == "원" and query.get("compute", "a") != "a":
                try:
                    rate = _looked(record, {**q, "unit": "ratio"}, rules)
                except Refuse:
                    rate = None
                # only a bare rate: a share "of" another charge says more than its number
                if rate is not None and not all(v.get("type") in ("rate", "range", "number") for v in rate["matched"]):
                    rate = None
            if rate is not None:
                q = lookups[index] = {**q, "unit": "ratio"}
                got = rate
            elif not combining or q.get("unit") == "action":
                raise
            else:
                try:                        # a sanction without a period beside one with one
                    got, word = _looked(record, {**q, "unit": "action"}, rules), True
                except Refuse:
                    raise e from None
        if q.get("unit") == "action" and not word and not combining and query.get("compute", "a") == "a" \
                and (facts.get("reduce") or facts.get("aggravate")) and len(lookups) == 1 \
                and (period := _as_period(record, q, got, rules)):
            q, got = period
            lookups[index] = q
            out["disposition"] = got["matched"][0]["action"]
        q, got = _held_to_base(record, q, got, rules)
        lookups[index] = q
        looked.append((name, got))
        rules.row_exceptions(got.get("notes") or [])
        rules.cell_conditions(got.get("conditions") or [], q)
        if not combining:
            rules.one_of_each(name, got, q, query.get("compute", "a"))
        adjusted = any(facts.get(k) for k in ("reduce", "aggravate", "combine"))
        if "compute" in query and (open_ := [x for x in got.get("rule_cells") or [] if rules.said(x) is None]):
            raise Refuse("the table states a sentence in a cell of its own, over the looked-up row, that may limit or "
                         "change what is computed, and no reading applies it (facts.holds / not_holds with the whole "
                         f"sentence or its id {id_of(key_of(open_[0]))} says the computation takes it into account): "
                         f"\"{open_[0][:300]}\"")
        if "text" in got["kinds"] and (adjusted or "compute" in query):
            raise Refuse("the cell is read as words only: no computation and no general rule is applied to it")
        if adjusted and any(v["type"] == "action" and action_guard(v.get("value") or "") == "sequence"
                            for v in got["matched"]):
            raise Refuse(f"the cell states a sequence or a condition with the measure (\"{got['value']}\"): no "
                         "general rule is applied to the measure it ends in")
        if two := next((k for k in TWO if k in got["kinds"]), None):
            if any(facts.get(k) for k in ("reduce", "aggravate", "combine")):
                raise Refuse("the cell names two sanctions and no general rule is applied to the two")
            out["doubts"] = sorted(set(out["doubts"]) | {TWO[two]})
            out["parts"] = _parts_of(got["matched"])
        if bare := next((k for k in UNNUMBERED if k in got["kinds"]), None):
            if any(facts.get(k) for k in ("reduce", "aggravate", "combine")):
                raise Refuse(f"{UNNUMBERED[bare]}: no general rule is applied to it")
            out["doubts"] = sorted(set(out["doubts"]) | {UNNUMBERED[bare]})
        if got["per_bracket"] and query.get("compute", "a") != name:
            raise Refuse(f"the rate of the cell is per {got['per_bracket']} and its rows are bracketed in "
                         f"{got['per_bracket']}: whether it is charged on the whole quantity or on the part above the "
                         "bracket floor is not said, so it is not put into a computation" + _part_above(got, q))
        if "per_unit" in got["kinds"]:
            _bounds_read(rules)
            if rules.of("cap"):
                out["doubts"] = sorted(set(out["doubts"]) | {"a charge per unit: check it against the ceiling \""
                                                             + rules.of("cap")[0].get("source", "")[:120] + "\""})
        acts = [sq(got["value"])] if word else got["actions"]
        if not acts and q.get("unit") == "action" and isinstance(got["value"], str):
            acts = [sq(got["value"])]
        rules.actions.append(acts)
        if len(lookups) == 1 and q.get("unit") == "원" and not word and len(got["matched"]) == 1 \
                and "1일" in str(got["matched"][0].get("per") or "") and isinstance(got["value"], tuple) \
                and got["value"][0] == got["value"][1]:
            rules.daily = got["value"][0]
        kinds.append(acts[0] if len(acts) == 1 else "")
        rules.rows += [row_path(x) for x in got["labels"]]
        hos = calc_scope.headings(record)
        rules.places += [(hos[n], row_path(x) or calc_scope.section_mok(record["tables"][n].get("section")))
                         for x, n in zip(got["labels"], got["row_tables"])]
        rules.item_rows += [(*place, x) for place, x in zip(rules.places[-len(got["labels"]):], got["labels"])] \
            if got["labels"] else []
        rules.heads.append(_heads(record, got))
        periods.append(got["period"])
        if rules.cites is not None:
            named = _cites(record, got)
            rules.cites = None if named is None else [*rules.cites, *named]
        if rules.basis is not None:
            named = statute.basis_of(record, got["matched"])
            # a table whose legal basis is a key of its rows, not a column: the citation as the annex's other rows key it
            named = named or [str(x) for labels in got["labels"] for x in labels
                              if (statute.text_key(str(x)), statute.SANCTION) in (rules.ceilings or {})] or None
            rules.basis = None if named is None else [*rules.basis, *named]
        suspends = suspends or "suspension" in got["kinds"]
        out["doubts"] = sorted(set(out["doubts"]) | set(got["doubts"]))
        v, units[name] = got["value"], "action" if word else q.get("unit")
        if not word and q.get("unit") == "susp":
            vals[f"{name}.mo"], vals[f"{name}.day"] = v["mo"], v["day"]
            units[f"{name}.mo"], units[f"{name}.day"] = "개월", "일"
            v, units[name] = _scalar_duration(v)
            want = {"day": "일", "month": "개월"}.get(facts.get("as"))
            if want:
                md = rules.month_days()
                months, days = vals[f"{name}.mo"], vals[f"{name}.day"]
                v = ((months[0] * md + days[0], months[1] * md + days[1]) if want == "일"
                     else (months[0] + days[0] / md, months[1] + days[1] / md))
                units[name] = want
        vals[name] = v
    for name, q in zip(names, lookups):
        if name in vals and not isinstance(vals[name], (str, Refuse)) and isinstance(q.get("unit"), str):
            found = next((g for n, g in looked if n == name), None)
            banded = calc_bands.check(record["tables"][found["table"]], q, found["matched"]) if found else None
            if isinstance(banded, str):
                rules.found_grounds.append({"source": f"{q.get('annex') or query.get('annex')}: {banded}",
                                            "why": "which amount the rate is taken of is not said"})
            elif banded:
                vals[name] = banded[0]
                rules.applied.append({"kind": "rate_by_band", "origin": "pattern", "source": banded[1]})
    rules.looked_labels = [x for _, got in looked for labels in got["labels"] for x in labels]
    rules.taken |= {s for s in (" ".join(t.split()) for t in rules.unread())
                    if re.search(TOPICS["cap"], s) and _of_other_rows(s, rules)}
    _own_case(rules, lookups, any(q.get("unit") == "원" for q in lookups))
    _beside(record, rules, {got["table"] for _, got in looked}, query.get("compute"))
    _added_to_a_part(record, {got["table"] for _, got in looked}, query.get("compute"))
    if "compute" not in query:
        _not_a_basis(record, looked)
    if not combining and len(lookups) > 1:
        read = {n.split(".")[0] for n in _variables(query.get("compute", "a"), {
            f"{n}{x}" for n in names for x in ("", ".mo", ".day")})}
        if left := [n for n in names[1:len(lookups)] if n not in read]:   # "a" is the query itself
            raise Refuse(f"the query looks up {', '.join(left)} and neither facts.combine nor the computation uses "
                         "it: the annex may have a rule for several violations, so an answer on the others alone "
                         "would hide it")
    constants: list = []
    compute = query.get("compute", "a")
    if "compute" in query:
        compute, consts, constants = calc_expr.prepare(compute, rules.texts, formula)
        periods_of = {n for n, q in zip(names, lookups) if q.get("unit") in ("susp", "개월", "일")}
        if calc_each.adds_periods(compute, periods_of) \
                and (said := calc_each.sentence(rules.record, rules.paragraphs)):
            raise Refuse("the computation adds looked-up periods and the annex disposes of each violation on its own: "
                         f"\"{said[:300]}\"")
        _unheld_base(query["compute"], rules)
        _alone_quotes(constants, record, looked, lookups, rules, out)
        for k, (x, u) in consts.items():
            vals[k], units[k] = (x, x), u
    if formula:
        try:
            unit = _unit_of(compute, units, query) or None
            why = "it is a bare number"
        except Refuse as e:
            unit, why = None, str(e)
        currency = _currency(constants) if unit in (None, "ratio") else None
        if unit is None or currency:
            # an answer in words has no unit, and a ceiling or a floor of an amount has nothing to act on
            words = _words_only(compute, vals)
            if any(facts.get(k) for k in ("reduce", "aggravate", "round", "combine")) \
                    or not words and (rules.of("cap") or rules.of("floor")):
                raise Refuse(f"a general rule may apply and the unit of the formula is not known: {why}")
            if currency:
                unit = currency
            elif not words:
                out["doubts"].append(f"the unit is not stated: {why}")
    else:
        unit = units["a"]
        if compute != "a":
            try:
                unit = _unit_of(compute, units, query) or unit
            except Refuse as e:
                if any(facts.get(k) for k in ("reduce", "aggravate", "round", "combine")) or rules.of("cap") \
                        or rules.of("floor"):
                    raise Refuse(f"a general rule may apply and {e}") from None
                unit = None                 # the value is the expression's; the query's label is not repeated
                out["doubts"].append(f"the unit is not stated: {e}")
    _at_most(constants, compute, out)
    for c in constants:
        if c.get("from") == "the question" and not c["unit"]:     # a count: what a query may have worked out itself
            out["doubts"] = sorted(set(out["doubts"]) | {f"the computation takes the count {c['value']} from the question "
                                                         "(\"given\"): that the question states it is not checked"})
    rules.part_quotes = {number(c["value"]) for c in constants if c.get("quote")}
    rules.money = unit == "원"
    sanctions = [a for acts in rules.actions for a in acts if a] + [sq(v) for v in vals.values() if isinstance(v, str)]
    if isinstance(offence, dict) and not counted:
        every, rules.rows = rules.rows, _rows_of(record, lookups[0]) if lookups else []
        _window(offence, rules)
        rules.rows = every
    if combining:
        if len(lookups) < 2:
            raise Refuse("combining needs a second lookup \"b\"")
        parts = [vals[n] for n in names[:len(lookups)]]
        for v in parts:
            if isinstance(v, Refuse):
                raise v
        parts_units = [units[n] for n in names[:len(lookups)]]
        kept = _set_aside(rules, kinds, out)
        parts, parts_units = [parts[i] for i in kept], [parts_units[i] for i in kept]
        kinds, periods = [kinds[i] for i in kept], [periods[i] for i in kept]
        rules.kinds = kinds
        rules.sum_said = _sum_said(parts, parts_units)
        rules.standards = _compared(parts, parts_units, periods) if len(parts) > 1 else ""
        worded = [isinstance(v, str) for v in parts]
        longer = _longer_of_two(parts, parts_units, periods, kinds, facts, rules) if combining == "heaviest" else None
        if longer is not None:
            vals["a"], unit = parts[longer], parts_units[longer]
            periods = [periods[longer]]
        elif len(parts) == 1:                             # the others are only added beside it
            vals["a"], unit = parts[0], parts_units[0]
            for r in rules.usable("heaviest"):          # one standard: there is nothing to add to it
                rules.use(r)
        elif len(set(worded)) > 1 or all(worded) and len({sq(v) for v in parts}) > 1:
            if combining != "heaviest" or not all(kinds):
                raise Refuse("only numbers of one unit can be added: a sanction without a period is among them")
            n = _heaviest_kind(kinds, record)
            _no_addition(rules, "the other standard has no period to add")
            vals["a"], unit = parts[n], parts_units[n]
            periods = [periods[n]]
        elif all(worded):
            if len(set(periods)) > 1:
                raise Refuse("standards of one kind and different periods are asked as words: ask them as \"susp\"")
            _no_addition(rules, "these standards have no period to add")
        elif len(set(parts_units)) > 1:
            if not set(parts_units) <= {"일", "개월"}:
                raise Refuse("only numbers of one unit can be combined")
            n = _longer(list(zip(parts, parts_units))) if combining == "heaviest" else None
            try:
                month, rules.month = rules.month, None
                try:
                    md = rules.month_days()
                finally:
                    rules.month = month
            except Refuse:
                missing = f"{' and '.join(sorted(set(parts_units)))} need the days of a month, which no rule of this " \
                          "annex states"
                if month is None:
                    raise NeedsMonth from None
                if month:       # the answer is kept in the unit of the longer standard, to be compared across lengths
                    want = parts_units[n] if n is not None else "개월"
                    days = [(x[0] * month, x[1] * month) if u == "개월" else x for x, u in zip(parts, parts_units)]
                    got = _combine(combining, days, facts, rules)
                    vals["a"] = tuple(y / month for y in got) if want == "개월" else got
                    unit = want
                elif n is None:
                    raise Refuse(missing) from None
                else:
                    _no_addition(rules, missing)
                    vals["a"], unit = parts[n], parts_units[n]
            else:
                parts = [(x[0] * md, x[1] * md) if u == "개월" else x for x, u in zip(parts, parts_units)]
                vals["a"], unit = _combine(combining, parts, facts, rules), "일"
        else:
            vals["a"] = _combine(combining, parts, facts, rules)
        rules.money = unit == "원"

    if "compute" not in query and isinstance(vals.get("a"), Refuse):
        if any(facts.get(k) for k in ("reduce", "aggravate", "round", "combine")):
            raise vals["a"]
        grounds = _open_grounds(rules, sanctions)
        out["unread"] = _bearing(rules, facts, len(lookups) > 1, [])
        out.update(status="value", value=f"{show_span(vals['a.mo'])};{show_span(vals['a.day'])}", unit="개월;일",
                   unadjusted=_unadjusted(rules, facts, ""), open_grounds=grounds,
                   review_candidate=out["review_candidate"] or bool(grounds))
        return
    x = evaluate(compute, vals, rules.number_rule)
    if not isinstance(x, str) and x[1] is None:
        if any(facts.get(k) for k in ("reduce", "aggravate", "round")):
            raise Refuse("an amount that is not stated is part of the value: no general rule can be applied to it")
        out["doubts"].append("an amount that the case does not state is added: the value is the lower end only")
    table_word = x if isinstance(x, str) else ""
    stated = table_word                             # the disposition of the table with its period
    if table_word and periods and periods[0] and compute == "a" and \
            (query.get("unit") == "action" or unit == "action"):
        stated = f"{table_word} {periods[0]}"

    raised = bool(facts.get("combine"))
    ground = facts.get("ground")
    if isinstance(x, str) and any(facts.get(k) for k in ("aggravate", "round")):
        raise Refuse("a general rule on an amount cannot apply to words")
    reduce = bool(facts.get("reduce"))
    rules.unreduced = None if isinstance(x, str) or x[1] is None else x
    if reduce and isinstance(x, str):
        rules.words = x
    if reduce:
        barred = rules.excluded(r"감경|줄[이여일]")
        for r in barred:
            stated_cases = rules.clauses(r, "conditions") or r.get("sets_aside")
            if r["params"].get("what") != "no reduction" or not stated_cases:
                raise Refuse(f"an exclusion of the reduction applies: \"{r.get('source', '')[:120]}\"")
            rules.use(r)
            reduce = False                     # the case it names holds: the table's amount stays
        excepts = any(RE_ARREARS.fullmatch(c.get("text", "").rstrip(" .")) for r in rules.of("reduction")
                      for c in r.get("unless") or [])
        if facts.get("arrears") and not barred and not excepts:
            raise Refuse("whether arrears block the reduction is not read")
    if reduce and isinstance(x, str):
        got = _step_replacement(x, record, lookups, offence, rules) if len(lookups) == 1 else None
        got = got or _replace(x, rules)
        if got is not None:
            x, unit, disposition, may = got
            out["disposition"] = disposition
            if may:                         # a power: the authority may also leave what the table says
                out["otherwise"] = stated
    elif reduce and any(r["params"].get("mode") == "per_ground" for r in rules.of("reduction")):
        x = _floor(_per_ground(x, unit, "reduction", facts, rules), unit, x, rules)
    elif reduce:
        rules.check_read("reduction")
        fitting = rules.apart(rules.usable("reduction", _states_fraction))
        if fitting or not any(map(_states_fraction, rules.of("reduction"))):      # else: none is about the case
            f = rules.fraction("reduction", fitting, ground)
            before = x
            x = _floor((x[0] * (1 - f), x[1]), unit, before, rules)
    open_above = not isinstance(x, str) and x[1] is None
    if open_above and (raised or facts.get("aggravate") or facts.get("round")):
        raise Refuse("the replacement states no upper bound, so nothing can be added to it or cut from it")
    if facts.get("aggravate") and any(r["params"].get("mode") == "per_ground" for r in rules.of("aggravation")):
        x, raised = _per_ground(x, unit, "aggravation", facts, rules), True
    elif facts.get("aggravate"):
        for r in rules.excluded(r"(?:가중|늘[려리])\S* [^.,]{0,10}(?:수 없|않)"):
            raise Refuse(f"an exclusion of the aggravation applies: \"{r.get('source', '')[:120]}\"")
        rules.check_read("aggravation")
        fitting = rules.usable(
            "aggravation", lambda r: _states_fraction(r) and r["params"].get("object") != "heaviest standard")
        added = [r for r in rules.of("aggravation") if _adds(r)]
        if added and not any(_states_fraction(r) and r["params"].get("object") != "heaviest standard"
                             for r in rules.of("aggravation")):
            added = rules.usable("aggravation", _adds)        # an unstated condition of one stays open
            if len(added) > 1:
                raise Refuse("two surcharges of the annex apply and how they add up is not said")
            for r in added:
                rules.use(r)
                f = number(r["params"]["fraction"])
                x, raised = (x[0] * (1 + f), x[1] * (1 + f)), True
        elif fitting or not any(_states_fraction(r) and r["params"].get("object") != "heaviest standard"
                              for r in rules.of("aggravation")):
            f = rules.fraction("aggravation", fitting, ground)
            x, raised = (x[0], x[1] * (1 + f)), True
            # one ordered raise is enough where the query states its case in its own words: a raise that is only
            # permitted beside it does not bring the bare standard back
            stated = any(mandatory(r) and r.get("conditions")
                         and all(rules.said(c["text"]) for c in r["conditions"] if c.get("text")) for r in fitting)
            if f and fitting and (all(map(mandatory, fitting)) or stated):
                rules.open_below = True
    if facts.get("grounds") is not None and not any(r["params"].get("mode") == "per_ground" for r in rules.applied_records):
        raise Refuse("the case states a number of grounds and no amount per ground was applied")
    sanction = sq(kinds_of[0]) if (kinds_of := [k for k in kinds if k]) else ""
    repeated = facts.get("repetitions")
    if repeated is not None:
        x, raised = _repeated(x, unit, repeated, facts, rules, sanction), True
    if not isinstance(x, str) and not open_above:
        x = _cap(x, unit, raised, facts, rules)
    if not isinstance(x, str) and unit == "원":
        x = _sum_cap(x, looked, compute, rules)
    if not isinstance(x, str) and unit == "원":
        x = _amount_floor(x, rules)
        named = " ".join([str(w) for q in lookups for k in ("section", "row", "column") for w in q.get(k, [])]
                         + [str(record["tables"][g["table"]].get("section") or "") for _, g in looked])
        x = _act_money(x, rules, len(lookups) == 1 and not combining and "ceiling" not in facts, named)
    sanctioned = suspends or out["disposition"] is not None
    if not isinstance(x, str) and sanctioned and unit in ("개월", "일"):
        x = _act_ceiling(x, unit, rules)
        open_above = x[1] is None
        if "ceiling" in facts and not rules.used_ceilings:
            top = number(facts["ceiling"])
            if x[1] is None or x[1] > top:
                rules.used_ceilings.append({"ref": "facts", "value": show(top), "unit": unit, "source": "facts",
                                            "looked_up": None, "differs": False, "uid": None, "sentence": None})
                x, open_above = (min(x[0], top), top), False
    elif isinstance(x, str) and periods and periods[0] and (m := re.fullmatch(r"(\d+)(개월|일)", periods[0])):
        if _act_ceiling((number(m[1]), number(m[1])), m[2], rules, False) != (number(m[1]), number(m[1])):
            used = rules.used_ceilings.pop()
            rules.found_grounds.append({"source": used["sentence"], "why": f"the period of the table ({periods[0]}) is "
                                        f"above the {used['value']}{used['unit']} the Act allows"})
    if unit == "원":
        _unread_money(rules)
    _whole_days(x, unit, rules)
    _deemed_repeat(lookups, offence, rules)
    if facts.get("round"):
        rules.check_read("rounding")
        fitting = rules.usable("rounding", lambda r: r["params"].get("mode") in ("down", "half_up"))
        step, mode = rules.one("rounding", fitting, lambda r: (_amount(r["params"].get("below", ""), unit, rules),
                                                               r["params"]["mode"]))
        if not step:
            raise Refuse("the unit of the rounding rule cannot be read")
        if mode == "half_up":
            half = {_amount(r["params"].get("half", ""), unit, rules) for r in fitting}
            if half != {step / 2}:
                raise Refuse("the half of the rounding rule is not half of its unit")
            x = tuple((v + step / 2) // step * step for v in x)
        else:
            x = ((x[0] // step) * step, (x[1] // step) * step)
        rules.doubts += [f"rounding: {r['note']}" for r in fitting if r.get("note")]
    if facts.get("reduce"):
        before, x = x, _exemptions(x, unit, rules, reduce)
        if x != before:
            open_above = not isinstance(x, str) and x[1] is None
            if not isinstance(x, str) and x[1] == 0 or x == "면제":
                out["otherwise"] = out["disposition"] = None
    below = rules.open_below and not isinstance(x, str)
    if below and not open_above and x[1] <= x[0]:       # a cap leaves nothing above the standard
        rules.doubts.append("the aggravation is mandatory and a cap leaves no period above the standard")
        below = False
    spread = not isinstance(x, str) and x[0] != x[1] or out["otherwise"] is not None or below
    if open_above:
        value = f"{show(x[0])}.."
    else:
        value = stated if isinstance(x, str) and x == table_word else _words(x)
        value = f">{value}" if below else value
    out["open_below"] = below
    named_as = None
    if len({k for k in kinds if k}) <= 1 and not rules.calendar_cap:
        to, named_as = _heavier(x, unit, rules, sanction)
        if to:
            value, unit, spread, below, open_above, constants = to, "action", False, False, False, []
            out["otherwise"] = out["disposition"] = None
    if not isinstance(x, str) and (worded := _calendar_words(x, unit, rules)):
        if facts.get("round") or beside:
            raise Refuse("a ceiling of months binds a number of days: nothing is cut or put beside it")
        value, unit, spread = *worded, ".." in worded[0] or out["otherwise"] is not None
        out["doubts"] += [d for d in rules.doubts if d not in out["doubts"]]
    if lost := calc_steps.unheld(rules.record, [a.get("source", "") for a in rules.applied]):
        raise Refuse(f"the sentence names a share that no rule read from it holds: \"{lost[:200]}\"")
    grounds = _open_grounds(rules, sanctions)
    out["unread"] = _bearing(rules, facts, len(lookups) > 1 or bool(combining), constants)
    if beside and not isinstance(x, str):
        others, measure = beside
        named = {RE_OBJECT_NAMED.sub("", a[0]) for a in rules.actions if a and a[0]}
        action = measure["action"] if len(named) <= 1 else "정지"      # several kinds are combined: none is picked
        value = " 및 ".join([*others, f"{action} {value}{unit}"])
        unit = "action"
    elif named_as and unit in ("개월", "일") and not out["otherwise"]:
        value, unit = f"{named_as} {value}{unit}", "action"
    out.update(status="range" if spread else "value", value=value, unit=unit, open_above=open_above,
               open_grounds=grounds,
               unadjusted=_unadjusted(rules, facts, table_word), constants=constants, formula_from_text=formula,
               review_candidate=spread or formula or bool(rules.applied or rules.ruled_out or grounds)
               or any(u["topic"] in ("maximum", "exclusion", "floor") for u in out["unread"]))
    _bounded_quote(query.get("compute"), out)
    if "compute" in query:
        out["sources"] = _sources(record, names, looked, constants)
    if len(looked) == 1 and not combining and query.get("compute", "a") == "a" \
            and not any(facts.get(k) for k in ("reduce", "aggravate")) \
            and len(rules.row_open) == 1 and rules.row_open[0]["holds"] is True:
        if other := _other_row(record, looked[0][1], rules.row_open[0]["source"], out):
            out["row_other"] = other
