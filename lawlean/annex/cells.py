# SPDX-License-Identifier: Apache-2.0
"""Value cells that hold more than one thing: several sanctions, cases listed in the cell, a charge that grows with an
excess, a period given by reference. Every part of the cell has to be read, or the cell stays untyped.

A new type keeps the words in "value", so a reader that does not know it finds no number in it."""
from __future__ import annotations

import re

from . import values

WON = values.WON
# measures that the plain patterns do not name
RE_MORE_ACTION = re.compile(r"^(?:(?:영업장|사업장)\s?폐쇄(?:\s?명령)?|면직|공시\s?취소)$")
# said only beside a sanction: what is done with the goods
RE_DISPOSE = re.compile(r"^(?:(?:해당|당해)\s?)?(?:제품|품목|음식물)(?:\s?및\s?원료)?\s?(?:의\s?)?"
                        r"(?:회수(?:\s?[ㆍ·]\s?(?:폐기|(?:양\s?)?도\s?금지))?|폐기)$")
# a suspension that says what of the business stops: "해당 품목 제조ㆍ수입업무정지 3개월", "전 제조업무정지 1개월",
# "해당 명칭의 비료 영업정지 2개월"
_KIND = r"(?:제조|수입|판매|영업|업무|시험|검사|광고)"
_OBJECT = (r"(?:(?:해당\s?)?(?:품목(?:\s?[ㆍ·]\s?원제)?(?:\s?[ㆍ·]\s?제품)?(?:의)?|제품|제제\s?또는\s?제형|명칭의\s?비료|"
           r"시험\s?[ㆍ·]\s?검사)\s?|전(?:\s?\(全\))?\s)")
RE_SCOPED = re.compile(rf"^(?P<action>(?P<object>{_OBJECT})?{_KIND}(?:\s?\(\s?수입\s?\))?(?:\s?(?:[ㆍ·]|및)\s?{_KIND})*"
                       r"(?:\s?업무)?\s?정지)\s?(?P<open>\(\s?)?(?P<a>\d+)\s?(?P<au>개월|일|년)(?(open)\s?\))$")
# "3개월 정지": the permit the column names stops for that long
RE_STOPPED = re.compile(r"^(?P<a>\d+)\s?(?P<au>개월|일|년)\s?정지$")
# orders with a name of their own, and one withdrawal of two kinds of permission
RE_NAMED_ORDER = re.compile(r"^(?:개선|시설\s?개선|시설\s?개수|개수|업무\s?개선|표시\s?변경|선임|환경기술인\s?선임|조치|공사\s?중지|"
                            r"사용\s?중지|조업\s?정지|보완|제출|노선\s?폐지|원상\s?회복|이행|이전|철거|폐쇄)\s?명령$")
RE_PERMITS_BOTH = re.compile(r"^(?:영업\s?)?(?:허가|등록|지정|신고)(?:\s?[ㆍ·]\s?(?:영업\s?)?(?:허가|등록|지정|신고))+(?:의)?\s?취소$")
RE_ORDER = re.compile(rf"^(?P<action>(?:[가-힣]{{1,8}}\s?){{0,3}}?(?:{values.LASTING})\s?명령)\s?(?P<a>\d+)\s?(?P<au>개월|일|년)$")
# "사업 정지 또는 제한 20일": two kinds of one measure sharing its period
RE_SHARED = re.compile(r"^(?P<stem>[가-힣]{1,6}?)\s?(?P<a>정지|중지) 또는 (?P<b>제한|금지)\s(?P<n>\d+)\s?(?P<u>개월|일|년)$")
RE_SPAN = re.compile(r"^(?P<a>파면|해임|강등|정직|감봉|견책)\s?[-∼～~]\s?(?P<b>파면|해임|강등|정직|감봉|견책)$")
RE_LABEL = re.compile(r"(?:^|(?<=\s))(?P<label>[가-힣]{2,6}|\d차(?:\s?이상)?(?:\s?위반)?)\s?[:：]\s?")
NOT_A_LABEL = re.compile("단위|금액|과태료|과징금|수수료|벌점|점수|기간|비고|기준|요율|대상|범위")
RE_EXCESS = re.compile(rf"^(?P<base>{WON})에\s?(?:(?P<what>[가-힣 ]{{1,20}}?)\s(?P<from>\d[\d,]*)\s?(?P<fu>[가-힣㎡㎥]{{1,6}})에서\s)?"
                       r"(?P<every>\d[\d,]*(?:[십백천만]+)?)\s?(?P<u>제곱미터|세제곱미터|미터|킬로그램|톤|명|㎡|㎥|㎏|kg)를?을?\s?"
                       rf"초과할\s?때마다\s?(?P<per>{WON})씩?을?\s?(?:더한|가산한)\s?금액$")
