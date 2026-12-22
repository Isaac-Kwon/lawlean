# SPDX-License-Identifier: Apache-2.0
"""FN7: holder-mismatch candidates on invented sentences."""
from __future__ import annotations

from lawlean.survey import holders as H


def u(uid, kind, text):
    return {"uid": uid, "kind": kind, "text": text}


def test_lexicon_holder_forms():
    h = H.lexicon_holder("모든 국민은 가나다를 가진다.")
    assert h.terms == {"국민"} and h.families == {"person"}
    assert H.lexicon_holder("누구든지 라마바를 할 수 없다.").terms == {"누구든지"}
    h = H.lexicon_holder("형사피의자 또는 형사피고인으로서 구금되었던 자가 청구할 수 있다.")
    assert h.terms == {"형사피의자", "형사피고인"}
    h = H.lexicon_holder("국민의 모든 자유와 권리는 제한할 수 있다.")
    assert h.terms == {"국민"} and h.via == "possessive"


def test_term_inside_longer_word_is_no_holder():
    assert H.lexicon_holder("단시간근로자는 보호된다.") is None
    assert H.lexicon_holder("법률에 따른 국민 부담은 같다.") is None      # no particle after the term


def test_parenthesis_is_ignored():
    h = H.lexicon_holder("사업자(국민을 포함한다)가 신고하여야 한다.")
    assert h.terms == {"사업자"}


def test_closeness_and_relation():
    a, b = H.lexicon_holder("국민은 한다."), H.lexicon_holder("누구든지 한다.")
    assert H.closeness(a, b) == 1.0 and H.relation(a, b) == "differs"
    c, d = H.lexicon_holder("형사피고인은 한다."), H.lexicon_holder("형사피의자 또는 형사피고인은 한다.")
    assert H.relation(c, d) == "narrower"
    e = H.lexicon_holder("근로자는 한다.")
    assert H.closeness(e, H.lexicon_holder("사용자는 한다.")) == 0.3
    assert H.closeness(a, a) == 0


def test_neighbouring_paragraphs_with_different_holder_are_flagged():
    units = [u("L1.A5", "article", ""),
             u("L1.A5.P1", "paragraph", "모든 국민은 고문을 받지 아니한다."),
             u("L1.A5.P2", "paragraph", "누구든지 고문을 받지 아니한다.")]
    cand, _ = H.find_candidates(units, "L1.A5", use_clauses=False)
    assert len(cand) == 1
    r = cand[0]
    assert (r["holder_a"], r["holder_b"], r["scope"]) == ("모든 국민", "누구든지", "same_article")
    assert r["score"] >= 0.5


def test_same_holder_is_not_flagged():
    units = [u("L1.A5.P1", "paragraph", "국민은 가나다를 한다."), u("L1.A5.P2", "paragraph", "모든 국민은 라마바를 한다.")]
    cand, _ = H.find_candidates(units, "L1.A5", use_clauses=False)
    assert cand == []


def test_sentences_of_one_paragraph_are_compared():
    units = [u("L1.A5.P1", "paragraph", "모든 국민은 신체의 자유를 가진다. 누구든지 법률에 의하지 아니하고는 체포되지 아니한다.")]
    cand, _ = H.find_candidates(units, "L1.A5", use_clauses=False)
    assert len(cand) == 1 and cand[0]["scope"] == "same_unit"


def test_narrower_proviso_holder():
    units = [u("L1.A5.P1", "paragraph", "누구든지 체포를 당한 때에는 변호인의 조력을 받을 권리를 가진다. 다만, 형사피고인이 변호인을 구할 수 없을 때에는 국가가 붙인다.")]
    cand, _ = H.find_candidates(units, "L1.A5", use_clauses=False)
    assert cand and cand[0]["holder_b"] == "형사피고인"


def test_items_of_different_paragraphs_are_not_neighbours():
    units = [u("L1.A5.P1", "paragraph", "다음 각 호와 같다."), u("L1.A5.P1.I1", "item", "근로자는 신고한다."),
             u("L1.A5.P2", "paragraph", "다음 각 호와 같다."), u("L1.A5.P2.I1", "item", "사용자는 신고한다.")]
    cand, _ = H.find_candidates(units, "L1.A5", use_clauses=False)
    assert cand == []


def test_adjacent_articles_need_shared_terms():
    a, _ = H.find_candidates([u("L1.A5.P1", "paragraph", "형사피고인은 유죄의 판결이 확정될 때까지는 무죄로 추정된다.")], "L1.A5", use_clauses=False)
    sa = H.slots_of([u("L1.A5.P1", "paragraph", "형사피고인은 유죄의 판결이 확정될 때까지는 무죄로 추정된다.")], "L1.A5")
    sb = H.slots_of([u("L1.A6", "article", "형사피의자 또는 형사피고인은 무죄 판결을 받은 때 보상을 청구할 수 있다.")], "L1.A6")
    sc = H.slots_of([u("L1.A7", "article", "형사피의자 또는 형사피고인은 날씨가 맑다.")], "L1.A7")
    for s in sa + sb + sc:
        s.holder = H.lexicon_holder(s.text)
    assert H.cross_pairs(sa, sb) and H.cross_pairs(sa, sb)[0]["relation"] == "narrower"
    assert H.cross_pairs(sa, sc) == []
