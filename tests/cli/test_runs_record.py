# SPDX-License-Identifier: Apache-2.0
"""`lawlean-cli runs record` on fixture manifests."""
import json

from lawlean.cli.main import main
from lawlean.platform import record

WIN = "C:" + "\\" + "Users" + "\\" + "someone"
URL = "http" + "://secret-host:1/v1"
H = "a" * 64
C = "b" * 40


def manifest(rid, stage, **kw):
    m = {"schema": "lawlean.run/v1", "run_id": rid, "stage": {"id": stage, "version": 1}, "origin": "executed",
         "status": "succeeded", "created_at": "2026-12-01T10:00:00+01:00", "started_at": "2026-12-01T10:00:00+01:00",
         "ended_at": "2026-12-01T10:01:00+01:00", "host": "SECRET-HOST", "command": ["python", WIN + "\\x.py"],
         "env": {"LAWLEAN_X": "1"}, "inputs": [], "corpus": {"lock_sha256": H, "pins": [{"name": "legalize-kr", "commit": C}]},
         "params": {"path": WIN + "\\data"}, "code": {"repo": "lawlean", "commit": C, "dirty": False},
         "model": None, "outputs": [{"path": "o.jsonl", "artifact": "laws", "sha256": H, "bytes": 3}], "parent_runs": []}
    m.update(kw)
    return m


def put(out, m):
    d = out / "runs" / m["run_id"]
    d.mkdir(parents=True)
    (d / "manifest.json").write_text(json.dumps(m), encoding="utf-8")


def fixture(tmp_path):
    out = tmp_path / "out"
    r1, r2, r3 = "20261201-100000-s1-aaaa", "20261202-100000-s1-bbbb", "20261203-100000-s2-cccc"
    put(out, manifest(r1, "s1"))
    put(out, manifest(r2, "s1", external=[{"kind": "api", "id": "lawapi", "version": "2", "license": "KOGL-1"}]))
    put(out, manifest(r3, "s2", inputs=[{"type": "run", "run_id": r2, "file": "o.jsonl", "sha256": H, "artifact": "laws"},
                                         {"type": "file", "file": "gold.jsonl", "sha256": H}],
                      parent_runs=[r2], note="made in D:\\home\\me\\x",
                      model={"backend": "local", "name": "m1", "endpoint": URL, "prompt_files": []}))
    put(out, manifest("20261204-100000-s3-dddd", "s3", origin="imported", code=None, inputs=[{"type": "file", "file": "f"}]))
    (out / "runs" / "empty-dir").mkdir()
    (out / "current").mkdir()
    (out / "current" / "s1.txt").write_text(r2, encoding="utf-8")
    return out, (r1, r2, r3)


def test_record_content(tmp_path):
    out, (r1, r2, r3) = fixture(tmp_path)
    doc = record.build(out / "runs")
    assert doc["schema"] == "lawlean.record/v1" and doc["summary"]["runs"] == 4
    assert doc["corpora"][0]["name"] == "legalize-kr" and len(doc["corpora"][0]["runs"]) == 4
    assert doc["external_collections"][0]["license"] == "KOGL-1"
    kinds = {g["kind"] for g in doc["gaps"]}
    assert {"no_manifest", "input_without_hash", "model_without_prompt_hash"} <= kinds
    assert [x["run_id"] for x in doc["superseded"]] == [r1]
    assert [h["reason"] for h in doc["hand_or_agent_made"]] == ["imported"]
    assert doc["models"][0]["name"] == "m1"


def test_filters(tmp_path):
    out, (r1, r2, r3) = fixture(tmp_path)
    assert record.build(out / "runs", stage="s2")["summary"]["runs"] == 1
    assert [e["run_id"] for e in record.build(out / "runs", adopted_only=True)["runs"]] == [r2]


def test_no_host_or_paths(tmp_path):
    out, _ = fixture(tmp_path)
    doc = record.build(out / "runs")
    blob = json.dumps(doc) + record.to_markdown(doc)
    for bad in ("SECRET-HOST", "secret-host", "someone", "D:\\\\home", "LAWLEAN_X"):
        assert bad not in blob


def test_cli_writes_files(tmp_path, ws, capsys):
    out, _ = fixture(tmp_path)
    dest = tmp_path / "rec"
    assert main(["runs", "record", "--runs-dir", str(out / "runs"), "--out", str(dest)]) == 0
    assert json.loads((dest / "record.json").read_text(encoding="utf-8"))["summary"]["runs"] == 4
    assert "## 7. Gaps" in (dest / "record.md").read_text(encoding="utf-8")
    capsys.readouterr()
    assert main(["runs", "record", "--runs-dir", str(out / "runs"), "--json", "--stage", "s1"]) == 0
    assert json.loads(capsys.readouterr().out)["summary"]["runs"] == 2
