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
