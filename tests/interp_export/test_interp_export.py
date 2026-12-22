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
    assert {f.rel: f.law for f in units.files}["counts.json"] == scan.SHARED     # names no law, run holds two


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
    f0 = next(f for f in e["files"] if f["path"] == "units_civil.jsonl")
    assert f0 == {"path": "units_civil.jsonl", "sha256": f0["sha256"], "size": 6, "lines": 3}
    assert e["counts"] == {"files": 2, "bytes": 9, "lines": 4}     # + counts.json, shared by the two laws of the run
    assert e["laws"] == ["civil", "criminal"]
    free = docs[("civil", "free")]["entries"][0]
    assert free["model"].startswith("claude-fable") and free["date"]


def test_diff_stats(smap, tree):
    docs = idx.build_indexes(scan.scan(tree, smap), smap)
    d = docs[("criminal", "harness")]["entries"][1]["diff"]
    assert (d["changed"], d["added"], d["removed"]) == (1, 0, 1)         # units file changed, counts.json gone
    assert (d["lines_added"], d["lines_removed"]) == (1, 1)             # "x\n" -> "x\ny\n"; counts.json 1 line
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


# ---- redaction and post-scan (lane DXR)

def L(s: str) -> str:
    """Fixture text with the leak markers spelled out (the source itself carries no path, mail or IP literal)."""
    return s.replace("%U", "Users").replace("%H", "home").replace("%M", "mnt").replace("%A", "@").replace("%.", ".")


def _red(tmp_path, **kw):
    from lawlean.interp_export import redact
    return redact.Redactor(workspace=Path(L("C:/%U/alice/Documents/lawlean")), home=Path(L("C:/%U/alice")),
                           tokens=["boxone", "node-7"], own_user="alice", **kw)


LEAKY_MANIFEST = {
    "stage": "codes_units", "host": "boxone", "hostname": "boxone.lan", "user": "alice",
    "params": {"code": "민법", "out": L("C:\\%U\\alice\\Documents\\lawlean\\out\\runs\\r1"), "cfg": L("/%H/bob/Documents/lawlean/x/y.json")},
    "inputs": [{"file": L("C:\\%U\\alice\\Documents\\lawlean\\data\\legalize-kr"), "sha256": "ab"},
               {"file": L("C:/%U/alice/.cache/m.bin")}, {"file": L("/%H/carol/secret/z.txt")}],
    "outputs": [{"file": L("/%M/store/a.json")}], "contact": L("alice%Acorp.org"),
}


def test_redact_text_rules(tmp_path):
    red = _red(tmp_path)
    t = red.text
    assert t(L("C:\\%U\\alice\\Documents\\lawlean\\out\\runs\\r1\\f.json")) == "<workspace>/out/runs/r1/f.json"
    assert t(L("C:\\\\%U\\\\alice\\\\Documents\\\\lawlean\\\\out")) == "<workspace>/out"          # JSON-escaped
    assert t(L("/%H/bob/Documents/lawlean/lawlean/x.py")) == "<workspace>/lawlean/x.py"
    assert t(L("see C:/%U/alice/.cache/m.bin now")) == "see <home>/.cache/m.bin now"
    assert t(L("/%H/carol/secret/z.txt")) == "<path>"
    assert t(L("/%M/store/a.json")) == "<path>"
    assert t(L("mail alice%Acorp.org or noreply@anthropic.com")) == "mail <email> or noreply@anthropic.com"
    assert t("ssh Boxone and node-7.") == "ssh <host> and <host>."
    assert t("Apache Spark is fine, boxonex too") == "Apache Spark is fine, boxonex too"
    assert t('{"host": "somebox", "n": 1}') == '{"host": "<host>", "n": 1}'
    assert t(L("at 10%.1.2.3 and 127.0.0.1")) == "at <ip> and 127.0.0.1"


