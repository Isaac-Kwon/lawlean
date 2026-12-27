# SPDX-License-Identifier: Apache-2.0
"""Cells that hold more than one thing (round 10), each form with a near miss. Small synthetic cells and tables."""
import pytest

from lawlean.annex import cells, tables, values


def typed(s):
    return values.parse_expression(s) or cells.parse(s)


@pytest.mark.parametrize("cell,kind,n", [
    ("시정명령,업무정지명령 6개월 또는 지원중단 3년", "alternatives", 3),
    ("사업 정지 또는 제한 20일", "alternatives", 2),
    ("시정명령 또는 업무정지 명령 3개월", "alternatives", 2),
    ("직무정지 6개월, 면직 또는 해임 요구", "alternatives", 3),
    ("영업정지 1개월과 해당 제품 폐기", "combined", 2),
    ("영업정지 1개월, 영업장 폐쇄", "several", 2),
])
def test_several_sanctions_keep_how_they_relate(cell, kind, n):
    got = typed(cell)
    assert got["type"] == kind
    assert len(got.get("options") or got.get("measures")) == n


@pytest.mark.parametrize("cell", ["경고 영업정지 10일", "취소 또는 정지", "지정취소 지정취소", "해당 제품 폐기"])
def test_cells_that_stay_words(cell):
    assert typed(cell) is None


def test_a_span_of_grades_is_not_a_choice_of_the_two_ends():
    assert typed("강등∼정직") == {"type": "sanction_span", "value": "강등∼정직", "from": "강등", "to": "정직"}
    assert typed("강등∼강등") is None


def test_values_by_named_group_and_by_listed_case():
    got = typed("국내: 영업소 폐쇄 국제: 등록취소")
    assert [c["case"] for c in got["cases"]] == ["국내", "국제"]
    assert typed("국제: 영업정지 3월")["cases"][0]["case"] == "국제"       # one group only: not a plain suspension
    assert typed("국내: 영업소 폐쇄 국제: 따로 정한다") is None
    assert typed("과태료: 100만원") is None                              # names the value, not a case
    got = typed("1) 처음 위반한 경우: 1.4 2) 2회 이상 위반한 경우: 그 위반직전의 부과계수에 1.4를 곱한 값")
    assert got["cases"][1]["result"] == {"type": "times_previous", "factor": "1.4"}
    assert typed("1) 처음 위반한 경우: 1.4 2) 2회 이상 위반한 경우: 장관이 정한다") is None


def test_a_charge_for_every_further_step_and_a_period_by_reference():
    got = typed("3만원 (신고기간 만료일부터 30일을 초과하는 경우 3일 초과 시마다 1만원을 가산한다)")
    assert (got["base"], got["per"], got["every"]["value"], got["over"]["value"]) == ("30000", "10000", "3", "30")
    got = typed("인정정지(「국가기술자격법」 제16조에 따른 자격정지 기간으로 한정한다)")
    assert got["type"] == "suspension_by_reference" and "period" not in got
    assert typed("인정정지(다만, 경고로 갈음하는 기간까지)") is None


def test_a_bare_cancel_takes_only_a_named_object():
    assert cells.object_of_cancel([], "허가 취소 및 정지 기준")["value"] == "허가취소"
    assert cells.object_of_cancel(["처분기준", "원양어업허가"], "행정처분 기준")["value"] == "허가취소"
    assert cells.object_of_cancel(["1차"], "행정처분 기준") is None
    assert cells.object_of_cancel([], "허가취소 및 등록취소의 기준") is None


def test_wrapped_words_of_a_narrow_cell_are_put_together_and_the_row_split():
    assert tables._rejoined(["영업", "정지", "1개월", "경고"]) == ["영업 정지 1개월", "경고"]
    assert tables._rejoined(["영업", "장소", "경고"]) == ["영업", "장소", "경고"]


def test_one_quantity_beside_a_numbered_list_speaks_of_every_item():
    def block(unit):
        return {"rows": [["1) 입도 2) 산도", unit, "14,800 10,800"]], "anchor": [[True] * 3],
                "paras": {"0,0": ["1) 입도", "2) 산도"], "0,2": ["14,800", "10,800"]}}
    assert len(tables.unstack(block("1점"))[0]["rows"]) == 2
    assert len(tables.unstack(block("5만원"))[0]["rows"]) == 1


def _table(head, rows):
    cell = lambda r, c, s: {"r": r, "c": c, "role": "value", "columns": head[c], "value": values.parse(s), "literal": s}
    return {"cells": [cell(r, c, s) for r, row in enumerate(rows) for c, s in enumerate(row) if s]}


def test_bracket_columns_say_what_they_belong_to():
    money = ["과징금"]
    got = cells.bracket_columns(_table([["저장량"], ["취급량"], money],
                                       [["50배 이하", "30배 이하", "3만원"], ["50배 초과", "30배 초과", "10만원"]]))
    assert got["relation"] == "per_case" and [x["value_columns"] for x in got["columns"]] == [[2], [2]]
    got = cells.bracket_columns(_table([["매출"], ["매출"], money],
                                       [["5억원 초과", "10억원 이하", "3만원"], ["10억원 초과", "15억원 이하", "5만원"]]))
    assert got["relation"] == "both_ends"
    # ranges that are what the row gives, beside a column that names no amount: not said
    got = cells.bracket_columns(_table([["길이"], ["폭"], ["반지름"]],
                                       [["5m 이하", "3m 이하", "10m"], ["5m 초과", "3m 초과", "20m"]]))
    assert got["relation"] == "unknown" and all("value_columns" not in x for x in got["columns"])


def test_a_scale_carried_on_by_a_note():
    note = "부당비율이 5% 이상인 경우에는 초과 1%마다 업무정지기간을 3일씩 가산하되, 소수점 이하의 부당비율은 올림한다."
    got = cells.beyond_table([note])
    assert (got[0]["from"], got[0]["every"], got[0]["add"], got[0]["round_up"]) == ("5", "1", "3", True)
    assert cells.beyond_table(["부당비율이 5% 이상인 경우에는 가중한다."]) == []


# ---- round 11 ----------------------------------------------------------------------------------------------------
def _grid(*rows, paras=None):
    out = {"t": "tbl", "rows": [list(r) for r in rows], "anchor": [[True] * len(rows[0]) for _ in rows]}
    if paras:
        out["paras"] = paras
    return out


def _cells(*blocks):
    return [c for t in tables.type_annex(list(blocks))["tables"] for c in t["cells"]]


def _by_literal(found, literal):
    return next(c for c in found if c["literal"] == literal)


@pytest.mark.parametrize("cell,kind", [("선정취소", "선정취소"), ("운항증명 취소", "운항증명취소"),
                                       ("해당 분야 인정취소", "해당분야인정취소"), ("위탁 취소", "위탁취소")])
def test_what_is_cancelled_besides_a_permit(cell, kind):
    assert values.parse(cell) == {"type": "action", "value": kind}


@pytest.mark.parametrize("cell", ["계약 해지", "인정 신청 제한", "취소할 수 있다"])
def test_words_that_are_no_cancellation(cell):
    assert values.parse(cell) is None


def test_the_amount_for_another_case_named_in_the_cell():
    got = cells.proviso("1,000 다만, 법인이 아닌 자의 경우에는 500만원으로 한다.", "만원", "금액")
    assert [(c["case"], c["result"]["value"]) for c in got["cases"]] == [("그 밖의 경우", "10000000"), ("법인이 아닌 자", "5000000")]
    assert cells.proviso("1,000 다만, 법인이 아닌 자의 경우에는 500만원으로 한다.", None, "금액") is None
    assert cells.proviso("10억원. 다만, 지정을 신청한 경우에는 별표의 금액으로 한다.", "원", "금액") is None
    assert cells.proviso("5천원. 다만, 다시 발급하는 경우는 무료로 한다.", "원", "수수료") is None


def test_the_amount_left_of_its_brackets_takes_the_unit_of_the_caption():
    head = ["1일 과징금의 금액", "전년도 총생산금액"]
    rows = [["1.5", "2,000 미만"], ["5.3", "2,000 이상 5,000 미만"], ["9", "5,000 이상"]]
    found = _cells({"t": "p", "text": "(단위: 만원)"}, _grid(head, *rows))
    assert _by_literal(found, "5.3")["role"] == "value" and _by_literal(found, "2,000 미만")["role"] == "key"
    # a column that is not ranges only: the usual reading stays
    found = _cells({"t": "p", "text": "(단위: 만원)"}, _grid(head, *rows, ["12", "그 밖의 경우"]))
    assert _by_literal(found, "5.3")["role"] == "key"


def test_bracket_ends_written_on_two_lines_are_one_header():
    block = _grid(["초과율", "20% 미만", "20% 이상", "40% 이상"], ["", "", "40% 미만", "60% 미만"], ["부과계수", "1.0", "1.5", "2.0"])
    found = _cells(block)
    assert _by_literal(found, "40% 미만")["role"] == "header"
    assert _by_literal(found, "1.5")["columns"] == ["20% 이상", "40% 미만"]
    # an upper end that does not lie above the lower end of its column is a row of its own
    block = _grid(["초과율", "20% 미만", "50% 이상", "70% 이상"], ["", "", "40% 미만", "60% 미만"], ["부과계수", "1.0", "1.5", "2.0"])
    assert _by_literal(_cells(block), "40% 미만")["role"] == "value"


def test_a_period_in_brackets_takes_the_sanction_of_the_parent_item():
    head = ["위반내용", "처분기준"]
    found = _cells(_grid(head, ["다. 다음 사고가 발생한 경우", "사업일부정지"], ["1) 40명 이상", "(180일)"],
                         ["2) 20명 이상", "(90일)"], ["라. 부정한 방법으로 받은 경우", "면허취소"]))
    assert _by_literal(found, "(90일)")["value"] == {"type": "suspension", "action": "사업일부정지",
                                                   "period": [{"value": "90", "unit": "일"}], "action_from": "parent item"}
    found = _cells(_grid(head, ["다. 다음 사고", "사업일부정지"], ["라. 다른 경우", "(180일)"], ["마. 또 다른 경우", "면허취소"]))
    assert _by_literal(found, "(180일)")["value"] is None


