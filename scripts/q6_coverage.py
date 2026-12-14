#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Q6.1 source-to-IR coverage gate: omission checks and anchors over the answers of a sym run.

  python scripts/q6_coverage.py --run <out>/runs/<batch-recover id>/sym_run/haiku_laws --out <stage 01-02 out>
      [--rows mapped|all] [--laws L1,L2] [--workers N] [--plain]

Stage position: after 13_sym_run, before 17_check.py. A failing article is flagged and written to b41_rerun.tsv
(article, tier, reasons); nothing is dropped. The sym run and the stage output are only read.
Standalone, the outputs go to a new run under <workspace>/out/runs/ with a manifest; with --dest (the platform
adapter) the files are written there and the platform makes the run.
Screen: progress, per-gate counts and the groups in flight (q stops). Plain status lines when stderr is not a
terminal, with --plain or LAWLEAN_TUI=0.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.platform import dashkit, progress as job_progress                                   # noqa: E402
from lawlean.quality import q6run, runio                               # noqa: E402
from lawlean.quality.stagerun import stage_run                         # noqa: E402

OUTPUTS = ("answers.jsonl", "articles.jsonl", "b41_rerun.tsv", "summary.json", "report.md")


def sym_run_id(run: Path) -> str | None:
    for p in (run, *run.parents):
        if p.parent.name == "runs":
            return p.name
    return None


def make_progress(plain: bool):
    board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
    ticker = dashkit.Ticker(15.0)
    t0 = time.monotonic()
    last = [0.0]

    def progress(s: dict) -> None:
        now = time.monotonic()
        job_progress.step(s["phase"], s["done"], s["total"], unit="group")
        final = s["phase"] in ("done", "writing") or s["done"] == s["total"]
        if not final and now - last[0] < (0.25 if board else 0):
            return
        last[0] = now
        if board is None:
            if final or ticker.due():
                print(f"[{int(now - t0):5d}s] {s['phase']}: {s['done']}/{s['total']} groups, "
                      f"{s.get('answers', 0):,} answers", file=sys.stderr, flush=True)
            return
        if "q" in board.keys():
            raise KeyboardInterrupt
        th, size = board.theme(), board.size()
        done, total = s["done"], s["total"]
        left = (total - done) * (now - t0) / done if done else None
        text = f"{100 * done // max(1, total)}%  {done:,}/{total:,} groups  ETA {dashkit.dur(left)}"
        gate = s.get("gate") or {}
        head = [dashkit.progress_line(done, total, size[0] - 5, th, text),
                dashkit.Line(f"{s['phase']}   answers {s.get('answers', 0):,}   articles {s.get('articles', 0):,}"),
                dashkit.Line(f"best answer per article so far:  pass {gate.get('pass', 0):,}   "
                             f"deferred {gate.get('deferred', 0):,}   fail {gate.get('fail', 0):,}"),
                dashkit.Line(f"last group {s.get('last', '')}")]
        board.draw(dashkit.batch_screen(size, th, dashkit.Line(("Coverage gate (Q6.1)", "title")), head,
                                        rtitle=dashkit.Line((f"{int(now - t0)} s", "dim")), keys=[("q", "stop")]))

    return board, progress


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True, help="sym run directory (answers.jsonl, plan.tsv)")
    ap.add_argument("--out", type=Path, required=True, help="stage 01/02 output directory (laws.jsonl, parsed/)")
    ap.add_argument("--rows", choices=("mapped", "all"), default="mapped",
                    help="mapped: rows recovered from batch results (M5.2); all: every row with an answer")
    ap.add_argument("--laws", default="", help="comma-separated law uids")
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--mismatches", type=Path, help="mismatches.tsv of the recovery run (default: next to sym_run)")
    ap.add_argument("--compare", type=Path, help="answers.jsonl of a lawlean-ml gate run: write m52_comparison.md")
    ap.add_argument("--dest", type=Path, help="write the outputs here (platform adapter) instead of a new run")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    a = ap.parse_args(argv)
    run_dir, out = a.run.resolve(), a.out.resolve()
    mism = a.mismatches or run_dir.parent.parent / "mismatches.tsv"
    ws = runio.workspace()
    pins = runio.pins(ws / "data", ("legalize-kr",))
    params = {"rows": a.rows, "laws": a.laws or None, "workers": a.workers or None}
    ctx = {"pins": [{"name": n, "commit": c["pin"]} for n, c in pins.items()],
           "code_commit": runio.git(ROOT, "rev-parse", "HEAD"),
           "prompt_sha256": q6run.sha256_file(ROOT / "prompts" / "task_sym.md"),
           "sym_run": sym_run_id(run_dir) or run_dir.name}
    cfg = {"out": out, "run": run_dir, "rows": a.rows, "laws": a.laws.split(",") if a.laws else None,
           "workers": a.workers, "mismatches": mism, "compare": a.compare}
    board, progress = make_progress(a.plain)
    try:
        if board:
            board.enter()
        try:
            if a.dest:
                a.dest.mkdir(parents=True, exist_ok=True)
                res = q6run.run(cfg, lambda n: a.dest / n, ctx, progress)
                where = a.dest
            else:
                inputs = [run_dir / "answers.jsonl", out / "laws.jsonl"] + ([a.compare] if a.compare else [])
                with stage_run(ws, "q6_coverage", {**params, "sym_run": ctx["sym_run"]}, inputs, pins) as sr:
                    res = q6run.run(cfg, lambda n: sr.output(n, "analysis"), ctx, progress)
                    sr.counts = res["manifest_counts"]
                where = sr.dir
        finally:
            if board:
                board.leave()
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    print(where)
    print(json.dumps(res["counts"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
