# SPDX-License-Identifier: Apache-2.0
"""Job dependencies and plans: POST /v1/plans, waiting jobs, binding of "step:" inputs, cancellation cascade."""
import json

import pytest

from daemon_util import Daemon, make_corpus
from lawlean.daemon.manager import ApiError, Manager
from lawlean.platform import config, pins, runs


@pytest.fixture
def daemon(isolated):
    make_corpus(isolated)
    (isolated / "lawlean.toml").write_text("[daemon]\nlimits = { cpu = 3 }\ncpu_percent = 100\n", encoding="utf-8")
    d = Daemon()
    yield d
    d.stop()


@pytest.fixture
def manager(isolated, monkeypatch):
    """A manager without a scheduler thread: nothing starts, the tests call _release themselves."""
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]} for n in sorted(names)])
    make_corpus(isolated)
    m = Manager(config.load())
    yield m
    m.queue.close()


GRAPH_PLAN = [
    {"id": "s1", "stage": "01_enumerate"},
    {"id": "s2", "stage": "02_build_graph", "depends_on": ["s1"],
     "inputs": {"laws": "step:s1", "units": "step:s1", "parsed_docs": "step:s1"}},
]


def test_dependent_job_waits_then_binds_the_producing_run(daemon):
    client = daemon.start()
    plan = client.post("/v1/plans", {"steps": GRAPH_PLAN})
    first, second = (s["job"] for s in plan["steps"])
    assert [s["id"] for s in plan["steps"]] == ["s1", "s2"]
    assert first["status"] == "queued" and first["run_id"] and second["status"] == "waiting"
    assert second["depends_on"] == [first["job_id"]] and second["plan_id"] == plan["plan_id"] and second["step"] == "s2"
    assert second["run_id"] is None and second["waiting_for"] == [first["job_id"]]
    done = daemon.wait_jobs([first["job_id"], second["job_id"]])
    assert [j["status"] for j in done] == ["succeeded", "succeeded"], [j["error"] for j in done]
    run = client.get(f"/v1/runs/{done[1]['run_id']}")
    assert first["run_id"] in {p for p in run["parent_runs"]}
    assert {i["run_id"] for i in run["inputs"] if i["type"] == "run"} == {first["run_id"]}
    view = client.get(f"/v1/plans/{plan['plan_id']}")
    assert [s["job"]["status"] for s in view["steps"]] == ["succeeded", "succeeded"]


def test_plan_survives_a_restart_of_the_daemon(daemon):
    client = daemon.start()
    plan = client.post("/v1/plans", {"steps": GRAPH_PLAN + [{"id": "s3", "stage": "03_analyses", "depends_on": ["s2"],
                                                            "inputs": {"edges": "step:s2"}}]})
    ids = [s["job"]["job_id"] for s in plan["steps"]]
    daemon.kill()                               # no clean shutdown; the client is gone as well
    client = daemon.start()
    done = daemon.wait_jobs(ids)
    assert [j["status"] for j in done] == ["succeeded"] * 3, [j["error"] for j in done]
    assert client.get(f"/v1/plans/{plan['plan_id']}")["steps"][1]["job"]["status"] == "succeeded"


def test_plan_is_all_or_nothing(manager):
    bad = [{"id": "s1", "stage": "01_enumerate"}, {"id": "s2", "stage": "02_build_graph", "depends_on": ["s1"],
                                                    "params": {"nonsense": 1}}]
    with pytest.raises(ApiError) as e:
        manager.submit_plan(bad)
    assert e.value.code == "invalid_params"
    assert manager.queue.page(None, 50, None)[0] == []
    assert not list((manager.cfg.out / "runs").glob("*"))
    # a refusal found only when the first step is prepared stops the plan as well, and removes the runs made so far
    two = [{"id": "a", "stage": "01_enumerate"}, {"id": "b", "stage": "02_build_graph"}]      # b has no input at all
    with pytest.raises(ApiError) as e:
        manager.submit_plan(two)
    assert e.value.code == "missing_input"
    assert manager.queue.page(None, 50, None)[0] == [] and not list((manager.cfg.out / "runs").glob("*"))
    for steps, code in (([{"id": "a", "stage": "01_enumerate", "depends_on": ["a"]}], "invalid_params"),
                        ([{"id": "a", "stage": "01_enumerate", "depends_on": ["b"]},
                          {"id": "b", "stage": "01_enumerate", "depends_on": ["a"]}], "invalid_params"),
                        ([{"id": "a", "stage": "01_enumerate", "depends_on": ["jdeadbeefdeadbeef"]}], "not_found"),
                        ([{"id": "a", "stage": "01_enumerate"}, {"id": "a", "stage": "01_enumerate"}], "invalid_params"),
                        ([{"id": "a", "stage": "01_enumerate"},
                          {"id": "b", "stage": "02_build_graph", "inputs": {"nope": "step:a"}}], "invalid_params"),
                        ([{"id": "a", "stage": "nope"}], "not_found"), ([], "invalid_params")):
        with pytest.raises(ApiError) as e:
            manager.submit_plan(steps)
        assert e.value.code == code, steps
    assert manager.queue.page(None, 50, None)[0] == []