RE_LATE = re.compile(rf"^(?P<base>{WON})\s?\((?P<what>[^()]{{2,30}}?만료일부터)\s?(?P<after>\d+)일을\s?초과하는\s?경우\s?"
                     rf"(?P<every>\d+)일\s?초과\s?시마다\s?(?P<per>{WON})을\s?가산한다\.?\)$")
RE_TIMES_BEFORE = re.compile(r"^그\s?위반(?:행위)?\s?직전의\s?부과계수에\s?(?P<f>\d+(?:\.\d+)?)[을를]\s?곱한\s?값$")
STOP = r"(?:업무|영업|사업|조업|공사|운행|운항|사용|판매|생산|인정|자격|효력|지원|거래)?\s?(?:정지|중단|중지|제한|금지)"
RE_REF_BRACKET = re.compile(rf"^(?P<action>(?:[가-힣]{{1,8}}\s?){{0,2}}?{STOP})\s?\((?P<ref>.{{2,60}}(?:까지|기간[^)]{{0,20}}))\)$")
RE_REF_AHEAD = re.compile(rf"^(?P<ref>.{{2,50}}?(?:때까지|시까지|기간 동안(?:의)?))\s(?P<action>(?:[가-힣]{{1,8}}\s?){{0,2}}?{STOP})$")
ITEM_SEQUENCES = (("1)", "2)", "3)", "4)", "5)", "6)"), ("가.", "나.", "다.", "라.", "마.", "바."),
                  ("가)", "나)", "다)", "라)", "마)", "바)"), ("(1)", "(2)", "(3)", "(4)", "(5)", "(6)"))


def measure(s: str) -> dict | None:
    """One sanction."""
    got = values._sanction(s)
    if got:
        return got
    if RE_MORE_ACTION.match(s) or RE_NAMED_ORDER.match(s) or RE_PERMITS_BOTH.match(s):
        return {"type": "action", "value": s.replace(" ", "")}
    m = RE_STOPPED.match(s)
    if m:
        return {"type": "suspension", "action": "정지", "period": [{"value": m["a"], "unit": m["au"]}]}
    m = RE_SCOPED.match(s)
    # without the words for its object, only a name that joins two kinds is read here; the rest is values.RE_SUSPEND's
    if m and (m["object"] or re.search("[ㆍ·]|및", m["action"])):
        return {"type": "suspension", "action": re.sub(r"\s", "", m["action"]),
                "period": [{"value": m["a"], "unit": m["au"]}]}
    m = RE_ORDER.match(s)
    if m and not values.RE_NOT_ONE.search(m["action"].replace(" ", "")):
        return {"type": "suspension", "action": m["action"].replace(" ", ""), "period": [{"value": m["a"], "unit": m["au"]}]}
    return None


def _requested(got: dict) -> dict:
    """"… 요구": the sanction is asked of whoever imposes it."""
    key = "action" if got["type"] == "suspension" else "value"
    return {**got, key: got[key] + "요구"}


def measures(s: str) -> dict | None:
    """Several sanctions in one cell: "A 또는 B", "A, B 또는 C" are alternatives, "A 및 B", "A, B 및 C", "A N개월과 B"
    all apply; a comma alone, or both words, leaves it unclear."""
    requested = s.endswith(" 요구")
    body = s[:-3] if requested else s
    one = measure(body)
    if one:
        return _requested(one) if requested else one
    m = RE_SPAN.match(body)
    if m and m["a"] != m["b"]:
        return {"type": "sanction_span", "value": s, "from": m["a"], "to": m["b"]}
    m = RE_SHARED.match(body)
    if m:
        period = [{"value": m["n"], "unit": m["u"]}]
        options = [{"type": "suspension", "action": m["stem"] + m[k], "period": period} for k in ("a", "b")]
        return {"type": "alternatives", "value": s, "options": [_requested(o) for o in options] if requested else options}
    body = re.sub(r"(?<=개월|\d일|\d년|취소|폐쇄)(?:과|와) (?=(?:해당|당해)\s?(?:제품|품목|음식물))", " 및 ", body)
    body = re.sub(r"(?<=개월|\d일|\d년)(?:과|와) ", " 및 ", body)
    either, both = " 또는 " in body, " 및 " in body
    parts = [x.strip() for x in re.split(r" 또는 | 및 |\s?[,，]\s?(?!\d)", body)]
    if len(parts) < 2:
        return None
    got = [measure(x) or ({"type": "action", "value": x.replace(" ", "")} if RE_DISPOSE.match(x) else None) for x in parts]
    if not all(got) or all(RE_DISPOSE.match(x) for x in parts):
        return None
    # "폐쇄 조업정지 30일" is two measures run together by the layout, not one suspension
    if any(re.search("(?:취소|폐쇄).*(?:정지|중단)", o.get("action", "")) for o in got):
        return None
    if requested:
        got = [_requested(o) for o in got]
    disposal = any(RE_DISPOSE.match(x) for x in parts)
    # goods are dealt with beside the sanction, never instead of it: a comma before them means both
    both = both or disposal and not either
    if either and not both and not disposal:
        return {"type": "alternatives", "value": s, "options": got}
    if both and not either:
        return {"type": "combined", "value": s, "measures": got}
    return {"type": "several", "value": s, "relation": "unclear", "measures": got}


