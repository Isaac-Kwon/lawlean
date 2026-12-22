# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest

from lawlean.interp_export import index as idx, measure as ms, scan
from lawlean.interp_export.stagemap import StageMap


def mk(root: Path, run_id: str, manifest: dict | None, files: dict[str, str | bytes]) -> Path:
    d = root / run_id
    d.mkdir(parents=True)
    if manifest is not None:
        (d / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    for rel, body in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
    return d


@pytest.fixture()
def smap() -> StageMap:
    return StageMap.load()


@pytest.fixture()
def tree(tmp_path: Path) -> Path:
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": {"id": "codes_units"}, "created_at": "2026-12-01T00:00:01"},
       {"units_civil.jsonl": "a\nb\nc\n", "units_criminal.jsonl": "x\n", "counts.json": "{}\n"})
    mk(r, "20261201-000002-codes_units-bbbb", {"stage": "codes_units"},
       {"units_civil.jsonl": "a\nb\nc\n", "units_criminal.jsonl": "x\ny\n"})
    mk(r, "20261201-000003-f6_noharness-cccc", {"stage": "f6_noharness", "model": "claude-fable-5-2 (subagent)",
                                              "params": {"code": "민법"}},
       {"Civil.lean": "def a := 1\n", "NOTES.md": "n\n", ".lake/build/x.olean": "zz", "logs/stage.log": "l"})
    mk(r, "20261201-000004-codes_judge-dddd", {"step": "no stage field"}, {"judge/p.jsonl": "p\n"})
    mk(r, "20261201-000005-f6-interpret-eeee", {"stage": {"id": "f6-interpret"}, "model": {"backend": "claude-code-subagent", "name": "claude-haiku-4"}},
       {"ir/civil-001.codes": "i\n"})
    mk(r, "20261201-000006-graph-ffff", {"stage": "graph"}, {"units.jsonl": "big\n" * 10})
    mk(r, "20261201-000007-mystery-0000", {"stage": "mystery"}, {"f.txt": "q"})
    mk(r, "shots", None, {"a.png": b"png"})
    return r


def test_mapping_placement(smap, tree):
    recs = {r.run_id[16:-5]: r for r in scan.scan(tree, smap)}
    assert recs["codes_units"].placement.producer == "harness"
    assert recs["f6_noharness"].placement.producer == "free"
    assert recs["codes_judge"].placement.producer == "harness"          # stage from the directory name
    assert recs["codes_judge"].placement.stage_source == "dirname"
    assert recs["f6-interpret"].placement.producer == "haiku"           # model rule beats the stage default
    assert recs["graph"].placement.scope == "out"
    assert recs["mystery"].placement.scope == "unplaced"
    assert [(r.placement.scope, r.placement.stage) for r in scan.scan(tree, smap) if r.run_id == "shots"] == [("out", "assets")]


def test_mapping_is_data(tmp_path, smap, tree):
    doc = dict(smap.doc)
    doc["stages"] = dict(doc["stages"], mystery={"scope": "in", "producer": "batch"})
    p = tmp_path / "map.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    recs = {r.run_id[16:-5]: r for r in scan.scan(tree, StageMap.load(p))}
    assert recs["mystery"].placement.producer == "batch"


def test_excluded_and_law(smap, tree):
    rec = next(r for r in scan.scan(tree, smap) if "f6_noharness" in r.run_id)
    assert sorted(f.rel for f in rec.files) == ["Civil.lean", "NOTES.md", "manifest.json"]
    assert {f.law for f in rec.files} == {"civil"}                      # from params.code
    units = next(r for r in scan.scan(tree, smap) if "000001-codes_units" in r.run_id)
    assert {f.rel: f.law for f in units.files}["units_criminal.jsonl"] == "criminal"
    assert {f.rel: f.law for f in units.files}["counts.json"] == "_run"


