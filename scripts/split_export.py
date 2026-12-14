#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Split a single export tree into a data tree and a Lean tree without exporting again (export.md §1).

    python scripts/split_export.py <tree> --to <data dir> --lean-to <lean dir> [--plain]

The tree is only read; both directories must be empty or absent. On a terminal a progress screen is shown
(q stops); with --plain or without a terminal, progress is printed as lines."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.export.leantree import split  # noqa: E402
from lawlean.export.serial import ExportError  # noqa: E402
from lawlean.platform import dashkit, progress as job_progress  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree", type=Path, help="single export tree")
    ap.add_argument("--to", required=True, type=Path, help="data tree to write")
    ap.add_argument("--lean-to", required=True, type=Path, help="Lean tree to write")
    ap.add_argument("--plain", action="store_true", help="status lines instead of the progress screen")
    a = ap.parse_args(argv)

    board = dashkit.Dashboard() if dashkit.use_tui(a.plain) else None
    start, last = time.monotonic(), [0.0]

    def progress(done: int, total: int, rel: str) -> None:
        now = time.monotonic()
        job_progress.step("files", done, total, unit="file")
        if done < total and now - last[0] < (0.2 if board else 5.0):
            return
        last[0] = now
        if not board:
            print(f"{done}/{total} files", file=sys.stderr, flush=True)
            return
        if "q" in board.keys():
            raise KeyboardInterrupt
        th, size = board.theme(), board.size()
        left = (total - done) * (now - start) / done if done else None
        text = f"{100 * done // max(1, total)}%  {done}/{total} files  ETA {dashkit.dur(left)}"
        board.draw(dashkit.batch_screen(
            size, th, dashkit.Line(("Splitting the export", "title")),
            [dashkit.progress_line(done, total, size[0] - 5, th, text), dashkit.Line(rel)],
            rtitle=dashkit.Line((f"{int(now - start)} s", "dim")), keys=[("q", "stop")]))

    try:
        if board:
            board.enter()
        try:
            stats = split(a.tree, a.to, a.lean_to, progress)
        finally:
            if board:
                board.leave()
    except ExportError as e:
        print(f"split failed: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("stopped; the output directories are incomplete, delete them before running again", file=sys.stderr)
        return 130
    for side, to in (("data", a.to), ("lean", a.lean_to)):
        print(f"{side}: {stats[side]['files']} files, {stats[side]['bytes']} bytes in {to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
