# SPDX-License-Identifier: Apache-2.0
"""Locating label lines on unit text. The sentences are excerpts of the pinned statute text."""
import hashlib

from lawlean.annot import locate
from lawlean.survey.modal.run import PidRegistry

PUBLIC = ("국가와 지방자치단체는 예산의 범위에서 대통령령으로 정하는 바에 따라 공사의 업무에 필요한 경비의 일부를 보조하거나 "
          "재정자금을 융자할 수 있으며 공사의 사채(社債)를 인수할 수 있다.")
REGISTRY = "신청서에 적힌 등록의무자의 표시가 등록부와 일치하지 아니하거나 신청인이 등록명의인인 경우에 그 표시가 등록부와 일치하지 아니한 경우"
FEED = "제조업자ㆍ수입업자 또는 판매업자는 유통기한이 경과한 사료를 판매하거나 판매할 목적으로 보관ㆍ진열하여서는 아니 된다."


def span(res):
    return res.text[res.start:res.end]


def pid(uid, sentence_offset, clause=0):
    return "h" + hashlib.sha1(f"{uid}:{sentence_offset * 100 + clause}".encode()).hexdigest()[:10]


def test_rewritten_ending_is_located_on_the_original_words():
    clause = ("국가와 지방자치단체는 예산의 범위에서 대통령령으로 정하는 바에 따라 공사의 업무에 필요한 경비의 일부를 보조하거나 "
              "재정자금을 융자할 수 있다.")
    res = locate.locate_clause([PUBLIC], "L1.A1", PUBLIC, clause, "수 있다", "coordinated")
    assert (res.status, span(res)) == ("matched", "융자할 수 있으며")


def test_final_clause_takes_the_final_predicate():
    res = locate.locate_clause([PUBLIC], "L1.A1", PUBLIC, "공사의 사채(社債)를 인수할 수 있다.", "수 있다", "assertion")
    assert (res.status, span(res)) == ("matched", "인수할 수 있다")


def test_the_same_ending_twice_is_ambiguous_not_the_first():
    res = locate.locate_clause([REGISTRY], "L1.A2", REGISTRY, "등록부와 일치하지 아니한다.", "지 아니한다", "condition")
    assert res.status == "ambiguous" and len(res.candidates) == 2


def test_ambiguous_stays_ambiguous_when_the_context_differs_it_is_matched():
    res = locate.locate_clause([REGISTRY], "L1.A2", REGISTRY, "표시가 등록부와 일치하지 아니한다.", "지 아니한다", "condition")
    assert res.status == "ambiguous"
    res = locate.locate_clause([REGISTRY], "L1.A2", REGISTRY, "그 표시가 등록부와 일치하지 아니한다.", "지 아니한다", "condition")
    assert res.status == "matched" and res.start > REGISTRY.index("경우에")


def test_superseded_pid_is_not_needed_and_a_current_one_picks_between_equal_sentences():
    text = "위원회는 의견을 들어야 한다. 위원회는 의견을 들어야 한다."
    sentence = "위원회는 의견을 들어야 한다."
    other = locate.locate_clause([PUBLIC], "L1.A1", PUBLIC, "공사의 사채(社債)를 인수할 수 있다.", "수 있다", "assertion", pid="h0000000000")
    assert other.status == "matched" and other.method == "sentence_ending"
    assert locate.locate_clause([text], "L1.A3", sentence, sentence, "야 한다", "assertion", pid="h0000000000").status == "ambiguous"
    res = locate.locate_clause([text], "L1.A3", sentence, sentence, "야 한다", "assertion", pid=pid("L1.A3", text.rindex("위원회는")))
    assert res.status == "matched" and res.method == "sentence_ending+pid" and res.start > 15


def test_compound_members_get_their_own_spans():
    clause = "유통기한이 경과한 사료를 판매하거나 판매할 목적으로 {}하여서는 아니 된다."
    a = locate.locate_clause([FEED], "L1.A4", FEED, clause.format("보관"), "서는 아니 된다", "coordinated")
    b = locate.locate_clause([FEED], "L1.A4", FEED, clause.format("진열"), "서는 아니 된다", "assertion")
    assert (span(a), span(b)) == ("보관ㆍ진열하여서는 아니 된다", "진열하여서는 아니 된다")


def test_not_found_reasons():
    assert locate.locate_clause([], "L1.A1", PUBLIC, "x.", "x", "assertion").reason.startswith("unit not found")
    assert locate.locate_clause([FEED], "L1.A1", PUBLIC, "x.", "x", "assertion").reason.startswith("sentence not found")
    assert locate.locate_clause([FEED], "L1.A4", FEED, "신고하여야 한다.", "야 한다", "assertion").reason.startswith("ending not found")


def test_cannot_hit_by_offset_then_by_verb_word():
    text = "누구든지 등록을 할 수 없으며, 신청을 할 수 없다."
    first, second = text.index("할"), text.rindex("할")
    assert locate.locate_hit([text], text, "할", second).start == second
    assert locate.locate_hit([text], text, "할", first).method == "extraction_offset"
    res = locate.locate_hit([text], text, "할", None)
    assert res.status == "ambiguous" and len(res.candidates) == 2


def test_a_pid_of_a_later_hit_of_the_same_uid_and_offset_names_its_text():
    sentence = "위원회는 결과를 공개하여야 한다."
    texts = [sentence, sentence + " 다음 문장."]
    pids = PidRegistry()
    first_pid, second_pid = pids.assign("L1.A4", 0), pids.assign("L1.A4", 0)
    for wanted, got in ((0, first_pid), (1, second_pid)):
        assert locate.pid_repeat(got, "L1.A4", texts[wanted], (0, len(sentence))) == wanted
    res = locate.locate_clause(texts, "L1.A4", sentence, sentence, "야 한다", "assertion", pid=second_pid)
    assert res.status == locate.MATCHED and res.text == texts[1]
    wide = "h" + hashlib.sha1(b"L1.A4:0").hexdigest()[:20]
    assert locate.pid_offsets(wide, "L1.A4", sentence, (0, len(sentence)))
