# SPDX-License-Identifier: Apache-2.0
"""Word positions of symbols (export.md §5) and the symbol lines of the Lean index."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.export import align, leansymbols  # noqa: E402

UNIT = "L1.A1"
TEXT = "처리자는 동의를 받은 경우에는 개선을 권고하고 정관의 기재사항을 변경하여야 한다. 다만, 긴급한 때에는 그러하지 아니하다."


def record(**formulas):
    norm = {"id": "A1.N1", "src": UNIT, "slot": "N1", "kind": "obligation", "vars": [], **formulas}
    return {"slots": [{"slot": "N1", "unit": UNIT, "span": [0, TEXT.index(" 다만")]}], "norms": [norm],
            "sanctions": [], "deemings": []}


def placed(rec, *names, **more):
    vocab = {n: {"name": n, "src": "", **more.get(n, {})} for n in names}
    return {(TEXT[a:b], name, via): uses for _, a, b, name, via, uses in align.align(rec, {UNIT: TEXT}, vocab)}


def test_each_rule_says_how_it_found_the_words():
    rec = record(subject="처리자(x)", cond="동의받음(x)", act="개선권고(x) ∧ 정관변경(x) ∧ 없는말(x)", exempt="긴급(x)")
    got = placed(rec, "처리자", "동의받음", "개선권고", "정관변경", "없는말", "긴급")
    assert got == {
        ("처리자", "처리자", "name"): ["A1.N1.subject"],
        ("동의를 받", "동의받음", "inflected"): ["A1.N1.cond"],
        ("개선을 권고", "개선권고", "compound"): ["A1.N1.act"],
        ("정관의 기재사항을 변경", "정관변경", "parts"): ["A1.N1.act"],
        ("긴급", "긴급", "name"): ["A1.N1.exempt"],  # in the 다만 sentence that follows the clause
    }


def test_compounds_are_not_matched_and_fields_are_placed():
    rec = record(subject="처리(x)", obj="동의")
    assert placed(rec, "처리") == {("동의", "", "name"): ["A1.N1.obj"]}


def test_quoted_phrase_and_unused_symbol_of_the_unit():
    got = placed(record(cond="요건(x)"), "요건", "권고", 요건={"phrase": "받은 경우"},
                 권고={"src": UNIT})
    assert got == {("받은 경우", "요건", "phrase"): ["A1.N1.cond"], ("권고", "권고", "name"): []}


def test_lean_lines_of_a_symbol():
    pure = "\n".join(["opaque Dongui : World → Prop", "def N1 : NormB where", "  id := \"a\"",
                      "  cond := fun w => (Dongui w)"])
    human = "\n".join(["opaque «동의» : World → Prop", "--| 규범", "def N1 : NormB where", "  id := \"a\"",
                       "  --| 조건", "  cond := fun w => («동의» w)"])
    result = {"pure": pure, "human": human,
              "conversion": {"entries": [{"ident": "Dongui", "term": "<<동의>>"}]},
              "index": {"decls": [{"name": "Lawlean.Sym.L1.A1.N1", "norm_id": "A1.N1",
                                   "pure": {"start": 2, "end": 4}, "human": {"start": 2, "end": 6}}]}}
    assert leansymbols.symbols(result, {}) == {"동의": {"decl": "1 1", "uses": ["A1.N1 cond 4 6"]}}


def test_lean_lines_of_a_name_whose_number_became_a_value():
    pure = "\n".join(["opaque ImgiQ : Value → World → Prop", "def N1 : NormB where", "  cond := fun w x => (ImgiQ v w x)",
                      "  act := fun w a => (Quantity.span .le d w a)"])
    human = pure.replace("ImgiQ", "«임기□»")
    result = {"pure": pure, "human": human, "conversion": {"entries": [{"ident": "ImgiQ", "term": "<<임기□>>"}]},
              "index": {"decls": [{"name": "A.N1", "norm_id": "A1.N1", "pure": {"start": 2, "end": 4},
                                   "human": {"start": 2, "end": 4}}]}}
    got = leansymbols.symbols(result, {}, {"임기3년": {("A1.N1", "(«임기□» v w x)")},
                                           "30일이내": {("A1.N1", "(Quantity.span .le d w a)")}})
    assert got["임기3년"] == {"decl": "1 1", "uses": ["A1.N1 cond 3 3"]}
    assert got["30일이내"] == {"uses": ["A1.N1 act 4 4"]}
