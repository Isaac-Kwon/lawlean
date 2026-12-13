#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parsing-only analyses (wave 11): rules over the parsed corpus and the reference graph. No model, no Lean.

  python scripts/survey.py network          --graph <graph run> [--analyses <run>] [--seed N]        (PA1)
  python scripts/survey.py complexity       --graph <graph run>                                        (PA2)
  python scripts/survey.py abbrev           --graph <graph run>                                        (PA4)
  python scripts/survey.py delegation-scope --graph <graph run> --rules <extract_rules run>            (PA7)

A run is an id under out/runs or a directory. Standalone, each subcommand makes a run (manifest with the sha256 of
every input file); with --out the files are written there (the platform tool wrapper does this).
Results are review candidates, not errors. Items carry their lineage (uid, article). Statistics are split by in force
at the corpus pin and not yet in force. Same inputs and seed give identical output.
Progress: one status line per phase on stderr (the CLI/TUI form is generated from this option list).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.quality import runio                                      # noqa: E402
from lawlean.survey import common                                      # noqa: E402

SEED = 20261213
SUBS = {
    "network": ("PA1", "survey_network", "Network structure of the law and article graphs: PageRank, k-core, betweenness, communities, reading burden"),
    "complexity": ("PA2", "survey_complexity", "Drafting complexity per article, law, ministry and promulgation year"),
    "abbrev": ("PA4", "survey_abbrev", "In-law abbreviation and definition consistency"),
    "delegation-scope": ("PA7", "survey_delegation_scope", "Scope classes of delegation clauses: stated, partly stated, blanket"),
}


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, (task, _stage, summary) in SUBS.items():
        p = sub.add_parser(name, help=f"{task}: {summary}", description=summary)
        p.add_argument("--graph", required=True, help="graph run (id under out/runs or directory)")
        if name == "network":
            p.add_argument("--analyses", help="analyses run, for the hub_laws cross-check")
        if name == "delegation-scope":
            p.add_argument("--rules", required=True, help="extract_rules run with delegations.jsonl")
        p.add_argument("--seed", type=int, default=SEED, help="seed of every sampling step")
        p.add_argument("--judgements", type=Path, help="json file with the hand judgement of the 30-row samples")
        p.add_argument("--out", type=Path, help="write the outputs here instead of a new run")
        p.add_argument("--plain", "--no-tui", action="store_true", help="status lines (the default; kept for the stage wrapper)")
    return ap


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    task, stage, _ = SUBS[a.cmd]
    ws = runio.workspace()
    graph = common.resolve_run(a.graph, ws)
    analyses = common.resolve_run(a.analyses, ws) if getattr(a, "analyses", None) else None
    rules = common.resolve_run(a.rules, ws) if getattr(a, "rules", None) else None
    judged = json.loads(a.judgements.read_text(encoding="utf-8")) if a.judgements else None
    t0, last = time.monotonic(), [0.0]

    def progress(phase: str, done: int = 0, total: int = 0) -> None:
        now = time.monotonic()
        if done and now - last[0] < 10:
            return
        last[0] = now
        tail = f": {done:,}/{total:,}" if total else (f": {done:,}" if done else "")
        print(f"[{int(now - t0):4d}s] {task} {phase}{tail}", file=sys.stderr, flush=True)

    ctx = common.Ctx(graph, analyses, rules, a.seed, judged, progress)
    inputs = [graph / "laws.jsonl"]
    import importlib
    mod = importlib.import_module("lawlean.survey." + {"network": "network", "complexity": "complexity", "abbrev": "abbrev",
                                                        "delegation-scope": "delegscope"}[a.cmd])
    inputs += [graph / f for f in mod.GRAPH_FILES]
    if analyses and a.cmd == "network":
        inputs.append(analyses / "analysis" / "hub_laws.csv")
    if rules:
        inputs += [rules / f for f in mod.RULE_FILES]
    inputs += [Path(__file__).resolve().parents[1] / f for f in getattr(mod, "EXTRA_INPUTS", ())]
    if a.judgements:
        inputs.append(a.judgements)
    params = {"graph_run": common.run_id_of(graph), "analyses_run": common.run_id_of(analyses) if analyses else None,
              "rules_run": common.run_id_of(rules) if rules else None, "seed": a.seed,
              "judgements_sha256": runio.sha256(a.judgements) if a.judgements else None}
    try:
        with common.lifecycle(stage, params, inputs, a.out) as life:
            stats = mod.run(ctx, life)
            where = life.dir
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    print(where)
    print(json.dumps(life.counts, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
