# SPDX-License-Identifier: Apache-2.0
"""PA4: one positive and one negative fixture per candidate kind, in the phrasing of Korean statutes."""
from __future__ import annotations

from lawlean.survey import abbrev

LAW = {"uid": "L000001"}


def u(uid: str, text: str, title: str = "") -> dict:
    return {"uid": uid, "text": text, "kind": "paragraph", "_title": title}


def kinds(units: list[dict]) -> list[str]:
    return sorted(i["kind"] for i in abbrev.analyse_law(LAW, units))


PAD = "정부는 해외건설사업의 활성화와 국제경쟁력 강화를 위하여 필요한 금융ㆍ세제상의 지원과 정보의 제공 및 인력 양성을 위한 시책을 수립하고 시행하여야 한다. "
MID = u("L000001.A10.P1", PAD)
DECL = u("L000001.A19.P1", '이 법에 따라 해외에 투자하는 회사(이하 "해외건설투자회사"라 한다)는 등록하여야 한다.')


def test_used_before_defined_positive_and_negative():
    early = u("L000001.A4.P1", "국가는 해외건설투자회사를 지원할 수 있다.")
    assert "used_before_defined" in kinds([early, MID, DECL])
    assert "used_before_defined" not in kinds([MID, DECL, u("L000001.A20.P1", "해외건설투자회사는 보고하여야 한다.")])


def test_use_before_definition_in_purpose_or_citing_article_is_set_apart():
    purpose = u("L000001.A1", "이 법은 해외건설투자회사의 설립에 필요한 사항을 정함을 목적으로 한다.")
    cited = u("L000001.A4.P1", "국가는 제19조에 따른 해외건설투자회사를 지원할 수 있다.")
    for early in (purpose, cited):
        ks = kinds([early, MID, DECL])
        assert "before_definition_article" in ks and "used_before_defined" not in ks


def test_full_after_defined_positive_and_negative():
    decl = u("L000001.A2.P1", '한국농어촌공사(이하 "공사"라 한다)는 농어촌정비사업을 시행한다.')
    assert "full_after_defined" in kinds([decl, u("L000001.A3.P1", "한국농어촌공사는 보고하여야 한다.")])
    assert "full_after_defined" not in kinds([decl, u("L000001.A3.P1", "공사는 보고하여야 한다.")])
    listed = u("L000001.A2.P1", '한국전력공사, 한국농어촌공사(이하 "공사"라 한다)는 사업을 시행한다.')
    assert "full_after_defined" not in kinds([listed, u("L000001.A3.P1", "한국농어촌공사는 보고하여야 한다.")])


def test_abbr_never_used_positive_and_negative():
    decl = u("L000001.A2.P1", '국가유산청장(이하 "청장"이라 한다)은 계획을 수립하여야 한다.')
    assert "abbr_never_used" in kinds([decl, u("L000001.A3.P1", "문화체육관광부장관은 보고하여야 한다.")])
    assert "abbr_never_used" not in kinds([decl, u("L000001.A3.P1", "청장은 보고하여야 한다.")])


def test_term_never_used_positive_and_negative():
    defn = u("L000001.A2.I1", '"심의회"란 정책을 심의하는 기관을 말한다.', "정의")
    assert "term_never_used" in kinds([defn, u("L000001.A3.P1", "국가는 정책을 수립하여야 한다.", "계획")])
    assert "term_never_used" not in kinds([defn, u("L000001.A3.P1", "심의회는 정책을 심의한다.", "심의")])
    outside = u("L000001.A2.I1", '"심의회"란 정책을 심의하는 기관을 말한다.', "목적")
    assert "term_never_used" not in kinds([outside, u("L000001.A3.P1", "국가는 정책을 수립하여야 한다.")])


def test_citing_the_declaring_article_anywhere_in_the_sentence_is_set_apart():
    # judge item L013784.A13.P1: "제13조에 따라 ... 취업지원 프로그램" cites the article by number, far before the term
    cited = u("L000001.A4.P1", "국가는 제19조에 따라 등록한 회사 중에서 대통령령으로 정하는 요건을 갖춘 해외건설투자회사를 지원할 수 있다.")
    ks = kinds([cited, MID, DECL])
    assert "before_definition_article" in ks and "used_before_defined" not in ks


