# SPDX-License-Identifier: Apache-2.0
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
    far = "그 날부터 30일 이내에 " + "가" * 70 + "신고하여야 한다."
    assert proc(far, "30일 이내")[0] == ""


def test_sentence_of_picks_the_sentence_with_the_period():
    text = "가나다를 한다. 그 날부터 7일 이내에 통지하여야 한다."
    sent, off = periods.sentence_of(text, "7일 이내")
    assert sent.startswith("그 날부터") and sent[off:off + 5] == "7일 이내"


def test_quartiles_are_ordered():
    q1, q3 = periods.quartiles([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
    assert q1 < q3


def test_period_does_not_take_a_noun_of_another_clause():
    s = "허가를 받은 날부터 30일 이내에 서류를 갖추어 두고, 변경신고를 하여야 한다."
    # the noun after the comma clause boundary belongs to the next clause
    sent = "그 날부터 30일 이내에 사업을 시작하며 변경신고를 하여야 한다."
    assert proc(sent, "30일 이내")[0] == ""
    assert proc("그 날부터 30일 이내에 변경신고를 하며 통지하여야 한다.", "30일 이내")[0] == "변경신고"


def test_noun_before_the_period_in_an_earlier_clause_is_not_used():
    sent = "이의신청을 하고 그 결과를 받은 날부터 10일 이내에 사업을 재개하여야 한다."
    assert proc(sent, "10일 이내")[0] == ""


def test_clause_span_bounds():
    sent = "가나다를 하며 라마바를 한 날부터 30일 이내에 사아자를 한다."
    a, b = periods.clause_span(sent, sent.find("30일"))
    assert sent[a:b].startswith("라마바") and "가나다" not in sent[a:b]


def test_outlier_fence_marks_values_beyond_the_log_iqr():
    days = [20.0, 25.0, 30.0, 35.0, 40.0] * 5
    lo, hi = periods.fence(days)
    assert lo < 30.0 < hi
    row = {"role": "deadline", "unit": "day", "days": 365.0}
    assert periods.mark(row, (lo, hi)) == (1, "long")
    assert periods.mark({**row, "days": 3.0}, (lo, hi)) == (1, "short")
    assert periods.mark({**row, "days": 30.0}, (lo, hi)) == (0, "")


def test_year_periods_and_bounds_are_never_outliers():
    b = (10.0, 40.0)
    assert periods.mark({"role": "deadline", "unit": "year", "days": 730.0}, b) == (0, "")
    assert periods.mark({"role": "bound", "unit": "day", "days": 400.0}, b) == (0, "")
    assert periods.mark({"role": "deadline", "unit": "day", "days": 400.0}, None) == (0, "")


def test_noun_naming_the_trigger_event_is_not_the_procedure():
    # wrong samples of the first judgement: the period belongs to 개발계획 수립 / 이행결과 통보, not to the 신고 that starts it
    assert proc("온천발견신고를 수리한 날부터 6개월 이내에 개발계획을 수립하여야 한다.", "6개월 이내")[0] == ""
    assert proc("이행을 완료한 날부터 90일 이내에 그 이행결과를 장관에게 통보하여야 한다.", "90일 이내")[0] == "통지"


def test_noun_nearest_the_predicate_wins_after_the_period():
    assert proc("9개월 이내에 시ㆍ도지사에게 수출의 이행 여부를 신고하여야 한다.", "9개월 이내")[0] == "신고"


def test_every_noun_row_names_a_corpus_example_article():
    for r in NOUNS:
        assert "example: L" in r["source"], r["noun"]


def role(sentence: str, surface: str) -> str:
    sent, off = periods.sentence_of(sentence, surface)
    return periods.classify_role(sent, off, surface)


def test_deadline_construction_is_a_deadline():
    assert role("그 처분을 받은 날부터 60일 이내에 이의신청을 할 수 있다.", "60일 이내") == "deadline"
    assert role("제출일부터 3개월 이내에 등기하여야 한다.", "3개월 이내") == "deadline"


def test_wrong_items_of_the_independent_judge_are_not_deadlines():
    assert role("신고한 기간이 6개월 이내인 경우에는 면제한다.", "6개월 이내") == "duration"            # duration condition
    assert role("최근 6개월 이내에 촬영한 증명사진 1장을 제출하여야 한다.", "6개월 이내") == "descriptor"   # photo age
    assert role("법정신고기한이 지난 후 3개월 초과 6개월 이내에 기한 후 신고를 한 경우: 가산세액의 100분의 20", "6개월 이내") == "descriptor"   # table band
    assert role("공개기간은 6개월 이내로 한다.", "6개월 이내") == "duration"                              # validity or disclosure duration
    assert role("업무정지를 6개월 이내의 기간을 정하여 명할 수 있다.", "6개월 이내") == "bound"


def test_article_title_is_not_a_fallback_for_the_procedure():
    # the period of another act in an article titled 신고 must not become a 신고 period
    assert proc("통보일부터 6개월 이내에 소명하여야 한다.", "6개월 이내")[0] == ""


def test_age_of_a_document_is_not_a_deadline():
    assert role("제출일 기준 6개월 이내에 발급된 것이어야 하며, 외국인인 경우에는 이에 준하는 증명서를 말한다", "6개월 이내") == "descriptor"
    assert role("발급 신청일 전 3개월 이내에 찍은 사진을 제출할 수 있다.", "3개월 이내") == "descriptor"
