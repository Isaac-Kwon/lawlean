# SPDX-License-Identifier: Apache-2.0
"""Terminal status of the `codes_*` scripts: a live table on a terminal, plain lines otherwise (F6.1, F6.5).

`Status(title, rows)` takes the row names (one per code); `set(row, done, total, note)` updates a row. The same calls are
published as structured progress (`lawlean.platform.progress`, a no-op outside a job), which is what the terminal client
and the GUI show for a daemon job. `--plain` / `--no-tui`, output that is not a terminal and `LAWLEAN_TUI=0` give plain lines.

[한국어]
`codes_*` 스크립트의 상태 표시. 터미널이면 갱신되는 표, 아니면 한 줄씩 출력한다.
"""
from __future__ import annotations

import os
import sys
import time

from lawlean.platform import progress as prog


class Status:
    def __init__(self, title: str, rows: list[str], plain: bool = False, stream=None) -> None:
        self.title, self.rows, self.stream = title, rows, stream or sys.stderr
        self.draw = not plain and os.environ.get("LAWLEAN_TUI", "1") != "0" and getattr(self.stream, "isatty", lambda: False)()
        self.state = {r: (0, 0, "") for r in rows}
        self.t0, self._drawn = time.monotonic(), 0
        prog.phase(title, total=len(rows), unit="code")

    def set(self, row: str, done: int, total: int, note: str = "") -> None:
        self.state[row] = (done, total, note)
        finished = sum(1 for d, t, _ in self.state.values() if t and d >= t)
        prog.update(done=finished, total=len(self.rows), note=f"{row}: {note}" if note else row)
        if self.draw:
            self._render()
        else:
            tail = f" {done}/{total}" if total else ""
            print(f"[{int(time.monotonic() - self.t0):4d}s] {self.title} {row}{tail} {note}".rstrip(), file=self.stream, flush=True)

    def _render(self) -> None:
        lines = [f"{self.title}"]
        for r in self.rows:
            d, t, note = self.state[r]
            bar = "#" * (20 * d // t) + "." * (20 - 20 * d // t) if t else "." * 20
            lines.append(f"  {r:<8} [{bar}] {d:>5}/{t:<5} {note}")
        if self._drawn:
            self.stream.write(f"\x1b[{self._drawn}A")
        self.stream.write("\n".join(f"\x1b[2K{ln}" for ln in lines) + "\n")
        self.stream.flush()
        self._drawn = len(lines)

    def done(self, text: str = "") -> None:
        if text:
            print(text, file=self.stream, flush=True)