def excess(s: str) -> dict | None:
    """A charge plus an amount for every further step of a quantity or of days late."""
    m = RE_EXCESS.match(s)
    if m:
        every, base, per = values._number(m["every"]), values._won(m["base"]), values._won(m["per"])
        if None in (every, base, per):
            return None
        over = {"value": values.fmt(values._number(m["from"])), "unit": m["fu"]} if m["from"] else None
        return {"type": "per_excess", "value": s, "base": base, "per": per, "every": {"value": values.fmt(every), "unit": m["u"]},
                "over": over, "unit": "원"}                # over: null = the threshold stands in the condition
    m = RE_LATE.match(s)
    if m:
        base, per = values._won(m["base"]), values._won(m["per"])
        if None in (base, per):
            return None
        return {"type": "per_excess", "value": s, "base": base, "per": per, "every": {"value": m["every"], "unit": "일"},
                "over": {"value": m["after"], "unit": "일", "of": m["what"]}, "unit": "원"}
    return None


def _in_case(s: str) -> dict | None:
    s = s.strip().rstrip(".")
    got = values.atom(s) or measure(s) or measures(s) or excess(s)
    if got:
        return got
    m = RE_TIMES_BEFORE.match(s)
    return {"type": "times_previous", "factor": m["f"]} if m else None


def labelled(s: str) -> dict | None:
    """"국내: 영업소 폐쇄 국제: 등록취소": a value for each group the cell names; one group alone is such a cell too."""
    found = list(RE_LABEL.finditer(s))
    if not found or found[0].start() != 0 or any(NOT_A_LABEL.search(m["label"]) for m in found):
        return None
    cases = []
    for m, after in zip(found, found[1:] + [None]):
        got = _in_case(s[m.end():after.start() if after else len(s)])
        if not got:
            return None
        cases.append({"case": m["label"], "result": got})
    if len({c["case"] for c in cases}) != len(cases):
        return None
    return {"type": "by_case", "value": s, "cases": cases}


def listed(s: str) -> dict | None:
    """"1) 처음 위반한 경우: 1.4 2) …": numbered conditions, each with its value."""
    for marks in ITEM_SEQUENCES:
        if not s.startswith(marks[0] + " "):
            continue
        at = [0]
        for mark in marks[1:]:
            i = s.find(f" {mark} ", at[-1] + 1)
            if i < 0:
                break
            at.append(i + 1)
        if len(at) < 2:
            return None
        cases = []
        for n, (i, j) in enumerate(zip(at, at[1:] + [len(s)])):
            body = s[i + len(marks[n]):j].strip()
            when, colon, what = body.rpartition(":") if ":" in body else body.rpartition("：")
            got = _in_case(what) if colon else None
            if not got or not re.search(r"(?:경우|때)\s*$", when) or ":" in when:
                return None
            cases.append({"case": when.strip(), "result": got})
        return {"type": "by_case", "value": s, "cases": cases}
    return None


RE_PROVISO = re.compile(rf"^(?P<a>\d[\d,]*(?:\.\d+)?|{WON})\.?\s?다만,\s?(?P<who>(?:(?!다만)[^.]){{2,80}}?)(?:의)?\s?"
                        rf"경우(?:에)?(?:는|은)\s(?P<b>{WON})(?:으로|로)\s한다\.?$")