def test_values_of_a_row_whose_items_stayed_in_one_cell_are_not_typed():
    part = {"key_columns": [0], "cells": [{"r": 1, "c": 0, "part": 0, "role": "key", "literal": "1. 갑 2. 을", "value": None}]
            + [{"r": 1, "c": 1, "part": k, "role": "value", "literal": s, "value": values.parse(s)}
               for k, s in enumerate(["업무정지 3개월", "업무정지 6개월"])]}
    tables._untype_unpaired(part, 1, [0])
    assert [(c["value"], c.get("doubt")) for c in part["cells"][1:]] == [(None, "lines_left_joined")] * 2


def test_a_numbered_table_title_that_ends_the_heading_cell():
    assert tables.RE_TABLE_TITLE.match("1. 사업 수탁수수료의 요율 기준표")
    assert not tables.RE_TABLE_TITLE.match("1. 다음 각 호의 기준표.")


# ---- round 12 ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("cell,action", [("해당 품목 제조ㆍ수입업무정지 3개월", "해당품목제조ㆍ수입업무정지"),
                                         ("전 제조(수입) 업무정지 1개월", "전제조(수입)업무정지"),
                                         ("해당 명칭의 비료 영업정지 2개월", "해당명칭의비료영업정지"),
                                         ("시험ㆍ검사업무정지 7일", "시험ㆍ검사업무정지"), ("3개월 정지", "정지")])
def test_a_suspension_that_says_what_stops(cell, action):
    got = typed(cell)
    assert (got["type"], got["action"]) == ("suspension", action)


@pytest.mark.parametrize("cell", ["해당 품목 가격 인상 정지 3개월", "3개월 이내 정지", "업무 개선 요청", "영업허가 또는 등록"])
def test_words_beside_a_period_that_are_no_suspension_of_a_business(cell):
    assert typed(cell) is None


def test_named_orders_and_goods_dealt_with_beside_a_sanction():
    assert typed("환경기술인 선임명령") == {"type": "action", "value": "환경기술인선임명령"}
    assert typed("영업허가·등록 취소") == {"type": "action", "value": "영업허가·등록취소"}
    got = typed("영업정지 2개월, 해당 제품 회수·양도금지")
    assert got["type"] == "combined" and got["measures"][1]["value"] == "해당제품회수·양도금지"
    assert typed("영업정지 7일과 해당 음식물 폐기")["type"] == "combined"
    assert typed("영업허가 취소 또는 영업소 폐쇄와 해당 제품 폐기")["type"] == "several"


def test_an_amount_with_a_limit_on_the_sum():
    got = cells.sum_capped("120 다만, 과태료 금액의 합산액은 1,000만원을 초과할 수 없다.", "만원", "과태료 금액")
    assert (got["type"], got["each"]["value"], got["total_cap"]["value"]) == ("sum_capped", "1200000", "10000000")
    assert cells.sum_capped("120 다만, 합산액은 1,000만원을 초과할 수 있다.", "만원", "금액") is None


def test_a_title_in_one_cell_above_the_header_row():
    block = _grid(["가. 생산업", "", ""], ["위반사항", "1차 위반", "2차 위반"], ["1) 거짓 등록", "경고", "등록취소"])
    part = tables.type_annex([block])["tables"][0]
    assert part["section"] == "가. 생산업" and part["header"][0] == ["위반사항", "1차 위반", "2차 위반"]


def _halves(first_of_right):
    lines = [["10 이하", "10 초과 20 이하", "20 초과 30 이하"], ["1,000", "2,000", "3,000"],
             [first_of_right, "40 초과"], ["4,000", "5,000"]]
    return _grid(["매출액", "기준금액 (원/일)", "매출액", "기준금액 (원/일)"], [" ".join(x) for x in lines],
                 paras={f"1,{j}": x for j, x in enumerate(lines)})


def test_two_halves_of_one_scale_with_different_numbers_of_lines():
    found = _cells(_halves("30 초과 40 이하"))
    money = _by_literal(found, "4,000")
    assert (money["c"], money["row_key"], money["value"]["type"]) == (3, ["30 초과 40 이하"], "money")
    assert _by_literal(found, "3,000")["row_key"] == ["20 초과 30 이하"]
    # a right half that does not begin where the left one ends proves nothing
    assert not any(c["literal"] == "4,000" for c in _cells(_halves("35 초과 40 이하")))


def test_an_item_and_its_count_of_violations_are_two_labels():
    assert tables._split_counts(["마. 명령을 위반한 경우 1) 1차 위반행위를 한 경우"]) == ["마. 명령을 위반한 경우", "1) 1차 위반행위를 한 경우"]
    two = "경우 가) 1차 위반한 경우 나) 2차 위반한 경우"
    assert tables._split_counts([two]) == [two]


@pytest.mark.parametrize("literal,unit", [("9㎑ 초과 535㎑ 이하", "㎑"), ("0.58MW 초과", "MW"), ("1.0t/h 미만", "t/h"),
                                          ("2.11g/㎞ 이하", "g/㎞"), ("3천제곱미터 이하", "제곱미터")])
def test_brackets_in_units_of_measure(literal, unit):
    got = values.parse_measured(literal, label=True)
    assert (got["type"], got["unit"]) == ("range", unit)


def test_a_label_that_states_its_bracket_in_a_sentence():
    got = values.sentence_range("아. 사고로 인한 제3자의 재산 피해가 50억원 이상 100억원 미만인 경우")
    assert (got["lower"]["value"], got["upper"]["value"], got["upper"]["closed"]) == ("5000000000", "10000000000", False)
    assert values.sentence_range("4) 가입하지 않은 기간이 60일을 초과하는 경우")["lower"]["closed"] is False
    for words in ("신고를 하지 않거나 지연기간이 3개월 이상인 경우",       # a second branch
                  "3일 이하의 입원이 필요한 경우",                       # does not end with the bracket
                  "2대 중 사망자가 10명 이상인 경우",                    # another figure
                  "지연기간이 3개월 이상인 경우는 제외"):
        assert values.sentence_range(words) is None


def test_lower_ends_two_lines_fewer_than_upper_ends():
    lines = [["0.5㎥ 이상", "1㎥ 이상"], ["0.5㎥ 미만", "1㎥ 미만", "5㎥ 미만", "5㎥ 이상"], ["100", "200", "300", "400"]]
    found = _cells(_grid(["용량", "용량", "수수료(원)"], [" ".join(x) for x in lines],
                         paras={f"1,{j}": x for j, x in enumerate(lines)}))
    rows = [[c["literal"] for c in found if c["role"] != "header" and c.get("part") == k] for k in range(4)]
    assert rows == [["-", "0.5㎥ 미만", "100"], ["0.5㎥ 이상", "1㎥ 미만", "200"], ["1㎥ 이상", "5㎥ 미만", "300"],
                    ["-", "5㎥ 이상", "400"]]
    # lower ends that meet no upper end are left where they are
    multi = {0: ["0.7㎥ 이상", "2㎥ 이상"], 1: lines[1], 2: lines[2]}
    assert tables._staggered(multi) == multi


def test_column_headers_that_cut_one_scale_say_where_each_begins():
    found = _cells(_grid(["인원", "1개월 이하", "2개월 이하", "2개월 초과"], ["1명", "15%", "30%", "50%"]))
    second = _by_literal(found, "2개월 이하")["value"]
    assert second["lower"] == {"value": "1", "closed": False, "word": "implied"}
    open_top = _cells(_grid(["인원", "1개월 이하", "2개월 이하", "3개월 이하"], ["1명", "15%", "30%", "50%"]))
    assert _by_literal(open_top, "2개월 이하")["value"]["lower"] is None


def test_a_period_granted_in_steps_up_to_a_total():
    got = values.parse("6개월 미만의 기간을 단위로 하여 총 1년 이내")
    assert (got["type"], got["unit"], got["upper"]["value"], got["in_steps"]["value"]) == ("range", "년", "1", "6")


def test_sub_items_in_one_cell_take_the_values_in_order():
    lines = ["4. 사고를 낸 경우", "가. 고의", "나. 과실", "1) 사망자 2명 이상", "2) 중상자 6명 이상"]
    got = tables._label_parts(lines, 3)
    assert got == ["4. 사고를 낸 경우 가. 고의", "4. 사고를 낸 경우 나. 과실 1) 사망자 2명 이상",
                   "4. 사고를 낸 경우 나. 과실 2) 중상자 6명 이상"]
    assert tables._label_parts(lines, 4) is None


def test_a_parent_is_read_without_the_sister_of_its_child():
    joined = ["20. 준수사항을 위반한 경우", "가. 판매한 경우"]
    block = _grid(["위반행위", "1차"], [" ".join(joined), "업무정지 3일"], ["나. 저장만 한 경우", "시정명령"],
                  paras={"1,0": joined})
    cell = _by_literal(_cells(block), "시정명령")
    assert cell["row_key"] == ["20. 준수사항을 위반한 경우", "나. 저장만 한 경우"]


def test_both_ends_of_brackets_in_one_unit_per_group_of_rows():
    def cell(r, c, value):
        return {"role": "value", "r": r, "c": c, "columns": ["용량"] if c < 2 else ["수수료"], "value": value}

    def end(unit, side):
        return {"type": "range", "of_kind": "quantity", "unit": unit, "lower": None, "upper": None,
                side: {"value": "1", "closed": True}}
    found = [cell(r, c, v) for r, unit in enumerate(("t/h", "MW"))
             for c, v in enumerate((end(unit, "lower"), end(unit, "upper"), {"type": "money", "value": "1"}))]
    assert cells.bracket_columns({"cells": found})["relation"] == "both_ends"


