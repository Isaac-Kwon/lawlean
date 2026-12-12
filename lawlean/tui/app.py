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

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen, Screen
from textual.widgets import (Button, DataTable, Footer, Header, Input, Label, ProgressBar, Static, TabbedContent,
                             TabPane)

from lawlean.daemon import client as daemon_client
from lawlean.platform import config

REFRESH = 1.0
LOG_TAIL = 8192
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


class Launch(ModalScreen[dict | None]):
    """Ask for scope, parameters and an optional preset name."""
    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(self, stage: dict, params: dict):
        super().__init__()
        self.stage, self.initial = stage, params

    def compose(self) -> ComposeResult:
        known = ", ".join(self.stage["params"]["properties"]) or "none"
        preset = " ".join(f"{k}={v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"
                          for k, v in self.initial.items())
        with VerticalScroll(classes="dialog"):
            yield Label(f"{self.stage['id']}: {self.stage['title']} ({self.stage['resource_class']})", markup=False)
            yield Label("Laws (ids, space separated; empty = no restriction)")
            yield Input(id="laws", placeholder="L011357")
            yield Label(f"Parameters k=v (known: {known})", markup=False)
            yield Input(value=preset, id="params")
            yield Label("Save as preset (name, optional)")
            yield Input(id="preset-name")
            yield Static("", id="problem", markup=False)
            with Horizontal():
                yield Button("Cancel", id="cancel")
                yield Button("Submit", id="submit", variant="primary")

    @on(Button.Pressed)
    def pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            return self.dismiss(None)
        try:
            params = parse_params(self.query_one("#params", Input).value, self.stage["params"]["properties"])
        except ValueError as e:
            return self.query_one("#problem", Static).update(str(e))
        self.dismiss({"stage": self.stage["id"], "params": params,
                      "laws": self.query_one("#laws", Input).value.split(),
                      "preset_name": self.query_one("#preset-name", Input).value.strip()})

    def action_cancel(self) -> None:
        self.dismiss(None)


def progress_lines(job: dict) -> list[str]:
    """Phase, counts, rate and ETA of a job that reports them (progress.py)."""
    p = job.get("progress") or {}
    if "phase" not in p:
        return []
    count = f"{p['done']:,}/{p['total']:,} ({p['done'] / p['total']:.1%})" if p.get("total") else f"{p['done']:,}"
    checked = f"  accepted {p['ok']:,}  rejected {p['failed']:,}" if p.get("ok") or p.get("failed") else ""
    eta = f"  ETA {dt.timedelta(seconds=p['eta_sec'])}" if p.get("eta_sec") is not None else ""
    rate = f"  {p['rate']:,}/min{eta}" if job.get("status") == "running" else ""
    lines = [f"{p['phase']}: {count} {p.get('unit') or ''}{checked}{rate}"]
    c = p.get("controls")
    if c:
        held = "HELD (space continues)  " if c["paused"] else ""
        latency = f"  latency {p['latency']:.2f} s" if p.get("latency") else ""
        lines.append(f"{held}workers {c['workers']}  gap {c['gap']:g} s{latency}")
    if p.get("note"):
        lines.append(p["note"])
    return lines


