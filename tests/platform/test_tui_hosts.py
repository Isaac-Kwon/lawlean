# SPDX-License-Identifier: Apache-2.0
"""The host picker of the TUI against a remote host over the fake ssh of test_remote (no network, invented host data).

LAWLEAN_TUI_SHOTS=<directory> also saves a picture of each state of the picker and the host bar."""
import asyncio
import json
import os
import threading

from textual.widgets import Button, DataTable, Static, TabbedContent

from daemon_util import make_app, settle
from lawlean.daemon import remote
from lawlean.platform import runs
from lawlean.tui import hosts as hostui
from lawlean.tui.app import Confirm, JobView, PlanView
from lawlean.tui.forms import CommandForm, PickScreen
from test_remote import world  # noqa: F401  (the fixture: a second workspace as the remote host, the fake ssh, alias gpu1)

SIZE = (140, 40)


class LocalStub:
    """This computer's daemon, empty: what is shown on gpu1 cannot come from it."""
    port = 0

    def get(self, path):
        return {"items": []}


def shot(app, name: str) -> None:
    where = os.environ.get("LAWLEAN_TUI_SHOTS")
    if where:
        app.save_screenshot(f"{name}.svg", path=where)


def bar(app) -> str:
    return str(app.screen_stack[0].query_one("#hostbar", Static).render())


def run(app, scenario) -> None:
    async def go():
        async with app.run_test(size=SIZE) as pilot:
            await pilot.pause()
            await scenario(pilot)

    try:
        asyncio.run(go())
    finally:
        app.shutdown_hosts()


async def pick_host(app, pilot, alias: str, name: str = "") -> None:
    await pilot.press("h")
    # mounted, not only composed: on_mount fills the list and sets the highlight
    await settle(pilot, lambda: isinstance(app.screen, hostui.HostPicker) and app.screen.is_mounted)
    if name:
        shot(app, name)
    lst = app.screen.query_one("#host-list")
    lst.highlighted = [lst.get_option_at_index(i).id for i in range(lst.option_count)].index(alias)
    await pilot.press("enter")
    await settle(pilot, lambda: app.session.alias == alias)


async def connected(app, pilot) -> None:
    await settle(pilot, lambda: app.session.state == "connected", delay=0.05)


def poll(app, ready):
    """For ``settle``: ask the host again (queued once while unanswered), then look."""
    def check():
        app.refresh_jobs()
        return ready()
    return check


