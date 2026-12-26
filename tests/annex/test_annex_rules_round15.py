# SPDX-License-Identifier: Apache-2.0
"""Sentences that round 15 reads: several violations said with a count, a ground that keeps its own proviso,
and the lighter sanction named for a named one."""

import pytest

from lawlean.annex import rules, rules_model


def read(text):
    status, records, _ = rules._read_sentence(text)
    return status, records


@pytest.mark.parametrize("text", [
    "위반행위가 2개 이상인 경우에는 그 중 가장 무거운 행정처분 기준에 따른다.",
    "하나의 위반행위가 둘 이상의 조치 기준에 해당하면 그 중 중한 조치 기준을 적용한다.",
    "위반행위가 둘 이상인 경우로서 그에 해당하는 각각의 입찰제한 기준이 다른 경우에는 그 중 무거운 입찰제한 기준에 따른다.",
])
def test_heaviest_spellings(text):
    status, records = read(text)
    assert status == "full"
    assert [(r["kind"], r["scope"]) for r in records] == [("heaviest", "several violations")]


def test_at_the_same_time_each_added():
    status, records = read("동시에 둘 이상의 위반행위가 있는 경우에는 그 중 무거운 행정처분 기준에 나머지 행정처분 기준의 "
                           "2분의 1을 각각 더하여 처분한다.")
    assert status == "full"
    assert records[0]["params"]["fraction_of"] == "each other standard"


def test_lighter_sanction_for_a_named_one():
    status, records = read("이 경우 견책을 감경하는 경우에는 경고로 감경하고, 그 처분이 업무정지인 경우에는 "
                           "가중한 업무정지기간은 6개월을 초과할 수 없다.")
    assert status == "full"
    assert [(r["kind"], r["modality"]) for r in records] == [("replacement", "may"), ("cap", "may_not")]
    assert (records[0]["params"]["from"], records[0]["params"]["to"]) == ("견책", "경고")
    assert records[1]["conditions"][0]["text"] == "그 처분이 업무정지인 경우"


def test_ground_with_its_own_proviso():
    assert rules._is_ground("표창 경력이 있는 경우. 다만, 징계처분 전의 표창 경력은 제외한다.")
    # items or persons excepted: a rule of its own, not read here
    assert not rules._is_ground("모범적으로 경영한 경우. 다만, 제2호 개별기준의 가목에 해당하는 경우는 제외한다.")
    assert not rules._is_ground("인증을 받은 경우. 다만, 다음의 어느 하나에 해당하는 기관은 제외한다.")
    assert not rules._is_ground("인증을 받은 경우. 다만, 과태료를 줄일 수 없다.")


def test_waiver_that_may_be_given():
    text = "처분권자는 특별한 사유가 있는 경우에는 처분을 면제하거나 그 처분기준의 2분의 1의 범위에서 경감하여 처분할 수 있다."
    reading = {"rules": [{"kind": "exclusion", "quote": "처분을 면제하거나", "conditions": ["특별한 사유가 있는 경우에는"]}]}
    records, _, _ = rules_model.map_sentence(text, reading)
    assert [(r["kind"], r["modality"]) for r in records] == [("exclusion", "may")]
