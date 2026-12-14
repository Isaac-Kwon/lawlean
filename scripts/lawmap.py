#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""MP1 law map data: one lawmap.json (lawlean.lawmap/v1) from a graph run.

  python scripts/lawmap.py run --graph <graph run id or dir> [--analyses-run R] [--checks-run R] [--rules-run R] [--verify-run R]
      [--lawgo-cache DIR] [--today YYYY-MM-DD] [--dest DIR] [--plain]
  python scripts/lawmap.py domain-table [--write | --check]

`run` reads laws.jsonl, edges.jsonl and law_edges.csv of the graph run and the finding counts of the other runs (a
run id under out/runs or a directory; omit one to leave that source out), and writes out/runs/<id>-lawmap-<hex>/
lawmap.json with a manifest that records every input run and file hash. The graph run is a parameter, so a new graph
run needs no code change. `domain-table` makes vocab/ministry_domain.tsv from the ministries at the corpus pin
(--check compares, --write rewrites). A ministry without a rule is an error.
Findings are review candidates, not errors. Screen: progress per phase (q stops); plain status lines when stderr is
not a terminal, with --plain or LAWLEAN_TUI=0. View contract: no view.json yet (see the lane report, Requests).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.lawmap import domains, inputs, stage                       # noqa: E402
from lawlean.platform import dashkit, progress as job_progress, runfiles  # noqa: E402
from lawlean.quality import runio                                       # noqa: E402
from lawlean.quality.stagerun import stage_run                          # noqa: E402

PHASES = ("laws", "edges", "findings", "nodes", "writing")


def make_progress(plain: bool):
    board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
    ticker = dashkit.Ticker(5.0)
    t0, last, seen = time.monotonic(), [0.0], []

    def progress(s: dict) -> None:
        now = time.monotonic()
        if s["phase"] not in seen:
            seen.append(s["phase"])
        job_progress.step(s["phase"], s["done"])                  # the job's progress file
        if board is None:
            if ticker.due() or s["done"] == 0:
                print(f"[{int(now - t0):4d}s] {s['phase']}: {s['done']:,}", file=sys.stderr, flush=True)
            return
        if now - last[0] < 0.25:
            return
        last[0] = now
        if "q" in board.keys():
            raise KeyboardInterrupt
        th, size = board.theme(), board.size()
        k = PHASES.index(s["phase"]) if s["phase"] in PHASES else 0
        head = [dashkit.progress_line(k, len(PHASES), size[0] - 5, th, f"{s['phase']}  {s['done']:,}")]
        board.draw(dashkit.batch_screen(size, th, dashkit.Line(("Law map (MP1)", "title")), head,
                                        rtitle=dashkit.Line((f"{int(now - t0)} s", "dim")), keys=[("q", "stop")]))

    return board, progress


def cmd_domain_table(a) -> int:
    ws = runio.workspace()
    commit, counts = domains.pinned_ministries(ws / "data" / "legalize-kr")
    pin = runio.pins(ws / "data", ("legalize-kr",))["legalize-kr"]["pin"]
    if commit != pin:
        print(f"corpus HEAD {commit} differs from the pin {pin}", file=sys.stderr)
        return 2
    text = domains.render_table(counts, pin)
    if a.write:
        domains.TABLE.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {domains.TABLE} ({len(counts)} ministries)")
        return 0
    same = domains.TABLE.read_text(encoding="utf-8") == text
    print("table is current" if same else "table differs from the rules; run with --write")
    return 0 if same else 1


def cmd_run(a) -> int:
    ws = runio.workspace()
    with runfiles.Views(ws, a.dest) as views:
        g = views.graph(a.graph, required=("laws.jsonl", "edges.jsonl", "law_edges.csv"))
        opt = {k: views.run(v, required=inputs.SOURCE_FILES[k], subdirs=("tool", "rule_checks"))
               for k, v in (("analyses", a.analyses), ("checks", a.checks), ("rules", a.rules), ("verify", a.verify)) if v}
        return build_map(a, ws, g, opt)


