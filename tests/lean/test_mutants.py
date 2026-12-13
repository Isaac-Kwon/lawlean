# SPDX-License-Identifier: Apache-2.0
import json
import shutil
from pathlib import Path

import pytest

from lawlean.leangen import mutants as M
from lawlean.lean.symir import Parser

ROOT = Path(__file__).resolve().parents[2]
DOC = json.loads((ROOT / "sym/examples/L011357.sym.json").read_text(encoding="utf-8"))


def test_unparse_round_trips_every_formula():
    for x in DOC["norms"] + DOC["sanctions"]:
        for f in M.FIELDS:
            if x.get(f):
                tree = Parser(x[f]).parse()
                assert Parser(M.unparse(tree)).parse() == tree


def test_thirty_deterministic_mutants_cover_the_operators():
    ms = M.mutants(DOC, 30)
    assert len(ms) == 30 and ms == M.mutants(DOC, 30)
    assert {m["operator"] for m in ms} == set(M.OPERATORS)
    assert all(m["doc"] != DOC for m in ms)


def test_judge():
    blocks = [("claim", "a", 1, 2), ("MustPass", "p", 3, 4), ("MustFail", "f", 5, 6)]
    assert M.judge([1, 5], blocks) == {"claims_failed": ["a"], "suite_caught": [], "ill_formed": False}
    assert M.judge([3], blocks)["suite_caught"] == ["f", "p"]


@pytest.mark.skipif(not shutil.which("lake"), reason="needs lake")
def test_original_passes_and_a_swapped_modality_fails():
    base, results = M.run_mutants(DOC, limit=2, jobs=2)
    assert not base["claims_failed"] and not base["suite_caught"] and not base["ill_formed"]
    assert results[0]["operator"] == "modality" and results[0]["claims_failed"]


def test_batch_shapes_nested_argument_and_subject_parties():
    voc = [{"name": n, "arity": 1, "kind": "prim"} for n in ("갑", "을", "병", "물건")]
    voc.append({"name": "가짐", "arity": 2, "kind": "prim"})
    norm = lambda i, subject, act: {"id": i, "src": "L999999.A1", "kind": "obligation", "vars": ["x"],
                                    "subject": subject, "cond": "⊤", "act": act}
    doc = {"law": "L999999", "vocab": voc, "sanctions": [],
           "norms": [norm("A1.N1", "병(x)", "∃ y. 가짐(x, 물건(y)) ∧ 을(y)"), norm("A1.N2", "병(x)", "갑(x)"),
                     norm("A1.N3", "을(x)", "갑(x)")]}
    ms = M.mutants(doc, 40)
    assert not any("fix" in m["change"] for m in ms)
    assert any(m["change"].endswith("→ 을(x)") for m in ms)     # the most used subject, not the first declared
    assert any(n.startswith("A1_N1") for n, _ in M.claims(doc, True))
