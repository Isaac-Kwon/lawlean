# SPDX-License-Identifier: Apache-2.0
"""The typed cells that say more than one thing (several measures, a value per case, a period by reference, a charge
per step over a threshold), the typed relation of bracket columns, a scale carried on by a note, maxima tied to named
addressees, and a period asked together with the measure beside it. Hand-made tables."""
from lawlean.annex import calc_rules, ceilings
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


# ── conditions the row or the facts decide ──────────────────────────────────────────────────────────────────────

def known(actions=(("업무정지",),), **more):
    rules = calc_rules.Rules(None, True, {"reduce": True, "combine": "heaviest"})
    rules.actions = [list(a) for a in actions]
    for k, v in more.items():
        setattr(rules, k, v)
    return rules


def test_the_looked_up_cell_decides_a_condition_on_the_kind_of_suspension():
    judge = lambda rules: rules.judge("이 경우 그 처분이 업무정지인 경우에는", {"kind": "reduction"})
    assert judge(known()) is True
    assert judge(known((("지정취소",),))) is False
    assert judge(known((("영업정지",),))) is None                      # another word may mean the same
    assert known((("사업일부정지",),)).judge("사업전부정지, 사업일부정지 또는 운행정지의 경우에는",
                                       {"kind": "reduction"}) is True


def test_a_citation_of_several_items_is_decided_by_the_rows():
    text = ("법 제8조제1항제1호부터 제3호까지 및 제6호의 어느 하나 또는 법 제20조제1항제1호ㆍ제2호 및 제8호의 "
            "어느 하나에 해당하는 경우")
    inside = known(cites=["법 제20조 제1항제2호"], table_basis=[])
    assert inside._cited(text) is True
    assert known(cites=["법 제20조 제1항제7호"], table_basis=[])._cited(text) is False
    person = "법 제59조제1항제1호의 입찰참가자격 제한 사유에 해당하는 자"
    assert known(cites=["법 제59조제1항제4호"], table_basis=[])._cited(person) is False


def test_the_heading_of_a_row_is_its_citation():
    got = {"matched": [], "labels": [["라. 법 제59조제1항제4호에 해당하는 경우", "2) 2급비밀"]]}
    assert calc_rules._cites(record(table([])), got) == ["법 제59조제1항제4호"]
    assert calc_rules._cites(record(table([])), {"matched": [], "labels": [["2) 2급비밀"]]}) is None


def test_what_an_authority_weighs_is_no_condition_of_its_own():
    assert calc_rules.weighed("위반행위의 내용 및 정도, 위반행위의 동기와 그 결과, 그 밖에 위원회가 고시하는 사유를 고려하여")
    assert not calc_rules.weighed("위반행위의 내용이 경미한 경우로서 피해의 정도 등을 고려하여")


# ── a rule that names another word for the suspensions of the table ─────────────────────────────────────────────

def test_both_readings_of_another_word_for_suspension():
    rules = known((("영업정지",), ("영업정지",)), suspensions={"영업정지"}, table_words="영업정지1개월")
    assert rules._other_word("업무정지") == "영업정지"
    assert known(suspensions={"영업정지", "업무정지"})._other_word("업무정지") is None
    assert known((("영업정지",),), suspensions={"영업정지"}, table_words="업무정지")._other_word("업무정지") is None


def test_the_outcomes_of_both_readings_are_given():
    rule = {"segments": [], "rules": [
        {"kind": "heaviest", "params": {"by": "heaviest standard"}, "source": "무거운 처분기준에 따른다."},
        {"kind": "aggravation", "scope": "several violations all 업무정지", "source": "모두 업무정지인 경우에는 늘린다.",
         "params": {"object": "heaviest standard", "fraction": "1/2", "fraction_of": "heaviest standard",
                    "mode": "up_to"}}]}
    rows = [(["가. 갑"], "1차", susp(2)), (["나. 을"], "1차", susp(1))]
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": ["가."], "column": ["1차"],
         "b": {"row": ["나."], "column": ["1차"]}, "facts": {"combine": "heaviest", "combine_extra": True}}
    got = calc_rules.answer(q, record(table(rows)), rule, True)
    assert got["status"] == "conditional" and {c["value"] for c in got["cases"]} == {"2..3", "2"}


