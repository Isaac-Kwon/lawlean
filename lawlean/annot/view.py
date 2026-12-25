# SPDX-License-Identifier: Apache-2.0
"""The progress screen of the annotation scripts: a dashboard on a terminal, status lines otherwise."""
from __future__ import annotations

import sys
import time

from lawlean.platform import dashkit, progress


class View:
    def __init__(self, title: str, plain: bool) -> None:
        self.title = title
        self.board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
        self.ticker = dashkit.Ticker(10.0)
        self.t0, self.log, self.drawn, self.name = time.monotonic(), [], 0.0, ""

    def __enter__(self) -> "View":
        if self.board:
            self.board.enter()
        return self

    def __exit__(self, *exc) -> None:
        if self.board:
            self.board.leave()

    def say(self, msg: str) -> None:
        self.log = [*self.log, msg][-200:]
        if not self.board:
            print(f"[{int(time.monotonic() - self.t0):4d}s] annot: {msg}", file=sys.stderr, flush=True)

    def step(self, name: str, done: int, total: int, **counts) -> None:
        """Report progress of a phase. `q` on the screen stops the script."""
        progress.step(name, done, total or None)
        now = time.monotonic()
        new, self.name = name != self.name, name
        text = f"{name}  {done:,}/{total:,}  " + "  ".join(f"{k} {v:,}" for k, v in counts.items())
        if not self.board:
            if new or self.ticker.due() or done == total:
                self.say(text.strip())
            return
        if "q" in self.board.keys():
            raise KeyboardInterrupt
        if not new and done != total and now - self.drawn < 0.2:
            return
        self.drawn = now
        th, size = self.board.theme(), self.board.size()
        self.board.draw(dashkit.batch_screen(size, th, dashkit.Line((self.title, "title")),
                                             [dashkit.progress_line(done, max(total, 1), size[0] - 5, th, text)],
                                             log=self.log, rtitle=dashkit.Line((f"{int(now - self.t0)} s", "dim")),
                                             keys=[("q", "stop")]))
