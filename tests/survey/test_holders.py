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


# ---- FN7c ----
def test_foreign_nationals_by_state_word():
    for t in ("당사국의 국민은 신청할 수 있다.", "우방국 국민은 신청할 수 있다.", "외국 국민은 신청할 수 있다.", "그 국가의 국민은 출원할 수 있다."):
        assert H.lexicon_holder(t).families == {"foreigner"}, t
    assert H.lexicon_holder("대한민국 국민은 신청할 수 있다.").families == {"person"}
    h = H.lexicon_holder("대한민국 국민이나 우방국 국민은 상을 받는다.")
    assert h is None or "외국 국민" in h.terms or h.terms == {"국민"}
    h = H.lexicon_holder("국민이나 우방국 국민도 신청한다.")
    assert "외국 국민" in h.terms or h.terms == {"국민"}


def test_subordinate_subject_with_main_topic_is_skipped():
    assert _holders("법무부장관은 외국인이 신청하면 허가한다.") is None
    assert _holders("외국인이 신청하면 허가한다.") is None            # conditional clause with more clauses to follow
    assert _holders("외국인이 입국한다.") == {"외국인"}
    assert _holders("법무부장관은 외국인에게는 허가한다.") is None


def test_audience_purpose_phrase():
    assert _holders("누구든지 열람할 수 있도록 게시한다.") is None
    assert _holders("국민이 이용할 수 있도록 공개하여야 한다.") is None
    assert _holders("누구든지 열람할 수 있다.") == {"누구든지"}


def test_definition_and_purpose_articles_are_downweighted():
    mk = lambda ttl: [u("L1.A5", "article", ""), u("L1.A5.P1", "paragraph", "국민은 신청 서류를 제출한다."),
                      u("L1.A5.P2", "paragraph", "누구든지 신청 서류를 접수한다.")]
    plain = H.find_candidates(mk(""), "L1.A5", use_clauses=False, title="신청")[0][0]["score"]
    defn = H.find_candidates(mk(""), "L1.A5", use_clauses=False, title="정의")[0][0]["score"]
    assert defn < plain


def test_items_need_own_predicate():
    units = [u("L1.A5.P1", "paragraph", "다음 각 호와 같다."), u("L1.A5.P1.I1", "item", "사용자가 부담하는 보험료"),
             u("L1.A5.P1.I2", "item", "사업주가 부담하는 보험료")]
    assert H.find_candidates(units, "L1.A5", use_clauses=False)[0] == []


def test_item_proviso_without_body_holder_is_dropped():
    units = [u("L1.A5.P1.I2", "item", "신고 수수료. 다만, 외국인이 국민에게 신고하는 경우에는 면제한다.")]
    _, slots = H.find_candidates(units, "L1.A5", use_clauses=False)
    assert all(s.holder is None for s in slots)


def test_low_priority_reasons():
    # also-same extension
    a = H.slots_of([u("L1.A5.P1", "paragraph", "국민은 신청 서류를 제출한다.")], "L1.A5")[0]
    b = H.slots_of([u("L1.A5.P2", "paragraph", "누구든지 신청 서류를 접수하는 경우에도 또한 같다.")], "L1.A5")[0]
    a.holder, b.holder = H.lexicon_holder(a.text), H.lexicon_holder(b.text)
    assert H.low_reason(a, b, "differs") == "also_same"
    # proviso whose holder is a member of the main clause list
    units = [u("L1.A5.P1", "paragraph", "근로자 및 사업주는 신청 서류를 제출한다. 다만, 사업주는 신청 서류를 면제한다.")]
    cand, slots = H.find_candidates(units, "L1.A5", use_clauses=False)
    assert cand and cand[0]["low_reason"] == "proviso_member"
    # later paragraph citing the earlier one and unioning its holders
    units = [u("L1.A5.P1", "paragraph", "누구든지 신고하여야 한다."), u("L1.A5.P2", "paragraph", "제1항에 따른 신고를 한 누구든지 또는 국민은 신고하여야 한다.")]
    x = H.slots_of(units, "L1.A5")
    for s in x:
        s.holder = H.lexicon_holder(s.text)
    if x[1].holder:
        assert H.low_reason(x[0], x[1], "narrower") in ("union_of_cited", "")
    # effort vs ban
    a = H.slots_of([u("L1.A5.P1", "paragraph", "모든 국민은 환경보전에 협력하여야 한다.")], "L1.A5")[0]
    b = H.slots_of([u("L1.A5.P2", "paragraph", "누구든지 환경을 오염시켜서는 아니 된다.")], "L1.A5")[0]
    a.holder, b.holder = H.lexicon_holder(a.text), H.lexicon_holder(b.text)
    assert H.low_reason(a, b, "differs") == "effort_vs_ban"
    assert H.low_reason(b, a, "differs") == "effort_vs_ban"


