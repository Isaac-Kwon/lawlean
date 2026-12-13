# SPDX-License-Identifier: Apache-2.0
import pytest

from lawlean.route import corpus, rules

LAW = """---
법령ID: '000001'
---
# 예시법

##### 제1조 (목적)

이 법은 예시를 목적으로 한다.

##### 제2조

삭제 <2016.2.3>

##### 제3조 이 조는 제목 없이 같은 줄에 본문이 있다.

##### 제4조 (준용)

예시위원회의 위원에 대하여는 「민법」 제12조를 준용한다.

## 부칙

부칙 <제1호,2020.1.1>

제1조(시행일) 이 법은 공포한 날부터 시행한다.
제2조(다른 법률의 개정) ① 가나법 일부를 다음과 같이 개정한다.
제3조 중 "갑"을 "을"로 한다.
②부터 <5>까지 생략

부      칙 (2021.1.1. 규칙 제2호) 이 규칙은 공포한 날부터 시행한다.
"""


def test_units_and_routes():
    did, units = corpus.units("legalize-kr", LAW)
    assert did == "L000001"
    got = {u["uid"]: rules.route(u["article"], u["section"], u["heading_rest"]) for u in units}
    assert got["L000001.A1"] is None
    assert got["L000001.A2"] == ("deleted", "marker")
    assert got["L000001.A3"] is None                 # text on the heading line: not empty
    assert got["L000001.A4"] == ("mutatis_forward", "single")
    assert got["L000001#B0.제1조"] is None
    assert got["L000001#B0.제2조"] == ("amendment_only", "substitution")
    assert got["L000001#B1.본문"] is None            # spaced-out heading with the text on the same line


@pytest.mark.parametrize("text", ["삭제", "삭제 <2016.2.3>", "<삭제 2010. 1. 1.>", "삭제(2015.1.1.)", "< 삭 제 >"])
def test_deletion_marks(text):
    assert rules.is_deletion_text(text)


@pytest.mark.parametrize("text", ["삭제한다.", "삭제 요청을 받은 자는 지체 없이 조치한다.", ""])
def test_not_deletion_marks(text):
    assert not rules.is_deletion_text(text)


@pytest.mark.parametrize("text,detail", [
    ('① 가법 일부를 다음과 같이 개정한다.\n제1조 중 "「나법」"을 "「다법」"으로 하고, 같은 조 제2항을 삭제한다.\n② 생략', "substitution"),
    ('①부터 <55>까지 생략\n<56> 가법 일부를 다음과 같이 개정한다.\n제2조를 삭제한다.\n<57>부터 <90>까지 생략', "substitution"),
    ('가법 일부를 다음과 같이 개정한다.\n제5조제2호를 다음과 같이 한다.\n2. 「개인정보 보호법」', "rewrite"),
])
def test_amendment_only(text, detail):
    assert rules.amendment_only(text) == detail


@pytest.mark.parametrize("text", [
    "이 법은 공포한 날부터 시행한다.",
    '가법 일부를 다음과 같이 개정한다.\n제1조 중 "갑"을 "을"로 한다.\n이 법 시행 당시 종전의 처분은 유효하다.',
    '② 이 법 시행 당시 다른 법령에서 "갑"을 인용한 경우에는 "을"을 인용한 것으로 본다.',
    '가법 일부를 다음과 같이 개정한다.\n제1조를 다음과 같이 한다.\n제1조(목적) 새 조문\n② 이 법 시행 당시 위원은 연임한 것으로 본다.',
    "①부터 ⑤까지 생략",
])
def test_not_amendment_only(text):
    assert rules.amendment_only(text) is None


@pytest.mark.parametrize("sentence", [
    "위원의 제척에 관하여는 「민사소송법」 제41조를 준용한다.",
    "제1항의 경우에는 제5조부터 제7조까지의 규정을 준용한다.",
])
def test_plain_mutatis(sentence):
    assert rules.plain_mutatis(sentence)


@pytest.mark.parametrize("sentence", [
    "제5조를 준용한다.".replace("제5조", "그 예"),
    "이 경우 제5조를 준용한다.",
    "제5조(제2항은 제외한다)를 준용하되, 제3항을 제외한다.",
    '제5조를 준용한다. 이 경우 "갑"은 "을"로 본다.',
    "위원장은 위원회를 대표하고, 회의에 관하여는 제5조를 준용한다.",
    "제5조를 준용하지 아니한다.",
    "제5조를 준용할 수 있다.",
])
def test_not_plain_mutatis(sentence):
    assert not rules.plain_mutatis(sentence)


def test_mutatis_with_items_or_other_sentences_goes_to_the_model():
    art = {"text": "제5조를 준용한다. 위원은 비밀을 지켜야 한다.", "children": []}
    assert rules.mutatis_forward(art) is None
    art = {"text": "제5조를 준용한다.", "children": [{"kind": "item", "text": "위원", "children": []}]}
    assert rules.mutatis_forward(art) is None