def test_redact_files_and_index(tmp_path, smap):
    from lawlean.interp_export import redact, writer
    red = _red(tmp_path)
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_units-aaaa", LEAKY_MANIFEST,
       {"units_civil.jsonl": json.dumps({"id": 1, "p": L("C:\\%U\\alice\\Documents\\lawlean\\a")}) + "\n" + '{"id": 2}\n',
        "prompt.md": L("run on boxone in C:\\%U\\alice\\Documents\\lawlean\\x, mail a%Ab.org\n"),
        "compare.json": json.dumps({"host": "boxone", "path": L("/%H/carol/q")}, indent=1) + "\n",
        "clean.md": "nothing here\n", "tool.dat": b"\x00\x01\x02bin", "shot.png": b"\x89PNG\x00img"})
    stage = tmp_path / "stage"
    recs = scan.scan(r, smap, redactor=red, stage_dir=stage)
    rec = recs[0]
    files = {f.rel: f for f in rec.files}
    assert "tool.dat" not in files and rec.binary_skipped == ["tool.dat"]          # unknown binary kept out
    assert "shot.png" in files and not files["shot.png"].redacted                  # image kept as is
    assert not files["clean.md"].redacted and files["clean.md"].orig_sha256 is None
    for rel in ("manifest.json", "units_civil.jsonl", "prompt.md", "compare.json"):
        assert files[rel].redacted and files[rel].orig_sha256 != files[rel].sha256
    man = json.loads(files["manifest.json"].path.read_text(encoding="utf-8"))
    assert "host" not in man and "hostname" not in man and "user" not in man
    assert man["params"]["out"] == "<workspace>/out/runs/r1" and man["contact"] == "<email>"
    assert man["inputs"][2]["file"] == "<path>" and man["outputs"][0]["file"] == "<path>"
    assert files["units_civil.jsonl"].path.read_text(encoding="utf-8").splitlines()[1] == '{"id": 2}'   # untouched row verbatim
    assert json.loads(files["compare.json"].path.read_text(encoding="utf-8")) == {"host": "<host>", "path": "<path>"}
    docs = idx.build_indexes(recs, smap)
    e = docs[("civil", "harness")]["entries"][0]
    assert e["manifest"]["redacted"] is True and e["manifest"]["orig_sha256"]
    assert next(f for f in e["files"] if f["path"] == "prompt.md")["redacted"] is True
    dest = tmp_path / "out"
    writer.export(recs, smap, dest)
    post = redact.scan_tree(dest, red)
    assert post["finding_count"] == 0
    assert "alice" not in "".join(p.read_text(encoding="utf-8", errors="ignore") for p in dest.rglob("*") if p.is_file() and p.suffix in (".json", ""))


def test_post_scan_catches_leaks(tmp_path):
    from lawlean.interp_export import redact
    red = _red(tmp_path)
    d = tmp_path / "tree"
    (d / "blobs").mkdir(parents=True)
    (d / "blobs" / "a").write_text(L("fine\nC:\\%U\\alice\\x\n"), encoding="utf-8")
    (d / "blobs" / "b").write_text(L("ok\nmail me%Acorp.org\nhost boxone\n/%H/bob/z\n"), encoding="utf-8")
    (d / "blobs" / "c").write_bytes(b"\x00\x01")
    res = redact.scan_tree(d, red)
    assert res["binary_skipped"] == 1 and res["finding_count"] == 4
    assert {f["kind"] for f in res["findings"]} == {"user-path", "email", "host-token"}
    assert all(set(f) == {"file", "line", "kind"} for f in res["findings"])        # no leaked text in findings


def test_load_tokens(tmp_path, monkeypatch):
    from lawlean.interp_export import redact
    monkeypatch.delenv("LAWLEAN_PRIVACY_DENYLIST", raising=False)
    monkeypatch.delenv("LAWLEAN_PRIVACY_DENYLIST_FILE", raising=False)
    f = tmp_path / "names.txt"
    f.write_text("# c\nfilebox\n", encoding="utf-8")
    monkeypatch.setenv("LAWLEAN_PRIVACY_DENYLIST", "envbox")
    toks = redact.load_tokens(["argbox,second"], [f])
    assert {"argbox", "second", "envbox", "filebox"} <= set(toks)


