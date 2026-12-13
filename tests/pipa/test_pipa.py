# SPDX-License-Identifier: Apache-2.0
"""Tests of the 개인정보 보호법 (L011357) formalization: pipa/src → scripts/pipa_build.py → lean/Lawlean/PIPA.

1. Every `Source` literal in lean/Lawlean/PIPA/Source.lean matches the pinned corpus (whitespace collapsed).
2. `pipa_build.py --check`: the IR validates, the generated files are up to date, and every unit of the Act and
   every addendum unit is accounted for (represented, not represented with a reason, deleted, or a container).
3. The coverage file has no unaccounted unit and every non-deleted article is full.
4. No `sorry` and no `axiom` in the PIPA Lean modules.
5. Every sanction is linked to the norms it enforces, except offences defined in the 벌칙 article itself.
6. `lake build Lawlean.PIPA` (skipped when lake is not installed or LAWLEAN_SKIP_LAKE is set).

Skips the corpus-dependent tests when the pinned legalize-kr corpus is not checked out.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PIPA_LEAN = ROOT / "lean" / "Lawlean" / "PIPA"
BUILD = ROOT / "pipa" / "build"
LAW = "L011357"
STATUTE = Path("kr") / "개인정보보호법" / "법률.md"
RE_SOURCE = re.compile(r'⟨\s*"(L\d{6}(?:\.[A-Z]\d+(?:_\d+)?)+)"\s*,\s*"((?:[^"\\]|\\.)*)"\s*⟩')
# offences defined in 제70조 itself (no separate norm in the Act), and 양벌 of 제70조
SELF_CONTAINED = {"A70.I1", "A70.I2", "A70.I2.main", "A74.P1"}


def corpus_root() -> Path | None:
    for p in ROOT.parents:
        c = p / "data" / "legalize-kr"
        if (c / STATUTE).is_file():
            return c
    return None


def unit_texts(path: Path) -> dict[str, str]:
    from lawlean.corpus import parse

    d = parse.parse_file(path)
    out: dict[str, str] = {}

    def seg(kind: str, n: dict) -> str:
        return f"{kind}{n['num']}" + (f"_{n['branch']}" if n["branch"] else "")

    def walk(node: dict, uid: str) -> None:
        out[uid] = node["text"]
        for c in node["children"]:
            walk(c, f"{uid}.{seg({'paragraph': 'P', 'item': 'I', 'subitem': 'S'}[c['kind']], c)}")

    for a in d["articles"]:
        walk(a, f"{LAW}.{seg('A', a)}")
    return out


def test_sources_match_corpus():
    root = corpus_root()
    if root is None:
        pytest.skip("pinned legalize-kr corpus not found")
    text = (PIPA_LEAN / "Source.lean").read_text(encoding="utf-8")
    sources = [(m.group(1), m.group(2).replace('\\"', '"').replace("\\\\", "\\")) for m in RE_SOURCE.finditer(text)]
    assert len(sources) > 900, "the Source pattern no longer matches Source.lean"
    units = unit_texts(root / STATUTE)
    bad = []
    for uid, lit in sources:
        got = units.get(uid)
        if got is None:
            bad.append(f"{uid} not in corpus")
        elif got != re.sub(r"\s+", " ", lit).strip():
            bad.append(f"{uid}\n  lean:   {lit}\n  corpus: {got}")
    assert not bad, "\n".join(bad[:20])
    missing = sorted({u for u, t in units.items() if t} - {u for u, _ in sources})
    assert not missing, f"units without a Source literal: {missing[:20]}"


def test_generator_check():
    if corpus_root() is None:
        pytest.skip("pinned legalize-kr corpus not found")
    env = dict(os.environ, PYTHONUTF8="1")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "pipa_build.py"), "--check"], cwd=ROOT, env=env,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr


def test_coverage_complete():
    cov = json.loads((BUILD / "coverage.json").read_text(encoding="utf-8"))
    s = cov["summary"]
    assert s.get("unaccounted", 0) == 0, cov["missing"][:20]
    assert s.get("addenda_unaccounted", 0) == 0, cov["addenda_missing"][:20]
    assert s["articles_full"] + s.get("articles_deleted", 0) == s["articles"]
    assert s["units"] == sum(s.get(k, 0) for k in ("represented", "not_represented", "deleted", "container"))


def test_no_sorry_or_axiom():
    bad = []
    for f in sorted(PIPA_LEAN.glob("*.lean")):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            code = re.sub(r"`[^`]*`", "", line.split("--")[0])
            if re.search(r"\bsorry\b|^\s*axiom\b|\badmit\b|native_decide", code):
                bad.append(f"{f.name}:{n}")
    assert not bad, bad


def test_sanctions_linked():
    ir = json.loads((BUILD / f"{LAW}.pipa.json").read_text(encoding="utf-8"))
    els = {e["name"]: e for e in ir["elements"]}
    sanctions = [e for e in ir["elements"] if e["kind"] == "sanction"]
    assert len(sanctions) >= 80
    unlinked = [e["name"] for e in sanctions if not e["violates"] and e["name"] not in SELF_CONTAINED]
    assert not unlinked, unlinked
    for e in sanctions:
        for v in e["violates"]:
            assert els.get(v, {}).get("kind") == "norm", f"{e['name']} links {v}, not a norm"


def test_lake_build():
    lake = shutil.which("lake")
    if lake is None or os.environ.get("LAWLEAN_SKIP_LAKE"):
        pytest.skip("lake not installed (or LAWLEAN_SKIP_LAKE set)")
    r = subprocess.run([lake, "build", "Lawlean.PIPA"], cwd=ROOT / "lean", capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    assert r.returncode == 0, (r.stdout + r.stderr)[-4000:]
