# SPDX-License-Identifier: Apache-2.0
import csv
import json
from pathlib import Path

from jsonschema import Draft202012Validator

from lawlean.lawmap import domains as dm, stage

SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "schemas" / "lawmap.v1.json").read_text(encoding="utf-8"))
PIN = "430ea6e88c58155121b8e0ea48b900a0a425aac3"


def mini_graph(d: Path) -> None:
    def law(uid, title, kind, parent, ministry, n=4, eff="2020-01-01"):
        return {"uid": uid, "law_id": uid[1:], "mst": 7, "title": title, "kind": kind, "ministries": [ministry] if ministry else [],
                "effective": eff, "parent_uid": parent, "n_articles": n, "n_deleted_articles": 0, "file": "kr\\a\\법률.md"}
    laws = [law("L000001", "가법", "법률", None, "법무부"), law("L000002", "가법 시행령", "대통령령", "L000001", "법무부"),
            law("L000003", "나법", "법률", None, "교육부", eff="2027-01-01"), law("L000004", "나법 시행령", "대통령령", None, "교육부")]
    (d / "laws.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in laws) + "\n", encoding="utf-8")
    edges = [{"src": "L000001.A1", "kind": "ref", "via": "ext", "dst": "L000003.A2"},
             {"src": "L000002.A1", "kind": "ref", "via": "ext", "dst": "L000003.A3"},
             {"src": "L000002.A2", "kind": "ref", "via": "internal", "dst": "L000002.A1"},
             {"src": "L000003.A1.P1", "kind": "delegation", "via": "delegation", "dst_law": "L000004"},
             {"src": "L000003.A9", "kind": "nonref", "via": "table_layout"}]
    (d / "edges.jsonl").write_text("\n".join(json.dumps(x) for x in edges) + "\n", encoding="utf-8")
    with (d / "law_edges.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source", "target", "type", "weight"])
        w.writerow(["L000001", "L000003", "ref", 1])
        w.writerow(["L000002", "L000003", "ref", 1])
        w.writerow(["L000002", "L000001", "subordinate_of", 1])


def run_mini(tmp_path: Path) -> dict:
    mini_graph(tmp_path)
    cfg = {"graph": tmp_path, "lawgo_cache": None, "today": "2026-12-09", "table": dm.load_table()}
    ctx = {"corpus_commit": PIN, "code_commit": "x", "input_runs": {"graph": "g"}}
    return stage.run(cfg, ctx, lambda s: None)


def test_mini_graph_validates_and_reconciles(tmp_path):
    res = run_mini(tmp_path)
    doc = res["doc"]
    errs = sorted(Draft202012Validator(SCHEMA).iter_errors(doc), key=lambda e: list(e.path))
    assert not errs, [f"{list(e.path)}: {e.message}" for e in errs[:3]]
    assert doc["reconcile"]["cross_law_ref_records"]["equal"] and doc["reconcile"]["cross_law_ref_pairs"]["equal"]
    nodes = {n["uid"]: n for n in doc["nodes"]}
    assert nodes["L000003"]["pending"] and not nodes["L000003"]["in_force"]
    assert nodes["L000001"]["children"] == ["L000002"] and nodes["L000002"]["top"] == "L000001"
    assert doc["parentless_subordinate"]["uids"] == ["L000004"]                  # counted and listed
    kinds = {(e[0], e[1], e[2]) for e in doc["edges"]}
    assert kinds == {("L000001", "L000003", "ref"), ("L000002", "L000003", "ref"), ("L000003", "L000004", "deleg"),
                     ("L000002", "L000001", "basis")}
    assert nodes["L000003"]["in_degree"] == 2
    assert sum(doc["indegree_bins"]["counts"]) == len(nodes)
    assert all(n["domain"] in {d["id"] for d in doc["domains"]} for n in doc["nodes"])


def test_schema_rejects_a_broken_document(tmp_path):
    doc = run_mini(tmp_path)["doc"]
    bad = json.loads(json.dumps(doc))
    bad["edges"][0][2] = "other"
    bad["nodes"][0].pop("domain")
    assert len(list(Draft202012Validator(SCHEMA).iter_errors(bad))) >= 2


def test_schema_is_a_valid_schema():
    Draft202012Validator.check_schema(SCHEMA)
