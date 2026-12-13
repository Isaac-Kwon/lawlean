"""PA8: procedure assignment of periods, in statute phrasing."""
from __future__ import annotations

from lawlean.survey import periods

NOUNS = periods.load_nouns()


def proc(sentence: str, surface: str) -> tuple[str, str]:
    sent, off = periods.sentence_of(sentence, surface)
    return periods.find_procedure(sent, off, surface, NOUNS)


def test_noun_table_has_a_source_or_reason_for_every_row():
    assert all(r["reason"] and r["source"] for r in NOUNS)


def test_noun_after_the_period_names_the_procedure():
    assert proc("그 처분을 받은 날부터 60일 이내에 그 행정기관의 장에게 문서로 이의신청을 할 수 있다.", "60일 이내") == ("이의신청", "이의신청")
    assert proc("제1항에 따른 신청을 받은 날부터 10일 이내에 그 결과를 통지하여야 한다.", "10일 이내")[0] == "통지"


def test_longest_noun_wins_over_its_part():
    assert proc("변경 사유가 발생한 날부터 30일 이내에 변경신고를 하여야 한다.", "30일 이내") == ("변경신고", "변경신고")


def test_far_noun_is_not_taken():
    far = "그 날부터 30일 이내에 " + "가" * 40 + "신고하여야 한다."
    assert proc(far, "30일 이내")[0] == ""


def test_sentence_of_picks_the_sentence_with_the_period():
    text = "가나다를 한다. 그 날부터 7일 이내에 통지하여야 한다."
    sent, off = periods.sentence_of(text, "7일 이내")
    assert sent.startswith("그 날부터") and sent[off:off + 5] == "7일 이내"


def test_quartiles_are_ordered():
    q1, q3 = periods.quartiles([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
    assert q1 < q3
