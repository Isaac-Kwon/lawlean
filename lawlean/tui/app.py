# SPDX-License-Identifier: Apache-2.0
"""`lawlean`: terminal client of the daemon. Job monitor, runs, stage launch and presets.

Quitting only detaches: jobs keep running in the daemon, and the next start attaches to them again. The job
detail replaces the old per-script dashboard (progress, rate, ETA, accepted and failed, log tail).
The daemon is started when none is running. The host picker (`h`) switches between this computer and the remote
hosts of the hosts file (lawlean/tui/hosts.py): every list, form and job view follows the selected host.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import uuid
from urllib.parse import urlencode

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen, Screen
from rich.text import Text
from textual.widgets import (Button, DataTable, Footer, Header, Label, ProgressBar, Static, TabbedContent,
                             TabPane)

from lawlean.cli import schema
from lawlean.daemon import client as daemon_client
from lawlean.daemon import remote
from lawlean.platform import config, hosts, stages
from lawlean.tui.forms import CommandForm
from lawlean.platform import view as viewdoc
from lawlean.tui import animation, planscreen, viewscreen
from lawlean.tui import hosts as hostui
from lawlean.tui.jobscreen import DEFAULT_INTERVAL, INTERVALS, TABS, job_lines, progress_lines, ui_lang

REFRESH = 1.0
LOG_TAIL = 8192
JOBS_HINT = "enter: dashboard (endpoints, workers, throughput, errors)   l: plan   c: cancel   p: stop   r: resume   q: detach"
RUNS_HINT = "enter: steps and results   a: adopt as the current run of its stage   q: detach"
COMMANDS_HINT = "enter: launch form   l: plan that reaches the command   q: detach"
PRESETS_HINT = "enter: launch with these values   d: delete the preset   q: detach"
GAPS = (0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0, 10.0, 30.0)


def rate_eta(job: dict, now: dt.datetime | None = None) -> str:
    """Rate and remaining time from the job's progress and start time."""
    p = job.get("progress") or {}
    if job.get("status") != "running" or not job.get("started_at") or not p.get("done") or not p.get("total"):
        return ""
    now = now or dt.datetime.now().astimezone()
    seconds = max(1.0, (now - dt.datetime.fromisoformat(job["started_at"])).total_seconds())
    left = (p["total"] - p["done"]) / (p["done"] / seconds)
    return f"{p['done'] / seconds * 60:.1f}/min, about {dt.timedelta(seconds=int(left))} left"


def fetch_log(client, run_id: str) -> list[str]:
    http = getattr(client, "http", None)
    if http is None:
        return []
    try:
        r = http.get(f"/v1/runs/{run_id}/files/logs/stage.log", headers={"Range": f"bytes=-{LOG_TAIL}"})
    except Exception:  # noqa: BLE001  (the log may not exist yet)
        return []
    if r.status_code not in (200, 206):
        return []
    return [x for x in r.content.decode("utf-8", "replace").replace("\r", "\n").split("\n") if x.strip()]


def parse_params(text: str, schema: dict) -> dict:
    """`k=v k2=v2` as in `lawlean-cli --set`; values are JSON where the schema is not a string."""
    out: dict = {}
    for item in text.split():
        key, sep, raw = item.partition("=")
        if not sep:
            raise ValueError(f"need k=v, got {item!r}")
        kind = schema.get(key, {}).get("type")
        value = raw
        if kind != "string":
            try:
                value = json.loads(raw)
            except ValueError:
                pass
        if kind == "array" and not isinstance(value, list):
            value = raw.split(",")
        out[key] = value
    return out


class Confirm(ModalScreen[bool]):
    BINDINGS = [Binding("escape", "no", "No")]

    def __init__(self, question: str):
        super().__init__()
        self.question = question

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.question, markup=False)
            with Horizontal():
                yield Button("No", id="no", variant="primary")
                yield Button("Yes", id="yes", variant="warning")

    @on(Button.Pressed)
    def pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "yes")

    def action_no(self) -> None:
        self.dismiss(False)


