# SPDX-License-Identifier: Apache-2.0
"""Comparing two graph runs: edges matched by place, classes of change."""
import json

from lawlean.verify import compare


def graph(tmp, name, edges, nodes):
    d = tmp / name
    d.mkdir()
    (d / "edges.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in edges), encoding="utf-8")
    (d / "law_nodes.csv").write_text("id,label,kind,status,n_articles,parent" + ("" if name == "old" else ",parent_by")
                                     + "\n" + "".join(n + "\n" for n in nodes), encoding="utf-8")
    return d


def test_classes(tmp_path):
    d = {"kind": "delegation", "via": "delegation", "surface": "대통령령으로 정한"}
    old = graph(tmp_path, "old", [
        {"kind": "ref", "src": "L2.A1", "start": 0, "surface": "법 제3조", "dst": None},
        {**d, "src": "L1.A1", "to": "대통령령", "dst_law": None},
        {**d, "src": "L1.A2", "to": "대통령령", "dst_law": "L2"},
        {"kind": "ref", "src": "L5.A1.P2", "start": 3, "surface": "제9조", "dst": "L5.A9"}],
        ["L1,갑법,법률,시행,2,", "L2,갑법시행령,대통령령,시행,1,", "L5,개정령,대통령령,시행,1,"])
    new = graph(tmp_path, "new", [
        {"kind": "ref", "src": "L2.A1", "start": 0, "surface": "법 제3조", "dst": "L1.A3"},
        {**d, "src": "L1.A1", "to": "대통령령", "dst_law": "L2", "start": 4},
        {**d, "src": "L1.A2", "to": "대통령령", "dst_law": "L2", "start": 4},
        {"kind": "delegation", "via": "delegation_notice", "surface": "장관이 정하여 고시", "src": "L1.A2",
         "to": "고시", "dst_law": None},
        {"kind": "amends", "via": "amendment", "surface": "갑법 시행령", "src": "L5.A1", "dst_law": "L2"}],
        ["L1,갑법,법률,시행,2,,", "L2,갑법시행령,대통령령,시행,1,L1,title", "L5,개정령,대통령령,시행,1,,"])
    res = compare.compare(old, new)
    assert dict(res["classes"]) == {"ref target changed: law's parent changed": 1,
                                    "delegation target set: title link": 1,
                                    "delegation added: notice form": 1,
                                    "ref removed: amending act": 1, "amends": 1}
    assert res["parents"] == {"none->title": 1}
    assert "| delegation | 2 | 3 | +1 |" in compare.report(res, "old", "new", {})
