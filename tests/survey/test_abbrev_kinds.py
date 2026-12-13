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
