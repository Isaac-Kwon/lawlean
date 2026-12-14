# SPDX-License-Identifier: Apache-2.0
"""`lawlean`: terminal client of the daemon. Job monitor, runs, stage launch and presets.

Quitting only detaches: jobs keep running in the daemon, and the next start attaches to them again. The job
detail replaces the old per-script dashboard (progress, rate, ETA, accepted and failed, log tail).
The daemon is started when none is running.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen, Screen
from rich.text import Text
from textual.widgets import (Button, DataTable, Footer, Header, Label, ProgressBar, Static, TabbedContent,
                             TabPane)

from lawlean.cli import groups, schema
from lawlean.daemon import client as daemon_client
from lawlean.platform import config
from lawlean.tui.forms import CommandForm
from lawlean.platform import view as viewdoc
from lawlean.tui import animation, planscreen, viewscreen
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
        if self.app.call(self.app.client.post, f"/v1/jobs/{self.job_id}/control", change):
            self.asked.update(change)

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
        got = self.app.call(self.app.client.get, f"/v1/jobs/{self.job_id}/samples?limit=5")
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

    def show(self) -> None:
        job = self.app.jobs.get(self.job_id)
        if not job or not self.is_mounted:
            return
        size = self.size
        lines = job_lines(job, self.app.log_tail(job["run_id"]), (max(40, size.width), max(10, size.height)),
                          glyphs=self.app.glyphs, tab=self.tab, now=self.app.clock(), samples=self.samples,
                          interval=self.interval, lang=ui_lang())
        self.query_one("#jv-screen", Static).update(Text.from_ansi("\n".join(lines)))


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
            view = self.app.call(self.app.client.get, f"/v1/plans/{self.plan_id}")
            if view:
                self.rows = planscreen.live_rows(view)
        if self.is_mounted:
            self.show()

    def show(self) -> None:
        size = self.size
        goal = self.plan["goal"] if self.plan else None
        title = f"plan for {goal['id']}" if goal else "plan"
        extra = []
        if self.plan and not self.plan_id:
            extra = [f"needs {p['step']}.{p['key']} {p['value']}: give it with `flow plan --set`" for p in self.plan["placeholders"]]
            extra += [f"reuse {r['step']}: run {r['run_id']}" for r in self.plan["reused"]]
        self.query_one("#pv-screen", Static).update(Text.from_ansi("\n".join(planscreen.plan_lines(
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
            self.app.push_screen(Confirm(flowplan.confirm_text(self.plan)), lambda yes: self.send() if yes else None)
        else:
            self.send()

    def send(self) -> None:
        from lawlean.cli import flowplan
        done = self.app.call(flowplan.submit, self.app.client, self.plan)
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
        self.app.call(self.app.client.post, f"/v1/plans/{self.plan_id}/cancel")
        self.refresh_plan()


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
        size = self.size
        self.query_one("#rv-screen", Static).update(Text.from_ansi("\n".join(self.lines((max(40, size.width), max(10, size.height))))))


class Lawlean(App):
    TITLE = "lawlean"
    CSS = """
    .dialog { width: 80%; height: auto; max-height: 90%; border: thick $primary; background: $surface; padding: 1 2; }
    ModalScreen { align: center middle; }
    .dialog Horizontal { height: auto; }
    DataTable { height: 1fr; }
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

    def open_view(self, run_id: str) -> None:
        """Open the step and result view of a run (its view.json through the daemon), or say it has none."""
        try:
            doc = self.client.get(f"/v1/runs/{run_id}/view")
        except daemon_client.DaemonError:
            doc = None
        self.push_screen(RunView(run_id, doc if isinstance(doc, dict) and not viewdoc.validate(doc) else None))

    def __init__(self, client, refresh: float = REFRESH, cfg=None, plan_id: str | None = None, job_id: str | None = None):
        super().__init__()
        animation.install(self)
        self.client, self.refresh_every, self.open_plan, self.open_job_id = client, refresh, plan_id, job_id
        self.cfg = cfg or config.load()
        self.jobs: dict[str, dict] = {}
        self.stage_list: dict[str, dict] = {}
        self.presets: dict[str, dict] = {}
        self.commands = {c.id: c for c in schema.commands()}
        self.by_target = {c.target: c for c in schema.commands() if c.kind != "native"}
        self.chain: dict | None = None            # a pipeline running step by step: {name, steps, i, job, yes}

    def compose(self) -> ComposeResult:
        yield Header()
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
        self.sub_title = f"daemon on 127.0.0.1:{getattr(self.client, 'port', '?')}"
        for table_id, cols in (("jobs", ("job", "stage", "status", "progress", "run")),
                               ("runs", ("run", "status", "current", "model", "created")),
                               ("commands", ("command", "kind", "class", "summary")),
                               ("presets", ("preset", "stage", "params"))):
            self.query_one(f"#{table_id}", DataTable).add_columns(*cols)
        self.action_refresh()
        self.set_interval(self.refresh_every, self.refresh_jobs)
        if self.open_plan:
            self.push_screen(PlanView(plan_id=self.open_plan))
        if self.open_job_id:                                        # `lawlean --job ID`
            if self.open_job_id in self.jobs:
                self.push_screen(JobView(self.open_job_id))
            else:
                self.notify(f"no job {self.open_job_id}: see the Jobs tab", severity="error", markup=False)

    # ---------- data ----------

    def call(self, fn, *args):
        """One daemon call; a failure is shown, not raised."""
        try:
            return fn(*args)
        except daemon_client.DaemonError as e:
            self.notify(str(e), severity="error", markup=False)
            return None

    @staticmethod
    def fill(table: DataTable, rows: dict[str, tuple]) -> None:
        """Replace the rows, keeping the cursor on the same key."""
        old = Lawlean.selected(table)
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

    def refresh_jobs(self) -> None:
        got = self.call(self.client.get, "/v1/jobs?limit=200")
        if got is None or not self.screen_stack:
            return
        self.jobs = {j["job_id"]: j for j in got["items"]}
        rows = {}
        for key, j in self.jobs.items():
            p = j.get("progress") or {}
            done = f"{p['done']}/{p['total']}" if p.get("total") else ""
            rows[key] = (key, j["stage"], j["status"], done, j["run_id"] or "")
        self.fill(self.screen_stack[0].query_one("#jobs", DataTable), rows)
        self.show_detail()
        if isinstance(self.screen, JobView):
            self.screen.show()
        elif isinstance(self.screen, PlanView):
            self.screen.refresh_plan()
        self.advance_chain()

    def show_detail(self) -> None:
        if not self.screen_stack:              # a late event while the app is closing
            return
        main = self.screen_stack[0]
        job = self.jobs.get(self.selected(main.query_one("#jobs", DataTable)) or "")
        summary, bar, log = (main.query_one("#summary", Static), main.query_one("#bar", ProgressBar),
                             main.query_one("#log", Static))
        if not job:
            summary.update("No jobs yet. Launch one from the Commands tab.")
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
        http = getattr(self.client, "http", None)
        if http is None or not run_id:
            return []
        try:
            r = http.get(f"/v1/runs/{run_id}/files/logs/stage.log", headers={"Range": f"bytes=-{LOG_TAIL}"})
        except Exception:  # noqa: BLE001  (the log may not exist yet)
            return []
        if r.status_code not in (200, 206):
            return []
        return [x for x in r.content.decode("utf-8", "replace").replace("\r", "\n").split("\n") if x.strip()]

    def action_refresh(self) -> None:
        if not self.screen_stack:
            return
        main = self.screen_stack[0]
        stages = self.call(self.client.get, "/v1/stages")
        if stages:
            self.stage_list = {s["id"]: s for s in stages["items"]}
        self.fill(main.query_one("#commands", DataTable),
                  {k: (k, c.kind, c.resource_class, c.summary) for k, c in self.commands.items()})
        self.refresh_runs()
        self.refresh_presets()
        self.refresh_jobs()

    def refresh_runs(self) -> None:
        got = self.call(self.client.get, "/v1/runs?limit=200")
        if got and self.screen_stack:
            self.fill(self.screen_stack[0].query_one("#runs", DataTable),
                      {r["run_id"]: (r["run_id"], r["status"], "*" if r.get("current") else "", r.get("model") or "",
                                     r["created_at"]) for r in got["items"]})

    def refresh_presets(self) -> None:
        got = self.call(self.client.get, "/v1/presets")
        if got and self.screen_stack:
            self.presets = {p["name"]: p for p in got["items"]}
            self.fill(self.screen_stack[0].query_one("#presets", DataTable),
                      {k: (k, p["stage"], json.dumps(p["params"], ensure_ascii=False)) for k, p in self.presets.items()})

    # ---------- actions ----------

    @on(DataTable.RowHighlighted, "#jobs")
    def job_highlighted(self) -> None:
        self.show_detail()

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
        self.push_screen(CommandForm(self.cfg, cmd, initial), self.launched)

    def launched(self, req: dict | None) -> None:
        """The form was submitted: save the preset, ask once when a model is called, queue the jobs."""
        if not req:
            return
        cmd, values = req["command"], req["values"]
        if req["preset_name"] and cmd.kind != "native":
            params = {k: v for k, v in values.items() if k in schema.stages.get(cmd.target).params}
            self.call(self.client.put, f"/v1/presets/{req['preset_name']}",
                      {"name": req["preset_name"], "stage": cmd.target, "params": params})
            self.refresh_presets()
        if cmd.resource_class != "llm" or values.get("yes"):
            return self.submit(cmd, values)
        scope = ", ".join(values.get("law") or []) or "as configured (may be the whole plan)"
        model = values.get("model") or "the backend default"
        self.push_screen(Confirm(f"{cmd.id} calls a model and can cost money.\nScope: {scope}\nModel: {model}\n"
                                 "Submit?"), lambda yes: self.submit(cmd, {**values, "yes": True}) if yes else None)

    def submit(self, cmd: schema.Command, values: dict) -> None:
        from lawlean.platform import executor
        try:
            if cmd.kind == "native":
                from lawlean.cli import pipeline
                steps = pipeline.steps_of(cmd.name)
                if values.get("from_stage"):
                    steps = steps[schema.PIPELINES[cmd.name][1].index(values["from_stage"]):]
                self.chain = {"name": cmd.id, "steps": steps, "i": 0, "job": None, "yes": bool(values.get("yes")),
                              "skip": cmd.name in schema.SKIP_MISSING}
                return self.chain_next()
            bodies = groups.job_bodies(self.cfg, cmd, values)
        except (executor.StageError, ValueError, KeyError) as e:
            return self.notify(str(e), severity="error", markup=False)
        queued = [j["job_id"] for body in bodies if (j := self.call(self.client.post, "/v1/jobs", body))]
        if queued:
            self.notify(f"queued {', '.join(queued)}", markup=False)
            self.screen_stack[0].query_one("#tabs", TabbedContent).active = "jobs-tab"
            self.refresh_jobs()

    def chain_next(self) -> None:
        """Queue the next step of a running pipeline once the one before it has succeeded."""
        c = self.chain
        if not c:
            return
        if c["i"] >= len(c["steps"]):
            self.notify(f"{c['name']} finished", markup=False)
            self.chain = None
            return
        stage, params = c["steps"][c["i"]]
        from lawlean.cli import pipeline
        why = pipeline.skip_reason(self.cfg, stage) if c["skip"] else None
        if why:
            self.notify(f"{c['name']}: {stage} skipped: {why}", markup=False)
            c["i"] += 1
            return self.chain_next()
        try:
            job = self.client.post("/v1/jobs", {"stage": stage, "params": params})
        except daemon_client.DaemonError as e:
            if c["skip"] and e.code == "missing_input":      # `pipeline official`: a step without its data is skipped
                self.notify(f"{c['name']}: {stage} skipped: {e}", markup=False)
                c["i"] += 1
                return self.chain_next()
            self.notify(str(e), severity="error", markup=False)
            self.chain = None
            return
        c["job"], c["i"] = job["job_id"], c["i"] + 1
        self.notify(f"{c['name']}: step {c['i']}/{len(c['steps'])} {stage} queued", markup=False)
        self.screen_stack[0].query_one("#tabs", TabbedContent).active = "jobs-tab"

    def advance_chain(self) -> None:
        c = self.chain
        job = c and self.jobs.get(c["job"] or "")
        if not job:
            return
        if job["status"] == "succeeded":
            self.chain_next()
        elif job["status"] in ("failed", "cancelled", "interrupted"):
            self.notify(f"{c['name']} stopped: {job['stage']} {job['status']}", severity="error", markup=False)
            self.chain = None

    def current_job(self) -> str | None:
        """The job of the open job view, else the selected one."""
        for screen in reversed(self.screen_stack):
            if isinstance(screen, JobView):
                return screen.job_id
        return self.selected(self.screen_stack[0].query_one("#jobs", DataTable))

    def _job_action(self, action: str) -> None:
        job_id = self.current_job()
        if job_id:
            self.call(self.client.post, f"/v1/jobs/{job_id}/{action}")
            self.refresh_jobs()

    def action_pause_job(self) -> None:
        self._job_action("pause")

    def action_cancel_job(self) -> None:
        job_id = self.current_job()
        if job_id:
            self.push_screen(Confirm(f"Cancel job {job_id}?"),
                             lambda yes: self._job_action("cancel") if yes else None)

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
            job = self.jobs.get(self.selected(main.query_one("#jobs", DataTable)) or "")
            if job and job.get("plan_id"):
                self.push_screen(PlanView(plan_id=job["plan_id"]))
            elif job:
                self.notify("this job was not submitted as part of a plan", markup=False)

    def open_goal(self, goal: str) -> None:
        from lawlean.cli import flowplan
        from lawlean.platform import executor
        try:
            plan = flowplan.build(self.cfg, flowplan.parse_goal(goal), flow=self.flow())
        except (executor.StageError, KeyError) as e:
            return self.notify(str(e.args[0] if isinstance(e, KeyError) else e), severity="error", markup=False)
        self.push_screen(PlanView(plan=plan))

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
        run = self.call(self.client.get, f"/v1/runs/{run_id}")
        if run:
            self.call(self.client.put, f"/v1/current/{run['stage']['id']}", {"run_id": run_id})
            self.refresh_runs()

    def action_delete_preset(self) -> None:
        main = self.screen_stack[0]
        if main.query_one("#tabs", TabbedContent).active != "presets-tab":
            return
        name = self.selected(main.query_one("#presets", DataTable))
        if name:
            self.call(self.client.delete, f"/v1/presets/{name}")
            self.refresh_presets()

    def action_stop_daemon(self) -> None:
        def answer(yes: bool | None) -> None:
            if yes:
                self.call(self.client.post, "/v1/shutdown")
                self.exit(message="daemon stopped; running jobs are interrupted")

        self.push_screen(Confirm("Stop the daemon? Running jobs become interrupted."), answer)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="lawlean", description="Terminal client of the lawlean daemon.")
    ap.add_argument("--plan", metavar="PLAN_ID", help="open the view of a submitted plan (lawlean-cli flow plan --submit)")
    ap.add_argument("--job", metavar="JOB_ID", help="open the dashboard of a job directly (enter on it in the Jobs tab)")
    ap.add_argument("--attach", metavar="RUN_ID", help="open the dashboard of a run started outside the daemon, read-only "
                    "(reads its progress files from the run directory; no daemon needed)")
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
    try:
        client = daemon_client.ensure(config.load(), "tui")
    except (daemon_client.DaemonError, FileNotFoundError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    Lawlean(client, plan_id=a.plan, job_id=a.job).run()
    print("detached; jobs keep running (`lawlean` to attach again, `lawlean-cli daemon stop` to stop)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