def test_brackets_in_a_measure_split_a_stacked_row_even_where_they_start_like_item_numbers():
    lines = [["0.5t/h 이상", "1.0t/h 이상"], ["0.5t/h 미만", "1.0t/h 미만", "2.0t/h 미만", "2.0t/h 이상"],
             ["100", "200", "300", "400"]]
    found = _cells(_grid(["용량", "용량", "수수료(원)"], [" ".join(x) for x in lines],
                         paras={f"1,{j}": x for j, x in enumerate(lines)}))
    assert _by_literal(found, "300")["value"]["value"] == "300"
    assert [c["literal"] for c in found if c.get("part") == 2 and c["role"] != "header"] == ["1.0t/h 이상", "2.0t/h 미만", "300"]


def test_a_section_title_ends_with_the_list_it_stands_in():
    from lawlean.annex.tables import _Titles
    titles = _Titles()
    titles.open((2, 1), "1) 신고를 하지 않은 경우")
    titles.open((3, 5), "마) 2년을 초과한 경우")
    assert titles.row((4, 1)) is False                      # the items under the title
    assert titles.row((3, 6)) is True                       # "바)": the next of the title's own number
    assert titles.current() == "1) 신고를 하지 않은 경우"
    titles.open((0, 2), "2. 개별기준")
    assert titles.row((0, 1)) is False and titles.row((0, 3)) is False      # rows counted anew are under the title
    assert titles.current() == "2. 개별기준"


def test_a_header_inside_the_table_names_the_columns_below_it():
    from lawlean.annex.tables import _column_name
    rows = [["연면적(㎡)", "보정계수1 (현장진단)", "보정계수2 (보고서)"], ["10,000 이하", "1.0", "0.25"]]
    assert _column_name(rows, 0, 1, [1, 2]) == "보정계수1 (현장진단)"
    sanctions = [["품위 손상", "파면-해임", "강등-정직"], ["직무 태만", "감봉", "견책"]]
    assert _column_name(sanctions, 0, 1, [1, 2]) is None


def test_a_fee_keeps_what_it_is_charged_for_and_a_price_its_unit():
    from lawlean.annex.tables import _priced
    v = {"type": "number", "value": "520", "unit": None}
    assert _priced(v, "기준가격", ["휘발유 (원/톤)"])["per"] == "톤"
    assert _priced(v, "금액(만원/㎿)", [])["value"] == "5200000"
    assert _priced(v, "금액(원/일)", ["(원/톤)"]) is None                # two prices named: neither is taken
    fees = _cells(_grid(["검사 종목", "단위", "수수료"], ["혈액", "1점당", "500원"]))
    assert [c["value"]["per"] for c in fees if (c.get("value") or {}).get("type") == "money"] == ["1점당"]


def test_a_header_that_counts_names_the_columns_under_it():
    from lawlean.annex.context import header_row
    assert header_row(["공제대상 가족수", "1", "2", "3"]) == {1: "1", 2: "2", 3: "3"}
    assert header_row(["W(톤)", "2 이하", "3", "4"])[1] == "2 이하"
    assert header_row(["일반직", "7", "3", "1"]) == {}              # figures of a row, not a count
    assert header_row(["14", "13", "12", "11"]) == {}                # no words at the left


def test_what_stands_around_a_value_and_is_not_in_its_key_is_said():
    from lawlean.annex.context import check
    block = {"rows": [["구분", "검사 방법"], ["소 음", "5"]]}
    part = {"header_rows": [], "section": None,
            "cells": [{"role": "value", "r": 1, "c": 1, "literal": "5", "value": {"type": "number"},
                       "row_key": [], "columns": []}]}
    check(part, block, lambda text: text.isdigit())
    assert part["cells"][0]["context_hint"] == ["column", "row_key"] and "context_missing" not in part["cells"][0]


def test_a_bracket_key_is_named_and_a_bracket_beside_the_value_is_kept():
    from lawlean.annex.context import bare_range
    assert bare_range("70,000 초과 ～ 80,000 이하") and not bare_range("50,000톤 초과")


def test_a_group_label_does_not_end_the_title_above_it():
    from lawlean.annex.tables import _Titles
    titles = _Titles()
    titles.open((0, 3), "3. 식품접객업")
    titles.open((0, 9), "9. 영업 제한", title=False)
    assert titles.current() == "3. 식품접객업" and titles.chain() == ["3. 식품접객업", "9. 영업 제한"]
    titles.open((0, 2), "2. 개별기준")
    titles.open((0, 1), "1. 면허")                                   # counted anew: inside, not after
    assert titles.chain() == ["2. 개별기준", "1. 면허"]


def test_the_end_of_a_group_label_is_not_the_end_of_a_title():
    from lawlean.annex.tables import _Titles
    titles = _Titles()
    titles.open((2, 2), "나. 식품가공업")
    titles.open((3, 1), "1) 위반", title=False)
    assert not titles.row((3, 2)) and titles.chain() == ["나. 식품가공업"]     # the list goes on: the label is over
    titles.open((3, 2), "2) 위반", title=False)
    assert titles.row((2, 3)) and titles.chain() == []                         # and a row of the title's own list ends both


def test_the_heading_of_the_annex_is_over_every_table_in_it():
    from lawlean.annex.tables import _heads_annex
    assert _heads_annex("측정주기 등(제14조제3항 관련)")
    assert not _heads_annex("마. 헬리콥터") and not _heads_annex("1. 면허(제3조 관련)") and not _heads_annex(None)


def test_a_title_is_let_go_after_a_note_only_where_a_new_one_shows():
    from lawlean.annex.tables import _new_table
    title = "마. 헬리콥터"
    assert _new_table(["비고:", "1) 구명동의는 표시등이 붙은 것이어야 한다.",
                       "나. 객실에는 다음 표의 소화기를 갖춰 두어야 한다."], ["승객 좌석 수"], title)
    assert _new_table(["비고 1. 1시간 평균치는 넘지 않아야 한다."], ["2. 소음"], title)
    assert _new_table(["비고 : 적용하지 아니한다. 3. 통신장(전파통신급에 한함)"], ["선박의 크기"], title)
    assert not _new_table(["비고 1. 휘발유 자동차는 전기자동차를 포함한다.", "2. 출고비율은 다음 해에 더한다."],
                          ["적용기간"], title)


def test_a_table_written_as_strips_names_every_value_from_its_own_row_of_names():
    from lawlean.annex.tables import type_annex
    rows = [["납 (Pb)", "비소 (As)", "구리 (Cu)", "아연 (Zn)"], ["5 이하", "0.05 이하", "0.75 이하", "2 이하"],
            ["리튬 (Li)", "망간 (Mn)", "수은 (Hg)", "니켈 (Ni)"], ["2.5 이하", "0.2 이하", "0.001 이하", "3 이하"]]
    block = {"t": "table", "rows": rows, "anchor": [[True] * 4 for _ in rows]}
    got = [(c["columns"], c["literal"]) for p in type_annex([block])["tables"] for c in p["cells"] if c["role"] == "value"]
    assert (["리튬 (Li)"], "2.5 이하") in got and (["납 (Pb)"], "5 이하") in got and len(got) == 8


def test_a_disposition_in_its_column_is_kept_as_its_words():
    from lawlean.annex.tables import _measure_words
    assert _measure_words("준공검사 이행명령", "처분기준 1차 처분") == {"type": "action", "value": "준공검사 이행명령"}
    assert _measure_words("직접지불금 50퍼센트 미지급", "지급제한 기준")["value"] == "50"
    assert _measure_words("취소", "처분기준") is None and _measure_words("영업소 폐쇄 시정명령", "처분기준") is None
    assert _measure_words("준공검사 이행명령", "위반행위") is None and _measure_words("다만 경고", "처분기준") is None


def test_values_listed_beside_numbered_conditions_are_paired_by_their_number():
    from lawlean.annex.tables import _by_items
    got = _by_items("- 5만원 - 3만원", ["진입한 경우 1. 승용차인 경우 2. 이륜차인 경우)"])
    assert [(c["case"], c["result"]["value"]) for c in got["cases"]] == [("승용차인 경우", "50000"), ("이륜차인 경우", "30000")]
    assert _by_items("- 5만원 - 3만원", ["진입한 경우"]) is None


def test_an_amount_keeps_the_condition_written_with_it():
    from lawlean.annex.tables import _conditioned
    got = _conditioned("설치하지 않은 기간이 3개월 이하인 경우 25", "만원", "과태료 금액")
    assert got["value"] == "250000" and got["condition"].endswith("경우")
    assert _conditioned("100분의 70 (4년분부터 9년분까지)", None, "감면율")["condition"] == "4년분부터 9년분까지"
    assert _conditioned("7,200원(매품목당)", None, "수수료")["per"] == "매품목" or _conditioned("7,200원(매품목당)", None, "수수료")["per"]
    assert _conditioned("5,000 (법인의 임직원인 경우에는 2,000)", "만원", "금액") is None
    assert _conditioned("처음 위반한 경우: 1.2", None, "배수") is None


def test_a_first_row_that_asks_a_thing_is_not_a_header_and_numbered_rows_are_keys():
    from lawlean.annex.tables import _asked_pair, _numbered_keys
    assert _asked_pair(["납입자본금", "5천만원 이상"]) and not _asked_pair(["구분", "6급 이하"])
    cells = [{"c": 0, "role": "key", "literal": f"{n}. 항목"} for n in (1, 2, 3)]
    assert _numbered_keys(cells) and not _numbered_keys(cells[1:2])


