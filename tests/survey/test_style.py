# SPDX-License-Identifier: Apache-2.0
"""PA3: style rules, one positive and one negative fixture per rule."""
from __future__ import annotations

import pytest

from lawlean.survey import style

RULES = style.load_rules()
BY = {r["id"]: r for r in RULES}

POS = {
    "S01": "당해 행정기관의 장은 통지한다.",
    "S02": "이 법을 적용함에 있어서 필요한 사항은",
    "S03": "금융기관 기타 대통령령으로 정하는 자",
    "S04": "동조 제5조에 위반하여 허가를 받은 자",
    "S05": "소정의 서류를 제출하여야 한다.",
    "S06": "상기 입증기간은 연장될 수 있다.",
    "S07": "1명 내지 3명으로 한다.",
    "S08": "신고 및/또는 등록",
    "S09": "계약에 의하여 정한다.",
    "S10": "지체 없이 통지하여야 한다.",
    "S11": "해산(解散)에 관한 사항",
}
NEG = {
    "S01": "해당 행정기관의 장은 통지한다.",
    "S02": "이 법을 적용할 때 필요한 사항은",
    "S03": "금융기관 그 밖에 대통령령으로 정하는 자",
    "S04": "같은 조에 위반하여 허가를 받은 자",
    "S05": "소정(所定)근로시간이 짧은 사람",
    "S06": "하기 위하여 필요한 때",
    "S07": "그 요건을 갖추지 아니하는 내지 못한다",
    "S08": "신고 또는 등록",
    "S09": "제5조제1항의 규정에 의한다.",
    "S10": "지체 없이 통지해야 한다.",
    "S11": "해산에 관한 사항",
}


def hits(text):
    return style.match_rules(text, RULES)


def test_every_rule_has_a_basis_with_source_or_reason():
    for r in RULES:
        assert r["basis"] in ("practice (unverified)", "reason")
        assert r["reason"].strip() and (r["source"].strip() if r["basis"].startswith("practice") else True)
        if r["basis"].startswith("practice"):
            assert "not verified" in r["source"]


@pytest.mark.parametrize("rid", sorted(POS))
def test_rule_fires_on_its_positive_fixture(rid):
    assert rid in hits(POS[rid])


@pytest.mark.parametrize("rid", sorted(NEG))
def test_rule_stays_quiet_on_its_negative_fixture(rid):
    assert rid not in hits(NEG[rid])


def test_scrub_replaces_citations_and_law_names():
    assert style.scrub("「민법」 제5조제1항의 규정에 의하여") == "§ §에 의하여"
    assert "§" in style.scrub("전조에 의한")


def test_citation_wording_is_not_a_style_hit():
    assert "S09" not in hits("제3조제2항에 의한 신고")
    assert "S09" in hits("협의에 의하여 정한다")


def test_mixed_rule_needs_both_forms_in_one_article():
    r = BY["S12"]
    units = [("L1.A1.P1", "허가를 받은 경우에는 통지한다."), ("L1.A1.P2", "취소한 때에는 공고한다.")]
    assert style.mixed_hits(r["pattern"], r["pattern_b"], units, r) == ("L1.A1.P1", "L1.A1.P2")
    assert style.mixed_hits(r["pattern"], r["pattern_b"], units[:1], r) is None


MIXED_POS = {
    "S12": [("L1.A1.P1", "허가를 받은 경우에는 통지한다."), ("L1.A1.P2", "취소한 때에는 공고한다.")],
    "S13": [("L1.A1.P1", "10일 이내에 신고하여야 한다."), ("L1.A1.P2", "두 명 이상이 참여한다.")],
}
MIXED_NEG = {
    "S12": [("L1.A1.P1", "허가를 받은 경우에는 통지한다."), ("L1.A1.P2", "취소한 경우에는 공고한다.")],
    "S13": [("L1.A1.P1", "10일 이내에 신고하여야 한다."), ("L1.A1.P2", "한 개업공인중개사는 그 업무를 한다.")],
}


import pytest as _pytest


@_pytest.mark.parametrize("rid", ["S12", "S13"])
def test_mixed_rules_fire_and_stay_quiet(rid):
    r = BY[rid]
    assert style.mixed_hits(r["pattern"], r["pattern_b"], MIXED_POS[rid], r) is not None
    assert style.mixed_hits(r["pattern"], r["pattern_b"], MIXED_NEG[rid], r) is None


def test_s13_does_not_take_han_gae_inside_a_longer_word():
    b = BY["S13"]["re_b"]
    assert not b.search("한 개업공인중개사")
    assert b.search("한 개월 이내") and b.search("두 명의 위원")


def test_precision_record_classes():
    from lawlean.survey import common
    p = common.precision({"S01": {"candidate": 8, "benign": 1, "false_positive": 1, "unjudged": 20}}, {"made_by": "x", "model": "m", "date": "d"})
    assert (p["sample_n"], p["correct"], p["partly"], p["wrong"]) == (10, 8, 1, 1)
    assert p["judged_by"] == "x (m)" and p["date"] == "d" and p["by_group"]["S01"]["sample_n"] == 10
