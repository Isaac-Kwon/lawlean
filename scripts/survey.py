#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parsing-only analyses (wave 11): rules over the parsed corpus and the reference graph. No model, no Lean.

  python scripts/survey.py network          --graph <graph run> [--analyses <run>] [--seed N]        (PA1)
  python scripts/survey.py complexity       --graph <graph run>                                        (PA2)
  python scripts/survey.py abbrev           --graph <graph run>                                        (PA4)
  python scripts/survey.py delegation-scope --graph <graph run> --rules <extract_rules run>            (PA7)
  python scripts/survey.py legal-checks     --graph <graph run>                                        (03d, input of PA8)
  python scripts/survey.py procedure-periods --graph <graph run> --legal <legal-checks run>             (PA8)
  python scripts/survey.py bodies           --graph <graph run>                                        (PA9)
  python scripts/survey.py style            --graph <graph run>                                        (PA3)
  python scripts/survey.py penalty         --graph <graph run> --rules <extract_rules run>            (PA5)
  python scripts/survey.py holders          --graph <graph run>                                        (FN7)
  python scripts/survey.py boilerplate      --graph <graph run>                                        (PA6)

A run is an id under out/runs or a directory; files a run does not hold itself (laws, units, parsed/ of a graph
run) are read from the run it was built from, and result files of a tool run from its tool/. Standalone, each subcommand makes a run (manifest with the sha256 of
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

from lawlean.platform import runfiles                                  # noqa: E402
from lawlean.quality import runio                                      # noqa: E402
from lawlean.survey import common                                      # noqa: E402

SEED = 20261213
MODULES = {"network": "network", "complexity": "complexity", "abbrev": "abbrev", "delegation-scope": "delegscope",
           "legal-checks": "legalrun", "procedure-periods": "periods", "bodies": "bodies", "style": "style", "boilerplate": "boilerplate", "penalty": "penalty", "holders": "holders"}
OPTIONS = {"network": ("analyses",), "delegation-scope": ("rules",), "procedure-periods": ("legal",), "penalty": ("rules",)}
HELP = {"analyses": "analyses run, for the hub_laws cross-check", "rules": "extract_rules run with the rule records",
        "legal": "legal-checks run with legal/periods.jsonl"}
SUBS = {
    "legal-checks": ("PA8", "survey_legal_checks", "Stage 03d (periods, deeming, 준용 ...) on the graph run, as a run of its own"),
    "network": ("PA1", "survey_network", "Network structure of the law and article graphs: PageRank, k-core, betweenness, communities, reading burden"),
    "complexity": ("PA2", "survey_complexity", "Drafting complexity per article, law, ministry and promulgation year"),
    "abbrev": ("PA4", "survey_abbrev", "In-law abbreviation and definition consistency"),
    "delegation-scope": ("PA7", "survey_delegation_scope", "Scope classes of delegation clauses: stated, partly stated, blanket"),
    "style": ("PA3", "survey_style", "Plain-language and style review candidates by a pinned rule table"),
    "boilerplate": ("PA6", "survey_boilerplate", "Boilerplate clusters (shingles + MinHash), deviants, 양벌규정 without the due-care proviso"),
    "penalty": ("PA5", "survey_penalty", "Penalty proportionality on sanction records (provisional, owner must confirm the ratio table)"),
    "holders": ("FN7", "holders", "Rights/duties holder changes between neighbouring sentences, paragraphs and articles (국민 vs 누구든지, 피고인 vs 피의자)"),
    "bodies": ("PA9", "survey_bodies", "Registry of bodies created by statute, their references, near-duplicate names"),
    "procedure-periods": ("PA8", "survey_procedure_periods", "The same procedure with different periods, by procedure noun"),
}


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, (task, _stage, summary) in SUBS.items():
        p = sub.add_parser(name, help=f"{task}: {summary}", description=summary)
        p.add_argument("--graph", required=True, help="graph run (id under out/runs or directory)")
        for opt in OPTIONS.get(name, ()):
            p.add_argument("--" + opt, required=opt != "analyses", help=f"{HELP[opt]} (id under out/runs or directory)")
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
    ws = runio.workspace()
    import importlib
    mod = importlib.import_module("lawlean.survey." + MODULES[a.cmd])
    with runfiles.Views(ws, a.out) as views:
        need = ("laws.jsonl", *mod.GRAPH_FILES, *(d + "/" for d in getattr(mod, "GRAPH_DIRS", ())))
        graph = views.graph(a.graph, required=need)
        hub = ("analysis/hub_laws.csv",) if a.cmd == "network" else ()
        analyses = views.run(a.analyses, required=hub) if getattr(a, "analyses", None) else None
        rules = views.run(a.rules, required=mod.RULE_FILES) if getattr(a, "rules", None) else None
        legal = views.run(a.legal, required=mod.LEGAL_FILES) if getattr(a, "legal", None) else None
        return analyse(a, mod, graph, analyses, rules, legal)


def analyse(a, mod, graph: Path, analyses: Path | None, rules: Path | None, legal: Path | None) -> int:
    task, stage, _ = SUBS[a.cmd]
    judged = json.loads(a.judgements.read_text(encoding="utf-8")) if a.judgements else None
    t0, last = time.monotonic(), [0.0]

    def progress(phase: str, done: int = 0, total: int = 0) -> None:
        now = time.monotonic()
        if done and now - last[0] < 10:
            return
        last[0] = now
        tail = f": {done:,}/{total:,}" if total else (f": {done:,}" if done else "")
        print(f"[{int(now - t0):4d}s] {task} {phase}{tail}", file=sys.stderr, flush=True)

    ctx = common.Ctx(graph, analyses, rules, a.seed, judged, progress, legal=legal)
    inputs = [graph / "laws.jsonl"]
    inputs += [graph / f for f in mod.GRAPH_FILES]
    for d in getattr(mod, "GRAPH_DIRS", ()):
        inputs += sorted(p for p in (graph / d).iterdir() if p.is_file())
    if analyses and a.cmd == "network":
        inputs.append(analyses / "analysis" / "hub_laws.csv")
    if rules:
        inputs += [rules / f for f in mod.RULE_FILES]
    if legal:
        inputs += [legal / f for f in mod.LEGAL_FILES]
    inputs += [Path(__file__).resolve().parents[1] / f for f in getattr(mod, "EXTRA_INPUTS", ())]
    if a.judgements:
        inputs.append(a.judgements)
    params = {"graph_run": common.run_id_of(graph), "analyses_run": common.run_id_of(analyses) if analyses else None,
              "rules_run": common.run_id_of(rules) if rules else None,
              "legal_run": common.run_id_of(legal) if legal else None, "seed": a.seed,
              "judgements_sha256": runio.sha256(a.judgements) if a.judgements else None}
    try:
        with common.lifecycle(stage, params, inputs, a.out) as life:
            stats = mod.run(ctx, life)
            if judged and stats.get("judged"):
                life.precision = common.precision(stats["judged"], judged)
            life.write_view(stage, f"{task} {a.cmd}", summary=SUBS[a.cmd][2], phases=ctx.phases)
            where = life.dir
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    print(where)
    print(json.dumps(life.counts, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
