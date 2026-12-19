# SPDX-License-Identifier: Apache-2.0
"""XW3: 17_check --transdefects adds the translation-defect layer; without it the outputs are unchanged."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOC = [{"name": n, "arity": 1, "kind": "prim"} for n in ("갑", "을", "행위")]


def norm(i, kind="obligation", **kw):
    return {"id": i, "src": "L999999.A1", "kind": kind, "vars": ["x"], "subject": "갑(x)", "cond": "⊤", "act": "행위(x)", **kw}


DOC = {"law": "L999999", "vocab": VOC, "sanctions": [], "deemings": [], "norms": [
    norm("A1.N1", cond="을(x) ∧ ¬ 을(x)"),                 # TV1
    norm("A1.N2", "prohibition", act="¬ 행위(x)")]}         # TD6 (report only)


def run(dest: Path, doc: Path, *extra, cmd="lean"):
    env = dict(os.environ, PYTHONUTF8="1")
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "17_check.py"), cmd, "--run", str(doc), "--dest", str(dest),
                           *extra], capture_output=True, text=True, encoding="utf-8", env=env)


def tree(d: Path):
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


def stamp(raw: bytes) -> bytes:
    """summary.md carries a generation time; drop that line before comparing."""
    return b"\n".join(l for l in raw.split(b"\n") if not l.startswith(b"- generated "))


def test_layer_is_off_by_default_and_additive(tmp_path):
    doc = tmp_path / "L999999.sym.json"
    doc.write_text(json.dumps(DOC, ensure_ascii=False), encoding="utf-8")
    a, b = tmp_path / "a", tmp_path / "b"
    assert run(a, doc).returncode == 0
    r = run(b, doc, "--transdefects")
    assert r.returncode == 0, r.stderr
    ta, tb = tree(a), tree(b)
    extra = {k for k in tb if k not in ta}
    assert extra >= {"transdefects/findings.jsonl", "transdefects/status.jsonl", "lean/Vacuity/L999999.lean"}
    for k, v in ta.items():     # every plain output is the same bytes, the Lean manifest gains only the vacuity key
        if k != "lean/manifest.json":
            assert stamp(tb[k]) == stamp(v), k
    man_a, man_b = json.loads(ta["lean/manifest.json"]), json.loads(tb["lean/manifest.json"])
    assert man_b.pop("vacuity") and man_b == man_a
    classes = {json.loads(l)["class"] for l in tb["transdefects/findings.jsonl"].decode().splitlines()}
    assert {"TV1", "TD6"} <= classes


def test_gate_defaults_and_tdsix_refused(tmp_path):
    doc = tmp_path / "L999999.sym.json"
    doc.write_text(json.dumps(DOC, ensure_ascii=False), encoding="utf-8")
    assert run(tmp_path / "c", doc, "--transdefects").returncode == 0           # nothing gates by default
    r = run(tmp_path / "d", doc, "--transdefects", "--td-gate", "TD6")
    assert r.returncode == 2 and "report-only" in r.stderr
    assert run(tmp_path / "e", doc, "--transdefects", "--td-gate", "TV1", cmd="check").returncode == 1   # an explicit gate fails
