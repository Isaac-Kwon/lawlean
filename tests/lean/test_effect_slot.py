# SPDX-License-Identifier: Apache-2.0
"""The optional effect slot of a sym norm: checked beside the existing schema, never used by the Lean emitter."""
import copy

from lawlean.lean.symir import check_effects, to_lean

TEXT = "예제_권리는 3년간 행사하지 아니하면 소멸한다. 다만, 예제_사유가 있으면 그러하지 아니하다."
EFFECT = {"kind": "end", "what": "예제_권리", "span": "3년간 행사하지 아니하면 소멸한다", "anchor": "행사하지 아니하면",
          "value": {"num": "3", "unit": "년", "bound": "같음"}, "unless": "예제_사유가 있으면"}
NORM = {"id": "A1.N1", "slot": "N1", "src": "L000000.A1", "kind": "constitutive", "vars": ["x"],
        "subject": "예제_권리(x)", "cond": "⊤", "act": "예제_소멸(x)"}
DOC = {"law": "L000000", "vocab": [{"name": n, "arity": 1, "kind": "prim", "src": "L000000.A1"} for n in ("예제_권리", "예제_소멸")],
       "norms": [NORM], "sanctions": [], "deemings": []}


def test_absent_slot_changes_nothing():
    assert check_effects(NORM, TEXT) == []
    text, stats = to_lean(copy.deepcopy(DOC))
    assert "effects" not in stats
    filled = copy.deepcopy(DOC)
    filled["norms"][0]["effect"] = [EFFECT]
    text2, stats2 = to_lean(filled)
    assert text2 == text                                  # the emitter does not read the slot
    assert stats2["effects"] == {"norms": 1, "errors": []}
    assert {k: v for k, v in stats2.items() if k != "effects"} == stats


def test_good_effect_and_empty_list():
    assert check_effects({**NORM, "effect": [EFFECT]}, TEXT) == []
    assert check_effects({**NORM, "effect": []}, TEXT) == []
    assert check_effects({"slot": "N1", "skip": "deeming", "effect": [{"kind": "deemed", "what": "w", "span": "s"}]}) == []


def test_problems():
    bad = {"kind": "ends", "what": "", "span": "원문에 없는 말", "unless": 3, "extra": 1,
           "value": {"num": "삼", "unit": "해", "bound": "쯤"}}
    errs = " / ".join(check_effects({**NORM, "effect": [bad, "x"]}, TEXT))
    for part in ("kind", "what is missing", "span is not quoted", "unless is not a string", "unknown keys",
                 "value.num", "value.unit", "value.bound", "not an object"):
        assert part in errs
    assert check_effects({**NORM, "effect": {}}) == ["N1: effect is not a list"]
    assert check_effects({**NORM, "effect": [{**EFFECT, "value": {"num": "3/100", "unit": "비율", "bound": "이하"}}]}) == []