# ── what the row itself settles ─────────────────────────────────────────────────────────────────────────────────

def test_the_cancellation_of_the_row_settles_a_condition_that_words_it_more_fully():
    cell = known((("등록취소",),), cancellations={"등록취소"})
    assert cell.judge("영업등록 취소인 경우", {"kind": "reduction"}) is True
    two = known((("등록취소",),), cancellations={"등록취소", "영업등록취소"})
    assert two.judge("영업등록 취소인 경우", {"kind": "reduction"}) is None
    assert known((("영업정지",),), cancellations={"등록취소"}).judge("등록 취소인 경우", {"kind": "reduction"}) is None


def test_a_clause_that_names_items_is_settled_by_the_row():
    rules = known(rows=[("사",)])
    assert rules.among("제2호가목부터 라목까지에 해당하는 경우") is False
    assert known(rows=[("나",)]).among("제2호가목부터 라목까지에 해당하는 경우는 제외한다") is True
    assert known(rows=[None]).among("제2호가목에 해당하는 경우") is None


def test_every_item_of_a_paragraph_is_a_citation():
    text = "법 제35조제1항 각 호의 어느 하나에 해당하는 경우"
    assert known(cites=["법 제35조 제2항제1호"], table_basis=[])._cited(text) is False
    assert known(cites=["법 제35조 제1항제3호"], table_basis=[])._cited(text) is True


def test_two_words_name_one_suspension_only_where_the_wording_shows_it():
    assert calc_rules.one_sanction("영업정지", "사업정지")
    assert calc_rules.one_sanction("인증업무일부정지", "업무일부정지")
    assert not calc_rules.one_sanction("자격정지", "사업정지")
    assert not calc_rules.one_sanction("업무정지", "영업정지")
    assert not calc_rules.one_sanction("영업정지", "정지")


def test_a_number_below_every_band_is_said_to_be_below_it():
    band = {"type": "range", "unit": "점", "lower": {"value": "5", "closed": True},
            "upper": {"value": "10", "closed": False}}
    tb = table([(["5점 이상 10점 미만"], "제한기간", susp(6))])
    tb["cells"].append({"role": "key", "r": 0, "c": 0, "literal": "5점 이상 10점 미만", "columns": ["벌점"],
                        "value": band})
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "num": {"점": 4}}
    got = calc_rules.answer(q, record(tb), {"segments": [], "rules": []}, True)
    assert got["status"] == "refused" and "below the lowest band" in got["reason"]


# ── surcharges, additions of a lighter standard, qualified kinds, ceilings in days ──────────────────────────────

def test_particles_and_qualifiers():
    assert calc_rules.bare("허가 또는 승인의 취소") == calc_rules.bare("허가 또는 승인 취소")
    assert calc_rules.covers("영업정지", "영업전부정지") and calc_rules.covers("영업정지", "영업일부정지")
    assert not calc_rules.covers("영업전부정지", "영업정지") and not calc_rules.covers("영업전부정지", "영업일부정지")
    assert known((("지정취소",),), cancellations={"지정취소"}).judge("지정취소 처분의 경우", {"kind": "reduction"})
    assert calc_rules.weighed("과징금을 부과하는 경우에는 위반행위의 동기, 내용, 정도 및 횟수 등을 고려하여")


SURCHARGE = {"kind": "aggravation", "params": {"object": "수수료", "fraction": "50/100", "mode": "add"},
             "conditions": [{"text": "공휴일에 하는 검사", "of": "inline"}], "modality": "must",
             "source": "공휴일에 하는 검사는 50퍼센트를 가산한다."}


