#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validation suite of the Lean formalisation: lean/Lawlean/Validation/{MustPass,MustFail}/*.lean.

A MustPass file must compile. A MustFail file states a false claim with a proof between `-- PROOF` and `-- QED`:
it must NOT compile, and it must compile with that proof replaced by `sorry` (so it fails because the claim
cannot be proved, not because of a typo, a renamed symbol or a missing import). Committed files hold no `sorry`
and no `axiom`. These modules are not imported by Lawlean.lean, so `lake build` does not see them.

  python scripts/dev/validate_lean.py [--timeout 600]

Exit 0 when every file behaves as expected, 1 otherwise, 2 when Lean cannot run.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LEAN = Path(__file__).resolve().parents[2] / "lean"
SUITE = LEAN / "Lawlean" / "Validation"
RE_PROOF = re.compile(r"^[ \t]*-- PROOF\b.*?^[ \t]*-- QED[^\n]*$", re.M | re.S)
RE_FORBIDDEN = re.compile(r"^\s*axiom\b|\bsorry\b|\badmit\b", re.M)


def lean(path: Path, timeout: int) -> tuple[int, str]:
    r = subprocess.run(["lake", "env", "lean", str(path)], cwd=LEAN, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def code_of(text: str) -> str:
    """text without comments (for the sorry/axiom scan)."""
    return re.sub(r"/-.*?-/|--[^\n]*", "", text, flags=re.S)


def check(path: Path, must_fail: bool, timeout: int) -> str | None:
    """None when the file behaves as expected, else what went wrong."""
    text = path.read_text(encoding="utf-8")
    if RE_FORBIDDEN.search(code_of(text)):
        return "contains sorry / admit / axiom"
    code, out = lean(path, timeout)
    if not must_fail:
        return None if code == 0 else "does not compile: " + out.strip()[:600]
    if code == 0:
        return "compiles, but the claim is meant to be unprovable"
    stated, n = RE_PROOF.subn("  sorry", text)
    if not n:
        return "no -- PROOF … -- QED block"
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / path.name
        p.write_text(stated, encoding="utf-8")
        code, out = lean(p, timeout)
    return None if code == 0 else "the statement itself does not elaborate: " + out.strip()[:600]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--timeout", type=int, default=600, help="seconds per Lean call")
    a = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    if not shutil.which("lake"):
        print("lake not on PATH")
        return 2
    files = {kind: sorted((SUITE / kind).glob("*.lean")) for kind in ("MustPass", "MustFail")}
    if not all(files.values()):
        print(f"validation suite incomplete under {SUITE}")
        return 1
    imports = sorted({m for fs in files.values() for f in fs
                      for m in re.findall(r"^import (Lawlean\S*)", f.read_text(encoding="utf-8"), re.M)})
    if subprocess.run(["lake", "build", *imports], cwd=LEAN).returncode:
        return 2
    bad = 0
    for kind, label in (("MustPass", "pass"), ("MustFail", "fail")):
        ok = 0
        for f in files[kind]:
            problem = check(f, kind == "MustFail", a.timeout)
            if problem:
                print(f"BAD  {kind}/{f.name}: {problem}")
                bad += 1
            else:
                ok += 1
        print(f"{label} {ok}/{len(files[kind])}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