def test_a_row_without_a_key_takes_one_only_where_the_source_shows_that_it_goes_on():
    from lawlean.annex import context

    def cell(r, c, text, key):
        return {"r": r, "c": c, "role": "value", "literal": text, "row_key": list(key)}

    rows = [["1. 설비공사", "나. 송전공사", "10"], ["", "다. 변전공사", "20"], ["", "가. 도로공사", "30"],
            ["", "나. 철도공사", "40"]]
    part = {"block": 0, "section": None,
            "cells": [cell(0, 2, "10", ["1. 설비공사"])] + [cell(r, 2, rows[r][2], []) for r in (1, 2, 3)]}
    context.continued_rows([part], [{"rows": rows, "anchor": [[True] * 3 for _ in rows]}])
    first, gone_on, restart, after = part["cells"]
    assert gone_on["row_key"] == ["1. 설비공사"] and gone_on["continued_by"] == "series"
    assert restart["row_key"] == [] and restart["context_missing"] == ["row_key_above"]   # the list starts again
    assert after["row_key"] == []                               # and what follows it is not attached by position
    assert first["context_missing"] == gone_on["context_missing"] == ["row_runs_on"]


def test_a_merged_first_cell_and_a_chapter_code_show_which_row_a_row_belongs_to():
    from lawlean.annex import context
    rows = [["16", "", "a"], ["", "16.03", "b"], ["", "x", "c"], ["2. 단지", "x", "d"]]
    anchor = [[True] * 3, [True] * 3, [True] * 3, [True, False, True]]
    keys = [["16"], [], [], ["2. 단지"]]
    part = {"block": 0, "section": None,
            "cells": [{"r": r, "c": 2, "role": "value", "literal": rows[r][2], "row_key": k} for r, k in enumerate(keys)]}
    context.continued_rows([part], [{"rows": rows, "anchor": anchor}])
    assert [c.get("continued_by") for c in part["cells"]] == [None, "chapter_code", "merged_cell", None]
    assert part["cells"][2]["row_key"] == ["2. 단지"]


def test_a_column_headed_as_a_condition_gives_the_value_its_condition():
    from lawlean.annex.tables import _condition_column

    def cell(c, head, text, value=None):
        return {"r": 3, "c": c, "role": "value", "literal": text, "columns": [head], **({"value": value} if value else {})}

    rate = {"type": "rate", "value": "70", "unit": "%", "condition": "4년분부터 9년분까지"}
    part = {"cells": [cell(1, "감면율", "100분의 70", rate), cell(2, "감면기간", "2029년까지인 건")]}
    _condition_column(part)
    assert part["cells"][0]["value"]["condition"] == "4년분부터 9년분까지; 2029년까지인 건"
    part = {"cells": [cell(1, "정원", "8명", {"type": "quantity", "value": "8"}), cell(2, "평가기간", "2026년까지")]}
    _condition_column(part)
    assert "condition" not in part["cells"][0]["value"]


def test_an_amount_with_another_one_for_persons_in_brackets_is_one_value_per_case():
    got = cells.for_persons("3,000 (법인이 아닌 자의 경우 1,500)", "만원", "과태료 금액")
    assert [(c["case"], c["result"]["value"]) for c in got["cases"]] == [("그 밖의 경우", "30000000"),
                                                                        ("법인이 아닌 자", "15000000")]
    assert cells.for_persons("1,500 (임직원인 경우 600)", "만원", "")["cases"][1]["case"] == "임직원"
    assert cells.for_persons("3,000 (법인이 아닌 자의 경우 1,500)", None, "") is None      # no unit for a bare figure
    assert cells.for_persons("5억원 (용제정제업자 1억원)", None, "") is None
    assert cells.for_persons("100 (개인용 컴퓨터 4대 이상)", "만원", "") is None


def test_a_blank_cell_takes_the_amount_above_only_where_lines_are_drawn_beside_it_and_not_under_it():
    from lawlean.annex.tables import joined_by_borders
    rows = [["구분", "금액"], ["가", "1,000"], ["나", ""], ["다", "500"]]
    block = {"t": "tbl", "rows": rows, "anchor": [[True] * 2 for _ in rows], "open_top": [[2, 1]]}
    got, found = joined_by_borders(block)
    assert found == [(1, 1)] and got["rows"][2][1] == "1,000" and got["anchor"][2][1] is False
    for lines in ([[2, 0], [2, 1]], [], None):      # no line in the other column either, none open, lines not read
        assert joined_by_borders(dict(block, open_top=lines))[1] == []


def test_a_blank_cell_that_nothing_joins_says_that_no_amount_is_printed():
    from lawlean.annex.tables import type_annex
    rows = [["위반행위", "과태료"], ["가. 신고를 하지 않은 경우", "100만원"], ["나. 보고를 하지 않은 경우", ""]]
    block = {"t": "tbl", "rows": rows, "anchor": [[True] * 2 for _ in rows], "open_top": [[2, 0], [2, 1]]}
    got = [(c["r"], c["value"]["type"]) for p in type_annex([block])["tables"] for c in p["cells"] if c["role"] == "value"]
    assert (1, "money") in got and (2, "not_printed") in got and (2, "money") not in got


def test_a_row_gets_the_label_of_the_first_column_back_where_no_line_parts_it():
    from lawlean.annex import context
    rows = [["5. 위탁", "가. 소", "x"], ["", "나. 중", "y"], ["6. 판매", "", "z"]]
    block = {"rows": rows, "anchor": [[True] * 3 for _ in rows], "open_top": [[1, 0]]}
    cells = [{"r": 0, "c": 2, "role": "value", "row_key": ["5. 위탁", "가. 소"]},
             {"r": 1, "c": 2, "role": "value", "row_key": ["나. 중"]}]
    context.parent_labels([{"block": 0, "section": None, "cells": cells}], [block])
    assert cells[1]["row_key"] == ["5. 위탁", "나. 중"] and cells[1]["parent_from"] == "open_border"


def test_a_row_is_complete_where_the_row_after_it_begins_the_next_item():
    from lawlean.annex import context
    rows = [["", "가. 소", "1명"], ["", "나. 중", "2명"], ["", "다. 대", "3명"]]
    cells = [{"r": r, "c": 2, "role": "value", "row_key": ["가. 소"] if not r else []} for r in range(3)]
    context.continued_rows([{"block": 0, "section": None, "cells": cells[:1] + cells[2:]}],
                           [{"rows": [rows[0], rows[0], rows[2]], "anchor": [[True] * 3] * 3}])
    assert "row_runs_on" in cells[0]["context_missing"]                  # "다." after "가.": something may be between
    cells = [{"r": 0, "c": 2, "role": "value", "row_key": ["나. 중"]}, {"r": 1, "c": 2, "role": "value", "row_key": []}]
    context.continued_rows([{"block": 0, "section": None, "cells": cells}],
                           [{"rows": rows[1:], "anchor": [[True] * 3] * 2}])
    assert "context_missing" not in cells[0] and cells[1]["context_missing"] == ["row_key_above"]


def test_an_amount_printed_once_covers_the_numbered_rows_where_lines_fall_only_between_amounts():
    from lawlean.annex.tables import printed_once, type_annex
    rows = [["범칙행위", "범칙금액"], ["1. 가 행위", "5만원"], ["2. 나 행위", "3만원"], ["3. 다 행위", ""],
            ["4. 라 행위", "2만원"]]
    block = {"t": "tbl", "rows": rows, "anchor": [[True] * 2 for _ in rows], "open_top": [[3, 0], [3, 1]]}
    assert printed_once(block) == [([2, 3], 1)]
    cell = next(c for p in type_annex([block])["tables"] for c in p["cells"] if c["r"] == 2 and c["c"] == 1)
    assert cell["joined_by"] == "printed_once" and cell["covers_rows"] == [2, 3] and cell["rs"] == 2
    assert printed_once(dict(block, open_top=[[3, 1]])) == []       # a line between the two rows in another column
    assert printed_once(dict(block, open_top=[[2, 0], [2, 1], [3, 0], [3, 1], [4, 0], [4, 1]])) == []
    other = [list(x) for x in rows]
    other[3][0] = "라목의 행위"                                       # not the next number
    assert printed_once(dict(block, rows=other)) == []
    other = [list(x) for x in rows]
    other[4][1] = "3만원"                                            # a line where the amount does not change
    assert printed_once(dict(block, rows=other)) == []


def test_a_row_that_only_heads_numbered_rows_is_not_said_to_have_no_amount():
    from lawlean.annex import context
    assert context.heads_rows_below([["하. 신고를 위반한 경우", ""], ["1) 처음", "1만원"]], 0)
    assert not context.heads_rows_below([["4. 가 5. 나", ""], ["1. 다", "1만원"]], 0)
    assert not context.heads_rows_below([["1) 처음", ""], ["2) 다음", "1만원"]], 0)


def test_a_value_of_a_table_with_no_header_says_that_its_column_is_unnamed():
    from lawlean.annex.tables import type_annex
    rows = [["구명부환", "670원"], ["구명줄발사기", "6,450원"]]
    block = {"t": "tbl", "rows": rows, "anchor": [[True] * 2 for _ in rows]}
    cells = [c for p in type_annex([block])["tables"] for c in p["cells"] if c["role"] == "value"]
    assert cells and all("column" in c["context_hint"] for c in cells)


def test_a_row_of_brackets_inside_a_table_heads_the_figures_under_it():
    from lawlean.annex import context
    rows = [["가 검사", "길이(m)", "45 미만", "45 이상 70 미만"], ["가 검사", "금액(원)", "1만3천", "2만1천"]]
    block = {"rows": rows, "anchor": [[True] * 4, [False, True, True, True]]}

    def part(literals, columns=("", "")):
        cells = [{"r": 0, "c": 1, "cs": 1, "role": "value", "literal": literals[0]}]
        cells += [{"r": 0, "c": 2 + n, "cs": 1, "role": "value", "literal": x} for n, x in enumerate(literals[1:])]
        cells += [{"r": 1, "c": 2 + n, "cs": 1, "role": "value", "literal": rows[1][2 + n], "row_key": ["가 검사"],
                   "columns": [x]} for n, x in enumerate(columns)]
        return {"block": 0, "header_rows": [], "cells": cells}

    got = part(["길이(m)", "45 미만", "45 이상 70 미만"], ("1만 미만", "1만 이상"))
    context.bracket_rows([got], [block])
    assert [c["columns"] for c in got["cells"] if c["r"] == 1] == [["45 미만"], ["45 이상 70 미만"]]
    assert all(c["role"] == "header" for c in got["cells"] if c["r"] == 0)
    for literals, columns in ((["길이(m)", "0～10", "0～20"], ("", "")),        # not one scale cut step by step
                              (["길이(m)", "45 미만", "45 이상 70 미만"], ("대형", "소형"))):   # columns with names
        got = part(literals, columns)
        context.bracket_rows([got], [block])
        assert [c["role"] for c in got["cells"] if c["r"] == 0] == ["value"] * 3


