# SPDX-License-Identifier: Apache-2.0
"""Header levels, stacked rows and layout tables, on small constructed tables."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]

from lawlean.annex import build, readers, tables, values  # noqa: E402


def grid(cells, paras=None):
    """cells: (row, column, rowspan, colspan, text)."""
    rows, anchor = readers._grid(cells)
    return {"t": "tbl", "rows": rows, "anchor": anchor, **({"paras": paras} if paras else {})}


def plain(*rows):
    return grid([(i, j, 1, 1, c) for i, r in enumerate(rows) for j, c in enumerate(r)])


def lookup(typed, row, column, section=None):
    """The value cells that answer a row key and a column path (and a section title when given)."""
    return [c["value"] for t in typed["tables"] if section is None or t["section"] == section for c in t["cells"]
            if c["role"] == "value" and c["value"] and c["row_key"][-len(row):] == row and c["columns"] == column]


def days():
    return grid([(0, 0, 2, 2, "구분"), (0, 2, 1, 3, "가입기간"), (1, 2, 1, 1, "1년 미만"), (1, 3, 1, 1, "1년 이상 3년 미만"),
                 (1, 4, 1, 1, "3년 이상"), (2, 0, 2, 1, "나이"), (2, 1, 1, 1, "50세 미만"), (2, 2, 1, 1, "120일"),
                 (2, 3, 1, 1, "150일"), (2, 4, 1, 1, "180일"), (3, 1, 1, 1, "50세 이상"), (3, 2, 1, 1, "121일"),
                 (3, 3, 1, 1, "181일"), (3, 4, 1, 1, "211일")])


def test_a_row_of_brackets_under_a_merged_header_is_a_second_header_level():
    typed = tables.type_annex([days()])
    (part,) = typed["tables"]
    assert part["header_rows"] == [0, 1] and part["key_columns"] == [0, 1]
    assert [v["value"] for v in lookup(typed, ["50세 이상"], ["가입기간", "1년 이상 3년 미만"])] == ["181"]
    assert not any(c["role"] == "value" and "세" in c["literal"] for c in part["cells"])


def test_a_data_row_of_limits_stays_data():
    # the same shape, but the cells below are limits too: nothing says the first row is a header
    typed = tables.type_annex([grid([(0, 0, 2, 1, "항목"), (0, 1, 1, 2, "배출 기준"), (1, 1, 1, 1, "30 이하"), (1, 2, 1, 1, "40 이하"),
                                     (2, 0, 1, 1, "나"), (2, 1, 1, 1, "50 이하"), (2, 2, 1, 1, "60 이하")])])
    (part,) = typed["tables"]
    assert part["header_rows"] == [0]


def stacked(**change):
    paras = {"2,0": ["1", "2", "3"], "2,1": ["20 이하", "20 초과 30 이하", "30 초과"], "2,2": ["5", "8", "10"], **change}
    rows = [["등급", "매출액(단위: 백만원)", "금액 (단위: 만원)"], ["", "", ""], [" ".join(paras[f"2,{j}"]) for j in range(3)]]
    return dict(plain(*rows), paras={k: v for k, v in paras.items() if len(v) > 1})


def test_parallel_paragraphs_are_unstacked_and_marked():
    typed = tables.type_annex([stacked()])
    (part,) = typed["tables"]
    assert [v["value"] for v in lookup(typed, ["2"], ["금액 (단위: 만원)"])] == ["80000"]
    assert part["header_rows"] == [0]                       # the blank row did not cut the header off
    (mark,) = part["unstacked"]
    assert mark["row"] == 2 and mark["parts"] == 3 and mark["original"][0] == "1 2 3"
    cell = next(c for c in part["cells"] if c["literal"] == "10")
    assert (cell["r"], cell["part"], cell["rs"]) == (2, 2, 1)


def test_rows_whose_parts_do_not_match_stay_whole():
    for change in ({"2,2": ["5", "8"]}, {"2,2": ["5"]}, {"2,2": ["5", "가", "10"]}):
        block = stacked(**change)
        assert tables.unstack(block)[2] == {}
    assert tables.unstack(dict(plain(["10만원 이상 50만원 미만", "1 2"]), paras={"0,0": ["10만원 이상", "50만원 미만"]}))[2] == {}


def test_a_wrapped_label_stays_whole_and_a_numbered_list_is_cut_at_its_numbers():
    assert tables._label_parts(["토플", "(TOEFL)"], 2) is None
    assert tables._label_parts(["일", "반", "행"], 3) is None
    assert tables._label_parts(["법 제58조", "제4항제7호"], 2) is None
    assert tables._label_parts(["다. 버린 경우", "1) 사업장", "폐기물", "2) 그 밖의 것"], 2) == \
        ["다. 버린 경우 1) 사업장 폐기물", "다. 버린 경우 2) 그 밖의 것"]
    assert tables._label_parts(["가. 삭제", "나. 갑", "다. 을"], 2) == ["나. 갑", "다. 을"]
    assert tables._label_parts(["가. 갑", "나. 을", "다. 병"], 2) is None
    assert tables._label_parts(["형사법", "청원경찰법"], 2) == ["형사법", "청원경찰법"]


def test_one_header_row_of_two_groups_gives_no_key_span():
    head = [["갑 사업", "갑 사업", "을 사업", "을 사업"]]
    assert tables._key_span(head, 4, []) == 1
    assert tables._key_span([["구분", "구분", "금액", "비고"]], 4, []) == 2


def test_a_layout_table_gives_general_rules_sections_and_their_own_headers():
    long = ["■ 시험령 [별표 1] <개정 2020. 1. 1.>", "영업정지를 갈음하는 과징금의 산정기준(제3조 관련)", "1. 일반기준",
            "가. 영업정지 1개월은 30일로 한다.", "2. 과징금 기준"]
    block = grid([(0, 0, 1, 2, " ".join(long)), (1, 0, 1, 2, "가. 판매업"), (2, 0, 1, 1, "등급"), (2, 1, 1, 1, "금액 (단위: 만원)"),
                  (3, 0, 1, 1, "1"), (3, 1, 1, 1, "5"), (4, 0, 1, 2, "나. 제조업"), (5, 0, 1, 1, "등급"),
                  (5, 1, 1, 1, "과징금으로 내야 하는 금액 (단위: 만원)"), (6, 0, 1, 1, "1"), (6, 1, 1, 1, "12")], {"0,0": long})
    typed = tables.type_annex([block])
    assert [t["section"] for t in typed["tables"]] == ["가. 판매업", "나. 제조업"]
    assert [t["header_rows"] for t in typed["tables"]] == [[2], [5]]
    (rule,) = typed["general_rules"]
    assert rule["text"].startswith("1. 일반기준") and "30일" in rule["text"] and "과징금 기준" not in rule["text"]
    assert [v["value"] for v in lookup(typed, ["1"], ["과징금으로 내야 하는 금액 (단위: 만원)"], "나. 제조업")] == ["120000"]


def test_the_reader_keeps_the_paragraphs_of_a_cell():
    assert readers._paras([(0, 0, ["1", "2"]), (0, 1, ["가"]), (0, 2, ["a\nb"])], [["1 2", "가", "a\nb"]]) == \
        {"0,0": ["1", "2"], "0,2": ["a", "b"]}


def merged(rows):
    """A grid with no merged cell but those given as None (continuing the cell to the left or above)."""
    cells = []
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            if text is None:
                continue
            cs = 1
            while j + cs < len(row) and row[j + cs] is None:
                cs += 1
            cells.append((i, j, 1, cs, text))
    return grid(cells)


def row_keys(typed):
    return [c["row_key"] for t in typed["tables"] for c in t["cells"] if c["role"] == "value"]


def test_a_sub_item_row_carries_the_items_above_it():
    typed = tables.type_annex([merged([["위반행위", "금액"], ["가. 갑", ""], ["1) 큰 것", "150만원"],
                                      ["2) 작은 것", "130만원"], ["나. 을", "10만원"]])])
    assert row_keys(typed) == [["가. 갑", "1) 큰 것"], ["가. 갑", "2) 작은 것"], ["나. 을"]]


def test_brackets_beside_the_key_under_one_header_are_keys_but_limits_are_values():
    def table(a, b):
        return merged([["종류", "구분", None, "수수료"], ["최초", "종업원", a, "6만원"], ["최초", "종업원", b, "8만원"]])
    keyed = tables.type_annex([table("10명 미만", "10명 이상")])
    assert row_keys(keyed) == [["최초", "종업원", "10명 미만"], ["최초", "종업원", "10명 이상"]]
    limits = tables.type_annex([table("10명 이내", "21명 이내")])
    assert len(row_keys(limits)) == 4


def test_a_header_row_alone_above_a_group_label_heads_the_group():
    typed = tables.type_annex([merged([["용도", "기준"], ["가. 콘크리트용", None], ["(1) 무광", "35 이하"],
                                      ["(2) 광택", "70 이하"]])])
    assert [t["header"] for t in typed["tables"]] == [[["용도", "기준"]]]
    assert [c["columns"] for c in typed["tables"][0]["cells"] if c["role"] == "value"] == [["기준"], ["기준"]]


def test_a_long_cell_is_not_a_column_name_and_a_blank_form_is_doubted():
    long = "교육학개론, " * 12
    typed = tables.type_annex([merged([["기본 교과목", long], ["학점", "8과목 이상"]])])
    assert typed["tables"][0]["header_rows"] == []
    form = tables.type_annex([merged([["", "신고확인증", ""], ["", "준수사항", ""], ["", "", ""]])])
    assert all("drawing_or_form" in t.get("doubt", []) for t in form["tables"])


def test_a_merged_value_cell_covers_every_row_and_column_under_it():
    typed = tables.type_annex([merged([["위반행위", "1차", "2차"], ["가. 갑", "300만원", None], ["나. 을", "10만원", "20만원"]])])
    cell = next(c for c in typed["tables"][0]["cells"] if c["literal"] == "300만원")
    assert cell["columns_covered"] == [["1차"], ["2차"]]
    tall = tables.type_annex([grid([(0, 0, 1, 1, "위반행위"), (0, 1, 1, 1, "금액"), (1, 0, 1, 1, "가. 갑"), (1, 1, 2, 1, "5만원"),
                                    (2, 0, 1, 1, "나. 을")])])
    cell = next(c for c in tall["tables"][0]["cells"] if c["literal"] == "5만원")
    assert cell["row_keys_covered"] == [["가. 갑"], ["나. 을"]]


def test_a_header_naming_a_suspension_over_amounts_is_a_header():
    typed = tables.type_annex([merged([["구분", "운용정지 1일"], ["방송국", "167,000원"], ["그 밖", "67,000원"]])])
    assert typed["tables"][0]["header_rows"] == [0]


def test_ranges_joined_by_a_tilde_and_a_value_with_its_allowed_span():
    r = values.parse("5억원 초과 ∼ 10억원 이하")
    assert r["type"] == "range" and r["lower"]["value"] == "500000000" and r["upper"]["value"] == "1000000000"
    d = values.parse("40년 (30년∼50년)")
    assert (d["type"], d["value"], d["allowed"]) == ("duration", "40", {"lower": "30", "upper": "50"})
    assert values.parse("40년 (30개월∼50년)") is None


def test_a_title_beside_a_unit_is_a_caption_and_a_cut_table_keeps_its_header():
    first = merged([["1. 개별기준", None, "(단위: 만원)"], ["위반행위", "근거", "과징금"], ["가. 갑", "법 제1조", "180"]])
    second = merged([["나. 을", "법 제2조", "360"]])
    typed = tables.type_annex([first, {"t": "p", "text": ""}, second])
    a, b = typed["tables"]
    assert a["header"] == [["위반행위", "근거", "과징금"]] and b["header"] == a["header"] and b["header_inherited"]
    assert [c["value"]["value"] for c in a["cells"] if c["role"] == "value"] == ["1800000"]
    after_text = tables.type_annex([first, {"t": "p", "text": "2. 다른 표"}, second])
    assert after_text["tables"][1]["header"] == []


def test_an_unnumbered_mention_is_the_laws_only_annex():
    assert build.names_the_only_annex("과태료의 부과기준은 별표와 같다.")
    assert not build.names_the_only_annex("부담비율은 「보조금법 시행령」 별표 1에서 정한다.")
    assert not build.names_the_only_annex("별지 서식 및 「건축법」 별표에 따른다.")


def values_of(typed):
    return [c for t in typed["tables"] for c in t["cells"] if c["role"] == "value"]


def test_numbers_of_a_formula_drawn_in_cells_are_left_untyped():
    typed = tables.type_annex([merged([["방법", "F", "×", "값"], ["단리: R=", "F", "×", "24"], ["", "P", "", "n+1"],
                                      ["기타", "", "", "5"]])])
    cell = next(c for c in values_of(typed) if c["literal"] == "24")
    assert cell["value"] is None and cell["doubt"] == "formula_fragment"
    assert next(c for c in values_of(typed) if c["literal"] == "5")["value"]
    marks = tables.type_annex([merged([["구분", "가", "나"], ["갑", "○", "3"], ["을", "×", "5"]])])
    assert all(c["value"] for c in values_of(marks) if c["literal"] in ("3", "5"))
    ticks = tables.type_annex([merged([["형식", "표시", "출력"], ["H1", "×", "55"], ["H2", "×", "60"], ["H3", "×", "65"]])])
    assert all(c["value"] for c in values_of(ticks) if c["literal"] != "×")
    eq = "⟦equation: {130} over {x}⟧"
    drawn = tables.type_annex([merged([["등급", "식", "값"], ["Ⅲ", eq, "70"], ["Ⅳ", "설명이 긴 칸으로 " + eq + " 을 쓴다", "15"]])])
    got = {c["literal"]: c.get("doubt") for c in values_of(drawn)}
    assert got["70"] == "equation_object" and got["15"] is None


def test_a_row_numbering_violations_is_a_header():
    typed = tables.type_annex([merged([["위반행위", "과태료(만원)", None, None], ["위반행위", "1회", "2회", "3회 이상"],
                                      ["가. 갑", "500", "750", "1,000"]])])
    assert [c["columns"][-1] for c in values_of(typed)] == ["1회", "2회", "3회 이상"]
    assert not tables._count_header(["점검", "2회", "1회"])


def test_a_parent_item_in_a_later_key_column_is_kept():
    typed = tables.type_annex([grid([(0, 0, 1, 1, "분야"), (0, 1, 1, 1, "대상"), (0, 2, 1, 1, "수수료"), (1, 0, 2, 1, "가. 자동차"),
                                     (1, 1, 1, 1, "1) 배출가스"), (1, 2, 1, 1, ""), (2, 1, 1, 1, "가) 동력계"),
                                     (2, 2, 1, 1, "765,000")])])
    assert values_of(typed)[-1]["row_key"] == ["가. 자동차", "1) 배출가스", "가) 동력계"]


def test_a_range_says_whether_it_picks_the_row_or_is_the_answer():
    fee = tables.type_annex([merged([["등급", "매출액", "금액"], ["1", "10억원 이하", "10만원"], ["2", "10억원 초과", "20만원"]])])
    assert {c["range_as"] for c in values_of(fee) if "range_as" in c} == {"condition"}
    rate = tables.type_annex([merged([["중대성", "부과기준율"], ["중대", "1% ~ 2%"], ["보통", "0.5% ~ 1%"]])])
    assert {c["range_as"] for c in values_of(rate)} == {"answer"}


def caption(text, width, row):
    return (row, 0, 1, width, text)


def two_tables(second):
    """A headed table, a caption across the whole width, then rows without a header of their own."""
    cells = [(0, 0, 1, 1, "위반행위"), (0, 1, 1, 2, "근거 법조문"), (0, 3, 1, 1, "과징금(만원)"), (1, 0, 1, 1, "가. 갑"),
             (1, 1, 1, 2, "법 제1조"), (1, 3, 1, 1, "100"), caption("2) 그 밖의 위반 (단위: 만원)", 4, 2)]
    for i, row in enumerate(second):
        cells += [(3 + i, j, 1, span, text) for j, span, text in row]
    return tables.type_annex([grid(cells)])["tables"]


def test_an_earlier_header_names_only_columns_of_the_same_shape():
    same = two_tables([[(0, 1, "나. 을"), (1, 2, "법 제2조"), (3, 1, "200")]])[-1]
    assert same["header_inherited"] and [c["columns"] for c in same["cells"]][-1] == ["과징금(만원)"]
    across = two_tables([[(0, 2, "나. 을"), (2, 1, "5"), (3, 1, "200")]])[-1]     # a cell from one name into the next
    assert "header_mismatch" in across["doubt"] and not across["header_inherited"]
    assert all(c["columns"] == [] for c in across["cells"])
    more = two_tables([[(0, 1, "나. 을"), (1, 1, "300"), (2, 1, "400"), (3, 1, "200")]])[-1]  # two cells under one name
    assert "header_mismatch" in more["doubt"]


def test_a_row_of_brackets_after_a_caption_is_a_header_of_its_own():
    part = two_tables([[(0, 1, "전년도 생산량 석탄 등급별 발열량"), (1, 1, "15만톤 미만"), (2, 2, "15만톤 이상")],
                       [(0, 1, "가) 100㎉ 이하"), (1, 1, "100"), (2, 2, "200")]])[-1]
    assert part["header_rows"] == [3] and not part["header_inherited"] and "doubt" not in part
    assert [c["columns"] for c in part["cells"] if c["role"] == "value"] == [["15만톤 미만"], ["15만톤 이상"]]


def test_a_second_level_of_suspension_lengths_is_a_header():
    typed = tables.type_annex([grid([(0, 0, 2, 1, "위반행위"), (0, 1, 1, 2, "과징금"), (1, 1, 1, 1, "영업정지 1개월"),
                                     (1, 2, 1, 1, "영업정지 3개월"), (2, 0, 1, 1, "가. 갑"),
                                     (2, 1, 1, 1, "매출액의 100분의 2"), (2, 2, 1, 1, "매출액의 100분의 3")])])
    assert typed["tables"][0]["header_rows"] == [0, 1]


def test_columns_before_a_named_group_are_keys():
    head = [(0, 0, 2, 1, "시·도"), (0, 1, 2, 1, "시·군"), (0, 2, 1, 2, "지역 및 등급"), (1, 2, 1, 1, "가지역"),
            (1, 3, 1, 1, "나지역")]
    body = [(2, 0, 1, 1, "강원도"), (2, 1, 1, 1, "태백시"), (2, 2, 1, 1, ""), (2, 3, 1, 1, "태백등기소")]
    (part,) = tables.type_annex([grid(head + body)])["tables"]
    assert part["key_columns"] == [0, 1] and part["cells"][-1]["row_key"] == ["강원도", "태백시"]


def test_numbering_shows_that_a_second_column_names_rows():
    (part,) = tables.type_annex([plain(["구분", "대상자", "인정기준"], ["1. 연금", "가. 자녀", "인정"],
                                       ["2. 급여", "나. 부모", "불인정"])])["tables"]
    assert part["key_columns"] == [0, 1]


def test_a_blank_key_takes_the_label_above_when_the_list_goes_on():
    (part,) = tables.type_annex([plain(["구분", "지급대상", "지급액"], ["1. 기술", "1) 갑", "월 100원"],
                                       ["", "2) 을", "월 200원"], ["", "1) 병", "월 300원"])])["tables"]
    keys = [c["row_key"] for c in part["cells"] if c["c"] == 2 and c["role"] == "value"]
    assert keys == [["1. 기술", "1) 갑"], ["1. 기술", "2) 을"], ["1) 병"]]


def value_cells(*rows):
    return [c for t in tables.type_annex([plain(*rows)])["tables"] for c in t["cells"] if c["role"] == "value"]


def test_a_multiple_of_a_named_base_is_typed_and_prose_is_not():
    got = values.parse_expression("도서 정가(비매 자료인 경우에는 발행 원가)의 6배")
    assert got["type"] == "product" and got["factor"] == "6" and got["cap"] is None
    got = values.parse_expression("5,000만원의 범위에서 해당 우편요금의 2배 이하의 금액")
    assert (got["factor"], got["cap"], got["at_most"]) == ("2", "50000000", True)
    assert values.parse_expression("요양급여비용 총액 × 20/100")["factor"] == "0.2"
    for no in ("500만원과 매출액의 2배 중 큰 금액", "총액 - 기준액의 2배", "인원의 2배", "가격의 2배를 넘지 않도록 장관이 정한다"):
        assert values.parse_expression(no) is None


def test_amounts_per_thing_excess_rates_shares_periods_and_capped_cost():
    got = values.parse_expression("위반 건수에 50만원을 곱한 금액과 500만원 중 큰 금액(2천만원을 한도로 한다)")
    assert (got["factor"], got["floor"], got["cap"]) == ("500000", "5000000", "20000000")
    got = values.parse_expression("500만원 + [(수익액 - 1천만원) × 0.2]")
    assert (got["base"], got["over"], got["factor"]) == ("5000000", "10000000", "0.2")
    assert [x["rate"] for x in values.parse_expression("가) 국고 70% 나) 지방비 30%")["shares"]] == ["70", "30"]
    assert values.parse_expression("국고 70% 지방비 20%") is None
    got = values.parse_expression("다음 연도 2월 18일부터 2월 말일까지")
    assert got["from"] == {"year_after": 1, "month": 2, "day": 18} and got["to"]["day"] == "end"
    assert values.parse_expression("실비(상한액: 160)")["cap"] == "160"


def test_up_to_is_a_bound_of_money_only():
    assert values.parse("750,000원까지")["upper"]["closed"] is True
    assert values.parse("매월 10일까지") is None


def test_a_computed_value_is_typed_only_in_value_cells():
    got = value_cells(["등급", "과태료"], ["가", "정가의 6배"])
    assert got[0]["value"]["type"] == "product"
    (part,) = tables.type_annex([plain(["수수료", "최저 수수료"], ["매각금액 x 2.6%", "30만원"])])["tables"]
    assert part["key_columns"] == [] and [c["value"]["type"] for c in part["cells"] if c["role"] == "value"] == ["product", "money"]


def test_grades_written_one_a_line_split_their_row():
    assert tables._label_parts(["가", "나", "다", "라"], 4) == ["가", "나", "다", "라"]
    assert tables._label_parts(["비", "고"], 2) is None


def test_a_header_that_comes_again_names_the_rows_below_it():
    parts = tables.type_annex([plain(["계급", "중사", "상사"], ["봉급액", "208,280", "213,490"], ["계급", "중령", "대령"],
                                     ["봉급액", "349,280", "373,480"])])["tables"]
    assert [[c["columns"] for c in p["cells"] if c["role"] == "value"] for p in parts] == [[["중사"], ["상사"]], [["중령"], ["대령"]]]


def test_items_after_the_first_alphabet_are_still_numbered():
    typed = tables.type_annex([plain(["위반행위", "과태료(만원)"], ["코. 갑", ""], ["1) 을", "100"], ["2) 병", "200"])])
    assert [c["row_key"] for c in values_of(typed)][-1] == ["코. 갑", "2) 병"]


def test_a_table_giving_the_amount_first_has_its_brackets_as_keys():
    head = [(0, 0, 1, 1, "업무정지 1일에 해당하는 과징금의 금액(단위: 만원)"), (0, 1, 1, 2, "총매출금액(단위: 백만원)")]
    body = [(1 + i, j, 1, 1, c) for i, r in enumerate([("0.7", "", "20 미만"), ("2.2", "20 이상", "50 미만"),
                                                       ("3.8", "50 이상", "")]) for j, c in enumerate(r)]
    (part,) = tables.type_annex([grid(head + body)])["tables"]
    got = [(c["value"]["value"], c["row_key"]) for c in part["cells"] if c["role"] == "value"]
    assert part["key_columns"] == [1, 2]
    assert got == [("7000", ["20 미만"]), ("22000", ["20 이상", "50 미만"]), ("38000", ["50 이상"])]
    (other,) = tables.type_annex([plain(["등급(단위: 만원)", "매출액"], ["1", "20 미만"], ["2", "20 이상"], ["3", "50 이상"])])["tables"]
    assert other["key_columns"] == [0]                              # the first column names no amount


def test_a_sanction_with_its_period_and_alternatives():
    assert values.parse("영업정지 1월")["period"] == [{"value": "1", "unit": "개월"}]
    assert values.parse("운영중단 10일")["action"] == "운영중단"
    assert values.parse("지정ㆍ등록 취소")["type"] == "action"
    got = values.parse_expression("1개월의 운항정지 또는 6개월간 유류세 보조금 지급정지")
    assert got["type"] == "alternatives" and [x["action"] for x in got["options"]] == ["운항정지", "유류세보조금지급정지"]
    assert values.parse_expression("영업정지 6월 또는 영업폐쇄")["type"] == "alternatives"
    assert values.parse_expression("경고 또는 시설을 고치게 함") is None
    assert values.parse_expression("허가취소 또는 폐쇄 조업정지 30일") is None


def test_an_amount_per_named_thing_and_a_capped_amount_per_count():
    got = values.parse_expression("1일 과징금 금액: 생산능력(수입량) 1톤당 1,500원")
    assert (got["type"], got["factor"], got["of"]) == ("per_unit", "1500", "생산능력(수입량) (톤)")
    got = values.parse_expression("300만원 한도에서 통지하지 않은 자동차 1대당 3천원")
    assert (got["factor"], got["cap"]) == ("3000", "3000000")
    assert values.parse_expression("2천만원 한도에서 지급을 거부한 금액의 2배에 해당하는 금액")["cap"] == "20000000"
    assert values.parse_expression("매출액의 2/100")["factor"] == "0.02"
    assert values.parse_expression("1일 과징금 금액: 생산능력 1톤당 15,000원. 다만, 곡물류는 1톤당 750원") is None
    assert values.parse_expression("100톤 초과 1톤당 500원") is None
    assert values.parse("1GB당 10원")["per"] == "1GB"


def test_a_stepped_fine_splits_from_its_first_days():
    line = "1만원에 11일째부터 계산하여 1일마다 4천원을 더한 금액. 다만, 과태료의 총액은 자동차 1대당 60만원을 넘지 못한다."
    got = values.parse_expression(line)
    assert (got["type"], got["base"], got["from_day"], got["per_day"], got["cap"]) == \
        ("stepped", "10000", 11, "4000", "600000")
    block = grid([(0, 0, 1, 1, "위반행위"), (0, 1, 1, 1, "과태료"), (1, 0, 1, 1, "1) 자동차 가) 10일 이내 나) 10일 초과"),
                  (1, 1, 1, 1, "1만원 " + line)],
                 {"1,0": ["1) 자동차", "가) 10일 이내", "나) 10일 초과"], "1,1": ["1만원", line]})
    got = [c["value"]["type"] for t in tables.type_annex([block])["tables"] for c in t["cells"] if c["role"] == "value"]
    assert got == ["money", "stepped"]


def test_wrapped_sanction_lines_are_rejoined_and_split_with_their_items():
    assert tables._rejoined(["영업정지", "180일", "경고"]) == ["영업정지 180일", "경고"]
    items = ["1. 기준 미달", "가. 선박", "나. 자본금"]
    block = grid([(0, 0, 1, 1, "위반사항"), (0, 1, 1, 1, "1차위반"), (1, 0, 1, 1, " ".join(items)),
                  (1, 1, 1, 1, "영업정지 90일 등록취소")], {"1,0": items, "1,1": ["영업정지", "90일", "등록취소"]})
    cells = [c for t in tables.type_annex([block])["tables"] for c in t["cells"] if c["role"] == "value"]
    assert [c["value"]["type"] for c in cells] == ["suspension", "action"]


def test_rates_of_sales_are_values_and_not_row_keys():
    (part,) = tables.type_annex([plain(["위반행위", "1차 위반", "2차 위반"], ["가. 갑", "매출액의 2/100", "500만원"],
                                       ["나. 을", "-", "매출액의 3/100"])])["tables"]
    assert part["key_columns"] == [0]


def test_general_rules_headed_by_a_letter_inside_one_cell():
    text = ["1. 법 제45조에 따른 영업정지나 등록취소의 처분 기준은 다음 각 목과 같다", "가. 일반기준", "(1) 감경할 수 있다."]
    block = grid([(0, 0, 1, 2, " ".join(text)), (1, 0, 1, 1, "위반사항"), (1, 1, 1, 1, "처분"), (2, 0, 1, 1, "갑"),
                  (2, 1, 1, 1, "경고")], {"0,0": text})
    got = tables.type_annex([block])["general_rules"]
    assert any("감경" in e["text"] and e["rules"] == ["mitigation"] for e in got)


def test_lines_of_a_cell_stay_as_they_are_unless_rejoining_leaves_only_values():
    lines = ["해당 품목제조업무정지 1개월 또는", "업무정지", "7일"]
    assert tables._rejoined(lines) == lines


def test_a_column_of_charges_per_unit_does_not_stop_the_split_of_the_others():
    items = ["가. 전산자료", "1) 1GB 미만", "2) 1GB 이상 100GB 미만", "3) 100GB 이상"]
    rates = ["1GB당 10원", "1GB당 20원"]
    block = grid([(0, 0, 1, 1, "구분"), (0, 1, 1, 1, "기본수수료"), (0, 2, 1, 1, "가산수수료"),
                  (1, 0, 1, 1, " ".join(items)), (1, 1, 1, 1, "1,800원 1,810원 2,800원"), (1, 2, 1, 1, " ".join(rates))],
                 {"1,0": items, "1,1": ["1,800원", "1,810원", "2,800원"], "1,2": rates})
    got = [c["value"]["value"] for t in tables.type_annex([block])["tables"] for c in t["cells"]
           if c["role"] == "value" and c["c"] == 1]
    assert got == ["1800", "1810", "2800"]


def test_a_fraction_is_a_given_only_in_a_column_of_rates():
    head = ["1일 평균수입금액", "부과 비율", "1일당 부과금액"]
    (part,) = tables.type_annex([plain(head, ["15억원 이하", "1/500", "1일 평균수입금액 × 1/500"],
                                       ["30억원 초과", "1/1,000", "1일 평균수입금액 × 1/1,000"])])["tables"]
    assert part["key_columns"] == [0]
    assert values.parse("등록취소 영업폐쇄")["type"] == "action"


def test_two_measures_in_one_cell_are_a_choice_both_at_once_or_left_untyped():
    assert values.parse("경고 영업정지 10일") is None                    # two lines run together: which is meant is not told
    assert values.parse_expression("경고 영업정지 10일") is None
    got = values.parse_expression("자격취소 또는 자격정지 6개월")
    assert [o["type"] for o in got["options"]] == ["action", "suspension"]
    assert values.parse_expression("개선명령 및 사용정지 2일")["type"] == "combined"
    assert values.parse("면허 또는 자격정지 1개월")["type"] == "suspension"     # one suspension of either
    got = values.parse_expression("상담소 업무의 폐지 또는 보호시설의 인가취소")
    assert got["type"] == "alternatives" and got["options"][0]["value"] == "상담소업무의폐지"
    assert values.parse("제조업 (수입업) 허가취소")["type"] == "action"
    assert values.parse("효력정지(180일)")["period"] == [{"value": "180", "unit": "일"}]


def test_a_bracket_without_its_unit_is_read_in_the_declared_won():
    assert values.range_in_won("1억 초과 〜 2억 이하")["upper"]["value"] == "200000000"
    assert values.range_in_won("10명 이하") is None
    (part,) = tables.type_annex([plain(["연간매출액(단위: 원)", "1일 과징금(단위: 원)"], ["1억 이하", "23,000"],
                                       ["1억 초과 〜 2억 이하", "68,000"])])["tables"]
    assert [c["value"]["type"] for c in part["cells"] if c["role"] == "key"] == ["range", "range"]


def test_a_later_item_does_not_carry_its_sibling_in_the_parent_label():
    cell = ["바. 진열한 때", "1) 제작한 때"]
    block = grid([(0, 0, 1, 1, "위반행위"), (0, 1, 1, 1, "1차"), (1, 0, 1, 1, " ".join(cell)), (1, 1, 1, 1, "영업정지 3월"),
                  (2, 0, 1, 1, "2) 유통한 때"), (2, 1, 1, 1, "영업정지 1월")], {"1,0": cell})
    keys = [c["row_key"] for t in tables.type_annex([block])["tables"] for c in t["cells"] if c["role"] == "value"]
    assert keys[1] == ["바. 진열한 때", "2) 유통한 때"]


def test_empty_lines_of_a_cell_say_which_brackets_its_values_stand_beside():
    places = readers._places([(0, 0, ["가", "1) 갑", "2) 을", "3) 병"]), (0, 1, ["", "1원", "2원", "3원"]),
                              (0, 2, ["", "", "4원", "5원"])], [["x", "y", "z"]])
    assert places == {"0,1": ["", "1원", "2원", "3원"], "0,2": ["", "", "4원", "5원"]}
    items = ["나. 자료", "1) 갑", "2) 을", "3) 병"]
    block = grid([(0, 0, 1, 1, "구분"), (0, 1, 1, 1, "수수료"), (0, 2, 1, 1, "가산"), (1, 0, 1, 1, " ".join(items)),
                  (1, 1, 1, 1, "1원 2원 3원"), (1, 2, 1, 1, "4원 5원")],
                 {"1,0": items, "1,1": ["1원", "2원", "3원"], "1,2": ["4원", "5원"]})
    block["places"] = {"1,1": ["", "1원", "2원", "3원"], "1,2": ["", "", "4원", "5원"]}
    got = [(c["c"], c.get("part"), c["literal"]) for t in tables.type_annex([block])["tables"] for c in t["cells"]
           if c["role"] == "value" and c["c"] == 2]
    assert got == [(2, 1, "4원"), (2, 2, "5원")]


def test_digit_strings_that_write_codes_are_not_quantities():
    def numbers(*rows):
        (part,) = tables.type_annex([plain(*rows)])["tables"]
        return [c["literal"] for c in part["cells"] if c["role"] != "header" and c["value"]]

    # the item numbers of a budget classification
    block = grid([(0, 0, 1, 4, "과목"), (0, 4, 2, 1, "인원"), (1, 0, 1, 2, "관"), (1, 2, 1, 2, "항"),
                  (2, 0, 1, 1, "11"), (2, 1, 1, 1, "사무비"), (2, 2, 1, 1, "111"), (2, 3, 1, 1, "급여"),
                  (2, 4, 1, 1, "7")])
    (part,) = tables.type_annex([block])["tables"]
    assert [c["literal"] for c in part["cells"] if c["role"] != "header" and c["value"]] == ["7"]
    # a column that writes a leading zero: rates without their point, codes
    assert numbers(["내용연수", "상각률"], ["2", "500"], ["42", "024"]) == ["2", "42"]
    assert numbers(["품목", "수량"], ["갑", "1,000"], ["을", "05"]) == ["1,000"]
    assert numbers(["품목", "수량"], ["갑", "0.5"], ["을", "0"]) == ["0.5", "0"]


def test_a_part_of_a_split_row_that_holds_only_its_bracket_stays_a_row():
    keys = ["1,000", "900", "800"]
    block = grid([(0, 0, 1, 1, "정체량"), (0, 1, 1, 1, "가"), (0, 2, 1, 1, "나"), (1, 0, 1, 1, " ".join(keys)),
                  (1, 1, 1, 1, "130 120"), (1, 2, 1, 1, "95 90")],
                 {"1,0": keys, "1,1": ["130", "120"], "1,2": ["95", "90"]})
    block["places"] = {"1,1": ["", "130", "120"], "1,2": ["", "95", "90"]}
    typed = tables.type_annex([block])
    assert [c["literal"] for t in typed["tables"] for c in t["cells"] if c["role"] == "key"] == keys
    assert all(t["section"] is None for t in typed["tables"]) and not typed["general_rules"] + typed["notes"]


def test_a_title_at_the_end_of_a_note_ends_at_the_next_item():
    def span(row, lines):
        return (row, 0, 1, 2, " ".join(lines))

    first = ["1. 인력과 장비의 기준은 다음 각 목과 같으며 지정을 받으려는 기관은 모두 갖추어야 한다. " * 2, "가. 기본 인력 및 장비"]
    second = ["나. 수탁하려는 사업장의 수에 따라 더 갖추어야 하는 인력과 장비", "인력은 다음의 구분에 따라 추가로 확보해야 한다. " * 3]
    block = grid([span(0, first), (1, 0, 1, 1, "인력"), (1, 1, 1, 1, "1명"), span(2, second), (3, 0, 1, 1, "장비"),
                  (3, 1, 1, 1, "2대")], {"0,0": first, "2,0": second})
    got = {c["literal"]: t["section"] for t in tables.type_annex([block])["tables"] for c in t["cells"]}
    assert got["1명"] == "가. 기본 인력 및 장비" and got["2대"] is None


def test_empty_lines_do_not_split_a_row_into_fewer_brackets_than_a_cell_lists():
    keys = ["9명까지", "10명 이상 29명 이하", "30명 이상"]
    block = grid([(0, 0, 1, 1, "근무인원"), (0, 1, 1, 1, "대장"), (0, 2, 1, 1, "반장"), (1, 0, 1, 1, " ".join(keys)),
                  (1, 1, 1, 1, "1명"), (1, 2, 1, 1, "1명 2명")],
                 {"1,0": keys, "1,2": ["1명", "2명"]})
    block["places"] = {"1,1": ["", "", "1명"], "1,2": ["", "1명", "2명"]}
    assert tables.unstack(block)[2] == {}


def test_a_numbered_sub_item_under_a_header_is_data_not_a_header():
    block = grid([(0, 0, 1, 1, "위반내용"), (0, 1, 1, 1, "처분내용"), (1, 0, 1, 1, "가. 갑"), (1, 1, 1, 1, "경고"),
                  (2, 0, 1, 2, "마. 사상자의 수가 다음에 해당하는 경우"), (3, 0, 1, 1, "1) 40명 이상"), (3, 1, 1, 1, "감차 (10대)"),
                  (4, 0, 1, 1, "2) 30명 이상"), (4, 1, 1, 1, "사업정지 30일")])
    typed = tables.type_annex([block])
    assert [v["action"] for v in lookup(typed, ["2) 30명 이상"], ["처분내용"])] == ["사업정지"]
