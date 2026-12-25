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
