# SPDX-License-Identifier: Apache-2.0
"""Repairs of the typed tables: sanctions that last a time, two values in one cell, stepped charges, titles of nested
tables, merged cells cut off the header's columns, one amount for every violation count, and the words that say what a
bracket's rate is taken on. Each on a small constructed table, with a near miss."""
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]

from lawlean.annex import readers, tables, values  # noqa: E402
from test_annex_structure import grid, plain  # noqa: E402


def cells(typed, role="value"):
    return [c for t in typed["tables"] for c in t["cells"] if c["role"] == role]


def test_a_stop_a_ban_and_a_limit_with_a_period_are_suspensions():
    for text, action in (("사용중지 20일", "사용중지"), ("판매금지 6개월", "판매금지"), ("재정지원 제한 1년", "재정지원제한"),
                         ("6개월간 급여제공을 중지", "급여제공을중지")):
        got = values.parse(text) or values.parse_expression(text)
        assert got["type"] == "suspension" and got["action"] == action, text
    assert values.parse("무제한") is None and values.parse("사업정지 또는 제한 30일") is None


def test_the_same_withdrawal_said_twice_is_two_values_not_one():
    assert values.parse("지정취소 지정취소") is None
    assert values.parse("등록취소 영업폐쇄")["type"] == "action"            # two measures side by side, as before
    assert values.parse("제조업 (수입업) 허가취소")["type"] == "action"


def test_a_stepped_charge_states_its_ceiling_in_any_wording():
    got = values.parse_expression("120만원에 61일째부터 계산하여 1일마다 6만원을 더한 금액. 다만, 과태료의 총액은 200만원을 초과할 수 없다.")
    assert got["type"] == "stepped" and got["cap"] == "2000000" and "cap_per" not in got
    got = values.parse_expression("1만5천원에 11일째부터 기산하여 1일당 5천원을 가산한 금액. 다만, 과태료의 총액은 자동차 1대당 50만원을 초과하지 못한다.")
    assert got["cap"] == "500000" and got["cap_per"] == "자동차 1대"
    assert values.parse_expression("120만원에 61일째부터 계산하여 1일마다 6만원을 더한 금액. 다만, 총액은 200만원 이상으로 한다.") is None


def _hwpx(body: str) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("Contents/section0.xml", f'<sec xmlns:hp="x">{body}</sec>')
    return out.getvalue()


def _p(text="", inner=""):
    return f"<hp:p><hp:run><hp:t>{text}</hp:t>{inner}</hp:run></hp:p>"


def _tbl(*rows):
    return "<hp:tbl>" + "".join(
        "<hp:tr>" + "".join(f'<hp:tc><hp:subList>{c}</hp:subList><hp:cellAddr colAddr="{j}" rowAddr="{i}"/>'
                            f'<hp:cellSpan colSpan="1" rowSpan="1"/></hp:tc>' for j, c in enumerate(r)) + "</hp:tr>"
        for i, r in enumerate(rows)) + "</hp:tbl>"


def _species(second_title):
    def small(n):
        return _tbl([_p("사육규모"), _p("금액")], [_p(f"{n} 미만"), _p("1만원")])
    outer = _tbl([_p("1. 일반기준") + _p("가. 1개월은 30일로 한다.") + _p("2. 산정방법") + _p("가. 가축사육업") + _p("1) 소")
                  + _p(inner=small(10)) + _p(second_title) + _p(inner=small(20))])
    return tables.type_annex(readers.read_hwpx(_hwpx(_p(inner=outer))).blocks)


def test_a_table_nested_in_a_cell_is_named_by_the_titles_above_it():
    sections = [t["section"] for t in _species("2) 돼지")["tables"] if t["width"] == 2]
    assert sections == ["2. 산정방법 가. 가축사육업 1) 소", "2. 산정방법 가. 가축사육업 2) 돼지"]
    # one of the tables has no title of its own: none is named, for the titles may belong elsewhere
    assert [t["section"] for t in _species("")["tables"] if t["width"] == 2] == [None, None]


def _shifted(second_row):
    """A violation table that goes on after a sub-table, its merged cells cut at other grid columns."""
    head = [(0, 0, 1, 2, "위반행위"), (0, 2, 1, 2, "1차 위반"), (0, 4, 1, 4, "2차 위반"), (0, 8, 1, 3, "3차 이상 위반"),
            (1, 0, 1, 2, "가. 신고"), (1, 2, 1, 2, "경고"), (1, 4, 1, 4, "영업정지 1개월"), (1, 8, 1, 3, "등록취소"),
            (2, 0, 1, 11, "○ 벌점 기준"),
            (3, 0, 1, 2, "항목"), (3, 2, 1, 9, "벌점"), (4, 0, 1, 2, "함량"), (4, 2, 1, 9, "1점"),
            (5, 0, 1, 11, "10. 그 밖의 위반")]
    return tables.type_annex([grid(head + [(6, c, 1, s, t) for c, s, t in second_row])])