def test_a_chain_is_submitted_and_watched_on_a_remote_host(world):  # noqa: F811
    world.start_remote()
    app = make_app(LocalStub())

    async def scenario(pilot):
        assert bar(app).startswith("host: local") and "connected" in bar(app)
        await pick_host(app, pilot, "gpu1", "1-picker-before")
        await connected(app, pilot)
        await settle(pilot, poll(app, lambda: app.session.latency), delay=0.05)
        assert "gpu1" in bar(app) and "ms" in bar(app) and "code differs" not in bar(app)
        shown = bar(app) + app.sub_title
        assert "invented-dest" not in shown and str(world.remote_ws) not in shown
        shot(app, "2-connected")

        # a run form: its picker lists what the host has, and the job goes to the host
        app.query_one("#tabs", TabbedContent).active = "commands-tab"
        table = app.query_one("#commands", DataTable)
        table.move_cursor(row=list(app.commands).index("collection.enumerate-ext"))
        table.focus()
        await pilot.press("enter")
        await settle(pilot, lambda: isinstance(app.screen, CommandForm) and app.screen.query("#submit"))
        app.screen.query_one("#pick-opt-corpus", Button).press()
        await settle(pilot, lambda: isinstance(app.screen, PickScreen) and app.screen.loaded, delay=0.05)
        assert [i["value"] for i in app.screen.items] == ["admrule", "ordinance", "precedent"]
        await pilot.press("escape", "escape")
        await settle(pilot, lambda: len(app.screen_stack) == 1)

        # the plan of the chain enumerate -> graph -> analyses, made by the host, submitted with `s`
        table.move_cursor(row=list(app.commands).index("analysis.analyses"))
        table.focus()
        await pilot.press("l")
        await settle(pilot, lambda: isinstance(app.screen, PlanView) and app.screen.is_mounted, delay=0.05)
        assert len(app.screen.rows) >= 3 and app.screen.plan_id is None
        await pilot.press("s")
        await settle(pilot, lambda: app.screen.plan_id, delay=0.05)
        view = app.screen
        for row in view.rows:
            assert world.wait_job(row["job"])["status"] == "succeeded", row
        await settle(pilot, poll(app, lambda: all(r["status"] == "succeeded" for r in view.rows)), delay=0.05)
        shot(app, "3-remote-plan")

        # watched: the job dashboard of the last step, with the log read from the host
        await pilot.press("down", "down", "enter")
        await settle(pilot, lambda: isinstance(app.screen, JobView) and app.screen.is_mounted)
        job_id = app.screen.job_id
        run_id = app.jobs[job_id]["run_id"]
        await settle(pilot, poll(app, lambda: app.session.logs.get(run_id)), delay=0.05)
        shot(app, "4-remote-job")

        # switching hosts keeps each place: here the lists of this computer, there the open job
        await pick_host(app, pilot, "local", "5-picker-connected")
        assert len(app.screen_stack) == 1 and not app.jobs and app.query_one("#jobs", DataTable).row_count == 0
        app.query_one("#tabs", TabbedContent).active = "presets-tab"
        await pick_host(app, pilot, "gpu1")
        await settle(pilot, lambda: isinstance(app.screen, JobView) and app.screen.job_id == job_id)
        assert app.query_one("#tabs", TabbedContent).active == "commands-tab"
        await settle(pilot, poll(app, lambda: app.query_one("#jobs", DataTable).row_count == len(view.rows)), delay=0.05)
        await pilot.press("escape", "escape")
        app.query_one("#tabs", TabbedContent).active = "runs-tab"
        await settle(pilot, lambda: app.query_one("#runs", DataTable).row_count == len(view.rows), delay=0.05)
        await pick_host(app, pilot, "local")
        assert app.query_one("#tabs", TabbedContent).active == "presets-tab"

    run(app, scenario)
    assert not list((world.local / "out" / "runs").glob("*"))       # the results stayed on the host
    assert len({c["forward"] for c in world.calls() if "forward" in c}) == 1


def test_a_lost_connection_is_shown_and_retried(world, monkeypatch):  # noqa: F811
    world.start_remote()
    app = make_app(LocalStub())

    async def scenario(pilot):
        await pick_host(app, pilot, "gpu1")
        await connected(app, pilot)
        monkeypatch.setenv("FAKE_SSH_DOWN", "1")
        app.session.remote.forward.close()                          # the forward (a child of this process) dies
        app.refresh_jobs()
        await settle(pilot, lambda: app.session.state == "lost", delay=0.05)
        assert "connection lost, retrying" in bar(app)
        shot(app, "6-lost")
        tries = app.session.tries
        app.session.retry_at = 0
        app.tick()
        await settle(pilot, lambda: app.session.tries > tries and app.session.state == "lost", delay=0.05)
        assert "invented-dest" not in bar(app)
        monkeypatch.delenv("FAKE_SSH_DOWN")
        app.session.retry_at = 0
        app.tick()
        await connected(app, pilot)
        assert app.session.tries == 0

    run(app, scenario)