class JobView(Screen):
    """One job: progress, workers, recent errors and the log, with its controls."""
    BINDINGS = [Binding("escape", "app.pop_screen", "Back"), Binding("c", "app.cancel_job", "Cancel job"),
                Binding("p", "app.pause_job", "Stop (resumable)"), Binding("r", "app.resume_job", "Resume"),
                Binding("space", "hold", "Hold"), Binding("plus", "workers(1)", "Workers +"),
                Binding("minus", "workers(-1)", "Workers -"),
                Binding("right_square_bracket", "gap(1)", "Gap +"),
                Binding("left_square_bracket", "gap(-1)", "Gap -")]

    def __init__(self, job_id: str):
        super().__init__()
        self.job_id = job_id
        self.asked: dict = {}          # controls sent and not yet reported back, so that keys add up

    def controls(self) -> dict | None:
        reported = ((self.app.jobs.get(self.job_id) or {}).get("progress") or {}).get("controls")
        if reported is None:
            return None
        self.asked = {k: v for k, v in self.asked.items() if reported.get(k) != v}
        return {**reported, **self.asked}

    def send(self, **change) -> None:
        if self.app.call(self.app.client.post, f"/v1/jobs/{self.job_id}/control", change):
            self.asked.update(change)

    def action_hold(self) -> None:
        c = self.controls()
        if c:
            self.send(paused=not c["paused"])

    def action_workers(self, step: int) -> None:
        c = self.controls()
        if c:
            self.send(workers=max(1, min(16, c["workers"] + step)))

    def action_gap(self, step: int) -> None:
        c = self.controls()
        if c:
            near = min(range(len(GAPS)), key=lambda i: abs(GAPS[i] - c["gap"]))
            self.send(gap=GAPS[max(0, min(len(GAPS) - 1, near + step))])

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("", id="jv-summary", markup=False)
        yield ProgressBar(id="jv-bar", show_eta=False)
        yield DataTable(id="jv-groups", cursor_type="row")
        yield DataTable(id="jv-workers", cursor_type="row")
        yield Static("", id="jv-errors", markup=False)
        yield Static("", id="jv-log", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#jv-groups", DataTable).add_columns("target", "done", "ok", "failed")
        self.query_one("#jv-workers", DataTable).add_columns("worker", "working on", "state", "done", "ok",
                                                             "failed", "latency")
        self.show()

    def show(self) -> None:
        job = self.app.jobs.get(self.job_id)
        tables = self.query("#jv-workers")
        if not job or not tables or not tables.first(DataTable).columns:          # not mounted yet
            return
        p = job.get("progress") or {}
        head = f"{job['job_id']}  {job['stage']}  {job['status']}  run {job['run_id']}"
        error = [f"error: {job['error']}"] if job.get("error") else []
        self.query_one("#jv-summary", Static).update("\n".join([head, *progress_lines(job), *error]))
        self.query_one("#jv-bar", ProgressBar).update(total=p.get("total"), progress=p.get("done") or 0)
        groups = self.query_one("#jv-groups", DataTable)
        groups.display = bool(p.get("groups"))
        self.app.fill(groups, {g["name"]: (g["name"], f"{g['done']:,}/{g['total']:,}", g["ok"], g["failed"])
                               for g in p.get("groups") or []})
        rows = {}
        for w in p.get("workers") or []:
            busy = bool(w["item"]) or "latency" in w and w["latency"] is not None
            done = "" if not busy else f"{w['done']}/{w['total']}" if w.get("total") else w["done"]
            latency = f"{w['latency']:.2f} s" if w.get("latency") is not None else ""
            rows[w["name"]] = (w["name"], w["item"] or "idle", w.get("state", ""), done, w["ok"] if busy else "",
                               w["failed"] if busy else "", latency)
        self.app.fill(self.query_one("#jv-workers", DataTable), rows)
        errors = p.get("errors") or []
        self.query_one("#jv-errors", Static).update("\n".join(["recent errors:", *errors[-6:]]) if errors else "")
        self.query_one("#jv-log", Static).update("\n".join(self.app.log_tail(job["run_id"])[-6:]))


class Lawlean(App):
    TITLE = "lawlean"
    CSS = """
    .dialog { width: 80%; height: auto; max-height: 90%; border: thick $primary; background: $surface; padding: 1 2; }
    ModalScreen { align: center middle; }
    .dialog Horizontal { height: auto; }
    DataTable { height: 1fr; }
    #detail { height: 14; border-top: solid $primary; }
    #log { height: 1fr; }
    #jv-summary, #jv-errors, #jv-log { height: auto; }
    #jv-groups { height: auto; max-height: 10; }
    #jv-errors, #jv-log { max-height: 8; border-top: solid $primary; }
    """
    BINDINGS = [
        Binding("q", "quit", "Detach"),
        Binding("c", "cancel_job", "Cancel job"),
        Binding("p", "pause_job", "Pause job"),
        Binding("r", "resume_job", "Resume job"),
        Binding("a", "adopt", "Adopt run"),
        Binding("d", "delete_preset", "Delete preset"),
        Binding("f5", "refresh", "Refresh"),
        Binding("ctrl+k", "stop_daemon", "Stop daemon"),
    ]

    def __init__(self, client, refresh: float = REFRESH):
        super().__init__()
        self.client, self.refresh_every = client, refresh
        self.jobs: dict[str, dict] = {}
        self.stage_list: dict[str, dict] = {}
        self.presets: dict[str, dict] = {}

    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent(id="tabs"):
            with TabPane("Jobs", id="jobs-tab"):
                yield DataTable(id="jobs", cursor_type="row")
                with Vertical(id="detail"):
                    yield Static("", id="summary", markup=False)
                    yield ProgressBar(id="bar", show_eta=False)
                    yield Static("", id="log", markup=False)
            with TabPane("Runs", id="runs-tab"):
                yield DataTable(id="runs", cursor_type="row")
            with TabPane("Stages", id="stages-tab"):
                yield DataTable(id="stages", cursor_type="row")
            with TabPane("Presets", id="presets-tab"):
                yield DataTable(id="presets", cursor_type="row")
        yield Footer()

    def on_mount(self) -> None:
        self.sub_title = f"daemon on 127.0.0.1:{getattr(self.client, 'port', '?')}"
        for table_id, cols in (("jobs", ("job", "stage", "status", "progress", "run")),
                               ("runs", ("run", "status", "current", "model", "created")),
                               ("stages", ("stage", "class", "title")),
                               ("presets", ("preset", "stage", "params"))):
            self.query_one(f"#{table_id}", DataTable).add_columns(*cols)
        self.action_refresh()
        self.set_interval(self.refresh_every, self.refresh_jobs)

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
            rows[key] = (key, j["stage"], j["status"], done, j["run_id"])
        self.fill(self.screen_stack[0].query_one("#jobs", DataTable), rows)
        self.show_detail()
        if isinstance(self.screen, JobView):
            self.screen.show()

    def show_detail(self) -> None:
        main = self.screen_stack[0]
        job = self.jobs.get(self.selected(main.query_one("#jobs", DataTable)) or "")
        summary, bar, log = (main.query_one("#summary", Static), main.query_one("#bar", ProgressBar),
                             main.query_one("#log", Static))
        if not job:
            summary.update("No jobs yet. Launch one from the Stages tab.")
            log.update("")
            return
        p = job.get("progress") or {}
        failed = f", failed {p['failed']}" if p.get("failed") else ""
        lines = [f"{job['stage']} {job['status']}{failed}  {rate_eta(job)}".rstrip(),
                 f"run {job['run_id']}  {json.dumps(job.get('scope') or {}, ensure_ascii=False)}"]
        lines += progress_lines(job)
        if job.get("error"):
            lines.append(f"error: {job['error']}")
        summary.update("\n".join(lines))
        bar.update(total=p.get("total"), progress=p.get("done") or 0)
        log.update("\n".join(self.log_tail(job["run_id"])[-7:]))

    def log_tail(self, run_id: str) -> list[str]:
        http = getattr(self.client, "http", None)
        if http is None:
            return []
        try:
            r = http.get(f"/v1/runs/{run_id}/files/logs/stage.log", headers={"Range": f"bytes=-{LOG_TAIL}"})
        except Exception:  # noqa: BLE001  (the log may not exist yet)
            return []
        if r.status_code not in (200, 206):
            return []
        return [x for x in r.content.decode("utf-8", "replace").replace("\r", "\n").split("\n") if x.strip()]

    def action_refresh(self) -> None:
        main = self.screen_stack[0]
        stages = self.call(self.client.get, "/v1/stages")
        if stages:
            self.stage_list = {s["id"]: s for s in stages["items"]}
            self.fill(main.query_one("#stages", DataTable),
                      {k: (k, s["resource_class"], s["title"]) for k, s in self.stage_list.items()})
        self.refresh_runs()
        self.refresh_presets()
        self.refresh_jobs()

    def refresh_runs(self) -> None:
        got = self.call(self.client.get, "/v1/runs?limit=200")
        if got:
            self.fill(self.screen_stack[0].query_one("#runs", DataTable),
                      {r["run_id"]: (r["run_id"], r["status"], "*" if r.get("current") else "", r.get("model") or "",
                                     r["created_at"]) for r in got["items"]})

    def refresh_presets(self) -> None:
        got = self.call(self.client.get, "/v1/presets")
        if got:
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

    @on(DataTable.RowSelected, "#stages")
    def stage_selected(self, event: DataTable.RowSelected) -> None:
        self.launch(self.stage_list[event.row_key.value], {})

    @on(DataTable.RowSelected, "#presets")
    def preset_selected(self, event: DataTable.RowSelected) -> None:
        preset = self.presets[event.row_key.value]
        stage = self.stage_list.get(preset["stage"])
        if stage:
            self.launch(stage, preset["params"])

    def launch(self, stage: dict, params: dict) -> None:
        self.push_screen(Launch(stage, params), self.launched)

    def launched(self, req: dict | None) -> None:
        if not req:
            return
        if req["preset_name"]:
            self.call(self.client.put, f"/v1/presets/{req['preset_name']}",
                      {"name": req["preset_name"], "stage": req["stage"], "params": req["params"]})
            self.refresh_presets()
        stage = self.stage_list[req["stage"]]
        if stage["resource_class"] != "llm":
            return self.submit(req)
        scope = ", ".join(req["laws"]) or "as configured (may be the whole plan)"
        model = req["params"].get("model") or "the backend default"
        self.push_screen(Confirm(f"{req['stage']} calls a model and can cost money.\nScope: {scope}\nModel: {model}\n"
                                 "Submit?"), lambda yes: self.submit(req) if yes else None)

    def submit(self, req: dict) -> None:
        body = {"stage": req["stage"], "params": req["params"]}
        scopes = [req["laws"]]
        if self.stage_list[req["stage"]]["resource_class"] == "llm":
            scopes = [[law] for law in req["laws"]] or [[]]          # LLM stages: one job per law
        queued = []
        for laws in scopes:
            job = self.call(self.client.post, "/v1/jobs", {**body, **({"scope": {"laws": laws}} if laws else {})})
            if job:
                queued.append(job["job_id"])
        if queued:
            self.notify(f"queued {', '.join(queued)}", markup=False)
            self.screen_stack[0].query_one("#tabs", TabbedContent).active = "jobs-tab"
            self.refresh_jobs()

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
    ap.parse_args(argv)
    if not sys.stdout.isatty():
        print("lawlean needs a terminal; use lawlean-cli in scripts", file=sys.stderr)
        return 2
    try:
        client = daemon_client.ensure(config.load(), "tui")
    except (daemon_client.DaemonError, FileNotFoundError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    Lawlean(client).run()
    print("detached; jobs keep running (`lawlean` to attach again, `lawlean-cli daemon stop` to stop)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
