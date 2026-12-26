# SPDX-License-Identifier: Apache-2.0
"""What a joined table says beside the row labels: a sentence in a cell of its own, a sanction cell that runs two
entries together or states a sequence, the bracket beside a row, and a cell of words given as it stands."""
import pytest

from lawlean.annex.calc import action_guard
from test_annex_calc import ask, cell, table, won

PER = "가. 그 밖의 건축물은 연면적 165제곱미터 이상인 경우로 한정한다. 나. 혼합된 건축물은 많은 것을 적용한다."


def ruled(under):
    tb = table([(["6. 건축허가", "1) 철골조"], "금액", won(1300)), (["7. 등록"], "금액", won(500))])
    tb["cells"].append({**cell(5, 0, None, [*under, PER], ["세부"], role="key"), "literal": PER})
    return [tb]


def action(word):
    return {"type": "action", "value": word}


def test_a_sentence_in_a_cell_of_its_own_stops_a_computation_and_is_named_beside_a_value():
    kw = {"tables": ruled(["6. 건축허가"]), "row": ["1) 철골조"], "column": ["금액"]}
    got = ask(**kw, compute=["*", "a", 2])
    assert got["status"] == "refused" and "a cell of its own" in got["reason"]
    got = ask(**kw)
    assert got["value"] == "1300" and any("a cell of its own" in d for d in got["doubts"])
    got = ask(**kw, compute=["*", "a", 2], facts={"holds": [PER]})
    assert got["value"] == "2600"
    # the sentence stands over other rows only
    got = ask(ruled(["6. 건축허가"]), row=["7. 등록"], column=["금액"], compute=["*", "a", 2])
    assert got["value"] == "1000" and not any("cell of its own" in d for d in got["doubts"])


@pytest.mark.parametrize("word, kind", [
    ("취소 취소", "run_together"), ("개선명령 조업정지", "run_together"), ("조업정지 명령 개선명령", "run_together"),
    ("사용중지 명 령 폐쇄명령", "run_together"), ("허가ㆍ등록취소 또는영업폐쇄", ""), ("지정 취소", ""),
    ("기간을 정하여 시정명령 후 미시정 시 등록취소", "sequence"), ("- 취소", "marked"), ("○ 허가취소", "marked")])
def test_action_guard(word, kind):
    assert action_guard(word) == kind


def test_a_sanction_cell_is_given_whole_or_not_at_all():
    def one(word, **more):
        return ask([table([(["가. 갑"], "1차", action(word))])], unit="action", column=["1차"], **more)
    assert one("취소 경고")["status"] == "refused"
    words = "시정명령 후 미시정 시 등록취소"
    got = one(words)
    assert got["value"] == words and any("sequence" in d for d in got["doubts"])
    got = one(words, facts={"reduce": True})
    assert got["status"] == "refused" and "sequence" in got["reason"]


def test_the_bracket_beside_a_row_keeps_it_from_a_figure_outside():
    tb = table([(["1"], "금액", won(10)), (["2"], "금액", won(20))])
    tb["cells"][0]["row_bracket"] = ["100㎡ 미만"]
    tb["cells"][1]["row_bracket"] = ["100㎡ 이상"]
    got = ask([tb], row=[], column=["금액"], num={"㎡": 150})
    assert got["value"] == "20", got
    assert ask([tb], row=["1"], column=["금액"], num={"㎡": 150})["status"] == "refused"


def words_table(value_literal, label="7) 강원", **more):
    c = {**cell(1, 1, None, [label], ["대학"]), "literal": value_literal, **more}
    return [{"section": "", "cells": [c]}]


def test_a_cell_of_words_is_given_as_it_stands_and_marked():
    got = ask(words_table("갑대학, 을대학"), unit="action", row=["7)"], column=["대학"])
    assert got["value"] == "갑대학, 을대학" and any("as it stands" in d for d in got["doubts"])
    for literal in ("○", "강원"):           # a mark, a repeat of the row's own label
        assert ask(words_table(literal), unit="action", row=["7)"], column=["대학"])["status"] == "refused"
    for more in ({"section_unsure": True}, {"context_missing": ["section"]}):
        assert ask(words_table("갑대학", **more), unit="action", row=["7)"], column=["대학"])["status"] == "refused"
    assert ask(words_table("갑대학"), unit="action", row=["7)"], column=[])["status"] == "refused"
    two = words_table("갑대학")
    two[0]["cells"].append({**two[0]["cells"][0], "r": 2, "literal": "을대학"})
    assert ask(two, unit="action", row=["7)"], column=["대학"])["status"] == "refused"