def test_a_commit_mismatch_is_shown_and_asked_about_before_a_submit(world, monkeypatch):  # noqa: F811
    client = world.start_remote()
    monkeypatch.setattr(runs, "code_info", lambda *a, **k: {"commit": "0123456789abcdef"})
    app = make_app(LocalStub())

    async def scenario(pilot):
        await pick_host(app, pilot, "gpu1")
        await connected(app, pilot)
        assert "code differs: here 0123456789ab" in bar(app)
        shot(app, "7-mismatch")
        app.launch(app.commands["collection.enumerate"], {})
        await settle(pilot, lambda: isinstance(app.screen, CommandForm) and app.screen.query("#submit"))
        app.screen.query_one("#submit", Button).press()
        await settle(pilot, lambda: isinstance(app.screen, Confirm) and app.screen.query("#no"))
        app.screen.query_one("#no", Button).press()
        await settle(pilot, lambda: len(app.screen_stack) == 1)
        assert client.get("/v1/jobs")["items"] == []
        app.launch(app.commands["collection.enumerate"], {})
        await settle(pilot, lambda: isinstance(app.screen, CommandForm) and app.screen.query("#submit"))
        app.screen.query_one("#submit", Button).press()
        await settle(pilot, lambda: isinstance(app.screen, Confirm) and app.screen.query("#yes"))
        app.screen.query_one("#yes", Button).press()
        await settle(pilot, poll(app, lambda: app.jobs), delay=0.05)

    run(app, scenario)


def test_a_pipeline_goes_on_while_another_host_is_shown(world):  # noqa: F811
    world.start_remote()
    app = make_app(LocalStub())

    async def scenario(pilot):
        await pick_host(app, pilot, "gpu1")
        await connected(app, pilot)
        session = app.session
        session.chain = {"name": "two", "steps": [(app.commands[c].target, {}) for c in ("collection.enumerate", "graph.build")], "i": 0, "job": None, "yes": False,
                         "skip": False}
        app.chain_next(session)
        await pick_host(app, pilot, "local")

        def done():
            app.tick()
            return session.chain is None

        await settle(pilot, done, delay=0.1)
        jobs = world.client.get("/v1/jobs")["items"]
        assert sorted(j["stage"] for j in jobs) == sorted(app.commands[c].target for c in ("collection.enumerate", "graph.build"))
        assert world.wait_job(jobs[0]["job_id"])["status"] == "succeeded"

    run(app, scenario)


def test_a_host_without_a_daemon_offers_to_start_one(world):  # noqa: F811
    app = make_app(LocalStub())

    async def scenario(pilot):
        await pick_host(app, pilot, "gpu1")
        await settle(pilot, lambda: isinstance(app.screen, Confirm) and app.screen.query("#yes"), delay=0.05)
        assert "no daemon runs there" in bar(app)
        shot(app, "8-no-daemon")
        app.screen.query_one("#yes", Button).press()
        await connected(app, pilot)

    run(app, scenario)


def test_quitting_does_not_wait_for_a_host_that_does_not_answer(world, monkeypatch):  # noqa: F811
    asked, release = threading.Event(), threading.Event()

    def stuck(*a, **k):
        asked.set()
        release.wait(60)
        raise remote.RemoteError("gave up")

    monkeypatch.setattr(remote, "connect", stuck)
    app = make_app(LocalStub())

    async def scenario(pilot):
        await pick_host(app, pilot, "gpu1", "")
        assert asked.wait(30) and app.session.state == "connecting"      # the screen goes on while ssh hangs
        assert "connecting" in bar(app)
        shot(app, "9-connecting")
        await pilot.press("q")

    async def go():
        async with app.run_test(size=SIZE) as pilot:
            await pilot.pause()
            await scenario(pilot)

    try:
        asyncio.run(go())
        assert not release.is_set()                                      # the app ended while the call was still out
    finally:
        release.set()
        app.shutdown_hosts()


def test_the_picker_says_so_in_korean(world, monkeypatch):  # noqa: F811
    monkeypatch.setenv("LAWLEAN_LANG", "ko")
    app = make_app(LocalStub())

    async def scenario(pilot):
        assert "이 컴퓨터" in app.host_rows()[0][1] and "연결됨" in bar(app)
        await pilot.press("h")
        await settle(pilot, lambda: isinstance(app.screen, hostui.HostPicker))
        shot(app, "10-picker-ko")
        await pilot.press("escape")

    run(app, scenario)
