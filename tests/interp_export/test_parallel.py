# SPDX-License-Identifier: Apache-2.0
"""The interp exporter gives the same bytes for any worker count (workers=1 is the reference path)."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from lawlean.interp_export import index as idx, measure as ms, par, redact, scan, writer
from lawlean.interp_export.stagemap import StageMap

ROOT = Path(__file__).resolve().parents[2]
EMAIL = "dev" + "@" + "corp-mail.net"


def mk(root: Path, run_id: str, manifest: dict | None, files: dict) -> Path:
    d = root / run_id
    d.mkdir(parents=True)
    if manifest is not None:
        (d / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    for rel, body in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
    return d


@pytest.fixture()
def smap() -> StageMap:
    return StageMap.load()


def rows(n: int, prefix: str = "", extra: str = "") -> str:
    return "".join(json.dumps({"law_id": f"L{(i // 3) % 4 if i % 5 else i % 4}", "i": i, "t": f"{prefix}텍스트{extra}" * 4},
                              ensure_ascii=False) + "\n" for i in range(n))


@pytest.fixture()
def runs(tmp_path: Path) -> Path:
    """Invented runs: redaction cases, a file that splits by law, a multi-law SHARED run, studies, out-of-scope, binary."""
    ws = tmp_path / "ws"
    r = tmp_path / "runs"
    r.mkdir()
    leak = f"see {ws}/out/runs/x and boxone and node-7 {EMAIL}"
    mk(r, "20261201-000001-codes_units-aaaa", {"stage": "codes_units", "host": "boxone", "params": {"out": str(ws / "out")},
                                              "created_at": "2026-12-01T00:00:01"},
       {"units_all.jsonl": rows(300, extra=" " + leak), "small.md": f"note {leak}\n", "counts.json": json.dumps({"p": leak}),
        "blob.bin": b"\0\1\2binary", "pic.png": b"\x89PNG", "tab.tsv": "a\tb\n" * 50})
    mk(r, "20261201-000002-codes_units-bbbb", {"stage": "codes_units"},
       {"units_all.jsonl": rows(300, extra=" " + leak), "small.md": "same\n"})              # same split file, new run
    mk(r, "20261201-000003-codes_units-cccc", {"stage": "codes_units", "params": {"codes": ["헌법", "민법"]}},
       {"units_civil.jsonl": "a\n", "units_constitution.jsonl": "b\n", "counts.json": "{}\n"})
    mk(r, "20261201-000004-codes_judge-dddd", {"stage": "codes_judge"},
       {"judge/packets.jsonl": '{"u": "L000001.A1"}\n{"u": "L000002.A1"}\n' * 40, "rubric.md": "r\n"})     # SHARED
    mk(r, "20261201-000005-f6_noharness-eeee", {"stage": "f6_noharness", "model": "claude-fable-5-2",
                                               "inputs": [{"path": "data/legalize-kr/kr/대한민국헌법/헌법.md"}]},
       {"Constitution.lean": "def a := 1\n", "NOTES.md": "n\n", ".lake/x.olean": "zz"})
    mk(r, "20261201-000006-cannot_study-ffff", {"stage": "cannot_study"}, {"hits.jsonl": rows(80), "labels.tsv": "k\tv\n"})
    mk(r, "20261201-000007-graph-0000", {"stage": "graph"}, {"units.jsonl": "big\n" * 10})
    mk(r, "20261201-000008-mystery-1111", {"stage": "mystery"}, {"f.txt": "q"})
    mk(r, "shots", None, {"a.png": b"png"})
    return r


def sym_tree(root: Path) -> Path:
    root.mkdir()
    body = "".join(json.dumps({"key": f"L00{i % 3}.A{i}", "law": f"L00{i % 3}", "ok": True}) + "\n" for i in range(60))
    for name in ("haiku_gold", "qwen_gold", "20261210_204908"):
        d = root / name
        (d / "lean").mkdir(parents=True)
        (d / "answers.jsonl").write_text(body, encoding="utf-8")
        for k in range(5):
            (d / "lean" / f"L00{k}.lean").write_text(f"def a{k} := 1\n", encoding="utf-8")
        (d / "plan.tsv").write_text("article\tlaw\n", encoding="utf-8")
        (d / "report.json").write_text(json.dumps({"model": "claude-haiku-5-5" if "haiku" in name else "qwen4:35b"}), encoding="utf-8")
    return root


def tree_digest(root: Path) -> dict[str, str]:
    out = {}
    for dp, _, fns in os.walk(root):
        for fn in fns:
            p = Path(dp) / fn
            out[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def make_red(ws: Path) -> redact.Redactor:
    return redact.Redactor(workspace=ws, tokens=["boxone", "node-7"], own_user="nobody-here")


def run_all(tmp_path: Path, runs: Path, smap: StageMap, workers: int, tag: str, sym: Path | None = None):
    """scan (+ sym_run) -> measure -> index -> export -> post-scan with `workers`; returns (export tree, docs)."""
    ws = tmp_path / "ws"
    red = make_red(ws)
    stage = tmp_path / f"stage-{tag}"
    stage.mkdir()
    recs = scan.scan(runs, smap, None, False, red, stage, workers=workers)
    if sym:
        recs += scan.scan(sym, smap, None, False, red, stage, layout="sym_run", workers=workers)
    recs.sort(key=lambda x: (x.created, x.run_id))
    rep = ms.measure(recs, smap, 15, workers)
    docs = {f"{k[0]}/{k[1]}": v for k, v in idx.build_indexes(recs, smap, workers=workers).items()}
    studies = idx.build_study_indexes(recs, smap, workers=workers)
    dest = tmp_path / f"export-{tag}"
    dest.mkdir()
    res = writer.export(recs, smap, dest, split_bytes=900, workers=workers)
    post = redact.scan_tree(dest, make_red(ws), workers=workers)
    meta = {"measure": rep, "docs": docs, "studies": studies, "result": res.asdict(), "post": post,
            "stats": red.stats, "files": [(r.run_id, f.rel, f.sha256, f.size, f.lines, f.law, f.redacted, f.orig_sha256)
                                          for r in recs for f in r.files],
            "binary": [(r.run_id, r.binary_skipped) for r in recs]}
    return dest, json.loads(json.dumps(meta, sort_keys=True, default=str))


@pytest.mark.parametrize("workers", [2, 4])
def test_workers_give_identical_tree(tmp_path, runs, smap, workers, monkeypatch):
    # small ranges so that big files are redacted, scanned and split by several tasks
    monkeypatch.setattr(scan, "RANGE_BYTES", 700)
    monkeypatch.setattr(scan, "BATCH_BYTES", 600)
    monkeypatch.setattr(writer, "RANGE_BYTES", 800)
    monkeypatch.setattr(redact, "SCAN_RANGE_BYTES", 700)
    sym = sym_tree(tmp_path / "sym_run")
    one, m1 = run_all(tmp_path, runs, smap, 1, "w1", sym)
    many, mn = run_all(tmp_path, runs, smap, workers, f"w{workers}", sym)
    assert m1["result"]["split_files"] >= 2 and m1["post"]["finding_count"] == 0
    assert m1["stats"]["changed"] >= 3 and any(f[6] for f in m1["files"])            # redaction really happened
    assert any(f[1] == "units_all.jsonl" and f[3] > 2 * 700 for f in m1["files"])     # a file redacted in ranges
    assert any(f[5] == "*" for f in m1["files"])                                       # a SHARED file
    assert m1["binary"] and any(b[1] for b in m1["binary"])
    assert m1 == mn
    d1, dn = tree_digest(one), tree_digest(many)
    assert d1 == dn and d1
    assert not [p for p in many.rglob("*") if p.name.endswith(".tmp") or ".tmp" in p.parts or ".part" in p.name]


def test_range_redaction_equals_whole_file(tmp_path):
    red = make_red(tmp_path)
    src = tmp_path / "a.jsonl"
    body = rows(120, extra=f" boxone {EMAIL}")
    src.write_text(body, encoding="utf-8")
    whole = tmp_path / "whole"
    assert red.lines(src, whole, ".jsonl") is True
    size = src.stat().st_size
    for chunk in (61, 333, size - 1, size, size + 5):
        joined = b""
        for a, b in par.cuts(size, chunk):
            part = tmp_path / "part"
            red.lines(src, part, ".jsonl", a, b)
            joined += part.read_bytes()
        assert joined == whole.read_bytes()
        got = [ln for a, b in par.cuts(size, chunk) for ln in par.range_lines(src, a, b)]
        assert b"".join(got) == src.read_bytes()


def test_post_scan_line_numbers_across_ranges(tmp_path, monkeypatch):
    tree = tmp_path / "t"
    tree.mkdir()
    lines = [f"row {i}\n" for i in range(400)]
    lines[7] += f"contact {EMAIL}\n"
    lines[390] = f"host boxone here\n"
    (tree / "big.txt").write_text("".join(lines), encoding="utf-8")
    (tree / "small.txt").write_text("ok\n", encoding="utf-8")
    red = make_red(tmp_path)
    one = redact.scan_tree(tree, red, workers=1)
    monkeypatch.setattr(redact, "SCAN_RANGE_BYTES", 300)
    many = redact.scan_tree(tree, red, workers=3)
    assert one == many and one["finding_count"] == 2
    assert [(f["line"], f["kind"]) for f in one["findings"]] == [(9, "email"), (392, "host-token")]
    capped = redact.scan_tree(tree, red, limit=1, workers=3)
    assert capped["finding_count"] == 2 and len(capped["findings"]) == 1


def test_blob_writes_are_atomic_and_idempotent(tmp_path):
    src = tmp_path / "s"
    src.write_bytes(b"x" * 3_000_000)
    dst = tmp_path / "blobs" / "ab" / "abcd"
    par.atomic_copy(src, dst)
    par.atomic_copy(src, dst)                                  # a second writer of the same blob: no error, no leftovers
    assert dst.read_bytes() == src.read_bytes()
    assert [p.name for p in dst.parent.iterdir()] == ["abcd"]
    tmp = dst.parent / "t"
    tmp.write_bytes(b"other")
    par.publish(tmp, dst)                                      # existing blob stays, the temp file is dropped
    assert dst.read_bytes() == src.read_bytes() and not tmp.exists()


def _deep_json_run(root: Path) -> None:
    mk(root, "20261201-000001-codes_units-aaaa", {"stage": "codes_units"}, {"ok.md": "fine\n"})
    mk(root, "20261201-000002-codes_units-bbbb", {"stage": "codes_units"},
       {"deep.json": "[" * 200000 + "]" * 200000, "also.md": "x\n"})


@pytest.mark.parametrize("workers", [1, 3])
def test_worker_error_names_the_run(tmp_path, smap, workers):
    r = tmp_path / "runs"
    r.mkdir()
    _deep_json_run(r)
    stage = tmp_path / "stage"
    stage.mkdir()
    with pytest.raises(par.WorkerError) as ei:
        scan.scan(r, smap, None, False, make_red(tmp_path), stage, workers=workers)
    assert "20261201-000002-codes_units-bbbb" in str(ei.value) and "deep.json" in str(ei.value)


def test_cli_worker_error_exit_and_message(tmp_path):
    r = tmp_path / "runs"
    r.mkdir()
    _deep_json_run(r)
    env = {**os.environ, "PYTHONUTF8": "1", "LAWLEAN_WORKSPACE": str(tmp_path)}
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "interp_export.py"), "measure", str(r), "--out", str(tmp_path / "o"),
                        "--plain", "--workers", "2"], capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(ROOT))
    assert p.returncode == 1 and "20261201-000002-codes_units-bbbb" in p.stderr and "FAILED" in p.stderr


def test_cli_write_identical_for_workers(tmp_path, runs):
    env = {**os.environ, "PYTHONUTF8": "1", "LAWLEAN_WORKSPACE": str(tmp_path / "ws")}
    (tmp_path / "ws").mkdir()
    digests = []
    for w in ("1", "3"):
        dest = tmp_path / f"d{w}"
        p = subprocess.run([sys.executable, str(ROOT / "scripts" / "interp_export.py"), "write", str(runs), "--dest", str(dest),
                            "--plain", "--no-aliases", "--workers", w, "--split-bytes", "900"], capture_output=True, text=True, encoding="utf-8",
                           env=env, cwd=str(ROOT))
        assert p.returncode == 0, p.stderr[-2000:]
        digests.append(tree_digest(dest))
    assert digests[0] == digests[1] and digests[0]


def test_dry_run_same_counts_and_writes_nothing(tmp_path, runs, smap, monkeypatch):
    monkeypatch.setattr(writer, "RANGE_BYTES", 800)
    recs = scan.scan(runs, smap)
    a = writer.export(recs, smap, tmp_path / "(dry)", dry=True, split_bytes=900, workers=1)
    b = writer.export(recs, smap, tmp_path / "(dry)", dry=True, split_bytes=900, workers=3)
    assert a.asdict() == b.asdict() and not (tmp_path / "(dry)").exists()


def test_atomic_copy_mode_matches_plain_open_and_tmpdir_is_used(tmp_path):
    src = tmp_path / "s"
    src.write_bytes(b"abc")
    ref = tmp_path / "ref"
    ref.write_bytes(b"abc")
    dst = tmp_path / "blobs" / "ab" / "abcd"
    scratch = tmp_path / "blobs" / ".tmp"
    par.atomic_copy(src, dst, tmpdir=scratch)
    assert (dst.stat().st_mode & 0o777) == (ref.stat().st_mode & 0o777)      # umask default, not mkstemp 0600
    assert [p.name for p in dst.parent.iterdir()] == ["abcd"] and list(scratch.iterdir()) == []


def test_dry_run_split_creates_no_temp_files(tmp_path, runs, smap, monkeypatch):
    import tempfile
    monkeypatch.setattr(writer, "RANGE_BYTES", 800)
    made = []
    real = tempfile.mkdtemp
    monkeypatch.setattr(tempfile, "mkdtemp", lambda *a, **k: made.append(1) or real(*a, **k))
    recs = scan.scan(runs, smap)
    writer.export(recs, smap, tmp_path / "(dry)", dry=True, split_bytes=900, workers=3)
    assert not made and not (tmp_path / "(dry)").exists()


def _placement_runs(root: Path) -> Path:
    """The lane VQ trees: a many-law run, a sniff-only many-law run, a six-code SHARED run, uid and slug spellings of one law."""
    root.mkdir()
    n = 12
    files: dict = {f"lean/L{i:06d}.lean": f"def x{i} := {i}\n" for i in range(1, n + 1)}
    files.update({f"lean/L{i:06d}.json": "{}\n" for i in (1, 2)})
    files["answers.jsonl"] = "".join(json.dumps({"law_id": f"L{i:06d}", "unit_id": f"L{i:06d}.A1"}) + "\n" for i in range(1, n + 1))
    files["batches/msgbatch_a.jsonl"] = '{"unit_id": "L000001.A1"}\n' * 3
    files["plan.tsv"] = "a\tb\n"
    files["huge.txt"] = b"x" * 5000
    mk(root, "20261201-000001-sym_run-aaaa", {"stage": "sym_run", "model": "claude-haiku-4"}, files)
    mk(root, "20261201-000002-codes_judge-bbbb", {"stage": "codes_judge"},
       {f"judge/p{i}.jsonl": json.dumps({"u": f"L{i:06d}.A1"}) + "\n" for i in range(1, 12)})
    slugs = ["civil", "commercial", "criminal", "constitution", "civil_procedure", "criminal_procedure"]
    mk(root, "20261201-000003-codes_units-cccc", {"stage": "codes_units", "params": {"codes": ["민법"]}},
       {**{f"units_{s}.jsonl": "a\n" for s in slugs}, "counts.json": "{}\n", "big.bin.txt": "z" * 4000})
    mk(root, "20261201-000004-sym_run-dddd", {"stage": "sym_run", "model": "claude-haiku-4"},
       {"lean/L001444.lean": "def a := 1\n", "lean/L000011.json": "{}\n", "answers.jsonl": "{}\n"})
    mk(root, "20261201-000005-codes_free-eeee", {"stage": "codes_free", "params": {"law_uid": "L001444"}}, {"a.jsonl": "{}\n"})
    mk(root, "20261201-000006-codes_free-ffff", {"stage": "codes_free", "inputs": ["L000011"]}, {"a.jsonl": "{}\n"})
    mk(root, "20261201-000007-codes_judge-gggg", {"stage": "codes_judge"}, {"j.jsonl": '{"u": "L001444.A1"}\n' * 3})
    mk(root, "20261201-000008-codes_free-hhhh", {"stage": "codes_free", "params": {"law_uids": ["L001444", "L000011"]}},
       {"a.jsonl": '{"u": "L000099.A1"}\n'})
    caps = [f"L{i:06d}" for i in range(101, 109)]
    mk(root, "20261201-000009-codes_free-iiii", {"stage": "codes_free", "params": {"law_uids": caps}},
       {"a.jsonl": '{"u": "L000109.A1"}\n'})
    return root


@pytest.mark.parametrize("workers", [4])
def test_placement_trees_identical_for_workers(tmp_path, smap, workers, monkeypatch):
    monkeypatch.setattr(scan, "BATCH_BYTES", 300)
    smap.doc["unit_id_sniff"] = {**smap.doc["unit_id_sniff"], "max_bytes": 1000}
    runs_ = _placement_runs(tmp_path / "runs")
    uid_slug = {"L001444": "constitution", "L000011": "civil"}
    out = {}
    for w in (1, workers):
        recs = scan.scan(runs_, smap, uid_slug=uid_slug, workers=w)
        dest = tmp_path / f"exp{w}"
        dest.mkdir()
        writer.export(recs, smap, dest, workers=w)
        out[w] = (tree_digest(dest), [(r.run_id, r.many, r.law_count, r.laws, [(f.rel, f.sha256, f.law) for f in r.files]) for r in recs])
    assert out[1] == out[workers]
    by = {r[0]: r for r in out[1][1]}
    assert by["20261201-000001-sym_run-aaaa"][1] and by["20261201-000001-sym_run-aaaa"][3][-1] == "_run"      # many-law
    assert by["20261201-000002-codes_judge-bbbb"][3] == ["_run"]                                                # sniff-only many
    assert not by["20261201-000003-codes_units-cccc"][1] and any(f[2] == "*" for f in by["20261201-000003-codes_units-cccc"][4])
    assert by["20261201-000005-codes_free-eeee"][3] == ["constitution"] and by["20261201-000007-codes_judge-gggg"][3] == ["constitution"]
    assert sorted(by["20261201-000004-sym_run-dddd"][3]) == ["civil", "constitution"]
    # a manifest naming 2..cap laws still sniffs; the sniffed laws join the run (as in VQ) and count toward the many-law cap
    assert by["20261201-000008-codes_free-hhhh"][3] == ["L000099", "civil", "constitution"]
    r9 = by["20261201-000009-codes_free-iiii"]
    assert r9[1] and r9[2] == 9 and r9[3] == ["_run"]
