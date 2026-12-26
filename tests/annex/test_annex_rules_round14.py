# SPDX-License-Identifier: Apache-2.0
"""Discretion by a share in its many spellings, and a few standard sentences around it."""

from __future__ import annotations

import pytest

from lawlean.annex import rules


def _read(text: str) -> list[dict]:
    got = rules.parse([text])
    assert [s["status"] for s in got["segments"]] == ["full"]
    return got["rules"]


@pytest.mark.parametrize("text, kinds", [
    ("부과권자는 위반행위의 동기와 결과 등을 고려하여 해당 과태료 금액의 2분의 1 범위에서 그 금액을 줄일 수 있다.", ["reduction"]),
    ("처분권자는 업무정지 처분의 2분의 1의 범위에서 감경할 수 있다.", ["reduction"]),
    ("위반행위의 정도, 동기 및 그 결과 등을 고려하여 행정처분의 2분의 1의 범위에서 이를 늘리거나 줄일 수 있다.",
     ["aggravation", "reduction"]),
])
def test_discretion_by_a_share(text, kinds):
    got = _read(text)
    assert [r["kind"] for r in got] == kinds
    assert all(r["modality"] == "may" and r["params"]["fraction"] == "1/2" for r in got)


def test_the_sanction_named_as_the_subject_stays_a_condition():
    got = _read("이 경우 업무정지는 처분기준의 2분의 1의 범위에서 감경할 수 있다.")
    assert any("업무정지" in c["text"] for c in got[0]["conditions"])


def test_a_lighter_sanction_in_place_of_a_cancellation():
    got = rules.parse(["처분권자는 다음의 사유를 고려하여 지정취소 처분을 시정명령으로 감경할 수 있다."])
    assert [(r["kind"], r["params"]["from"], r["params"]["to"]) for r in got["rules"]] == \
        [("replacement", "지정취소", "시정명령")]


def test_the_last_sentence_of_an_item_needs_no_full_stop():
    got = _read("가목에 따라 가중된 부과처분을 하는 경우 가중처분의 적용 차수는 그 위반행위 전 부과처분 차수(가목에 따른 기간 내에 "
                "과태료 부과처분이 둘 이상 있었던 경우에는 높은 차수를 말한다)의 다음 차수로 한다")
    assert got[0]["kind"] == "repeat_count_basis"


def test_a_window_in_periods_of_its_own_is_of_its_items_and_stays_partly_read():
    got = rules.parse(["제2호파목의 위반행위의 횟수에 따른 과태료의 가중된 부과기준은 진단을 받아야 하는 날부터 1년 단위로 그 "
                       "위반행위에 해당할 때마다 적용한다."])
    assert [s["status"] for s in got["segments"]] == ["partial"]
    assert got["rules"][0]["conditions"][0] == {"mark": "", "text": "제2호파목", "of": "items"}


def test_the_lighter_suspension_added_to_the_heavier():
    got = _read("다만, 둘 이상의 처분기준이 동일한 사업정지인 경우에는 무거운 처분의 사업정지기간에 가벼운 처분의 2분의 1까지 "
                "가중할 수 있도록 하되, 그 최대기간은 12개월로 한다.")
    assert [r["kind"] for r in got] == ["aggravation", "cap"]
