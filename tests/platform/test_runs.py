# SPDX-License-Identifier: Apache-2.0
import json

import pytest

from lawlean.platform import config, pins, runs


def make(out, stage="01_enumerate", **kw):
    return runs.create(out, stage, code={"repo": "lawlean", "commit": "a" * 40, "dirty": False},
                       corpus={"lock_sha256": "0" * 64, "pins": []}, **kw)


def test_run_id_and_manifest_validates(tmp_path):
    r = make(tmp_path / "out")
    assert r.id[16:-5] == "01_enumerate"
    assert runs.validate(json.loads((r.dir / "manifest.json").read_text(encoding="utf-8"))) == []
    assert b"\r" not in (r.dir / "manifest.json").read_bytes()


def test_examples_validate():
    for p in (config.repo_root() / "schemas" / "examples").glob("run.*.json"):
        assert runs.validate(json.loads(p.read_text(encoding="utf-8"))) == []


def test_parent_runs_rule(tmp_path):
    r = make(tmp_path / "out")
    r.m["parent_runs"] = [r.id]
    with pytest.raises(runs.RunError, match="parent_runs"):
        r.save()


def test_status_transitions_and_failed_run(tmp_path):
    r = make(tmp_path / "out")
    r.set_status("running")
    r.set_status("failed", {"message": "boom", "exit_code": 1})
    assert r.m["ended_at"] and r.m["error"]["exit_code"] == 1
    with pytest.raises(runs.RunError):
        r.set_status("succeeded")


def test_stale_running_run_is_interrupted(tmp_path):
    out = tmp_path / "out"
    r = make(out)
    r.set_status("running")
    store = runs.Store(out, tmp_path)
    lock = runs.Lock(r.dir / ".lock")
    assert lock.acquire()
    assert not runs.Lock(r.dir / ".lock").acquire()
    assert store.mark_interrupted() == []
    lock.release()
    assert store.mark_interrupted() == [r.id]
    assert store.get(r.id).status == "interrupted"


def test_hashes(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    (d / "b.jsonl").write_bytes(b"{}\n{}\n")
    (d / "a.txt").write_bytes(b"x")
    f = runs.describe(d / "b.jsonl", "d/b.jsonl", "units")
    assert f["rows"] == 2 and f["bytes"] == 6
    whole = runs.describe(d, "d", "parsed_docs")
    want = f"{runs.sha256_bytes(b'x')}  a.txt\n{f['sha256']}  b.jsonl\n"
    assert whole["path"] == "d/" and whole["files"] == 2
    assert whole["sha256"] == runs.sha256_bytes(want.encode())


def test_adopt_refuses_wrong_pin_and_unfinished(tmp_path):
    out = tmp_path / "out"
    store = runs.Store(out, tmp_path)
    good = {"legalize-kr": "b" * 40}
    r = make(out)
    with pytest.raises(runs.RunError, match="status"):
        store.adopt(r, good)
    r.set_status("running")
    r.set_status("succeeded")
    r.m["corpus"]["pins"] = [{"name": "legalize-kr", "commit": "c" * 40}]
    with pytest.raises(runs.RunError, match="pinned"):
        store.adopt(r, good)
    r.m["corpus"]["pins"] = [{"name": "legalize-kr", "commit": "b" * 40}]
    r.save()
    store.adopt(r, good)
    assert store.current("01_enumerate").id == r.id
    assert store.pointer("01_enumerate").read_bytes() == (r.id + "\n").encode()


def test_pin_check_fails_on_fake_lock(isolated, tmp_path, monkeypatch):
    lock = tmp_path / "corpus.lock.json"
    lock.write_text(json.dumps({"corpora": [{"name": "legalize-kr", "commit": "f" * 40}]}), encoding="utf-8")
    monkeypatch.setattr(pins, "lock_path", lambda: lock)
    with pytest.raises(pins.PinError, match="pin_mismatch"):
        pins.verify(config.load(), {"legalize-kr"})
    with pytest.raises(pins.PinError, match="no pin"):
        pins.verify(config.load(), {"precedent-kr"})
