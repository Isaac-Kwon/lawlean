# SPDX-License-Identifier: Apache-2.0
"""The typed cells that say more than one thing (several measures, a value per case, a period by reference, a charge
per step over a threshold), the typed relation of bracket columns, a scale carried on by a note, maxima tied to named
addressees, and a period asked together with the measure beside it. Hand-made tables."""
from lawlean.annex import calc_rules
from test_annex_calc import record, table
from test_annex_calc_round6 import PLAIN, ask as money, bracketed, money_row


def ask(value, unit="action", rules_=(), segments=(), **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": unit, "row": ["가."], "column": ["1차"], **more}
    found = {"segments": [{"status": "partial", "text": t} for t in segments], "rules": list(rules_)}
    return calc_rules.answer(q, record(table([(["가. 갑"], "1차", value)])), found, True)


def susp(n, unit="개월", action="영업정지"):
    return {"type": "suspension", "action": action, "period": [{"value": str(n), "unit": unit}],
            "value": f"{action} {n}{unit}"}


def act(word):
    return {"type": "action", "action": word, "value": word}


# ── several measures: all of them, with how they relate ─────────────────────────────────────────────────────────

def test_every_measure_is_given_with_the_relation():
    for kind, field, relation in (("alternatives", "options", "one of"), ("combined", "measures", "all"),
                                  ("several", "measures", "not stated")):
        v = {"type": kind, "value": "경고ㆍ영업정지 3개월", field: [act("경고"), susp(3)]}
        if kind == "several":
            v["relation"] = "unclear"
        got = ask(v)
        assert got["value"] == v["value"] and got["doubts"]
        assert got["parts"] == {"relation": relation, "parts": ["경고", "영업정지 3개월"]}
        assert ask(v, unit="susp")["status"] == "refused"


def test_a_span_of_grades_gives_both_ends():
    got = ask({"type": "sanction_span", "value": "파면-해임", "from": "파면", "to": "해임"})
    assert got["parts"] == {"relation": "span", "parts": ["파면", "해임"]}


def test_cells_without_parts_state_none():
    assert ask({"type": "alternatives", "value": "영업정지 또는 폐쇄", "options": []})["parts"] is None


# ── a value per case ────────────────────────────────────────────────────────────────────────────────────────────

CASES = {"type": "by_case", "value": "국내: 3개월, 그 밖: 6개월",
         "cases": [{"case": "국내", "result": susp(3)}, {"case": "그 밖의 경우", "result": susp(6)}]}


def test_the_case_stated_picks_its_value():
    assert ask(CASES, unit="개월", facts={"holds": ["국내"]})["value"] == "3"
    assert ask(CASES, unit="개월", facts={"not_holds": ["국내"]})["value"] == "6"


def test_an_unstated_case_is_not_chosen():
    got = ask(CASES, unit="개월")
    assert got["status"] != "value"
    assert got["cases"] or "국내" in got["reason"]


def test_one_case_alone_has_to_be_stated():
    one = {**CASES, "cases": CASES["cases"][:1]}
    assert ask(one, unit="개월")["status"] == "refused"


# ── cells with no number ────────────────────────────────────────────────────────────────────────────────────────

def test_a_period_by_reference_is_not_given_as_a_number():
    v = {"type": "suspension_by_reference", "value": "자격정지 기간", "action": "인정정지", "reference": "법"}
    assert ask(v)["value"] == "자격정지 기간"
    assert "no number" in ask(v, unit="개월")["reason"]


def per_excess():
    return {"type": "per_excess", "value": "100만원에 초과 10㎥마다 5만원 가산", "base": "1000000",
            "per": "50000", "every": {"value": "10", "unit": "㎥"}, "over": {"value": "100", "unit": "㎥"},
            "unit": "원"}


def test_the_base_of_a_per_excess_charge_holds_up_to_the_threshold_only():
    assert ask(per_excess(), unit="원", num={"㎥": 100})["value"] == "1000000"
    assert ask(per_excess(), unit="원", num={"㎥": 101})["status"] == "refused"
    assert ask(per_excess(), unit="원")["status"] == "refused"


# ── the typed relation of bracket columns ───────────────────────────────────────────────────────────────────────

def test_both_ends_hold_together_and_unknown_columns_have_to_agree():
    tb = bracketed(first=("매출액",), second=("매출액",), other=((None, 30), (None, 40)))
    ends = {**tb, "bracket_columns": {"relation": "both_ends"}}
    assert money(ends, num=15)["value"] == "200"
    unknown = {**tb, "bracket_columns": {"relation": "unknown"}}
    assert money(unknown, num=15)["status"] == "refused"
    same = {**bracketed(first=("매출액",), second=("매출액",)), "bracket_columns": {"relation": "unknown"}}
    assert money(same, num=5)["value"] == "100"             # every column says the same


# ── a scale carried on by a note ────────────────────────────────────────────────────────────────────────────────

def scale(**note):
    below = {"type": "range", "unit": "%", "lower": {"value": "1", "closed": True},
             "upper": {"value": "5", "closed": False}}
    tb = table([(["1% 이상 5% 미만"], "1차", susp(10, "일"))])
    tb["cells"].append({"role": "key", "r": 0, "c": 0, "literal": "1% 이상 5% 미만", "columns": ["비율"], "value": below})
    rec = record(tb)
    rec["beyond_table"] = [{"of": "비율", "from": "5", "unit": "%", "every": "1", "add": "3", "add_unit": "일",
                            "source": "5% 이상은 초과 1%마다 3일씩 가산", **note}]
    q = {"id": "q", "annex": "L000001.T0", "unit": "일", "column": ["1차"], "num": {"%": 7}}
    return rec, q


def test_a_scale_is_carried_on_past_the_table():
    rec, q = scale()
    got = calc_rules.answer(q, rec, {"segments": [], "rules": []}, True)
    assert got["value"] == "16" and any("past the table" in d for d in got["doubts"])


def test_a_part_of_a_step_needs_the_rounding_said():
    rec, q = scale()
    q["num"] = {"%": "7.5"}
    assert calc_rules.answer(q, rec, {"segments": [], "rules": []}, True)["status"] == "refused"
    rec, q = scale(round_up=True)
    q["num"] = {"%": "7.5"}
    assert calc_rules.answer(q, rec, {"segments": [], "rules": []}, True)["value"] == "19"


# ── maxima tied to named addressees ─────────────────────────────────────────────────────────────────────────────

TIED = "도매시장법인등에는 1억원 이하, 중도매인에게는 1천만원 이하의 과징금을 부과할 수 있다."


def tied():
    rows = money_row(100_000_000, 10_000_000, status="per_provision")
    for r in rows.values():
        r["sentence"] = TIED
        for c in r["candidates"]:
            c["sentence"] = TIED
    return rows


def over(section):
    basis = {"section": section, "cells": [{**PLAIN["cells"][0], "value": {"type": "money", "value": "20000000", "unit": "원"}},
                       {"role": "key", "r": 0, "c": 0, "literal": "법 제8조", "columns": ["근거 법조문"]}]}
    return money(basis, num=None, rows=tied())


def test_the_maximum_of_the_named_addressee_is_applied():
    assert over("2. 중도매인")["value"] == "10000000"


def test_no_addressee_named_leaves_both_maxima_unapplied():
    assert over("")["value"] == "20000000"


# ── a period asked with the measure beside it ───────────────────────────────────────────────────────────────────

BOTH = {"type": "combined", "value": "개선명령 및 사용금지 2개월",
        "measures": [act("개선명령"), susp(2, action="사용금지")]}
EACH = {"kind": "per_repetition", "params": {"fraction": "1/2"}, "source": "위반횟수마다 2분의 1을 더한다",
        "unparsed": "이 경우 사용금지기간은 6개월을 초과할 수 없다."}


def test_the_raised_period_is_given_with_the_other_measure():
    got = ask(BOTH, rules_=[EACH], segments=["이 경우 사용금지기간은 6개월을 초과할 수 없다."],
              facts={"repetitions": 5})
    assert got["value"] == "개선명령 및 사용금지 6개월" and not got["unread"]
    assert ask(BOTH, rules_=[EACH], facts={"repetitions": 1})["value"] == "개선명령 및 사용금지 3개월"


def test_no_repetition_leaves_the_words_of_the_cell():
    assert ask(BOTH)["value"] == BOTH["value"]
