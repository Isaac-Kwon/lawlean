# SPDX-License-Identifier: Apache-2.0
"""Step view, result view and the two-tab job screen of the TUI: pure functions first, then the screens."""
import asyncio
import json
import re
from pathlib import Path

from daemon_util import Daemon, make_app, make_corpus, settle
from lawlean.daemon import client as daemon_client
from lawlean.platform import config, executor, pins, progress, view
from lawlean.tui import jobscreen, viewscreen

ROOT = Path(__file__).resolve().parents[2]
DOC = json.loads((ROOT / "schemas" / "examples" / "view.survey-network.json").read_text(encoding="utf-8"))
ANSI = re.compile(r"\x1b\[[0-9;]*m")
SIZE = (120, 40)


def plain(lines) -> str:
    return ANSI.sub("", "\n".join(lines))


def test_step_view_lists_steps_counts_and_outputs():
    text = plain(viewscreen.step_lines(DOC, SIZE, color=False))
    assert "steps: survey_network" in text and "Read the graph" in text and "laws 3  edges 5" in text
    assert "done" in text and "law_rank.csv" in text and "review candidates, not errors" in text
    ko = plain(viewscreen.step_lines(DOC, SIZE, color=False, ko=True))
    assert "법령 네트워크" in ko and "검토 후보" in ko


def test_result_view_shows_tables_counts_precision_and_labels():
    text = plain(viewscreen.result_lines(DOC, (120, 60), color=False))
    assert "Laws by PageRank" in text and "L000001.A2" in text and "0.41" in text and "1 of 3 rows" in text
    assert "laws: 3" in text and "in_force" in text and "hand-judged sample of 30" in text and "correct 24 (80%)" in text
    assert "[review candidates, not errors]" in text and "histogram chart" in text and "Rules only" in text
    scrolled = plain(viewscreen.result_lines(DOC, (120, 60), top=3, color=False))
    assert "Laws by PageRank" not in scrolled and "Precision" in scrolled and "view 4/" in scrolled


def test_a_short_window_cuts_the_views_instead_of_overflowing():
    lines = viewscreen.result_lines(DOC, (80, 12), color=False)
    assert len(lines) <= 12 and all(len(ANSI.sub("", x)) <= 81 for x in lines)


def test_missing_view_is_said_plainly():
    from lawlean.platform import dashkit
    text = plain(viewscreen.missing_lines(SIZE, dashkit.Theme("unicode", False), "run-1"))
    assert "no view.json" in text and "run-1" in text


def test_cell_formats():
    assert viewscreen.fmt(1234567, "int") == "1,234,567" and viewscreen.fmt("0.25", "percent") == "25.0%"
    assert viewscreen.fmt(True, "bool") == "yes" and viewscreen.fmt(None, "int") == "" and viewscreen.fmt("x", "int") == "x"


JOB = {"job_id": "j1", "run_id": "r1", "stage": "demo", "status": "running", "error": None,
       "progress": {"phase": "work", "done": 5, "total": 10, "unit": "row", "rate": 6.0, "eta_sec": 50, "ok": 5, "failed": 0,
                    "workers": [{"name": "w1", "item": "L000009", "done": 1, "total": 2, "ok": 1, "failed": 0}], "errors": []}}
PEEK = {"title": "work", "step": "work", "note": "", "t": 1000.0, "columns": ["#", "item"],
        "rows": [[4, "L000001.A4"], [5, "L000001.A5"]], "counts": {"done": 5, "total": 10}}


def test_job_screen_has_two_tabs():
    state = plain(jobscreen.job_lines(JOB, [], SIZE, color=False))
    assert "Dashboard" in state and "Live I/O" in state and "Progress state view" in state and "5/10" in state and "L000001.A5" not in state and "working on" in state
    job = {**JOB, "progress": {**JOB["progress"], "peek": PEEK}}
    prog = plain(jobscreen.job_lines(job, [], SIZE, color=False, tab="progress", now=1004.0))
    assert "L000001.A5" in prog and "done 5  total 10" in prog and "updated 4 s ago" in prog
    assert "5/10" in prog                                     # the status lines stay on both tabs
    assert "working on" not in prog                           # the dashboard tables belong to the other tab


def test_progress_tab_without_a_peek_explains_itself():
    text = plain(jobscreen.job_lines(JOB, [], SIZE, color=False, tab="progress"))
    assert "No excerpt yet" in text and "every 10 s" in text


# ---------------------------------------------------------------- the screens, with a real daemon

def test_view_endpoint_and_run_view_screen(isolated, monkeypatch):
    from textual.widgets import DataTable

    from lawlean.tui.app import Lawlean, RunView
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]} for n in sorted(names)])
    make_corpus(isolated)
    run = executor.execute(config.load(), "01_enumerate")
    assert run.status == "succeeded"
    daemon = Daemon()
    client = daemon.start()
    try:
        try:
            client.get(f"/v1/runs/{run.id}/view")
            raise AssertionError("a run without view.json must answer 404")
        except daemon_client.DaemonError as e:
            assert e.code == "not_found"
        (run.dir / "view.json").write_text(json.dumps(DOC, ensure_ascii=False), encoding="utf-8")
        assert client.get(f"/v1/runs/{run.id}/view")["stage"] == "survey_network"

        async def look():
            app = make_app(client)
            async with app.run_test(size=(140, 45)) as pilot:
                await settle(pilot, lambda: (app.action_refresh(), app.query_one("#runs", DataTable).row_count)[1] == 1)
                app.open_view(run.id)
                await settle(pilot, lambda: isinstance(app.screen, RunView) and app.screen.is_mounted)
                assert app.screen.mode == "steps"
                app.screen.show()
                assert "Read the graph" in str(app.screen.query_one("#rv-screen").render())
                await pilot.press("tab")
                await settle(pilot, lambda: app.screen.mode == "results")
                assert "Laws by PageRank" in str(app.screen.query_one("#rv-screen").render())
                await pilot.press("down")
                await settle(pilot, lambda: app.screen.top == 1)
                await pilot.press("escape")
                await settle(pilot, lambda: not isinstance(app.screen, RunView))
                (run.dir / "view.json").unlink()                  # without a view the screen still opens and says so
                app.open_view(run.id)
                await settle(pilot, lambda: isinstance(app.screen, RunView) and app.screen.is_mounted)
                app.screen.show()
                assert "no view.json" in str(app.screen.query_one("#rv-screen").render())

        asyncio.run(look())
    finally:
        daemon.stop()
