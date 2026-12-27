# SPDX-License-Identifier: Apache-2.0
"""Stated facts, additions per repetition, rates by band, Act maxima of suspensions, mandatory aggravations and
exclusions by citation. Hand-made tables; every repair has a near miss that must not fire."""
from lawlean.annex import calc_expr, calc_rules, calc_run, ceilings, rules
from test_annex_calc import rec, record, table
from test_annex_calc_queries import susp
from test_annex_ceilings import DECREE, statutes, unit, UNITS

ROWS = [(["가. 판매한 경우", "법 제10조제1항제1호"], "3차", susp(3)), (["나. 표시하지 않은 경우", "법 제10조제1항제3호"], "3차", susp(1))]
REPEAT = "절차가 진행되는 기간 중에 반복하여 같은 위반행위를 한 경우에는 위반횟수마다 처분기준의 2분의 1씩 더하여 처분한다."


def per_repetition(cap="6", **more):
    return rec("per_repetition", REPEAT, params={"fraction": "1/2", "base": "처분기준", "cap": cap, "cap_unit": "개월",
                                                  "condition": "반복하여 같은 위반행위"}, **more)


def ask(rules_=(), segments=(), rows=ROWS, row="가.", column="3차", unit_="susp", tables=None, given=True, **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": unit_, "row": [row], "column": [column], **more}
    return calc_rules.answer(q, record(tables or table(rows)),
                             {"segments": [{"status": "partial", "text": t} for t in segments], "rules": list(rules_)},
                             given, more.pop("ceilings_", None))


# ---- stated facts
def test_a_fact_that_holds_and_no_rule_reads_refuses_and_quotes_the_sentence():
    got = ask(segments=[REPEAT], facts={"holds": ["반복하여 같은 위반행위"]})
    assert got["status"] == "refused" and REPEAT[:40] in got["reason"]
    assert ask(segments=[REPEAT])["value"] == "3"                      # not stated: the standard


def test_a_fact_that_only_makes_the_offence_number_is_read():
    deems = "경고 후 개선되지 않으면 3차 위반한 것으로 본다."
    assert ask(segments=[deems], facts={"holds": ["개선되지 않으면"]})["value"] == "3"
    assert ask(segments=[deems.replace("3차", "2차")], facts={"holds": ["개선되지 않으면"]})["status"] == "refused"


def test_a_ground_without_an_adjustment_refuses():
    assert ask(facts={"ground": "사소한 부주의", "reduce": False})["status"] == "refused"
    half = rec("reduction", "2분의 1 범위에서 감경할 수 있다.", params={"fraction": "1/2", "mode": "up_to"})
    assert ask([half], facts={"ground": "감경", "reduce": True})["value"] == "3/2..3"


def test_a_fact_of_another_name_refuses():
    assert "repeated" in ask(facts={"repeated": 3})["reason"]


def test_a_denial_that_nothing_reads_is_listed():
    got = ask(facts={"not_holds": ["재난으로 인한 경우"]})
    assert got["value"] == "3" and got["unused_facts"] == [{"fact": "not_holds", "value": "재난으로 인한 경우"}]


# ---- per repetition
def test_the_addition_per_repetition_and_its_cap():
    assert ask([per_repetition()], facts={"repetitions": 1})["value"] == "9/2"
    got = ask([per_repetition()], facts={"repetitions": 3, "holds": ["반복하여 같은 위반행위"]})
    assert got["value"] == "6" and got["applied"][0]["kind"] == "per_repetition"
    assert ask([per_repetition()])["value"] == "3"                     # no repetition stated


def test_repetitions_without_a_record_refuse():
    assert ask(segments=[REPEAT], facts={"repetitions": 3})["status"] == "refused"
    assert ask([per_repetition(unparsed="a proviso")], facts={"repetitions": 1})["status"] == "refused"


def test_the_offence_stated_is_the_offence_looked_up():
    offence = {"count": 3, "priors": [{"years_ago": 0.5, "ordinal": 2}]}
    window = rec("repeat_window", "최근 1년간 적용한다.", params={"years": "1"})
    assert ask([window], facts={"offence": offence})["value"] == "3"
    other = ask([window], rows=[*ROWS, (["가. 판매한 경우", "법 제10조제1항제1호"], "2차", susp(2))], column="2차",
                facts={"offence": offence})
    assert other["status"] == "refused" and "offence 3" in other["reason"]


def test_a_count_word_matches_a_row_label_with_a_marker():
    rows = [(["바. 상품권", "4) 4차 이상 위반"], "금액", susp(4)), (["바. 상품권", "1) 1차 위반"], "금액", susp(1))]
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": ["바.", "4차"], "column": ["금액"]}
    assert calc_rules.answer(q, record(table(rows)))["value"] == "4"
    assert calc_rules.answer({**q, "row": ["바.", "3차"]}, record(table(rows)))["status"] == "refused"


# ---- mandatory aggravation
def combined(sentence):
    heaviest = rec("heaviest", "무거운 처분기준에 따른다.")
    more = rec("aggravation", sentence, params={"object": "heaviest standard", "fraction": "1/2", "mode": "up_to"},
               scope="several violations")
    return ask([heaviest, more], b={"row": ["나."]}, facts={"combine": "heaviest", "combine_extra": True})


def test_a_mandatory_aggravation_excludes_the_bare_standard():
    got = combined("무거운 처분기준의 2분의 1의 범위에서 가중한다.")
    assert (got["value"], got["open_below"], got["status"]) == (">3..9/2", False or True, "range")


def test_a_discretionary_aggravation_keeps_it():
    got = combined("무거운 처분기준의 2분의 1의 범위에서 가중할 수 있다.")
    assert (got["value"], got["open_below"]) == ("3..9/2", False)


# ---- the maximum of the Act
def act_rows(*values, status="resolved", unit_="개월"):
    out = {}
    for basis, v in zip(("법제10조제1항제1호", "법제10조제1항제3호"), values):
        c = {"value": v, "unit": unit_, "provision": "L000001.A10", "uid": "L000001.A10", "sentence": "정지를 명할 수 있다."}
        out[(basis, ceilings.SANCTION)] = {"ref": basis, "status": status, "value": v, "unit": unit_, "doubts": [],
                                           "reason": None, "sentence": c["sentence"], "candidates": [c]}
    return out


def with_basis(n):
    t = table([(["가. 판매한 경우"], "1차", susp(n))])
    t["cells"].append({"role": "value", "r": 0, "c": 0, "rs": 1, "columns": ["근거 법조문"], "literal": "법 제10조제1항제1호",
                       "row_key": ["가. 판매한 경우"], "value": None})
    return t


def held(n, rows, **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": ["가."], "column": ["1차"], **more}
    return calc_rules.answer(q, record(with_basis(n)), {"segments": [], "rules": []}, True, rows)


def test_a_period_above_the_act_is_held_to_it():
    got = held(9, act_rows("6"))
    assert got["value"] == "6" and got["ceilings"][0]["source"] == "act" and "above" in got["doubts"][0]
    assert held(3, act_rows("6"))["value"] == "3" and held(3, act_rows("6"))["ceilings"] == []


def test_an_uncertain_provision_is_named_not_applied():
    got = held(9, act_rows("6", status="per_provision"))
    assert got["value"] == "9" and "not certain" in got["open_grounds"][0]["why"]
    assert held(9, act_rows("6", status="per_provision"))["ceilings"] == []


def test_only_a_sentence_that_grants_a_suspension_is_a_maximum():
    units = [*UNITS, unit("L000001.A20"), unit("L000001.A20.P1", "장관은 6개월 이내의 기간을 정하여 업무의 정지를 명할 수 있다."),
             unit("L000001.A21"), unit("L000001.A21.P1", "정지기간은 6개월을 초과할 수 없다.")]
    st = statutes(units=units)
    assert ceilings.suspension_maxima(st, DECREE, "법 제20조제1항")["value"] == "6"
    assert ceilings.suspension_maxima(st, DECREE, "법 제21조제1항")["status"] == "refused"


# ---- exclusion by citation
def replaced(row):
    r = rec("replacement", "지정취소인 경우에는 업무정지 3개월로 감경할 수 있다.", params={"from": "지정취소", "to": "업무정지",
            "value": "3개월", "mode": "exact"}, unless=[{"mark": "", "text": "법 제10조제1항제1호에 해당하는 경우", "of": "inline"}],
            modality="may")
    t = table([(["가. 거짓으로 지정받은 경우"], "1차", {"type": "action", "value": "지정취소"}),
               (["나. 미달한 경우"], "1차", {"type": "action", "value": "지정취소"})])
    for n, ho in enumerate(("1", "3")):
        t["cells"].append({"role": "value", "r": n, "c": 0, "rs": 1, "columns": ["근거 법조문"],
                           "literal": f"법 제10조제1항제{ho}호", "row_key": [], "value": None})
    return ask([r], tables=t, row=row, column="1차", unit_="action", facts={"reduce": True})


def test_the_citation_of_the_row_settles_an_exclusion():
    assert replaced("가.")["value"] == "지정취소"
    got = replaced("나.")
    assert (got["value"], got["status"], got["otherwise"]) == ("3", "range", "지정취소")


def test_a_citation_that_the_row_does_not_settle_stays_open():
    assert calc_rules.cited("제10조제1항제1호부터 제3호까지") == [("10", "1", "1"), ("10", "1", "2"), ("10", "1", "3")]
    rules = calc_rules.Rules(None, True)
    rules.cites, rules.table_basis = ["법 제10조제1항"], ["법 제10조제1항"]
    assert rules._cited("법 제10조제1항제1호에 해당하는 경우") is None
    assert rules._cited("법 제10조제2항에 해당하는 경우") is False
    assert rules._cited("제12조에 해당하는 경우") is None


# ---- rates by band
def banded(basis, of=500_000_000, num=500_000_000):
    bound = lambda v, word: {"value": v, "closed": word == "이하", "word": word}
    bands_ = [(None, bound("100000000", "이하"), "0.175"),
              (bound("100000000", "초과"), bound("300000000", "이하"), "0.15"), (bound("300000000", "초과"), None, "0.13")]
    t = {"section": "", "cells": []}
    for r, (lo, hi, f) in enumerate(bands_):
        span = {"type": "range", "of_kind": "money", "unit": "원", "lower": lo, "upper": hi}
        for c, column, value in ((1, "거래 규모", span),
                                 (3, "수수료 비율", {"type": "product", "of": "거래 규모", "factor": f, "unit": None})):
            t["cells"].append({"role": "value", "r": r, "c": c, "rs": 1, "columns": [column], "literal": f"{r}{c}",
                               "row_key": [str(r + 1)], "value": value,
                               **({"band": {"basis": basis, "words": "누진 적용"}} if c == 3 and basis else {})})
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "column": ["수수료"], "of": of, "num": {"원": num}}
    return calc_rules.answer(q, record(t), None, False)


def test_a_progressive_table_is_computed_by_band():
    got = banded("excess")
    assert got["value"] == "73500000" and got["applied"][0]["kind"] == "rate_by_band"


def test_a_table_that_does_not_say_refuses_with_both_values():
    got = banded("unknown")
    assert got["status"] == "refused" and "65000000" in got["reason"] and "73500000" in got["reason"]


def test_bands_of_another_amount_or_the_first_band_are_not_concerned():
    other = banded("unknown", of=10_000_000, num=500_000_000)       # the band may be of another amount: said so
    assert other["value"] == "1300000" and "does not say" in other["open_grounds"][-1]["source"]
    first = banded("unknown", of=50_000_000, num=50_000_000)        # both readings agree
    assert first["value"] == "8750000" and not any("band" in g["source"] for g in first["open_grounds"])
    assert banded("whole")["value"] == "65000000"


# ---- quotes, averages
def test_quotes_of_thousandths_and_after_a_comma():
    assert calc_expr.quoted({"quote": "6천분의 1에 해당하는", "value": "1/6000"}, ["6천분의1에해당하는"])[0] * 6000 == 1
    assert calc_expr.quoted({"quote": "700메가바이트 초과", "value": 700}, ["1건,700메가바이트초과"])[0] == 700


def test_a_number_inside_a_longer_one_is_still_not_quoted():
    import pytest
    for text in ["1,700메가바이트초과", "2700메가바이트초과"]:
        with pytest.raises(calc_rules.Refuse):
            calc_expr.quoted({"quote": "700메가바이트 초과", "value": 700}, [text])


def test_an_average_of_amounts():
    expr, consts, _ = calc_expr.prepare(["avg", {"given": 30}, {"given": 50}, {"given": 70}], [], False)
    vals = {k: (x, x) for k, (x, _) in consts.items()}
    assert calc_rules.evaluate(expr, vals) == (50, 50)


def test_the_stage_lists_annex_periods_above_the_act():
    from lawlean.annex import ceilings_run
    units = [*UNITS, unit("L000001.A20"), unit("L000001.A20.P1", "장관은 6개월 이내의 기간을 정하여 업무의 정지를 명할 수 있다.")]
    t = table([(["가. 판매한 경우"], "1차", susp(9)), (["나. 미달한 경우"], "1차", susp(3))])
    for n in (0, 1):
        t["cells"].append({"role": "value", "r": n, "c": 0, "rs": 1, "columns": ["근거 법조문"],
                           "literal": "법 제20조제1항", "row_key": [], "value": None})
    r = {"id": "L000002.T1", "law_uid": DECREE, "tables": [t]}
    assert ceilings_run.suspends(r) and not ceilings_run.suspends(record(table([(["가."], "1차", {"type": "action"})])))
    got = ceilings_run.sanction_rows(statutes(units=units), [r], {})
    assert [(x["value"], x["unit"], x["kind"]) for x in got] == [("6", "개월", ceilings.SANCTION)]
    assert len(got[0]["annex_over"]) == 1


# ---- the records of annex_rules round 7
def window(**params):
    return rec("repeat_window", "최근 30일 이내에 받은 경우에 적용한다.", params=params)


def test_a_window_in_days_or_months():
    offence = {"count": 3, "priors": [{"years_ago": 0.05, "ordinal": 2}]}
    assert ask([window(days="30")], facts={"offence": offence})["value"] == "3"
    assert ask([window(months="6")], facts={"offence": offence})["value"] == "3"
    old = {"count": 3, "priors": [{"years_ago": 0.2, "ordinal": 2}]}
    assert ask([window(days="30")], facts={"offence": old})["status"] == "refused"
    edge = {"count": 3, "priors": [{"years_ago": 0.08, "ordinal": 2}]}
    assert "end of a window" in ask([window(days="30")], facts={"offence": edge})["reason"]


def test_one_amount_per_ground():
    per = rec("reduction", "각 사유마다 1개월씩 감경한다.", params={"mode": "per_ground", "value": "1개월"})
    assert ask([per], facts={"reduce": True, "grounds": 2})["value"] == "1"
    assert ask([per], facts={"reduce": True})["status"] == "refused"
    assert ask([per], facts={"reduce": True, "grounds": 3})["status"] == "refused"
    assert ask([per], facts={"grounds": 2})["status"] == "refused"


def heavier():
    return rec("replacement", "최근 5년간 2회 정지를 받은 자가 다시 위반하면 등록을 취소해야 한다.",
               params={"mode": "replace", "direction": "heavier", "from": "업무정지", "to": "등록취소"},
               conditions=[{"mark": "", "text": "최근 5년간 2회 정지를 받은 자", "of": "inline"}])


def test_a_heavier_disposition_only_where_its_case_is_stated():
    got = ask([heavier()])                                      # ordered and not stated: both
    assert [c["value"] for c in got["cases"]] == ["등록취소", "업무정지 3개월"], got
    assert ask([heavier()], facts={"holds": ["최근 5년간 2회 정지를 받은 자"]})["value"] == "등록취소"
    assert ask([heavier()], facts={"not_holds": ["최근 5년간 2회 정지를 받은 자"]})["value"] == "3"


def test_it_is_not_a_reduction():
    got = ask([heavier()], facts={"reduce": True})
    assert got["status"] == "refused"


WARNED = [(["가. 판매한 경우"], "1차", susp(3)), (["나. 보고하지 않은 경우"], "1차", {"type": "action", "value": "경고"}),
          (["다. 표시하지 않은 경우"], "1차", susp(1))]


def with_warning(*b, among="업무정지", added=True):
    records = [rec("heaviest", "무거운 처분기준에 따른다."),
               rec("aggravation", "같은 업무정지인 경우 2분의 1의 범위에서 가중할 수 있다.", modality="may",
                   params={"object": "heaviest standard", "fraction": "1/2", "mode": "up_to", "among": among},
                   scope="several violations")]
    if added:
        records.append(rec("added_sanction", "경고를 함께 부과할 수 있다.", modality="may",
                           params={"sanction": "경고", "included": "경고"}))
    return ask(records, rows=WARNED, column="1차", b=[{"row": [x]} for x in b], facts={"combine": "heaviest"})


def test_a_warning_is_set_aside_and_named():
    got = with_warning("다.", "나.")
    assert got["value"] == "3..9/2" and got["added_sanctions"][0]["sanction"] == "경고"
    one = with_warning("나.")
    assert one["value"] == "3" and one["added_sanctions"]


def test_no_warning_no_added_sanction():
    got = with_warning("다.")
    assert got["value"] == "3..9/2" and got["added_sanctions"] == []
    assert with_warning("다.", "나.", added=False)["status"] == "refused"


def test_repetitions_assert_the_condition_of_the_record():
    r = per_repetition(conditions=[{"mark": "", "text": "절차가 진행되는 기간 중에 반복한 경우", "of": "inline"}])
    assert ask([r], facts={"repetitions": 2})["value"] == "6"
    hint = ask([r], facts={"holds": ["반복"]})
    assert hint["status"] == "refused" and "facts.repetitions" in hint["reason"]


def test_a_limit_also_read_as_a_cap_of_its_own_does_not_hang_on_the_partly_read_sentence():
    half = rec("aggravation", "2분의 1 범위에서 가중할 수 있고, 6개월을 넘을 수 없다.", params={"fraction": "1/2", "mode": "up_to"},
               limit={"kind": "fixed", "value": "6개월"}, unparsed="and another thing")
    cap = rec("cap", "가중하는 경우에도 6개월을 초과할 수 없다.", params={"value": "6개월"},
              limit={"kind": "fixed", "value": "6개월"}, applies_to=0)
    add = rec("sum_of_several", "각 처분기준을 합산한다.", params={"mode": "summed"})
    q = {"b": {"row": ["나."]}, "facts": {"combine": "sum"}}
    assert ask([half, add, cap], **q)["value"] == "4"
    assert ask([half, add], **q)["status"] == "refused"


# ---- the answer says when the maximum of the Act was not read
def notes(got):
    return [g["source"] for g in got["open_grounds"] if "maximum of the Act" in g["why"]]


def refused(code, reason):
    return {("법제10조제1항제1호", ceilings.SANCTION): {"ref": "법제10조제1항제1호", "status": "refused",
                                                    "reason_code": code, "reason": reason, "value": None,
                                                    "unit": None, "doubts": [], "candidates": []}}


def test_a_period_whose_maximum_was_not_read_says_so():
    got = held(3, refused("no_maximum", "no maximum found"))
    assert got["value"] == "3" and notes(got) == ["L000001.T0: no maximum found"] and got["review_candidate"]
    assert "not found" in notes(held(3, {("법제99조", ceilings.SANCTION): refused("no_maximum", "")[
        ("법제10조제1항제1호", ceilings.SANCTION)]}))[0]
    assert "no legal basis" in notes(held(3, {}))[0]
    assert "no annex_ceilings run" in notes(held(3, None))[0]


def test_a_maximum_read_or_read_as_none_or_given_needs_no_note():
    assert notes(held(3, act_rows("6"))) == []
    assert notes(held(3, refused("no_limit", "states no maximum"))) == []
    assert notes(held(3, refused("no_maximum", "x"), facts={"ceiling": 6})) == []


def test_an_amount_under_an_unread_maximum_says_so():
    money = {("법제20조", "과태료"): {"ref": "법제20조", "status": "refused", "reason_code": "no_maximum",
                                  "reason": "not read", "value": None, "unit": None, "doubts": [], "candidates": []}}
    t = table([(["가. 판매한 경우"], "1차", {"type": "money", "value": "1000000", "unit": "원"})])
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["1차"]}
    got = calc_rules.answer(q, record(t), {"segments": [], "rules": []}, True, money)
    assert got["value"] == "1000000" and notes(got) == ["L000001.T0: 법제20조: not read"]
    assert notes(calc_rules.answer(q, record(t), {"segments": [], "rules": []}, True, {})) == []


