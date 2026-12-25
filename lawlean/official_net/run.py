# SPDX-License-Identifier: Apache-2.0
"""The command line shared by the scripts of this package: common options, the run directory and its manifest."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lawlean.llmops import lawgo, runs
from lawlean.platform import config, runfiles

from .common import PIN_DATE, Board, Cache, MissingData, read_snapshot


def parser(doc: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, help="law.go.kr response cache; default: <data>/collection/lawgo-api")
    ap.add_argument("--units", type=Path, help="directory with laws.jsonl (and units.jsonl) of stage 01")
    ap.add_argument("--dest", type=Path, help="write the outputs here (platform adapter) instead of a new run")
    ap.add_argument("--runs", type=Path, help="run store used to resolve --snapshot; default: <workspace>/out/runs")
    ap.add_argument("--snapshot", help="read only the cache files recorded by an earlier run (run id, directory or file)")
    ap.add_argument("--laws", action="append", metavar="LAW",
                    help="restrict to this law (uid or title); repeat for several")
    ap.add_argument("--sample", type=int, default=0, metavar="N",
                    help="also write N seeded rows to sample.jsonl for hand judgement")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    return ap


def add_date(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--date", default=PIN_DATE, help="reference date, YYYYMMDD (default: the corpus pin date)")


def add_graph(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--graph", type=Path, help="directory with the stage 02 files; default: --units")


def main(stage: str, title: str, analyse, ap: argparse.ArgumentParser, argv: list[str] | None = None) -> int:
    """`analyse(args, cache, board, dest) -> None` does the work; `dest` is where the result files go."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = ap.parse_args(argv)
    cfg = config.load()
    a.cache = a.cache or cfg.data / "collection" / lawgo.COLLECTION
    a.units = a.units or getattr(a, "graph", None)
    if not a.units:
        ap.error("--units (or --graph) is required: the directory with laws.jsonl")
    if getattr(a, "graph", "absent") is None:
        a.graph = a.units
    a.runs = a.runs or cfg.out / "runs"
    try:
        only = read_snapshot(a.snapshot, a.runs) if a.snapshot else None
        cache = Cache(a.cache, only)
        dest = a.dest or runs.new_run_dir(a.runs, stage.replace("_", "-"))
        with Board(title, a.plain) as board:
            analyse(a, cache, board, dest)
    except MissingData as e:
        print(f"missing data: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    if not a.dest:                                              # standalone: this process writes the manifest
        inputs = [runfiles.real(Path(d) / n) for d, n in ((a.units, "laws.jsonl"), (getattr(a, "graph", None), "edges.jsonl"))
                  if d and (Path(d) / n).is_file()]
        inputs.append(dest / "snapshot.jsonl")
        inputs += getattr(a, "extra_inputs", [])                # other files an analysis read
        runs.write_manifest(dest, stage, params={k: str(v) for k, v in vars(a).items()
                                                 if v not in (None, False) and k != "extra_inputs"},
                            inputs=[{"file": Path(p).as_posix(), "sha256": runs.sha256(p)} for p in inputs],
                            outputs=sorted(f for f in dest.rglob("*") if f.is_file() and f.name != "manifest.json"))
    print(dest)
    return 0
