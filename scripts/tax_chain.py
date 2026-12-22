#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Tax computation chains (lane TX): how an amount of tax is computed across 법, 시행령 and 시행규칙.

  python scripts/tax_chain.py inventory [--no-companions] [--sample-n 20] [--seed N]
  python scripts/tax_chain.py chain [--status all|in_force|not_yet_effective]
  python scripts/tax_chain.py lean-spec [--check] [--out-file FILE]

inventory (TX0): counts the arithmetic phrase forms of vocab/tax_ops.tsv in the pilot law (소득세법) and its companions,
per form and per file, and writes a seeded sample of sentences for an independent judge.
chain (TX1, TX2): quantity nodes and operation, delegation, reference and overlay edges of the pilot chain, exact rate
tables (원 in integers, rates as fractions; image-only tables reported unparsed), and structural checks as review
candidates. Versions are never mixed: each item carries the status (in force / not yet effective) of its source file.

Inputs are the pinned corpus (read-only, never fetched). Standalone, the outputs go to a new run under
<workspace>/out/runs/ with a manifest listing every input with its sha256; with --dest (the platform adapter) they are written
there. Every item carries its lineage. Nothing here is tax advice. Screen: progress per phase (q stops); plain status lines
when stderr is not a terminal, with --plain or LAWLEAN_TUI=0.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.quality import runio                                       # noqa: E402
from lawlean.reader import common                                       # noqa: E402
from lawlean.tax import chain, inventory, ops, units                    # noqa: E402


def _inputs(files: list[tuple[str, str]], data: Path) -> list[dict]:
    out = []
    for law, kind in files:
        p = units.corpus_file(data, law, kind)
        if p.exists():
            out.append(common.file_input(p))
    out.append(common.file_input(ops.TABLE))
    return out


def _pin(data: Path) -> str:
    pins = runio.pins(data, ("legalize-kr",))
    return "legalize-kr@" + pins["legalize-kr"]["pin"][:8]


def cmd_inventory(a) -> int:
    data = a.data.resolve()
    files = inventory.PILOT + ([] if a.no_companions else inventory.COMPANIONS)
    params = {"companions": not a.no_companions, "sample_n": a.sample_n, "seed": a.seed, "rule_table": "vocab/tax_ops.tsv"}
    cfg = {"data": data, "companions": not a.no_companions, "sample_n": a.sample_n, "seed": a.seed}

    def body(path_of, progress):
        return inventory.run(cfg, path_of, params, progress)
    where, res = common.execute("tax_ops_inventory", "Tax operation-pattern inventory (TX0)", params, _inputs(files, data), a.plain, a.dest, body)
    print(where)
    print(json.dumps({k: v for k, v in res["counts"].items() if k != "pilot_by_form"}, ensure_ascii=False))
    return 0


def cmd_chain(a) -> int:
    data = a.data.resolve()
    params = {"status": a.status, "today": a.today or "2026-12-09", "overlay": str(a.overlay) if a.overlay else "data/collection/inforce-20261209", "rule_table": "vocab/tax_ops.tsv", "quantities": "lawlean/tax/pilot_quantities.tsv"}
    today = a.today or "2026-12-09"
    cfg = {"data": data, "status": a.status, "pin": _pin(data), "today": today,
           "overlay": a.overlay.resolve() if a.overlay else None}
    inputs = _inputs(chain.FILES, data) + [common.file_input(chain.QUANTITIES)]

    def body(path_of, progress):
        from lawlean.tax import run
        return run.run(cfg, path_of, params, progress)
    where, res = common.execute("tax_chain", "Tax computation chain, pilot 소득세법 (TX1, TX2)", params, inputs, a.plain, a.dest, body)
    print(where)
    print(json.dumps({k: res["counts"][k] for k in ("nodes", "edges_by_kind", "rate_tables", "checks_by_kind")}, ensure_ascii=False))
    return 0


def cmd_lean_spec(a) -> int:
    """TX3: write (or check) the generated Lean constants of the 제55조 rate table."""
    from lawlean.tax import leanspec
    text = leanspec.generate(a.data.resolve())
    out = a.out_file or leanspec.OUT
    if a.check:
        same = out.exists() and out.read_text(encoding="utf-8") == text
        print(f"{'identical' if same else 'DIFFERS'}: {out}")
        return 0 if same else 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {out} ({len(text.splitlines())} lines)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common_args(p):
        p.add_argument("--data", type=Path, default=runio.workspace() / "data",
                       help="pinned corpora directory (contains legalize-kr/); read-only")
        p.add_argument("--dest", type=Path, help="write the outputs here (platform adapter) instead of a new run")
        p.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")

    p = sub.add_parser("inventory", help="arithmetic phrase forms in the pilot law and companions (TX0)")
    common_args(p)
    p.add_argument("--no-companions", action="store_true", help="read only the pilot income tax law, not its companion laws")
    p.add_argument("--sample-n", type=int, default=20, help="sentences in the sample for the independent judge")
    p.add_argument("--seed", type=int, default=20261219, help="seed of the sample")
    p.set_defaults(fn=cmd_inventory)
    p = sub.add_parser("chain", help="quantity nodes, edges, rate tables and checks of the pilot chain (TX1, TX2)")
    common_args(p)
    p.add_argument("--status", choices=["all", "in_force", "not_yet_effective"], default="in_force",
                   help="text read: in_force (default; later versions are listed apart, never read), all (pinned files as they are), or only not_yet_effective")
    p.add_argument("--today", help="reference date YYYY-MM-DD for in-force status (default: the corpus pin date 2026-12-09)")
    p.add_argument("--overlay", type=Path, help="in-force overlay directory (default: <data>/collection/inforce-20261209); used where a pinned file takes effect later")
    p.set_defaults(fn=cmd_chain)
    p = sub.add_parser("lean-spec", help="Lean constants of the 소득세법 제55조 rate table, generated from the corpus text (TX3)")
    p.add_argument("--data", type=Path, default=runio.workspace() / "data", help="pinned corpora directory (contains legalize-kr/); read-only")
    p.add_argument("--check", action="store_true", help="compare the committed Lean file with the regenerated text; exit 1 if it differs")
    p.add_argument("--out-file", type=Path, help="Lean file to write (default lean/Lawlean/Tax/Generated/Article55.lean)")
    p.set_defaults(fn=cmd_lean_spec)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