# ---- sym_run adapter (lane DXR)

def test_sym_run_adapter(tmp_path, smap):
    from lawlean.interp_export import redact, writer
    root = tmp_path / "sym_run"
    root.mkdir()
    rows = "".join(json.dumps({"key": f"L00{i % 2}.A{i}", "law": f"L00{i % 2}", "ok": True}) + "\n" for i in range(6))

    def tag(name, report=None, md=None, extra=None):
        d = root / name
        (d / "lean").mkdir(parents=True)
        (d / "answers.jsonl").write_text(rows, encoding="utf-8")
        (d / "lean" / "L000.lean").write_text("def a := 1\n", encoding="utf-8")
        (d / "plan.tsv").write_text("article\tlaw\tgroup\n", encoding="utf-8")
        (d / "run_1.log").write_text("log\n", encoding="utf-8")
        if report:
            (d / "report.json").write_text(json.dumps(report), encoding="utf-8")
        if md:
            (d / "report.md").write_text(md, encoding="utf-8")

    tag("haiku_gold", {"name": "haiku_gold", "model": "claude-haiku-5-5"})
    tag("qwen_gold", {"name": "qwen_gold", "model": "qwen4:35b-a3b"})
    tag("constitution_exaone", {"name": "x", "model": "exaone-deep:32b"})
    tag("20261210_204908", md="# sym run\n\n- model `qwen4:35b-a3b`, think off\n")
    red = redact.Redactor(workspace=tmp_path, tokens=[])
    recs = {r.run_id: r for r in scan.scan(root, smap, redactor=red, stage_dir=tmp_path / "stage", layout="sym_run")}
    assert recs["sym_run-haiku_gold"].placement.producer == "haiku"
    assert recs["sym_run-qwen_gold"].placement.producer == "batch"
    assert recs["sym_run-constitution_exaone"].placement.producer == "batch"      # stage default
    assert recs["sym_run-20261210_204908"].placement.model == "qwen4:35b-a3b"     # model from report.md
    assert recs["sym_run-20261210_204908"].created == "2026-12-10T20:49:08"
    r = recs["sym_run-haiku_gold"]
    assert r.placement.stage == "sym_run" and r.status == "synthesised"
    files = {f.rel: f for f in r.files}
    assert sorted(files) == ["answers.jsonl", "lean/L000.lean", "manifest.json", "plan.tsv", "report.json"]   # *.log excluded
    assert json.loads(files["manifest.json"].path.read_text(encoding="utf-8"))["synthesised"] is True
    assert files["lean/L000.lean"].law == "L000"                                  # law from the lean file name
    dest = tmp_path / "out"
    writer.export(list(recs.values()), smap, dest, split_bytes=100)               # answers.jsonl splits by its law key
    doc = json.loads((dest / "laws/L000/haiku/stages.json").read_text(encoding="utf-8"))
    assert doc["entries"][0]["stage"] == "sym_run" and doc["entries"][0]["run_id"] == "sym_run-haiku_gold"
    ans = next(f for f in doc["entries"][0]["files"] if f["path"] == "answers.jsonl")
    assert ans["split"]["by"] == "law" and len(ans["split"]["parts"]) == 2
    with pytest.raises(ValueError):
        scan.scan(root, smap, layout="sym_run")


# ---- redaction gaps closed (lane DXR, validator follow-up)

def test_redact_windows_case_insensitive(tmp_path):
    t = _red(tmp_path).text
    assert t(L("c:\\%U\\alice\\Documents\\lawlean\\x.json")) == "<workspace>/x.json"
    assert t(L("c:/%U/alice/Documents/lawlean/x.json")) == "<workspace>/x.json"
    assert t(L("c:\\\\users\\\\alice\\\\x.json")) == "<home>/x.json"                 # escaped, lowercase users
    assert t(L("D:\\USERS\\bob\\x.json")) == "<path>"
    assert redact_mod().Redactor(tokens=[]).check_line(L("c:\\users\\bob\\x")) == ["user-path"]


