# SPDX-License-Identifier: Apache-2.0
"""PA9: body creation patterns and name rules."""
from __future__ import annotations

from lawlean.survey import bodies


def test_creation_patterns():
    assert bodies.creations("한국은행에 정책결정기구로서 금융통화위원회를 둔다.") == [("금융통화위원회", "둔다")]
    assert bodies.creations("도지사는 광역이동지원센터를 설치하여야 한다.") == [("광역이동지원센터", "설치")]
    assert bodies.creations("한국도로공사를 설립한다.")[0][0] == "한국도로공사"


def test_no_creation_without_a_body_noun_or_verb():
    assert bodies.creations("각 단체에 사무총장 1명을 둔다.") == []
    assert bodies.creations("위원회의 운영에 필요한 사항은 대통령령으로 정한다.") == []


def test_generic_names():
    assert bodies.is_generic("분과위원회") and bodies.is_generic("사무기구") and bodies.is_generic("위원회")
    assert not bodies.is_generic("금융통화위원회")


def test_near_pairs_need_a_shared_start_and_length():
    pairs = bodies.near_pairs(["기금운영위원회", "기금운용위원회", "감사위원회", "심사위원회", "농산물수급조절위원회"])
    assert ("기금운영위원회", "기금운용위원회", "one_edit") in pairs
    assert not any("감사위원회" in p[:2] for p in pairs)


def test_spacing_variants_are_found():
    assert bodies.near_pairs(["국가 인권위원회", "국가인권위원회"])[0][2] == "same_after_spacing"


def test_creator_newer_needs_another_law_promulgated_later():
    old = {"uid": "L1", "promulgated": "2000-01-01"}
    new = {"uid": "L2", "promulgated": "2020-01-01"}
    assert bodies.creator_newer(new, old) == 1
    assert bodies.creator_newer(old, new) == 0
    assert bodies.creator_newer(old, {"uid": "L1", "promulgated": "1990-01-01"}) == 0
    assert bodies.creator_newer({"uid": "L3"}, old) == 0


def test_stale_edge_must_be_unambiguous_refers_with_newer_creator():
    e = {"edge": "refers", "creator_newer": 1, "ambiguous": 0}
    assert bodies.is_stale(e)
    assert not bodies.is_stale({**e, "ambiguous": 1})
    assert not bodies.is_stale({**e, "creator_newer": 0})
    assert not bodies.is_stale({**e, "edge": "creates"})


def test_bare_function_committees_are_generic_and_organ_named_ones_are_not():
    for name in ("조정위원회", "운영위원회", "자문위원회", "심사위원회"):
        assert bodies.is_generic(name), name
    for name in ("국가보훈위원회", "개인정보보호위원회", "공정거래위원회"):
        assert not bodies.is_generic(name), name
