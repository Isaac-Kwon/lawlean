# SPDX-License-Identifier: Apache-2.0
"""Limits on a raised amount or period, reductions listed by kind of sanction and related forms, each with a near
miss that must stay unread."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lawlean.annex import rules  # noqa: E402


def read(sentence):
    status, got, _ = rules.parse_sentence(sentence)
    return status, got


def params(got, kind):
    return [r["params"] for r in got if r["kind"] == kind]


def test_a_raised_amount_not_above_a_fixed_total():
    start = "이 경우 그 금액을 늘리는 경우에도 과징금의 총액은 3억원을 "
    status, got = read(start + "초과할 수 없다.")
    assert status == "full" and params(got, "cap") == [{"object": "과징금의 총액", "value": "3억원"}]
    assert read(start + "초과할 수 있다.")[0] != "full"


def test_a_ceiling_of_days_times_the_daily_amount_states_no_amount():
    start = "다만, 늘리는 경우에도 6개월(180일)에 제2호에 따른 1일에 해당하는 과징금의 금액을 곱한 "
    status, got = read(start + "금액을 초과할 수 없다.")
    assert status == "full" and got[0]["limit"] is None and "value" not in got[0]["params"]
    assert got[0]["params"]["times_period"] == "6개월" and got[0]["params"]["days"] == "180일"
    assert read(start + "금액의 2배를 초과할 수 없다.")[0] != "full"
    assert read("업무정지 1개월은 30일로 계산한다.")[0] == "full"
    assert read("법 제51조제2항제1호에 따른 업무정지 1개월은 30일로 계산한다.")[0] == "full"


def test_a_raised_period_of_the_items_named():
    start = "다만, 가중하는 경우에도 가목 및 나목에 따른 기간은 1년을 "
    status, got = read(start + "넘지 못한다.")
    assert status == "full" and got[0]["limit"] == {"kind": "fixed", "value": "1년"}
    assert got[0]["params"]["of_items"] == "가목 및 나목"
    assert read(start + "넘지 못하되, 위원회가 달리 정할 수 있다.")[0] != "full"


def test_not_above_the_sum_and_the_sum_cut_at_a_period():
    start = "이 경우 각 처분기준을 합산한 기간을 초과할 수 없고 합산한 업무정지기간이 1년을 초과하는 때에는 "
    status, got = read(start + "1년으로 본다.")
    assert status == "full" and [p["value"] for p in params(got, "cap")] == ["sum of the separate standards", "1년"]
    assert read(start + "2년으로 본다.")[0] != "full"


def test_up_to_a_fraction_of_the_lighter_standard_with_its_own_ceiling():
    start = ("다만, 둘 이상의 처분기준이 같은 업무정지인 경우에는 무거운 처분의 업무정지기간에 가벼운 처분의 2분의 1까지 "
             "가중할 수 있도록 하되, 그 기간은 ")
    status, got = read(start + "최대 3개월로 한다.")
    assert status == "full" and params(got, "aggravation")[0]["fraction_of"] == "lighter standard"
    assert params(got, "cap")[0]["value"] == "3개월" and got[0]["scope"] == "several violations all 업무정지"
    assert read(start + "위원회가 정한다.")[0] != "full"


def test_a_window_named_in_square_brackets():
    start = "위반행위의 횟수에 따른 행정처분의 가중된 부과기준은 최근 1년간[제2호나목1) 에 따른 위반행위의 경우에는 최근 3년간] "
    status, got = read(start + "같은 위반행위로 행정처분을 받은 경우에 적용한다.")
    assert status == "full" and [r["params"]["years"] for r in got] == ["3", "1"]
    assert got[0]["items"] == {"only": "제2호나목1)"} and got[1]["items"] == {"except": "제2호나목1)"}
    assert read(start + "같은 위반행위로 행정처분을 받은 횟수를 더하여 적용한다.")[0] != "full"


def test_a_cancellation_made_a_suspension_in_the_words_of_the_case():
    start = "이 경우 그 처분이 업무정지인 경우에는 그 처분기준의 2분의1의 범위에서 감경할 수 있고, "
    status, got = read(start + "지정취소 처분의 경우 2개월 이상의 업무정지처분으로 감경할 수 있다.")
    assert status == "full" and params(got, "replacement")[0]["from"] == "지정취소"
    assert read(start + "지정취소 처분의 경우 달리 감경할 수 있다.")[0] != "full"


def test_a_fee_raised_for_when_the_service_is_done():
    holiday = "공휴일에 하는 인증검사의 수수료는 위 표에 따른 수수료에 50퍼센트를 가산한 금액으로 "
    status, got = read(holiday + "하고, 국외에서의 인증검사 수수료는 위 표에 따른 수수료의 4배에 해당하는 금액으로 한다.")
    assert status == "full" and [p["fraction"] for p in params(got, "aggravation")] == ["50/100", "3"]
    assert read(holiday + "할 수 있다.")[0] != "full"


LEAD = ("라. 처분권자는 위반행위가 사소한 부주의로 인한 것으로 인정되는 경우에는 제2호의 개별기준에도 불구하고 그 처분을 "
        "다음의 구분에 따라 감경할 수 있다.")


def test_a_reduction_listed_by_kind_of_sanction():
    got = rules.parse([LEAD, "1) 영업정지: 그 처분기준 일수의 2분의 1의 범위에서 경감", "2) 등록취소: 영업정지 6개월의 처분으로 경감"])
    assert [s["status"] for s in got["segments"]] == ["full"] * 3
    cut, put = got["rules"]
    assert cut["kind"] == "reduction" and cut["conditions"][0]["text"] == "그 처분이 영업정지인 경우"
    assert put["params"] == {"from": "등록취소", "to": "영업정지", "value": "6개월", "mode": "exact"}
    miss = rules.parse([LEAD, "1) 영업정지: 그 처분기준 일수의 2분의 1의 범위에서 경감", "2) 등록취소: 위원회가 정하는 바에 따라 경감"])
    assert all(s["status"] != "full" for s in miss["segments"])


def test_the_heading_of_the_next_section_is_no_listed_ground():
    lines = ["5. 처분권자는 다음 각 목의 어느 하나에 해당하는 경우에는 그 처분을 감경할 수 있다.",
             "가. 위반행위가 사소한 부주의로 인한 것으로 인정되는 경우", "Ⅱ. 위반행위별 세부처분 기준"]
    got = rules.parse(lines)
    assert got["segments"][0]["status"] == "full" and not got["rules"][0]["unparsed"]
    lines[-1] = "Ⅱ. 위원회는 처분을 달리 정할 수 있다."
    assert rules.parse(lines)["rules"][0]["unparsed"]


def test_a_range_of_days_written_with_the_hanja_and_the_cap_on_the_raised_days():
    got = rules.parse(["장관은 피해 정도를 고려하여 제2호에 따른 해당 처분기준의 2분의 1 범위에서 그 일수(日數)를 줄이거나 늘릴 수 있다.",
                       "가목에 따라 일수를 늘리는 경우 그 기간은 6개월을 넘을 수 없다."])
    assert [s["status"] for s in got["segments"]] == ["full", "full"]
    assert [x["kind"] for x in got["rules"]] == ["aggravation", "reduction", "cap"]
    assert got["rules"][0]["params"]["fraction"] == "1/2" and got["rules"][2]["params"]["value"] == "6개월"
