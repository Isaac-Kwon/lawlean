# SPDX-License-Identifier: Apache-2.0
"""A ground the query names, and a listed ground that leaves rows out of itself. The sentences are shortened from
L013639.T3."""
import pytest

from lawlean.annex import calc_run

FIRST = "위반행위자가 처음 해당 위반행위를 한 경우로서 훈장 또는 포장을 수상한 경우(제2호나목부터 라목까지의 경우는 제외한다)"
CURED = "위반행위자가 위법행위로 인한 결과를 시정한 경우"
OTHERS = "신분보장을 요구한 자의 주된 책임으로 인한 경우(제2호가목의 경우는 제외한다)"
KINDS = {"reduce": ("reduction", "1500000..3000000"), "aggravate": ("aggravation", "3000000..4500000")}


def ask(mark, flag, grounds=(FIRST, CURED, OTHERS), **facts):
    kind = KINDS[flag][0]
    record = {"kind": kind, "source": "다음의 어느 하나에 해당하는 경우에는 2분의 1 범위에서 조정할 수 있다.", "modality": "may",
              "params": {"fraction": "1/2", "mode": "up_to"}, "path": ["1.", "가."],
              "conditions": [{"mark": "", "text": t, "of": "listed"} for t in grounds]}
    cells = [{"r": i, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": "300만원", "columns": ["과태료"],
              "row_key": [f"{m}. 위반행위"], "value": {"type": "money", "value": "3000000", "unit": "원"}}
             for i, m in enumerate("가나다라", 1)]
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", "row": [f"{mark}."], "column": ["과태료"],
                                 "facts": {flag: True, **facts}},
                                {"id": "A", "title": "과태료", "tables": [{"cells": cells}]},
                                {"rules": [record], "segments": []}, True, {}, None)


@pytest.mark.parametrize("flag", KINDS)
def test_a_named_ground_that_the_row_and_the_query_bar(flag):
    got = ask("다", flag, ground="훈장 또는 포장", not_holds=["처음 해당 위반행위를 한 경우"])
    assert got["value"] == "3000000", got
    assert any("제2호나목부터 라목까지의 경우는 제외한다" in d for d in got["doubts"]), got["doubts"]
    assert ask("다", flag, ground="훈장 또는 포장")["value"] == "3000000"


@pytest.mark.parametrize("flag", KINDS)
def test_a_named_ground_that_is_not_barred(flag):
    assert ask("다", flag, ground="결과를 시정한")["value"] == KINDS[flag][1]
    assert ask("다", flag, holds=[CURED])["value"] == KINDS[flag][1]
    assert ask("다", flag, ground="결과를 시정한", not_holds=["결과를 시정한"])["value"] == "3000000"


@pytest.mark.parametrize("flag", KINDS)
def test_a_row_exclusion_is_checked_ground_by_ground(flag):
    assert ask("가", flag, ground="훈장 또는 포장")["value"] == KINDS[flag][1]
    assert ask("가", flag, ground="신분보장을 요구한 자")["value"] == "3000000"
    assert ask("가", flag)["value"] == KINDS[flag][1]
    # no ground named: the grounds that leave the row out support nothing
    assert ask("다", flag, (FIRST,))["value"] == "3000000"
    assert ask("가", flag, (OTHERS,))["value"] == "3000000"
    assert ask("다", flag, not_holds=[CURED, "신분보장을 요구한 자"])["value"] == "3000000"
    assert ask("다", flag, not_holds=[CURED])["value"] == KINDS[flag][1]


def test_a_ground_that_is_not_matched_where_one_is_barred():
    assert "not matched to a listed ground" in ask("다", "reduce", ground="표창을 받음")["reason"]
    assert ask("다", "reduce", (CURED,), ground="표창을 받음")["status"] == "refused"


def two_lists(mark, **facts):
    def record(mok, ground):
        return {"kind": "reduction", "source": f"{mok}. 다음의 어느 하나에 해당하는 경우에는 감경할 수 있다.", "modality": "may",
                "params": {"fraction": "1/2", "mode": "up_to"}, "path": ["1.", f"{mok}."],
                "conditions": [{"mark": "", "text": ground, "of": "listed"}]}
    cell = {"r": 1, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": "300만원", "columns": ["과태료"],
            "row_key": [f"{mark}. 위반행위"], "value": {"type": "money", "value": "3000000", "unit": "원"}}
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", "row": [f"{mark}."], "column": ["과태료"],
                                 "facts": {"reduce": True, **facts}},
                                {"id": "A", "title": "과태료", "tables": [{"cells": [cell]}]},
                                {"rules": [record("가", FIRST), record("나", CURED)], "segments": []}, True, {}, None)


def test_a_barred_ground_of_one_list_opens_no_other_list():
    assert two_lists("다", ground="훈장 또는 포장")["value"] == "3000000"
    assert two_lists("다", holds=[CURED])["value"] == "1500000..3000000"
    assert two_lists("가", ground="훈장 또는 포장")["value"] == "1500000..3000000"


def test_a_bracket_about_the_act_or_about_more_than_the_rows():
    of_the_act = "시정한 경우(법 제59조제1항제1호ㆍ제2호에 따라 과태료를 부과하는 경우만 해당한다)"
    assert ask("다", "reduce", (of_the_act,))["value"] == "1500000..3000000"
    more = "시정한 경우(제2호가목의 위반행위로 정지일수가 산정되는 경우는 제외한다)"
    assert ask("다", "reduce", (more,))["value"] == "1500000..3000000"
    assert ask("가", "reduce", (more,))["status"] in ("conditional", "refused")      # the rows do not decide it


EXEMPT = "다음의 어느 하나에 해당하는 경우에는 과태료를 면제할 수 있다."


REDUCTION = {"kind": "reduction", "source": "경미한 경우에는 2분의 1 범위에서 감경할 수 있다.", "modality": "may",
             "params": {"fraction": "1/2", "mode": "up_to"}, "path": ["1.", "가."],
             "conditions": [{"mark": "", "text": CURED, "of": "listed"}]}


def exempt(mark, **facts):
    record = {"kind": "exclusion", "source": EXEMPT, "modality": "may", "path": ["1.", "나."],
              "params": {"what": "excluded", "waiver": "allowed", "waiver_shares": "alone", "own_grounds": True},
              "conditions": [{"mark": "", "text": OTHERS, "of": "listed"}]}
    cell = {"r": 1, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": "300만원", "columns": ["과태료"],
            "row_key": [f"{mark}. 위반행위"], "value": {"type": "money", "value": "3000000", "unit": "원"}}
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", "row": [f"{mark}."], "column": ["과태료"],
                                 "facts": {"reduce": True, **facts}},
                                {"id": "A", "title": "과태료", "tables": [{"cells": [cell]}]},
                                {"rules": [REDUCTION, record], "segments": []}, True, {}, None)


def test_an_exemption_on_a_ground_that_leaves_the_row_out():
    named = {"holds": ["신분보장을 요구한 자"], "not_holds": [CURED]}
    assert exempt("다", **named)["value"] == "0"
    got = exempt("가", **named)
    assert got["value"] == "3000000", got
    assert any("제2호가목의 경우는 제외한다" in d for d in got["doubts"]), got["doubts"]