def redact_mod():
    from lawlean.interp_export import redact
    return redact


def test_redact_file_uri_and_tilde(tmp_path):
    t = _red(tmp_path).text
    assert t(L("file:///%H/alice/x/y.txt")) == "file://<home>/x/y.txt"
    assert t(L("file:///%H/bob/x")) == "file://<path>"
    assert t(L("see file:///C:/%U/alice/q.json ok")).startswith("see file:///<home>/q.json")
    assert t("~alice/x/y") == "<home>/x/y" and t("~/x") == "~/x"
    assert t("a~b/c and 1~5/10") == "a~b/c and 1~5/10"                               # not accounts
    chk = redact_mod().Redactor(tokens=[]).check_line
    assert chk("open ~alice/x") == ["tilde-user"] and chk("open ~/x") == []
    assert chk(L("file:///%H/alice/x")) == ["user-path"]


def test_redact_more_roots(tmp_path):
    t = _red(tmp_path).text
    for src in ("/root/.cache/x", "/media/bob/disk/x", "/Volumes/bob/x", "/run/media/bob/x/y"):
        assert t(src) == "<path>", src
    assert t("the root of the tree and /rooted") == "the root of the tree and /rooted"
    chk = redact_mod().Redactor(tokens=[]).check_line
    for src in ("/root/x", "/media/bob/x", "/Volumes/bob/x", "/run/media/bob/x"):
        assert chk(src) == ["mount-path"], src


def _script():
    import importlib.util
    spec = importlib.util.spec_from_file_location("interp_export_script", Path(__file__).resolve().parents[2] / "scripts" / "interp_export.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_failed_post_scan_leaves_no_valid_tree(tmp_path, monkeypatch):
    sc = _script()
    redact = redact_mod()
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": "codes_units"}, {"units_civil.jsonl": "a\n"})
    dest = tmp_path / "exp"
    real = redact.scan_tree
    monkeypatch.setattr(redact, "scan_tree", lambda root, red, limit=200, **kw: {**real(root, red, **kw), "finding_count": 1,
                                                                            "findings": [{"file": "x", "line": 1, "kind": "email"}]})
    with pytest.raises(redact.PostScanError):
        sc.main(["write", str(r), "--dest", str(dest), "--plain", "--no-aliases"])
    assert not dest.exists() and not [p for p in tmp_path.iterdir() if p.name.startswith(".exp.tmp")]
    # marker mode (run directories): index.json is removed and the marker written
    tree = tmp_path / "tree"
    tree.mkdir()
    (tree / "index.json").write_text("{}", encoding="utf-8")
    with pytest.raises(redact.PostScanError):
        sc._post_scan(tree, _red(tmp_path))
    assert not (tree / "index.json").exists() and (tree / "POSTSCAN_FAILED.json").is_file()
    monkeypatch.setattr(redact, "scan_tree", real)
    assert sc.main(["write", str(r), "--dest", str(dest), "--plain", "--no-aliases"]) == 0          # clean scan: renamed into place
    assert (dest / "index.json").is_file()
    assert sc.main(["write", str(r), "--dest", str(dest), "--plain", "--no-aliases"]) == 2          # not empty


def test_scan_subcommand(tmp_path):
    sc = _script()
    tree = tmp_path / "t"
    tree.mkdir()
    (tree / "a.txt").write_text("fine\n", encoding="utf-8")
    assert sc.main(["scan", str(tree)]) == 0
    (tree / "b.txt").write_text(L("x ~alice/y and /%H/bob/z\n"), encoding="utf-8")
    assert sc.main(["scan", str(tree), "--json"]) == 3


def test_code_aliases_from_corpus_and_index(tmp_path, smap):
    from lawlean.codes import units
    from lawlean.interp_export import writer
    from lawlean.interp_export.aliases import code_aliases
    repo = tmp_path / "corpus"
    for i, (name, rel) in enumerate(units.CODES.items()):
        f = repo / "kr" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"---\n제목: {name}\n법령MST: 1\n법령ID: '00{i + 10:04d}'\n법령구분: 법률\n---\n\n# {name}\n\n##### 제1조 (목적)\n\n이 법은 시험이다.\n", encoding="utf-8")
    got = code_aliases(repo)
    assert got["constitution"] == "L000010" and got["civil"] == "L000011"
    assert set(got) == set(units.ASCII.values())
    assert code_aliases(None) == {} and code_aliases(tmp_path / "none") == {}
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": "codes_units", "status": "succeeded"}, {"small.md": "s\n"})
    dest = tmp_path / "out"
    writer.export(scan.scan(r, smap), smap, dest, aliases=got)
    assert json.loads((dest / "index.json").read_text(encoding="utf-8"))["aliases"] == got
    dest2 = tmp_path / "out2"
    writer.export(scan.scan(r, smap), smap, dest2)
    assert json.loads((dest2 / "index.json").read_text(encoding="utf-8"))["aliases"] == {}


