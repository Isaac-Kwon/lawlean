# SPDX-License-Identifier: Apache-2.0
"""lawlean-cli flow plan / show: the plan is the one of lawlean.cli.flow (and of the docs page), plus choices, values, reuse and submit."""
import json
from pathlib import Path

import pytest

from lawlean.cli import flow as cflow
from lawlean.cli import flowplan
from lawlean.cli import main as cli
from lawlean.platform import config, executor, pins, runs

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "tests" / "docs" / "fixtures" / "flow_expected_plans.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fl():
    return cflow.build_flow()


def run_cli(capsys, *argv):
    code = cli.main(["flow", *argv])
    out = capsys.readouterr()
    return code, out.out, out.err


def test_json_job_list_equals_flow_plan_and_the_docs_fixture(capsys, fl):
    for expected in FIXTURE["plans"]:
        goal = expected["goal"]
        text = goal["id"] if goal["kind"] == "command" else f"artifact:{goal['id']}"
        code, out, _ = run_cli(capsys, "plan", text, "--json")
        assert code == 0
        assert json.loads(out) == expected["jobs"] == cflow.plan(fl, goal)["jobs"]


def test_text_output_lists_steps_shell_lines_and_open_values(capsys):
    code, out, _ = run_cli(capsys, "plan", "analysis.survey-penalty")
    assert code == 0
    assert "plan for analysis.survey-penalty: 5 step(s)" in out
    assert "lawlean-cli graph build --input-run <run of s1>" in out
    assert "[calls a model]" in out and "needs s4.gate = <gate run>" in out


def test_choose_takes_the_named_producer(capsys, fl):
    default = cflow.plan(fl, {"kind": "artifact", "id": "analysis"})
    assert default["choices"][0]["chosen"] == "analysis.analyses"
    code, out, _ = run_cli(capsys, "plan", "artifact:analysis", "--choose", "analysis=analysis.conflicts", "--json")
    assert code == 0
    chosen = cflow.plan(fl, {"kind": "artifact", "id": "analysis"}, {"goal:analysis": "analysis.conflicts"})
    assert json.loads(out) == chosen["jobs"] != default["jobs"]
    for bad in ("analysis=graph.build", "nothing=graph.build"):
        code, _, err = run_cli(capsys, "plan", "artifact:analysis", "--choose", bad)
        assert code == 1 and "error:" in err


def test_set_fills_a_placeholder_and_unknown_names_are_refused(capsys):
    code, out, _ = run_cli(capsys, "plan", "analysis.survey-penalty", "--set", "gate=gate-run-1", "--json")
    assert code == 0
    jobs = {j["id"]: j for j in json.loads(out)}
    assert jobs["s4"]["params"]["gate"] == "gate-run-1" and jobs["s4"]["params"]["graph"] == "step:s2"
    code, out, _ = run_cli(capsys, "plan", "analysis.survey-penalty", "--set", "gate=gate-run-1")
    assert "needs" not in out and "--gate gate-run-1" in out
    code, _, err = run_cli(capsys, "plan", "analysis.survey-penalty", "--set", "bogus=1")
    assert code == 1 and "no placeholder named bogus" in err
    code, _, err = run_cli(capsys, "plan", "analysis.survey-penalty", "--set", "oops")
    assert code == 1 and "NAME=VALUE" in err


def test_unknown_goal_and_flow_show(capsys):
    code, _, err = run_cli(capsys, "plan", "no.such-command")
    assert code == 1 and "error:" in err
    code, out, _ = run_cli(capsys, "show", "graph.build")
    assert code == 0 and "reads:" in out and "laws  via --input-run  from collection.enumerate" in out
    assert "before (direct): collection.enumerate" in out and "after (direct):" in out
    code, out, _ = run_cli(capsys, "show", "graph.build", "--json")
    doc = json.loads(out)
    assert doc["id"] == "graph.build" and doc["before"]["collection.enumerate"] == 1 and "after" in doc
    assert run_cli(capsys, "show", "nope.nope")[0] == 1


# ---------- --reuse-runs with a fake run registry ----------

def make_run(out, stage, parents=(), params=None, status="succeeded"):
    inputs = [{"type": "run", "run_id": p, "file": "laws.jsonl", "sha256": "0" * 64, "artifact": "laws"} for p in parents]
    run = runs.create(out, stage, inputs=inputs, parent_runs=sorted(parents), params=params or {}, code=runs.code_info(),
                      corpus={"lock_sha256": pins.lock_sha256(), "pins": []})
    run.set_status("running")
    run.set_status(status, {"message": "x"} if status == "failed" else None)
    return run


def test_reuse_runs_binds_inputs_to_existing_runs_and_drops_their_steps(ws, capsys):
    out = config.load().out
    enum = make_run(out, "01_enumerate")
    graph = make_run(out, "02_build_graph", [enum.id])
    code, text, _ = run_cli(capsys, "plan", "analysis.survey-penalty", "--reuse-runs", "--set", "gate=g1")
    assert code == 0 and "2 reused" in text
    assert f"reuse s1  collection.enumerate  run {enum.id}" in text and f"reuse s2  graph.build  run {graph.id}" in text
    code, out_json, _ = run_cli(capsys, "plan", "analysis.survey-penalty", "--reuse-runs", "--set", "gate=g1", "--json")
    jobs = {j["id"]: j for j in json.loads(out_json)}
    assert list(jobs) == ["s3", "s4", "s5"]
    assert jobs["s3"]["depends_on"] == [] and jobs["s3"]["inputs"]["laws"] == enum.id and jobs["s3"]["inputs"]["edges"] == graph.id
    assert jobs["s4"]["params"] == {"answers": "step:s3", "gate": "g1", "graph": graph.id} and jobs["s4"]["depends_on"] == ["s3"]
    assert jobs["s5"]["params"]["graph"] == graph.id and jobs["s5"]["params"]["rules"] == "step:s4"