def test_a_provision_that_takes_over_another_has_its_maximum():
    units = [*UNITS, unit("L000001.A30"),
             unit("L000001.A30.P1", "장관은 6개월 이내의 기간을 정하여 업무의 정지를 명할 수 있다."),
             unit("L000001.A31"), unit("L000001.A31.P1", "정지에 관하여는 제30조제1항을 준용한다."),
             unit("L000001.A32"),
             unit("L000001.A32.P1", "정지에 관하여는 제30조제1항을 준용한다. 이 경우 \"6개월\"은 \"3개월\"로 본다."),
             unit("L000001.A33"), unit("L000001.A33.P1", "장관은 기간을 정하여 업무의 정지를 명할 수 있다.")]
    units += [unit("L000001.A34"), unit("L000001.A34.P1", "장관은 6월 이내의 기간을 정하여 업무의 정지를 명할 수 있다."),
              unit("L000001.A35"), unit("L000001.A35.P1", "장관은 6개월 이내의 기간을 정하여 품목(모든 품목을 말한다. "
                                                          "이하 같다)의 제조정지를 명할 수 있다.")]
    st = statutes(units=units)
    for article in ("34", "35"):
        got = ceilings.suspension_maxima(st, DECREE, f"법 제{article}조제1항")
        assert (got["value"], got["unit"]) == ("6", "개월")
    assert ceilings.suspension_maxima(st, DECREE, "법 제31조제1항")["value"] == "6"
    assert ceilings.suspension_maxima(st, DECREE, "법 제32조제1항")["reason_code"] == "no_maximum"
    assert ceilings.suspension_maxima(st, DECREE, "법 제33조제1항")["reason_code"] == "no_limit"
    for both in ("법 제33조제1항 및 제30조제1항", "법 제30조제1항 및 제33조제1항"):       # one limit, one without: not "none"
        assert ceilings.suspension_maxima(st, DECREE, both)["reason_code"] == "no_maximum"