# ---- law of a run from evidence (lane VP)

def _laws(root, smap, **kw):
    return {r.run_id: r for r in scan.scan(root, smap, **kw)}


def test_law_single_law_run_from_input_path(tmp_path, smap):
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-f6_noharness-aaaa",
       {"stage": "f6_noharness", "model": "claude-fable-5-2", "inputs": [{"path": "data/legalize-kr/kr/대한민국헌법/헌법.md"}]},
       {"Constitution.lean": "def a := 1\n", "NOTES.md": "n\n"})
    rec = _laws(r, smap)["20261201-000001-f6_noharness-aaaa"]
    assert rec.laws == ["constitution"] and {f.law for f in rec.files} == {"constitution"}
    docs = idx.build_indexes(list(_laws(r, smap).values()), smap)
    assert set(docs) == {("constitution", "free")}


def test_law_from_upstream_unit_file_param_and_content(tmp_path, smap):
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_free-aaaa",
       {"stage": "codes_free", "inputs": [{"file": "C:\\x\\out\\runs\\2026-codes_units-1\\units_civil.jsonl"}],
        "params": {"units": "units_civil.jsonl"}}, {"coverage.jsonl": "{}\n"})
    mk(r, "20261201-000002-codes_judge-bbbb", {"step": "judge", "stage": "codes_judge"},
       {"judge/packets.jsonl": '{"unit_id": "L001444.A1.P1"}\n{"unit_id": "L001444.A2"}\n' + '{"unit_id": "L001444.A3"}\n' * 10 + '{"x": "L009999.A1"}\n'})
    recs = _laws(r, smap, uid_slug={"L001444": "constitution"})
    assert recs["20261201-000001-codes_free-aaaa"].laws == ["civil"]
    j = recs["20261201-000002-codes_judge-bbbb"]
    assert j.laws == ["constitution"] and {f.law for f in j.files} == {"constitution"}   # the stray L009999 is under the share limit
    # without a uid map the key is the uid itself
    assert _laws(r, smap)["20261201-000002-codes_judge-bbbb"].laws == ["L001444"]


def test_law_multi_code_run_filed_under_each_code(tmp_path, smap):
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_units-aaaa",
       {"stage": "codes_units", "params": {"codes": ["헌법", "민법"]}},
       {"units_civil.jsonl": "a\n", "units_constitution.jsonl": "b\n", "counts.json": "{}\n"})
    mk(r, "20261201-000002-codes_judge-bbbb", {"stage": "codes_judge"},
       {"judge/packets.jsonl": '{"u": "L000001.A1"}\n{"u": "L000002.A1"}\n', "rubric.md": "r\n"})
    recs = _laws(r, smap, uid_slug={"L000001": "civil", "L000002": "constitution"})
    for rid in recs:
        assert recs[rid].laws == ["civil", "constitution"]
    docs = idx.build_indexes(list(recs.values()), smap)
    assert set(law for law, _ in docs) == {"civil", "constitution"} and "_run" not in {law for law, _ in docs}
    e = docs[("civil", "harness")]["entries"][0]
    assert {f["path"] for f in e["files"]} == {"units_civil.jsonl", "counts.json"}
    assert e["laws"] == ["civil", "constitution"]
    assert any(f["path"] == "judge/packets.jsonl" for f in docs[("civil", "harness")]["entries"][1]["files"])
    assert any(f["path"] == "judge/packets.jsonl" for f in docs[("constitution", "harness")]["entries"][1]["files"])


