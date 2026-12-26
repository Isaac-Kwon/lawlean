# SPDX-License-Identifier: Apache-2.0
"""A raise the case denies, and a row moved one grade by a sentence of the annex."""
import pytest

from lawlean.annex import calc_rules
from test_annex_calc import cell, record, won

OPEN = "2급부터 11급까지의 부상 내용 중 개방성 골절은 해당 등급보다 한 등급 높은 금액으로 배상한다."
LOW = "2급부터 11급까지의 부상 내용 중 선상 골절은 해당 등급보다 한 등급 낮은 금액으로 배상한다."
TWICE = ("2급부터 11급까지의 부상 중 2가지 이상이 중복된 경우에는 가장 높은 등급에 해당하는 부상으로부터 하위 3등급 사이의 부상이 "
         "중복된 경우에만 가장 높은 부상 내용의 등급보다 한 등급 높은 금액으로 배상한다.")
TEETH = "일반 외상과 치아 보철이 필요한 부상이 중복된 경우 1급의 금액을 초과하지 않는 범위에서 합산액을 배상한다."
AMOUNTS = {1: 1500, 7: 500, 8: 300, 9: 240}


def grades(*notes):
    cells = [cell(g, 1, won(n), [f"{g}급"], ["보험금액"]) for g, n in AMOUNTS.items()]
    return {**record({"section": "", "cells": cells}), "notes": [f"{i + 1}. {s}" for i, s in enumerate(notes)]}


def ask(sentence, row="8급", notes=(OPEN, LOW, TWICE), records=(), facts=None, **said):
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": [row], "column": ["보험금액"],
         "facts": {"grade_shift": {"sentence": sentence, **said}, **(facts or {})}}
    return calc_rules.answer(q, grades(*notes), {"segments": [], "rules": list(records)}, True)


def test_a_sentence_of_the_annex_moves_the_row_one_grade():
    got = ask(OPEN)
    assert got["value"] == "500" and any("not checked" in d for d in got["doubts"]), got
    assert [r["kind"] for r in got["applied"]] == ["grade_shift"]
    assert ask(LOW)["value"] == "240"
    assert ask(TWICE, other="9급")["value"] == "500"


@pytest.mark.parametrize("sentence, more, why", [
    ("개방성 골절은 한 등급 높은 금액으로 배상한다.", {}, "not a whole sentence"),
    (OPEN, {"row": "1급"}, "covers grades"), (TWICE, {}, "other"), (TWICE, {"other": "1급"}, "not within"),
    (OPEN, {"facts": {"reduce": True}}, "nothing is combined or adjusted")])
def test_what_is_checked_of_the_sentence(sentence, more, why):
    got = ask(sentence, **more)
    assert got["status"] == "refused" and why in got["reason"], got


def test_a_discretion_is_not_a_move():
    may = "장해가 경미하면 한 등급 낮은 장해등급으로 조정할 수 있다."
    got = ask(may, notes=(may,))
    assert got["status"] == "refused" and "discretion" in got["reason"], got


def test_the_other_note_about_a_case_of_its_own_is_denied_as_usual():
    partial = {"kind": "cap", "params": {}, "source": TEETH, "origin": "pattern", "unparsed": "no ceiling",
               "conditions": [{"text": "일반 외상과 치아 보철이 필요한 부상이 중복된 경우", "of": "inline"}]}
    assert ask(OPEN, records=[partial])["status"] == "refused"
    got = ask(OPEN, records=[partial], facts={"not_holds": ["일반 외상과 치아 보철이 필요한 부상이 중복된 경우"]})
    assert got["value"] == "500", got


def test_a_denied_raise_brings_no_statutory_ceiling():
    raised = {"kind": "aggravation", "origin": "pattern", "modality": "may", "scope": "제2호",
              "params": {"fraction": "1/2", "mode": "up_to"}, "limit": {"kind": "statutory_maximum", "ref": "법 제63조"},
              "source": "과태료 금액의 2분의 1의 범위에서 그 금액을 가중할 수 있다."}
    cap = {"kind": "cap", "origin": "pattern", "params": {}, "limit": {"kind": "statutory_maximum", "ref": "법 제63조"},
           "applies_to": 1, "source": "다만, 법 제63조에 따른 과태료 금액의 상한을 넘을 수 없다."}
    cells = [cell(i, 1, won(n), [f"{k}."], ["1차"]) for i, (k, n) in enumerate((("가", 100), ("나", 200)))]
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["1차"],
         "b": {"row": ["나."], "column": ["1차"]}, "facts": {"combine": "sum", "aggravate": False}}
    every = {"segments": [], "rules": [{"kind": "sum_of_several", "origin": "pattern", "scope": "several violations",
                                        "params": {}, "source": "위반행위가 둘 이상일 때에는 위반행위마다 부과한다."},
                                       raised, cap]}
    got = calc_rules.answer(q, record({"section": "", "cells": cells}), every, True)
    assert got["value"] == "300" and got["needs_ceiling"] is None, got
