# SPDX-License-Identifier: Apache-2.0
"""A ceiling on the base of a rate, a ceiling or reduction of named items, violations disposed of one by one, a
lookup nothing uses, and a ceiling written "notwithstanding" other items; a quote that holds only a number."""
import pytest

from lawlean.annex import calc, calc_base, calc_expr, calc_rules, calc_run
from lawlean.annex.calc import Refuse

BASE = "매각금액이 12억원을 초과하는 경우에는 12억원으로 한다."


def cap(source, value, **kw):
    return {"kind": "cap", "source": source, "params": {"value": value}, "conditions": [],
            "limit": {"kind": "fixed", "value": value}, "path": ["1."], **kw}


def rate_table():
    cell = {"r": 1, "c": 0, "rs": 1, "cs": 1, "role": "value", "literal": "매각금액 x 2.6%", "columns": ["수수료"],
            "row_key": ["대행"], "value": {"type": "product", "value": "매각금액 x 2.6%", "of": "매각금액",
                                         "factor": "0.026", "unit": None}}
    return {"id": "A", "title": "수수료", "tables": [{"cells": [cell]}]}


def ask(query, record, rules=(), text=None):
    return calc_run.safe_answer({"id": "t", "annex": "A", **query}, record, {"rules": list(rules), "segments": []},
                                True, {}, text)


def test_a_limit_on_the_base_is_applied_to_the_base():
    query = {"unit": "원", "row": ["대행"], "of": 2000000000}
    got = ask(query, rate_table(), [cap(BASE, "12억원")])
    assert got["value"] == "31200000" and any("1200000000" in d for d in got["doubts"])
    assert ask({**query, "of": 1000000000}, rate_table(), [cap(BASE, "12억원")])["value"] == "26000000"


def test_a_limit_on_what_is_not_named_as_base_or_result_refuses():
    got = ask({"unit": "원", "row": ["대행"], "of": 2000000000}, rate_table(),
              [cap("연면적가격이 12억원을 초과하는 경우에는 12억원으로 한다.", "12억원")])
    assert got["status"] == "refused" and "not shown" in got["reason"]


def test_the_subject_of_a_limit():
    assert calc_base.limit_of(cap(BASE, "12억원"))[0] == "base"
    for words in ("과징금 산정금액이 10억원을 초과하는 경우에는 10억원으로 한다.",
                  "다만, 그 금액이 10억원을 초과하는 경우에는 10억원으로 한다."):
        assert calc_base.limit_of(cap(words, "10억원")) is None
    assert calc_base.own_items("제2호라목에 대한 과태료의 금액은 1천만원을 넘지 못한다.") == ["제2호라목"]
    assert calc_base.own_items("다만, 법 제30조제1항제2호가목에 대한 과태료의 상한을 넘을 수 없다.") == []
    assert calc_base.own_items("품목에 대한 정지기간은 1년을 넘지 못한다.") == []


def test_a_quote_of_a_number_alone():
    assert all(calc_expr.bare(x) for x in ("4mm 이상", "20만원", "100분의 10", "[10년]", "15일 이내"))
    assert not any(calc_expr.bare(x) for x in ("가로 4mm 이상", "글자 2센티미터", "[10년] 1. 민사"))


def drawing(rows, doubt=()):
    cells = [{"r": n, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": "4mm 이상", "columns": ["글자 크기"],
              "row_key": [row], "value": {"type": "quantity", "value": "4", "unit": "mm"}} for n, row in enumerate(rows)]
    text = {"blocks": [{"t": "tbl", "rows": [["4mm 이상"]]}]}
    record = {"id": "A", "title": "도장", "tables": [{"cells": cells, "doubt": list(doubt)}]}

    def of(**named):
        return ask({"unit": "num", "compute": {"quote": "4mm 이상", "value": 4, **named}}, record, text=text)
    return of


def test_a_bare_number_is_refused_in_a_drawing_and_in_several_places_and_else_says_its_labels():
    got = drawing(["도장"])()
    assert got["status"] == "range" and any('the row "도장"' in d for d in got["doubts"])
    assert "drawing or a form" in drawing(["도장"], ["drawing_or_form"])()["reason"]
    assert "2 places" in drawing(["도장", "글자"])()["reason"]
    assert drawing(["도장", "글자"])(row=["글자"])["status"] == "range"


