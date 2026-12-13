# SPDX-License-Identifier: Apache-2.0
"""17_check / lawlean.lean.defects regression tests. Run: python -m pytest tests
결함 검사 회귀 테스트 (tests/check_doc.json = 결함마다 한 예씩 넣은 가상 법령)."""
import importlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from lawlean.lean import checklean, defects, propfm  # noqa: E402
from lawlean.graph import closure  # noqa: E402
from lawlean.lean.symir import to_lean  # noqa: E402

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


def test_group_norm_names_carry_law_uid():
    """An Act and its subordinate rule may both have an "A3.N1": the rule's Lean name carries its law UID."""
    norm = {"id": "A3.N1", "slot": "N1", "kind": "obligation", "vars": ["x"], "subject": "갑(x)", "cond": "⊤",
            "act": "을(x)"}
    doc = {"law": "L999999", "vocab": [{"name": "갑", "arity": 1, "kind": "prim"}, {"name": "을", "arity": 1, "kind": "prim"}],
           "norms": [dict(norm, src="L999999.A3"), dict(norm, src="L999998.A3")], "deemings": [],
           "sanctions": [{"id": "A9.P1", "src": "L999998.A9", "sort": "과태료", "imposer": "장", "mandatory": True,
                          "subject": "갑(x)", "trigger": "@breach[A3.N1](x) ∨ @breach[L999999.A3.N1](x)", "cap": []}]}
    text, _ = to_lean(doc)
    assert "def A3.N1 : NormB" in text and "def L999998.A3.N1 : NormB" in text
    assert "def L999998.A9.P1 : SanctionB" in text
    # the rule's own norm first; the explicit ref to the Act's norm is written in full (it would be shadowed)
    assert "violatedBy L999998.A3.N1 w" in text and "violatedBy L999999.A3.N1 w" in text


def test_cert_outcome_and_default_today():
    check = importlib.import_module("17_check")
    thms = [{"name": "cert0_N6"}, {"name": "cert1_N7"}]
    lines = ["def x := 1", "  @[simp] theorem cert0_N6 : True := by", "  grind", "/-- doc -/", "@[simp]",
             "lemma cert1_N7 : True := by", "  trivial"]

    def err(line):
        return json.dumps({"severity": "error", "pos": {"line": line, "column": 0}, "data": "grind failed"})

    def bad(code, outp):
        return set(check.cert_outcome(code, outp, lines, thms))
    assert bad(0, "") == set()
    assert bad(1, err(3)) == {"cert0_N6"}
    assert bad(1, err(4)) == {"cert1_N7"}                       # doc comment line of the next declaration
    assert bad(1, err(7)) == {"cert1_N7"}
    assert bad(1, err(1)) == {"cert0_N6", "cert1_N7"}           # sym definitions
    assert bad(1, "error: no such file") == bad(-1, "timeout after 1s") == {"cert0_N6", "cert1_N7"}
    assert check.lock()["pinned_at"] == "2026-12-09"


def test_generated_lean_has_header():
    doc = json.loads((ROOT / "sym" / "examples" / "L011357.sym.json").read_text(encoding="utf-8"))
    head = to_lean(doc)[0].splitlines()[:3]
    assert head[0].startswith("-- law: ") and "법령ID: 011357" in head[0] and "MST: " in head[0]
    assert head[1].startswith("-- corpus: legalize-kr @ 430ea6e8")
    assert head[2] == "import Lawlean.Sym"


def test_middle_dots_in_names():
    """시ㆍ도지사 (U+318D, the statutes' dot) is one name; a use spelled with U+00B7 finds the same declaration."""
    from lawlean.lean.symir import tokenize
    assert tokenize("시ㆍ도지사(x)")[0] == "시ㆍ도지사"
    assert tokenize("시‧도(x) ∧ 시•도(x)")[0] == "시‧도"
    doc = {"law": "L000001", "vocab": [{"name": "시ㆍ도지사", "arity": 1, "kind": "prim"}], "sanctions": [],
           "deemings": [], "norms": [{"id": "A1.N1", "src": "L000001.A1", "kind": "obligation", "vars": ["x"],
                                      "subject": "시ㆍ도지사(x)", "cond": "시·도지사(x)", "act": "시ㆍ도지사(x)"}]}
    text, stats = to_lean(doc, autofix=True)
    assert text.count("«시ㆍ도지사» w x") == 3 and "«시·도지사»" not in text
    assert "auto_declared" not in stats["autofix"]


# ---- wave 9 (SP1, SP2, SP3, SP5, SP7) -------------------------------------------------------------------------

def _finding(code, at, info="", law="L999999"):
    return {"code": code, "law": law, "at": at, "info": info}