def test_a_label_written_low_in_its_cell_keys_the_rows_above_it():
    from lawlean.annex import context
    rows = [["2. 기간", "가. 처음"], ["", "가. 다음"], ["3. 부문", "나. 그다음"]]
    block = {"rows": rows, "anchor": [[True] * 2 for _ in rows], "open_top": [[2, 0]]}
    cells = [{"r": 1, "c": 1, "role": "value", "row_key": ["2. 기간", "가. 다음"]},
             {"r": 2, "c": 1, "role": "value", "row_key": ["3. 부문", "나. 그다음"]}]
    context.labels_below([{"block": 0, "cells": cells}], [block])
    assert cells[0]["row_key"] == ["3. 부문", "가. 다음"] and cells[0]["parent_from"] == "open_border"


def test_the_next_item_ends_the_item_named_inside_a_title():
    from lawlean.annex.tables import _item_of, _Titles
    assert _item_of("(4의2) 운영자") == (4, 4) and _item_of("가의2. 검사") == (1, 1) and _item_of("12의2) 위반") == (2, 12)
    titles = _Titles()
    titles.open((0, 2), "2. 개별기준 (1) 설치자")
    titles.open((4, 2), "(2) 운영자")
    assert titles.chain() == ["2. 개별기준", "(2) 운영자"]
    titles.open((4, 4), "(4) 건설자")
    titles.open(_item_of("(4의2) 시설 운영자"), "(4의2) 시설 운영자")
    assert titles.chain() == ["2. 개별기준", "(4의2) 시설 운영자"]        # put in between: the titles above stay
    titles.open((4, 5), "(5) 사용자")
    assert titles.chain() == ["2. 개별기준", "(5) 사용자"]
    titles.open((0, 3), "3. 기준 (단위: 1. 원)")
    assert titles.chain() == ["3. 기준 (단위: 1. 원)"]


def test_amounts_under_brackets_at_the_top_of_a_table_are_values():
    found = _cells(_grid(["길이 검사", "배의 길이(m)", "45 미만", "45 이상 70 미만"],
                         ["길이 검사", "금액(원)", "2만1천", "3만4천"]))
    amounts = {c["literal"]: c for c in found if c["literal"] in ("2만1천", "3만4천")}
    assert [(c["role"], c["value"]["value"], c["columns"]) for c in amounts.values()] == [
        ("value", "21000", ["배의 길이(m)", "45 미만"]), ("value", "34000", ["배의 길이(m)", "45 이상 70 미만"])]


def test_figures_in_ten_thousands_are_money_only_where_the_row_says_won():
    from lawlean.annex import context
    block = {"rows": [["총톤수", "1만 미만"], ["대수", "2만1천"]]}
    cells = [{"r": 1, "c": 0, "role": "value", "literal": "대수"}, {"r": 1, "c": 1, "role": "value", "literal": "2만1천"}]
    context.priced_strips([{"block": 0, "cells": cells}], [block])
    assert "value" not in cells[1] and "columns" not in cells[1]


def test_figures_under_an_unread_row_of_brackets_have_their_column_in_doubt():
    from lawlean.annex import context

    def marks(over):
        block = {"rows": [over, ["가구", "4·5", "6~8", "9~16"], ["지름", "25", "32", "40"]]}
        cells = [{"r": r, "c": c, "role": "value", "literal": x}
                 for r in (1, 2) for c, x in enumerate(block["rows"][r]) if c]
        context.unread_scale_rows([{"block": 0, "cells": cells}], [block])
        return [c.get("context_hint") for c in cells if c["r"] == 2]

    assert marks(["급수관"] * 4) == [["column"]] * 3
    assert marks(["", "가", "나", "다"]) == [None] * 3      # each column has a name of its own


def test_an_item_too_long_to_be_a_title_ends_the_items_named_before_it():
    from lawlean.annex.tables import _Titles
    titles = _Titles()
    titles.open((0, 3), "3. 배출허용기준 가. 2015년까지")
    titles.passed((1, 2))
    assert titles.chain() == ["3. 배출허용기준"]


def test_upper_ends_one_line_short_are_closed_only_where_each_meets_the_next_lower_end():
    from lawlean.annex.tables import _open_ended
    multi = {1: ["", "50 초과", "100 초과"], 2: ["50 이하", "100 이하"]}
    assert _open_ended(multi)[2] == ["50 이하", "100 이하", "-"]
    assert _open_ended({1: ["", "60 초과", "100 초과"], 2: ["50 이하", "100 이하"]})[2] == ["50 이하", "100 이하"]


def test_a_title_a_note_ends_on_is_over_at_the_next_outer_heading():
    from lawlean.annex.tables import _item_of, _Titles
    titles = _Titles()
    titles.restart(_item_of("라. 2006년 이후 제작차"), "라. 2006년 이후 제작차")
    titles.open(_item_of("2. 운행자동차"), "2. 운행자동차")
    assert titles.chain() == ["2. 운행자동차"]
    assert _item_of("다 . 장비기준") == _item_of("다. 장비기준")
    titles.open(None, "※ 10장 미만은 10장으로 본다.")
    assert titles.chain() == []


def test_a_row_of_codes_under_one_spanning_name_is_part_of_the_header():
    from lawlean.annex.tables import _code_heads
    rows = [["분류번호", "2급", "2급", "2급"], ["분류번호", "1103", "1104", "2401"], ["2급", "1급", "", ""]]
    anchor = [[True, True, False, False], [False, True, True, True], [True, True, True, True]]
    assert _code_heads(rows, anchor, 0, 1)
    assert not _code_heads(rows, anchor, 1, 2)


def test_a_row_of_data_carried_over_a_page_is_no_header():
    from lawlean.annex.tables import _page_row
    assert _page_row(["26", "혼화공실", "15"], ["27", "해체공실", "45"], [""])
    assert not _page_row(["1", "2", "3"], ["2", "5", "7"], ["1"])


def test_speeds_in_a_small_table_inside_a_table_head_the_row_below():
    from lawlean.annex.context import speed_strips
    def cell(r, c, text, role="value"):
        return {"r": r, "c": c, "cs": 1, "role": role, "literal": text, "value": None, "columns": ["설치기준"]}
    part = {"cells": [cell(0, 0, "설계속도 (㎞/h)", "key"), cell(0, 1, "20"), cell(0, 2, "30"), cell(0, 3, "40"),
                      cell(1, 0, "거리 (미터)", "key"), cell(1, 1, "20"), cell(1, 2, "40"), cell(1, 3, "60")]}
    speed_strips([part])
    assert [c["role"] for c in part["cells"][1:4]] == ["header"] * 3
    assert part["cells"][6]["columns"] == ["설계속도 (㎞/h)", "30"]


def test_names_in_two_rows_and_the_ends_of_a_bracket_column_are_headers():
    from lawlean.annex.tables import _bound_names, _two_level_names
    assert _bound_names(["이상", "미만", "1명", "2명"], ["월급여액", "월급여액", "가족", "가족"])
    assert not _bound_names(["이상", "미만", "5", "5"], ["5,180", "5,200", "1", "1"])
    rows = [["남 자", "남 자", "남 자"], ["나이", "나이", "기간"], ["연", "월", "기간"], ["0", "0", "444"]]
    anchor = [[True, False, False], [True, False, True], [True, True, False], [True, True, True]]
    assert _two_level_names(rows, anchor, 0, 1, 2)


def test_a_commodity_number_in_a_table_of_origin_is_no_figure():
    from lawlean.annex.context import item_codes
    part = {"section": None, "cells": [{"role": "value", "literal": "6402.91", "value": {"type": "number"},
                                        "columns": ["원산지 인정요건"]}]}
    item_codes([part])
    assert part["cells"][0]["value"] is None


def test_an_outer_mark_inside_a_stacked_cell_ends_the_title_before_it():
    from lawlean.annex.tables import _label_parts
    lines = ["가. 전세버스", "1) 대형", "2) 중형", "나. 특수여객", "1) 대형승합", "2) 승용"]
    assert _label_parts(lines, 4) == ["가. 전세버스 1) 대형", "가. 전세버스 2) 중형", "나. 특수여객 1) 대형승합",
                                      "나. 특수여객 2) 승용"]
    # items that count from one again with no title between cannot be told apart
    assert _label_parts(["가. 전세버스", "1) 대형", "2) 중형", "1) 대형승합", "2) 승용"], 4) is False


def test_zeros_standing_for_a_figure_are_not_a_value():
    from lawlean.annex import values

    for blank in ("000,000.0", "0,000", "0000원", "0 0 0", "00", "○○", "○○○원"):
        assert values.parse(blank) is None, blank
    for figure in ("0", "0.0", "0.00", "0원", "100,000", "1,000.0"):
        assert values.parse(figure) is not None, figure


def test_one_name_wrapped_over_two_lines_is_not_two_keys():
    from lawlean.annex.tables import _label_parts, _name_beside_lists

    assert _label_parts(["무기성분 및", "유해물질"], 2) is None
    assert _label_parts(["오르막", "차로", "표지"], 3) is None
    assert _label_parts(["관리관", "이사관"], 2) == ["관리관", "이사관"]
    lists = {0: ["전문 소방시설", "설계업"], 7: ["가. 주된 기술인력", "나. 보조기술인력"]}
    assert _name_beside_lists(lists, [0]) == [0]