def build_map(a, ws: Path, g: Path, opt: dict) -> int:
    pins = runio.pins(ws / "data", ("legalize-kr",))
    commit = pins["legalize-kr"]["pin"]
    today = a.today
    if not today and "analyses" in opt:
        try:
            today = json.loads((opt["analyses"] / "manifest.json").read_text(encoding="utf-8"))["params"]["today"]
        except (OSError, KeyError, ValueError):
            today = None
    today = today or "2026-12-09"
    cache = Path(a.lawgo_cache) if a.lawgo_cache else ws / "data" / "collection" / "lawgo-api" / "lsStmd"
    table = domains.load_table()
    stale = [f"{k}={inputs.superseded_by(v)}" for k, v in (("graph", g), *opt.items()) if inputs.superseded_by(v)]
    for s in stale:
        print(f"warning: input run is superseded: {s}", file=sys.stderr)
    input_runs = {k: inputs.run_id_of(v) for k, v in (("graph", g), *opt.items())}
    files = [g / "laws.jsonl", g / "edges.jsonl", g / "law_edges.csv"]
    for k, v in opt.items():                  # every file the stage reads goes into inputs[] with its hash
        files += inputs.source_files(k, v)
    files = [runfiles.real(p) for p in files]
    cfg = {"graph": g, "lawgo_cache": cache if cache.is_dir() else None, "today": today, "table": table,
           "audited_cross_law_refs": a.audited_cross_law_refs, **opt}
    ctx = {"corpus_commit": commit, "code_commit": runio.git(ROOT, "rev-parse", "HEAD"), "input_runs": input_runs}
    board, progress = make_progress(a.plain)
    try:
        if board:
            board.enter()
        try:
            params = {"graph_run": input_runs["graph"], "input_runs": input_runs, "today": today,
                      "domain_table_sha256": inputs.sha256_file(domains.TABLE),
                      "superseded_inputs": stale, "note": a.note}
            if a.dest:
                a.dest.mkdir(parents=True, exist_ok=True)
                res = stage.run(cfg, ctx, progress)
                progress({"phase": "writing", "done": 0, "total": 0})
                _write(res, a.dest / "lawmap.json")
                _write_view(res, a.dest)
                where = a.dest
            else:
                with stage_run(ws, "lawmap", params, files, pins) as sr:
                    res = stage.run(cfg, ctx, progress)
                    progress({"phase": "writing", "done": 0, "total": 0})
                    _write(res, sr.output("lawmap.json", "lawmap"))
                    _write_view(res, sr.dir)
                    sr.artifacts.append(("view.json", "view"))
                    sr.counts = {"unit": "law", "total": res["counts"]["laws"]}
                    sr.run.m["params"]["stats"] = res["counts"]
                    sr.run.m["params"]["lsstmd_files"] = res["used"]
                    sr.run.m["inputs"] += [{"type": "file", "file": (cache / u["file"]).resolve().relative_to(ws.resolve()).as_posix(),
                                            "sha256": u["sha256"]} for u in res["used"]]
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


def _write_view(res: dict, directory: Path) -> None:
    """view.json beside lawmap.json (docs/contracts/view.md): the counts of the law map."""
    from lawlean.platform import view
    v = view.View("lawmap", "Law map", title_ko="법령 지도", labels=["rule_based"],
                  summary="Domains, folded laws, aggregated cross-law edges and finding counts")
    v.step("build", "Build the law map", counts={k: n for k, n in res["counts"].items() if isinstance(n, (int, float))})
    v.output("lawmap", "lawmap.json", "json", bytes=(directory / "lawmap.json").stat().st_size, step="build")
    v.counts("counts", "Counts", res["counts"])
    v.write(directory)


def _write(res: dict, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(res["doc"], fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="build lawmap.json")
    r.add_argument("--graph", required=True, help="graph run (id under out/runs, or a directory)")
    for k, h in (("analyses", "analyses run (analysis/broken_refs.csv)"), ("checks", "17_check run (check/defects.jsonl)"),
                 ("rules", "q7_rule_checks run (items.jsonl)"), ("verify", "verify_refs run (cross_pairs.jsonl)")):
        r.add_argument(f"--{k}-run", f"--{k}", dest=k, help=h)
    r.add_argument("--lawgo-cache", help="lsStmd cache directory (default: data/collection/lawgo-api/lsStmd)")
    r.add_argument("--today", help="date for the pending flag (default: the analyses run's date, else 2026-12-09)")
    r.add_argument("--audited-cross-law-refs", type=int, help="audited figure to show beside the reconciliation")
    r.add_argument("--note", default="", help="free text recorded in the manifest")
    r.add_argument("--dest", type=Path, help="write here (platform adapter) instead of a new run")
    r.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    r.set_defaults(fn=cmd_run)
    d = sub.add_parser("domain-table", help="make or check vocab/ministry_domain.tsv")
    d.add_argument("--write", action="store_true")
    d.add_argument("--check", action="store_true")
    d.set_defaults(fn=cmd_domain_table)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