def proviso(s: str, unit: str | None, header: str) -> dict | None:
    """"1,000 다만, 법인이 아닌 자의 경우에는 500만원으로 한다.": the amount of the column, and another one for the case
    the proviso names. A bare first figure needs the unit of the column."""
    m = RE_PROVISO.match(s)
    if not m:
        return None
    first = values.atom(m["a"])
    if first and first["type"] == "number":
        first = values.apply_unit(first, unit, header) if unit in values.MONEY_SCALE else None
    other = values.atom(m["b"])
    if not (first and other and first["type"] == other["type"] == "money"):
        return None
    return {"type": "by_case", "value": s, "cases": [{"case": "그 밖의 경우", "result": first},
                                                     {"case": m["who"], "result": other}]}


# "3,000 (법인이 아닌 자의 경우 1,500)": the second amount is for the persons the brackets name
RE_FOR_PERSONS = re.compile(rf"^(?P<a>\d[\d,]*(?:\.\d+)?|{WON})\s?[(（]\s?(?P<who>[^()（）]{{0,60}}?(?:법인이 아닌|임직원|개인)"
                            rf"[^()（）]{{0,40}}?)\s?(?:의\s)?(?:경우(?:에)?(?:는|은)?|[:：])?\s?"
                            rf"(?P<b>{WON}|\d[\d,]*(?:\.\d+)?)(?:으로 한다)?\.?\s?[)）]$")


def for_persons(s: str, unit: str | None, header: str) -> dict | None:
    """An amount and, in brackets, another one for persons who are not corporations or for officers and staff: one value
    for each case, never the first one alone. A bare figure needs the unit of the column."""
    m = RE_FOR_PERSONS.match(s)
    if not m:
        return None
    got = []
    for text in (m["a"], m["b"]):
        v = values.atom(text)
        if v and v["type"] == "number":
            v = values.apply_unit(v, unit, header) if unit in values.MONEY_SCALE else None
        if not v or v["type"] != "money":
            return None
        got.append(v)
    who = re.sub(r"(?:(?:의|인)?\s?경우(?:에)?(?:는|은)?|의)$", "", m["who"].strip()).strip()
    return {"type": "by_case", "value": s, "cases": [{"case": "그 밖의 경우", "result": got[0]},
                                                     {"case": who, "result": got[1]}]}


RE_SUM_CAP = re.compile(rf"^(?P<a>\d[\d,]*|{WON})\.?\s?다만,\s?(?:(?:과태료|과징금|부과)\s?)?(?:금액의\s?)?"
                        rf"(?:합산액|총액|합산\s?금액|합한\s?금액)은\s(?P<b>{WON})을\s?(?:초과할|넘을)\s?수\s?없다\.?$")


def sum_capped(s: str, unit: str | None, header: str) -> dict | None:
    """"120 다만, 과태료 금액의 합산액은 1,000만원을 초과할 수 없다.": the amount of one violation and the most that
    several may come to. A type of its own: a reader that does not know the limit must not multiply past it."""
    m = RE_SUM_CAP.match(s)
    if not m:
        return None
    each = values.atom(m["a"])
    if each and each["type"] == "number":
        each = values.apply_unit(each, unit, header) if unit in values.MONEY_SCALE else None
    cap = values.atom(m["b"])
    if not (each and cap and each["type"] == cap["type"] == "money"):
        return None
    return {"type": "sum_capped", "value": s, "each": each, "total_cap": cap}


def referred(s: str) -> dict | None:
    """A suspension whose period is said by reference ("… 기간으로 한정한다", "보완 시까지"): no number to read."""
    m = RE_REF_BRACKET.match(s) or RE_REF_AHEAD.match(s)
    if not m or re.search(r"또는|및|,|경우|다만", m["action"] + m["ref"]):
        return None
    return {"type": "suspension_by_reference", "value": s, "action": m["action"].replace(" ", ""), "reference": m["ref"]}


def parse(s: str) -> dict | None:
    if len(s) > 300:
        return None
    return measures(s) or labelled(s) or listed(s) or excess(s) or referred(s)


# ---- a bare "취소" ----------------------------------------------------------------------------------------------
PERMIT = "등록|허가|지정|인가|면허|승인|자격|인증"
RE_BARE = re.compile(r"^취\s?소$")
RE_IN_TITLE = re.compile(rf"({PERMIT})(?:증)?(?:의)?\s?(?:[ㆍ·]\s?)?(?:취소|말소)")
RE_IN_HEADER = re.compile(rf"({PERMIT})$")


def object_of_cancel(columns: list[str], title: str) -> dict | None:
    """What a bare "취소" cancels, only when a column header or else the title names exactly one thing."""
    for source, texts, pattern in (("header", columns, RE_IN_HEADER), ("title", [title], RE_IN_TITLE)):
        found = {(m[1], t) for t in texts for m in pattern.finditer(t.strip())}
        kinds = {k for k, _ in found}
        if len(kinds) > 1:
            return None
        if kinds:
            kind = kinds.pop()
            return {"type": "action", "value": kind + "취소",
                    "object_from": {"source": source, "text": sorted(t for _, t in found)[0]}}
    return None