def test_each_half_of_a_table_set_side_by_side_has_its_own_key():
    from lawlean.annex.context import side_halves

    def row(r, *literals):
        names = ["연", "월", "계수"] * 2
        return [{"r": r, "c": c, "role": "key" if c == 0 else "value", "literal": x, "value": None,
                 "row_key": [literals[0]], "columns": [names[c]]} for c, x in enumerate(literals)]

    part = {"cells": row(0, "1", "5", "4.9", "21", "5", "88.1") + row(1, "2", "0", "9.8", "", "", "91.0")}
    side_halves([part])
    keys = [c["row_key"] for c in part["cells"]]
    assert keys[2] == ["1", "5"] and keys[5] == ["21", "5"]
    # the right half of the second row has a figure and no key of its own: no pairing is taken from the left
    assert keys[11] == [] and part["cells"][11]["value"] is None
    assert part["cells"][11]["context_missing"] == ["halves"]


def test_a_column_of_remarks_beside_two_halves_does_not_hide_them():
    from lawlean.annex.context import side_halves

    names = ["길이 (미터)", "수치", "길이 (미터)", "수치", "비고"]
    cells = [{"r": r, "c": c, "role": "key" if c == 0 else "value", "literal": x, "value": None,
              "row_key": [literals[0]], "columns": [names[c]]}
             for r, literals in enumerate((["24이하", "0.44", "330", "7.71", "주"], ["30", "0.49", "", "7.89", ""]))
             for c, x in enumerate(literals)]
    side_halves([{"cells": cells}])
    assert cells[2]["role"] == "key" and cells[3]["row_key"] == ["330"] and cells[4]["row_key"] == ["24이하"]
    assert cells[8]["row_key"] == [] and cells[8]["context_missing"] == ["halves"]


def test_a_row_of_bare_bounds_under_its_columns_is_all_values():
    from lawlean.annex.tables import type_annex

    names, figures = ["편도 4차로 이상", "편도 3차로 이하"], ["21 미만", "15 미만"]
    block = {"t": "table", "rows": [["30분 이상"] * 2, ["30 미만"] * 2], "anchor": [[True, False]] * 2}
    blocks = [{"t": "table", "rows": [names, figures], "anchor": [[True, True]] * 2}, block]
    cells = [c for t in type_annex(blocks)["tables"] for c in t["cells"] if c["role"] != "header"]
    assert [(c["role"], c["literal"], c["row_key"]) for c in cells] == [
        ("value", "21 미만", []), ("value", "15 미만", []), ("value", "30 미만", [])]
    assert cells[2]["columns"] == ["30분 이상"]


def test_a_ratio_column_is_named_after_the_column_to_its_left():
    from lawlean.annex.context import neighbour_columns

    names = ["법원사무", "배점비율(%)", "등기사무", "배점비율(%)"]
    part = {"cells": [{"r": 1, "c": c, "role": "value", "columns": ["사법행정사무", x]} for c, x in enumerate(names)]}
    neighbour_columns([part])
    assert part["cells"][1]["columns"] == ["사법행정사무", "법원사무", "배점비율(%)"]
    assert part["cells"][3]["columns"] == ["사법행정사무", "등기사무", "배점비율(%)"]


def test_a_row_that_splits_every_name_above_it_is_a_further_level_of_names():
    from lawlean.annex.tables import _subdivides

    rows = [["운반 용기"] * 4 + ["종류"] * 4, ["내장", "내장", "외장", "외장", "1류", "1류", "2류", "2류"]]
    anchor = [[True, False, False, False] * 2, [True, False] * 4]
    assert _subdivides(rows, anchor, 0, 1)
    assert not _subdivides([rows[0], ["내장", "내장", "10ℓ", "10ℓ", "1류", "1류", "2류", "2류"]], anchor, 0, 1)
    assert not _subdivides([["품명"] + ["종류"] * 7, rows[1]], anchor, 0, 1)


def test_a_remark_across_the_table_leaves_the_titles_around_it():
    from lawlean.annex.tables import _Titles, type_annex

    wide = [True, False]
    rows = [["2. 성과심사 기준"] * 2, ["구분", "수수료"], ["가", "100원"], ["※ 10장 미만은 10장으로 본다."] * 2,
            ["라. 영상지도"] * 2, ["나", "200원"]]
    anchor = [wide, [True, True], [True, True], wide, wide, [True, True]]
    cells = [c for t in type_annex([{"t": "table", "rows": rows, "anchor": anchor}])["tables"] for c in t["cells"]]
    last = next(c for c in cells if c["literal"] == "200원")
    assert last["under"] == ["2. 성과심사 기준"]
    titles = _Titles()
    titles.open((0, 3), "3. 기준")
    titles.open((3, 2), "나) 협정 이후")
    assert titles.below((1, 2)) and not titles.below((3, 3))


def test_names_that_read_as_a_sanction_or_stand_again_further_down():
    from lawlean.annex.tables import _names_again, _names_column, values

    head = ["위반사항", "영업정지 및 등록취소", "영업정지 및 등록취소", "영업정지 및 등록취소"]
    tbl = {"rows": [head, ["위반사항", "1차", "2차", "3차"]]}
    assert _names_column(tbl, [0, 1], 1, values.parse(head[1]) or {"type": "action"})
    rows = [["등급", "금액"], ["1", "5"], ["등급", "금액"], ["1", "8"]]
    assert _names_again(rows, 0) and not _names_again(rows, 1) and not _names_again(rows, 2)


def test_names_of_points_and_of_a_scale_are_headers_and_a_picture_title_is_marked():
    from lawlean.annex.context import picture_titles
    from lawlean.annex.tables import _scale_below, _scores

    assert _scores(["등급구분요소", "1점", "2점", "3점"]) == {"1점", "2점", "3점"}
    assert not _scores(["감점", "3점", "5점", "10점"])
    rows = [["수종"] + ["가슴높이 지름"] * 3, ["수종", "8", "10", "12 이상"]]
    assert _scale_below(rows, [[True] * 4, [False, True, True, True]], 0, 1)
    assert not _scale_below(rows, [[True] * 4, [True] * 4], 0, 1)
    part = {"section": "⟦picture⟧", "cells": [{"role": "value"}]}
    picture_titles([part])
    assert part["cells"][0]["context_missing"] == ["parent_label", "section_title"]


def test_names_that_one_group_gives_its_columns_do_not_reach_the_next_group():
    from lawlean.annex.context import names_of_one_group

    def cell(r, literal, columns, key):
        return {"r": r, "c": 2, "role": "value", "literal": literal, "value": None, "columns": columns, "row_key": key}

    part = {"cells": [cell(5, "퇴적암", ["점수", "1"], ["모암"]), cell(6, "가", ["점수", "1", "퇴적암"], ["모암", "점수"]),
                      cell(7, "0-1/10", ["점수", "1"], ["경사위치"]),
                      cell(8, "나", ["점수", "1", "퇴적암"], ["경사위치", "점수"]), cell(9, "다", ["x"], ["임상"]),
                      cell(10, "라", ["x"], ["사면형"])]}
    names_of_one_group([part])
    assert part["cells"][1]["columns"] == ["점수", "1", "퇴적암"]
    assert part["cells"][3]["columns"] == ["점수", "1"]


def _units_of(rows, caption=None):
    from lawlean.annex.tables import type_annex

    blocks = ([{"t": "p", "text": caption}] if caption else []) + [
        {"t": "table", "rows": rows, "anchor": [[True] * len(r) for r in rows]}]
    cells = [c for t in type_annex(blocks)["tables"] for c in t["cells"] if c["role"] == "value"]
    return [((c["value"] or {}).get("value"), (c["value"] or {}).get("unit"), (c["value"] or {}).get("unit_from", {}).get("source"),
             "unit" in c.get("context_missing", [])) for c in cells]


def test_a_unit_outside_the_cell_goes_onto_it():
    assert _units_of([["구분", "내용연수 (단위: 월)"], ["가형", "60"]]) == [("60", "개월", "column", False)]
    assert _units_of([["구분", "크기 (㎜)"], ["가형", "12"]])[0][1:3] == ("㎜", "column")
    assert _units_of([["위반행위", "1차 위반", "2차 위반"], ["가", "5", "10"]], "과태료 금액 (단위: 만원)")[1][:2] == ("100000", "원")


def test_a_unit_that_does_not_govern_the_cell_is_only_marked():
    two = _units_of([["구분", "기준 (단위: mg/kg. 다이옥신은 pg-TEQ/g)"], ["가", "4"]])
    assert two == [("4", None, None, True)]
    ratio = _units_of([["등급", "지급률", "호프만계수"], ["1", "5", "0.9958"]], "(단위: 만원)")
    assert all(unit != "원" for _, unit, _, _ in ratio)


def test_a_heading_without_a_number_ends_where_the_list_before_it_goes_on():
    from lawlean.annex.tables import _Titles

    t = _Titles()
    for item, words in (((0, 3), "3. 통신급"), (None, "어선"), ((0, 4), "4. 소형선박")):
        t.open(item, words)
    assert t.chain() == ["4. 소형선박"]
    t = _Titles()
    for item, words in ((None, "별표의 제목"), ((0, 1), "1. 가"), ((0, 2), "2. 나")):
        t.open(item, words)
    assert t.chain() == ["별표의 제목", "2. 나"]


def test_another_step_of_a_scale_is_no_row_bracket():
    from lawlean.annex.context import _other_step
    from lawlean.annex.values import parse

    def cell(literal, column):
        return {"value": parse(literal), "columns": [column], "range_as": "condition"}

    assert _other_step(cell("1.5% 이상 2% 미만", "1점"), cell("1.0% 이상 1.5% 미만", "2점"))
    assert not _other_step(cell("10m 이상", "배의 길이"), cell("5m 미만", "배의 폭"))


def test_values_pair_with_the_leaves_of_a_list_whose_inner_marks_repeat():
    from lawlean.annex.tables import _label_parts

    lines = ["2) 발병 후", "가) 위축이 없는 경우", "나) 위축이 있는 경우", "1) 근력 75% 이상", "2) 근력 75% 미만", "(Grade)"]
    got = _label_parts(lines, 3)
    assert [x.split()[-1] for x in got] == ["경우", "이상", "(Grade)"] and got[2].startswith("2) 발병 후 나)")
    assert not _label_parts(lines, 4)