def test_law_without_evidence_stays_in_run_and_is_reported(tmp_path, smap):
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_judge-aaaa", {"step": "no stage field"}, {"judge/p.jsonl": "p\n"})
    mk(r, "20261201-000002-codes_judge-bbbb", {"stage": "codes_judge"}, {"p.jsonl": '{"t": "no ids here"}\n'})
    recs = list(scan.scan(r, smap))
    assert [x.laws for x in recs] == [["_run"], ["_run"]]
    rep = ms.measure(recs, smap)
    assert [u["run_id"] for u in rep["runs_in_pseudo_law"]] == [x.run_id for x in recs]
    assert "runs filed under _run" in "\n".join(ms.report_lines(rep))


# ---- many-law runs, one key per law, aliases from the corpus, study laws (lane VQ)

def _many_run(root: Path, n_laws: int = 12, big: bool = True) -> Path:
    """An invented haiku sym_run-style tree: per-law lean files plus run-level files (answers, batches, state, plan, report)."""
    files: dict[str, str | bytes] = {f"lean/L{i:06d}.lean": f"def x{i} := {i}\n" for i in range(1, n_laws + 1)}
    files.update({f"lean/L{i:06d}.json": "{}\n" for i in (1, 2)})
    files["answers.jsonl"] = "".join(json.dumps({"law_id": f"L{i:06d}", "unit_id": f"L{i:06d}.A1"}) + "\n" for i in range(1, n_laws + 1))
    files["batches/msgbatch_a.jsonl"] = '{"unit_id": "L000001.A1"}\n' * 3          # sniffs to exactly one law, still run-level
    files["batch_state.json"] = '{"unit_id": "L000002.A1"}\n'
    files["plan.tsv"] = "a\tb\n"
    files["report.json"] = "{}\n"
    if big:
        files["huge.txt"] = b"x" * 5000                                               # over the invented sniff max_bytes
    return mk(root, "20261201-000001-sym_run-aaaa", {"stage": "sym_run", "model": "claude-haiku-4"}, files)


def test_many_law_run_keeps_run_level_files_in_one_run_entry(tmp_path):
    smap = StageMap.load()
    smap.doc["unit_id_sniff"] = {**smap.doc["unit_id_sniff"], "max_bytes": 1000}
    r = tmp_path / "runs"
    r.mkdir()
    _many_run(r)
    recs = list(scan.scan(r, smap))
    rec = recs[0]
    assert rec.many and rec.law_count == 12 and rec.laws[-1] == "_run" and len(rec.laws) == 13
    assert {f.law for f in rec.files if f.rel.startswith("lean/")} == {f"L{i:06d}" for i in range(1, 13)}
    run_level = {f.rel for f in rec.files if f.law == "_run"}
    assert run_level == {"answers.jsonl", "batches/msgbatch_a.jsonl", "batch_state.json", "plan.tsv", "report.json", "huge.txt", "manifest.json"}
    assert not any(f.law == scan.SHARED for f in rec.files)
    docs = idx.build_indexes(recs, smap)
    run_e = docs[("_run", "batch")]["entries"][0] if ("_run", "batch") in docs else docs[("_run", "haiku")]["entries"][0]
    assert {f["path"] for f in run_e["files"]} == run_level - {"manifest.json"} and run_e["run_level"] is True and run_e["law_count"] == 12
    track = rec.placement.producer
    one = docs[("L000001", track)]["entries"][0]
    assert {f["path"] for f in one["files"]} == {"lean/L000001.lean", "lean/L000001.json"}       # nothing run-level copied
    assert one["run_files"] == "_run" and "laws" not in one and one["manifest"]
    assert sum(len(d["entries"][0]["files"]) for k, d in docs.items() if k[0] != "_run") == 12 + 2
    rep = ms.measure(recs, smap)
    row = rep["law_of_runs"][0]
    assert row["many_law"] and row["law_count"] == 12 and len(row["laws"]) <= 10 and rep["runs_in_pseudo_law"] == []


