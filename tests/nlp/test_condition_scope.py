# SPDX-License-Identifier: Apache-2.0
"""Which earlier clauses take the modality of the last predicate (lawlean.nlp.decompose), on invented sentences."""
import pytest

from lawlean.nlp.decompose import decompose


def first(sentence: str) -> str:
    return decompose(sentence)[0]["mod"]


@pytest.mark.parametrize("sentence", [
    "허가를 받은 자가 사업을 폐업하거나 휴업한 경우에는 신고하여야 한다.",
    "상대방이 요청을 거절하거나 응답할 수 없는 때에는 위원회는 심의를 할 수 있다.",
    "신청인이 서류를 제출하거나 보완하면 장관은 허가를 하여야 한다.",
    "권리자가 손해를 입었으며 그 이익이 명백한 경우에 법원은 손해액을 인정할 수 있다.",
    "특허권자는 악의가 아니고 과실로 해당하게 된 경우에는 일부를 포기할 수 있다.",
    "사업자가 정보를 보유하고 있는 경우에는 장관은 제출을 명할 수 있다.",
])
def test_a_clause_inside_a_condition_keeps_no_modality(sentence):
    assert first(sentence) == "declarative"


@pytest.mark.parametrize("sentence, mod", [
    ("장관은 계획을 수립하고 이를 시행하여야 한다.", "obligation"),
    ("장관은 시정을 명하거나 필요한 조치를 명할 수 있다.", "may"),
    ("위원장은 위원을 해임하거나, 필요한 경우에는 직무를 정지할 수 있다.", "may"),
    ("장관은 자료를 요청하거나 조사할 수 있으며, 필요하면 관계인을 소환할 수 있다.", "may"),
    ("장관은 서류를 심사하고, 적합하다고 인정하는 경우에는 증서를 발급하여야 한다.", "obligation"),
])
def test_a_clause_coordinated_with_the_predicate_keeps_it(sentence, mod):
    assert first(sentence) == mod


def test_nouns_of_one_predicate_join_as_the_last_one_does():
    cs = decompose("기관은 피해를 배상 또는 보상하기 위하여 보험에 가입하고, 보상하는 경우에는 절차를 준수하여야 한다.")
    assert [c["mod"] for c in cs] == ["obligation"] * 3


@pytest.mark.parametrize("sentence, mod", [
    ("장관은 통보를 받은 때에는 승인이 취소된 자에 대하여 원상복구를 명하거나 제3항에 따라 보조 또는 융자한 비용이 있는 경우에는 그 전부를 회수할 수 있다.", "may"),
    ("금액이 비용을 초과하는 경우에는 그 초과분을 사업자에게 반환하거나 사업자가 원하는 경우에는 부담금과 상계할 수 있다.", "may"),
    ("기관은 교육을 신청하는 경우에는 우선적으로 참여하게 하거나 창업지원을 신청하는 경우 우선적으로 지원하여야 한다.", "obligation"),
    ("과징금을 부과할 때 벌금을 부과받은 경우에는 과징금 부과를 취소하거나 벌금에 상당하는 금액(추징을 당한 경우를 포함한다)을 제외할 수 있다.", "may"),
    ("법원은 형을 선고하는 경우에는 판결로 형의 집행을 종료하거나 집행이 면제된 날(형을 선고받은 경우에는 확정된 날)부터 취업을 제한할 수 있다.", "declarative"),
    ("토지를 취득하였을 때에는 건축물을 취득하거나 토지를 동시에 취득하였을 때에는 사업을 시작하여야 한다.", "declarative"),
])
def test_the_first_of_two_main_clause_choices_keeps_the_modality(sentence, mod):
    assert [c["mod"] for c in decompose(sentence) if c["text"].endswith(("한다.", "게 한다."))][0] == mod


def test_a_modality_inside_the_next_piece_is_found_before_a_condition():
    cs = decompose("세무서장은 차액을 환급하거나 징수하여야 하며, 환급한 세액을 초과하여 그 차액을 징수하는 때에는 이자를 가산하여 징수하여야 한다.")
    assert cs[0]["mod"] == "obligation"


def test_the_class_of_another_predicate_is_not_shared_past_the_joined_one():
    cs = decompose("장관은 금액을 가중하거나 감경할 수 있되, 가중하는 경우에도 그 금액은 500만원을 초과할 수 없다.")
    assert cs[0]["mod"] == "may"


def test_a_clause_before_a_change_of_plan_condition_keeps_no_modality():
    assert first("장관은 계획을 수립하거나 변경하려면 위원회의 심의를 거쳐야 한다.") == "declarative"


def test_a_relative_subject_ends_the_shared_scope():
    assert first("업무를 수행하거나 수행하였던 사람은 알게 된 비밀을 누설하거나 도용하여서는 아니 된다.") == "declarative"


def test_an_embedded_question_keeps_no_modality():
    assert first("장관은 사업자가 시설을 유지하고 있는지 여부를 확인하여야 한다.") == "declarative"


@pytest.mark.parametrize("sentence, mod", [
    ("제조자는 폐기물의 발생을 억제하고 재활용을 촉진하기 위하여 평가 체계를 구축할 수 있다.", "declarative"),
    ("장관은 홍보를 지원하거나 행사를 기념하기 위하여 화폐의 발행을 요청할 수 있다.", "declarative"),
    ("기관은 현장을 확인하고, 피해를 예방하기 위하여 필요한 조치를 하여야 한다.", "obligation"),
    ("장관은 보고를 하게 하거나 자료를 제출하도록 명할 수 있다.", "may"),
])
def test_a_clause_inside_a_purpose_keeps_no_modality(sentence, mod):
    assert first(sentence) == mod


def test_the_same_verb_done_through_another_is_a_choice_not_a_purpose():
    assert first("장관은 우수기관을 우대하거나 우대하도록 관계 기관에 요청할 수 있다.") == "may"


@pytest.mark.parametrize("sentence", [
    "추징은 「부가가치세법」 제58조를 준용하고, 세무서장은 그 내역을 통보하여야 한다.",
    "위원의 임기는 2년으로 하며, 위원은 한 차례만 연임할 수 있다.",
    "위원장은 차관이 되고, 위원은 장관이 위촉하여야 한다.",
])
def test_a_provision_of_its_own_takes_no_later_modality(sentence):
    assert first(sentence) == "declarative"


def test_the_noun_report_is_not_a_connective():
    texts = [c["text"] for c in decompose("주식등의 대량보유 등의 보고 의무 위반에 대하여 조사한 결과를 제출할 수 있다.")]
    assert len(texts) == 1
    assert len(decompose("이를 승인한 것으로 보고 처리할 수 있다.")) == 2
