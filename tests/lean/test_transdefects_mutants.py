# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

from lawlean.leangen import mutants as M
from lawlean.lean import transdefects as T

ROOT = Path(__file__).resolve().parents[2]
DOC = json.loads((ROOT / "sym/examples/L011357.sym.json").read_text(encoding="utf-8"))


def test_every_injected_defect_is_found_by_its_detector():
    ms = M.defect_mutants(DOC)
    assert {m["class"] for m in ms} == set(M.DEFECT_OPERATORS)
    for m in ms:
        norm = next(n for n in m["doc"]["norms"] if n["id"] == m["target"])
        base = next(n for n in DOC["norms"] if n["id"] == m["target"])
        assert m["class"] in {f["class"] for f in T.norm_findings(norm)}, m["change"]
        # the original does not already carry this defect, so the detection is due to the injection
        assert m["class"] not in {f["class"] for f in T.norm_findings(base)} or m["class"] in ("TD5", "TD6")
