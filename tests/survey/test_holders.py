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


# ---- FN7b ----
def _holders(text):
    h = H.lexicon_holder(text)
    return h and set(h.terms)


def test_public_pairs_are_low_priority():
    units = [u("L1.A5.P1", "paragraph", "국가는 재난 예방 정책을 수립하고 시행하여야 한다."), u("L1.A5.P2", "paragraph", "지방자치단체는 재난 예방 정책을 수립하고 시행한다.")]
    cand, _ = H.find_candidates(units, "L1.A5", use_clauses=False)
    assert cand and all(r["low"] for r in cand)
    units = [u("L1.A5.P1", "paragraph", "국민은 가나다를 한다."), u("L1.A5.P2", "paragraph", "누구든지 가나다를 한다.")]
    assert not H.find_candidates(units, "L1.A5", use_clauses=False)[0][0]["low"]


def test_negated_modifier_is_no_holder():
    assert _holders("행정기관이 아닌 공원관리청은 신고한다.") is None
    assert _holders("피의자가 아닌 자는 신고한다.") is None
    assert _holders("행정기관은 신고한다.") == {"행정기관"}


def test_holder_inside_compound_noun():
    assert _holders("국가도서관위원회는 심의한다.") is None
    assert _holders("국가도시재생기본방침을 정한다.") is None
    assert _holders("국가도 신고한다.") == {"국가"}


def test_coordinated_holders_are_one_set():
    assert _holders("국가나 지방자치단체는 지원한다.") == {"국가", "지방자치단체"}
    assert _holders("국가 또는 지방자치단체가 지원한다.") == {"국가", "지방자치단체"}
    assert _holders("국가, 지방자치단체 및 사업자는 협력한다.") == {"국가", "지방자치단체", "사업자"}


def test_audience_and_condition_clause_are_no_holder():
    assert _holders("일반 국민이 열람할 수 있도록 공고한다.") is None
    assert _holders("국가가 비용을 부담하는 경우 장관은 승인한다.") is None
    assert _holders("형사피고인은 무죄로 추정된다.") == {"형사피고인"}
    assert _holders("다만, 형사피고인이 구할 수 없을 때에는 국가가 붙인다.") == {"형사피고인"}


def test_homonyms():
    assert _holders("검사를 받아야 하며 검사는 합격으로 본다.") is None
    assert _holders("검사는 공소를 제기한다.") == {"검사"}
    assert _holders("가스시설 사용자는 안전관리자를 둔다.") is None
    assert _holders("사용자는 근로자에게 임금을 지급한다.") == {"사용자"}


def test_nationals_of_a_foreign_state_are_foreigners():
    h = H.lexicon_holder("그 국가의 국민은 특허를 출원할 수 있다.")
    assert h.families == {"foreigner"}
    assert H.lexicon_holder("대한민국의 국민은 출원할 수 있다.").families == {"person"}


def test_adjacent_article_threshold_and_person_ranking():
    def pair(ta, tb):
        sa = H.slots_of([u("L1.A5.P1", "paragraph", ta)], "L1.A5")
        sb = H.slots_of([u("L1.A6", "article", tb)], "L1.A6")
        for s in sa + sb:
            s.holder = H.lexicon_holder(s.text)
        return H.cross_pairs(sa, sb)
    assert pair("사업자는 신청 서류를 제출한다.", "소비자는 신청 서류를 접수한다.") == []   # 2 shared terms, not rights holders
    assert pair("국민은 신청 서류를 제출한다.", "누구든지 신청 서류를 접수한다.")           # rights holders: 2 shared suffice
    assert pair("국민은 신청을 한다.", "누구든지 신청을 받는다.") == []                    # 1 shared term
    three = pair("국민은 신청 서류 보고서를 제출한다.", "누구든지 신청 서류 보고서를 접수한다.")
    assert three
    emp = pair("사업자는 신청 서류 보고서를 제출한다.", "소비자는 신청 서류 보고서를 접수한다.")
    assert not emp or emp[0]["score"] < three[0]["score"]


def test_score_person_above_employer():
    mk = lambda a, b: [u("L1.A5.P1", "paragraph", a + "은 가나다를 신고한다."), u("L1.A5.P2", "paragraph", b + "은 가나다를 신고한다.")]
    person = H.find_candidates(mk("국민", "누구든지"), "L1.A5", use_clauses=False)[0][0]["score"]
    emp = H.find_candidates(mk("사업주", "근로자"), "L1.A5", use_clauses=False)[0]
    emp_s = emp[0]["score"] if emp else 0
    assert person > emp_s