class JobView(Screen):
    """One job: progress, workers, recent errors and the log, with its controls."""
    BINDINGS = [Binding("escape", "app.pop_screen", "Back"), Binding("tab", "switch_tab", "Other tab"),
                Binding("1", "show_tab('state')", "Dashboard"), Binding("2", "show_tab('io')", "Live I/O"),
                Binding("3", "show_tab('progress')", "Progress state view"),
                Binding("comma", "io_rate(-1)", "Refresh faster"), Binding("full_stop", "io_rate(1)", "Refresh slower"),
                Binding("v", "show_view", "Steps and results"), Binding("c", "app.cancel_job", "Cancel job"),
                Binding("p", "app.pause_job", "Stop (resumable)"), Binding("r", "app.resume_job", "Resume"),
                Binding("space", "hold", "Hold"), Binding("plus", "workers(1)", "Workers +"),
                Binding("minus", "workers(-1)", "Workers -"),
                Binding("right_square_bracket", "gap(1)", "Gap +"),
                Binding("left_square_bracket", "gap(-1)", "Gap -")]

    def __init__(self, job_id: str):
        super().__init__()
        self.job_id = job_id
        self.asked: dict = {}          # controls sent and not yet reported back, so that keys add up
        self.tab = "state"             # "state" (dashboard), "io" (live input and output) or "progress" (the live excerpt)
        self.samples: dict | None = None
        self.interval = DEFAULT_INTERVAL
        self.io_timer = None

    def controls(self) -> dict | None:
        reported = ((self.app.jobs.get(self.job_id) or {}).get("progress") or {}).get("controls")
        if reported is None:
            return None
        self.asked = {k: v for k, v in self.asked.items() if reported.get(k) != v}
        return {**reported, **self.asked}

    def send(self, **change) -> None:
        self.app.io(lambda c: c.post(f"/v1/jobs/{self.job_id}/control", change),
                    lambda got: self.asked.update(change) if got else None)

    def action_switch_tab(self) -> None:
        keys = [k for k, _ in TABS]
        self.action_show_tab(keys[(keys.index(self.tab) + 1) % len(keys)])

    def action_show_tab(self, tab: str) -> None:
        self.tab = tab
        self.sync_poll()
        self.show()

    def sync_poll(self) -> None:
        """The Live I/O tab polls the daemon for samples while it is the visible tab of the visible screen, and only then."""
        if self.io_timer is not None:
            self.io_timer.stop()
            self.io_timer = None
        if self.tab == "io" and self.is_current:
            self.poll_io()
            self.io_timer = self.set_interval(self.interval, self.poll_io)

    def poll_io(self) -> None:
        self.app.io(lambda c: c.get(f"/v1/jobs/{self.job_id}/samples?limit=5"), self.sampled, tag="samples", quiet=True)

    def sampled(self, got) -> None:
        if got is not None:
            self.samples = got
            self.show()

    def action_io_rate(self, step: int) -> None:
        if self.tab == "io":
            near = min(range(len(INTERVALS)), key=lambda i: abs(INTERVALS[i] - self.interval))
            self.interval = INTERVALS[max(0, min(len(INTERVALS) - 1, near + step))]
            self.sync_poll()
            self.show()

    def on_screen_suspend(self) -> None:
        if self.io_timer is not None:
            self.io_timer.stop()
            self.io_timer = None

    def on_screen_resume(self) -> None:
        self.sync_poll()

    def action_show_view(self) -> None:
        job = self.app.jobs.get(self.job_id)
        if job and job["run_id"]:
            self.app.open_view(job["run_id"])

    def action_hold(self) -> None:
        c = self.controls()
        if c:
            self.send(paused=not c["paused"])

    def action_workers(self, step: int) -> None:
        c = self.controls()
        if c:
            top = c.get("workers_max") or c["workers"]          # the daemon reports the cap of this job (workercap.py)
            self.send(workers=max(1, min(top, c["workers"] + step)))

    def action_gap(self, step: int) -> None:
        c = self.controls()
        if c:
            near = min(range(len(GAPS)), key=lambda i: abs(GAPS[i] - c["gap"]))
            self.send(gap=GAPS[max(0, min(len(GAPS) - 1, near + step))])

    def compose(self) -> ComposeResult:
        yield Static("", id="jv-screen", markup=False)

    def on_mount(self) -> None:
        self.call_after_refresh(self.show)          # `lawlean --job` has no refresh tick to wait for
        job = self.app.jobs.get(self.job_id)
        if job:
            self.app.request_log(job["run_id"])

    def show(self) -> None:
        job = self.app.jobs.get(self.job_id)
        body = self.query("#jv-screen")       # empty before compose and after the pop (is_mounted stays True then)
        if not job or not body:
            return
        size = self.size
        lines = job_lines(job, self.app.log_tail(job["run_id"]), (max(40, size.width), max(10, size.height)),
                          glyphs=self.app.glyphs, tab=self.tab, now=self.app.clock(), samples=self.samples,
                          interval=self.interval, lang=ui_lang())
        body.first(Static).update(Text.from_ansi("\n".join(lines)))


class PlanView(Screen):
    """The steps of a plan: a preview of what `flow plan` makes for a goal (submit with `s`), or the plan the daemon runs, with
    waiting / running / done per step. Enter opens the job of a step."""
    BINDINGS = [Binding("escape", "app.pop_screen", "Back"), Binding("down", "move(1)", "Next"), Binding("up", "move(-1)", "Previous"),
                Binding("enter", "open_job", "Job"), Binding("s", "submit", "Submit the plan"),
                Binding("c", "cancel_plan", "Cancel the plan")]

    def __init__(self, plan: dict | None = None, plan_id: str | None = None):
        super().__init__()
        self.plan, self.plan_id = plan, plan_id
        self.rows: list[dict] = planscreen.preview_rows(plan) if plan else []
        self.at = 0

    def compose(self) -> ComposeResult:
        yield Static("", id="pv-screen", markup=False)

    def on_mount(self) -> None:
        self.refresh_plan()

    def refresh_plan(self) -> None:
        if self.plan_id:
            self.app.io(lambda c: c.get(f"/v1/plans/{self.plan_id}"), self.got_view, tag="plan")
        self.show()

    def got_view(self, view) -> None:
        if view:
            self.rows = planscreen.live_rows(view)
        self.show()

    def show(self) -> None:
        body = self.query("#pv-screen")       # an answer can arrive before compose or after the pop
        if not body:
            return
        size = self.size
        goal = self.plan["goal"] if self.plan else None
        title = f"plan for {goal['id']}" if goal else "plan"
        extra = []
        if self.plan and not self.plan_id:
            extra = [f"needs {p['step']}.{p['key']} {p['value']}: give it with `flow plan --set`" for p in self.plan["placeholders"]]
            extra += [f"reuse {r['step']}: run {r['run_id']}" for r in self.plan["reused"]]
        body.first(Static).update(Text.from_ansi("\n".join(planscreen.plan_lines(
            title, self.rows, (max(40, size.width), max(10, size.height)), self.at, self.app.glyphs, extra=extra,
            plan_id=self.plan_id))))

    def action_move(self, step: int) -> None:
        if self.rows:
            self.at = max(0, min(len(self.rows) - 1, self.at + step))
            self.show()

    def action_open_job(self) -> None:
        if self.plan_id and self.rows and self.rows[self.at]["job"] and self.rows[self.at]["job"] in self.app.jobs:
            self.app.push_screen(JobView(self.rows[self.at]["job"]))

    def action_submit(self) -> None:
        if not self.plan or self.plan_id:
            return
        from lawlean.cli import flowplan
        from lawlean.platform import executor
        try:
            flowplan.check_ready(self.plan)
        except executor.StageError as e:
            return self.app.notify(str(e), severity="error", markup=False)
        if not self.plan["jobs"]:
            return self.app.notify("nothing to submit: the plan has no steps", severity="error", markup=False)
        if flowplan.model_steps(self.plan):
            self.app.push_screen(Confirm(flowplan.confirm_text(self.plan)),
                                 lambda yes: self.app.guard(self.send) if yes else None)
        else:
            self.app.guard(self.send)

    def send(self) -> None:
        from lawlean.cli import flowplan
        if self.plan_id:
            return
        app, s, body = self.app, self.app.session, self.plan["jobs"]
        key = app.submit_key(s, body)

        def done(plan) -> None:
            app.answered(s, body)
            self.submitted(plan)

        app.io(lambda c: flowplan.submit(c, self.plan, key), done,
               fail=lambda e: app.submit_failed(s, body, e, "unknown_plan"), tag="submit")

    def submitted(self, done) -> None:
        if done:
            self.plan_id = done["plan_id"]
            self.rows = planscreen.live_rows(done)
            self.app.notify(f"plan {self.plan_id} queued: {len(self.rows)} jobs", markup=False)
            self.app.refresh_jobs()
            self.show()

    def action_cancel_plan(self) -> None:
        if self.plan_id:
            self.app.push_screen(Confirm(f"Cancel plan {self.plan_id}?"), lambda yes: self.cancel() if yes else None)

    def cancel(self) -> None:
        self.app.io(lambda c: c.post(f"/v1/plans/{self.plan_id}/cancel"), lambda _: self.refresh_plan())


