"""Terminal view of a verify run: phase, progress, one row per worker, status and keys (p pause, r resume,
+ / - workers, q stop). Plain lines when stderr is not a terminal, with --no-tui or LAWLEAN_TUI=0."""
from __future__ import annotations

import os
import shutil
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

from lawlean.platform import progress
from lawlean.platform.tui import fit


class Stopped(Exception):
    """The user pressed q."""


def _key() -> str:
    if not sys.stdin.isatty():
        return ""
    try:
        import msvcrt
        return msvcrt.getwch() if msvcrt.kbhit() else ""
    except ImportError:
        import select
        return sys.stdin.read(1) if select.select([sys.stdin], [], [], 0)[0] else ""


class Dash:
    def __init__(self, title: str, tui: bool = True, workers: int = 4) -> None:
        self.title = title
        self.tui = tui and sys.stderr.isatty() and os.environ.get("LAWLEAN_TUI", "1") != "0"
        self.workers = self.limit = max(1, workers)
        self.phase_name, self.done, self.total, self.paused = "", 0, 0, False
        self.rows: dict[int, tuple[str, float, int]] = {}      # slot -> (item, started, finished tasks)
        self.log_lines: list[str] = []
        self.t0 = time.time()
        self._tty_state = None

    def __enter__(self):
        if self.tui:
            sys.stderr.write("\x1b[?1049h\x1b[?25l")
            if os.name != "nt" and sys.stdin.isatty():
                import termios
                import tty
                self._tty_state = termios.tcgetattr(sys.stdin)
                tty.setcbreak(sys.stdin.fileno())
        return self

    def __exit__(self, *exc) -> None:
        if self.tui:
            sys.stderr.write("\x1b[?25h\x1b[?1049l")
            if self._tty_state:
                import termios
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self._tty_state)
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
        self.rows = {}
        progress.phase(name, total or None, unit="law" if total else "step")
        self.log(name + (f" ({total:,})" if total else ""))

    def draw(self) -> None:
        if not self.tui:
            return
        cols, lines = shutil.get_terminal_size((100, 30))
        frac = self.done / self.total if self.total else 0
        width = max(10, min(40, cols - 40))
        out = [f"lawlean {self.title}   {int(time.time() - self.t0)} s",
               f"status: {'PAUSED' if self.paused else 'running'}   phase: {self.phase_name}",
               f"[{'#' * int(frac * width)}{'.' * (width - int(frac * width))}] {self.done:,}/{self.total:,}",
               f"keys: p pause, r resume, + / - workers ({self.limit}/{self.workers}), q stop", "",
               fit("worker", 8) + fit("finished", 10) + fit("seconds", 9) + "item"]
        for slot in range(self.workers):
            item, started, n = self.rows.get(slot, ("", 0.0, 0))
            out.append(fit(f"w{slot + 1}", 8) + fit(str(n), 10)
                       + fit(f"{time.time() - started:.0f}" if item else "-", 9) + (item or "idle"))
        out += ["", "log"] + self.log_lines[-max(1, lines - len(out) - 3):]
        sys.stderr.write("\x1b[H" + "\n".join(fit(x, cols) for x in out[:lines - 1]) + "\x1b[J")
        sys.stderr.flush()

    def keys(self) -> None:
        if not self.tui:
            return
        k = _key()
        if k == "q":
            raise Stopped
        if k == "p":
            self.paused = True
        elif k == "r":
            self.paused = False
        elif k == "+":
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
        if not self.tui and (self.done == self.total or self.done % max(1, self.total // 5) == 0):
            print(f"  {self.phase_name}: {self.done:,}/{self.total:,}", file=sys.stderr, flush=True)
