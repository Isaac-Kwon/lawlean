# SPDX-License-Identifier: Apache-2.0
from lawlean.quality import q5nlp


def test_ending_deontic_types():
    cases = {
        "신고하여야 한다.": "obligation",
        "처리하여서는 아니 된다.": "prohibition",
        "위원이 될 수 없다.": "cannot",
        "제공할 수 있다.": "may",
        "부과하지 아니할 수 있다.": "may-not-do",
        "공무원으로 본다.": "deeming",
        "1천만원 이하의 벌금에 처한다.": "sanction",
        "필요한 사항은 대통령령으로 정한다.": "delegation",
        "「상법」을 준용한다.": "mutatis",
        "위원회를 둔다.": "organ",
        "신청서를 검토한다(이하 \"검토\"라 한다).": "plain-act",
        "1. 동의를 받은 경우": "fragment",
        "다음 각 목의 사항을 포함할 것": "nominal",
    }
    for text, want in cases.items():
        assert q5nlp.ending(text) == want, text


def test_signals():
    s = "제1항에도 불구하고 다음 각 호의 어느 하나에 해당하는 경우에는 그러하지 아니하다."
    assert {"override", "list", "condition"} <= q5nlp.signals(s)
    assert "exception" in q5nlp.signals("위원회(분과위원회는 제외한다)는 심의한다.")
    assert q5nlp.signals("국가는 시책을 수립하여야 한다.") == set()


def test_mask_and_templates():
    a = q5nlp.mask("제1항 및 제3조의2제4항에 따른 신고의 절차에 필요한 사항은 대통령령으로 정한다.")
    b = q5nlp.mask("제5항에 따른 신고의 절차에 필요한 사항은 대통령령으로 정한다.")
    assert a == b
    assert q5nlp.template("제5항에 따른 신고의 절차에 필요한 사항은 대통령령으로 정한다.") == "delegated-detail"
    assert q5nlp.template("\"회사\"란 「상법」에 따른 회사를 말한다.") == "definition"
    assert q5nlp.template("국가는 시책을 수립하여야 한다.") is None
    assert q5nlp.template("다만, 필요한 사항은 대통령령으로 정한다.") is None


def test_heads_and_referents():
    assert q5nlp.head_noun("수사기관의 장") == "수사기관의 장"
    assert q5nlp.head_noun("취득세의 100분의 50") == "취득세"
    assert q5nlp.head_noun("비용의 전부 또는 일부") == "비용"
    assert q5nlp.head_noun("이") == ""
    assert q5nlp.same_referent("시ㆍ도지사", ["시도지사"])
    assert q5nlp.same_referent("자", ["허가신청자"])
    assert not q5nlp.same_referent("개설자", ["제조업자"])
