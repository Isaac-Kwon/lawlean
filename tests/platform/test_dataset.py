# SPDX-License-Identifier: Apache-2.0
"""The daemon's dataset cache, and collecting outputs while another handle holds a work file."""
import hashlib
import threading

from daemon_util import Daemon, make_corpus
from lawlean.export import build
from lawlean.platform import config, executor, pins, runs, stages


def test_tree_key_covers_what_changes_the_output(tmp_path, monkeypatch):
    base = build.tree_key(["r1", "r2"], "c1", tmp_path)
    assert base == build.tree_key(["r1", "r2"], "c1", tmp_path)
    others = [build.tree_key(["r1", "r3"], "c1", tmp_path), build.tree_key(["r1", "r2"], "c2", tmp_path),
              build.tree_key(["r1", "r2"], "c1", tmp_path / "other"), build.tree_key(["r1", "r2"], "c1", None)]
    monkeypatch.setattr(build, "SCHEMA", "lawlean.export/v3")
    others.append(build.tree_key(["r1", "r2"], "c1", tmp_path))
    monkeypatch.undo()
    monkeypatch.setattr(build, "_code_hash", lambda: "edited")
    others.append(build.tree_key(["r1", "r2"], "c1", tmp_path))
    assert base not in others and len(set(others)) == len(others)


def test_daemon_ignores_a_tree_keyed_by_run_ids_only(isolated, monkeypatch):
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]}
                                                             for n in sorted(names)])
    make_corpus(isolated)
    cfg = config.load()
    done = [executor.execute(cfg, s) for s in ("01_enumerate", "02_build_graph")]
    old = cfg.out / "cache" / "dataset" / hashlib.sha256("|".join(r.id for r in done).encode()).hexdigest()[:16]
    old.mkdir(parents=True)
    (old / "export.json").write_text('{"schema": "lawlean.export/v1"}', encoding="utf-8")
    daemon = Daemon()
    client = daemon.start()
    try:
        assert client.get("/v1/dataset/export.json")["schema"] == build.SCHEMA
    finally:
        daemon.stop()
    [tree] = [p for p in old.parent.iterdir() if p != old]
    assert list((tree / "source").rglob("*.md"))


def test_collect_waits_for_a_reader_of_an_output(tmp_path):
    stage = stages.get("13_sym_run")
    work, run_dir = tmp_path / "work", tmp_path / "run"
    run_dir.mkdir()
    for o in stage.outputs:
        for rel in o.paths():
            p = work / rel.rstrip("/")
            if rel.endswith("/"):
                p.mkdir(parents=True, exist_ok=True)
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"article\\tlaw\\tgroup\\n")
    reader = (work / stages.SYM / "plan.tsv").open("rb")          # as the daemon does to count progress
    timer = threading.Timer(0.5, reader.close)
    timer.start()
    try:
        run = runs.Run(run_dir, {}, run_dir)
        assert executor._collect(stage, run, work) == []
    finally:
        timer.cancel()
        reader.close()
    assert (run_dir / "plan.tsv").is_file()
