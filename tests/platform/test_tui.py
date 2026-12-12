"""The TUI against a real daemon (headless Textual)."""
import asyncio
import datetime as dt

from textual.widgets import Button, DataTable, Input, TabbedContent

from daemon_util import Daemon, make_corpus
from lawlean.tui.app import Lawlean, Launch, parse_params, rate_eta


def test_parse_params_and_eta():
    schema = {"only": {"type": "array"}, "model": {"type": "string"}, "workers": {"type": "integer"}}
    assert parse_params("only=a,b model=1 workers=2", schema) == {"only": ["a", "b"], "model": "1", "workers": 2}
    start = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
    job = {"status": "running", "started_at": start.isoformat(), "progress": {"done": 10, "total": 30}}
    assert rate_eta(job, start + dt.timedelta(minutes=1)) == "10.0/min, about 0:02:00 left"
    assert rate_eta(dict(job, status="succeeded")) == ""


def test_launch_detach_and_attach_again(isolated):
    make_corpus(isolated)
    daemon = Daemon()
    client = daemon.start()

    async def first():
        app = Lawlean(client, refresh=0.2)
        async with app.run_test(size=(140, 45)) as pilot:
            stages = app.query_one("#stages", DataTable)
            assert stages.row_count > 10
            app.query_one("#tabs", TabbedContent).active = "stages-tab"
            stages.focus()
            await pilot.press("enter")                         # the first row is 01_enumerate
            await pilot.pause()
            assert isinstance(app.screen, Launch)
            app.screen.query_one("#preset-name", Input).value = "mine"
            app.screen.query_one("#submit", Button).press()
            await pilot.pause()
            assert app.query_one("#jobs", DataTable).row_count == 1
            assert "mine" in app.presets
            await pilot.press("q")

    asyncio.run(first())
    job_id = client.get("/v1/jobs")["items"][0]["job_id"]
    daemon.wait_jobs([job_id])                                  # it ran on after the TUI was gone

    async def second():
        app = Lawlean(client, refresh=0.2)
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause(0.5)
            assert app.jobs[job_id]["status"] == "succeeded"
            assert app.log_tail(app.jobs[job_id]["run_id"])
            app.query_one("#tabs", TabbedContent).active = "runs-tab"
            await pilot.pause()
            assert app.query_one("#runs", DataTable).row_count == 1

    try:
        asyncio.run(second())
    finally:
        daemon.stop()