def test_a_percentage_header_is_held_against_the_ratio_of_the_query():
    cells = [(["100만원 이상"], column, susp(n)) for column, n in (("1% 미만", 1), ("1% 이상 2% 미만", 2))]
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": ["100만원"], "num": {"ratio": "0.015"}}
    assert calc_rules.answer(q, record(table(cells)))["value"] == "2"
    assert calc_rules.answer({**q, "num": {"ratio": "0.064"}}, record(table(cells)))["status"] == "refused"


def test_a_closure_read_as_the_disposition_a_lighter_suspension_replaces():
    got = rules.parse(["폐쇄인 경우에는 6개월 이상의 사용중지 처분으로 감경할 수 있다."])["rules"]
    assert [(r["kind"], r["params"]["from"], r["params"]["to"]) for r in got] == [("replacement", "폐쇄", "사용중지")]


def test_a_marker_word_is_found_inside_a_label_of_two_levels():
    rows = [(["다. 적합하지 않은 경우 1) 인력기준 미달"], "1차", susp(3)), (["다. 적합하지 않은 경우 2) 시설기준 미달"], "1차", susp(1))]
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": ["다.", "2) 시설기준"], "column": ["1차"]}
    assert calc_rules.answer(q, record(table(rows)))["value"] == "1"
    assert calc_rules.answer({**q, "row": ["다.", "시설기준"]}, record(table(rows)))["status"] == "refused"