def test_finding_ids_are_stable():
    """SP5: the id depends on (code, uids, normalized key) only: not on order, whitespace or the run."""
    a = [_finding("R1", "L000001.A3.P1", "L000002.A9"), _finding("N4", "L000001.A4.N1", "L000001.A5.N2"),
         _finding("T5", "근로자", law="L000001")]
    b = [dict(a[2]), dict(a[0], info="  L000002.A9 "), dict(a[1])]
    ids_a = {f["code"]: f["id"] for f in defects.stamp_ids(a)}
    ids_b = {f["code"]: f["id"] for f in defects.stamp_ids(b)}
    assert ids_a == ids_b and all(i.startswith("F-") and len(i) == 14 for i in ids_a.values())
    assert len(set(ids_a.values())) == 3
    # the same symbol name in two law groups is two findings; the same key twice gets two ids
    t = defects.stamp_ids([_finding("T5", "갑", law="L000001"), _finding("T5", "갑", law="L000002"),
                           _finding("R1", "L000001.A1", "L000002.A9"), _finding("R1", "L000001.A1", "L000002.A9")])
    assert len({f["id"] for f in t}) == 4
    # a finding keeps its id when unrelated findings are added or dropped
    again = defects.stamp_ids([_finding("R1", "L000001.A1", "L000002.A9")])
    assert again[0]["id"] == t[2]["id"]


def test_finding_ids_same_on_two_runs():
    """SP5: two runs of the checks on the same synthetic law give the same ids."""
    ids = []
    for _ in range(2):
        _, fs = findings()
        ids.append(sorted(f["id"] for f in defects.stamp_ids(fs)))
    assert ids[0] == ids[1] and len(ids[0]) == len(set(ids[0])) > 5


def test_x3_kind_split():
    """SP1: a struck provision that the legislature deleted or rewrote is obsolete; one still in the text is active."""
    deleted = {"L000001.A5": True, "L000001.A6": False}
    assert defects.x3_kind({"legislative_action": "삭제"}, deleted, "L000001.A6")[0] == "obsolete"
    assert defects.x3_kind({"legislative_action": "개정"}, deleted, "L000001.A6")[0] == "obsolete"
    assert defects.x3_kind({"legislative_action": None}, deleted, "L000001.A5.P1")[0] == "obsolete"
    assert defects.x3_kind({"legislative_action": None}, deleted, "L000001.A6.P1")[0] == "active"
    assert defects.severity({"code": "X3", "kind": "obsolete"}) == 1
    assert defects.severity({"code": "X3", "kind": "active"}) == 3
    assert defects.severity({"code": "N4"}) == 3


def _norm(nid, kind, tgt, obj, subj="갑", act="신고"):
    return {"id": nid, "src": nid, "kind": kind, "subjHeads": [subj], "actHeads": [act], "overrides": [],
            "tgt": defects.role_slot(tgt), "obj": defects.role_slot(obj)}


def test_n4_n5_roles():
    """SP2: heads meet but the slots differ: no candidate; equal or one unknown: candidate."""
    ob = _norm("L1.A1.N1", "obligation", "변경 신고", "등록사항")
    same = _norm("L1.A2.N1", "prohibition", "변경신고", "「등록사항」")
    other = _norm("L1.A3.N1", "prohibition", "허가 신고", "등록사항")
    unknown = _norm("L1.A4.N1", "prohibition", "", "미상")
    assert defects.heads_meet(ob, other) and not defects.pair_ok(ob, other)
    assert defects.pair_ok(ob, other, roles=False)
    assert defects.pair_ok(ob, same) and defects.pair_ok(ob, unknown)
    assert defects.role_slot("-") == defects.role_slot(None) == ""


def test_n4_n5_roles_in_checks():
    doc = json.loads(json.dumps(DOC))
    base = Counter(f["code"] for f in findings(doc)[1])["N4"]
    assert base >= 1
    for n in doc["norms"]:
        n["tgt"], n["obj"] = "", ""
    assert Counter(f["code"] for f in findings(doc)[1])["N4"] == base          # unknown slots change nothing
    ob = next(n for n in doc["norms"] if n["id"] == "A4.N1")
    ob["tgt"] = "갑 신고"
    pro = next(n for n in doc["norms"] if n["id"] == "A3.N2")
    pro["tgt"] = "을 허가"
    F, fs = findings(doc)
    assert Counter(f["code"] for f in fs)["N4"] == base - 1
    assert any(r["code"] == "N4" for r in defects.role_removed_pairs(F))


def test_skipped_by_width():
    """SP3: a skeleton wider than the limit is passed unexamined and reported."""
    wide = ("and",) + tuple(("atom", i) for i in range(propfm.MAX_WIDTH + 1))
    wide = ("and", wide[1], ("and", wide[2], ("and", ("atom", propfm.MAX_WIDTH), ("atom", 0))))
    assert propfm.width(wide) > propfm.MAX_WIDTH
    norm = dict(_norm("L1.A1.N1", "obligation", "", ""), skelApplies=wide, skelExemptAll=propfm.TT, skelAct=propfm.TT)
    rows = defects.skipped_by_width({"law": "L1", "norms": [norm], "pairs": []})
    assert [(r["norm"], r["checks"]) for r in rows] == [("L1.A1.N1", ["N6"])]
    ok = dict(norm, skelApplies=propfm.TT)
    assert defects.skipped_by_width({"law": "L1", "norms": [ok], "pairs": []}) == []


def test_label_uses_law_of():
    check = importlib.import_module("17_check")

    class G:
        laws = {"L000001": {"title": "갑법"}}
    assert check.finding_label(G, _finding("T5", "근로자", law="L000001")) == "갑법"
    assert check.finding_label(G, _finding("R1", "L000001.A3", law="L000002")) == "갑법"
    assert check.finding_label(None, _finding("R1", "L000001.A3")) == ""
