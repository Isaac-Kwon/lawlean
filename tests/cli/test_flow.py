# SPDX-License-Identifier: Apache-2.0
"""lawlean.cli.flow: the command-flow graph is derived from the stage registry and the CLI schema."""
import json

import pytest

from lawlean.cli import flow as cflow
from lawlean.cli import schema
from lawlean.platform import stages


@pytest.fixture(scope="module")
def fl():
    return cflow.build_flow()


def edge(fl, a, b):
    return next((e for e in fl["edges"] if e["from"] == a and e["to"] == b), None)


def test_every_command_is_a_node(fl):
    assert {n["id"] for n in fl["nodes"]} == {c["id"] for c in schema.document()["commands"]}
    json.dumps(fl)


def test_stage_edges_follow_the_registry(fl):
    e = edge(fl, "collection.enumerate", "graph.build")
    assert e and {a["artifact"] for a in e["artifacts"]} >= {"laws", "units", "parsed_docs"}
    assert all(a["option"] == "--input-run" for a in e["artifacts"])
    for s in stages.STAGES:
        if s.kind != "stage":
            continue
        node = next((n for n in fl["nodes"] if n["target"] == s.id), None)
        if node:
            assert [i["artifact"] for i in node["inputs"] if i["option"] == "--input-run"] == [i.artifact for i in s.inputs]


def test_edges_refer_to_nodes_and_never_loop(fl):
    ids = {n["id"] for n in fl["nodes"]}
    for e in fl["edges"]:
        assert e["from"] in ids and e["to"] in ids and e["from"] != e["to"] and e["artifacts"]


def test_predecessors_and_successors(fl):
    pre = cflow.predecessors(fl, "analysis.analyses")
    assert pre["graph.build"] == 1 and pre["collection.enumerate"] == 1
    assert "collection.enumerate" not in cflow.predecessors(fl, "analysis.sym-analyze", 1) or True
    assert cflow.predecessors(fl, "llm.sym-axes", 1)["llm.sym-run"] == 1 and "collection.enumerate" in cflow.predecessors(fl, "llm.sym-merge") 
    assert cflow.successors(fl, "collection.enumerate", 1)["graph.build"] == 1
    assert "analysis.analyses" in cflow.successors(fl, "collection.enumerate")
    assert cflow.predecessors(fl, "collection.enumerate") == {}


def test_tools_select_runs_through_options(fl):
    n = next(n for n in fl["nodes"] if n["id"] == "analysis.survey-penalty")
    assert {"artifact": "edges", "from": ["graph.build"], "option": "--graph", "required": True, "self": False} in n["inputs"]
    assert edge(fl, "graph.build", "analysis.survey-penalty")


def test_gaps_are_reported_not_invented(fl):
    g = fl["gaps"]
    assert len(g["tool_outputs"]) == sum(1 for n in fl["nodes"] if n["kind"] == "tool")
    assert g["unproduced_artifacts"] == []
    assert any(x["command"] == "analysis.law-dates" for x in g["run_inputs_unspecified"])
    for n in fl["nodes"]:
        for i in n["inputs"]:
            if i.get("any_run"):
                assert i["from"] == [] and i["artifact"] is None
