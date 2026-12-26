# SPDX-License-Identifier: Apache-2.0
"""Forms of the general rules read in round 7, each with a near miss that must not be read. Sentences are synthetic."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lawlean.annex import rules  # noqa: E402


def read(sentence):
    status, got, rest = rules.parse_sentence(sentence)
    assert status == "full", (status, rest)
    return got


def not_read(sentence, *kinds):
    status, got, _ = rules.parse_sentence(sentence)
    assert status != "full", [r["kind"] for r in got]
    assert not {r["kind"] for r in got} & set(kinds)


def texts(rec, key="conditions"):
    return [c["text"] for c in rec.get(key) or []]


def one(got, kind):
    found = [r for r in got if r["kind"] == kind]
    assert len(found) == 1, [r["kind"] for r in got]
    return found[0]


# ---- a warning beside the heaviest standard -----------------------------------------------------------------------
HEAVY = ("다만, 둘 이상의 처분기준이 모두 업무정지인 경우에는 각 처분기준을 합산한 기간을 넘지 않는 범위에서 "
         "무거운 처분기준의 2분의 1 범위에서 ")
WARN = "둘 이상의 처분기준 중 경고가 포함되어 있는 경우에는 경고를 함께 "


@pytest.mark.parametrize("tail, may", [("가중할 수 있고, " + WARN + "부과할 수 있다.", "may"),
                                       ("가중하고, " + WARN + "부과한다.", "must"),
                                       ("늘리고, " + WARN + "부과한다.", "must")])
def test_added_sanction(tail, may):
    got = read(HEAVY + tail)
    added = one(got, "added_sanction")
    assert (added["modality"], added["params"]["sanction"]) == (may, "경고")
    assert texts(added) == ["둘 이상의 처분기준 중 경고가 포함되어 있는 경우"]
    assert one(got, "aggravation")["modality"] == may


def test_a_warning_that_replaces_is_not_an_added_one():
    not_read("둘 이상의 처분기준 중 경고가 포함되어 있는 경우에는 경고를 부과하지 않는다.", "added_sanction")


# ---- violations repeated during the procedure ---------------------------------------------------------------------
PROCEDURE = "행정처분을 하기 위한 절차가 진행되는 기간 중에 반복하여 같은 사항을 위반한 경우에는 "


def test_per_repetition_with_its_total():
    got = rules.parse(["가. " + PROCEDURE + "그 위반 횟수마다 처분기준의 2분의 1씩을 더하여 처분한다. "
                       "이 경우 처분을 합산한 기간이 6개월을 초과할 수 없다."])["rules"]
    rep = one(got, "per_repetition")
    assert rep["modality"] == "must"
    assert rep["params"] == {"fraction": "1/2", "base": "처분기준", "mode": "add", "cap": "6", "cap_unit": "개월"}
    assert texts(rep) == [PROCEDURE.removesuffix("에는 ")]
    assert one(got, "cap")["params"]["value"] == "6개월"


def test_per_repetition_without_a_total_and_discretionary():
    rep = one(read(PROCEDURE + "그 위반 횟수마다 처분기준의 2분의 1까지 가중할 수 있다."), "per_repetition")
    assert (rep["modality"], rep["params"]["mode"], "cap" in rep["params"]) == ("may", "up_to", False)


@pytest.mark.parametrize("sentence", [
    "검사 기간이 4시간을 초과하는 경우에는 그 초과하는 검사 횟수마다 해당 수수료의 20퍼센트씩 더하여 내야 한다.",
    PROCEDURE + "그 위반 횟수마다 행정처분을 한다."])
def test_a_repetition_without_a_fraction_of_the_standard(sentence):
    not_read(sentence, "per_repetition")


# ---- the repeat window and the day it is counted from -------------------------------------------------------------
WINDOW = "위반행위의 횟수에 따른 행정처분 기준은 "


def test_window_in_days_for_one_item():
    got = one(read("제2호나목에 따른 " + WINDOW + "최근 30일 이내에 같은 위반행위로 행정처분을 받은 경우에 적용한다."),
              "repeat_window")
    assert got["params"]["days"] == "30" and got["items"] == {"only": "제2호나목"}


def test_the_other_items_of_a_list_of_windows():
    got = rules.parse(["1) 제2호가목에 따른 " + WINDOW + "최근 6개월 이내에 같은 위반행위로 행정처분을 받은 경우에 적용한다.",
                       "2) 그 밖의 경우 " + WINDOW + "최근 1년 이내에 같은 위반행위로 행정처분을 받은 경우에 적용한다."])["rules"]
    assert texts(got[1], "unless") == ["제2호가목"] and "그 밖의 경우" not in texts(got[1])


def test_two_windows_with_the_bracket_before_the_end_of_the_period():
    got = read(WINDOW + "최근 1년(제2호다목의 경우에는 2년)간 같은 위반행위로 행정처분을 받은 경우에 적용한다.")
    assert [r["params"]["years"] for r in got] == ["1", "2"]
    assert texts(got[0], "unless") == texts(got[1]) == ["제2호다목"]


def test_a_window_counted_from_another_day_is_not_read():
    not_read(WINDOW + "처분일을 기준으로 최근 2년간 같은 위반행위로 행정처분을 받는 경우에 적용한다.", "repeat_window")


@pytest.mark.parametrize("sentence", [
    "이 경우 기간의 계산은 같은 위반행위로 행정처분을 받은 날과 그 처분 후 다시 같은 위반행위를 하여 적발된 날을 기준으로 한다.",
    "이 경우 기간의 계산은 위반행위에 대해 행정처분을 받은 날(과징금을 부과받은 경우에는 그 날을 말한다)과 그 처분 후 다시 "
    "같은 위반행위를 하여 적발된 날을 기준으로 한다."])
def test_basis_days(sentence):
    assert one(read(sentence), "repeat_count_basis")["params"]["start"] == "disposition_received"


def test_a_basis_counted_from_the_violation_is_not_read():
    not_read("이 경우 기준적용일은 최초의 위반행위가 있었던 날부터 같은 위반행위로 다시 적발된 날을 기준으로 한다.",
             "repeat_count_basis")


# ---- totals, longest standard, a period named as its standard -----------------------------------------------------
def test_total_of_a_suspension():
    assert one(read("다만, 업무정지의 총 기간은 6개월을 초과할 수 없다."), "cap")["params"]["value"] == "6개월"
    not_read("다만, 업무정지의 총 기간은 6개월을 초과하는 것이 원칙이다.", "cap")


def test_longest_period_and_half_of_each_other():
    got = read("위반행위가 둘 이상인 경우에는 가장 긴 등록제한기간에 나머지 각각의 등록제한기간의 2분의 1 범위에서 가중하되, "
               "합산한 기간은 3년을 초과할 수 없다.")
    up = one(got, "aggravation")
    assert (up["modality"], up["params"]["fraction_of"], one(got, "cap")["params"]["value"]) == \
        ("must", "each other standard", "3년")
    not_read("위반행위가 둘 이상인 경우에는 가장 긴 등록제한기간에 나머지 각각의 등록제한기간을 모두 반영한다.", "aggravation")


def test_fraction_of_the_standard_after_the_period():
    got = read("처분권자는 운영정지기간을 처분기준의 2분의 1 범위에서 가중하거나 감경할 수 있다.")
    assert [(r["kind"], r["modality"], r["params"]["fraction"]) for r in got] == \
        [("aggravation", "may", "1/2"), ("reduction", "may", "1/2")]


# ---- reductions for certain items or conditions -------------------------------------------------------------------
CASE = ("위반사항이 검사 결과에 영향을 미치지 않는다고 판단되는 경우로서 그 처분기준이 검사업무정지인 경우에는 "
        "그 처분기준의 2분의 1의 범위에서 감경할 수 있고, 지정취소인 경우에는 검사업무정지 3개월 이상의 범위에서 감경할 수 있다.")


def test_the_case_holds_for_both_clauses():
    got = read(CASE)
    assert [r["kind"] for r in got] == ["reduction", "replacement"]
    assert all("판단되는 경우" in texts(r)[0] for r in got)
    assert got[1]["params"]["mode"] == "at_least" and got[1]["params"]["upper"] == "not stated"


def test_items_taken_out_by_the_proviso():
    out = rules.parse(["마. 처분권자는 그 처분을 감경할 수 있다. 다만, 제2호 가목부터 다목까지 해당하는 경우는 제외한다."])
    red = one(out["rules"], "reduction")
    assert red["items"]["except"] == "제2호가목부터 다목까지" and texts(red, "unless") == ["제2호가목부터 다목까지"]
    alone = rules.parse(["마. 다만, 제2호 가목부터 다목까지 해당하는 경우는 제외한다."])
    assert alone["segments"][0]["status"] == "partial"


def test_replacement_after_a_count():
    got = one(read("처분권자는 제2호나목에 따른 행정처분 중 2차 이상 위반을 이유로 지정취소 처분을 해야 하는 경우로서 "
                   "사소한 부주의로 인정되는 경우에는 업무정지 1개월로 감경할 수 있다."), "replacement")
    assert (got["params"]["from"], got["params"]["to"], got["params"]["value"]) == ("지정취소", "업무정지", "1개월")
    assert texts(got)[0].startswith("2차 이상")
    not_read("처분권자는 제2호나목에 따른 행정처분 중 2차 이상 위반을 이유로 지정취소 처분을 해야 하는 경우로서 "
             "사소한 부주의로 인정되는 경우에는 업무정지로 감경할 수 있다.", "replacement")


GROUNDS = ["다. 부과권자는 다음의 어느 하나에 해당하는 경우에는 과태료 금액의 2분의 1[1)의 경우에는 4분의 3]의 범위에서 "
           "그 금액을 감경할 수 있다.", "1) 사정이 어려운 경우", "2) 사소한 오류인 경우"]


def test_a_second_fraction_for_some_grounds():
    got = rules.parse(GROUNDS)["rules"]
    assert [(r["params"]["fraction"], texts(r)) for r in got] == \
        [("1/2", ["사소한 오류인 경우"]), ("3/4", ["사정이 어려운 경우"])]
    assert not any(r["unparsed"] for r in got)


def test_a_bracket_naming_a_ground_that_is_not_listed():
    got = rules.parse([GROUNDS[0].replace("1)의", "3)의"), *GROUNDS[1:]])["rules"]
    assert all(r["unparsed"] for r in got)


# ---- an amount for each ground, a heavier disposition, an ordered suspension --------------------------------------
def test_per_ground_amounts():
    got = read("감경 또는 가중 사유에 해당하는 경우 각 사유마다 영업정지기간에서 1개월씩 감경 또는 가중(과징금의 경우 "
               "2천만원을 감경 또는 가중)한다.")
    assert [(r["kind"], r["modality"], r["params"]["mode"], r["params"]["value"], r["params"]["money"]) for r in got] \
        == [(k, "must", "per_ground", "1개월", "2천만원") for k in ("aggravation", "reduction")]
    not_read("감경 또는 가중 사유에 해당하는 경우 각 사유마다 영업정지기간을 조정한다.", "reduction", "aggravation")


def test_cancellation_after_two_suspensions():
    got = one(read("비고: 최근 5년간 2회의 영업정지처분을 받은 사실이 있는 자가 다시 위반한 경우에는 등록을 취소해야 한다."),
              "replacement")
    assert (got["modality"], got["params"]["direction"], got["params"]["to"]) == ("must", "heavier", "등록취소")
    not_read("비고: 최근 5년간 2회의 영업정지처분을 받은 사실이 있는 자는 따로 관리해야 한다.", "replacement")


def test_ordered_suspension_is_a_replacement_only_under_a_reduction():
    line = "1) 지정취소의 경우에는 3개월 이상의 사업정지를 명할 수 있다"
    got = rules.parse(["마. 처분권자는 그 처분기준을 다음의 기준에 따라 경감할 수 있다.", line])["rules"]
    rep = one(got, "replacement")
    assert (rep["params"]["from"], rep["params"]["mode"], rep["params"]["value"]) == ("지정취소", "at_least", "3개월")
    other = rules.parse(["마. 처분권자는 다음의 처분을 할 수 있다.", line])["rules"]
    assert not [r for r in other if r["kind"] == "replacement"]


def test_every_discretion_says_whether_it_is_mandatory():
    for sentence in (HEAVY + "가중한다.", HEAVY + "가중할 수 있다."):
        assert all(r["modality"] in ("may", "must") for r in read(sentence))


def test_three_periods_in_one_bracket():
    got = read(WINDOW + "최근 1년(제5호의 경우에는 2년, 제26호의 경우에는 5년)간 같은 위반행위로 행정처분을 받은 경우에 적용한다.")
    assert [r["params"]["years"] for r in got] == ["2", "5", "1"]
    assert [r["items"] for r in got] == [{"only": "제5호"}, {"only": "제26호"}, {"except": "제5호, 제26호"}]


def test_a_window_case_that_names_its_own_period():
    got = read(WINDOW + "최근 1년간(제3조를 위반한 경우에는 조사의 주기가 1년 이상이면 3년간을 말한다) 같은 위반행위로 과태료를 "
               "부과받은 경우에 적용한다.")
    assert [r["params"]["years"] for r in got] == ["1", "3"]
    assert texts(got[1]) == ["제3조를 위반한 경우에는 조사의 주기가 1년 이상이면"]


def test_total_of_an_operation_suspension_without_a_comma():
    assert one(read("다만 가중하는 경우에도 운영정지 기간은 6개월을 넘을 수 없다."), "cap")["params"]["value"] == "6개월"


def test_a_basis_that_says_when_it_does_not_apply_is_not_read():
    not_read("이 경우 기준의 적용일은 행정처분을 받은 날과 다시 같은 위반행위를 적발한 날을 기준으로 하되, 품목이 다를 때에는 "
             "이 기준을 적용하지 않는다.", "repeat_count_basis")


def test_an_exception_holds_for_both_fractions():
    got = rules.parse([GROUNDS[0] + " 다만, 과태료를 체납하고 있는 위반행위자의 경우에는 그렇지 않다.", *GROUNDS[1:]])["rules"]
    assert all(texts(r, "unless") for r in got if r["kind"] == "reduction")


def test_beside_a_warning_the_kind_is_of_the_standards_not_of_all_violations():
    head = "다만, 둘 이상의 기준이 동일한 업무정지인 경우에는 무거운 처분기준의 2분의 1의 범위에서 가중할 수 있"
    status, got, _ = rules.parse_sentence(head + "고, 둘 이상의 처분기준 중 경고가 포함되어 있는 경우에는 경고를 함께 부과할 수 있다.")
    added = [r for r in got if r["kind"] == "aggravation"]
    assert status == "full" and added[0]["scope"] == "several violations" and added[0]["params"]["among"] == "업무정지"
    near = [r for r in rules.parse_sentence(head + "다.")[1] if r["kind"] == "aggravation"]     # no warning proviso
    assert near[0]["scope"] == "several violations all 업무정지" and "among" not in near[0]["params"]