def test_many_law_threshold_is_data(tmp_path):
    smap = StageMap.load()
    r = tmp_path / "runs"
    r.mkdir()
    _many_run(r, n_laws=6, big=False)
    assert not scan.scan(r, smap)[0].many                       # six laws: shared listing as before
    smap.doc["shared_max_laws"] = 5
    assert scan.scan(r, smap)[0].many


def test_sniff_only_many_law_run_stays_run_level(tmp_path):
    smap = StageMap.load()
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_judge-aaaa", {"stage": "codes_judge"},
       {f"judge/p{i}.jsonl": json.dumps({"u": f"L{i:06d}.A1"}) + "\n" for i in range(1, 12)})       # each file names one law, 11 laws in all
    rec = scan.scan(r, smap)[0]
    assert rec.many and rec.laws == ["_run"] and {f.law for f in rec.files} == {"_run"}


def test_six_code_units_run_is_still_shared(tmp_path):
    smap = StageMap.load()
    r = tmp_path / "runs"
    r.mkdir()
    slugs = ["civil", "commercial", "criminal", "constitution", "civil_procedure", "criminal_procedure"]
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": "codes_units", "params": {"codes": ["민법"]}},
       {**{f"units_{s}.jsonl": "a\n" for s in slugs}, "counts.json": "{}\n", "big.bin.txt": "z" * 4000})
    smap.doc["unit_id_sniff"] = {**smap.doc["unit_id_sniff"], "max_bytes": 100}
    rec = scan.scan(r, smap)[0]
    assert not rec.many and rec.laws == sorted(slugs)
    assert {f.law for f in rec.files if f.rel in ("counts.json", "big.bin.txt")} == {scan.SHARED}
    docs = idx.build_indexes([rec], smap)
    for s in slugs:
        e = docs[(s, "harness")]["entries"][0]
        assert {f["path"] for f in e["files"]} == {f"units_{s}.jsonl", "counts.json", "big.bin.txt"} and e["laws"] == sorted(slugs)
        assert "run_files" not in e


def test_one_key_per_law_across_path_params_manifest_and_sniff(tmp_path):
    smap = StageMap.load()
    uid_slug = {"L001444": "constitution", "L000011": "civil"}
    r = tmp_path / "runs"
    r.mkdir()
    # path rule uid
    mk(r, "20261201-000001-sym_run-aaaa", {"stage": "sym_run", "model": "claude-haiku-4"},
       {"lean/L001444.lean": "def a := 1\n", "lean/L000011.json": "{}\n", "lean/L000999.lean": "def z := 0\n", "answers.jsonl": "{}\n"})
    # params law_uid, manifest string uid, sniffed ids
    mk(r, "20261201-000002-codes_free-bbbb", {"stage": "codes_free", "params": {"law_uid": "L001444"}}, {"a.jsonl": "{}\n"})
    mk(r, "20261201-000003-codes_free-cccc", {"stage": "codes_free", "inputs": ["L000011"]}, {"a.jsonl": "{}\n"})
    mk(r, "20261201-000004-codes_judge-dddd", {"stage": "codes_judge"}, {"j.jsonl": '{"u": "L001444.A1"}\n' * 3})
    recs = {x.run_id: x for x in scan.scan(r, smap, uid_slug=uid_slug)}
    a = recs["20261201-000001-sym_run-aaaa"]
    assert sorted(a.laws) == sorted(["civil", "constitution", "L000999"]) and not a.many
    assert recs["20261201-000002-codes_free-bbbb"].laws == ["constitution"]
    assert recs["20261201-000003-codes_free-cccc"].laws == ["civil"]
    assert recs["20261201-000004-codes_judge-dddd"].laws == ["constitution"]
    docs = idx.build_indexes(list(recs.values()), smap)
    assert not {law for law, _ in docs} & {"L001444", "L000011"}
    assert smap.laws_of_params({"params": {"law_uids": ["L001444", "L000011", "x"]}}, uid_slug) == ["civil", "constitution"]
    assert smap.law_of_path("lean/L001444.lean", uid_slug) == "constitution" and smap.law_of_path("lean/L001444.lean") == "L001444"
    # without a map the uid is the key everywhere (the script then warns and `write` refuses)
    assert {x.laws[0] for x in scan.scan(r, smap) if x.run_id.endswith("bbbb")} == {"L001444"}


