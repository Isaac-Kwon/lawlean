# SPDX-License-Identifier: Apache-2.0
"""A submit whose answer is lost can be repeated: the TUI sends the same Idempotency-Key, a real daemon queues once."""
import asyncio

import pytest

from daemon_util import Daemon, make_app, make_corpus, settle
from lawlean.cli import schema
from lawlean.daemon import client as daemon_client
from lawlean.tui.app import PlanView


class LosesAnswers:
    """Passes every request on; while `lose` is set, the answer of a submit is dropped after the daemon has it."""

    def __init__(self, client):
        self.client, self.lose, self.keys = client, False, []
        self.port = client.port

    def __getattr__(self, name):
        return getattr(self.client, name)

    def post(self, path, body=None, headers=None):
        done = self.client.post(path, body, headers)
        if path in ("/v1/jobs", "/v1/plans"):
            self.keys.append(headers["Idempotency-Key"])
            if self.lose:
                raise daemon_client.Unreachable("daemon not reachable: timed out")
        return done


@pytest.fixture
def daemon(isolated):
    make_corpus(isolated)
    d = Daemon()
    d.start()
    try:
        yield d
    finally:
        d.stop()


def run(daemon, scenario) -> None:
    proxy = LosesAnswers(daemon.client)
    app = make_app(proxy)
    said: list[str] = []
    notify = app.notify
    app.notify = lambda message, **kw: (said.append(message), notify(message, **kw))

    async def go():
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause()
            await scenario(app, pilot, proxy, said)

    asyncio.run(go())


def jobs(daemon) -> list[dict]:
    return daemon.client.get("/v1/jobs")["items"]


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_a_job_form_repeated_after_a_lost_answer_queues_one_job(daemon, lang):
    async def scenario(app, pilot, proxy, said):
        app.lang = lang
        cmd = app.commands["collection.enumerate"]
        proxy.lose = True
        app.submit(cmd, {})
        assert len(jobs(daemon)) == 1
        assert ("is not queued twice" if lang == "en" else "두 번 들어가지 않으니") in said[-1]
        proxy.lose = False
        app.submit(cmd, {})
        assert len(jobs(daemon)) == 1 and proxy.keys[0] == proxy.keys[1]
        assert said[-1] == f"queued {jobs(daemon)[0]['job_id']}"
        app.submit(cmd, {})                                    # answered: the same form is now a new submission
        assert len(jobs(daemon)) == 2 and proxy.keys[2] != proxy.keys[0]
        proxy.lose = True
        app.submit(cmd, {})
        proxy.lose = False
        app.submit(cmd, {"workers": 1})                        # edited while the other is unknown: its own job
        assert len(jobs(daemon)) == 4 and proxy.keys[4] != proxy.keys[3]

    run(daemon, scenario)


def test_a_plan_repeated_with_s_after_a_lost_answer_is_queued_once(daemon):
    async def scenario(app, pilot, proxy, said):
        app.open_goal("analysis.analyses")
        await settle(pilot, lambda: isinstance(app.screen, PlanView) and app.screen.is_mounted)
        view = app.screen
        proxy.lose = True
        await pilot.press("s")
        await settle(pilot, lambda: any("Pressing s again is safe" in m for m in said))
        assert view.plan_id is None and len(jobs(daemon)) == len(view.rows)
        proxy.lose = False
        await pilot.press("s")
        await settle(pilot, lambda: view.plan_id)
        assert len(jobs(daemon)) == len(view.rows) and {j["plan_id"] for j in jobs(daemon)} == {view.plan_id}
        assert proxy.keys[0] == proxy.keys[1] and not app.unanswered

    run(daemon, scenario)


def test_a_pipeline_started_again_goes_on_from_the_unanswered_step(daemon):
    async def scenario(app, pilot, proxy, said):
        cmd = next(c for c in app.commands.values() if c.kind == "native" and c.name == "rules")
        proxy.lose = True
        app.submit(cmd, {})
        assert len(jobs(daemon)) == 1 and "Starting" in said[-1] and app.session.chain["i"] == 0
        proxy.lose = False
        app.submit(cmd, {})
        assert len(jobs(daemon)) == 1 and proxy.keys[0] == proxy.keys[1]
        assert app.session.chain["i"] == 1 and app.session.chain["job"] == jobs(daemon)[0]["job_id"]

    assert "rules" in schema.PIPELINES
    run(daemon, scenario)
