"""17_check / lawlean.defects regression tests. Run: python -m pytest tests
결함 검사 회귀 테스트 (tests/check_doc.json = 결함마다 한 예씩 넣은 가상 법령)."""
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean import checklean, closure, defects, propfm  # noqa: E402

DOC = json.loads((ROOT / "tests" / "check_doc.json").read_text(encoding="utf-8"))


def findings(doc=DOC):
    S = defects.sym_facts(doc)
    F = defects.law_facts(doc["law"], [doc["law"]], None, S, "2026-12-10")
    return F, defects.check_facts(F)


def codes(fs):
    return {(f["code"], f["at"]) for f in fs}


def test_sym_defects():
    _, fs = findings()
    got = codes(fs)
    L = "L999999."
    for want in [("N3", L + "A20.P1"), ("N12", L + "A20.P2"), ("N11", L + "A20.P2"), ("N2", L + "A21.P1"),
                 ("N4", L + "A4.N1"), ("N7", L + "A5.N1"), ("N8", L + "A6.N1"), ("N9", L + "A7.N1"),
                 ("N10", L + "A7.N2"), ("N6", L + "A9.N1"), ("N1", L + "A6.N1")]:
        assert want in got, want
    # 동의 / ¬동의: the permission and the prohibition never apply together → no N5
    assert not any(c == "N5" for c, _ in got)
    # sanctioned duties are not N1
    assert ("N1", L + "A4.N1") not in got and ("N1", L + "A5.N1") not in got


def test_circular_definition():
    doc = dict(DOC, vocab=DOC["vocab"] + [
        {"name": "갑", "arity": 1, "kind": "def", "params": ["x"], "def": "을(x)"},
        {"name": "을", "arity": 1, "kind": "def", "params": ["x"], "def": "갑(x) ∨ 사업자(x)"}])
    _, fs = findings(doc)
    assert {("T3", "갑"), ("T3", "을")} <= codes(fs)


def test_skeleton_soundness():
    A = propfm.Atoms()
    f = propfm.skel(propfm.parse("P(x) ∧ ¬ P(x)"), A)
    assert not propfm.sat(f)
    g = propfm.skel(propfm.parse("P(x) ∧ ¬ P(y)"), propfm.Atoms())
    assert propfm.sat(g)
    h = propfm.skel(propfm.parse("∃ e. Q(e) ∧ ¬ Q(e)"), propfm.Atoms())
    assert h == propfm.FF
    # alpha-equivalent quantified parts share a variable
    k = propfm.skel(propfm.parse("(∃ e. Q(e)) ∧ ¬ (∃ f. Q(f))"), propfm.Atoms())
    assert not propfm.sat(k)


def test_lean_catalogue_matches():
    lean = (ROOT / "lean" / "Lawlean" / "Check.lean").read_text(encoding="utf-8")
    import re
    rows = re.findall(r'⟨"(\w+)", \.(\w+), "([^"]+)", "([^"]+)", (\d)⟩', lean)
    assert [r[0] for r in rows] == list(defects.CATALOGUE)
    for code, layer, en, ko, sev in rows:
        c = defects.CATALOGUE[code]
        assert (c[0], c[1], c[3], c[4]) == (layer, int(sev), en, ko), code


def test_closure():
    g = closure.Graph()
    g.add("a", "refs", "b")
    g.add("b", "isa", "c")
    g.add("d", "refs", "a")
    got = [n for n, _, _ in closure.bfs(g, ["a"], depth=5)]
    assert got == ["a", "b", "d", "c"]      # same order as Lawlean.Check.closure's example


def test_lean_roundtrip(tmp_path):
    """Lean agrees with Python on the synthetic law and proves the N3/N6/N7 certificates (skipped without lake)."""
    if not shutil.which("lake"):
        import pytest
        pytest.skip("lake not on PATH")
    F, fs = findings()
    exp = Counter(f["code"] for f in fs if f["code"] in defects.LEAN_CODES)
    exp = Counter({c: exp[c] for c in defects.LEAN_CODES if exp[c]})
    p = tmp_path / "Facts.lean"
    p.write_text(checklean.facts_module(F, exp, "LawleanFacts.Test"), encoding="utf-8")
    text, thms, note = checklean.cert_module(DOC, fs, None)
    assert text and {t["code"] for t in thms} == {"N3", "N6", "N7"}, note
    q = tmp_path / "Certs.lean"
    q.write_text(text, encoding="utf-8")
    subprocess.run(["lake", "build", "Lawlean.Check"], cwd=ROOT / "lean", check=True, capture_output=True)
    for f in (p, q):
        r = subprocess.run(["lake", "env", "lean", str(f)], cwd=ROOT / "lean", capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
