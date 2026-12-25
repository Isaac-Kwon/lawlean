# SPDX-License-Identifier: Apache-2.0
"""NM3: the one modality table and its callers, on invented sentences."""
import hashlib
import json

import pytest

from lawlean.nlp import modality
from lawlean.nlp.actions import lemma
from lawlean.nlp.decompose import decompose


@pytest.mark.parametrize("clause,cls", [
    ("요금으로 간주한다.", "deeming"),
    ("설치된 것으로 간주함.", "deeming"),
    ("대금은 지급하지 않는다.", "negation"),
    ("그러하지 않다.", "negation"),
    ("자료를 제출하여야 합니다.", "obligation"),
    ("수수료를 내야 함.", "obligation"),
    ("죄가 없는 것으로 추정된다.", "presumption"),
    ('"갑"은 "을"로 본다.', "deeming"),
    ("담보로 제공할 수 없으다.", "cannot"),
    ("갈음할 수 있습니다.", "may"),
    ("물건을 향해 발사해서는 안 됨.", "prohibition"),
    ("사업을 할 수 없다.", "cannot"),
])
def test_closing_ending(clause, cls):
    assert lemma(clause) is None or lemma(clause)[2] == cls
    assert modality.strip_tail(clause.rstrip("."))[0] == cls


def test_unresolved_stem_keeps_the_old_verb():
    assert lemma("제2항에 따른 심의를 거치지 않다.") == ("않다", "않다", "negation")


def test_verb_survives_the_cut():
    assert lemma("대금은 지급하지 않는다.") == ("지급", "지급하다", "negation")
    assert lemma("요금으로 간주한다.") == ("간주", "간주하다", "deeming")
    assert lemma("자료를 제출하여야 합니다.") == ("제출", "제출하다", "obligation")
    assert lemma("그 사실을 통지하지 않을 수 있다.") == ("통지", "통지하다", "may+not")


@pytest.mark.parametrize("clause,cls", [
    ("간주임대료를 계산한다", "declarative"),
    ("협의 간주에 관한 사항", "declarative"),
    ("동의한 것으로 간주하는 경우", "deeming"),
    ("거짓으로 보고한 자", "declarative"),
    ("서면으로 보고한 경우", "declarative"),
    ("동의한 것으로 보고, 제1항을 적용한다", "deeming"),
    ("그 밖의 행위로 보고 같은 법을 적용한다", "deeming"),
    ("거짓으로 보고 또는 자료를 제출한 자", "declarative"),
    ('"갑"으로 보고, 제1항을 적용한다', "deeming"),
    ("할 수 없는 경우", "cannot"),
])
def test_ending_within_the_clause(clause, cls):
    assert modality.modality(clause) == cls


@pytest.mark.parametrize("sentence", [
    "그 금액을 감액하거나 지급하지 아니할 수 있다.",
    "익명으로 기부하거나 기부자를 알 수 없는 경우에는 영수증을 발급하지 않을 수 있다.",
    "장관은 서류전형으로 하며, 필요한 경우에는 체력검사를 실시하지 않을 수 있다.",
    "신고인은 직무를 수행하며 품위를 해치는 행위를 하지 아니하여야 한다.",
    "위원은 회의에 출석하거나 안건을 검토한 경우에는 수당을 지급하지 않는다.",
])
def test_a_negated_ending_is_not_shared_backwards(sentence):
    first = decompose(sentence)[0]
    assert first["mod"] == "declarative" and "mod" not in first["shared"]


@pytest.mark.parametrize("sentence,cls", [
    ("장관은 임용절차를 거치지 않고 기간을 연장할 수 있다.", "may"),
    ("사업자는 동의를 받지 않고 다른 목적으로 사용해서는 아니 된다.", "prohibition"),
    ("위원회는 특정 분야에 편중되지 않고 채널을 구성해야 한다.", "obligation"),
    ("장관은 절차를 거치지 않거나 기간을 연장할 수 있다.", "may"),
])
def test_a_rewritten_connective_takes_the_shared_class(sentence, cls):
    assert decompose(sentence)[0]["mod"] == cls


def test_final_negation_survives_noun_expansion():
    cs = decompose("장구를 지급ㆍ착용하게 하는 등으로 조치를 한 경우에는 그렇지 않다.")
    assert [c["mod"] for c in cs] == ["negation"] * len(cs)


def test_own_negation_stays():
    assert decompose("그 경우에는 그렇지 않다.")[-1]["mod"] == "negation"
    assert decompose("장관은 수당을 지급하지 않으며 여비를 지급할 수 있다.")[0]["mod"] == "negation"


@pytest.mark.parametrize("clause", ["이를 흠이 있는 문서로 보고", "제6호에 따른 과세문서로 보고", "기준연도의 결산상각방법으로 보고"])
def test_deeming_after_document_and_method(clause):
    assert modality.modality(clause) == "deeming"


def test_label_ending_is_not_a_ban_at_the_end():
    assert modality.strip_tail("범죄인정 죄가안됨")[0] == "declarative"


def test_every_tail_class_is_listed():
    assert {r.cls for r in modality.RULES if r.tail} == set(modality.CLASSES)


def test_score_against_a_small_store(tmp_path):
    pytest.importorskip("kiwipiepy")
    from lawlean.nlp import modality_score as S
    texts = {"L1.A1": ["사업자는 신고하여야 한다."], "L1.A2": ["위원회는 결정을 취소할 수 없다."], "L1.A3": ["대금은 지급하지 않는다."]}

    def rec(uid, codebook, labels, function="rule", sha=None, source="hs5", copied=None):
        t = texts[uid][0]
        return {"uid": uid, "start": 0, "end": len(t) - 1, "text_sha256": sha or hashlib.sha256(t.encode()).hexdigest(),
                "codebook": codebook, "labels": labels, "facets": {"reading": None, "function": function}, "tier": "silver",
                "lineage": {"source": source, "copied_from": copied}}

    ok = {"sense": "other", "script_error": ["none"]}
    recs = [rec("L1.A1", "hs5-obligation", ok),
            rec("L1.A3", "hs5-may", {"sense": "not_this_modality", "script_error": ["wrong_modality"]}),
            rec("L1.A3", "hs5-obligation", ok),                                   # detected negation: a recall miss
            rec("L1.A1", "hs5-obligation", {"sense": "other", "script_error": ["wrong_modality"]}),
            rec("L1.A1", "hs5-obligation", ok, function="condition"),
            rec("L1.A1", "hs5-obligation", ok, sha="0" * 64),
            rec("L1.A1", "hs5-obligation", {"sense": "unclear", "script_error": ["none"]}),
            rec("L1.A2", "hs2-cannot", {"label": "no_power"}, source="hs2"),
            rec("L1.A2", "hs2-cannot", {"label": "no_power"}, source="hs2", copied="p1")]
    (tmp_path / "records.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    res = S.score(S.records(tmp_path), texts)
    assert res["scored"] == 4
    assert res["not_scorable"] == {"own": {"function_not_rule": 1, "reading_labels:hs2-cannot": 1, "text_not_found": 1,
                                           "unclear_label": 1},
                                   "copied": {"reading_labels:hs2-cannot": 1}}
    got = {(r["measure"], r["name"]): (r["agree"], r["n"]) for r in res["rows"]}
    assert got == {("precision", "obligation"): (1, 2), ("precision", "negation"): (0, 1), ("recall", "obligation"): (1, 2)}
