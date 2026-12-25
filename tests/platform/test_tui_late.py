# SPDX-License-Identifier: Apache-2.0
"""An answer that arrives when its screen is not there to draw it: not yet composed, or already popped."""
import asyncio

import pytest

from daemon_util import make_app, settle
from lawlean.tui.app import JobView, PlanView, RunView


class Stub:
    """A daemon with nothing in it."""
    port = 0

    def get(self, path):
        return {"items": []}


VIEWS = {
    "plan": (PlanView, lambda v: v.got_view(None)),                      # the answer to GET /v1/plans/<id>
    "plan-submitted": (PlanView, lambda v: v.submitted({"plan_id": "p", "steps": [], "jobs": []})),
    "job": (lambda: JobView("j"), lambda v: v.sampled({})),              # samples, log and job lists
    "run": (lambda: RunView("r", None), lambda v: v.show()),
}


@pytest.mark.parametrize("name", VIEWS)
def test_a_late_answer_does_not_draw_on_a_screen_without_widgets(name, monkeypatch):
    make, answer = VIEWS[name]
    monkeypatch.setattr("lawlean.tui.planscreen.live_rows", lambda done: [])
    monkeypatch.setattr("lawlean.tui.app.job_lines", lambda *a, **k: [])
    app = make_app(Stub())

    async def go():
        async with app.run_test(size=(140, 40)) as pilot:
            await pilot.pause()
            app.jobs["j"] = {"run_id": None}                # the job view draws only a job the app knows
            view = make()
            app.push_screen(view)
            assert app.screen is view and not view.query("Static")
            answer(view)                                   # the screen is shown, its widgets are not composed yet
            await settle(pilot, lambda: view.is_mounted)
            await app.pop_screen()
            assert view.is_mounted and not view.query("Static")     # textual keeps the flag on a removed screen
            answer(view)

    asyncio.run(go())
