# SPDX-License-Identifier: Apache-2.0
"""CLS: a prohibition whose verb is joined by 서는 ("방해하여서는 아니 된다") keeps its action.

The clause splitter's actor pattern took the whole "... 방해하여서는" for the sentence's actor (it ends in 는), leaving only
"아니 된다." as the clause and the action "(none)". Sentences are real corpus sentences (legalize-kr pin 2026-12-09)."""
import pytest

from lawlean.nlp.decompose import decompose
from lawlean.survey.modal import extract

CASES = [
    # (law, article, sentence, action)
    ("공무원고충처리규정", "제12조",
     "청구인은 제6항에 따라 이행 결과를 통보받은 고충심사 청구사건이 성폭력범죄, 성희롱이나 「공무원 행동강령」 제13조의3에 따른 부당한 행위 등으로 인한 "
     "신상 문제와 관련된 경우에는 그 통보받은 내용을 공개해서는 안 된다.", "공개"),
    ("119구조ㆍ구급에 관한 법률", "제13조", "누구든지 제1항에 따른 구조ㆍ구급활동을 방해하여서는 아니 된다.", "방해"),
    ("가맹사업거래의 공정화에 관한 법률", "제29조의2", "누구든지 다른 사람의 가맹거래사 등록증을 빌려서는 아니 된다.", "빌리다"),
    ("공직선거법", "제272조의2",
     "누구든지 제1항의 규정에 의한 장소의 출입을 방해하여서는 아니되며 질문ㆍ조사를 받거나 자료의 제출을 요구받은 자는 이에 응하여야 한다.", "방해"),
]


@pytest.mark.parametrize("law,art,sent,action", CASES, ids=[f"{c[0]} {c[1]}" for c in CASES])
def test_prohibition_keeps_action(law, art, sent, action):
    pro = [h for h in extract.hits_in_unit(sent) if h["modality"] == "prohibition"]
    assert pro and all(h["action"] == action for h in pro), (law, art, pro)


def test_seoneun_is_not_an_actor():
    assert [c["text"] for c in decompose("누구든지 다른 사람의 가맹거래사 등록증을 빌려서는 아니 된다.")] == ["누구든지 다른 사람의 가맹거래사 등록증을 빌려서는 아니 된다."]


def test_real_actor_still_split():
    cs = decompose("사업자는 변경 사항을 신고하여야 한다.")
    assert cs[0]["frame"].get("actor") == "사업자"
