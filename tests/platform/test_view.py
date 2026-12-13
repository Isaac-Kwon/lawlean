# SPDX-License-Identifier: Apache-2.0
"""view.json (lawlean.view/v1): contract, helper, and the stages that emit it, on small inputs."""
import json
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from lawlean.platform import view

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas" / "view.v1.json").read_text(encoding="utf-8"))
EXAMPLE = ROOT / "schemas" / "examples" / "view.survey-network.json"


def by_schema(doc) -> bool:
    return not list(Draft202012Validator(SCHEMA).iter_errors(doc))


def small(tmp_path) -> dict:
    (tmp_path / "rows.csv").write_text("uid,score,n\nL000001.A2,0.5,3\nL000001.A3,0.25,4\n", encoding="utf-8")
    (tmp_path / "items.jsonl").write_text('{"law": "L000001", "ok": true}\n{"law": "L000002", "ok": false}\n', encoding="utf-8")
    (tmp_path / "notes.md").write_text("# notes\n", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    view.auto(tmp_path, "demo", "Demo", counts={"rows": 2, "split": {"in_force": 1, "later": 1}}, descriptions={"rows": "all rows"},
              precision={"sample_n": 10, "correct": 7, "partly": 2, "wrong": 1, "judged_by": "hand", "date": "2026-12-13", "by_group": {}},
              labels=["review_candidates", "rule_based"])
    return json.loads((tmp_path / "view.json").read_text(encoding="utf-8"))


def test_example_is_valid_by_schema_and_by_code():
    doc = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    assert by_schema(doc) and view.validate(doc) == []


def test_auto_describes_files_tables_counts_and_precision(tmp_path):
    doc = small(tmp_path)
    assert by_schema(doc) and view.validate(doc) == []
    out = {o["id"]: o for o in doc["outputs"]}
    assert out["rows"]["rows"] == 2 and out["items"]["rows"] == 2 and out["sub"]["kind"] == "directory" and out["notes"]["kind"] == "markdown"
    assert "view" not in out                                              # the view does not list itself
    assert doc["steps"][0]["counts"] == {"rows": 2, "split.in_force": 1, "split.later": 1}
    kinds = [v["kind"] for v in doc["views"]]
    assert kinds.count("table") == 2 and "counts" in kinds and "precision" in kinds
    table = next(v for v in doc["views"] if v["id"] == "rows_table")
    assert {c["key"]: c["type"] for c in table["columns"]} == {"uid": "unit_id", "score": "number", "n": "int"}
    assert table["rows"][0]["uid"] == "L000001.A2" and table["total"] == 2
    items = next(v for v in doc["views"] if v["id"] == "items_table")
    assert {c["key"]: c["type"] for c in items["columns"]} == {"law": "text", "ok": "bool"} or items["columns"][0]["type"] == "law_id"
    assert [x["kind"] for x in doc["labels"]] == ["review_candidates", "rule_based"]
    assert "not errors" in doc["labels"][0]["text"] and doc["labels"][0]["text_ko"]


def test_find_load_and_read_rows(tmp_path):
    small(tmp_path)
    assert view.find(tmp_path) == tmp_path / "view.json"
    doc = view.load(tmp_path)
    out = next(o for o in doc["outputs"] if o["id"] == "rows")
    assert [r["uid"] for r in view.read_rows(tmp_path, out)] == ["L000001.A2", "L000001.A3"]
    assert [r["uid"] for r in view.read_rows(tmp_path, out, limit=1, offset=1)] == ["L000001.A3"]
    (tmp_path / "tool").mkdir()
    (tmp_path / "view.json").replace(tmp_path / "tool" / "view.json")
    assert view.find(tmp_path) == tmp_path / "tool" / "view.json"
    assert view.load(tmp_path / "missing") is None


def test_a_run_without_a_view_or_with_a_broken_one_has_none(tmp_path):
    assert view.load(tmp_path) is None
    (tmp_path / "view.json").write_text("{not json", encoding="utf-8")
    assert view.load(tmp_path) is None
    (tmp_path / "view.json").write_text(json.dumps({"schema": "lawlean.view/v1"}), encoding="utf-8")
    assert view.load(tmp_path) is None


@pytest.mark.parametrize("change,fragment", [
    (lambda d: d.update(schema="lawlean.view/v2"), "schema"),
    (lambda d: d["steps"][0].update(status="maybe"), "status"),
    (lambda d: d["outputs"][0].update(path="../x"), "relative"),
    (lambda d: d["outputs"][0].update(kind="blob"), "kind"),
    (lambda d: d["views"][0].update(source="nope"), "source"),
    (lambda d: d["views"][0]["columns"][0].update(type="money"), "columns"),
    (lambda d: d["views"][0].update(labels=["ghost"]), "label"),
    (lambda d: d["steps"][0].update(outputs=["ghost"]), "unknown output"),
    (lambda d: d["outputs"].append(dict(d["outputs"][0])), "twice"),
])
def test_validator_and_schema_both_reject_broken_documents(change, fragment):
    doc = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    change(doc)
    problems = view.validate(doc)
    assert problems and any(fragment in p for p in problems), problems
    if fragment not in ("unknown output", "twice", "source", "label", "relative"):     # cross-references are checked by code only
        assert not by_schema(doc)


def test_write_refuses_a_document_that_breaks_the_contract(tmp_path):
    v = view.View("demo", "Demo")
    v.table("t", "T", source="missing", columns=[view.col("a", "A")])
    with pytest.raises(ValueError, match="source"):
        v.write(tmp_path)
    assert not (tmp_path / "view.json").exists()


def test_survey_life_writes_the_view_and_registers_it(tmp_path):
    from lawlean.survey import common
    (tmp_path / "law_rank.csv").write_text("law,rank\nL000001,0.4\nL000002,0.6\n", encoding="utf-8")
    life = common.Life(tmp_path)
    life.counts, life.descriptions = {"laws": 2}, {"laws": "laws ranked"}
    life.write_view("survey_network", "PA1 network", "Network structure")
    doc = view.load(tmp_path)
    assert doc["stage"] == "survey_network" and doc["summary"] == "Network structure"
    assert {x["id"] for x in doc["labels"]} == {"review_candidates", "rule_based"}
    assert doc["views"][-1]["columns"][0]["type"] == "law_id"


def test_lawmap_writes_the_view_next_to_lawmap_json(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "tests" / "lawmap"))
    import lawmap
    from test_stage_schema import run_mini
    res = run_mini(tmp_path)
    lawmap._write(res, tmp_path / "lawmap.json")
    lawmap._write_view(res, tmp_path)
    doc = view.load(tmp_path)
    assert doc["stage"] == "lawmap" and doc["outputs"][0]["path"] == "lawmap.json"
    assert any(i["key"] == "laws" for v in doc["views"] if v["kind"] == "counts" for i in v["items"])


def test_the_lawmap_stage_declares_the_view_as_an_optional_output():
    from lawlean.platform import stages
    outs = {(o.artifact, p, o.optional) for o in stages.get("lawmap").outputs for p in o.paths()}
    assert ("view", "lawmap/view.json", True) in outs
