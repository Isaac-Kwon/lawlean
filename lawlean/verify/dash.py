# SPDX-License-Identifier: Apache-2.0
"""Terminal view of a verify run: phase, progress, one row per worker, status and keys (p pause, r resume,
+ / - workers, q stop). Plain lines when stderr is not a terminal, with --no-tui or LAWLEAN_TUI=0."""
from __future__ import annotations

import sys
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

from lawlean.platform import dashkit, dashview, progress


class Stopped(Exception):
    """The user pressed q."""


KEYS = [("p", "pause"), ("r", "resume"), ("+", "more"), ("-", "fewer workers"), ("q", "stop")]


class Dash:
    def __init__(self, title: str, tui: bool = True, workers: int = 4) -> None:
        self.title = title
        self.tui = tui and dashkit.use_tui(False, sys.stderr)
        self.workers = self.limit = max(1, workers)
        self.phase_name, self.done, self.total, self.paused = "", 0, 0, False
        self.rows: dict[int, tuple[str, float, int]] = {}      # slot -> (item, started, finished tasks)
        self.log_lines: list[str] = []
        self.t0 = self.phase_t0 = time.time()
        self.screen: dashkit.Dashboard | None = None

    def __enter__(self):
        if self.tui:
            self.screen = dashkit.Dashboard(console=dashkit.Console(sys.__stderr__))
            self.screen.enter()
        return self

    def __exit__(self, *exc) -> None:
        if self.screen:
            self.screen.leave()
            self.screen = None
            sys.stderr.write("".join(x + "\n" for x in self.log_lines[-10:]))
            sys.stderr.flush()

    def log(self, text: str) -> None:
        self.log_lines.append(f"{time.strftime('%H:%M:%S')} {text}")
        if not self.tui:
            print(self.log_lines[-1], file=sys.stderr, flush=True)
        else:
            self.draw()

    def phase(self, name: str, total: int = 0) -> None:
        self.phase_name, self.done, self.total = name, 0, total
        self.phase_t0 = time.time()
        self.rows = {}
        progress.phase(name, total or None, unit="law" if total else "step")
        self.log(name + (f" ({total:,})" if total else ""))

    def _rows(self, now: float) -> list[dict]:
        rows = []
        for slot in range(self.workers):
            item, started, n = self.rows.get(slot, ("", 0.0, 0))
            rows.append({"w": f"w{slot + 1}", "n": str(n), "s": f"{now - started:.0f}" if item else "-",
                         "item": item or "idle"})
        return rows

    def _publish(self) -> None:
        """The worker table goes to the job's progress file, so the terminal client draws it too."""
        if progress._dir() is None:     # noqa: SLF001
            return
        dashview.publish(tables=[dashview.table_model("workers", [("w", "worker", "l", 0), ("n", "finished", "r", 1),
                                                                   ("s", "seconds", "r", 2), ("item", "item", "l", 0)],
                                                      self._rows(time.time()))],
                         state="PAUSED" if self.paused else "")

    def draw(self) -> None:
        self._publish()
        if not self.screen:
            return
        self.screen.draw(self._screen_lines(self.screen.size(), self.screen.theme()))

    def _screen_lines(self, size: tuple[int, int], th: dashkit.Theme) -> list[str]:
        C, L = dashkit.Col, dashkit.Line
        width, now = size[0] - 5, time.time()
        rate = self.done / max(1.0, now - self.phase_t0)
        eta = (self.total - self.done) / rate if rate and self.total else None
        text = f"{self.done:,}/{self.total:,}  {dashkit.per_s(rate)}  ETA {dashkit.dur(eta)}"
        status = L(("PAUSED", "PAUSED") if self.paused else ("running", "okb"),
                   f"   phase: {self.phase_name}   workers {self.limit}/{self.workers}")
        rows = self._rows(now)
        cols = [C("w", "worker", "l"), C("n", "finished"), C("s", "seconds"), C("item", "item", "l", 0, (8, 200))]
        return dashkit.batch_screen(size, th, L((f"lawlean {self.title}", "title")),
                                    [status, dashkit.progress_line(self.done, self.total, width, th, text)],
                                    [dashkit.table_section("workers", cols, rows, th, width)], self.log_lines,
                                    L((f"{int(now - self.t0)} s", "dim")), KEYS)

    def keys(self) -> None:
        if not self.screen:
            return
        for k in self.screen.keys():
            if k == "q":
                raise Stopped
            if k == "p":
                self.paused = True
            elif k == "r":
                self.paused = False
            elif k in ("+", "="):
                self.limit = min(self.workers, self.limit + 1)
            elif k == "-":
                self.limit = max(1, self.limit - 1)

    def map(self, fn, tasks: list[tuple[str, tuple]], initializer=None, initargs=()) -> list:
        """fn(*args) for every (label, args), in worker processes; results in task order."""
        self.total = len(tasks)
        results: list = [None] * len(tasks)
        if self.workers == 1:
            if initializer:
                initializer(*initargs)
            for i, (label, args) in enumerate(tasks):
                results[i] = fn(*args)
                self._tick(0, label)
            return results
        queue = list(reversed(range(len(tasks))))
        running: dict = {}
        with ProcessPoolExecutor(self.workers, initializer=initializer, initargs=initargs) as pool:
            try:
                while queue or running:
                    self.keys()
                    while queue and not self.paused and len(running) < self.limit:
                        i = queue.pop()
                        slot = min(set(range(self.workers)) - {s for _, s in running.values()})
                        self.rows[slot] = (tasks[i][0], time.time(), self.rows.get(slot, ("", 0, 0))[2])
                        running[pool.submit(fn, *tasks[i][1])] = (i, slot)
                    ready, _ = wait(running, timeout=0.3, return_when=FIRST_COMPLETED)
                    for f in ready:
                        i, slot = running.pop(f)
                        results[i] = f.result()
                        self._tick(slot, tasks[i][0])
                    self.draw()
            except (Stopped, KeyboardInterrupt):
                pool.shutdown(cancel_futures=True)
                raise
        return results

    def _tick(self, slot: int, label: str) -> None:
        self.done += 1
        self.rows[slot] = ("", 0.0, self.rows.get(slot, ("", 0, 0))[2] + 1)
        progress.update(done=self.done)
        self._publish()
        if not self.tui and (self.done == self.total or self.done % max(1, self.total // 5) == 0):
            print(f"  {self.phase_name}: {self.done:,}/{self.total:,}", file=sys.stderr, flush=True)