def test_dedupe_within_track(smap, tree):
    rep = ms.measure(scan.scan(tree, smap), smap)
    h = rep["tracks"]["harness"]
    assert h["bytes"] > h["unique_bytes"]
    assert h["dedupe_saved_bytes"] == len("a\nb\nc\n")                  # units_civil.jsonl is identical in both runs
    assert rep["tracks"]["free"]["unique_bytes"] == rep["tracks"]["free"]["bytes"]
    assert rep["tracks"]["batch"]["files"] == 0
    assert {u["stage"] for u in rep["unplaced"]} == {"mystery"}
    assert rep["out_of_scope"]["graph"]["runs"] == 1


def test_measure_big_and_split(smap, tmp_path):
    r = tmp_path / "runs"
    r.mkdir()
    doc = dict(smap.doc, split_threshold_bytes=100)
    p = tmp_path / "m.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    sm = StageMap.load(p)
    rows = "".join(json.dumps({"law_id": f"L{i % 3}", "t": "x" * 20}) + "\n" for i in range(12))
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": "codes_units"}, {"units_all.jsonl": rows, "blob.bin": b"x" * 3000})
    rep = ms.measure(scan.scan(r, sm), sm)
    assert {o["file"] for o in rep["over_split_threshold"]} == {"units_all.jsonl", "blob.bin"}
    s = rep["split_by_law"][0]
    assert (s["by"], s["parts"]) == ("law_id", 3)
    assert rep["unsplittable_over_threshold"][0]["file"] == "blob.bin"
    assert rep["largest_files"][0]["file"] == "blob.bin"
    assert any("UNSPLITTABLE" in ln for ln in ms.report_lines(rep))


def test_stage_index(smap, tree):
    docs = idx.build_indexes(scan.scan(tree, smap), smap)
    assert ("civil", "harness") in docs and ("civil", "free") in docs and ("criminal", "harness") in docs
    civil = docs[("civil", "harness")]["entries"]
    assert [e["stage"] for e in civil] == ["codes_units", "codes_units"]
    e = civil[0]
    assert e["diff"] is None and e["producer"] == "harness" and e["manifest"]["sha256"]
    assert e["files"][0] == {"path": "units_civil.jsonl", "sha256": e["files"][0]["sha256"], "size": 6, "lines": 3}
    assert e["counts"] == {"files": 1, "bytes": 6, "lines": 3}
    free = docs[("civil", "free")]["entries"][0]
    assert free["model"].startswith("claude-fable") and free["date"]


def test_diff_stats(smap, tree):
    docs = idx.build_indexes(scan.scan(tree, smap), smap)
    d = docs[("criminal", "harness")]["entries"][1]["diff"]
    assert (d["changed"], d["added"], d["removed"]) == (1, 0, 0)
    assert (d["lines_added"], d["lines_removed"]) == (1, 0)             # "x\n" -> "x\ny\n"
    assert d["prev_stage"] == "codes_units"
    same = docs[("civil", "harness")]["entries"][1]["diff"]
    assert (same["changed"], same["unchanged"]) == (0, 1)


def test_diff_stats_add_remove(tmp_path, smap):
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": "codes_units"}, {"units_civil.jsonl": "1\n2\n", "old.md": "o\n"})
    mk(r, "20261201-000002-codes_units-bbbb", {"stage": "codes_units"}, {"units_civil.jsonl": "2\n3\n", "new.md": "a\nb\n"})
    d = idx.build_indexes(scan.scan(r, smap), smap)[("civil", "harness")]["entries"][1]["diff"]
    assert (d["added"], d["removed"], d["changed"]) == (1, 1, 1)
    assert (d["lines_added"], d["lines_removed"]) == (3, 2)
    assert d["added_files"] == ["new.md"] and d["removed_files"] == ["old.md"]


# ---- part 2: studies, override, assets, complete-only, split, write

