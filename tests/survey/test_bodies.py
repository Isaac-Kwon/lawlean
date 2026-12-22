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


def test_bare_function_committees_are_generic_and_organ_named_ones_are_not():
    for name in ("조정위원회", "운영위원회", "자문위원회", "심사위원회"):
        assert bodies.is_generic(name), name
    for name in ("국가보훈위원회", "개인정보보호위원회", "공정거래위원회"):
        assert not bodies.is_generic(name), name


def test_no_law_level_staleness_flag():
    assert not hasattr(bodies, "creator_newer") and not hasattr(bodies, "is_stale")


def test_level_qualified_body_is_its_own_name():
    # judge item: a sub-level body must not resolve to the parent body
    txt = "읍ㆍ면ㆍ동 단위 지역사회보장협의체를 둘 수 있다."
    (name, _), = bodies.creations(txt)
    assert name == "읍ㆍ면ㆍ동 단위 지역사회보장협의체"
    assert bodies.qualified_start("시ㆍ군ㆍ구에 지역사회보장협의체를 둔다", 7) == 7


def test_class_qualified_body_is_its_own_name():
    txt = "사단급 군급식위원회를 둔다."
    (name, _), = bodies.creations(txt)
    assert name == "사단급 군급식위원회"


def test_body_name_inside_a_law_title_is_neither_creation_nor_reference():
    assert bodies.creations("「한국도로공사 직원 복무규정」에 따라 센터를 둔다.") == []
    assert bodies.mask_titles("「한국도로공사법」에 따른 한국도로공사") == " " * 9 + "에 따른 한국도로공사"
    assert bodies.creations("「한국도로공사법」에 따라 한국도로공사를 설립한다.") == [("한국도로공사", "설립")]


def test_title_names_marks_body_named_by_a_law():
    tn = bodies.title_names(["한국도로공사법", "한국철도공사 직원 복무규정", "도로법"])
    assert tn["한국도로공사"] == "한국도로공사법" and tn["한국철도공사"] == "한국철도공사 직원 복무규정"
    assert "도로법" not in tn
