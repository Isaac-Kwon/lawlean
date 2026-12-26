# SPDX-License-Identifier: Apache-2.0
"""Forms that stop the reader in many annexes: each read form, with a near miss that stays unread."""

import pytest

from lawlean.annex import rules


def read(sentence):
    status, got, rest = rules.parse_sentence(sentence)
    assert status == "full", (status, rest)
    return got


def unread(sentence, *kinds):
    status, got, _ = rules.parse_sentence(sentence)
    assert status != "full", [r["kind"] for r in got]
    assert not {r["kind"] for r in got} & set(kinds)


def test_reduce_written_with_the_other_word():
    got = read("금융위원회는 위반행위의 정도 등을 고려하여 별표에 따른 과태료 금액의 2분의 1의 범위에서 그 금액을 경감하거나 가중할 수 있다.")
    assert {r["kind"] for r in got} == {"reduction", "aggravation"}
    assert {r["params"]["fraction"] for r in got} == {"1/2"}


@pytest.mark.parametrize("sentence", [
    "업무정지기간은 법 제3조에 따른 업무정지의 기준에 따라 부과되는 기간을 말하며, 업무정지기간의 1개월은 30일로 본다.",
    "영업정지 기간은 위반행위의 종류 등을 고려하여 별표 1로 정하는 기간(늘리거나 줄이는 경우에는 늘거나 줄어든 기간을 말한다)을 말한다.",
])
def test_the_period_as_the_law_sets_it(sentence):
    assert read(sentence)[0]["kind"] == "reference"


def test_a_period_defined_by_its_own_length_is_not_a_reference():
    unread("휴약기간은 마지막 투약 후 7일이 지난 날까지의 기간을 말한다.", "reference")


@pytest.mark.parametrize("over, value", [("초과하는", "5억원"), ("넘는", "1억원")])
def test_an_amount_over_a_sum_is_that_sum(over, value):
    got = read(f"제2호에 따라 산출한 과징금 부과금액이 {value}을 {over} 경우에는 과징금 부과금액을 {value}으로 한다.")
    assert got[0]["limit"] == {"kind": "fixed", "value": value}


def test_two_different_sums_are_not_a_ceiling():
    unread("과징금 부과금액이 5억원을 초과하는 경우에는 과징금 부과금액을 3억원으로 한다.", "cap")


def test_a_total_that_may_not_pass_a_sum_by_law():
    assert read("다만, 과징금 총액은 법 제84조제1항에 따라 1억원을 초과할 수 없다.")[0]["limit"]["value"] == "1억원"


def test_a_ceiling_of_the_base_amount_limits_nothing_else():
    got = read("이 경우 산출한 기준금액은 45억원을 넘을 수 없다.")
    assert got[0]["limit"] is None and got[0]["params"]["base_amount_cap"] == "45억원"


@pytest.mark.parametrize("stops", ["영업정지", "업무정지"])
def test_each_other_standard_added_with_a_ceiling(stops):
    got = read(f"다만, 위반행위가 모두 {stops}에 해당할 경우에는 가장 무거운 {stops}기간(처분기준이 같을 때에는 그 중 하나의 처분기준)에 "
               f"나머지 위반행위에 대한 {stops}기간의 2분의 1을 합산한 기간을 가중하여 처분하되, 그 기간은 6개월을 초과할 수 없다.")
    assert [r["kind"] for r in got] == ["heaviest", "aggravation", "cap"]
    assert got[1]["params"]["mode"] == "add" and got[1]["scope"] == f"several violations all {stops}"
    assert got[2]["limit"] == {"kind": "fixed", "value": "6개월"}


def test_cut_or_raise():
    got = read("금융위원회는 위반행위의 정도 등을 고려하여 제2호에 따른 과태료 금액을 감경하거나 2분의 1의 범위에서 가중할 수 있다.")
    assert [r["kind"] for r in got] == ["reduction", "aggravation"]
    assert "fraction" not in got[0]["params"] and got[1]["params"]["fraction"] == "1/2"


def test_a_warning_not_cured_is_a_repeat():
    got = read("제2호의 개별기준에 따른 행정처분 기준이 경고인 경우 처분권자가 1개월 이내에 개선할 것을 알렸으나 그 위반 상태가 "
               "개선되지 않았을 때에는 반복하여 위반한 것으로 본다.")
    assert got[0]["params"]["deemed_repeat"] == "not cured after notice" and got[0]["conditions"]


def test_windows_named_in_one_bracket():
    got = read("위반행위의 횟수에 따라 가중된 행정처분기준은 최근 1년(제2호가목의 경우에는 2년, 제3호나목의 경우에는 3년)간 같은 위반행위로 행정처분을 받은 경우에 적용한다.")
    assert [(r["params"]["years"], r.get("items")) for r in got] == [("2", {"only": "제2호가목"}), ("3", {"only": "제3호나목"}), ("1", {"except": "제2호가목, 제3호나목"})]


def test_a_bracket_that_is_not_a_list_of_periods():
    unread("위반행위의 횟수에 따른 처분기준은 최근 1년(조사가 있은 해는 뺄 수 있다)간 같은 위반행위로 행정처분을 받은 경우에 적용한다.",
           "repeat_window")


def test_an_older_disposition_not_counted():
    got = read("다만, 적발된 날로부터 소급하여 1년이 되는 날 전에 한 부과처분은 가중처분의 차수 산정 대상에서 제외한다.")
    assert got[0]["params"]["years"] == "1"


def test_cut_by_kind_of_sanction():
    got = read("강사가 시·도경찰청장이 알기 전에 스스로 신고한 때에는 자격취소는 자격정지 3개월로, 그 밖의 자격정지는 그 처분기준의 "
               "2분의 1까지 감경할 수 있다.")
    assert [r["kind"] for r in got] == ["replacement", "reduction"]
    assert got[0]["params"]["from"] == "자격취소" and got[1]["params"]["fraction"] == "1/2"


def test_a_ceiling_on_a_raise_stands_without_the_sentence_before_it():
    got = rules.parse(["가. 처분권자는 형편에 맞추어 알맞게 정한다. 다만, 늘리는 경우에도 법 제9조에 따른 과태료의 상한을 넘을 수 없다."])
    assert got["segments"][-1]["status"] == "full"


def test_the_unread_rest_names_its_case():
    assert rules._unread_when("지정취소인 경우에는 알맞게 정한다")[0]["when"] == "지정취소인 경우"
    assert rules._unread_when("지정취소인 경우에는 알맞게 정한다 / 그 밖에는 따로 정한다") == []


def test_a_window_lengthened_by_the_suspension():
    got = read("위반행위의 횟수에 따른 행정처분의 가중된 처분 기준은 최근 1년간(과정 운영 정지를 받은 경우에는 그 기간을 합한 기간으로 한다) "
               "같은 위반행위로 행정처분을 받은 경우에 적용한다.")
    assert [r["params"].get("plus") for r in got] == ["period of the suspension", None]


def test_the_period_named_twice():
    got = read("처분권자는 위반행위의 동기 등을 고려하여 제2호에 따른 해당 제재기간의 2분의 1의 범위에서 자격제한기간을 늘릴 수 있다.")
    assert got[0]["kind"] == "aggravation" and got[0]["params"]["fraction"] == "1/2"
