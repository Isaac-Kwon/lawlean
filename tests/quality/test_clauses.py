# SPDX-License-Identifier: Apache-2.0
import pytest

pytest.importorskip("kiwipiepy")

from lawlean.nlp.clauses import analyze  # noqa: E402

PIPA = ("개인정보처리자는 정보주체의 동의를 받거나 법률에 특별한 규정이 있는 경우에는 개인정보를 수집할 수 있으며 "
        "그 수집 목적의 범위에서 이용할 수 있다.")
NOISE = "장관은 설치계획을 결정하여 고시하고 그 도면을 누구든지 열람할 수 있게 하여야 한다."


def roles(clause, role):
    return [c["text"] for c in clause["candidates"] if c["role"] == role]


def test_splits_coordinated_and_condition_clauses():
    assert [(c["kind"], c["conj"]) for c in analyze(PIPA)] == [
        ("connective", "or"), ("condition", "if"), ("connective", "and"), ("main", "last")]


def test_offsets_point_into_the_unit_text():
    text = NOISE + " 이를 변경한 경우에도 또한 같다."
    for c in analyze(text):
        assert text[c["start"]:c["end"]] == c["text"]
        for x in c["candidates"]:
            assert text[x["start"]:x["end"]].strip() == x["text"]


def test_subject_object_target_candidates():
    first = analyze(PIPA)[0]
    assert roles(first, "subject") == ["개인정보처리자"]
    assert roles(first, "object") == ["정보주체의 동의"]
    c = analyze("국가는 시ㆍ도지사에게 자료를 제출하여야 한다.")[0]
    assert roles(c, "target") == ["시ㆍ도지사"] and roles(c, "object") == ["자료"]


def test_dative_with_topic_marker_is_a_target_not_a_subject():
    c = analyze("위원에게는 수당을 지급할 수 있다.")[0]
    assert roles(c, "target") == ["위원"] and not roles(c, "subject")


def test_modality_comes_from_the_ending_and_is_shared_with_coordinated_clauses():
    cls = analyze(NOISE)
    assert [c["modality"] for c in cls] == ["obligation"] * 3
    assert [c["mod_shared"] for c in cls] == [True, True, False]


def test_prohibition_and_permission():
    c = analyze("국가는 시책을 마련하여야 하며, 장관에게 제출하여서는 아니 된다.")
    assert [x["modality"] for x in c] == ["obligation", "prohibition"]
    assert analyze("장관은 지정을 취소할 수 있다.")[0]["modality"] == "may"


def test_adnominal_coordination_is_not_split():
    cls = analyze("개인정보를 수집하거나 이용하는 자는 필요한 조치를 하여야 한다.")
    assert len(cls) == 1


def test_progressive_and_nouns_ending_in_go_are_not_split():
    assert len(analyze("사업자는 자료를 보관하고 있어야 한다.")) == 1
    assert len(analyze("사업자는 신고를 하여야 한다.")) == 1


def test_predicate_of_light_verb_keeps_the_noun():
    p = analyze("장관은 계획을 고시할 수 있다.")[0]["predicate"]
    assert (p["lemma"], p["noun"]) == ("고시하다", "고시")


def test_parentheses_are_not_split_and_give_no_candidates():
    cls = analyze('다만, 법인(국가가 출자하고 감독하는 법인을 말한다)은 그러하지 아니하다.')
    assert len(cls) == 1 and cls[0]["proviso"]
    assert roles(cls[0], "object") == [] and len(roles(cls[0], "subject")) == 1


def test_seq_split_after_hu():
    cls = analyze("위원장은 위원에게 통지한 후 회의를 소집하여야 한다.")
    assert [c["conj"] for c in cls] == ["seq", "last"]
    assert roles(cls[1], "object") == ["회의"]
