# SPDX-License-Identifier: Apache-2.0
"""The TUI against a real daemon (headless Textual)."""
import asyncio
import datetime as dt

import pytest
from textual.widgets import Button, DataTable, Input, TabbedContent

from daemon_util import Daemon, make_app, make_corpus, settle
from lawlean.cli import schema
from lawlean.tui.app import Lawlean, parse_params, rate_eta
from lawlean.tui.attach import AttachApp
from lawlean.tui.forms import CommandForm, shown


def test_parse_params_and_eta():
    schema = {"only": {"type": "array"}, "model": {"type": "string"}, "workers": {"type": "integer"}}
    assert parse_params("only=a,b model=1 workers=2", schema) == {"only": ["a", "b"], "model": "1", "workers": 2}
    start = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
    job = {"status": "running", "started_at": start.isoformat(), "progress": {"done": 10, "total": 30}}
    assert rate_eta(job, start + dt.timedelta(minutes=1)) == "10.0/min, about 0:02:00 left"
    assert rate_eta(dict(job, status="succeeded")) == ""


def select_command(app, command_id: str):
    """Put the cursor of the Commands tab on a command (the table lists every command of the schema)."""
    app.query_one("#tabs", TabbedContent).active = "commands-tab"
    table = app.query_one("#commands", DataTable)
    table.move_cursor(row=list(app.commands).index(command_id))
    table.focus()


def form_open(app) -> bool:
    """The command form is the screen and its widgets are there (the screen changes before they are mounted)."""
    return isinstance(app.screen, CommandForm) and bool(app.screen.query("#submit"))


async def run_form(app, pilot, command_id: str, **fields):
    select_command(app, command_id)
    table = app.query_one("#commands", DataTable)
    await settle(pilot, lambda: table.has_focus and table.cursor_row == list(app.commands).index(command_id))
    await pilot.press("enter")
    await settle(pilot, lambda: form_open(app))
    assert app.screen.cmd.id == command_id
    for name, value in fields.items():
        app.screen.query_one("#opt-" + name.replace("_", "-"), Input).value = value
    app.screen.query_one("#submit", Button).press()
    await pilot.pause()


async def queued_after(pilot, client, before: set, limit: int = 5000) -> list[str]:
    """The jobs queued since `before`. The form's callback runs a message or two after the Submit press, so wait on
    the daemon's own job list (not on time): each pilot.pause() lets the app process what is pending."""
    for _ in range(limit):
        new = [j["job_id"] for j in client.get("/v1/jobs")["items"] if j["job_id"] not in before]
        if new:
            return new
        await pilot.pause()
    return []


def test_launch_detach_and_attach_again(isolated):
    make_corpus(isolated)
    daemon = Daemon()
    client = daemon.start()

    async def first():
        app = make_app(client)
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause()
            assert app.query_one("#commands", DataTable).row_count == len(schema.commands())
            select_command(app, "collection.enumerate")
            await pilot.press("enter")
            await settle(pilot, lambda: form_open(app))
            app.screen.query_one("#preset-name", Input).value = "mine"
            app.screen.query_one("#submit", Button).press()
            assert len(await queued_after(pilot, client, set())) == 1      # the daemon has the job
            app.refresh_jobs()
            assert app.query_one("#jobs", DataTable).row_count == 1
            assert "mine" in app.presets
            await pilot.press("q")

    async def second():
        app = make_app(client)
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause()
            app.action_refresh()                                # the first poll, without waiting for the timer
            await pilot.pause()
            assert app.jobs[job_id]["status"] == "succeeded"
            assert app.log_tail(app.jobs[job_id]["run_id"])
            app.query_one("#tabs", TabbedContent).active = "runs-tab"
            await pilot.pause()
            assert app.query_one("#runs", DataTable).row_count == 1

    try:                                                            # whatever fails, the daemon is stopped
        asyncio.run(first())
        job_id = client.get("/v1/jobs")["items"][0]["job_id"]
        daemon.wait_jobs([job_id])                                  # it ran on after the TUI was gone
        asyncio.run(second())
    finally:
        daemon.stop()


@pytest.mark.parametrize("make", ["main", "attach"])
def test_an_animation_started_after_the_animator_stopped_is_not_waited_for(make, isolated, tmp_path):
    """Quitting stops the animator while closing screens still move the tab underline. That must not leave the animator
    busy: ``Pilot.press`` of the key that quits waited for it for ever (test_launch_detach_and_attach_again hung)."""
    class NoDaemon:
        port = 0

        def get(self, path):
            return {"items": []}

    app = make_app(NoDaemon()) if make == "main" else AttachApp(tmp_path)

    async def late():
        async with app.run_test() as pilot:
            await pilot.pause()
            await app.animator.stop()
            app.screen.styles.animate("opacity", 0.5, duration=0.3)
            await asyncio.wait_for(app.animator.wait_until_complete(), 30)

    asyncio.run(late())


def test_chain_collection_graph_analyses_catalog_inside_the_tui(isolated):
    """One session, no other program: enumerate -> graph -> analyses -> catalog, each started from its form."""
    make_corpus(isolated)
    daemon = Daemon()
    client = daemon.start()

    async def chain():
        app = make_app(client)
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause()
            for command in ("collection.enumerate", "graph.build", "analysis.analyses", "export.index"):
                before = {j["job_id"] for j in client.get("/v1/jobs")["items"]}
                await run_form(app, pilot, command)
                new = await queued_after(pilot, client, before)
                assert len(new) == 1, command
                [done] = daemon.wait_jobs(new)
                assert done["status"] == "succeeded", (command, done["error"])
                app.action_refresh()
                await pilot.pause()
                assert app.jobs[new[0]]["status"] == "succeeded"
            app.refresh_jobs()
            assert app.query_one("#jobs", DataTable).row_count == 4

    try:
        asyncio.run(chain())
    finally:
        daemon.stop()


def test_every_command_has_a_form_with_all_its_choices(isolated):
    """The form of every command shows every option; options with a choice provider have a Pick button, and the
    picker lists the provider's values."""
    from lawlean.cli import groups
    from lawlean.tui.forms import PickScreen
    daemon_client = type("C", (), {"port": 0, "get": lambda *a: {"items": []}, "post": lambda *a: None})()
    cfg = __import__("lawlean.platform.config", fromlist=["load"]).load()

    async def look():
        app = make_app(daemon_client, cfg)
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause()
            for cmd in schema.commands():
                app.push_screen(CommandForm(cfg, cmd))
                await pilot.pause()
                form = app.screen
                assert {o.name for o in cmd.options} - {o.name for o in shown(cmd)} <= {"host", "allow_commit_mismatch"}
                assert not form.query("#opt-host")               # the host picker of the header chooses the host
                for o in shown(cmd):
                    assert form.query("#opt-" + o.name.replace("_", "-")), (cmd.id, o.name)
                    has_pick = bool(form.query("#pick-opt-" + o.name.replace("_", "-")))
                    assert has_pick == bool(o.provider and o.provider != "boolean"), (cmd.id, o.name)
                app.pop_screen()
                await pilot.pause()
            cmd = schema.find("collection", "enumerate-ext")
            app.push_screen(PickScreen(cfg, cmd, cmd.option("corpus")))
            await pilot.pause()
            assert app.screen.items == groups.resolve_choices(cfg, "collection", "enumerate-ext", "corpus")["items"]
            assert [i["value"] for i in app.screen.items] == ["admrule", "ordinance", "precedent"]

    asyncio.run(look())