def fee(**facts):
    return ask({"type": "money", "value": "1000", "unit": "원"}, unit="원", rules_=[SURCHARGE], facts=facts)


def test_a_surcharge_is_a_fixed_addition_when_its_condition_is_stated():
    assert fee(aggravate=True, holds=["공휴일에 하는 검사"])["value"] == "1500"
    assert fee(aggravate=True, not_holds=["공휴일에 하는 검사"])["value"] == "1000"
    assert fee(aggravate=True)["status"] == "conditional"


def test_an_amount_that_a_formula_of_the_table_takes_is_not_the_answer():
    tb = table([(["가."], "기본수수료", {"type": "money", "value": "1000", "unit": "원"})])
    tb["cells"].append({"role": "value", "r": 0, "c": 2, "literal": "기본수수료 × 계수", "columns": ["수수료"],
                        "row_key": ["가."], "value": None})
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["기본수수료"]}
    got = calc_rules.answer(q, record(tb), {"segments": [], "rules": []}, True)
    assert got["status"] == "refused" and "compute" in got["reason"]


def lighter(*periods):
    rule = {"segments": [], "rules": [
        {"kind": "heaviest", "params": {"by": "heaviest standard"}, "source": "무거운 처분기준에 따른다."},
        {"kind": "aggravation", "scope": "several violations all 업무정지", "source": "가벼운 처분의 2분의 1까지 가중한다.",
         "params": {"object": "heaviest standard", "fraction": "1/2", "fraction_of": "lighter standard",
                    "mode": "up_to"}}]}
    marks = ["가.", "나.", "다."][:len(periods)]
    rows = [([m + " 갑"], "1차", susp(n, action="업무정지")) for m, n in zip(marks, periods)]
    one = lambda m: {"row": [m], "column": ["1차"]}
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", **one(marks[0]), "facts": {"combine": "heaviest"},
         "b": [one(m) for m in marks[1:]]}
    return calc_rules.answer(q, record(table(rows)), rule, True)


def test_a_share_of_the_lighter_standard_is_added_for_two_violations_only():
    assert lighter(4, 2)["value"] == "4..5"
    assert lighter(4, 2, 2)["status"] == "refused"


def test_a_ceiling_of_days_times_the_daily_amount():
    cap = {"kind": "cap", "params": {"object": "amount", "times_period": "6개월", "days": "180일"}, "source": "상한"}
    rules = calc_rules.Rules({"rules": [cap], "segments": []}, True, {})
    assert calc_rules._cap_times_days((100, 200), cap, rules) == (100, 200) and rules.found_grounds
    rules = calc_rules.Rules({"rules": [cap], "segments": []}, True, {})
    rules.daily = 1
    assert calc_rules._cap_times_days((100, 200), cap, rules) == (100, 180)


def test_the_named_case_is_asked_wherever_the_other_case_stands():
    """"그 밖의 경우" is what is left, also when the cell lists it first."""
    turned = {**CASES, "cases": CASES["cases"][::-1]}
    got = ask(turned, unit="개월")
    assert got["status"] == "conditional"
    assert {a["condition"] for c in got["cases"] for a in c["assume"]} == {'the case is "국내"'}
    assert ask(turned, unit="개월", facts={"holds": ["국내"]})["value"] == "3"


def test_the_legal_basis_of_a_row_is_found_from_the_value_of_one_case():
    v = {"type": "by_case", "value": "", "cases": [{"case": "그 밖의 경우", "result": {"type": "amount"}}]}
    rec = {"tables": [{"cells": [
        {"r": 0, "role": "value", "value": v, "literal": "1,000", "columns": ["과태료"]},
        {"r": 0, "role": "text", "literal": "법 제5조", "columns": ["근거 법조문"]}]}]}
    assert ceilings.basis_of(rec, [v["cases"][0]["result"]]) == ["법 제5조"]
    assert ceilings.basis_of(rec, [{"type": "amount"}]) is None