def test_a_limit_of_support_is_a_kind_of_suspension_of_the_heaviest_rule():
    got = rules.parse(["둘 이상의 처분기준이 재정지원 제한인 경우에는 가장 무거운 처분기준에 나머지 각각의 처분기준의 2분의 1 범위에서 가중한다."])
    assert [r["kind"] for r in got["rules"]] == ["aggravation"]


def test_a_basis_that_is_a_key_of_the_row_picks_its_maximum():
    rows = [(["가. 판매한 경우", "법 제10조제1항제1호"], "1차", susp(9))]
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": ["가."], "column": ["1차"]}
    got = calc_rules.answer(q, record(table(rows)), {"segments": [], "rules": []}, True, act_rows("6"))
    assert got["value"] == "6" and got["ceilings"][0]["ref"] == "법제10조제1항제1호"


# ── a maximum that was read and does not cut the answer is on the answer ──────────────────────────────────────────

def test_a_suspension_within_the_maximum_records_it():
    got = held(3, act_rows(6))
    assert got["status"] != "refused" and got["ceilings"] == []
    [c] = got["checked_ceilings"]
    assert (c["value"], c["unit"], c["source"]) == ("6", "개월", "act")
    assert c["provision"] and c["sentence"] and c["ref"]
    assert got["open_grounds"] == []


def test_a_cut_answer_records_the_maximum_as_applied_and_not_as_checked():
    got = held(9, act_rows(6))
    assert got["ceilings"] and got["checked_ceilings"] == []


def test_within_every_candidate_lists_every_candidate():
    rows = act_rows(6, status="per_provision")
    [row] = rows.values()
    row["candidates"] = [*row["candidates"], {**row["candidates"][0], "value": 12, "provision": "L000001.A11"}]
    got = held(3, rows)
    assert sorted(c["value"] for c in got["checked_ceilings"]) == ["12", "6"]


def test_no_maximum_read_records_nothing():
    assert held(3, {})["checked_ceilings"] == []


def test_the_maximum_is_shown_in_the_run_table():
    said = calc_run._maximum(held(3, act_rows(6)))
    assert said.startswith("within the Act's maximum 6개월 (")
    assert calc_run._maximum(held(3, {})) is None
