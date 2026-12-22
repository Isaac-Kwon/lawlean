# SPDX-License-Identifier: Apache-2.0
"""PRH: a prohibition "...해서는 안 된다" / "...하여서도 아니 된다" keeps no connective (-해서/-여서) in its action.

Sentences are quoted from the pinned legalize-kr corpus (law and article given per case)."""
import pytest

from lawlean.nlp.actions import lemma
from lawlean.survey.modal import extract


def prohibitions(text: str) -> list[dict]:
    return [h for h in extract.hits_in_unit(text) if h["modality"] == "prohibition"]


# (law, article, sentence, expected action key, expected verb lemma)
REAL = [
    ("10ㆍ29이태원참사피해자권리보장과진상규명및재발방지를위한특별법 시행령", "제10조",
     "조사위원회는 10ㆍ29이태원참사의 진상규명에 필요한 정보를 제공하거나 증거 또는 자료를 제출한 사람의 신상을 공개해서는 안 된다.",
     "공개", "공개하다"),
    ("4ㆍ16세월호참사 진상규명 및 안전사회 건설 등을 위한 특별법 시행령", "제9조",
     "위원회는 4ㆍ16세월호참사의 진상을 규명하는 데 필요한 정보를 제공하거나 증거 또는 자료를 제출한 자의 신상을 공개해서는 아니 된다.",
     "공개", "공개하다"),
    ("간호법", "제11조", "면허 또는 자격의 대여를 알선하여서도 아니 된다.", "알선", "알선하다"),
    ("관광진흥법", "제13조", "다른 사람에게 빌려주거나 빌려서는 아니 되며, 이를 알선해서도 아니 된다.", "알선", "알선하다"),
    ("공공기관의 갈등 예방과 해결에 관한 규정", "제23조",
     "중앙행정기관의 장과 관계공무원은 협의회 과정에서 알게 된 비밀을 타인에게 누설하거나 직무상 목적 외에 이를 사용하여서는 안 된다.",
     "사용", "사용하다"),
    ("개인금융채권의 관리 및 개인금융채무자의 보호에 관한 법률 시행령", "제19조",
     "채권추심회사는 보호감시인이었던 사람에 대하여 해당 직무수행과 관련한 사유로 인사상의 부당한 불이익을 주어서는 안 된다.",
     "주다", "주다"),
    ("공소청 인권보호사무규칙", "제5조",
     "검사는 피의자등 사건관계인의 가입 정당, 소속 기업, 사회단체, 그 밖의 정치적ㆍ경제적ㆍ사회적 지위 등에 의해 영향을 받아서는 안 된다.",
     "영향받다", "영향 받다"),
    ("독점규제 및 공정거래에 관한 법률 시행령", "제45조",
     "공정거래위원회는 제1항에도 불구하고 다음 각 호의 어느 하나에 해당하는 공동행위에 대해서는 법 제40조제2항에 따른 인가를 해서는 안된다.",
     "인가", "인가 하다"),
]


@pytest.mark.parametrize("law,art,sent,action,lem", REAL, ids=[f"{r[0][:12]}{r[1]}" for r in REAL])
def test_real_prohibitions_have_no_connective(law, art, sent, action, lem):
    hs = prohibitions(sent)
    assert hs, (law, art)
    h = hs[-1]
    assert h["action"] == action and h["attached"] == lem, (law, art, h["action"], h["attached"])
    assert not h["action"].endswith(("서", "서는", "서도")) and not h["attached"].endswith(("서", "서는", "서도"))


def test_tail_forms():
    cases = {
        "출입해서는 안 된다": ("출입", "출입하다"),
        "출입하여서는 안 된다": ("출입", "출입하다"),
        "출입해서는 아니 된다": ("출입", "출입하다"),
        "출입하여서는 아니 된다": ("출입", "출입하다"),
        "출입하여서는 아니된다": ("출입", "출입하다"),
        "출입해서는 안된다": ("출입", "출입하다"),
        "출입해서도 아니 된다": ("출입", "출입하다"),
        "출입하여서도 안 된다": ("출입", "출입하다"),
        "먹어서는 안 된다": ("먹다", "먹다"),       # non-하다 verb, -어서
        "타인에게 빌려주어서는 아니 된다": ("빌려주다", "빌려주다"),
        "이를 가져가서는 안 된다": ("가져가다", "가져가다"),   # vowel stem, 서 cut with the tail
        "물건을 버려서는 아니 된다": ("버리다", "버리다"),
        "변경하지 아니하여서는 아니 된다": ("변경", "변경하다"),       # negated
        "현장실습을 시켜서는 아니 된다": ("시키다", "시키다"),
        "불이익을 입혀서는 아니 된다": ("입히다", "입히다"),
        "이를 넘겨서는 아니 된다": ("넘기다", "넘기다"),
        "사용해서 아니 된다": ("사용", "사용하다"),           # corpus typo: the particle 는 is missing
    }
    for text, (act, lem) in cases.items():
        r = lemma(text)
        assert r is not None and (r[0], r[1]) == (act, lem), (text, r)
        assert r[2].startswith("prohibition")


def test_negated_with_ahn_form_through_classify():
    full, action, lem, _ = extract.classify("공개하지 않아서는 안 된다")
    assert (full, action, lem) == ("prohibition+not", "공개", "공개하다")


def test_connective_word_is_no_subject():
    h = prohibitions("조사위원회는 정보를 제공한 사람의 신상을 공개해서는 안 된다.")[-1]
    assert h["subject"] != "공개해서는" and not h["subject"].endswith("서는")


def test_other_modalities_unchanged():
    assert lemma("신고하여야 한다") == ("신고", "신고하다", "obligation")
    assert lemma("허가를 받아야 한다")[2] == "obligation"
    assert lemma("신고할 수 있다") == ("신고", "신고하다", "may")
    assert lemma("신고하지 아니한다")[2] == "negation"
    assert lemma("신고할 수 없다")[2] == "cannot"


@pytest.mark.parametrize("clause", ["다른 곳에서는 안 된다", "이 조에서도 안 된다", "그로서는 아니 된다",
                                    "어디서는 안 된다", "현장에서도 아니 된다"])
def test_postposition_seo_is_not_a_tail(clause):
    assert lemma(clause) is None


def test_one_syllable_stems():
    assert lemma("물건을 사서는 안 된다") == ("사다", "사다", "prohibition")
    assert lemma("누구에게도 줘서는 안 된다") == ("주다", "주다", "prohibition")
