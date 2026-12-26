# SPDX-License-Identifier: Apache-2.0
"""Round 16: a model record that says something else than its sentence is refused, and the sentence that counts the
offence number keeps no conditions of its own."""

import pytest

from lawlean.annex import rules_model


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
