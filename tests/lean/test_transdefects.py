# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest

from lawlean.lean import transdefects as T

ROOT = Path(__file__).resolve().parents[2]
VOC = [{"name": n, "arity": a, "kind": "prim"} for n, a in
       (("갑", 1), ("을", 1), ("병", 1), ("관계", 2), ("행위", 1), ("무게", 2))]


def norm(i="A1.N1", kind="prohibition", subject="갑(x)", cond="⊤", act="행위(x)", **kw):
    return {"id": i, "src": "L999999.A1", "kind": kind, "vars": ["x", "y"], "subject": subject, "cond": cond, "act": act, **kw}


def classes(n):
    return sorted({f["class"] for f in T.norm_findings(n)})


# one defective norm per class (hand-written fixtures; the Lean side is lean/Lawlean/Validation/MustFail/TD*.lean)
FIXTURES = {
    "TD1": norm(cond="관계(x, x)"),
    "TD2": norm(cond="∃ x. 을(x)"),
    "TD3": norm(cond="∃ z. 을(y)"),
    "TD4": norm(act="⊤"),
    "TD5": norm(cond="을(y)", exempt="을(y)"),
    "TD6": norm(act="¬ 행위(x)"),
    "TV1": norm(cond="을(y) ∧ ¬ 을(y)"),
    "TV2": norm(act="행위(x) ∧ ¬ 행위(x)"),
    "TV3": norm(exempt="⊤"),
}


@pytest.mark.parametrize("cls", sorted(FIXTURES))
def test_each_class_is_found_in_its_fixture(cls):
    assert cls in classes(FIXTURES[cls])


def test_clean_norm_has_no_finding():
    assert classes(norm(cond="을(y)", act="∃ e. 행위(e) ∧ 행위자(e, x)")) == []


def test_td5_subset_not_only_equal():
    n = norm(cond="을(y) ∧ 병(y)", exempt="을(y)")
    assert "TD5" in classes(n)
    assert "TD5" not in classes(norm(cond="을(y)", exempt="병(y)"))


def test_polarity_only_under_a_duty():
    assert "TD6" in classes(norm(kind="obligation", act="¬ 행위(x)"))
    assert "TD6" not in classes(norm(kind="permission", act="¬ 행위(x)"))
    assert "TD6" in classes(norm(act="∃ e. ¬ 행위(e)"))


def test_vacuity_obligation_never_violable():
    n = norm(kind="obligation", act="행위(x)", alt="⊤")
    assert "TV2" in classes(n)


def test_polarity_never_gates():
    assert not T.POLARITY_GATES
    with pytest.raises(ValueError):
        T.status_rows({}, frozenset({"TD6"}))
    docs = {"L999999": {"law": "L999999", "vocab": VOC, "norms": [FIXTURES["TD6"]]}}
    rows, _ = T.status_rows(docs, frozenset(T.CLASSES) - T.REPORT_ONLY)
    assert rows[0]["gate"] == "pass" and rows[0]["classes"] == {"TD6": 1}


def test_status_table_routes_gate_and_autofix():
    docs = {"L999999": {"law": "L999999", "vocab": VOC,
                        "norms": [FIXTURES["TD3"], {**FIXTURES["TD4"], "id": "A1.N2"}, norm("A1.N9", cond="미선언(y)")]}}
    rows, findings = T.status_rows(docs, frozenset({"TD4"}))
    by = {r["norm"]: r for r in rows}
    assert by["L999999.A1.N1"]["rule_repairable"] == ["TD3"] and by["L999999.A1.N1"]["gate"] == "pass"
    assert by["L999999.A1.N1"]["gated_by"] == []
    assert by["L999999.A1.N2"]["gate"] == "fail" and by["L999999.A1.N2"]["rerun"] == ["TD4"]
    assert by["L999999.A1.N9"]["autofix"].get("auto_declared", 0) >= 1      # undeclared predicate: counted per norm
    lists = T.rerun_lists(rows)
    assert "L999999.A1.N1" in lists["rule_repairable"] and lists["rerun"]


def test_sample_is_deterministic_and_capped():
    fs = [{"class": "TD1", "norm": f"n{i}", "detail": "d"} for i in range(120)] + [{"class": "TD2", "norm": "z", "detail": "d"}]
    a, b = T.pick(fs, 50, 0), T.pick(fs, 50, 0)
    assert a == b and len(a["TD1"]) == 50 and len(a["TD2"]) == 1
    assert T.pick(fs, 50, 1)["TD1"] != a["TD1"]


def test_cli_check_and_sample(tmp_path, capsys):
    doc = {"law": "L999999", "vocab": VOC, "norms": list(FIXTURES.values()), "sanctions": [], "deemings": []}
    src = tmp_path / "doc.sym.json"
    src.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    dest = tmp_path / "run"
    assert T.main(["check", "--run", str(src), "--dest", str(dest)]) == 0
    assert (dest / "status.jsonl").is_file() and (dest / "manifest.json").is_file()
    assert T.main(["sample", "--dest", str(dest), "--n", "2"]) == 0
    assert len(list((dest / "sample").glob("*.jsonl"))) == len(FIXTURES)
    assert T.main(["check", "--run", str(src), "--dest", str(dest), "--gate", "TD6"]) == 2
    assert T.main(["check", "--run", str(src), "--dest", str(dest), "--gate", "TD4"]) == 1


def test_worked_example_runs():
    d = json.loads((ROOT / "sym/examples/L011357.sym.json").read_text(encoding="utf-8"))
    rows, _ = T.status_rows({d["law"]: d})
    assert len(rows) == len(d["norms"])