def test_waiting_jobs_have_no_run_and_can_be_cancelled(manager):
    plan = manager.submit_plan(GRAPH_PLAN)
    first, second = (s["job"] for s in plan["steps"])
    assert (first["status"], second["status"]) == ("queued", "waiting")
    assert second["run_id"] is None and second["waiting_for"] == [first["job_id"]]
    manager._release()
    assert manager.view(manager.job(second["job_id"]))["status"] == "waiting"           # nothing has succeeded yet
    gone = manager.cancel(second["job_id"])
    assert gone["status"] == "cancelled" and gone["run_id"] is None
    with pytest.raises(ApiError):
        manager.cancel(second["job_id"])


def test_failed_or_cancelled_dependency_cancels_dependents_with_the_reason(manager):
    chain = GRAPH_PLAN + [{"id": "s3", "stage": "03_analyses", "depends_on": ["s2"], "inputs": {"edges": "step:s2"}},
                          {"id": "s4", "stage": "01_enumerate", "depends_on": ["s1"]}]
    plan = manager.submit_plan(chain)
    ids = {s["id"]: s["job"]["job_id"] for s in plan["steps"]}
    manager.cancel(ids["s1"])
    manager._release()
    jobs = {k: manager.view(manager.job(v)) for k, v in ids.items()}
    assert [jobs[k]["status"] for k in ("s1", "s2", "s3", "s4")] == ["cancelled"] * 4
    assert ids["s1"] in jobs["s2"]["error"] and "cancelled" in jobs["s2"]["error"]
    assert ids["s2"] in jobs["s3"]["error"] and ids["s1"] in jobs["s3"]["error"]       # the chain names the root
    assert ids["s1"] in jobs["s4"]["error"]
    # a failure is reported the same way, with the message of the failed job
    plan = manager.submit_plan(GRAPH_PLAN)
    first, second = (s["job"]["job_id"] for s in plan["steps"])
    job = manager.job(first)
    manager._finish(job, "failed", manager.run_of(job), "the stage broke")
    manager._release()
    after = manager.view(manager.job(second))
    assert after["status"] == "cancelled" and first in after["error"] and "failed" in after["error"]


def test_cancel_plan_and_idempotent_submit(manager):
    plan = manager.submit_plan(GRAPH_PLAN, "k1")
    again = manager.submit_plan(GRAPH_PLAN, "k1")
    assert again["plan_id"] == plan["plan_id"] and plan["created"] and not again["created"]
    with pytest.raises(ApiError) as e:
        manager.submit_plan([{"id": "s1", "stage": "01_enumerate", "priority": 3}], "k1")
    assert e.value.code == "conflict"
    done = manager.cancel_plan(plan["plan_id"])
    assert [s["job"]["status"] for s in done["steps"]] == ["cancelled", "cancelled"]


def test_job_with_depends_on_through_the_single_submit(manager):
    first, _ = manager.submit({"stage": "01_enumerate"})
    second, created = manager.submit({"stage": "02_build_graph", "depends_on": [first["job_id"]],
                                      "inputs": {"laws": f"step:{first['job_id']}"}})
    assert created and second["status"] == "waiting" and second["depends_on"] == [first["job_id"]]
    third, _ = manager.submit({"stage": "01_enumerate", "depends_on": [second["job_id"]]})
    assert third["status"] == "waiting"
    with pytest.raises(ApiError) as e:
        manager.submit({"stage": "01_enumerate", "depends_on": ["jdeadbeefdeadbeef"]})
    assert e.value.code == "not_found"