def test_study_laws_have_no_empty_key(tmp_path):
    smap = StageMap.load()
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-modal_label-aaaa", {"stage": "modal_label", "model": "claude-fable-5-2"},
       {"labels.jsonl": "{}\n", "units_civil.jsonl": "a\n"})
    rec = scan.scan(r, smap)[0]
    assert rec.placement.scope == "study" and rec.laws == ["civil"] and "" not in rec.laws
    r2 = tmp_path / "runs2"
    r2.mkdir()
    mk(r2, "20261201-000001-modal_label-aaaa", {"stage": "modal_label", "model": "claude-fable-5-2"}, {"labels.jsonl": "{}\n"})
    assert scan.scan(r2, smap)[0].laws == []


def _corpus(tmp_path: Path) -> Path:
    from lawlean.codes import units
    repo = tmp_path / "corpus"
    for i, (name, rel) in enumerate(units.CODES.items()):
        f = repo / "kr" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"---\n제목: {name}\n법령MST: 1\n법령ID: '00{i + 10:04d}'\n법령구분: 법률\n---\n\n# {name}\n\n##### 제1조 (목적)\n\n이 법은 시험이다.\n", encoding="utf-8")
    return repo


def test_missing_corpus_warns_and_write_fails_without_no_aliases(tmp_path, capsys):
    sc = _script()
    r = tmp_path / "runs"
    r.mkdir()
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": "codes_units"}, {"units_civil.jsonl": "a\n"})
    gone = str(tmp_path / "nowhere")
    dest = tmp_path / "exp"
    assert sc.main(["write", str(r), "--dest", str(dest), "--plain", "--corpus-repo", gone]) == 2
    err = capsys.readouterr().err
    assert "WARNING: aliases missing" in err and "refusing to write" in err and not dest.exists()
    # measure warns, reports it, and still runs
    out = tmp_path / "m"
    assert sc.main(["measure", str(r), "--out", str(out), "--plain", "--corpus-repo", gone]) == 0
    cap = capsys.readouterr()
    assert "WARNING: aliases missing" in cap.err and "WARNING: aliases missing" in cap.out
    rep = json.loads((out / "measure.json").read_text(encoding="utf-8"))
    assert rep["aliases_source"] == "missing" and "civil" in rep["aliases_missing"]
    # index.json of a deliberate --no-aliases export says so; a corpus gives source corpus
    assert sc.main(["write", str(r), "--dest", str(dest), "--plain", "--corpus-repo", gone, "--no-aliases"]) == 0
    assert json.loads((dest / "index.json").read_text(encoding="utf-8"))["aliases_source"] == "disabled"
    dest2 = tmp_path / "exp2"
    assert sc.main(["write", str(r), "--dest", str(dest2), "--plain", "--corpus-repo", str(_corpus(tmp_path))]) == 0
    doc = json.loads((dest2 / "index.json").read_text(encoding="utf-8"))
    assert doc["aliases_source"] == "corpus" and doc["aliases"]["civil"] == "L000011"
    # a partial corpus (one code file) counts as missing
    import shutil
    from lawlean.codes import units
    part = tmp_path / "part" / "kr" / units.CODES["민법"]
    part.parent.mkdir(parents=True)
    shutil.copy(_corpus(tmp_path) / "kr" / units.CODES["민법"], part)
    part = tmp_path / "part"
    assert sc.main(["write", str(r), "--dest", str(tmp_path / "exp3"), "--plain", "--corpus-repo", str(part)]) == 2
