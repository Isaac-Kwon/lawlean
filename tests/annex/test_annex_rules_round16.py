# SPDX-License-Identifier: Apache-2.0
"""Round 16: a model record that says something else than its sentence is refused, and the sentence that counts the
offence number keeps no conditions of its own."""

import pytest

from lawlean.annex import rules, rules_model


def mapped(text, *raw):
    records, reasons, refused = rules_model.map_sentence(text, {"rules": list(raw)})
    return records, [r["check"] for r in refused]


@pytest.mark.parametrize("text,raw,check", [
    ("위반행위가 둘 이상인 경우에는 가장 중한 과태료 금액의 2분의 1까지 가중하여 부과할 수 있다.",
     {"kind": "heaviest", "quote": "가장 중한 과태료 금액"}, "modality"),
    ("최근 2년간 업무정지 처분을 3회 받은 자가 다시 사유에 해당하게 된 경우에는 대행취소 처분을 할 수 있다.",
     {"kind": "repeat_window", "quote": "최근 2년간 업무정지 처분을 3회 받은 자가"}, "kind"),
    ("부과기준은 최근 1년간(제2호카목의 경우에는 3년간) 같은 위반행위로 처분을 받은 경우에 적용한다.",
     {"kind": "repeat_window", "quote": "제2호카목의 경우에는 3년간"}, "period"),
    ("제2호의 개별기준에도 불구하고 1차 위반의 경우에도 제한 기간을 6개월로 한다.",
     {"kind": "reference", "quote": "제2호의 개별기준에도 불구하고 1차 위반의 경우에도 제한 기간을 6개월로 한다"}, "derogation"),
    ("그 밖에 필요한 기준과 방법 등에 관한 사항은 위원회가 정하여 고시한다.",
     {"kind": "reference", "quote": "기준과 방법 등에 관한 사항은 위원회가 정하여 고시한다"}, "reference"),
    ("특별한 사유가 있는 경우에는 100분의 50을 초과하여 줄일 수 있다.",
     {"kind": "reduction", "number": ["100분의 50"], "quote": "100분의 50을 초과하여 줄일 수 있다"}, "bound"),
])
def test_record_against_its_words(text, raw, check):
    records, checks = mapped(text, raw)
    assert check in checks
    assert not records


def test_step_sentence_keeps_no_conditions():
    text = ("가목에 따른 가중된 부과처분을 하는 경우 가중처분의 적용 차수는 그 위반행위 전 부과처분 차수(가목에 따른 기간 "
            "내에 과태료 부과처분이 둘 이상 있었던 경우에는 높은 차수를 말한다)의 다음 차수로 한다.")
    records, checks = mapped(text, {
        "kind": "repeat_count_basis", "quote": text,
        "conditions": ["가목에 따른 가중된 부과처분을 하는 경우", "가목에 따른 기간 내에 과태료 부과처분이 둘 이상 있었던 경우에는"]})
    assert not checks
    assert records[0]["conditions"] == []
    assert records[0]["params"] == {"next": "highest_prior_in_window_plus_1", "window_item": "가목"}


def read(text):
    status, records, _ = rules._read_sentence(text)
    return status, records


def test_cancellation_said_beside_the_reduction():
    status, records = read("위반행위가 다음 각 호의 어느 하나에 해당하는 경우에는 그 행정처분 기준이 업무정지에 해당하는 때에는 해당 "
                           "업무정지기간의 2분의 1의 범위에서 그 기간을 줄일 수 있고, 지정취소에 해당하는 때에는 3개월 이상 6개월 "
                           "이하의 업무정지로 줄일 수 있다.")
    assert status == "full"
    lighter = records[1]
    assert (lighter["kind"], lighter["modality"]) == ("replacement", "may")
    assert lighter["params"] == {"from": "지정취소", "to": "업무정지", "mode": "range", "min": "3개월", "max": "6개월"}


@pytest.mark.parametrize("text,kinds", [
    ("다만, 과징금의 총액은 3천만원을 초과할 수 없다.", ["cap"]),
    ("이 경우 합산한 훈련정지 기간이 1년을 초과할 때에는 1년으로 한다.", ["cap"]),
    ("다만, 1년을 넘지 않는 범위에서 각 처분기준을 합산하여 처분할 수 있다.", ["sum_of_several", "cap"]),
])
def test_ceiling_sentences(text, kinds):
    status, records = read(text)
    assert status == "full"
    assert [r["kind"] for r in records] == kinds


def test_share_that_is_its_own_range():
    text = "처분권자는 특별한 사유가 있다고 인정되는 경우에는 처분기준의 2분의 1 범위에서 감경할 수 있다."
    raw = {"kind": "reduction", "number": ["2분의 1"], "quote": text, "limit": "2분의 1 범위에서",
           "conditions": ["특별한 사유가 있다고 인정되는 경우에는"]}
    records, _ = mapped(text, raw)
    assert records[0]["_note"] == []
    records, _ = mapped(text.replace("2분의 1 범위", "과태료의 상한의 범위"), dict(
        raw, quote=text.replace("2분의 1 범위", "과태료의 상한의 범위"), limit="과태료의 상한의 범위", number=[]))
    assert records[0]["_note"]


def test_standards_added_up_is_a_ceiling_of_its_own():
    text = ("다만, 둘 이상의 처분기준이 모두 업무정지인 경우에는 각 처분기준을 합산한 기간을 넘지 않는 범위에서 무거운 처분기준의 "
            "2분의 1 범위에서 가중한다.")
    records, _ = mapped(text, {"kind": "aggravation", "number": ["2분의 1"], "quote": text,
                               "limit": "각 처분기준을 합산한 기간을 넘지 않는 범위에서",
                               "conditions": ["둘 이상의 처분기준이 모두 업무정지인 경우에는"]})
    assert [r["kind"] for r in records] == ["aggravation", "cap"]
    assert records[1]["limit"] == {"kind": "sum_of_parts"}


def test_step_sentence_without_its_subject_words():
    text = ("다목에 따라 위반행위의 횟수에 따른 행정처분을 하는 경우에 그 위반행위 전 행정처분 차수(다목에 따른 기간 내에 "
            "행정처분이 둘 이상 있었던 경우에는 높은 차수를 말한다)의 다음 차수로 한다.")
    records, checks = mapped(text, {
        "kind": "repeat_count_basis", "quote": text,
        "conditions": ["다목에 따라 위반행위의 횟수에 따른 행정처분을 하는 경우에",
                       "다목에 따른 기간 내에 행정처분이 둘 이상 있었던 경우에는 높은 차수를 말한다"]})
    assert not checks
    assert records[0]["conditions"] == []
