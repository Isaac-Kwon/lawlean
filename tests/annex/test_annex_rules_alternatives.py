# SPDX-License-Identifier: Apache-2.0
"""Sentence forms that were read only in part: each with a near miss that must stay unread. Synthetic sentences."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lawlean.annex import rules  # noqa: E402


def read(sentence):
    status, got, _ = rules.parse_sentence(sentence)
    return status, got


def of(got, kind):
    return [r for r in got if r["kind"] == kind]


HEAD = "이 경우 그 처분이 업무정지인 경우에는 그 처분기준의 2분의 1의 범위에서 감경할 수 있고, "


def test_two_alternatives_share_one_verb():
    status, got = read(HEAD + "등록취소인 경우에는 3개월의 업무정지 처분으로, 허가취소인 경우에는 3월 이상 1년 이내의 업무정지 "
                       "처분으로 각각 감경(법 제1조에 해당하는 경우는 제외한다)할 수 있다.")
    one, two = of(got, "replacement")
    assert status == "full" and one["params"]["value"] == "3개월" and one["params"]["from"] == "등록취소"
    assert (two["params"]["min"], two["params"]["max"]) == ("3개월", "1년")
    assert one["unless"] and two["unless"] and of(got, "reduction")[0]["params"]["fraction"] == "1/2"
    assert read(HEAD + "등록취소인 경우에는 전 차수의 업무정지 처분으로, 허가취소인 경우에는 업무정지 처분으로 각각 "
                "감경할 수 있다.")[0] != "full"


def test_a_mandatory_wording_under_a_may_sentence():
    status, got = read("이 경우 그 처분이 업무정지인 경우에는 그 처분기준의 2분의 1의 범위에서 줄이고, 지정취소인 경우에는 "
                       "2개월 이상의 업무정지 처분으로 줄인다.")
    assert status == "full" and {r["modality"] for r in got} == {"may"}
    assert read("지정취소인 경우에는 2개월 이상의 업무정지 처분으로 줄인다.")[0] != "full"


def test_criteria_left_to_a_rule():
    tail = "그 구체적인 감경기준은 시장이 규칙으로 정할 수 있다."
    status, got = read(tail)
    assert status == "full" and got == []       # read, and no rule: a power to make criteria refers to nothing
    assert read("그 구체적인 감경기준은 시장이 정하는 바에 따라 2분의 1로 한다.")[0] != "full"


@pytest.mark.parametrize("sentence, limit", [
    ("다만, 법 제3조에 따른 행정처분의 기간을 넘을 수 없다.", {"kind": "statutory_maximum", "ref": "법 제3조"}),
    ("다만, 법 제3조제1항에 따라 6개월을 넘을 수 없다.", {"kind": "fixed", "value": "6개월"}),
])
def test_a_ceiling_by_the_act(sentence, limit):
    status, got = read(sentence)
    assert status == "full" and got[0]["limit"] == limit
    assert read(sentence.replace("없다.", "없으나, 위원회가 인정하면 그러하지 아니하다."))[0] != "full"


def test_a_sum_with_its_own_ceiling():
    status, got = read("다만, 둘 이상의 처분기준이 모두 업무정지인 경우에는 각 처분기준을 합산한 기간(1년을 초과하는 경우에는 "
                       "1년을 말한다)을 넘지 않는 범위에서 무거운 처분기준의 2분의 1 범위에서 늘릴 수 있다.")
    assert status == "full" and {c["limit"]["kind"] for c in of(got, "cap")} == {"sum_of_parts", "fixed"}
    assert read("다만, 가동시간(1년을 초과하는 경우에는 1년을 말한다)의 2분의 1 범위에서 늘릴 수 있다.")[0] != "full"


def test_a_group_whose_sanction_is_not_reduced():
    status, got = read("다만, 법 제5조에 해당하는 자에 대해서는 제한기간을 줄여서는 안 된다.")
    assert status == "full" and got[0]["params"]["what"] == "no reduction" and got[0]["conditions"]
    assert read("다만, 법 제5조에 해당하는 자에 대해서는 감경하지 아니할 수 있다.")[0] != "full"


def test_days_cut_when_a_period_is_changed():
    status, got = read("영업정지 1개월은 30일로 보며, 감경처분하려는 경우 그 영업정지기간을 산정할 때 1일 미만은 처분기간에서 "
                       "제외한다.")
    assert status == "full" and [r["kind"] for r in got] == ["unit_conversion", "rounding"]
    assert read("감경처분하려는 경우 그 영업정지기간을 산정할 때 1일 미만은 1일로 본다.")[0] != "full"


def test_a_raise_of_the_heaviest_surcharge():
    head = "위반행위가 둘 이상인 경우로서 그에 해당하는 각각의 처분기준이 모두 %s인 경우에는 각 처분기준을 합산한 금액을 "\
           "넘지 않는 범위에서 무거운 과징금 금액의 2분의 1 범위에서 가중할 수 있다."
    status, got = read(head % "과징금 부과처분")
    assert status == "full" and of(got, "aggravation")[0]["conditions"]
    assert read(head % "영업정지")[0] != "full"                # a surcharge standing in for a period


def test_dates_the_window_is_counted_between():
    start = "이 경우 위반횟수는 같은 위반행위에 대하여 과태료 부과처분을 한 날과 그 처분 후의 위반행위를 다시 적발한 날을 "
    status, got = read(start + "기준으로 하여 계산한다.")
    assert status == "full" and got[0]["kind"] == "repeat_count_basis"
    assert read(start + "기준으로 하되, 품목이 다르면 적용하지 않는다.")[0] != "full"


def test_one_window_for_named_violations_and_one_for_the_rest():
    lead = "위반행위의 횟수에 따른 행정처분의 기준은 제2호다목의 위반행위에 대해서는 최근 2년간, "
    status, got = read(lead + "그 밖의 위반행위에 대해서는 최근 1년간 같은 위반행위로 행정처분을 받은 경우에 적용한다.")
    assert status == "full" and [r["params"]["years"] for r in got] == ["2", "1"]
    assert got[0]["items"] == {"only": "제2호다목"} and got[1]["items"] == {"except": "제2호다목"}
    assert read(lead + "그 밖의 위반행위에 대해서는 위원회가 정하는 기간 동안 적용한다.")[0] != "full"


def test_a_disposition_put_in_place_of_another():
    status, got = read("감차명령을 가중하는 경우에는 사업면허취소로 하고, 감경하는 경우에는 90일 이상의 사업정지로 할 것")
    assert status == "full" and got[0]["params"]["direction"] == "heavier" and got[1]["params"]["value"] == "90일"
    assert read("처분을 감경하는 경우에는 한 단계 낮은 기준을 적용할 것")[0] != "full"


def test_an_annex_with_no_table_is_read_from_its_text():
    record = {"class": "no_table", "title": "과징금의 금액", "general_rules": [], "notes": [],
              "other_text": [{"text": "과징금 금액의 2분의 1 범위에서 가중할 수 있다."}]}
    assert rules.prose_only(record)["general_rules"] == record["other_text"]
    assert rules.prose_only({**record, "title": "시설 기준"})["general_rules"] == []


def test_the_heaviest_disposition_content_is_the_heaviest_standard():
    start = "다만, 둘 이상의 처분 내용이 모두 업무정지인 경우에는 각 처분 내용을 합산한 기간(1년을 초과하는 경우에는 1년을 말한다)"
    status, got = read(start + "을 넘지 않는 범위에서 무거운 처분 내용의 2분의 1 범위에서 늘릴 수 있다.")
    assert status == "full" and [r["params"]["value"] for r in of(got, "cap")] == ["sum of the separate standards", "1년"]
    assert read(start + "을 고려하여 처분 내용을 정한다.")[0] != "full"