class RunView(Screen):
    """The step view and the result view of one run, from its view.json. `tab` switches between them, up and down
    scroll the result view. A run without view.json says so."""
    BINDINGS = [Binding("escape", "app.pop_screen", "Back"), Binding("tab", "switch", "Steps / results"),
                Binding("down", "scroll(1)", "Scroll"), Binding("up", "scroll(-1)", "Scroll"),
                Binding("t", "job", "Job")]

    def __init__(self, run_id: str, doc: dict | None):
        super().__init__()
        self.run_id, self.doc = run_id, doc
        self.mode, self.top = "steps", 0

    def compose(self) -> ComposeResult:
        yield Static("", id="rv-screen", markup=False)

    def on_mount(self) -> None:
        self.show()

    def action_switch(self) -> None:
        self.mode = "results" if self.mode == "steps" else "steps"
        self.show()

    def action_job(self) -> None:
        """The job of this run (the newest one the daemon lists), or a note when the run was not started through the daemon."""
        found = [j for j in self.app.jobs.values() if j.get("run_id") == self.run_id]
        if found:
            self.app.push_screen(JobView(found[-1]["job_id"]))
        else:
            self.app.notify("no job of this run in the daemon (a run started outside it: lawlean --attach)", markup=False)

    def action_scroll(self, step: int) -> None:
        if self.mode == "results" and self.doc:
            self.top = max(0, min(len(self.doc["views"]) - 1, self.top + step))
            self.show()

    def lines(self, size: tuple[int, int]) -> list[str]:
        from lawlean.platform import dashkit
        if not self.doc:
            return viewscreen.missing_lines(size, dashkit.Theme(self.app.glyphs), self.run_id)
        if self.mode == "steps":
            return viewscreen.step_lines(self.doc, size, glyphs=self.app.glyphs)
        return viewscreen.result_lines(self.doc, size, self.top, glyphs=self.app.glyphs)

    def show(self) -> None:
        body = self.query("#rv-screen")
        if not body:
            return
        size = self.size
        body.first(Static).update(Text.from_ansi("\n".join(self.lines((max(40, size.width), max(10, size.height))))))