def test_a_reduction_of_named_items_says_so_where_the_row_is_not_one():
    rec = {"kind": "reduction", "path": ["1.", "다."], "source": "제2호나목 및 다목의 금액은 2분의 1의 범위에서 줄일 수 있다.",
           "items": {"only": "제2호나목 및 다목"}, "params": {"fraction": "1/2"}, "modality": "may",
           "conditions": [{"text": "제2호나목 및 다목", "of": "items"}]}
    rules = calc_rules.Rules({"rules": [rec], "segments": []}, False, {"reduce": True})
    rules.rows = [("가",)]
    assert rules.state(rec) is None and any("only" in d for d in rules.doubts)


def test_a_formula_may_hold_the_base_itself():
    given = {"given": 2000000000, "unit": "원"}
    held = ["min", given, {"quote": "12억원을 초과하는 경우에는", "value": 1200000000}]
    rules = calc_rules.Rules({"rules": [cap(BASE, "12억원")], "segments": []}, False, {})
    calc_rules._unheld_base(["mul", held, "a"], rules)
    with pytest.raises(Refuse, match="limits"):
        calc_rules._unheld_base(["mul", given, "a"], rules)


EACH = "위반행위가 둘 이상인 경우에는 각 위반행위에 따라 각각 처분한다."


def periods(kind="suspension"):
    def cell(r, months):
        value = {"type": "suspension", "action": "업무정지", "period": [{"value": months, "unit": "개월"}]} if kind == "suspension" \
            else {"type": "money", "value": months * 1000000, "unit": "원"}
        return {"r": r, "c": 0, "rs": 1, "cs": 1, "role": "value", "literal": f"업무정지 {months}개월",
                "columns": ["1차"], "row_key": [f"항목{r}"], "value": value}
    return {"id": "A", "title": "행정처분", "tables": [{"cells": [cell(1, 3), cell(2, 6)]}]}


def rule(source, **params):
    return {"kind": "sum_of_several", "source": source, "params": params, "conditions": [], "path": ["1."],
            "scope": "several violations", "modality": "must"}


def two(unit, **facts):
    return {"unit": unit, "row": ["항목1"], "column": ["1차"], "b": {"row": ["항목2"]}, "facts": facts}


def test_periods_disposed_of_one_by_one_are_not_added():
    got = ask(two("susp", combine="sum"), periods(), [rule(EACH, mode="imposed separately")])
    assert got["value"] == "a: 3개월; b: 6개월" and got["unit"] == "each" and EACH[:20] in got["doubts"][0]


def test_amounts_are_each_due_and_the_parts_are_named():
    got = ask(two("원", combine="sum"), periods("money"), [rule(EACH, how="separately")])
    assert got["value"] == "9000000" and any("a: 3000000원; b: 6000000원" in d for d in got["doubts"])


def test_another_sentence_about_several_violations_refuses_the_sum():
    other = {**rule("다만, 모두 영업정지인 경우에는 긴 처분기준에 따른다."), "kind": "heaviest"}
    got = ask(two("susp", combine="sum"), periods(), [rule(EACH, mode="imposed separately"), other])
    assert got["status"] == "refused" and "sets a case apart" in got["reason"]


def test_a_lookup_nothing_uses_refuses():
    got = ask(two("susp"), periods(), [])
    assert got["status"] == "refused" and "looks up b" in got["reason"]


def test_notwithstanding_other_items_is_no_condition():
    for words in ("나목부터 라목까지의 규정에도 불구하고", "제2호 과징금의 산정방법에도 불구하고"):
        assert calc_rules.RE_NOTWITHSTANDING.fullmatch(words)
    assert not calc_rules.RE_NOTWITHSTANDING.fullmatch("조치를 하였음에도 불구하고")


def test_the_record_says_whether_standards_are_added():
    got = ask(two("susp", combine="sum"), periods(), [rule("둘 이상이면 합산하여 처분한다.", mode="summed", how="added")])
    assert got["value"] == "9" and got["unit"] == "개월"
    scoped = rule("다른 사유가 생긴 경우에는 각각 처분한다.", how="separately")
    assert ask(two("susp", combine="sum"), periods(), [scoped])["value"] == "a: 3개월; b: 6개월"


def test_a_computation_that_adds_periods_disposed_of_one_by_one_refuses():
    query = {**two("susp"), "compute": ["add", "a", "b"]}
    got = ask(query, periods(), [rule(EACH, how="separately")])
    assert got["status"] == "refused" and "adds looked-up periods" in got["reason"]
    assert ask(query, periods(), [rule("합산한다.", how="added", mode="summed")])["value"] == "9"