# ---- a scale that a note carries on past the table ----------------------------------------------------------------
RE_BEYOND = re.compile(r"(?P<of>[가-힣]{2,10})[이가]\s?(?P<from>\d+(?:\.\d+)?)\s?(?P<u>%|퍼센트|건|명|점|일)\s?이상인 경우에는,?\s?"
                       r"(?:그\s)?초과(?:하는)?\s?(?P<every>\d+(?:\.\d+)?)\s?(?P=u)\s?(?:당|마다)\s?(?P<what>[^.]{0,30}?)"
                       r"(?P<add>\d+(?:\.\d+)?)\s?(?P<au>일|개월|원|점|만원)(?:씩)?(?:을)?\s?(?:더|가산|추가)")


def beyond_table(texts: list[str]) -> list[dict]:
    out = []
    for t in texts:
        for m in RE_BEYOND.finditer(" ".join(t.split())):
            unit = "%" if m["u"] == "퍼센트" else m["u"]
            out.append({"of": m["of"], "from": m["from"], "unit": unit, "every": m["every"], "add": m["add"],
                        "add_unit": m["au"], "round_up": "올림" in t, "source": m[0]})
    return out


# ---- which value columns a column of brackets belongs to ---------------------------------------------------------
RE_RESULT = re.compile("금액|과징금|과태료|수수료|점수|정지|배상|지원금|보상|요율|부담금|사용료")


def _end(cell: dict) -> str:
    v = cell["value"]
    return "both" if v["lower"] and v["upper"] else "lower" if v["lower"] else "upper"


def bracket_columns(table: dict) -> dict | None:
    """For a table with two or more columns of ranges before values: how they relate.

    both_ends: lower and upper end of one scale side by side. side_by_side: the table is laid out in halves, each scale
    with the value columns to its right. per_case: each column, under a header of its own, is the scale of its own case
    and shares the value columns. unknown: none of these is shown (the ranges may be answers, not row brackets)."""
    by_col: dict = {}
    for c in table["cells"]:
        if c["role"] == "value" and c.get("value"):
            by_col.setdefault(c["c"], []).append(c)
    ranged = {j for j, cs in by_col.items() if all(c["value"]["type"] == "range" for c in cs)}
    others = sorted(j for j in by_col if j not in ranged)
    cols = sorted(j for j in ranged if any(o > j for o in others))
    if len(cols) < 2:
        return None
    head = {j: by_col[j][0].get("columns") or [] for j in cols}
    scale = lambda j: {(c["value"]["unit"], c["value"]["of_kind"]) for c in by_col[j]}
    out = {"relation": "unknown", "columns": [{"c": j, "header": head[j]} for j in cols]}
    after = {j: [o for o in others if j < o < min((k for k in cols if k > j), default=10 ** 9)] for j in cols}
    result = lambda o: bool(RE_RESULT.search(" ".join(by_col[o][0].get("columns") or [])))
    most = lambda j, end: sum(_end(c) in (end, "both") for c in by_col[j]) > len(by_col[j]) / 2
    first = [by_col[after[j][0]][0].get("columns") or [""] for j in cols if after[j]]
    # both ends are of the same scales: one scale, or one per group of rows ("t/h" for boilers, "MW" for furnaces)
    if len(cols) == 2 and scale(cols[0]) == scale(cols[1]) and not after[cols[0]] \
            and head[cols[0]] == head[cols[1]] and most(cols[0], "lower") and most(cols[1], "upper"):
        out["relation"], shared = "both_ends", after[cols[1]]
    elif len(first) == len(cols) and head[cols[0]] and head[cols[0]][-1] \
            and len({tuple(head[j][-1:]) for j in cols}) == 1 and len({x[-1] for x in first}) == 1 \
            and RE_RESULT.search(first[0][-1]):
        out["relation"] = "side_by_side"              # each half: its scale, then the column that answers it
        for x in out["columns"]:
            x["value_columns"] = after[x["c"]][:1]
        return out
    elif not any(after[j] for j in cols[:-1]) and len({tuple(head[j]) for j in cols}) == len(cols) \
            and after[cols[-1]] and all(result(o) for o in after[cols[-1]]):
        out["relation"], shared = "per_case", after[cols[-1]]
    else:
        return out
    for x in out["columns"]:
        x["value_columns"] = shared
    return out