class Lawlean(App):
    TITLE = "lawlean"
    CSS = """
    .dialog { width: 80%; height: auto; max-height: 90%; border: thick $primary; background: $surface; padding: 1 2; }
    ModalScreen { align: center middle; }
    .dialog Horizontal { height: auto; }
    DataTable { height: 1fr; }
    #hostbar { height: 1; padding: 0 1; background: $boost; }
    #host-list { height: auto; max-height: 20; }
    #detail { height: 14; border-top: solid $primary; }
    #log { height: 1fr; }
    #jobs-hint, .tab-hint { height: 1; color: $text-muted; padding: 0 1; }
    #jv-screen, #rv-screen, #pv-screen { height: 1fr; }
    #form { padding: 1 2; }
    .form-title { text-style: bold; }
    .opt-label { margin-top: 1; }
    .opt-row { height: auto; }
    .opt-row Input { width: 1fr; }
    .pick { width: 10; }
    #pick-list { height: 1fr; }
    """
    BINDINGS = [
        Binding("q", "quit", "Detach"),
        Binding("h", "hosts", "Host"),
        Binding("c", "cancel_job", "Cancel job"),
        Binding("p", "pause_job", "Pause job"),
        Binding("r", "resume_job", "Resume job"),
        Binding("a", "adopt", "Adopt run"),
        Binding("l", "plan", "Plan (command) / plan of job"),
        Binding("d", "delete_preset", "Delete preset"),
        Binding("f5", "refresh", "Refresh"),
        Binding("ctrl+k", "stop_daemon", "Stop daemon"),
    ]

    glyphs = "unicode"

    def clock(self) -> float:
        """Now, for ages on screen; tests replace it so that no screen depends on the wall clock."""
        return time.time()

    def __init__(self, client, refresh: float = REFRESH, cfg=None, plan_id: str | None = None, job_id: str | None = None,
                 host: str | None = None):
        """``client`` is this computer's daemon (None: connect when this computer is selected); ``host`` is the alias
        shown first."""
        super().__init__()
        animation.install(self)
        self.refresh_every, self.open_plan, self.open_job_id = refresh, plan_id, job_id
        self.cfg = cfg or config.load()
        self.sessions = {hostui.LOCAL: hostui.Session(hostui.LOCAL, client)}
        first = host or hostui.LOCAL
        self.session = self.sessions.setdefault(first, hostui.Session(first))
        self.closing = False
        self.lang = ui_lang()
        self.unanswered: dict[str, str] = {}      # (host, request) -> Idempotency-Key of a submit not yet answered
        self.commands = {c.id: c for c in schema.commands()}
        self.by_target = {c.target: c for c in schema.commands() if c.kind != "native"}

    # what the screens show is what is known of the selected host
    client = property(lambda self: self.session.client)
    jobs = property(lambda self: self.session.jobs)
    stage_list = property(lambda self: self.session.stages)
    presets = property(lambda self: self.session.presets)
    chain = property(lambda self: self.session.chain)

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("", id="hostbar", markup=False)
        with TabbedContent(id="tabs"):
            with TabPane("Jobs", id="jobs-tab"):
                yield Static(JOBS_HINT, id="jobs-hint", markup=False)
                yield DataTable(id="jobs", cursor_type="row")
                with Vertical(id="detail"):
                    yield Static("", id="summary", markup=False)
                    yield ProgressBar(id="bar", show_eta=False)
                    yield Static("", id="log", markup=False)
            with TabPane("Runs", id="runs-tab"):
                yield Static(RUNS_HINT, id="runs-hint", classes="tab-hint", markup=False)
                yield DataTable(id="runs", cursor_type="row")
            with TabPane("Commands", id="commands-tab"):
                yield Static(COMMANDS_HINT, id="commands-hint", classes="tab-hint", markup=False)
                yield DataTable(id="commands", cursor_type="row")
            with TabPane("Presets", id="presets-tab"):
                yield Static(PRESETS_HINT, id="presets-hint", classes="tab-hint", markup=False)
                yield DataTable(id="presets", cursor_type="row")
        yield Footer()

    def on_mount(self) -> None:
        for table_id, cols in (("jobs", ("job", "stage", "status", "progress", "run")),
                               ("runs", ("run", "status", "current", "model", "created")),
                               ("commands", ("command", "kind", "class", "summary")),
                               ("presets", ("preset", "stage", "params"))):
            self.query_one(f"#{table_id}", DataTable).add_columns(*cols)
        self.show_host()
        if self.session.client is None:
            self.connect(self.session, ask=True)
        self.action_refresh()
        self.set_interval(self.refresh_every, self.tick)
        if self.open_plan and self.session.local:
            self.push_screen(PlanView(plan_id=self.open_plan))
            self.open_plan = None
        if self.open_job_id and self.session.local:                 # `lawlean --job ID`
            self.open_first_job()

    def on_unmount(self) -> None:
        self.closing = True
        for s in self.sessions.values():
            s.stop()

    def shutdown_hosts(self, wait: float = 5.0) -> None:
        """After the app has ended: give the threads a moment, then close every forward this process opened."""
        self.closing = True
        for s in self.sessions.values():
            s.stop()
        for s in self.sessions.values():
            s.join(wait)
        remote.close_all()

    # ---------- calls ----------

    def io(self, work, ok=None, *, session=None, fail=None, tag: str | None = None, quiet: bool = False,
           always: bool = False) -> None:
        """``work(client)`` against the daemon of a host, then ``ok(result)`` on the UI thread. This computer's daemon is
        called here; a remote one on the session's thread. ``tag``: not queued again while unanswered. ``always``: run
        ``ok``/``fail`` although another host has been selected meanwhile."""
        s = session or self.session
        if s.inline:
            try:
                got = work(s.client)
            except daemon_client.DaemonError as e:
                self.failed(s, e, fail, quiet)
                return
            if ok:
                ok(got)
            return
        if s.state != "connected":
            if not quiet:
                self.notify(hostui.t("not_connected", self.lang, host=s.alias), severity="warning", markup=False)
            return
        if tag:
            if tag in s.pending:
                return
            s.pending.add(tag)
        client = s.client

        def answered(got, error) -> None:
            if tag:
                s.pending.discard(tag)
            if s.client is not client or not (always or s is self.session):
                return
            if error is not None:
                self.failed(s, error, fail, quiet)
            elif ok:
                ok(got)

        def job() -> None:
            if self.closing:
                return
            try:
                got, error = work(client), None
            except daemon_client.DaemonError as e:
                got, error = None, e
            except Exception as e:  # noqa: BLE001  (shown on the screen; the thread goes on)
                got, error = None, daemon_client.DaemonError(f"{type(e).__name__}: {e}")
            self.post_message(hostui.Done(lambda: answered(got, error)))

        s.submit(job)

    def failed(self, s, error, fail, quiet: bool) -> None:
        lost = not s.local and isinstance(error, daemon_client.Unreachable)
        if lost and s.state == "connected":
            s.lost("")                              # the next try says why, if it fails too
            self.show_host()
        if fail:
            fail(error)
        elif not quiet and not lost:
            self.notify(str(error), severity="error", markup=False)

    @on(hostui.Done)
    def done(self, message: hostui.Done) -> None:
        # an answer can arrive while the app is closing and its widgets are already gone
        if not self.closing and self.screen_stack and self.screen_stack[0].query("#jobs"):
            message.fn()

    # ---------- hosts ----------

    def connect(self, s, ask: bool = False, start: bool = False) -> None:
        """Connect a host on its thread. ``ask``: offer to start a daemon when none runs there."""
        if s.state == "connecting":
            return
        again = s.state in ("lost", "failed")
        s.state = "connecting"
        s.pending.clear()

        def opened(got: dict) -> None:
            s.apply(got)
            self.show_host()
            if s is self.session:
                self.action_refresh()

        def refused(error: Exception) -> None:
            no_daemon = isinstance(error, remote.NoDaemon)
            s.state = "lost" if again else "no_daemon" if no_daemon else "failed"
            s.problem, s.latency = str(error), None
            if s.state != "no_daemon":
                s.plan_retry()
            self.show_host()
            if again or s is not self.session:
                return
            if not no_daemon:
                self.notify(str(error), severity="error", markup=False)
            elif ask:
                self.push_screen(Confirm(hostui.t("start", self.lang, host=s.alias)),
                                 lambda yes: self.connect(s, start=True) if yes else None)

        def job() -> None:
            if self.closing:
                return
            try:
                got, error = s.open(self.cfg, start), None
            except Exception as e:  # noqa: BLE001  (unknown alias, ssh down, a daemon that does not start)
                got, error = None, e
            if self.closing:
                if got and got.get("remote"):
                    got["remote"].close()
                return
            self.post_message(hostui.Done(lambda: opened(got) if error is None else refused(error)))

        s.submit(job)
        self.show_host()

    def host_rows(self) -> list[tuple[str, str, str]]:
        try:
            known = hosts.load(self.cfg.workspace)
        except hosts.HostError:
            known = {}
        rows = [(hostui.LOCAL, hostui.t("local", self.lang), self.sessions[hostui.LOCAL].describe(self.lang))]
        for alias, h in known.items():
            s = self.sessions.get(alias)
            rows.append((alias, h.profile or hostui.t("remote", self.lang),
                         s.describe(self.lang) if s else hostui.t("off", self.lang)))
        return rows

    def show_host(self) -> None:
        """The host bar, the subtitle and the open picker."""
        if not self.screen_stack or self.closing:
            return
        s = self.session
        for bar in self.screen_stack[0].query("#hostbar"):
            bar.update(f"{hostui.t('bar', self.lang, host=s.alias)}   {s.describe(self.lang)}")
        self.sub_title = f"daemon on 127.0.0.1:{getattr(s.client, 'port', '?')}" if s.local else f"host {s.alias}"
        if isinstance(self.screen, hostui.HostPicker):
            self.screen.redraw()

    def action_hosts(self) -> None:
        if isinstance(self.screen, hostui.HostPicker):
            return
        problem = ""
        try:
            if not hosts.load(self.cfg.workspace):
                problem = hostui.t("no_hosts", self.lang)
        except hosts.HostError as e:
            problem = str(e)
        self.push_screen(hostui.HostPicker(self.host_rows, self.session.alias, self.lang, problem),
                         lambda alias: self.switch_host(alias) if alias else None)

    def switch_host(self, alias: str) -> None:
        """Show another host as it was left. Selecting the current one reconnects it when it is not connected."""
        s = self.sessions.get(alias)
        if s is None:
            s = self.sessions[alias] = hostui.Session(alias)
        if s is not self.session:
            self.leave()
            self.session = s
            main = self.screen_stack[0]
            for table in main.query(DataTable):
                if table.id != "commands":
                    table.clear()
            main.query_one("#tabs", TabbedContent).active = s.tab
            self.show_all()
            for reopen in s.screens:
                reopen()
            s.screens = []
        if s.state == "connected":
            self.action_refresh()
        elif s.state != "connecting":
            s.tries, s.state = 0, "off"
            self.connect(s, ask=True)
        self.show_host()

    def leave(self) -> None:
        """Remember the place on the current host: tab, cursors and the open screens; then go back to the lists."""
        s, main = self.session, self.screen_stack[0]
        s.tab = main.query_one("#tabs", TabbedContent).active
        for table in main.query(DataTable):
            s.cursors[table.id] = self.selected(table) or s.cursors.get(table.id)
        s.screens = [f for screen in self.screen_stack[1:] if (f := self.reopener(screen))]
        while len(self.screen_stack) > 1:
            self.pop_screen()

    def reopener(self, screen):
        """A function that opens ``screen`` again, or None for a screen that is not kept (a picker, a question)."""
        if isinstance(screen, JobView):
            job_id, tab = screen.job_id, screen.tab

            def job() -> None:
                view = JobView(job_id)
                view.tab = tab
                self.push_screen(view)
            return job
        if isinstance(screen, PlanView):
            plan, plan_id, at = screen.plan, screen.plan_id, screen.at

            def plan_view() -> None:
                view = PlanView(plan=plan, plan_id=plan_id)
                view.at = at
                self.push_screen(view)
            return plan_view
        if isinstance(screen, RunView):
            run_id, doc = screen.run_id, screen.doc
            return lambda: self.push_screen(RunView(run_id, doc))
        if isinstance(screen, CommandForm) and screen.is_mounted:
            cmd, values = screen.cmd, screen.texts()
            return lambda: self.launch(cmd, {k: v for k, v in values.items() if v})
        return None

    def guard(self, then) -> None:
        """Before work is submitted: ask when the code of the host differs from this checkout."""
        s = self.session
        if not s.mismatch:
            return then()
        self.push_screen(Confirm(hostui.t("submit_anyway", self.lang, host=s.alias, here=s.mismatch[0], there=s.mismatch[1])),
                         lambda yes: then() if yes and self.session is s else None)

    def tick(self) -> None:
        """Every refresh interval: the lists of the selected host, pipelines on the others, lost connections."""
        if not self.screen_stack or self.closing:
            return
        for s in list(self.sessions.values()):
            if s.state in ("lost", "failed") and time.monotonic() >= s.retry_at and (s is self.session or s.chain):
                self.connect(s)
            elif s is not self.session and s.chain and s.state == "connected":
                self.poll(s)
        self.refresh_jobs()

    # ---------- data ----------

    def open_view(self, run_id: str) -> None:
        """Open the step and result view of a run (its view.json through the daemon), or say it has none."""
        local = self.session.local

        def work(c):
            try:
                return c.get(f"/v1/runs/{run_id}/view")
            except daemon_client.Unreachable:
                if not local:
                    raise
            except daemon_client.DaemonError:
                pass
            return None

        self.io(work, lambda doc: self.push_screen(
            RunView(run_id, doc if isinstance(doc, dict) and not viewdoc.validate(doc) else None)), tag="view")

    def choices(self, cmd, option, got) -> None:
        """The values of an option: of this computer, or of the selected host through its daemon."""
        if self.session.local:
            from lawlean.cli import groups
            return got(groups.resolve_choices(self.cfg, cmd.group, cmd.name, option.name)["items"])
        query = urlencode({"group": cmd.group, "command": cmd.name, "option": option.name, "limit": 1000})
        self.io(lambda c: c.get(f"/v1/cli/choices?{query}"), lambda res: got(res["items"]))

    @staticmethod
    def fill(table: DataTable, rows: dict[str, tuple], want: str | None = None) -> None:
        """Replace the rows, keeping the cursor on the same key (or putting it on ``want``)."""
        old = want if want in rows else Lawlean.selected(table)
        table.clear()
        for key, row in rows.items():
            table.add_row(*[str(c) for c in row], key=key)
        if old in rows:
            table.move_cursor(row=list(rows).index(old))

    @staticmethod
    def selected(table: DataTable) -> str | None:
        if not table.row_count:
            return None
        return table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value

    def fill_table(self, table_id: str, rows: dict[str, tuple]) -> None:
        cursors = self.session.cursors
        want = cursors.get(table_id)
        self.fill(self.screen_stack[0].query_one(f"#{table_id}", DataTable), rows, want)
        if want in rows:
            del cursors[table_id]

    def show_all(self) -> None:
        """Every list, from what is known of the selected host."""
        self.fill_table("commands", {k: (k, c.kind, c.resource_class, c.summary) for k, c in self.commands.items()})
        self.show_jobs()
        self.fill_table("runs", self.session.runs)
        self.show_presets()

    def show_jobs(self) -> None:
        rows = {}
        for key, j in self.jobs.items():
            p = j.get("progress") or {}
            done = f"{p['done']}/{p['total']}" if p.get("total") else ""
            rows[key] = (key, j["stage"], j["status"], done, j["run_id"] or "")
        self.fill_table("jobs", rows)
        self.show_detail()

    def show_presets(self) -> None:
        self.fill_table("presets", {k: (k, p["stage"], json.dumps(p["params"], ensure_ascii=False))
                                    for k, p in self.presets.items()})

    def poll(self, s) -> None:
        """The jobs of a host (and, for a remote one, how long it takes to answer)."""
        def work(c):
            latency = None
            if not s.local:
                began = time.monotonic()
                c.get("/v1/health")
                latency = max(1, round((time.monotonic() - began) * 1000))
            return latency, c.get("/v1/jobs?limit=200")

        def got(result) -> None:
            latency, jobs = result
            if jobs is None or not self.screen_stack:
                return
            s.latency = latency
            s.jobs = {j["job_id"]: j for j in jobs["items"]}
            if s is self.session:
                if not s.local:
                    self.show_host()
                self.show_jobs()
                if isinstance(self.screen, JobView):
                    self.request_log((self.jobs.get(self.screen.job_id) or {}).get("run_id"))
                    self.screen.show()
                elif isinstance(self.screen, PlanView):
                    self.screen.refresh_plan()
                else:
                    self.request_log((self.highlighted_job() or {}).get("run_id"))
                if self.open_job_id:
                    self.open_first_job()
                if self.open_plan:
                    plan_id, self.open_plan = self.open_plan, None
                    self.push_screen(PlanView(plan_id=plan_id))
            self.advance_chain(s)

        self.io(work, got, session=s, tag="jobs", always=True, quiet=not s.inline)

    def refresh_jobs(self) -> None:
        self.poll(self.session)

    def open_first_job(self) -> None:
        job_id, self.open_job_id = self.open_job_id, None
        if job_id in self.jobs:
            self.push_screen(JobView(job_id))
        else:
            self.notify(f"no job {job_id}: see the Jobs tab", severity="error", markup=False)

    def highlighted_job(self) -> dict | None:
        if not self.screen_stack:              # a late event while the app is closing
            return None
        return self.jobs.get(self.selected(self.screen_stack[0].query_one("#jobs", DataTable)) or "")

    def show_detail(self) -> None:
        if not self.screen_stack:              # a late event while the app is closing
            return
        main = self.screen_stack[0]
        job = self.highlighted_job()
        summary, bar, log = (main.query_one("#summary", Static), main.query_one("#bar", ProgressBar),
                             main.query_one("#log", Static))
        if not job:
            summary.update("No jobs yet. Launch one from the Commands tab.")
            bar.update(total=None, progress=0)
            log.update("")
            return
        p = job.get("progress") or {}
        failed = f", failed {p['failed']}" if p.get("failed") else ""
        lines = [f"{job['stage']} {job['status']}{failed}  {rate_eta(job, dt.datetime.fromtimestamp(self.clock(), dt.timezone.utc))}".rstrip(),
                 f"run {job['run_id'] or '-'}  {json.dumps(job.get('scope') or {}, ensure_ascii=False)}"]
        if job.get("waiting_for"):
            lines.append("waits for " + ", ".join(job["waiting_for"]))
        lines += progress_lines(job)
        if job.get("error"):
            lines.append(f"error: {job['error']}")
        summary.update("\n".join(lines))
        bar.update(total=p.get("total"), progress=p.get("done") or 0)
        log.update("\n".join(self.log_tail(job["run_id"])[-7:]))

    def log_tail(self, run_id: str | None) -> list[str]:
        """The end of a run's log: read now from this computer, or what was last fetched from a host."""
        if not run_id:
            return []
        if self.session.local:
            return fetch_log(self.client, run_id)
        return self.session.logs.get(run_id, [])

    def request_log(self, run_id: str | None) -> None:
        s = self.session
        if s.local or not run_id:
            return

        def got(lines: list[str]) -> None:
            s.logs[run_id] = lines
            if isinstance(self.screen, JobView):
                self.screen.show()
            else:
                self.show_detail()

        self.io(lambda c: fetch_log(c, run_id), got, tag=f"log:{run_id}", quiet=True)

    def action_refresh(self) -> None:
        if not self.screen_stack:
            return
        s = self.session
        self.show_all()

        def got(result) -> None:
            if result:
                s.stages = {x["id"]: x for x in result["items"]}

        self.io(lambda c: c.get("/v1/stages"), got, tag="stages", quiet=not s.inline)
        self.refresh_runs()
        self.refresh_presets()
        self.refresh_jobs()

    def refresh_runs(self) -> None:
        s = self.session

        def got(result) -> None:
            if result and self.screen_stack:
                s.runs = {r["run_id"]: (r["run_id"], r["status"], "*" if r.get("current") else "", r.get("model") or "",
                                        r["created_at"]) for r in result["items"]}
                self.fill_table("runs", s.runs)

        self.io(lambda c: c.get("/v1/runs?limit=200"), got, tag="runs", quiet=not s.inline)

    def refresh_presets(self) -> None:
        s = self.session

        def got(result) -> None:
            if result and self.screen_stack:
                s.presets = {p["name"]: p for p in result["items"]}
                self.show_presets()

        self.io(lambda c: c.get("/v1/presets"), got, tag="presets", quiet=not s.inline)

    # ---------- actions ----------

    @on(DataTable.RowHighlighted, "#jobs")
    def job_highlighted(self) -> None:
        self.show_detail()
        self.request_log((self.highlighted_job() or {}).get("run_id"))

    @on(DataTable.RowSelected, "#jobs")
    def job_selected(self, event: DataTable.RowSelected) -> None:
        self.push_screen(JobView(event.row_key.value))

    @on(TabbedContent.TabActivated)
    def tab_changed(self, event: TabbedContent.TabActivated) -> None:
        if event.pane.id == "runs-tab":
            self.refresh_runs()
        elif event.pane.id == "presets-tab":
            self.refresh_presets()

    @on(DataTable.RowSelected, "#runs")
    def run_selected(self, event: DataTable.RowSelected) -> None:
        self.open_view(event.row_key.value)

    @on(DataTable.RowSelected, "#commands")
    def command_selected(self, event: DataTable.RowSelected) -> None:
        self.launch(self.commands[event.row_key.value], {})

    @on(DataTable.RowSelected, "#presets")
    def preset_selected(self, event: DataTable.RowSelected) -> None:
        preset = self.presets[event.row_key.value]
        cmd = self.by_target.get(preset["stage"])
        if cmd:
            self.launch(cmd, preset["params"])

    def launch(self, cmd: schema.Command, initial: dict) -> None:
        self.push_screen(CommandForm(self.cfg, cmd, initial, self.choices), self.launched)

    def launched(self, req: dict | None) -> None:
        """The form was submitted: save the preset, ask once when a model is called, queue the jobs."""
        if not req:
            return
        cmd, values = req["command"], req["values"]
        if req["preset_name"] and cmd.kind != "native":
            params = {k: v for k, v in values.items() if k in schema.stages.get(cmd.target).params}
            name = req["preset_name"]
            self.io(lambda c: c.put(f"/v1/presets/{name}", {"name": name, "stage": cmd.target, "params": params}),
                    lambda _: self.refresh_presets())
        if cmd.resource_class != "llm" or values.get("yes"):
            return self.guard(lambda: self.submit(cmd, values))
        scope = ", ".join(values.get("law") or []) or "as configured (may be the whole plan)"
        model = values.get("model") or "the backend default"
        where = "" if self.session.local else f"\nHost: {self.session.alias}"
        self.push_screen(Confirm(f"{cmd.id} calls a model and can cost money.\nScope: {scope}\nModel: {model}{where}\n"
                                 "Submit?"),
                         lambda yes: self.guard(lambda: self.submit(cmd, {**values, "yes": True})) if yes else None)

    # A submit carries an Idempotency-Key that stays with its request until the daemon answers it (as the web client
    # does), so repeating a submit whose answer was lost gives the job or plan already queued, not a second one.

    def submit_key(self, s, body) -> str:
        return self.unanswered.setdefault(json.dumps([s.alias, body], sort_keys=True), uuid.uuid4().hex)

    def answered(self, s, body) -> None:
        self.unanswered.pop(json.dumps([s.alias, body], sort_keys=True), None)

    def submit_failed(self, s, body, error, unknown: str, **words) -> bool:
        """Say what a failed submit means; -> True when its outcome is unknown (no answer: the key is kept)."""
        if isinstance(error, daemon_client.Unreachable):
            self.notify(hostui.t(unknown, self.lang, why=error, **words), severity="warning", markup=False, timeout=20)
            return True
        self.answered(s, body)
        self.notify(str(error), severity="error", markup=False)
        return False

    def submit(self, cmd: schema.Command, values: dict) -> None:
        from lawlean.platform import executor
        s = self.session
        if cmd.kind == "native":
            from lawlean.cli import pipeline
            steps = pipeline.steps_of(cmd.name)
            if values.get("from_stage"):
                steps = steps[schema.PIPELINES[cmd.name][1].index(values["from_stage"]):]
            c = s.chain
            if not (c and c.get("unanswered") and (c["name"], c["steps"]) == (cmd.id, steps)):   # else: go on with it
                s.chain = {"name": cmd.id, "steps": steps, "i": 0, "job": None, "yes": bool(values.get("yes")),
                           "skip": cmd.name in schema.SKIP_MISSING}
            return self.chain_next(s)

        def work(c):
            from lawlean.cli.hostcmd import lookup_of
            from lawlean.cli.main import job_requests
            try:
                stage = stages.get(cmd.target)
                params = {k: v for k, v in values.items() if k in stage.params}
                bodies = job_requests(self.cfg, stage.id, params, values.get("input_run", []),
                                      [] if "law" in stage.params else values.get("law", []), values.get("article", []),
                                      values.get("base_run"), values.get("preset"), 0, False, bool(values.get("yes")),
                                      lookup=None if s.local else lookup_of(c))
            except (executor.StageError, ValueError, KeyError) as e:
                return [], [str(e)]
            sent = []
            for body in bodies:
                key = {"Idempotency-Key": self.submit_key(s, body)}
                try:
                    sent.append((body, c.post("/v1/jobs", body, key)["job_id"], None))
                except daemon_client.DaemonError as e:
                    sent.append((body, None, e))
            return sent, []

        def got(result) -> None:
            sent, errors = result
            for error in errors:                                     # nothing was sent
                self.notify(error, severity="error", markup=False)
            queued = []
            for body, job_id, error in sent:
                if error is None:
                    self.answered(s, body)
                    queued.append(job_id)
                else:
                    self.submit_failed(s, body, error, "unknown_job")
            if queued:
                self.notify(f"queued {', '.join(queued)}", markup=False)
                self.screen_stack[0].query_one("#tabs", TabbedContent).active = "jobs-tab"
                self.refresh_jobs()

        self.io(work, got)

    def chain_next(self, s) -> None:
        """Queue the next step of a running pipeline once the one before it has succeeded."""
        c = s.chain
        if not c:
            return
        where = "" if s.local else f"{s.alias}: "
        if c["i"] >= len(c["steps"]):
            self.notify(f"{where}{c['name']} finished", markup=False)
            s.chain = None
            return
        stage, params = c["steps"][c["i"]]
        from lawlean.cli import pipeline
        why = pipeline.skip_reason(self.cfg, stage, params) if c["skip"] and s.local else None      # a host knows its own data
        if why:
            self.notify(f"{c['name']}: {stage} skipped: {why}", markup=False)
            c["i"] += 1
            return self.chain_next(s)
        c["job"], c["unanswered"] = None, False
        body = {"stage": stage, "params": params}
        key = {"Idempotency-Key": self.submit_key(s, body)}

        def queued(job: dict) -> None:
            self.answered(s, body)
            c["job"], c["i"] = job["job_id"], c["i"] + 1
            self.notify(f"{where}{c['name']}: step {c['i']}/{len(c['steps'])} {stage} queued", markup=False)
            if s is self.session:
                self.screen_stack[0].query_one("#tabs", TabbedContent).active = "jobs-tab"

        def refused(e) -> None:
            if c["skip"] and e.code == "missing_input":
                self.answered(s, body)      # `pipeline official`: a step without its data is skipped
                self.notify(f"{where}{c['name']}: {stage} skipped: {e}", markup=False)
                c["i"] += 1
                return self.chain_next(s)
            if self.submit_failed(s, body, e, "unknown_chain", step=stage, name=c["name"]):
                c["unanswered"] = True                           # kept: starting the pipeline again goes on here
            else:
                s.chain = None

        self.io(lambda client: client.post("/v1/jobs", body, key), queued, session=s, fail=refused, always=True)

    def advance_chain(self, s) -> None:
        c = s.chain
        job = c and s.jobs.get(c["job"] or "")
        if not job:
            return
        if job["status"] == "succeeded":
            self.chain_next(s)
        elif job["status"] in ("failed", "cancelled", "interrupted"):
            self.notify(f"{c['name']} stopped: {job['stage']} {job['status']}", severity="error", markup=False)
            s.chain = None

    def current_job(self) -> str | None:
        """The job of the open job view, else the selected one."""
        for screen in reversed(self.screen_stack):
            if isinstance(screen, JobView):
                return screen.job_id
        return self.selected(self.screen_stack[0].query_one("#jobs", DataTable))

    def _job_action(self, action: str, job_id: str | None = None) -> None:
        job_id = job_id or self.current_job()
        if not job_id:
            return

        def refused(e) -> None:
            self.notify(str(e), severity="error", markup=False)
            self.refresh_jobs()

        self.io(lambda c: c.post(f"/v1/jobs/{job_id}/{action}"), lambda _: self.refresh_jobs(), fail=refused)

    def action_pause_job(self) -> None:
        self._job_action("pause")

    def action_cancel_job(self) -> None:
        job_id, s = self.current_job(), self.session
        if job_id:
            self.push_screen(Confirm(f"Cancel job {job_id}?"),
                             lambda yes: self._job_action("cancel", job_id) if yes and self.session is s else None)

    def action_resume_job(self) -> None:
        self._job_action("resume")

    def action_plan(self) -> None:
        """On the Commands tab: the plan that reaches the selected command. On the Jobs tab: the plan of the selected job."""
        main = self.screen_stack[0]
        tab = main.query_one("#tabs", TabbedContent).active
        if tab == "commands-tab":
            command = self.selected(main.query_one("#commands", DataTable))
            if command and self.commands[command].kind != "native":
                self.open_goal(command)
        elif tab == "jobs-tab":
            job = self.highlighted_job()
            if job and job.get("plan_id"):
                self.push_screen(PlanView(plan_id=job["plan_id"]))
            elif job:
                self.notify("this job was not submitted as part of a plan", markup=False)

    def open_goal(self, goal: str) -> None:
        def show(plan: dict) -> None:
            self.push_screen(PlanView(plan=plan))

        if not self.session.local:                      # a host plans with its own runs, data and models
            return self.io(lambda c: c.get("/v1/cli/plan?" + urlencode({"goal": goal})), show, tag="plan-goal")
        from lawlean.cli import flowplan
        from lawlean.platform import executor
        try:
            plan = flowplan.build(self.cfg, flowplan.parse_goal(goal), flow=self.flow())
        except (executor.StageError, KeyError) as e:
            return self.notify(str(e.args[0] if isinstance(e, KeyError) else e), severity="error", markup=False)
        show(plan)

    def flow(self) -> dict:
        from lawlean.cli import flow as cflow
        if getattr(self, "_flow", None) is None:
            self._flow = cflow.build_flow()
        return self._flow

    def action_adopt(self) -> None:
        main = self.screen_stack[0]
        if main.query_one("#tabs", TabbedContent).active != "runs-tab":
            return
        run_id = self.selected(main.query_one("#runs", DataTable))
        if not run_id:
            return

        def work(c):
            run = c.get(f"/v1/runs/{run_id}")
            c.put(f"/v1/current/{run['stage']['id']}", {"run_id": run_id})

        self.io(work, lambda _: self.refresh_runs())

    def action_delete_preset(self) -> None:
        main = self.screen_stack[0]
        if main.query_one("#tabs", TabbedContent).active != "presets-tab":
            return
        name = self.selected(main.query_one("#presets", DataTable))
        if name:
            self.io(lambda c: c.delete(f"/v1/presets/{name}"), lambda _: self.refresh_presets())

    def action_stop_daemon(self) -> None:
        s = self.session

        def stopped(_) -> None:
            if s.local:
                return self.exit(message="daemon stopped; running jobs are interrupted")
            s.state, s.latency = "no_daemon", None
            self.show_host()
            self.notify(hostui.t("stopped_remote", self.lang, host=s.alias), markup=False)

        def answer(yes: bool | None) -> None:
            if yes and self.session is s:
                self.io(lambda c: c.post("/v1/shutdown"), stopped)

        question = ("Stop the daemon? Running jobs become interrupted." if s.local
                    else hostui.t("stop_remote", self.lang, host=s.alias))
        self.push_screen(Confirm(question), answer)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="lawlean", description="Terminal client of the lawlean daemon.")
    ap.add_argument("--plan", metavar="PLAN_ID", help="open the view of a submitted plan (lawlean-cli flow plan --submit)")
    ap.add_argument("--job", metavar="JOB_ID", help="open the dashboard of a job directly (enter on it in the Jobs tab)")
    ap.add_argument("--attach", metavar="RUN_ID", help="open the dashboard of a run started outside the daemon, read-only "
                    "(reads its progress files from the run directory; no daemon needed)")
    ap.add_argument("--host", metavar="ALIAS", help="start on this remote host (alias of hosts.local.toml; `local` is this "
                    "computer; default LAWLEAN_HOST). `h` switches inside")
    a = ap.parse_args(argv)
    if not sys.stdout.isatty():
        print("lawlean needs a terminal; use lawlean-cli in scripts", file=sys.stderr)
        return 2
    if a.attach:
        from lawlean.tui import attach
        directory = attach.run_dir(config.load(), a.attach)
        if not (directory / "manifest.json").is_file():
            print(f"error: no run {a.attach} under {directory.parent}", file=sys.stderr)
            return 1
        attach.AttachApp(directory).run()
        return 0
    host = a.host or os.environ.get("LAWLEAN_HOST") or hosts.LOCAL
    try:
        cfg = config.load()
        client = None
        if host == hosts.LOCAL:
            client = daemon_client.ensure(cfg, "tui")
        else:
            hosts.get(cfg.workspace, host)          # an unknown alias ends here, before the screen opens
    except (daemon_client.DaemonError, hosts.HostError, FileNotFoundError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    app = Lawlean(client, cfg=cfg, plan_id=a.plan, job_id=a.job, host=host)
    try:
        app.run()
    finally:
        app.shutdown_hosts()
    print("detached; jobs keep running (`lawlean` to attach again, `lawlean-cli daemon stop` to stop)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
