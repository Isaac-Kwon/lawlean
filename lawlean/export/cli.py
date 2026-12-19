# SPDX-License-Identifier: Apache-2.0
"""Command line of the exporter.

    python -m lawlean.export --run <run dir | run_id> [--run …] --to <lawlean-data> [--law L011357 …] [--lean-to <lawlean-lean>]

`--run` takes lawlean.run/v1 runs or a plain pipeline output directory (01_enumerate + 02_build_graph files,
optionally a sym directory: a 13_sym_run with answers.jsonl, or one holding *.sym.json documents). Without --law every law is exported. With --law on a
tree that already exists, only those law directories are rewritten (same enumerate and graph runs required);
on an empty tree the data set consists of just those laws."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from lawlean.export.build import export
from lawlean.export.serial import ExportError
from lawlean.export.sources import ROOT, assign, open_run


def code_commit() -> tuple[str, bool]:
    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout

    try:
        return git("rev-parse", "HEAD").strip(), bool(git("status", "--porcelain", "--", "lawlean").strip())
    except (OSError, subprocess.CalledProcessError) as e:
        raise ExportError(f"cannot read the exporter commit: {e}") from e


def parser(prog: str = "lawlean-cli export") -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog=prog, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="append", required=True, help="input run (repeatable; later ones win)")
    ap.add_argument("--to", required=True, type=Path, help="export tree (lawlean-data checkout)")
    ap.add_argument("--lean-to", type=Path, help="write the Lean files to their own tree (lawlean-lean checkout)")
    ap.add_argument("--law", action="append", default=[], help="law uid (repeatable, or comma separated)")
    ap.add_argument("--out-root", type=Path, default=ROOT.parent / "out", help="where run_ids are looked up")
    ap.add_argument("--sym-units", type=Path,
                    help="units.jsonl the sym run was made from; articles whose text hash differs are left out")
    ap.add_argument("--reading-ko", action="store_true",
                    help="add the optional string reading_ko (a Korean reading of the Lean) to every norm record")
    return ap


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = parser().parse_args(argv)
    try:
        roles = assign([open_run(spec, a.out_root) for spec in a.run])
        commit, dirty = code_commit()
        if dirty:
            print("warning: uncommitted changes under lawlean/; export.json records the HEAD commit",
                  file=sys.stderr)
        selected = [u for item in a.law for u in item.split(",") if u]
        doc = export(a.to, roles, selected or None, commit, log=lambda m: print(m, file=sys.stderr, flush=True),
                     publish=True, sym_units=a.sym_units, lean_dest=a.lean_to,
                     reading_ko=a.reading_ko)
    except ExportError as e:
        print(f"export failed: {e}", file=sys.stderr)
        return 1
    print(f"exported {doc['counts']['laws']} laws, {doc['counts']['units']} units to {a.to}")
    return 0
