# SPDX-License-Identifier: Apache-2.0
"""XK10: the TV findings of a hand-written fixture get theorems that Lean checks."""
import shutil
import subprocess
from pathlib import Path

import pytest

from lawlean.lean import checklean, transdefects as T

LEAN = Path(__file__).resolve().parents[2] / "lean"
VOC = [{"name": n, "arity": 1, "kind": "prim"} for n in ("갑", "을", "행위")]


def norm(i, kind="obligation", **kw):
    base = {"id": i, "src": "L999999.A1", "kind": kind, "vars": ["x"], "subject": "갑(x)", "cond": "⊤", "act": "행위(x)"}
    return {**base, **kw}


DOC = {"law": "L999999", "vocab": VOC, "sanctions": [], "deemings": [], "norms": [
    norm("A1.N1", cond="을(x) ∧ ¬ 을(x)"),                       # TV1
    norm("A1.N2", "prohibition", act="행위(x) ∧ ¬ 행위(x)"),      # TV2
    norm("A1.N3", exempt="⊤"),                                    # TV3
    norm("A1.N4", "obligation", alt="⊤")]}                        # TV2 (obligation)


def findings():
    _, fs = T.status_rows({"L999999": DOC})
    return [{"code": f["class"], "norm": f["norm"]} for f in fs if f["class"].startswith("TV")]


def test_one_theorem_per_vacuity_finding():
    fs = findings()
    assert sorted(f["code"] for f in fs) == ["TV1", "TV2", "TV2", "TV3"]
    text, thms, note = checklean.vacuity_certs(DOC, fs)
    assert not note and len(thms) == 4 and "theorem vac" in text and "violatedBy" in text


@pytest.mark.skipif(not shutil.which("lake") or not (LEAN / ".lake/build/lib/lean/Lawlean/Check.olean").exists(), reason="needs a built lean/")
def test_lean_checks_the_certificates(tmp_path):
    text, _, _ = checklean.vacuity_certs(DOC, findings())
    p = tmp_path / "Vac.lean"
    p.write_text(text, encoding="utf-8")
    r = subprocess.run(["lake", "env", "lean", str(p)], cwd=LEAN, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout[-1500:]