def test_a_row_of_figures_that_names_the_columns_below_is_a_header():
    from lawlean.annex.context import names_of_strips

    def cell(r, c, literal, columns):
        return {"r": r, "c": c, "role": "value", "literal": literal, "columns": columns}

    part = {"cells": [cell(0, 1, "2이하", []), cell(0, 2, "3", []), cell(1, 1, "2.64", ["2이하"]),
                      cell(1, 2, "2.52", ["3"])]}
    names_of_strips([part])
    assert [c["role"] for c in part["cells"]] == ["header", "header", "value", "value"]


def test_a_row_that_introduces_cases_and_a_count_beside_a_sanction_are_keys():
    from lawlean.annex.context import lead_in_parents, ordinals_beside

    def cell(r, c, literal, key, kind):
        return {"r": r, "c": c, "role": "value", "literal": literal, "row_key": key, "value": {"type": kind}}

    rows = [["다음의 어느 하나에 해당하는 경우", ""], ["1) 가", "300"], ["2) 나", "500"]]
    part = {"block": 0, "cells": [cell(1, 1, "300", ["1) 가"], "money"), cell(2, 1, "500", ["2) 나"], "money")]}
    lead_in_parents([part], [{"rows": rows}])
    assert [c["row_key"][0] for c in part["cells"]] == ["다음의 어느 하나에 해당하는 경우"] * 2
    part = {"cells": [cell(3, 1, "2회", ["거부"], "quantity"), cell(3, 2, "지정취소", ["거부"], "action")]}
    ordinals_beside([part])
    assert part["cells"][1]["row_key"] == ["거부", "2회"]


def test_the_label_of_a_nested_strip_is_a_key_and_a_drawing_note_is_no_name():
    from lawlean.annex.context import drawing_notes, nested_strip_labels

    rows = [["105", "설계속도", "20"], ["105", "거리", "20"]]
    cell = {"r": 1, "c": 2, "role": "value", "value": {"type": "number"}, "columns": ["설계속도", "20"],
            "row_key": ["105"]}
    nested_strip_labels([{"block": 0, "cells": [cell]}], [{"rows": rows}])
    assert cell["row_key"] == ["105", "거리"]
    drawn = {"section": "바탕: 흰색 글씨: 검은색", "cells": [{"role": "value", "columns": ["바탕: 흰색 글씨: 검은색"]}]}
    drawing_notes([drawn])
    assert drawn["section"] is None and drawn["cells"][0]["columns"] == []
    assert drawn["cells"][0]["context_missing"] == ["section_title"]


def test_a_first_row_carried_over_a_page_is_no_header():
    from lawlean.annex.tables import _carried_over

    on = [[True] * 4, [True] * 4]
    assert _carried_over([["", "", "저치하는경우2,000,000개", ""], ["18", "가", "나", "다"]], on)
    assert _carried_over([["", "센터파이어", "25미터", "서서쏴"], ["", "공기권총", "10미터", "서서쏴"]], on)
    assert not _carried_over([["", "인력", "시설", "장비"], ["1. 통신망", "가", "나", "다"]], on)
    assert not _carried_over([["", "", "그림문자", ""], ["▲", "", "번호", ""]], on)


def test_a_second_band_of_names_ends_the_names_and_units_above_it():
    from lawlean.annex.tables import type_annex

    rows = [["학년", "달리기 (초)", "오래달리기 (초)"], ["초3", "10", "20"], ["초4", "11", "21"],
            ["학년", "말아올리기 (회)", "악력 (kg)"], ["초3", "5", "7"], ["초4", "6", "8"]]
    rows[3][0] = ""
    cells = [c for t in type_annex([{"t": "table", "rows": rows, "anchor": [[True] * 3 for _ in rows]}])["tables"]
             for c in t["cells"] if c["r"] >= 4 and c["role"] == "value"]
    assert cells and all((c["value"] or {}).get("unit") in ("회", "kg") for c in cells)


def test_an_order_then_a_cancellation_is_two_actions_and_names_again_are_a_new_band():
    from lawlean.annex import values
    from lawlean.annex.tables import _same_names_again, _scores

    assert values.parse("시정명령 승인취소") is None and values.parse("승인취소")["type"] == "action"
    assert _same_names_again(["6급", "66개월 이내의 환산", "66개월을 초과하는 환산"],
                             ["5급", "72개월 이내의 환산", "72개월을 초과하는 환산"])
    assert _scores(["구 분", "3점", "2점", "1점", "0점"])
    assert not _same_names_again(["14의3", "9,000원(매품목당)", "7,200원(매품목당)"], ["14의2", "13,000원(매품목당)", "11,700원(매품목당)"])
    assert not _same_names_again(["제2종 특수외국어", "월 900달러 이하", "월 600달러 이하"], ["제1종 특수외국어(불어)", "월 300달러 이하", "월 250달러 이하"])
    assert _same_names_again(["7급 이하", "48개월 이내의 환산", "48개월을 초과하는 환산"], ["6급", "66개월 이내의 환산", "66개월을 초과하는 환산"])


def test_rows_of_one_key_take_the_band_that_tells_them_apart():
    from lawlean.annex.context import bands_beside

    def cell(r, c, literal):
        return {"r": r, "c": c, "role": "value", "literal": literal, "row_key": ["제조업"]}

    part = {"cells": [cell(1, 1, "상시근로자 50명 이상 500명 미만"), cell(1, 2, "1명 이상"),
                      cell(2, 1, "상시근로자 500명 이상"), cell(2, 2, "2명 이상")]}
    bands_beside([part])
    assert [c["row_key"][-1] for c in part["cells"] if c["c"] == 2] == [
        "상시근로자 50명 이상 500명 미만", "상시근로자 500명 이상"]
    assert part["cells"][0]["row_key"] == ["제조업"]


def test_ticks_of_one_key_take_the_cells_left_of_them():
    from lawlean.annex.context import ticks_beside

    def cell(r, c, literal, rs=1, role="value"):
        return {"r": r, "c": c, "rs": rs, "role": role, "literal": literal, "row_key": ["유리용기"]}

    part = {"cells": [cell(1, 1, "10ℓ", rs=2), cell(1, 2, "125㎏"), cell(1, 3, "○"),
                      cell(2, 2, "225㎏"), cell(2, 3, "○")]}
    ticks_beside([part])
    assert [c["row_key"] for c in part["cells"] if c["literal"] == "○"] == [
        ["유리용기", "10ℓ", "125㎏"], ["유리용기", "10ℓ", "225㎏"]]


def test_a_dollar_amount_keeps_its_currency_and_is_not_won():
    from lawlean.annex import values

    got = values.apply_unit({"type": "number", "value": "500"}, "달러", "과태료")
    assert got == {"type": "foreign_money", "value": "500", "unit": "달러"}


def test_a_row_of_counts_under_counts_is_not_read_as_column_names():
    from lawlean.annex.context import names_of_strips

    def cell(r, c, literal, columns=()):
        return {"r": r, "c": c, "role": "value", "literal": literal, "columns": list(columns)}

    part = {"block": 0, "cells": [cell(2, 1, "4"), cell(2, 2, "5"), cell(3, 1, "7", ["4"]), cell(3, 2, "11", ["5"])]}
    # the row of counts above stands in another part of the same table
    names_of_strips([part], [{"rows": [[], ["책임자", "-", "1"], ["상담원", "4", "5"], ["요원", "7", "11"]]}])
    assert [c["role"] for c in part["cells"]] == ["value"] * 4
    assert part["cells"][-1]["columns"] == [] and "parent_label" in part["cells"][-1]["context_missing"]


def test_bands_are_keys_only_where_no_two_of_them_overlap():
    from lawlean.annex.context import _tells_rows_apart, bands_beside

    assert _tells_rows_apart(["50명 이상 500명 미만", "500명 이상 2천명 미만", "2천명 이상"])
    assert _tells_rows_apart(["3개월 이상 6개월 미만", "6개월 이상 1년 미만", "1년 이상 2년 미만", "7년 이상"])
    assert not _tells_rows_apart(["1명 이상", "2명 이상"]) and _tells_rows_apart(["20만㎡ 이하", "100만㎡ 이하", "100만㎡ 초과"])
    part = {"cells": [{"r": r, "c": c, "role": "value", "literal": x, "row_key": ["토플"], "columns": ["기준점수", str(c)]}
                      for r, c, x in ((1, 1, "PBT 600점 이하"), (1, 2, "PBT 490점 이상"),
                                      (2, 1, "IBT 71점 이상"), (2, 2, "IBT 58점 이상"))]}
    bands_beside([part])
    assert all(c["row_key"] == ["토플"] for c in part["cells"])


def test_the_currency_is_the_one_named_and_is_left_open_where_none_is():
    from lawlean.annex.context import currencies

    def cell(columns, unit_from=""):
        return {"r": 1, "c": 1, "role": "value", "literal": "500", "columns": columns,
                "value": {"type": "foreign_money", "value": "500", "unit": "달러", "unit_from": {"text": unit_from}}}

    said = "(단위: 미합중국달러)"
    cells = [cell(["대만 (달러)"], said), cell(["영국 (파운드)"], said), cell(["싱가포르 (싱가포르 달러)"]),
             cell(["1급"], said), cell(["호놀룰루 (달러)"], said)]
    currencies([{"cells": cells}])
    assert [c["value"].get("currency") for c in cells] == ["TWD", "GBP", "SGD", "USD", None]
    assert cells[-1]["context_missing"] == ["currency"]
    number = {"r": 1, "c": 1, "role": "value", "literal": "900", "columns": ["일본 (엔)"],
              "value": {"type": "number", "value": "900"}}
    currencies([{"cells": [number]}])
    assert number["value"] == {"type": "foreign_money", "value": "900", "unit": "엔", "currency": "JPY"}