def test_reuse_runs_leaves_out_nothing_that_is_unsafe(ws, capsys):
    out = config.load().out
    enum = make_run(out, "01_enumerate")
    make_run(out, "02_build_graph", [])                              # built from some other run: not this plan's
    make_run(out, "02_build_graph", [enum.id], status="failed")      # not succeeded
    code, text, _ = run_cli(capsys, "plan", "graph.build", "--reuse-runs")
    assert code == 0 and "1 reused" in text and f"run {enum.id}" in text
    code, out_json, _ = run_cli(capsys, "plan", "graph.build", "--reuse-runs", "--json")
    (job,) = json.loads(out_json)                                      # the goal step is always kept
    assert job["stage"] == "02_build_graph" and job["depends_on"] == []
    assert set(job["inputs"].values()) == {enum.id}


def test_reuse_runs_prefers_the_current_run(ws, capsys):
    out = config.load().out
    old = make_run(out, "01_enumerate")
    new = make_run(out, "01_enumerate")
    (out / "current").mkdir(parents=True, exist_ok=True)
    (out / "current" / "01_enumerate.txt").write_text(old.id + "\n", encoding="utf-8")
    _, out_json, _ = run_cli(capsys, "plan", "graph.build", "--reuse-runs", "--json")
    assert set(json.loads(out_json)[0]["inputs"].values()) == {old.id} != {new.id}


# ---------- --submit ----------

class FakeDaemon:
    def __init__(self):
        self.posts = []

    def post(self, path, body=None, headers=None):
        self.posts.append((path, body))
        return {"plan_id": "p1", "steps": [{"id": j["id"], "job": {"job_id": f"j{i}", "stage": j["stage"], "status": "queued"}}
                                           for i, j in enumerate(body["steps"])]}


@pytest.fixture
def daemon(monkeypatch):
    d = FakeDaemon()
    monkeypatch.setattr(cli, "_daemon", lambda cfg, start=True: d)
    return d


def test_submit_sends_one_request_with_every_job(ws, capsys, daemon):
    code, out, _ = run_cli(capsys, "plan", "graph.build", "--submit")
    assert code == 0 and "plan p1" in out
    ((path, body),) = daemon.posts
    assert path == "/v1/plans" and body["steps"] == cflow.plan(cflow.build_flow(), {"kind": "command", "id": "graph.build"})["jobs"]


def test_submit_refuses_open_values_and_asks_once_for_model_stages(ws, capsys, daemon, monkeypatch):
    code, _, err = run_cli(capsys, "plan", "analysis.survey-penalty", "--submit", "--yes")
    assert code == 1 and "s4.gate" in err and not daemon.posts                  # a value is still open
    args = ("plan", "analysis.survey-penalty", "--set", "gate=g1", "--submit")
    code, _, err = run_cli(capsys, *args)                                        # not a terminal, no --yes
    assert code == 1 and "13_sym_run" in err and "--yes" in err and not daemon.posts
    asked = []
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda prompt="": asked.append(prompt) or "n")
    code, _, err = run_cli(capsys, *args)
    assert code == 1 and "not submitted" in err and err.count("llm.sym-run") == 1 and not daemon.posts
    assert len(asked) == 1
    monkeypatch.setattr("builtins.input", lambda prompt="": "y")
    assert run_cli(capsys, *args)[0] == 0 and len(daemon.posts) == 1
    assert run_cli(capsys, *args, "--yes")[0] == 0 and len(daemon.posts) == 2


def test_confirmation_lists_each_model_stage_once(fl):
    plan = flowplan.build(config.load(), {"kind": "command", "id": "analysis.survey-penalty"}, sets={"gate": "g"}, flow=fl)
    steps = flowplan.model_steps(plan)
    assert [s["stage"] for s in steps] == ["13_sym_run"]
    assert flowplan.confirm_text(plan).count("13_sym_run") == 1
    with pytest.raises(executor.StageError):
        flowplan.check_ready(flowplan.build(config.load(), {"kind": "command", "id": "analysis.survey-penalty"}, flow=fl))


def test_reuse_runs_says_when_the_goal_output_already_exists(ws, capsys):
    out = config.load().out
    enum = make_run(out, "01_enumerate")
    graph = make_run(out, "02_build_graph", [enum.id])
    code, text, _ = run_cli(capsys, "plan", "graph.build", "--reuse-runs")
    assert code == 0 and f"already exists in run {graph.id}" in text and "the goal step is kept" in text
    plan = flowplan.build(config.load(), {"kind": "command", "id": "graph.build"}, reuse=True)
    assert plan["goal_existing"] == {"run_id": graph.id, "stage": "02_build_graph"} and [s["id"] for s in plan["steps"]] == ["s2"]
    assert flowplan.build(config.load(), {"kind": "command", "id": "graph.build"})["goal_existing"] is None


def test_reuse_runs_never_binds_a_partial_run(ws, capsys):
    out = config.load().out
    full = make_run(out, "01_enumerate")
    scoped = make_run(out, "01_enumerate")
    scoped.m["scope"] = {"laws": ["L000001"]}
    scoped.save()
    delta = make_run(out, "01_enumerate")
    delta.m["base_run"] = full.id
    delta.m["parent_runs"] = [full.id]
    delta.save()
    (out / "current").mkdir(parents=True, exist_ok=True)
    (out / "current" / "01_enumerate.txt").write_text(scoped.id + "\n", encoding="utf-8")      # even when it is the current one
    _, out_json, _ = run_cli(capsys, "plan", "graph.build", "--reuse-runs", "--json")
    assert set(json.loads(out_json)[0]["inputs"].values()) == {full.id}
