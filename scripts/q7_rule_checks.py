#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""SP4 rule checks that need no IR: citation wording, sanctions whose target is deleted, R3 split by 부칙 deeming.

  python scripts/q7_rule_checks.py --out <graph run or stage 01/02 output> [--sanctions <sanctions.jsonl>]
      [--analyses <analyses run>] [--judgements <json>] [--plain]

Reads the stage 01/02 output (units, laws, edges, parsed/); the sanction records (X1.1, extract_rules run) are
optional: without them the sanction check is skipped. Standalone, the outputs go to a new run under
<workspace>/out/runs/ with a manifest; with --dest (the platform adapter) they are written there.
Items are review candidates, not errors. Every item carries its lineage (items.jsonl).
Screen: progress per phase and finding counts (q stops). Plain status lines when stderr is not a terminal,
with --plain or LAWLEAN_TUI=0.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.platform import runfiles  # noqa: E402
from lawlean.platform import dashkit, progress as job_progress                                   # noqa: E402
from lawlean.quality import q7rules, runio                             # noqa: E402
from lawlean.quality.stagerun import stage_run                         # noqa: E402


def run_id_of(p: Path) -> str | None:
    for q in (p, *p.parents):
        if q.parent.name == "runs":
            return q.name
    return None


def make_progress(plain: bool):
    board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
    ticker = dashkit.Ticker(10.0)
    t0 = time.monotonic()
    last = [0.0]

    def progress(s: dict) -> None:
        now = time.monotonic()
        job_progress.step(s["phase"], s["done"], s["total"] or None)
        if board is None:
            if ticker.due() or s["phase"] == "writing":
                print(f"[{int(now - t0):4d}s] {s['phase']}: {s['done']:,}/{s['total'] or '?'}", file=sys.stderr,
                      flush=True)
            return
        if now - last[0] < 0.25:
            return
        last[0] = now
        if "q" in board.keys():
            raise KeyboardInterrupt
        th, size = board.theme(), board.size()
        done, total = s["done"], s["total"]
        head = [dashkit.progress_line(done, max(total, 1), size[0] - 5, th,
                                      f"{s['phase']}  {done:,}/{total:,}" if total else f"{s['phase']}  {done:,}")]
        board.draw(dashkit.batch_screen(size, th, dashkit.Line(("Rule checks without IR (SP4)", "title")), head,
                                        rtitle=dashkit.Line((f"{int(now - t0)} s", "dim")), keys=[("q", "stop")]))

    return board, progress


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True, help="stage 01/02 output (units.jsonl, laws.jsonl, edges.jsonl, parsed/)")
    ap.add_argument("--sanctions", default="", help="sanctions.jsonl of the rule extraction (X1.1); empty: skip the check")
    ap.add_argument("--analyses", type=Path, help="analyses run (stage 03) for the broken_refs cross-reference")
    ap.add_argument("--judgements", type=Path, help="json with the hand judgement of the 30-row samples")
    ap.add_argument("--dest", type=Path, help="write the outputs here (platform adapter) instead of a new run")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    a = ap.parse_args(argv)
    with runfiles.Views(runio.workspace(), a.dest) as views:        # a graph run of the contract layout works too
        g = views.graph(a.out, required=("laws.jsonl", "units.jsonl", "edges.jsonl", "parsed/"))
        return check(a, g)


def check(a, g: Path) -> int:
    san = Path(a.sanctions).resolve() if a.sanctions else None
    if san and san.is_dir():                                   # an extract_rules run
        san = runfiles.find_file(san, "sanctions.jsonl")
    ws = runio.workspace()
    pins = runio.pins(ws / "data", ("legalize-kr",))
    broken = (a.analyses.resolve() / "analysis" / "broken_refs.csv") if a.analyses else None
    judged = json.loads(a.judgements.read_text(encoding="utf-8")) if a.judgements else None
    files = [g / "units.jsonl", g / "laws.jsonl", g / "edges.jsonl"]
    files = [runfiles.real(p) for p in files] + [p for p in (san, broken) if p]
    inputs_ctx = [{"run": run_id_of(p), "file": p.name, "sha256": runio.sha256(p)} for p in files]
    jsha = runio.sha256(a.judgements) if a.judgements else None      # a hand-made file, kept in the run as an output
    if jsha:
        inputs_ctx.append({"run": None, "file": "judgements.json", "sha256": jsha, "made_by": judged.get("made_by"),
                           "model": judged.get("model")})
    input_runs = {k: run_id_of(p) for k, p in (("graph", g), ("sanctions", san), ("analyses", a.analyses)) if p}
    ctx = {"pin": pins["legalize-kr"]["pin"], "code_commit": runio.git(ROOT, "rev-parse", "HEAD"),
           "inputs": inputs_ctx, "input_runs": input_runs, "sanctions_run": run_id_of(san) if san else None}
    cfg = {"graph": g, "sanctions": san, "broken": broken, "judgements": judged}
    board, progress = make_progress(a.plain)
    try:
        if board:
            board.enter()
        try:
            if a.dest:
                a.dest.mkdir(parents=True, exist_ok=True)
                res = q7rules.run(cfg, lambda n: a.dest / n, ctx, progress)
                where = a.dest
            else:
                params = {"graph_run": run_id_of(g), "sanctions": san.name if san else None,
                          "sanctions_run": ctx["sanctions_run"], "analyses_run": run_id_of(a.analyses) if a.analyses else None, "judgements_sha256": jsha}
                with stage_run(ws, "q7_rule_checks", params, files, pins) as sr:
                    res = q7rules.run(cfg, lambda n: sr.output(n, "rule_checks"), ctx, progress)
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
