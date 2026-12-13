#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reader uses of the statute graph (lane RE): what depends on an article, and what to read with it.

  python scripts/reader.py impact --graph <graph run> [--analyses <analyses run>] [--max-depth 3] [--cap 300]
  python scripts/reader.py obligations --graph <graph run> --extract-rules <extract_rules run> [--law L001999] [--export md|docx|both]
  python scripts/reader.py bundle --graph <graph run> --extract-rules <extract_rules run> [--budget 20000]
                                  [--law L001692 ...] [--sample 20] [--judgements FILE]

impact (RE3): for every article, the articles that cite it, apply it with 준용, cite it as the basis of a lower
statute, and the lower rules (시행령, 행정규칙, 조례) it delegates to, with depth and edge kind.
obligations (RE2): per law and actor, the filing duties with deadline, 별지 서식 and the sanction for a breach.
bundle (RE1): for every article, what to read with it: the 준용 targets with their text and the rule-based
substitutions, the defined terms, the delegation chain, 부칙 and effective dates, related decisions.

Inputs are adopted runs and the pinned corpus (read-only); nothing is fetched. Every output carries its lineage.
Nothing here is legal advice; links that are not certain are marked. Standalone, the outputs go to a new run under
<workspace>/out/runs/ with a manifest listing every input file with its sha256; with --dest (the platform adapter)
they are written there. Screen: progress per phase (q stops); plain status lines when stderr is not a terminal, with
--plain or LAWLEAN_TUI=0.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.reader import common, graphio                              # noqa: E402


def run_id_of(p: Path) -> str | None:
    for q in (p, *p.parents):
        if q.parent.name == "runs":
            return q.name
    return None


def graph_inputs(g: Path, names=("laws.jsonl", "units.jsonl", "edges.jsonl", "edges_lawgo_admrule.jsonl",
                                 "edges_lawgo_ordinance.jsonl")) -> list[dict]:
    return [common.file_input(g / n, run_id_of(g)) for n in names if (g / n).exists()]


def today_of(analyses: Path | None, given: str | None) -> str:
    if given:
        return given
    if analyses and (analyses / "manifest.json").exists():
        t = json.loads((analyses / "manifest.json").read_text(encoding="utf-8")).get("params", {}).get("today")
        if t:
            return t
    return graphio.PIN_DATE


def cmd_impact(a) -> int:
    from lawlean.reader import impact
    g = a.graph.resolve()
    an = a.analyses.resolve() if a.analyses else None
    today = today_of(an, a.today)
    inputs = graph_inputs(g)
    if an and (an / "analysis" / "hub_laws.csv").exists():
        inputs.append(common.file_input(an / "analysis" / "hub_laws.csv", run_id_of(an)))
    params = {"graph_run": run_id_of(g), "analyses_run": run_id_of(an) if an else None, "max_depth": a.max_depth,
              "cap": a.cap, "today": today}
    checks = list(impact.HAND_PICKED) + [(u, "given with --check") for u in a.check or []]
    cfg = {"graph": g, "analyses": an, "max_depth": a.max_depth, "cap": a.cap, "today": today, "checks": checks}

    def body(path_of, progress):
        return impact.run(cfg, path_of, params, progress)
    where, res = common.execute("reader_impact", "Amendment impact index (RE3)", params, inputs, a.plain, a.dest, body)
    print(where)
    print(json.dumps(res["counts"], ensure_ascii=False))
    return 0


def cmd_bundle(a) -> int:
    from lawlean.reader import bundle
    g = a.graph.resolve()
    er = a.extract_rules.resolve()
    an = a.analyses.resolve() if a.analyses else None
    today = today_of(an, a.today)
    inputs = graph_inputs(g) + [common.file_input(g / n, run_id_of(g)) for n in ("terms.jsonl", "term_uses.jsonl")]
    inputs.append(common.dir_input(g / "parsed", run_id_of(g)))
    inputs.append(common.file_input(er / "mutatis.jsonl", run_id_of(er)))
    if an and (an / "analysis" / "pending_changes.csv").exists():
        inputs.append(common.file_input(an / "analysis" / "pending_changes.csv", run_id_of(an)))
    if a.ccourt:
        inputs.append(common.file_input(a.ccourt.resolve()))
    judged = json.loads(a.judgements.read_text(encoding="utf-8")) if a.judgements else None
    if a.judgements:
        inputs.append(common.file_input(a.judgements.resolve()))
    params = {"graph_run": run_id_of(g), "extract_rules_run": run_id_of(er), "analyses_run": run_id_of(an) if an else None,
              "budget": a.budget, "today": today, "laws": a.law or None, "sample": a.sample, "seed": a.seed,
              "articles": a.article or None}
    cfg = {"graph": g, "extract_rules": er, "analyses": an, "budget": a.budget, "today": today, "laws": a.law or None,
           "sample": a.sample, "seed": a.seed, "articles": a.article or None, "ccourt": a.ccourt.resolve() if a.ccourt else None, "judgements": judged}

    def body(path_of, progress):
        return bundle.run(cfg, path_of, params, progress)
    where, res = common.execute("reader_bundle", "Article reading bundle (RE1)", params, inputs, a.plain, a.dest, body)
    print(where)
    print(json.dumps(res["counts"], ensure_ascii=False))
    return 0


