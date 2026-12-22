# SPDX-License-Identifier: Apache-2.0
"""PA6: normalization, shingles, seeded MinHash, clustering and the 양벌규정 patterns."""
from __future__ import annotations

import numpy as np

from lawlean.survey import boilerplate as bp

A = "위원회의 회의는 재적위원 과반수의 출석으로 개의하고, 출석위원 과반수의 찬성으로 의결한다."
B = "운영위원회의 회의는 재적위원 과반수의 출석으로 개의하고, 출석위원 과반수의 찬성으로 의결한다."
Z = "이 법은 국민의 건강한 생활환경을 보전하고 쾌적한 환경을 조성함을 목적으로 한다 그리고 기타 사항을 정한다."


def sig(t, seed=1):
    a, b = bp.hashes(seed)
    return bp.signature(bp.shingles(bp.normalize(t)), a, b)


def test_normalize_scrubs_citations_and_digits():
    assert bp.normalize("제5조제1항에 따라 10일 이내에") == "§에 따라 0일 이내에"


def test_signature_is_deterministic_and_seeded():
    assert (sig(A, 1) == sig(A, 1)).all()
    assert not (sig(A, 1) == sig(A, 2)).all()


def test_similar_texts_score_higher_than_unrelated():
    assert bp.similarity(sig(A), sig(B)) > bp.similarity(sig(A), sig(Z))
    assert bp.similarity(sig(A), sig(A)) == 1.0


def test_cluster_forms_joins_near_duplicates_only():
    sigs = np.stack([sig(A), sig(B), sig(Z)])
    uf, joined, _ = bp.cluster_forms(sigs)
    assert uf.find(0) == uf.find(1) != uf.find(2)


def test_yangbeol_with_and_without_exemption():
    with_ex = "그 행위자를 벌하는 외에 그 법인에도 벌금형을 과한다. 다만, 상당한 주의와 감독을 게을리하지 아니한 경우에는 그러하지 아니하다."
    without = "행위자를 벌하는 외에 그 법인에 대하여도 같은 조의 벌금형을 과한다."
    assert bp.RE_YB.search(with_ex) and bp.RE_EXEMPT.search(with_ex)
    assert bp.RE_YB.search(without) and not bp.RE_EXEMPT.search(without)
    assert bp.exemption_form(with_ex) == "상당한"
    assert bp.exemption_form("적절한 주의와 감독을 다한") == "적절한"
    assert bp.exemption_form(without) == ""


def test_union_find_keeps_smallest_root():
    uf = bp.UnionFind(4)
    uf.union(3, 1)
    uf.union(1, 2)
    assert uf.find(3) == 1 and uf.find(2) == 1 and uf.find(0) == 0


def test_body_and_office_names_are_placeholders():
    assert bp.normalize("국토교통부장관은 위원회의 회의를 연다") == bp.normalize("해양수산부장관은 위원회의 회의를 연다")
    assert "<기관>" in bp.normalize("운영위원회의 회의")


def test_slots_learned_from_the_cluster_hide_fill_ins_only():
    major = "도서관에 관하여 다른 법률에 특별한 규정이 있으면 그에 따른다".split()
    fills = ["규제", "단체", "협회", "학교"]
    others = [(f + "에 관하여 다른 법률에 특별한 규정이 있으면 그에 따른다").split() for f in fills]
    slots = bp.slot_spans(major, others)
    assert slots == {(0, 1)}
    assert bp.real_diff(major, others[0], slots) == []
    changed = "도서관에 관하여 다른 법률에 특별한 규정이 있어도 그에 따른다".split()
    assert bp.real_diff(major, changed, slots) == ["있으면 -> 있어도"]


def test_citation_ranges_and_punctuation_normalise_to_one_form():
    a = bp.normalize("「민법」 제5조부터 제8조까지의 규정에 따라 대리인, 사용인 및 종업원이 신고한다")
    b = bp.normalize("제5조ㆍ제8조의 규정에 따라 대리인ㆍ사용인 및 종업원이 신고한다")
    c = bp.normalize("제5조 내지 제8조의 규정에 따라 대리인 사용인 및 종업원이 신고한다")
    assert a == b == c


def test_spacing_only_difference_is_not_a_deviation():
    major = "평균잔액 은 별도로 정한다".split()
    form = "평균 잔액 은 별도로 정한다".split()
    assert bp.real_diff(major, form, set()) == []
    assert bp.real_diff(major, "평균잔액 은 달리 정한다".split(), set()) == ["별도로 -> 달리"]


def test_org_names_need_a_word_boundary():
    assert "<기관>" not in bp.normalize("공사기간은 정한다")
    assert "<기관>" not in bp.normalize("군수품을 공급한다")
    assert "<기관>" in bp.normalize("국토교통부장관은 정한다")
    assert "<기관>" in bp.normalize("한국도로공사가 정한다")


def test_numbers_are_kept_for_diff_and_flagged_numeric_only():
    a = bp.normalize("그 날부터 5년 이내에 신고하여야 한다", numbers=False).split(" ")
    b = bp.normalize("그 날부터 2년 이내에 신고하여야 한다", numbers=False).split(" ")
    assert bp.real_diff(a, b, set()) == ["5년 -> 2년"]
    z = lambda t: [bp.RE_DIGIT.sub("0", x) for x in t]
    assert bp.real_diff(z(a), z(b), set()) == []
    assert bp.normalize("5년") == bp.normalize("2년")


def test_organ_names_short_and_long_forms_are_one_slot():
    # judge items: 식품의약품안전평가원장, 이사장 vs 사장, <기관>의 vs <기관>이나, 군수등에게
    a = bp.normalize("식품의약품안전평가원장은 공단의 이사장에게 알려야 한다")
    b = bp.normalize("원장은 국민건강보험공단의 사장에게 알려야 한다")
    assert a == b
    assert bp.normalize("군수등에게 통보한다") == bp.normalize("시장에게 통보한다")


def test_particle_only_difference_is_benign():
    major = "공무원 중에서 지명한다".split()
    assert bp.real_diff(major, "공무원의 중에서 지명한다".split(), set()) == []
    assert bp.real_diff(major, "공무원 중에서 지명한다.".split(), set()) == []
    assert bp.real_diff(major, "군인 중에서 지명한다".split(), set()) == ["공무원 -> 군인"]
    assert bp.bare("자가") == "자가"          # too short to strip


def test_titles_of_office_and_organ_lists_are_one_slot():
    # judge items: 회장 vs 위원장, lists of ministers / office-holders
    assert bp.normalize("회장은 회의를 소집한다") == bp.normalize("위원장은 회의를 소집한다")
    one = bp.normalize("기획재정부장관은 보고하여야 한다")
    many = bp.normalize("기획재정부장관, 법무부장관 및 행정안전부장관은 보고하여야 한다")
    assert one == many
    assert bp.normalize("위원장과 부위원장은 보고한다") == bp.normalize("위원장은 보고한다")


def test_change_kind_separates_organ_and_target_group_changes():
    assert bp.change_kind(["조합 -> 협회"]) == "organ_only"
    assert bp.change_kind(["<기관>의 -> 은행"]) == "organ_only"
    assert bp.change_kind(["근로자는 -> 사용자는"]) == "target_group_only"
    assert bp.change_kind(["근로자는 -> 사용자는", "조합 -> 협회"]) == "real"
    assert bp.change_kind(["신고하여야 -> 허가를 받아야"]) == "real"
    assert bp.change_kind([]) == "real"