def test_old_queue_file_gets_the_new_columns(isolated):
    import sqlite3
    out = config.load().out
    out.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(out / "jobs.sqlite")
    db.execute("CREATE TABLE jobs (seq INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT UNIQUE, run_id TEXT UNIQUE, stage TEXT, "
               "status TEXT, resource_class TEXT, priority INTEGER DEFAULT 0, created_at TEXT, started_at TEXT, ended_at TEXT, "
               "params TEXT, scope TEXT, base_run TEXT, error TEXT, idem_key TEXT UNIQUE, request TEXT, endpoint TEXT, "
               "batch INTEGER DEFAULT 0)")
    db.close()
    from lawlean.daemon.queue import Queue
    q = Queue(out / "jobs.sqlite")
    q.add(run_id=None, stage="x", status="waiting", depends_on=["a"], plan_id="p1", step="s1")
    assert q.with_status("waiting")[0]["depends_on"] == ["a"]
    q.close()


# ---------- CLI submit and the TUI plan view, against a real daemon ----------

def test_cli_submit_runs_the_plan_on_the_daemon(daemon, capsys, monkeypatch):
    from lawlean.cli import main as cli
    client = daemon.start()
    monkeypatch.setattr(cli, "_daemon", lambda cfg, start=True: client)
    assert cli.main(["flow", "plan", "graph.build", "--submit"]) == 0
    out = capsys.readouterr().out.split()
    plan_id = out[1]
    ids = [s["job"]["job_id"] for s in client.get(f"/v1/plans/{plan_id}")["steps"]]
    assert [j["status"] for j in daemon.wait_jobs(ids)] == ["succeeded", "succeeded"]
    assert cli.main(["flow", "plan", "graph.build", "--submit", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["plan_id"] != plan_id


def test_flow_endpoints_serve_the_plan_the_cli_makes(daemon):
    client = daemon.start()
    flow = client.get("/v1/cli/flow")
    assert {"kind": "command", "id": "graph.build"} in flow["goals"] and flow["flow"]["schema"] == "lawlean.command-flow/v1"
    plan = client.get("/v1/cli/plan?goal=graph.build")
    assert [j["stage"] for j in plan["jobs"]] == ["01_enumerate", "02_build_graph"] and plan["placeholders"] == []
    again = client.get("/v1/cli/plan?goal=analysis.survey-penalty&set=gate%3Dg1")
    assert again["placeholders"] == [] and {j["id"] for j in again["jobs"]} == {"s1", "s2", "s3", "s4", "s5"}
    from lawlean.daemon.client import DaemonError
    with pytest.raises(DaemonError):
        client.get("/v1/cli/plan?goal=no.such")
    # what the endpoint gives is what the daemon takes
    done = client.post("/v1/plans", {"steps": plan["jobs"]})
    assert [s["id"] for s in done["steps"]] == ["s1", "s2"]


def test_plan_view_lines_show_waiting_running_and_done():
    from lawlean.tui import planscreen
    view = {"plan_id": "p1", "steps": [
        {"id": "s1", "job": {"job_id": "j1", "stage": "01_enumerate", "status": "succeeded", "resource_class": "cpu"}},
        {"id": "s2", "job": {"job_id": "j2", "stage": "13_sym_run", "status": "running", "resource_class": "llm",
                             "depends_on": ["j1"], "progress": {"done": 3, "total": 10}}},
        {"id": "s3", "job": {"job_id": "j3", "stage": "03_analyses", "status": "waiting", "resource_class": "cpu",
                             "depends_on": ["j2"], "waiting_for": ["j2"]}}]}
    rows = planscreen.live_rows(view)
    text = "\n".join(planscreen.plan_lines("plan for x", rows, (120, 30), 1, color=False, plan_id="p1"))
    import re
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    assert "plan p1" in text and "1 succeeded, 1 running, 1 waiting" in text and "1/3 steps" in text
    assert "13_sym_run *" in text and "3/10" in text and "waits for j2" in text and "> s2" in text


def test_tui_plan_view_previews_submits_and_follows_the_plan(isolated):
    import asyncio

    from textual.widgets import DataTable, TabbedContent

    from daemon_util import make_app, settle
    from lawlean.tui.app import PlanView
    make_corpus(isolated)
    (isolated / "lawlean.toml").write_text("[daemon]\nlimits = { cpu = 3 }\ncpu_percent = 100\n", encoding="utf-8")
    d = Daemon()
    client = d.start()

    async def go():
        app = make_app(client)
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause()
            app.query_one("#tabs", TabbedContent).active = "commands-tab"
            table = app.query_one("#commands", DataTable)
            table.move_cursor(row=list(app.commands).index("graph.build"))
            table.focus()
            await settle(pilot, lambda: table.has_focus and table.cursor_row == list(app.commands).index("graph.build"))
            await pilot.press("l")
            await settle(pilot, lambda: isinstance(app.screen, PlanView))
            assert [r["status"] for r in app.screen.rows] == ["preview", "preview"] and app.screen.plan_id is None
            await pilot.press("s")
            await settle(pilot, lambda: app.screen.plan_id is not None)
            plan_id = app.screen.plan_id
            assert [r["id"] for r in app.screen.rows] == ["s1", "s2"]
            ids = [r["job"] for r in app.screen.rows]
            d.wait_jobs(ids)
            app.screen.refresh_plan()
            assert [r["status"] for r in app.screen.rows] == ["succeeded", "succeeded"]
            await pilot.press("escape")
            return plan_id

    try:
        plan_id = asyncio.run(go())
        assert client.get(f"/v1/plans/{plan_id}")["plan_id"] == plan_id
    finally:
        d.stop()


def test_plan_with_a_reused_idempotency_key_is_refused_whole(manager):
    manager.submit_plan([{"id": "a", "stage": "01_enumerate"}], "K")
    before = {j["job_id"] for j in manager.queue.page(None, 50, None)[0]}
    runs_before = set(p.name for p in (manager.cfg.out / "runs").glob("*"))
    with pytest.raises(ApiError) as e:
        manager.submit_plan([{"id": "b", "stage": "01_enumerate"}, {"id": "a", "stage": "01_enumerate"}], "K")
    assert e.value.code == "conflict"
    assert {j["job_id"] for j in manager.queue.page(None, 50, None)[0]} == before
    assert set(p.name for p in (manager.cfg.out / "runs").glob("*")) == runs_before


def test_a_failing_insert_leaves_no_job_and_no_run_directory(manager, monkeypatch):
    manager.submit_plan([{"id": "a", "stage": "01_enumerate"}])
    jobs = len(manager.queue.page(None, 50, None)[0])
    runs_before = set(p.name for p in (manager.cfg.out / "runs").glob("*"))
    real = manager.queue.db

    class Boom:                      # the second INSERT of the plan fails
        n = 0

        def execute(self, sql, *a):
            if sql.startswith("INSERT"):
                Boom.n += 1
                if Boom.n == 2:
                    raise RuntimeError("disk full")
            return real.execute(sql, *a)

        def __getattr__(self, name):
            return getattr(real, name)

    monkeypatch.setattr(manager.queue, "db", Boom())
    with pytest.raises(ApiError):
        manager.submit_plan([{"id": "b", "stage": "01_enumerate"}, {"id": "c", "stage": "01_enumerate"}])
    monkeypatch.undo()
    assert len(manager.queue.page(None, 50, None)[0]) == jobs
    assert set(p.name for p in (manager.cfg.out / "runs").glob("*")) == runs_before


def test_waiting_step_with_a_missing_base_run_is_refused_at_submit(manager):
    steps = [{"id": "a", "stage": "01_enumerate"},
             {"id": "b", "stage": "13_sym_run", "depends_on": ["a"], "base_run": "20260101-000000-13_sym_run-0000",
              "scope": {"laws": ["L000001"]}}]
    with pytest.raises(ApiError) as e:
        manager.submit_plan(steps)
    assert e.value.code in ("not_found", "invalid_params")
    steps[1].pop("scope")
    with pytest.raises(ApiError) as e:
        manager.submit_plan(steps)
    assert e.value.code == "invalid_params"
    assert manager.queue.page(None, 50, None)[0] == [] and not list((manager.cfg.out / "runs").glob("*"))


def test_script_endpoint_serves_the_script_the_cli_makes(daemon):
    from lawlean.cli import flowplan
    from lawlean.daemon.client import DaemonError
    client = daemon.start()
    doc = client.get("/v1/cli/script?goal=graph.build")
    plan = client.get("/v1/cli/plan?goal=graph.build")
    assert doc["schema"] == "lawlean.flow-script/v1" and doc["shell"] == "bash" and doc["settings"] == "flags"
    assert doc["script"] == flowplan.script(plan, "bash", "flags")
    ps = client.get("/v1/cli/script?goal=graph.build&shell=powershell&settings=json")
    assert ps["script"] == flowplan.script(plan, "powershell", "json")
    filled = client.get("/v1/cli/script?goal=analysis.survey-penalty&set=gate%3Dg1")
    assert "GATE" not in filled["script"] or "g1" in filled["script"]
    with pytest.raises(DaemonError):
        client.get("/v1/cli/script?goal=graph.build&shell=zsh")
    with pytest.raises(DaemonError):
        client.get("/v1/cli/script?goal=no.such")