def test_studies_assets_override_complete(tmp_path, smap):
    from lawlean.interp_export import writer  # noqa: F401
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-cannot_other-aaaa", {"stage": "cannot_other", "model": "claude-fable-5-2 (agents)"}, {"labels.jsonl": "l\n"})
    mk(r, "20261201-000002-tax_gold_fable-bbbb", None, {"gold.tsv": "g\n"})
    mk(r, "20261201-000003-codes_units-cccc", {"stage": "codes_units", "status": "running"}, {"units_civil.jsonl": "u\n"})
    mk(r, "shots", None, {"a.png": b"p", "b.png": b"q"})
    recs = {x.run_id: x for x in scan.scan(r, smap)}
    assert recs["20261201-000001-cannot_other-aaaa"].placement.scope == "study"
    assert recs["20261201-000001-cannot_other-aaaa"].placement.producer == "fable-agent"
    assert recs["20261201-000002-tax_gold_fable-bbbb"].placement.producer == "fable-agent"
    assert recs["shots"].placement.scope == "out" and recs["shots"].placement.stage == "assets"
    assert recs["20261201-000003-codes_units-cccc"].placement.scope == "in"
    skipped = {x.run_id: x for x in scan.scan(r, smap, complete_only=True)}
    assert skipped["20261201-000003-codes_units-cccc"].placement.scope == "skipped"
    docs = idx.build_study_indexes(list(recs.values()), smap)
    assert set(docs) == {"cannot_other", "tax_gold_fable"}
    assert docs["cannot_other"]["entries"][0]["files"][0]["law"] is None
    ov = tmp_path / "ov.json"
    ov.write_text(json.dumps({"stages": {"cannot_other": {"scope": "in", "producer": "batch"}},
                              "runs": {"20261201-000002-tax_gold_fable-bbbb": {"scope": "out", "reason": "fixed"}}}), encoding="utf-8")
    o = {x.run_id: x for x in scan.scan(r, StageMap.load(None, ov))}
    assert o["20261201-000001-cannot_other-aaaa"].placement.producer == "batch"
    assert o["20261201-000002-tax_gold_fable-bbbb"].placement.scope == "out"
    assert StageMap.load(None, ov).override_sha256


def _rows(n=40):
    return "".join(json.dumps({"law_id": f"L{(i // 3) % 4 if i % 5 else i % 4}", "i": i, "t": "텍스트" * 5}, ensure_ascii=False) + "\n"
                   for i in range(n))


def test_split_reassemble_and_write(tmp_path, smap):
    import hashlib
    from lawlean.interp_export import writer
    r = tmp_path / "runs"
    r.mkdir()
    body = _rows()
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": "codes_units", "status": "succeeded"},
       {"units_all.jsonl": body, "small.md": "s\n"})
    recs = scan.scan(r, smap)
    dest = tmp_path / "out"
    res = writer.export(recs, smap, dest, split_bytes=500)
    assert res.split_files == 1 and not res.not_written
    doc = json.loads((dest / "laws/all/harness/stages.json").read_text(encoding="utf-8"))
    big = next(f for f in doc["entries"][0]["files"] if f["path"] == "units_all.jsonl")
    sp = big["split"]
    assert sp["by"] == "law_id" and len(sp["parts"]) == 4 and sp["whole_sha256"] == big["sha256"]
    assert all((dest / p["blob"]).is_file() for p in sp["parts"])
    out = tmp_path / "joined"
    assert writer.reassemble(dest, sp, out) == hashlib.sha256(body.encode("utf-8")).hexdigest() == big["sha256"]
    assert out.read_bytes() == body.encode("utf-8")                     # interleaved rows come back in order
    small = next(f for f in doc["entries"][0]["files"] if f["path"] == "small.md")
    assert (dest / "blobs/harness" / small["sha256"][:2] / small["sha256"]).is_file()
    assert json.loads((dest / "index.json").read_text(encoding="utf-8"))["split_files"] == 1


def test_write_dry_run_and_unsplittable(tmp_path, smap):
    from lawlean.interp_export import writer
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": "codes_units"}, {"x.bin": b"z" * 900})
    recs = scan.scan(r, smap)
    dest = tmp_path / "never"
    res = writer.export(recs, smap, dest, dry=True, split_bytes=100)
    assert not dest.exists() and res.blobs >= 1 and res.warnings
    doc = dict(smap.doc, github_limit_bytes=500)
    p = tmp_path / "m.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    res = writer.export(scan.scan(r, StageMap.load(p)), StageMap.load(p), tmp_path / "o2", split_bytes=100)
    assert [n["file"] for n in res.not_written] == ["x.bin"]