def test_cells_cut_off_the_columns_are_named_by_their_order():
    typed = _shifted([(0, 2, "나. 검사"), (2, 3, "경고"), (5, 4, "영업정지 3개월"), (9, 2, "등록취소")])
    got = {tuple(c["columns"]): c for c in cells(typed) if c["r"] == 6}
    assert set(got) == {("1차 위반",), ("2차 위반",), ("3차 이상 위반",)}
    assert got[("2차 위반",)]["c"] == 5 and got[("2차 위반",)]["cs"] == 4          # the position stays the source's
    assert typed["tables"][-1]["realigned_by_order"]
    # two cells for three columns: whose they are is not known
    short = _shifted([(0, 2, "나. 검사"), (2, 6, "경고"), (8, 3, "등록취소")])
    assert all(c["columns"] == [] for c in cells(short) if c["r"] == 6)


def _late(second="", third="", other="6만원"):
    head = ("위반행위", "근거", "1차 위반", "2차 위반", "3차 위반")
    return tables.type_annex([plain(head, ("가. 신고하지 않은 경우", "법 제1조", "17만원", "33만원", "50만원"),
                                    ("나. 늦게 신고한 경우", "법 제2조", "", "", ""),
                                    ("1) 지연기간이 3개월 미만인 경우", "", "3만원", second, third),
                                    ("2) 지연기간이 3개월 이상인 경우", "", other, "", ""))])


def test_one_amount_of_a_row_graded_by_a_measure_covers_every_violation_count():
    got = [c for c in cells(_late()) if c["r"] >= 3]
    assert len(got) == 2 and all(c["one_amount_for_all_counts"] and len(c["columns_covered"]) == 3 for c in got)
    # a sibling row prints a second amount: the items are graded by count too, nothing is spread
    assert not any("columns_covered" in c for c in cells(_late(second="5만원")))
    # a dash says there is nothing for that count
    assert not any("columns_covered" in c for c in cells(_late(second="-", third="-")))


def _fee(note):
    return tables.type_annex([plain(("거래 규모", "수수료 비율"), ("1억원 이하", "15%"), ("1억원 초과", "13%")),
                              {"t": "p", "text": note}])


def test_a_bracket_rate_keeps_the_words_that_say_what_it_is_taken_on():
    def bands(typed):
        return {(c["band"]["basis"], c["band"]["words"]) for c in cells(typed) if "band" in c}
    assert bands(_fee("※ 등급 간 비율은 거래 규모에 따라 누진 적용")) == {("excess", "※ 등급 간 비율은 거래 규모에 따라 누진 적용")}
    assert {b for b, _ in bands(_fee("※ 누진 적용하지 않는다."))} == {"whole"}
    assert bands(_fee("※ 비율은 협의하여 정한다.")) == {("unknown", None)}
    years = tables.type_annex([plain(("재직기간", "지급률"), ("5년 이하", "15%"), ("5년 초과", "13%"))])
    assert not any("band" in c for c in cells(years))                       # years are not a bracket of an amount
    per = lambda what: tables.type_annex([plain(("구분", "가산금"), ("100GB 이상", what), ("1TB 이상", what))])
    assert all(c["band"]["basis"] == "unknown" for c in cells(per("1GB당 20원")))
    assert not any("band" in c for c in cells(per("1대당 20원")))             # per vehicle, not per bracketed unit


def test_a_clause_after_the_last_table_is_a_general_rule_and_other_text_is_kept():
    typed = tables.type_annex([plain(("구분", "금액"), ("가", "1만원")),
                              {"t": "p", "text": "산정된 금액의 2분의 1 범위에서 늘리거나 줄일 수 있다. 총액은 3억원을 초과할 수 없다."},
                              {"t": "p", "text": "서식은 별지와 같다."}])
    (rule,) = typed["general_rules"]
    assert rule["unheaded"] and rule["block"] == 1 and rule["after_table"] == 0
    assert [x["text"] for x in typed["other_text"]] == ["서식은 별지와 같다."]
    got = tables.summary_of(typed)
    assert got["clauses_without_heading"] == 1 and got["texts_unassigned"] == 1


def test_a_chain_of_headings_beside_two_values_is_not_two_labels():
    block = grid([(0, 0, 1, 1, "위반행위"), (0, 1, 1, 1, "근거"), (0, 2, 1, 1, "처분"),
                  (1, 0, 1, 1, "6. 사업자 가. 공통"), (1, 1, 1, 1, "법 제1조 법 제2조"), (1, 2, 1, 1, "등록취소 등록취소")],
                 {"1,0": ["6. 사업자", "가. 공통"], "1,1": ["법 제1조", "법 제2조"], "1,2": ["등록취소", "등록취소"]})
    got = cells(tables.type_annex([block]))
    assert [c["value"]["value"] for c in got if c["literal"] == "등록취소"] == ["등록취소", "등록취소"]
    assert all("6. 사업자 가. 공통" in c["row_key"] for c in got)
