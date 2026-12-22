# SPDX-License-Identifier: Apache-2.0
"""F6.2: the interpretation record schema (schemas/codes_unit.v1.json) and its validator (lawlean/codes/record.py).

Three hand-written valid records and three broken ones (tests/codes/fixtures). The ids and text hashes of the valid ones are
those of the pinned corpus (the corpus test skips when it is not checked out).
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from lawlean.codes import record, units  # noqa: E402
from lawlean.quality import runio  # noqa: E402

FX = Path(__file__).parent / "fixtures"
REPO = runio.workspace() / "data" / "legalize-kr"


def load(name: str) -> dict:
    return json.loads((FX / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["valid_1.json", "valid_2.json", "valid_3.json"])
def test_valid_records_pass(name):
    assert record.validate(load(name)) == []


@pytest.mark.parametrize("name,needle", [("broken_1.json", "prompt_hash"), ("broken_2.json", "kind"), ("broken_3.json", "unit_text_hash")])
def test_broken_records_fail(name, needle):
    problems = record.validate(load(name))
    assert problems and any(needle in p for p in problems), problems


def test_each_broken_problem_is_reported():
    p2 = record.validate(load("broken_2.json"))
    assert any("xrefs" in x for x in p2) and any("candidates" in x for x in p2) and any("reading" in x for x in p2)
    p3 = record.validate(load("broken_3.json"))
    assert any("future_tag" in x for x in p3) and any("corpus_pin" in x for x in p3)


def test_not_recorded_is_accepted_only_where_allowed():
    r = load("valid_2.json")
    assert r["lineage"]["prompt_hash"] == "not recorded" and record.validate(r) == []
    r["unit_text_hash"] = "not recorded"
    assert record.validate(r)                                 # the source hash is never optional
    r = load("valid_2.json")
    del r["lineage"]["run_id"]
    assert record.validate(r)


def test_lean_name_and_hash_go_together():
    r = load("valid_1.json")
    r["lean_hash"] = None
    assert any("lean_name/lean_hash" in p for p in record.validate(r))


def test_duplicate_assumption_names_and_unknown_xref():
    r = load("valid_1.json")
    r["assumptions"].append(copy.deepcopy(r["assumptions"][0]))
    assert any("used twice" in p for p in record.validate(r))
    r = load("valid_3.json")
    probs = record.validate(r, known_ids={"L001702.A542_14"})
    assert len(probs) == 1 and probs[0].startswith("xrefs/1")
    assert record.validate(r, known_ids={r["xrefs"][1]["target"]}) == []       # the pending xref needs no target yet


def test_validate_file_and_cli(tmp_path, capsys):
    f = tmp_path / "units.jsonl"
    f.write_text("\n".join(json.dumps(load(n), ensure_ascii=False) for n in ("valid_1.json", "broken_1.json")) + "\nnot json\n", encoding="utf-8")
    bad = record.validate_file(f)
    assert set(bad) == {"L001444.A1", "line 3"}
    assert record.main([str(f)]) == 1
    g = tmp_path / "ok.jsonl"
    g.write_text(json.dumps(load("valid_2.json"), ensure_ascii=False) + "\n", encoding="utf-8")
    assert record.main([str(g)]) == 0


@pytest.mark.skipif(not (REPO / "kr").is_dir(), reason="pinned legalize-kr corpus not checked out")
def test_valid_fixtures_match_the_corpus():
    pin = "430ea6e88c58155121b8e0ea48b900a0a425aac3"
    cache = {}
    for n in ("valid_1.json", "valid_2.json", "valid_3.json"):
        r = load(n)
        cu = cache.setdefault(r["code"], units.load_code(r["code"], REPO, "2026-12-09"))
        row = next(u for u in cu.units if u["unit_id"] == r["unit_id"])
        assert row["subtree_sha256"] == r["unit_text_hash"] and r["corpus_pin"] == pin
        assert (row["future_tag"] or None) == r["future_tag"]
        assert record.validate(r, known_ids={u["unit_id"] for u in cu.units}, law_ids={r["code"]: cu.law_id}) == []
