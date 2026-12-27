# SPDX-License-Identifier: Apache-2.0
"""What a query may leave unknown, and how the calculator states what it cannot settle. Hand-made tables only."""
from lawlean.annex import calc_rules
from test_annex_calc import FINES, HALF, cond, rec, record, table, won, with_rules


def susp(n, word="업무정지", unit="개월"):
    return {"type": "suspension", "action": word, "period": [{"value": str(n), "unit": unit}]}


SANCTIONS = [(["가. 거짓으로 지정받은 경우"], "1차", {"type": "action", "value": "지정취소"}),
             (["나. 지정기준에 못 미친 경우"], "1차", {"type": "action", "value": "지정취소"}),
             (["다. 업무를 하지 않은 경우"], "1차", susp(3)), (["다. 업무를 하지 않은 경우"], "2차", susp(6))]


def ask(rules_, rows=SANCTIONS, unit="action", row=("가.",), column=("1차",), **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": unit, "row": list(row), "column": list(column), **more}
    return calc_rules.answer(q, record(table(rows)), {"segments": [], "rules": rules_}, True)


def swap(mode="exact", value="6개월", modality="may", to="업무정지", was="지정취소", **more):
    got = rec("replacement", "취소는 업무정지로 감경할 수 있다.", params={"from": was, "to": to, "value": value, "mode": mode},
              **more)
    return {**got, "modality": modality}


def test_a_power_shows_both_sides_and_a_duty_one():
    got = ask([swap()], facts={"reduce": True})
    assert (got["status"], got["value"], got["otherwise"]) == ("range", "6", "지정취소")
    got = ask([swap(modality="must")], facts={"reduce": True})
    assert (got["status"], got["value"], got["otherwise"]) == ("value", "6", None)


def test_a_lower_bound_alone_is_answered_as_at_least():
    got = ask([swap("at_least", "2개월")], facts={"reduce": True})
    assert (got["value"], got["open_above"], got["unit"], got["otherwise"]) == ("2..", True, "개월", "지정취소")
    got = ask([swap("at_least", "2개월")], facts={"reduce": True, "aggravate": True})
    assert got["status"] == "refused"                       # nothing is added to an open amount


def test_two_sanctions_offered_say_that_the_pairing_is_not_decided():
    got = ask([swap(to="업무정지 또는 직무정지")], facts={"reduce": True})
    assert any("not decided" in d for d in got["doubts"])


def test_a_silent_query_is_told_that_nothing_was_adjusted():
    got = ask([swap()])
    assert got["value"] == "지정취소" and got["unadjusted"][0]["adjust"] == "reduce" and got["review_candidate"]
    assert ask([swap()], facts={"reduce": False})["unadjusted"] == []
    got = with_rules([rec("reduction", "줄일 수 있다.", params=HALF)])
    assert [x["source"] for x in got["unadjusted"]] == ["줄일 수 있다."]


def test_an_unknown_ground_lists_both_outcomes():
    got = ask([swap()], facts={"reduce": "unknown"})
    assert got["status"] == "conditional" and [c["value"] for c in got["cases"]] == ["6", "지정취소"]
    assert got["cases"][0]["assume"][0]["condition"] == "a ground of reduction holds" and not got["unadjusted"]


def test_an_unknown_earlier_disposition_sets_the_column():
    window = rec("repeat_window", params={"years": "1"})
    for prior in ({"years_ago": "unknown", "ordinal": 1}, {"years_ago": "0.5", "ordinal": 1, "counts": "unknown"}):
        got = ask([window], row=["다."], facts={"offence": {"count": "unknown", "priors": [prior]}})
        assert [c["value"] for c in got["cases"]] == ["업무정지 6개월", "업무정지 3개월"]
    got = ask([window], row=["다."], facts={"offence": {"count": "unknown",
                                                       "priors": [{"years_ago": "0.5", "ordinal": 1}]}})
    assert got["value"] == "업무정지 6개월"
    got = ask([window], row=["다."], facts={"offence": {"count": 2, "priors": [{"years_ago": "unknown"}]}})
    assert got["status"] == "refused" and "unknown" in got["reason"]


def test_a_rule_about_items_is_decided_from_the_row():
    only = swap(conditions=[cond("제2호나목 및 다목", "items")])
    assert ask([only], facts={"reduce": True})["value"] == "지정취소"
    assert ask([only], row=["나."], facts={"reduce": True})["value"] == "6"
    but = swap(unless=[cond("제2호나목")])
    assert ask([but], row=["나."], facts={"reduce": True})["value"] == "지정취소"
    assert ask([but], facts={"reduce": True})["value"] == "6"


def test_item_words():
    assert calc_rules.item_paths("제2호나목1)ㆍ2) 및 다목") == [("나", "1)"), ("나", "2)"), ("다",)]
    assert calc_rules.item_paths("제2호너목부터 러목까지") == [("너",), ("더",), ("러",)]
    assert calc_rules.item_paths("제3호가목") is None and calc_rules.item_paths("위의 경우") is None
    assert calc_rules.row_path(["가. 하나", "1) 둘"]) == ("가", "1)") and calc_rules.row_path(["1. 총칙"]) is None


def test_two_reductions_that_are_not_combined_are_alternatives():
    one = {**swap("exact", "3개월"), "path": ["1.", "가."]}
    two = {**swap("exact", "1개월"), "path": ["1.", "나."]}
    bar = {**rec("exclusion", "가목과 중복하여 적용하지 않는다.", params={"with_item": "가목"}), "path": ["1.", "나."]}
    assert "disagree" in ask([one, two], facts={"reduce": True})["reason"]
    got = ask([one, two, bar], facts={"reduce": True})
    assert sorted(c["value"] for c in got["cases"]) == ["1", "3"]
    assert ask([one, bar], facts={"reduce": True})["value"] == "3"


def test_half_of_each_other_standard_is_added():
    rows = [(["가. 하나"], "1차", susp(6)), (["나. 둘"], "1차", susp(2)), (["다. 셋"], "1차", susp(4))]
    add = rec("aggravation", params={"object": "heaviest standard", "fraction": "1/2", "mode": "add",
                                     "fraction_of": "each other standard"}, scope="several violations all 업무정지")
    got = ask([rec("heaviest"), add], rows, "susp", b=[{"row": ["나."]}, {"row": ["다."]}],
              facts={"combine": "heaviest"})
    assert got["value"] == "9"
    got = ask([rec("sum_of_several")], rows, "개월", b=[{"row": ["나."]}, {"row": ["다."]}], facts={"combine": "sum"})
    assert got["value"] == "12"


def test_amounts_of_the_case_are_summed_for_a_bracket():
    rows = [(["3억원 이상 4억원 미만"], "금액", won(1)), (["4억원 이상"], "금액", won(2))]
    rows = [([k[0]], c, v) for k, c, v in rows]
    got = ask([], rows, "원", row=["4억원"], column=["금액"], compute=["mul", "a", "3"])
    assert got["value"] == "6"
    assert ask([], rows, "원", row=[], column=["금액"], num={"원": ["1", "2"]})["status"] == "refused"


def test_the_unit_is_what_was_computed():
    rows = [(["가."], "요율", {"type": "rate", "value": "2", "unit": "%"})]
    got = ask([], rows, "ratio", column=["요율"], compute=["mul", "a", "1000"], num={"원": 1000})
    assert (got["value"], got["unit"]) == ("20", "원")
    got = ask([], rows, "ratio", column=["요율"], compute=["mul", "a", "1000"])
    assert (got["value"], got["unit"]) == ("20", None) and "unit is not stated" in got["doubts"][0]


def test_outcomes_that_agree_are_merged():
    many = [rec("reduction", f"{w} 문장.", params=HALF, conditions=[cond(f"{w}의 경우")]) for w in "가나다라마"]
    got = with_rules(many, facts={"reduce": True})
    assert got["status"] == "conditional" and len(got["cases"]) == 2 and {c["value"] for c in got["cases"]} == \
        {"1000000..2000000", "2000000"}
    assert sum(1 + len(c.get("or_assume", [])) for c in got["cases"]) == 6


def test_a_disposition_that_does_not_count_is_left_out():
    window = rec("repeat_window", params={"years": "1"})
    prior = {"years_ago": "0.5", "ordinal": 1, "counts": False}
    got = ask([window], row=["다."], facts={"offence": {"count": 1, "priors": [prior]}})
    assert got["value"] == "업무정지 3개월"


def test_a_phrase_that_fits_two_conditions_names_both():
    two = [rec("reduction", params=HALF, conditions=[cond("소상공인인 경우")]),
           rec("reduction", "둘.", params=HALF, conditions=[cond("소상공인이 아닌 경우")])]
    reason = with_rules(two, facts={"reduce": True, "not_holds": ["소상공인"]})["reason"]
    assert "소상공인인경우" in reason and "소상공인이아닌경우" in reason
