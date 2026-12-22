# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
import shutil

import pytest

from lawlean.nh import leanrun, lineage

AXOUT = """f.lean:3:0: info: 'T.a' depends on axioms: [propext, Quot.sound]
'T.b' does not depend on any axioms
'T.c' depends on axioms: [propext]
"""


def test_parse_axioms_and_summary():
    got = lineage.parse_axioms(AXOUT)
    assert got == {"T.a": ["propext", "Quot.sound"], "T.b": [], "T.c": ["propext"]}
    s = lineage.axioms_summary(got)
    assert s["theorems"] == 3 and s["without_axioms"] == 1 and s["axiom_use"]["propext"] == 2 and not s["uses_sorryAx"]
    assert lineage.axioms_summary({"x": ["sorryAx"]})["uses_sorryAx"]
    assert lineage.axiom_command(["A.b"]).strip() == "#print axioms A.b"


def make_run(tmp_path):
    run = tmp_path / "20261222-000000-f6_noharness-abcd"
    run.mkdir()
    (run / "prompt.md").write_bytes(b"task\n")
    (run / "C.lean").write_text("theorem satisfiable : ∃ n : Nat, n = 0 := ⟨0, rfl⟩\ndef x := 1\n", encoding="utf-8")
    (run / "NOTES.md").write_text("notes\n", encoding="utf-8")
    m = {"stage": "f6_noharness", "model": "m-1", "prompt": "prompt.md", "outputs": ["C.lean", "NOTES.md"],
         "inputs": [{"path": "does/not/exist.md", "sha256": "00"}], "lean_toolchain": "leanprover/lean4:v4.36.0"}
    (run / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    return run, m


@pytest.mark.skipif(shutil.which("lake") is None, reason="lake not installed")
def test_lineage_block_on_a_small_run(tmp_path):
    run, m = make_run(tmp_path)
    b = lineage.lineage_block(run, m, leanrun.default_lake_dir(), {"ok": True}, with_axioms=True)
    assert b["schema"] == lineage.SCHEMA and b["model"] == "m-1"
    assert b["prompt"] == {"file": "prompt.md", "sha256": hashlib.sha256(b"task\n").hexdigest(), "bytes": 5}
    assert {o["file"] for o in b["outputs"]} == {"C.lean", "NOTES.md"}
    assert b["counts"]["theorems"] == 1 and b["counts"]["defs"] == 1 and b["counts"]["sorry"] == 0
    assert b["satisfiable"]["present"] and b["satisfiable"]["consistency"] == "checked"
    assert b["inputs"][0]["verified"] is None
    assert b["axioms"]["per_theorem"]["satisfiable"] == [] or b["axioms"]["per_theorem"]["satisfiable"] == ["propext"]
    assert b["axioms"]["unresolved"] == []
    assert "4.36" in b["lean_toolchain"]["lean_version"]
    merged = lineage.merged_manifest(m, b)
    assert merged["lineage"] is b and "lineage" not in m


def test_manifest_without_lean_axioms(tmp_path):
    run, m = make_run(tmp_path)
    b = lineage.lineage_block(run, m, leanrun.default_lake_dir(), None, with_axioms=False) if shutil.which("lake") else None
    if b:
        assert "axioms" not in b and b["compile"] is None
