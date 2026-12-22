# SPDX-License-Identifier: Apache-2.0
"""lean to-korean --lexicon, and --reading-ko on a full export (every exported norm with Lean gets reading_ko)."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

pytest.importorskip("kiwipiepy")

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "lean" / "Lawlean" / "Examples"


def _export_helpers():
    spec = importlib.util.spec_from_file_location("_export_helpers", ROOT / "tests" / "export" / "test_export.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_lexicon_replaces_names(tmp_path, monkeypatch):
    from lawlean.leangen.korean import cli
    monkeypatch.delenv("LAWLEAN_UNITS", raising=False)
    lean = EXAMPLES / "PIPA_A15.lean"

    def norm_reading(out, *extra):
        assert cli.main(["--lean", str(lean), "--format", "jsonl", "--out", str(out), *extra]) == 0
        rows = [json.loads(l) for l in (out / "reading.jsonl").read_text(encoding="utf-8").splitlines()]
        return " | ".join(r["reading_ko"] for r in rows)

    plain = norm_reading(tmp_path / "a")
    names = set(re.findall(r"«([^»]+)»", lean.read_text(encoding="utf-8")))
    assert "Q}" not in plain
    lex = tmp_path / "lex.json"
    lex.write_text(json.dumps({n: n + "Q}" for n in names}, ensure_ascii=False), encoding="utf-8")
    said = norm_reading(tmp_path / "b", "--lexicon", str(lex))
    assert "Q}" in said and said != plain
    manifest = json.loads((tmp_path / "b" / "manifest.json").read_text(encoding="utf-8"))
    assert str(lex) in json.dumps(manifest, ensure_ascii=False).replace("\\\\", "\\")
    bad = tmp_path / "bad.json"
    bad.write_text("[1]", encoding="utf-8")
    assert cli.main(["--lean", str(lean), "--lexicon", str(bad), "--out", str(tmp_path / "c")]) == 2


def test_full_export_fills_reading_ko_on_every_norm_with_lean(tmp_path):
    H = _export_helpers()
    A = H.A
    src = tmp_path / "in"
    (src / "parsed").mkdir(parents=True)
    H.jsonl(src / "laws.jsonl", [H.law(A, "법")])
    H.jsonl(src / "units.jsonl", [H.unit(f"{A}.A2", A, "article", H.TEXT)])
    (src / "parsed" / f"{A}.json").write_text(json.dumps({"divisions": [], "articles": [
        {"kind": "article", "num": 2, "branch": 0, "text": H.TEXT, "children": []}]}), encoding="utf-8")
    H.jsonl(src / "edges.jsonl", [])
    H.jsonl(src / "terms.jsonl", [])
    H.jsonl(src / "term_uses.jsonl", [])
    (src / "law_nodes.csv").write_text(f"id,label,parent\n{A},a,\n", encoding="utf-8")
    docs = tmp_path / "symdocs"
    docs.mkdir()
    (docs / f"{A}.sym.json").write_text(json.dumps({
        "law": A, "vocab": [{"name": "동의", "arity": 1, "kind": "prim", "src": f"{A}.A2"}],
        "norms": [{"id": "A2.N1", "src": f"{A}.A2", "slot": "N1", "kind": "obligation", "vars": ["x"],
                   "subject": "동의(x)", "cond": "⊤", "act": "동의(x)"}],
        "sanctions": [], "deemings": []}, ensure_ascii=False), encoding="utf-8")
    dest = tmp_path / "out"
    roles = H.assign([H.open_run(f"{src}@20261212-000000-legacy-0001", tmp_path), H.open_run(str(docs), tmp_path)])
    H.export(dest, roles, None, H.COMMIT, publish=True, reading_ko=True)
    recs = [json.loads(l) for l in (dest / f"laws/{A}/sym.jsonl").read_text(encoding="utf-8").splitlines()]
    norms = [n for r in recs for n in r["norms"]]
    assert norms and all(isinstance(n.get("reading_ko"), str) and n["reading_ko"] for n in norms)
    assert (dest / f"laws/{A}/lean").is_dir()
