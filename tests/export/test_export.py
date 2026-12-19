# SPDX-License-Identifier: Apache-2.0
"""Exporter tests on a tiny hand-made input (no corpus needed)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from lawlean.export.build import export  # noqa: E402
from lawlean.export.leantree import split  # noqa: E402
from lawlean.export import textref  # noqa: E402
from lawlean.export.serial import ExportError, write_lines  # noqa: E402
from lawlean.export.sources import assign, open_run  # noqa: E402

COMMIT = "0" * 40
A, D = "L011357", "L011468"


def jsonl(path: Path, rows) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def unit(uid, parent, kind, text):
    return {"uid": uid, "parent": parent, "law_uid": uid.split(".")[0], "kind": kind, "label_ko": uid, "title": "",
            "text": text, "deleted": False, "tags": [], "path": {} if kind == "article" else None, "n_children": 0}


def law(uid, title, parent=None):
    return {"uid": uid, "law_id": uid[1:], "mst": 1, "title": title, "kind": "법률", "ministries": [], "status": "시행",
            "promulgated": "2020-01-01", "effective": "", "file": f"kr/{title}/법률.md", "parent_uid": parent}


TEXT = "처리자는 동의를 받아야 한다."


@pytest.fixture()
def data(tmp_path):
    src = tmp_path / "in"
    (src / "parsed").mkdir(parents=True)
    jsonl(src / "laws.jsonl", [law(A, "법"), law(D, "법 시행령", A)])
    jsonl(src / "units.jsonl", [unit(f"{A}.A10", A, "article", "삭제"), unit(f"{A}.A2", A, "article", TEXT),
                                unit(f"{D}.A1", D, "article", "법 제2조에 따른다.")])
    for uid in (A, D):
        arts = [{"kind": "article", "num": 2, "branch": 0, "text": TEXT, "children": []}] if uid == A else []
        (src / "parsed" / f"{uid}.json").write_text(json.dumps({"divisions": [], "articles": arts}), encoding="utf-8")
    jsonl(src / "edges.jsonl", [
        {"src": f"{D}.A1", "kind": "ref", "via": "ext", "surface": "법 제2조", "dst": f"{A}.A2"},
        {"src": f"{A}.A2", "kind": "ref", "via": "ext", "surface": "「구법」", "dst": None},
    ])
    jsonl(src / "terms.jsonl", [{"id": f"{A}#동의", "term": "동의", "law_uid": A, "defined_in": f"{A}.A2",
                                 "form": "main", "scope": "law"}])
    jsonl(src / "term_uses.jsonl", [{"src": f"{D}.A1", "term_id": f"{A}#동의"}])
    (src / "law_nodes.csv").write_text(f"id,label,parent\n{A},a,\n{D},b,{A}\n", encoding="utf-8")
    ok = {"key": f"{A}.A2", "law": A, "ok": True, "final": True, "model": "m",
          "answer": {"norms": [{"slot": "N2", "skip": "delegation"}]},
          "part": {"vocab": [{"name": "동의", "arity": 1, "kind": "prim", "src": f"{A}.A2"},
                             {"name": "안씀", "arity": 1, "kind": "prim"}],
                   "norms": [{"id": "A2.N1", "src": f"{A}.A2", "slot": "N1", "kind": "obligation", "vars": ["x"],
                              "subject": "동의(x)", "cond": "⊤", "act": "동의(x)", "axes": {"tgt": "동의"}}],
                   "sanctions": [], "deemings": []}}
    bad = dict(ok, ok=False, errors=["x"], part=None)
    jsonl(src / "answers.jsonl", [ok, bad])
    return src


def run(src, dest, selected=None, **kw):
    spec = f"{src}@20261212-000000-legacy-0001"
    kw.setdefault("publish", True)
    return export(dest, assign([open_run(spec, src.parent)]), selected, COMMIT, **kw)


def tree(dest):
    return {p.relative_to(dest).as_posix(): p.read_bytes() for p in dest.rglob("*") if p.is_file()}


def read(dest, rel):
    return (dest / rel).read_text(encoding="utf-8").splitlines()


def test_layout_order_and_determinism(data, tmp_path):
    dest = tmp_path / "out"
    run(data, dest)
    first = tree(dest)
    run(data, dest)
    assert tree(dest) == first
    assert not any(b"\r" in v for v in first.values())
    assert [json.loads(x)["uid"] for x in read(dest, f"laws/{A}/units.jsonl")] == [f"{A}.A2", f"{A}.A10"]
    assert "dst" not in json.loads(read(dest, f"laws/{A}/refs_out.jsonl")[0])
    assert read(dest, "index/edges_summary.tsv")[1:] == [f"{D}\t{A}\tref\t1"]
    assert read(dest, "index/terms.tsv")[1].endswith("\t1")
    meta = json.loads((dest / f"laws/{A}/meta.json").read_bytes())
    assert meta["effective"] is None and meta["source"]["file"] == "kr/법/법률.md"


def test_analysis_only_records(data, tmp_path):
    dest = tmp_path / "out"
    doc = run(data, dest)
    assert doc["schema"] == "lawlean.export/v2" and doc["corpus_pins"][0]["tag"].startswith("lawlean-pin-")
    units = [json.loads(x) for x in read(dest, f"laws/{A}/units.jsonl")]
    assert units[0] == {"uid": f"{A}.A2", "hash": textref.unit_hash("article", "", TEXT)}
    edge = json.loads(read(dest, f"laws/{D}/refs_out.jsonl")[0])
    assert edge["span"] == [0, 5] and "surface" not in edge
    outside = json.loads(read(dest, f"laws/{A}/refs_out.jsonl")[0])
    assert "law_name" not in outside and "span" not in outside
    assert read(dest, "index/terms.tsv")[0] == "term\tlaw_uid\tdefined_in\tform\tscope\tn_uses"
    assert read(dest, f"index/term_uses/{A}.tsv")[1] == f"동의\t{D}.A1"
    everything = b"".join(tree(dest).values()).decode("utf-8")
    assert TEXT not in everything and "refs_in" not in everything and not (dest / "source").exists()


def test_local_tree_carries_the_source_files(data, tmp_path):
    corpus = tmp_path / "corpus"
    (corpus / "kr" / "법").mkdir(parents=True)
    (corpus / "kr" / "법" / "법률.md").write_text("본문", encoding="utf-8")
    dest = tmp_path / "out"
    run(data, dest, publish=False, corpus=corpus)
    assert (dest / "source/legalize-kr/kr/법/법률.md").read_text(encoding="utf-8") == "본문"
    run(data, dest)  # publishing over it removes the text
    assert not (dest / "source").exists()
    (dest / ".git").mkdir()
    with pytest.raises(ExportError):
        run(data, dest, publish=False, corpus=corpus)


def test_spans_take_successive_occurrences():
    edges = [{"kind": "ref", "surface": "제1조"}, {"kind": "ref", "surface": "제1조"}, {"kind": "ref", "surface": "없음"}]
    assert textref.spans("제1조와 제1조", edges) == [[0, 3], [5, 8], None]


def test_sym_records_and_symbols(data, tmp_path):
    dest = tmp_path / "out"
    run(data, dest)
    rec = json.loads(read(dest, f"laws/{A}/sym.jsonl")[0])
    assert rec["ok"] and rec["norms"][0]["tgt"] == "동의" and "axes" not in rec["norms"][0]
    assert rec["skipped"] == [{"slot": "N2", "reason": "delegation"}]
    assert rec["slots"][0]["span"] == [0, len(TEXT)]
    assert [json.loads(x)["name"] for x in read(dest, f"laws/{A}/vocab.jsonl")] == ["동의"]
    assert read(dest, "index/symbols.tsv")[1].split("\t") == [A, "동의", "prim", "1", f"{A}.A2", "1"]
    assert read(dest, f"index/symbol_uses/{A}.tsv")[1].split("\t") == ["동의", f"{A}.A2", "A2.N1"]


def test_partial_export(data, tmp_path):
    dest = tmp_path / "out"
    run(data, dest, [A])
    assert [x.split("\t")[0] for x in read(dest, "index/laws.tsv")[1:]] == [A]
    run(data, dest, [D])
    assert [x.split("\t")[0] for x in read(dest, "index/laws.tsv")[1:]] == [A, D]
    with pytest.raises(ExportError):
        export(dest, assign([open_run(f"{data}@20261213-000000-legacy-0002", tmp_path)]), [A], COMMIT, publish=True)


def test_shards(tmp_path):
    names = write_lines(tmp_path, "i/t.tsv", ["aaaa", "bbbb", "cccc"], header="h", max_bytes=12)
    assert names == ["i/t.001.tsv", "i/t.002.tsv"]
    assert (tmp_path / names[0]).read_bytes() == b"h\naaaa\nbbbb\n"
    assert (tmp_path / names[1]).read_bytes() == b"h\ncccc\n"


def test_validates_against_schema(data, tmp_path):
    jsonschema = pytest.importorskip("jsonschema")
    assert jsonschema
    sys.path.insert(0, str(ROOT / "schemas"))
    import validate
    dest = tmp_path / "out"
    run(data, dest)
    assert validate.check_export(dest) == 0


def test_sym_document_and_lean(data, tmp_path):
    """A *.sym.json directory is a sym input; the group law gets the Lean files."""
    docs = tmp_path / "symdocs"
    docs.mkdir()
    (docs / f"{A}.sym.json").write_text(json.dumps({
        "law": A, "vocab": [{"name": "동의", "arity": 1, "kind": "prim", "src": f"{A}.A2"}],
        "norms": [{"id": "A2.N1", "src": f"{A}.A2", "slot": "N1", "kind": "obligation", "vars": ["x"],
                   "subject": "동의(x)", "cond": "⊤", "act": "동의(x)"}],
        "sanctions": [], "deemings": []}, ensure_ascii=False), encoding="utf-8")
    dest = tmp_path / "out"
    roles = assign([open_run(f"{data}@20261212-000000-legacy-0001", tmp_path), open_run(str(docs), tmp_path)])
    export(dest, roles, None, COMMIT, publish=True)
    first = tree(dest)
    export(dest, roles, None, COMMIT, publish=True)
    assert tree(dest) == first
    meta = json.loads((dest / f"laws/{A}/meta.json").read_bytes())
    assert meta["files"]["lean_pure"] == [f"laws/{A}/lean/pure.lean"] and meta["sym_group"] == A
    assert json.loads(read(dest, f"laws/{A}/sym.jsonl")[0])["model"] == "manual"
    assert read(dest, "index/laws.tsv")[1].split("\t")[-2:] == ["1", "1"]
    pytest.importorskip("jsonschema")
    sys.path.insert(0, str(ROOT / "schemas"))
    import validate
    assert validate.check_export(dest) == 0


def extras_inputs(src):
    """Clause and analysis outputs beside the pipeline files; the phrases in them must not reach the export."""
    (src / "legal").mkdir()
    (src / "analysis").mkdir()
    (src / "conflicts").mkdir()
    base = {"uid": f"{A}.A2", "c": 0, "start": 0, "end": len(TEXT), "text": TEXT, "kind": "main", "proviso": False,
            "modality": "obligation", "predicate": {"lemma": "받다", "start": 9, "end": 16},
            "candidates": [{"role": "subject", "particle": "는", "start": 0, "head_start": 0, "end": 4,
                            "text": "처리자"}]}
    jsonl(src / "clauses.jsonl", [base, dict(base, c=1, text="다른 본문")])
    jsonl(src / "legal" / "deeming.jsonl", [{"src": f"{A}.A2", "kind": "deeming", "sentence": "동의를 받아야"},
                                            {"src": f"{A}.A99", "kind": "deeming", "sentence": "없는 조문"}])
    jsonl(src / "implicit_terms.jsonl", [{"unit": f"{D}.A1", "term": "따른다",
                                          "candidates": [{"target": f"{A}.A2", "law": A, "law_title": "법",
                                                          "title": "동의", "kind": "defined", "conf": 0.6}]}])
    (src / "analysis" / "unsanctioned_duties.csv").write_text(f"article,law,title\n{A}.A2,법,동의\n",
                                                             encoding="utf-8")
    (src / "conflicts" / "conflicts.json").write_text(json.dumps({"items": [
        {"kind": "delegation_scope", "a": f"{A}.A2", "b": f"{D}.A1", "why": "설명", "bucket": "needs_interpretation",
         "rule_resolution": "superior", "resolution": "superior", "winner": f"{A}.A2",
         "llm_verdict": "not_reviewed"}]}, ensure_ascii=False), encoding="utf-8")


def test_clauses_notes_findings(data, tmp_path):
    pytest.importorskip("jsonschema")
    sys.path.insert(0, str(ROOT / "schemas"))
    from validate import check_export
    extras_inputs(data)
    out = tmp_path / "out"
    run(data, out)
    assert check_export(out) == 0
    clauses = [json.loads(x) for x in read(out, f"laws/{A}/clauses.jsonl")]
    assert clauses == [{"uid": f"{A}.A2", "n": 0, "span": [0, len(TEXT)], "kind": "main", "modality": "obligation",
                        "proviso": False, "predicate": [9, 16], "roles": [{"role": "subject", "span": [0, 4],
                                                                           "head": 0}]}]
    at = TEXT.index("동의를")
    assert [json.loads(x) for x in read(out, f"laws/{A}/notes.jsonl")] == [
        {"kind": "deeming", "unit": f"{A}.A2", "span": [at, at + 7]}]
    assert [json.loads(x)["kind"] for x in read(out, f"laws/{A}/findings.jsonl")] == ["conflict", "unsanctioned_duty"]
    assert json.loads(read(out, f"laws/{D}/findings.jsonl")[0])["kind"] == "conflict"
    note = json.loads(read(out, f"laws/{D}/notes.jsonl")[0])
    assert note["targets"] == [{"target": f"{A}.A2", "kind": "defined", "conf_pct": 60}]
    blob = b"".join(v for k, v in tree(out).items() if k.endswith(("clauses.jsonl", "notes.jsonl", "findings.jsonl")))
    for phrase in ("처리자", "받다", "동의", "따른다", "설명"):
        assert phrase.encode() not in blob


def test_sym_articles_that_differ_from_the_corpus_are_left_out(data, tmp_path):
    units = [json.loads(x) for x in (data / "units.jsonl").read_text(encoding="utf-8").splitlines()]
    other = tmp_path / "sym_units.jsonl"
    jsonl(other, [dict(u, text=u["text"] + " 바뀜") for u in units])
    meta = lambda d: json.loads((d / "laws" / A / "meta.json").read_text(encoding="utf-8"))  # noqa: E731
    run(data, tmp_path / "stale", sym_units=other)
    assert meta(tmp_path / "stale")["files"]["sym"] == [] and meta(tmp_path / "stale")["counts"]["sym_stale"] == 1
    run(data, tmp_path / "same", sym_units=data / "units.jsonl")
    assert meta(tmp_path / "same")["counts"]["sym_ok"] == 1


def test_lean_in_its_own_tree(data, tmp_path):
    jsonl(data / "answers.jsonl", [json.loads(line) for line in read(data, "answers.jsonl")])
    one, out, lean = tmp_path / "one", tmp_path / "data", tmp_path / "lean"
    run(data, one)
    run(data, out, lean_dest=lean)
    single, a, b = tree(one), tree(out), tree(lean)
    moved = {k for k in single if "/lean/" in k}
    assert moved and {k for k in b if k != "export.json"} == moved
    assert set(a) == set(single) - moved and all(b[k] == single[k] for k in moved)
    doc = json.loads(a["export.json"])
    assert doc["lean"] == {"url": "../lawlean-lean/"}
    ldoc = json.loads(b["export.json"])
    assert ldoc["schema"] == "lawlean.lean/v1" and ldoc["source_runs"] == doc["source_runs"]
    assert ldoc["counts"]["files"] == len(moved) and ldoc["counts"]["decls"] > 0
    sys.path.insert(0, str(ROOT / "schemas"))
    from validate import check_export
    assert check_export(out, lean) == 0
    with pytest.raises(ExportError, match="split differently"):
        run(data, out, [A])
    run(data, out, [A], lean_dest=lean)
    assert tree(out) == a and tree(lean) == b

    # splitting the single tree gives the same two trees without exporting again
    two, three = tmp_path / "split-data", tmp_path / "split-lean"
    stats = split(one, two, three)
    assert tree(two) == a and tree(three) == b and tree(one) == single
    assert stats["lean"]["files"] == len(b)
    with pytest.raises(ExportError, match="not empty"):
        split(one, two, three)


def test_compile_status_field():
    from lawlean.export.build import compile_status
    metas = {"L000001": {"sym_group": "L000001", "lean_check": {"status": "ok", "errors": 0}},
             "L000002": {"sym_group": "L000001", "lean_check": {"status": "timeout", "errors": 0}},
             "L000003": {"sym_group": None}}
    cs = compile_status(metas, "r1")
    assert cs["laws"]["L000001"]["elaborates"] is True and cs["laws"]["L000002"]["elaborates"] is None
    assert "L000003" not in cs["laws"] and cs["run_id"] == "r1"


def test_export_json_names_compile_status(data, tmp_path):
    """XW2: export.json gets the optional compile_status path exactly when compile_status.json is written."""
    plain = tmp_path / "plain"
    assert "compile_status" not in run(data, plain) and not (plain / "compile_status.json").exists()
    comp = tmp_path / "compile"
    comp.mkdir()
    (comp / "gen.json").write_text("{}", encoding="utf-8")
    (comp / "results.jsonl").write_text(json.dumps({"group": A, "status": "ok", "errors": []}) + "\n", encoding="utf-8")
    dest = tmp_path / "with"
    roles = assign([open_run(f"{data}@20261212-000000-legacy-0001", tmp_path), open_run(str(comp), tmp_path)])
    doc = export(dest, roles, None, COMMIT, publish=True)
    assert doc["compile_status"] == "compile_status.json" and (dest / "compile_status.json").is_file()
    assert json.loads((dest / "export.json").read_text(encoding="utf-8"))["compile_status"] == "compile_status.json"
    pytest.importorskip("jsonschema")
    sys.path.insert(0, str(ROOT / "schemas"))
    import validate
    assert validate.check_export(dest) == 0