def test_a_window_counted_from_the_end_of_the_earlier_measure():
    window = {"kind": "repeat_window", "source": "이전의 기간이 끝난 날부터 5년 이내에 적발된 경우에 적용한다.", "conditions": [],
              "params": {"years": "5", "counted_from": "end_of_previous_measure"}, "path": ["1."],
              "unparsed": calc_rules.UNREAD_FROM_END}

    def count(**prior):
        rules = calc_rules.Rules({"rules": [window], "segments": []}, False, {})
        return calc_rules._window({"count": "unknown", "priors": [{"ordinal": 1, **prior}]}, rules)
    assert count(years_since_end=6) == 1 and count(years_since_end=4) == 2
    with pytest.raises(Refuse, match="years_since_end"):
        count(years_ago=6)


def test_a_label_is_no_number_and_a_named_cell_has_to_hold_the_quote():
    assert not calc_expr.bare("B4 이하 250원")
    assert "show no cell" in drawing(["도장"])(row=["기타"])["reason"]


def test_a_limit_on_how_much_reductions_take():
    limit = {"kind": "cap", "source": "감경의 범위는 2분의 1을 넘을 수 없다.", "params": {"value": "1/2"},
             "conditions": [], "path": ["1.", "마."], "limit": {"kind": "reduction_at_most", "value": "1/2"}}
    rules = calc_rules.Rules({"rules": [limit], "segments": []}, False, {"reduce": True})
    rules.unreduced = (1000, 1000)
    assert calc_rules._reduced_no_further((500, 1000), limit, limit["limit"], rules) == (500, 1000)
    assert calc_rules._reduced_no_further((300, 1000), limit, limit["limit"], rules) == (500, 1000)
    rules.applied_records = [{"kind": "reduction", "path": ["1.", "바."]}]
    with pytest.raises(Refuse, match="another item"):
        calc_rules._reduced_no_further((300, 1000), limit, limit["limit"], rules)


def test_a_cell_of_unpaired_lines_answers_with_none_of_them():
    record = periods()
    record["tables"][0]["cells"][0]["unpaired_lines"] = 2
    got = ask({"unit": "susp", "row": ["항목1"], "column": ["1차"]}, record)
    assert got["status"] == "refused" and "not paired" in got["reason"]


def words_table(doubt, header):
    cells = [{"r": 1, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": "별지 제1호서식", "columns": ["제출서식"],
              "row_key": ["12"]}]
    return {"id": "A", "title": "서식", "tables": [{"cells": cells, "doubt": doubt, "header": [header]}]}


def test_a_cell_of_words_under_unproven_keys_is_given_with_the_doubt_but_not_from_strips():
    query = {"unit": "action", "row": ["12"], "column": ["제출서식"]}
    got = ask(query, words_table(["keys_unproven"], ["번호", "근거", "근거", "제출서식"]))
    assert got["value"] == "별지 제1호서식" and "keys_unproven" in got["doubts"]
    assert ask(query, words_table(["keys_unproven"], ["번호", "제출서식", "번호", "제출서식"]))["status"] == "refused"
    assert ask(query, words_table(["header_mismatch"], ["번호", "제출서식"]))["status"] == "refused"


def test_a_name_given_to_a_merged_cell_that_covers_no_position_is_found():
    cell = {"r": 1, "c": 1, "rs": 1, "cs": 3, "role": "value", "literal": "0.87", "columns": ["50만 미만"],
            "columns_covered": [[]], "row_key": ["계수"], "value": {"type": "number", "value": "0.87", "unit": None}}
    record = {"id": "A", "title": "계수", "tables": [{"cells": [cell]}]}
    assert ask({"unit": "num", "row": ["계수"], "column": ["50만 미만"]}, record)["value"] == "87/100"


def test_a_list_under_unproven_keys_is_no_value():
    record = words_table(["keys_unproven"], ["번호", "제출서식"])
    record["tables"][0]["cells"][0]["literal"] = "1) 축산학 개론 2) 축산법"
    got = ask({"unit": "action", "row": ["12"], "column": ["제출서식"]}, record)    # shown, never as a value
    assert got["status"] == "passage" and got["value"] is None and any("keys_unproven" in d for d in got["doubts"])
