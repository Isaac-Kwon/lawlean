#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export the law map (MP2), the parsing-only analyses (PD1) and the reader analyses (RD1) to `analyses/`.

    python scripts/export_analyses.py --to <lawlean-data checkout> [--run STAGE=RUN_ID ...] [--plain]

Newest adopted (succeeded, not superseded) run of each stage unless --run names one. Held families and
columns (schemas/analyses.rules.json) are never written. On a terminal a progress screen is shown (q stops);
with --plain or without a terminal, status lines are printed."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.export.analyses import WORKSPACE, export_analyses  # noqa: E402
from lawlean.export.serial import ExportError  # noqa: E402
from lawlean.platform import dashkit, progress as job_progress  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--to", required=True, type=Path, help="lawlean-data checkout")
    ap.add_argument("--run", action="append", default=[], metavar="STAGE=RUN_ID", help="use this run of a stage")
    ap.add_argument("--out-root", type=Path, default=WORKSPACE / "out", help="where runs are looked up")
    ap.add_argument("--workers", type=int, default=0, help="processes for the reader files (default: all cores)")
    ap.add_argument("--allow-dirty", action="store_true", help="export from uncommitted code (the manifest says so)")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    a = ap.parse_args(argv)
    overrides = dict(x.split("=", 1) for x in a.run)
    board = dashkit.Dashboard() if dashkit.use_tui(a.plain) else None
    start, last, lines = time.monotonic(), [0.0], []

    def log(msg: str) -> None:
        lines.append(msg)
        if not board:
            print(msg, file=sys.stderr, flush=True)

    def progress(what: str, done: int, total: int) -> None:
        now = time.monotonic()
        job_progress.step(what, done, total)
        if done < total and now - last[0] < (0.2 if board else 10.0):
            return
        last[0] = now
        if not board:
            print(f"{what}: {done}/{total}", file=sys.stderr, flush=True)
            return
        if "q" in board.keys():
            raise KeyboardInterrupt
        th, size = board.theme(), board.size()
        text = f"{100 * done // max(1, total)}%  {done}/{total} {what}"
        board.draw(dashkit.batch_screen(
            size, th, dashkit.Line(("Exporting analyses", "title")),
            [dashkit.progress_line(done, total, size[0] - 5, th, text)] + [dashkit.Line(m) for m in lines[-6:]],
            rtitle=dashkit.Line((f"{int(now - start)} s", "dim")), keys=[("q", "stop")]))

    try:
        if board:
            board.enter()
        try:
            doc = export_analyses(a.to, a.out_root, {"map", "pa", "re", "tax"}, overrides, a.workers, log, progress, a.allow_dirty)
        finally:
            if board:
                board.leave()
    except ExportError as e:
        print(f"export failed: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("stopped; analyses/ is incomplete, run again", file=sys.stderr)
        return 130
    t = doc["total"]
    print(f"{t['files']} files, {t['bytes']} bytes, {t['gz_bytes']} gzip bytes in {a.to / 'analyses'}")
    for k, v in doc["by_family"].items():
        print(f"  {k}: {v['files']} files, {v['bytes']} bytes, {v['gz_bytes']} gz")
    return 0


if __name__ == "__main__":
    sys.exit(main())
