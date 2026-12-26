# SPDX-License-Identifier: Apache-2.0
"""An exception a row states about itself (label, column header or section title) is never passed over: settled by the
facts or the row, else the answer is conditional on it. Hand-made tables."""
import pytest

from lawlean.annex import calc_except, calc_rules
from test_annex_calc import record, table


@pytest.mark.parametrize("text, condition, applies", [
    ("마. 재검사수수료(제36조제6항에 해당하는 경우는 제외한다)", "제36조제6항에 해당하는 경우", False),
    ("소독약품(국가가 지원한 것은 제외)", "국가가 지원한 것", False),
    ("나. 타워크레인을 제외한다", "나. 타워크레인", False),
    ("2) 이탈한 경우(50퍼센트 이상 이탈한 경우만 해당한다)", "50퍼센트 이상 이탈한 경우", True),
    ("가. 시설[증축 후의 연면적이 2배 이상인 경우로 한정한다]", "증축 후의 연면적이 2배 이상인 경우", True),
    ("(영업정지의 경우에 한한다)", "영업정지의 경우", True),
    ("다. 기준에 맞지 않게 된 때. 다만, 3개월 이내에 충족시킨 경우는 제외한다.", "3개월 이내에 충족시킨 경우", False),
])
def test_the_forms_of_an_exception(text, condition, applies):
    [got] = calc_except.clauses(text)
    assert (got["condition"], got["applies"]) == (condition, applies)


@pytest.mark.parametrize("text", ["나. 변경허가. 다만, 상속인의 신고는 수수료를 면제한다.",
                                  "다. 사업. (다만, 3개월 이내에 임원을 바꾼 경우에는 그러하지 아니하다)"])
def test_another_proviso_is_kept_as_a_whole(text):
    [got] = calc_except.clauses(text)
    assert got["condition"].startswith("the case of the proviso") and got["applies"] is False


@pytest.mark.parametrize("text", ["유도선을 제외한 유도로", "지원대상 제외기간", "(㎐를 붙인 것을 제외하고는 백만분율)",
                                  "라 외의 시지역", "조직위원회가 아닌 자"])
def test_words_that_only_describe_are_no_exception(text):
    assert calc_except.clauses(text) == []


ROW = "가. 재검사(제36조제6항에 해당하는 경우는 제외한다)"


def ask(label=ROW, section=None, **facts):
    tb = table([([label], "1차", {"type": "money", "value": "100", "unit": "원"})])
    rec = record(tb)
    if section:
        rec["tables"][0]["section"] = section
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["1차"], "facts": facts}
    return calc_rules.answer(q, rec, {"segments": [], "rules": []}, True)


def test_an_open_exception_makes_the_answer_conditional():
    got = ask()
    assert got["status"] == "conditional" and got["value"] is None and got["review_candidate"]
    [case] = got["cases"]
    assert case["value"] == "100"
    assert [(a["condition"], a["holds"]) for a in case["assume"]] == [("제36조제6항에 해당하는 경우", False)]
    assert "row_conditions" not in got


def test_the_facts_settle_the_exception():
    assert ask(not_holds=["제36조제6항에 해당하는 경우"])["status"] == "value"
    got = ask(holds=["제36조제6항에 해당하는 경우"])
    assert got["status"] == "refused" and "does not cover" in got["reason"]


def test_a_section_title_counts_too():
    got = ask("가. 검사", "2. 개별기준 (영업정지의 경우만 해당한다)")
    assert got["status"] == "conditional" and got["cases"][0]["assume"][0]["holds"] is True
