# SPDX-License-Identifier: Apache-2.0
"""Tests of the multi-code build (F6.3, F6.4) on a small fixture: a unit listing of 헌법 제1-6조 and a format-test stub IR
for 제1-3조 (not an interpretation). No model is called; the Lean build runs only with LAWLEAN_RUN_LAKE=1."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from lawlean.codes.build import build, emit, irparse, model, unitlist  # noqa: E402

FIX = Path(__file__).parent / "fixtures"
LEAN = ROOT / "lean" / "Lawlean"
PIN = "430ea6e88c58155121b8e0ea48b900a0a425aac3"


@pytest.fixture()
def units():
    return unitlist.load_dir(FIX)


def run_build(units, tmp_path, ir_text=None, write=False, **kw):
    f = tmp_path / "constitution-901.codes"
    f.write_text(ir_text if ir_text is not None else (FIX / "constitution-901.codes").read_text(encoding="utf-8"), encoding="utf-8")
    root = tmp_path / "lean" / "Codes"
    root.mkdir(parents=True, exist_ok=True)
    return build.build_code("헌법", units, root, LEAN, [f], pin=PIN, write=write, check_corpus=False, **kw), root


def msgs(res, check=None):
    return [i.msg for i in res.errors if check is None or i.check == check]


def stub(units, tmp_path, old, new):
    t = (FIX / "constitution-901.codes").read_text(encoding="utf-8")
    assert old in t
    return run_build(units, tmp_path, t.replace(old, new))[0]


def test_stub_is_clean_and_rest_is_missing(units, tmp_path):
    res, _ = run_build(units, tmp_path, expected=["L001444.A1", "L001444.A2", "L001444.A3"])
    assert not res.errors, [i.line() for i in res.errors]
    c = res.coverage
    assert (c["articles_done"], c["articles_missing"], c["missing_ranges"]) == (3, 3, ["A4..A6"])
    assert c["units_covered"] == 5 and c["units_with_text"] == 10
    assert c["chunk_missing"] == []


def test_chunk_coverage_flags_missing_and_extra(units, tmp_path):
    res, _ = run_build(units, tmp_path, expected=["L001444.A1", "L001444.A2", "L001444.A3", "L001444.A4"])
    assert any("A4" in m for m in msgs(res, "coverage"))
    res, _ = run_build(units, tmp_path, expected=["L001444.A1", "L001444.A2"])
    assert any("not in the chunk" in m for m in msgs(res, "coverage"))


def test_unit_without_line_is_a_coverage_error(units, tmp_path):
    res = stub(units, tmp_path, "  unit: A1.P2 | declaration\n", "")
    assert any("A1.P2" in m and "no `unit:` line" in m for m in msgs(res, "coverage"))


def test_unit_outside_article_unknown_form_and_holder(units, tmp_path):
    assert any("not inside" in m for m in msgs(stub(units, tmp_path, "unit: A3 | declaration", "unit: A3 | declaration\n  unit: A4 | declaration")))
    assert any("unknown form" in m for m in msgs(stub(units, tmp_path, "A1.P1 | declaration", "A1.P1 | magic")))
    assert any("bad attribute" in m for m in msgs(stub(units, tmp_path, "holder=overseasNational", "holder=martian")))


def test_reading_is_required(units, tmp_path):
    res = stub(units, tmp_path, "  reading: - | The territory is the Korean Peninsula and its attached islands.\n", "")
    assert any("no reading" in m for m in msgs(res))


def test_xref_target_must_exist_and_missing_targets_are_pending(units, tmp_path):
    res = stub(units, tmp_path, "xref: 특칙 | A4 |", "xref: 특칙 | A99 |")
    assert any("does not exist" in m for m in msgs(res, "xref"))
    res, _ = run_build(units, tmp_path)
    x = next(x for a in res.articles for x in a.xrefs if x["target"].endswith(".A4"))
    assert x["pending"] is True
    assert any(r["rule"] == "xref-pending" for a in res.articles for r in a.repairs)


def test_names_vocabulary_and_formal_rules(units, tmp_path):
    assert any("English UpperCamel" in m for m in msgs(stub(units, tmp_path, "article A1 Republic", "article A1 gonghwaguk")))
    assert any("also an article" in m for m in msgs(stub(units, tmp_path, "word 영토 Territory", "word 영토 Republic")))
    assert any("already means" in m for m in msgs(stub(units, tmp_path, "word 한반도 KoreanPeninsula", "word 한반도 Territory")))
    assert any("reuse target" in m for m in msgs(stub(units, tmp_path, "word 국민 reuse Lawlean.Base.«국민»", "word 국민 reuse Lawlean.Base.«없는말»")))
    bad = "  formal: def x : Nat := by sorry\n"
    res = stub(units, tmp_path, "article A3 NationalTerritory\n", "article A3 NationalTerritory\n" + bad)
    assert any("sorry" in m for m in msgs(res))
    res = stub(units, tmp_path, "article A3 NationalTerritory\n", "article A3 NationalTerritory\n  formal: def 국민수 : Nat := 1\n")
    assert any("Korean identifiers" in m for m in msgs(res))
    ok = stub(units, tmp_path, "article A3 NationalTerritory\n", "article A3 NationalTerritory\n  formal: def areaCount : Nat := 1  -- 주석 ok\n")
    assert not ok.errors


def test_error_wording_is_a_warning(units, tmp_path):
    res = stub(units, tmp_path, "The text does not say by which organs", "This is an error: the text does not say by which organs")
    assert any(i.severity == "warn" and "not errors" in i.msg for i in res.issues)


def test_emit_files_reuse_sources_and_are_deterministic(units, tmp_path):
    res, root = run_build(units, tmp_path, write=True)
    assert not res.errors
    part = (root / "Constitution" / "Part901.lean").read_text(encoding="utf-8")
    assert "_root_.Lawlean.Constitution.A1.P1.src" in part and "import Lawlean.Constitution.General" in part
    assert "Interpreted, unreviewed" in part
    assert not re.search(r"\b(sorry|axiom)\b", part)
    assert part.count("def Republic : ArticleRecord") == 1
    assert (root / "Constitution" / "REVIEW.md").exists() and (root / "Constitution" / "vocab.json").exists()
    voc = json.loads((root / "Constitution" / "vocab.json").read_text(encoding="utf-8"))
    assert {w["ko"]: w["en"] for w in voc["words"]}["영토"] == "Territory"
    before = {p.name: p.read_bytes() for p in (root / "Constitution").glob("*.lean")}
    run_build(units, tmp_path, write=True)
    assert before == {p.name: p.read_bytes() for p in (root / "Constitution").glob("*.lean")}


def test_new_literal_when_no_hand_written_source(units, tmp_path):
    rows = [json.loads(l) for l in (FIX / "units_constitution.jsonl").read_text(encoding="utf-8").splitlines()]
    cu = unitlist.CodeUnits("헌법", rows)
    a = model.build_article(irparse.parse_text("article A3 NationalTerritory\n  unit: A3 | declaration\n  reading: - | x\n"
                                                ).articles[0], irparse.IRFile("t"), cu, ["national"])
    txt, rep = emit.article_lean(a, cu.by_id[a.uid], cu, "헌법", {}, set())
    assert '⟨"L001444.A3", "대한민국의 영토는 한반도와 그 부속도서로 한다."⟩' in txt and rep == []
    txt, rep = emit.article_lean(a, cu.by_id[a.uid], cu, "헌법", {"L001444.A3": ("X.A3.src", "M", "other text")}, set())
    assert rep and rep[0]["rule"] == "source-reuse-skipped" and "X.A3.src" not in txt


def test_records_have_lineage_fields(units, tmp_path):
    lin = {"run_id": "20261222-120000-f6-interpret-abcd", "chunk_id": "constitution-901", "prompt_hash": "a" * 64,
           "model": {"name": "fable", "version": "v1"}}
    res, _ = run_build(units, tmp_path, write=True, lineage=lin)
    assert len(res.records) == 3
    need = ["schema", "unit_id", "code", "unit_text_hash", "corpus_pin", "future_tag", "reading", "assumptions", "questions", "xrefs",
            "candidates", "precedent_hooks", "lean_name", "lean_hash", "lineage"]
    for r in res.records:
        assert all(k in r for k in need)
        assert set(r["lineage"]) == {"model", "prompt_hash", "run_id", "chunk_id", "repairs", "checks", "superseded_by"}
        assert r["lineage"]["prompt_hash"] == "a" * 64 and re.match(r"^[0-9a-f]{64}$", r["lean_hash"])
        assert {c["name"] for c in r["lineage"]["checks"]} == {"coverage", "source_literal", "xref", "lake_build", "judge"}
    schema = ROOT / "schemas" / "codes_unit.v1.json"
    if schema.exists():                                    # written by lane F6A
        import jsonschema
        for r in res.records:
            jsonschema.validate(r, json.loads(schema.read_text(encoding="utf-8")))


def test_lineage_not_recorded_is_explicit(units, tmp_path):
    res, _ = run_build(units, tmp_path)
    r = res.records[0]["lineage"]
    assert r["prompt_hash"] == "not recorded" and r["model"] == {"name": "not recorded", "version": "not recorded"}
