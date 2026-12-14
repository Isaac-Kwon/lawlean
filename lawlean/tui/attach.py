# SPDX-License-Identifier: Apache-2.0
"""`lawlean --attach <run_id>`: the job dashboard of a run that was started outside the daemon (a script run directly),
read-only. It reads the run's manifest, its progress files (``progress/``, written by the script through
lawlean/platform/progress.py) and the tail of ``logs/stage.log`` from the run directory, so it needs no daemon. A
finished run shows its final state. Drawn by the same function as the job view (lawlean/tui/jobscreen.py).
"""
from __future__ import annotations

import time
from pathlib import Path

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Static

from lawlean.platform import config, progress, runs
from lawlean.tui import animation
from lawlean.tui.jobscreen import DEFAULT_INTERVAL, INTERVALS, KEYS_READONLY, TABS, job_lines, ui_lang

REFRESH = 1.0
LOG_TAIL = 8192


def run_dir(cfg: config.Config, run_id: str) -> Path:
    return cfg.out / "runs" / run_id


def job_of(directory: Path) -> dict | None:
    """A job-shaped record of a run directory (the shape the daemon serves), or None when it has no manifest."""
    run = runs.read(directory / "manifest.json")
    if run is None:
        return None
    m = run.m
    job = {"job_id": "-", "run_id": run.id, "stage": run.stage, "status": m.get("status") or "running",
           "started_at": m.get("started_at") or m.get("created_at"), "ended_at": m.get("ended_at"),
           "error": m.get("error"), "params": m.get("params") or {}}
    got = progress.read(directory / "progress")
    if got:
        job["progress"] = got
    elif m.get("counts"):
        c = m["counts"]
        job["progress"] = {"phase": run.stage, "unit": c.get("unit") or "", "done": c.get("ok", 0) + c.get("failed", 0),
                           "total": c.get("total"), "ok": c.get("ok", 0), "failed": c.get("failed", 0)}
    model = (m.get("model") or {}).get("name")
    if model:
        job["params"] = {**job["params"], "model": model}
    return job


def log_tail(directory: Path) -> list[str]:
    path = directory / "logs" / "stage.log"
    try:
        with path.open("rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - LOG_TAIL))
            text = fh.read().decode("utf-8", "replace")
    except OSError:
        return []
    return [x for x in text.replace("\r", "\n").split("\n") if x.strip()]


class AttachView(Screen):
    """The dashboard of one run directory, read-only."""
    BINDINGS = [Binding("escape", "app.quit", "Quit"), Binding("q", "app.quit", "Quit"),
                Binding("tab", "switch_tab", "Other tab"), Binding("1", "show_tab('state')", "Dashboard"),
                Binding("2", "show_tab('io')", "Live I/O"), Binding("3", "show_tab('progress')", "Progress state view"),
                Binding("comma", "io_rate(-1)", "Refresh faster"), Binding("full_stop", "io_rate(1)", "Refresh slower")]

    def __init__(self, directory: Path):
        super().__init__()
        self.directory, self.tab = directory, "state"
        self.interval, self.timer = DEFAULT_INTERVAL, None

    def compose(self) -> ComposeResult:
        yield Static("", id="jv-screen", markup=False)

    def on_mount(self) -> None:
        self.call_after_refresh(self.show)
        self.set_interval(REFRESH, self.show)
        self.sync_poll()

    def sync_poll(self) -> None:
        """Samples are files of the run directory: read them on the Live I/O tab, at its own rate."""
        if self.timer is not None:
            self.timer.stop()
            self.timer = None
        if self.tab == "io":
            self.timer = self.set_interval(self.interval, self.show)

    def action_io_rate(self, step: int) -> None:
        if self.tab == "io":
            near = min(range(len(INTERVALS)), key=lambda i: abs(INTERVALS[i] - self.interval))
            self.interval = INTERVALS[max(0, min(len(INTERVALS) - 1, near + step))]
            self.sync_poll()
            self.show()

    def action_switch_tab(self) -> None:
        keys = [k for k, _ in TABS]
        self.action_show_tab(keys[(keys.index(self.tab) + 1) % len(keys)])

    def action_show_tab(self, tab: str) -> None:
        self.tab = tab
        self.sync_poll()
        self.show()

    def show(self) -> None:
        job = job_of(self.directory)
        if job is None or not self.is_mounted:
            return
        size = self.size
        samples = progress.read_samples(self.directory / "progress") if self.tab == "io" else None
        lines = job_lines(job, log_tail(self.directory), (max(40, size.width), max(10, size.height)),
                          glyphs=self.app.glyphs, tab=self.tab, now=self.app.clock(), keys=KEYS_READONLY, readonly=True,
                          samples=samples, interval=self.interval, lang=ui_lang())
        self.query_one("#jv-screen", Static).update(Text.from_ansi("\n".join(lines)))


class AttachApp(App):
    TITLE = "lawlean"
    CSS = "#jv-screen { height: 1fr; }"
    glyphs = "unicode"

    def __init__(self, directory: Path):
        super().__init__()
        animation.install(self)
        self.directory = directory
        self.sub_title = f"attached to {directory.name}"

    def clock(self) -> float:
        return time.time()

    def on_mount(self) -> None:
        self.push_screen(AttachView(self.directory))