def cmd_obligations(a) -> int:
    from lawlean.reader import obligations, tables
    g = a.graph.resolve()
    er = a.extract_rules.resolve()
    an = a.analyses.resolve() if a.analyses else None
    today = today_of(an, a.today)
    actors = (a.actors or tables.VOCAB / "actors.tsv").resolve()
    filings = (a.filings or tables.VOCAB / "filings.tsv").resolve()
    inputs = graph_inputs(g) + [common.file_input(er / "sanctions.jsonl", run_id_of(er)),
                                common.file_input(actors), common.file_input(filings)]
    params = {"graph_run": run_id_of(g), "extract_rules_run": run_id_of(er), "today": today, "laws": a.law or None, "export": a.export}
    cfg = {"graph": g, "extract_rules": er, "today": today, "laws": a.law or None, "export": a.export, "actors": actors, "filings": filings}

    def body(path_of, progress):
        return obligations.run(cfg, path_of, params, progress)
    where, res = common.execute("reader_obligations", "Per-actor obligation sheets (RE2)", params, inputs, a.plain, a.dest, body)
    print(where)
    print(json.dumps(res["counts"], ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common_opts(p):
        p.add_argument("--graph", type=Path, required=True, help="graph run (units, laws, edges, parsed/)")
        p.add_argument("--analyses", type=Path, help="analyses run (stage 03): hub_laws.csv and the reference date")
        p.add_argument("--today", help="reference date YYYY-MM-DD for in-force status (default: the analyses run's date)")
        p.add_argument("--dest", type=Path, help="write the outputs here (platform adapter) instead of a new run")
        p.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")

    p = sub.add_parser("impact", help="amendment impact index (RE3)")
    common_opts(p)
    p.add_argument("--max-depth", type=int, default=3, help="how many steps of dependents to follow")
    p.add_argument("--cap", type=int, default=300, help="largest number of entries listed per article")
    p.add_argument("--check", action="append", help="article uid to check against an independent scan; repeat for several")
    p.set_defaults(func=cmd_impact)

    p = sub.add_parser("bundle", help="article reading bundle (RE1)")
    common_opts(p)
    p.add_argument("--extract-rules", type=Path, required=True, help="extract_rules run (mutatis.jsonl with substitutions)")
    p.add_argument("--budget", type=int, default=20000, help="largest size of one bundle in bytes")
    p.add_argument("--law", action="append", help="law uid to build; repeat for several (default: every law)")
    p.add_argument("--sample", type=int, default=0, help="also write this many seeded articles with their source text for judging")
    p.add_argument("--article", action="append", help="article uid to write with its source text for judging; repeat for several")
    p.add_argument("--seed", type=int, default=7, help="seed of the sample")
    p.add_argument("--ccourt", type=Path, help="ccourt.jsonl of 01c_ccourt (Constitutional Court decisions), if collected")
    p.add_argument("--judgements", type=Path, help="json with the hand judgement of the sample (kept in the run)")
    p.set_defaults(func=cmd_bundle)
    p = sub.add_parser("obligations", help="per-actor obligation sheets (RE2)")
    common_opts(p)
    p.add_argument("--extract-rules", type=Path, required=True, help="extract_rules run (sanctions.jsonl)")
    p.add_argument("--law", action="append", help="law uid to build; repeat for several (default: every law)")
    p.add_argument("--export", choices=["md", "docx", "both", "none"], default="md", help="sheet files to write next to the JSON")
    p.add_argument("--actors", type=Path, help="actor table (default vocab/actors.tsv)")
    p.add_argument("--filings", type=Path, help="filing-noun table (default vocab/filings.tsv)")
    p.set_defaults(func=cmd_obligations)
    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