def test_universal_terms():
    assert _holders("어떤 기관이나 개인도 침해하여서는 아니 된다.") == {"누구든지"}
    assert _holders("누구도 침해하여서는 아니 된다.") == {"누구든지"}


def test_consecutive_articles():
    assert H.consecutive("L1.A5", "L1.A6")
    assert H.consecutive("L1.A5", "L1.A5_2") and H.consecutive("L1.A5_2", "L1.A5_3") and H.consecutive("L1.A5_3", "L1.A6")
    assert not H.consecutive("L1.A6", "L1.A8") and not H.consecutive("L1.A198", "L1.A200")
    assert not H.consecutive("L1.A5", "L1.A5_3")


def test_foreign_nationals_are_close_to_foreigners():
    a = H.lexicon_holder("외국인은 입국할 수 있다.")
    b = H.lexicon_holder("지정한 국가의 국민은 입국할 수 있다.")
    assert a.terms != b.terms and H.closeness(a, b) == 0.6


def test_definition_items_are_skipped():
    units = [u("L1.A2", "article", ""), u("L1.A2.I1", "item", "\"가\"란 근로자가 일하는 곳을 말한다."), u("L1.A2.I2", "item", "\"나\"란 사용자가 일하는 곳을 말한다.")]
    assert H.find_candidates(units, "L1.A2", use_clauses=False, title="정의")[0] == []


def test_joint_penalty_individual_is_no_holder():
    assert _holders("법인 또는 개인이 상당한 주의와 감독을 게을리하지 아니한 경우에는 그러하지 아니하다.") is None


def test_threshold_is_not_moved_by_the_purpose_weight():
    units = [u("L1.A1", "article", ""), u("L1.A1.P1", "paragraph", "이 법은 국민이나 외국인으로서 공로가 뚜렷한 사람에 대한 서훈을 목적으로 한다.")]
    sa = H.slots_of([units[1]], "L1.A1", "목적")
    sb = H.slots_of([u("L1.A2", "article", "훈장은 국민이나 우방국 국민으로서 공적이 뚜렷한 사람에게 수여한다.")], "L1.A2", "상훈의 원칙")
    for x in sa + sb:
        x.holder = H.lexicon_holder(x.text)
    got = H.cross_pairs(sa, sb)
    assert got and got[0]["score"] < H.THRESHOLD + 0.3      # kept although the weight lowers it


def test_ranking_tags_keep_the_row_with_a_lower_score():
    mk = lambda a, b: H.find_candidates([u("L1.A5.P1", "paragraph", a), u("L1.A5.P2", "paragraph", b)], "L1.A5", use_clauses=False)[0]
    plain = mk("사용자는 신청 서류를 제출하여야 한다.", "사업주는 신청 서류를 접수하여야 한다.")
    assert plain and plain[0]["tag"] == ""                   # two different single terms for one role: full weight
    sub = mk("사업주 및 근로자는 신청 서류를 제출하여야 한다.", "사업주는 신청 서류를 접수하여야 한다.")
    assert sub and sub[0]["tag"] == "list_subset"
    ban = mk("외국인은 신청 서류를 제출하여야 한다.", "누구든지 신청 서류를 위조하여서는 아니 된다.")
    assert ban and ban[0]["tag"] == "must_vs_ban"
    split = mk("국민은 신청 서류를 제출한다.", "누구든지 재외국민을 제외하고 신청 서류를 접수한다.")
    assert split and split[0]["tag"] == "class_split"


def test_condition_clause_subject_that_owes_the_main_duty_stays():
    assert _holders("재외국민이 증서를 작성한 경우에는 3개월 이내에 등본을 제출하여야 한다.") == {"재외국민"}
    assert _holders("외국인이 이동하려는 경우 운수업자의 의무에 관하여 법을 준용할 수 있다.") is None