def test_ordinary_nouns_of_the_stoplist_are_not_a_use_before_definition():
    decl = u("L000001.A19.P1", '이 법에 따라 설치한 회의(이하 "회의"라 한다)는 심의한다.')
    early = u("L000001.A4.P1", "국가는 회의를 지원할 수 있다.")
    assert "used_before_defined" not in kinds([early, MID, decl])
    assert all(r.strip() for r in abbrev.load_stoplist().values())


def test_a_term_that_follows_a_law_name_belongs_to_that_law():
    # judge item L005805.A96.P1: 「국가공무원법」 제78조에 따른 징계사유
    early = u("L000001.A4.P1", "「국가공무원법」 제78조에 따른 해외건설투자회사는 지원한다.")
    assert "used_before_defined" not in kinds([early, MID, DECL])


def test_full_form_that_is_a_law_name_is_not_abbreviated():
    decl = u("L000001.A2.P1", '한국학교설치법(이하 "학교법"이라 한다)에 따른다.')
    assert "full_after_defined" not in kinds([decl, u("L000001.A3.P1", "한국학교설치법에 따라 보고한다.")])


def test_any_article_number_before_the_term_sets_it_apart():
    # judge items: "제33조에 따른 표준규격품", "제8조제1항에 따른 사업시행자"
    early = u("L000001.A4.P1", "국가는 제8조제1항에 따른 해외건설투자회사를 지원할 수 있다.")
    ks = kinds([early, MID, DECL])
    assert "before_definition_article" in ks and "used_before_defined" not in ks
    far = u("L000001.A4.P1", "국가는 해외건설투자회사를 지원할 수 있다.")
    assert "used_before_defined" in kinds([far, MID, DECL])


def test_citation_far_before_the_term_still_counts():
    early = u("L000001.A4.P1", "국가는 제8조에 따라 허가를 받은 해외건설투자회사를 지원할 수 있다.")
    assert "used_before_defined" not in kinds([early, MID, DECL])


def test_two_character_short_form_without_full_form_is_ordinary_noun():
    t = "이 법에서 사용하는 용어의 뜻은 다음과 같다. 1. 갑이 한 일(이하 \"사건\"이라 한다)"
    early = u("L000001.A2.P1", "사건은 접수한다.")
    assert not [k for k in kinds([early, u("L000001.A3.P1", t)]) if k in ("used_before_defined", "before_definition_article")]


def test_scope_limited_declaration_reads_only_its_article():
    # "(이하 이 조 및 제5조에서 ...)" and "(이하 이 조에 한정하여 ...)" limit the abbreviation like "이 조에서"
    assert abbrev.scope_of('가(이하 이 조 및 제5조에서 "공사"라 한다)', 1, None) == "article"
    assert abbrev.scope_of('가(이하 이 항에서만 "공사"라 한다)', 1, None) == "paragraph"
    assert abbrev.scope_of('가(이하 "공사"라 한다)', 1, None) is None
    decl = u("L000001.A2.P1", '한국농어촌공사(이하 이 조에서 "공사"라 한다)는 사업을 시행한다.')
    later = u("L000001.A5.P1", "국가는 공사를 지원한다.")
    assert "used_before_defined" not in kinds([later, decl])
    assert "abbr_never_used" in kinds([decl, later])


def test_name_protection_clause_is_not_a_use_before_definition():
    early = u("L000001.A4.P1", "누구든지 해외건설투자회사라는 명칭을 사용하지 못한다.")
    assert "used_before_defined" not in kinds([early, MID, DECL])
    early2 = u("L000001.A4.P1", "누구든지 해외건설투자회사 또는 이와 유사한 명칭을 사용하지 못한다.")
    assert "used_before_defined" not in kinds([early2, MID, DECL])
    assert abbrev.name_protection_at("해외건설투자회사라는 명칭", "해외건설투자회사", 0)
    assert not abbrev.name_protection_at("해외건설투자회사는 보고한다", "해외건설투자회사", 0)