def test_a_formula_set_as_a_table_is_not_answered():
    from lawlean.annex.context import formula_layouts

    part = {"block": 0, "header_rows": [0], "cells": [{"r": 0, "c": 1, "role": "header", "literal": "실적 금액"}]}
    rows = [["2) 신고의무미이행률 =", "실적 금액"], ["2) 신고의무미이행률 =", "신고 금액"]]
    formula_layouts([part], [{"rows": rows, "anchor": [[True, True], [False, True]]}])
    assert part["cells"][0]["role"] == "value" and part["cells"][0]["context_missing"] == ["parent_label"]
    # "매출액=" printed row after row under "계산식" is a real table: its rows keep their keys
    part = {"block": 0, "header_rows": [], "cells": [{"r": 0, "c": 0, "role": "key", "literal": "가목",
                                                     "row_key": ["가목"]}]}
    rows = [["가목", "매출액=", "판매가격"], ["다목", "매출액=", "판매가격"]]
    formula_layouts([part], [{"rows": rows, "anchor": [[True] * 3] * 2}])
    assert part["cells"][0]["row_key"] == ["가목"] and "context_missing" not in part["cells"][0]


def test_a_second_column_under_the_key_heading_is_a_key_and_a_band_of_names_again_stays_names():
    from lawlean.annex.context import names_of_strips, spanned_keys

    def cell(r, c, literal, role="value", columns=(), **kw):
        return {"r": r, "c": c, "role": role, "literal": literal, "columns": list(columns), **kw}

    part = {"cells": [cell(1, 0, "1/3옥타브", "key", ["주파수"], rs=2), cell(1, 1, "160", columns=["주파수"]),
                      cell(1, 2, "45", columns=["전진"]), cell(2, 1, "200", columns=["주파수"]),
                      cell(2, 2, "44", columns=["전진"]), cell(3, 1, "250", columns=["주파수"]),
                      cell(3, 2, "43", columns=["전진"])]}
    part["cells"][0]["rs"] = 3
    spanned_keys([part])
    assert [c.get("row_key") for c in part["cells"] if c["literal"] in ("45", "44")] == [["160"], ["200"]]
    part = {"block": 0, "cells": [cell(1, 0, "등  급", "header"), cell(1, 1, "10"), cell(1, 2, "9"),
                      cell(3, 0, "등  급", "header"), cell(3, 1, "5"), cell(3, 2, "4"),
                      cell(4, 1, "115", columns=["5"]), cell(4, 2, "105", columns=["4"])]}
    names_of_strips([part], [{"rows": [[], ["등  급", "10", "9"], [], ["등  급", "5", "4"], ["비율", "115", "105"]]}])
    assert [c["role"] for c in part["cells"] if c["r"] == 3] == ["header"] * 3


def test_a_unit_of_a_legend_line_or_beside_a_quantity_without_one_is_not_taken():
    rows = [["가스", "수치"], ["가", "13.6"]]
    legend = _units_of(rows, "L: 로우터의 길이(단위: m) N: 실린더 수 C: 다음 표의 수치")
    assert [u for _, u, _, _ in legend] == [None]
    assert [u for _, u, _, _ in _units_of([["항목", "기준"], ["알루미늄", "5"]], "(단위: ㎎/L)")] == ["㎎/L"]
    acid = _units_of([["항목", "기준"], ["수소이온농도(pH)", "8.5"]], "(단위: ㎎/L)")
    assert [u for _, u, _, _ in acid] == [None]


def test_a_unit_that_speaks_of_something_else_is_not_taken():
    from lawlean.annex.tables import _outer_units

    cell = {"r": 1, "c": 1, "role": "value", "literal": "4.2", "row_key": ["황산화물"],
            "value": {"type": "number", "value": "4.2", "unit": None}}
    _outer_units([{"block": 0, "section": "(금액단위: 원)", "cells": [cell]}], [{"t": "table"}])
    assert cell["value"]["unit"] is None and cell["context_missing"] == ["unit"]
    point = {"r": 1, "c": 1, "role": "value", "literal": "280 이상", "row_key": ["0.2"], "columns": ["입사각(도)", "10U"],
             "value": {"type": "number", "value": "280", "unit": None}}
    _outer_units([{"block": 0, "cells": [point]}], [{"t": "table"}])
    assert point["value"]["unit"] is None
    drawing = _units_of([["5", "-", "0"]], "(단위: 밀리미터)")
    assert all(u is None for _, u, _, _ in drawing)


def test_a_footnote_mark_glued_to_a_figure_is_cut_only_where_the_text_shows_it():
    from lawlean.annex.context import footnote_marks

    cells = [{"r": i, "c": 1, "role": "value", "literal": x, "value": None}
             for i, x in enumerate(["450", "4502", "1,9001", "1,9001,3", "3756"])]
    note = [{"t": "p", "text": "주) 1. 줄일 수 있다. 2. 적용한다. 6. 그러하지 아니하다."}]
    footnote_marks([{"cells": cells}], note)
    assert [(c["value"] or {}).get("value") for c in cells[1:3]] == ["450", "1900"]
    assert cells[1]["footnotes"] == ["2"] and "footnotes" not in cells[3]
    assert cells[4]["value"] is None


def test_a_head_count_with_its_posts_is_the_count_only_where_they_add_up():
    from lawlean.annex.context import headcounts

    cells = [{"role": "value", "literal": x, "value": None} for x in
             ["8명 (4급 1명, 5급 3명, 6급 4명)", "5명 (4급 1명, 5급 3명)", "1명 (30명 초과 시 1명 추가)"]]
    headcounts([{"cells": cells}])
    assert [(c["value"] or {}).get("value") for c in cells] == ["8", None, None]


def test_conditions_under_one_heading_are_its_second_line():
    from lawlean.annex.tables import _splits_heading

    tbl = {"rows": [["면적", "방사밀도", "방사밀도"], ["면적", "인화점 38℃ 미만", "인화점 38℃ 이상"], ["279 미만", "16.3", "12.2"]],
           "anchor": [[True, True, False], [False, True, True], [True, True, True]]}
    assert _splits_heading(tbl, [0, 1, 2], 1)
    tbl["anchor"][1][0] = True
    assert not _splits_heading(tbl, [0, 1, 2], 1)


def test_lines_under_one_key_take_the_name_that_parts_them():
    from lawlean.annex.context import names_beside

    cells = [{"r": 1, "c": c, "part": p, "role": "value", "literal": x, "value": None, "row_key": ["강선총"]}
             for p, line in enumerate([("22호", "100"), ("30호", "300")]) for c, x in enumerate(line, 1)]
    names_beside([{"cells": cells}])
    assert [c["row_key"] for c in cells if c["c"] == 2] == [["강선총", "22호"], ["강선총", "30호"]]
    # another major's subjects beside them: the lists are parallel, and no name of one is a key of the other
    cells = [{"r": 1, "c": c, "part": p, "role": "value", "literal": x, "value": None, "row_key": ["과목"]}
             for p, line in enumerate([("1. 민법", "1. 상법"), ("2. 형법", "2. 세법")]) for c, x in enumerate(line, 1)]
    names_beside([{"cells": cells}])
    assert all(c["row_key"] == ["과목"] for c in cells)


def test_a_half_whose_left_half_is_merged_from_above_keeps_its_own_key():
    from lawlean.annex.context import side_halves

    def cell(r, c, literal, role, key, part=None):
        return {"r": r, "c": c, "role": role, "literal": literal, "value": None, "row_key": key, "part": part,
                "columns": [["관서", "번호"][c % 2]]}

    cells = [cell(1, 0, "가 등기소", "key", ["가 등기소"]), cell(1, 1, "1101", "value", ["가 등기소"]),
             cell(1, 2, "나 등기소", "key", ["나 등기소"]), cell(1, 3, "2001", "value", ["나 등기소"]),
             cell(2, 2, "다 등기소", "value", ["가 등기소"]), cell(2, 3, "2046", "value", ["가 등기소"])]
    side_halves([{"cells": cells}])
    assert cells[4]["role"] == "key" and cells[5]["row_key"] == ["다 등기소"]


def test_a_header_under_its_own_unit_line_replaces_the_one_before():
    from lawlean.annex.tables import _declared_head

    rows = [["(금액단위: 원)"] * 4, ["구분", "부과금액", "지역별 계수", "지역별 계수"], ["구분", "부과금액", "Ⅰ 지역", "Ⅱ 지역"],
            ["먼지", "770", "2", "1"]]
    anchor = [[True, False, False, False], [True, True, True, False], [False, False, True, True], [True] * 4]
    assert _declared_head({"rows": rows, "anchor": anchor}, [1, 2, 3]) == 2
    assert _declared_head({"rows": rows[1:], "anchor": anchor[1:]}, [0, 1, 2]) == 0


def test_a_line_of_figures_alone_is_a_line_of_dimensions():
    from lawlean.annex.tables import _figures_only

    block = {"rows": [["5", "10", "24.5", ""], ["50", "M B", "-", "0"], ["", "3.5㎝", "4.5", "8.3㎝"]]}
    assert [_figures_only(block, r) for r in range(3)] == [True, False, True]


def test_a_right_half_keyed_by_a_bracket_still_says_what_the_bracket_counts():
    from lawlean.annex.context import side_halves

    names = ["매출액(백만원)", "금액", "매출액(백만원)", "금액"]
    cells = [{"r": 1, "c": c, "role": "key" if c % 2 == 0 else "value", "literal": x, "value": {"type": "money"} if c % 2 else None,
              "row_key": ["100 이하"], "row_key_of": ["매출액(백만원)"], "columns": [names[c]]}
             for c, x in enumerate(["100 이하", "60", "100 초과 200 이하", "620"])]
    side_halves([{"cells": cells}])
    assert cells[3]["row_key"] == ["100 초과 200 이하"] and cells[3]["row_key_of"] == ["매출액(백만원)"]
    assert cells[2]["role"] == "key" and "row_key_of" not in cells[2]                  # a key cell carries none

