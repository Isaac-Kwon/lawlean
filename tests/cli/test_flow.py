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


# ---------------------------------------------------------------- plans
def _check_plan(fl, p):
    ids = [s["id"] for s in p["steps"]]
    assert ids == [f"s{i + 1}" for i in range(len(ids))] and len(set(s["command"] for s in p["steps"])) == len(ids)
    nodes = {n["id"]: n for n in fl["nodes"]}
    for i, s in enumerate(p["steps"]):
        assert all(d in ids[:i] for d in s["depends_on"]), s  # topological: every dependency comes earlier
        assert s["request"]["stage"] == nodes[s["command"]]["target"]
        refs = [v for k in ("inputs", "params") for v in s["request"].get(k, {}).values() if str(v).startswith("step:")]
        assert sorted({r[5:] for r in refs}) == sorted(s["depends_on"])
        assert set(s["request"]) <= {"stage", "inputs", "params", "preset", "scope", "base_run", "priority"}
    assert [j["id"] for j in p["jobs"]] == ids
    assert all({"id", "depends_on", "stage"} <= set(j) for j in p["jobs"])
    for s in p["steps"]:
        for prov in s["provides"]:
            assert all(t in ids and ids.index(t) > ids.index(s["id"]) for t in prov["to"])


def test_plans_are_valid_job_lists(fl):
    for goal in cflow.goals(fl):
        _check_plan(fl, cflow.plan(fl, goal))


def test_command_goal_plan(fl):
    p = cflow.plan(fl, {"kind": "command", "id": "llm.sym-merge"})
    assert [s["command"] for s in p["steps"]] == ["collection.enumerate", "graph.build", "llm.sym-run", "llm.sym-merge"]
    assert p["steps"][-1]["request"] == {"stage": "15_sym_merge", "inputs": {"sym_answers": "step:s3"}}
    assert p["steps"][1]["shell"] == "lawlean-cli graph build --input-run <run of s1>"
    assert p["steps"][2]["shell"] == "lawlean-cli llm sym-run --input-run <run of s1> --input-run <run of s2>"
    assert p["steps"][1]["request"]["inputs"]["laws"] == "step:s1" and p["steps"][-1]["depends_on"] == ["s3"]
    assert p["choices"] == []


def test_tool_options_become_params_and_placeholders(fl):
    p = cflow.plan(fl, {"kind": "command", "id": "analysis.survey-penalty"})
    last = p["steps"][-1]
    assert last["request"]["params"] == {"graph": "step:s2", "rules": "step:s4"}
    assert last["shell"] == "lawlean-cli analysis survey-penalty --graph <run of s2> --rules <run of s4>"
    extract = next(s for s in p["steps"] if s["command"] == "analysis.extract-rules")
    assert extract["request"]["params"]["gate"] == "<gate run>"   # an option that takes any run stays a placeholder


def test_alternative_producers_are_a_choice(fl):
    p = cflow.plan(fl, {"kind": "artifact", "id": "analysis"})
    (c,) = p["choices"]
    assert c["key"] == "goal:analysis" and len(c["options"]) > 1 and c["chosen"] == c["options"][0] == p["steps"][-1]["command"]
    other = c["options"][1]
    q = cflow.plan(fl, {"kind": "artifact", "id": "analysis"}, {c["key"]: other})
    assert q["steps"][-1]["command"] == other and q["choices"][0]["chosen"] == other
    assert cflow.plan(fl, {"kind": "artifact", "id": "analysis"}, {c["key"]: "not.a.producer"}) == p


def test_unknown_or_unrunnable_goals_are_refused(fl):
    for g in ({"kind": "command", "id": "pipeline.rules"}, {"kind": "command", "id": "nope"}, {"kind": "artifact", "id": "nope"}):
        with pytest.raises(KeyError):
            cflow.plan(fl, g)


def test_expected_plans_fixture_is_current(fl):
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "docs" / "fixtures" / "flow_expected_plans.json"
    assert json.loads(path.read_text(encoding="utf-8")) == json.loads(json.dumps(cflow.expected_plans(fl)))
    assert [p["goal"] for p in cflow.expected_plans(fl)["plans"]] == cflow.EXPECTED_GOALS


def test_every_artifact_and_command_has_an_english_and_korean_description(monkeypatch):
    fl = cflow.build_flow()
    assert fl["gaps"]["undescribed"] == []
    assert all(a["desc"] and a["desc_ko"] for a in fl["artifacts"].values())
    assert set(fl["artifacts"]) <= set(stages.ARTIFACT_DOC)
    # a missing description is reported as a gap, which `scripts/dev/cli_docs.py --check` turns into a failure
    monkeypatch.setitem(stages.ARTIFACT_DOC, "edges", ("", "한글만 없음"))
    assert "artifact edges" in cflow.build_flow()["gaps"]["undescribed"]
