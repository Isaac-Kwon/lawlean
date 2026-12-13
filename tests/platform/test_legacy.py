# SPDX-License-Identifier: Apache-2.0
import json

from lawlean.platform import config, legacy, pins, runs


def test_pipeline_out_is_referenced_not_moved(isolated):
    src = isolated / "lawlean" / "out"
    (src / "parsed").mkdir(parents=True)
    (src / "laws.jsonl").write_bytes(b"{}\n")
    (src / "parsed" / "L1.json").write_bytes(b"{}")
    cfg = config.load()
    r = legacy.import_pipeline_out(cfg, say=lambda s: None)
    assert r.dir == cfg.out / "legacy" / pins.pinned_at().replace("-", "")
    assert (src / "laws.jsonl").is_file()
    store = runs.Store(cfg.out, cfg.workspace)
    got = store.get(r.id)
    assert got.path(got.outputs("laws")[0]) == src / "laws.jsonl"
    assert legacy.import_pipeline_out(cfg, say=lambda s: None).id == r.id


def test_q1_import_blocks_non_pin_runs(isolated):
    cfg = config.load()
    good = pins.pinned()["ordinance-kr"]
    for rid, head in (("20261212-000000-q1-dates-aaaa", "e" * 40), ("20261212-000001-q1-dates-bbbb", good)):
        d = cfg.out / "runs" / rid
        d.mkdir(parents=True)
        (d / "law_dates.jsonl").write_bytes(b"{}\n")
        (d / "manifest.json").write_text(json.dumps({
            "schema": "lawlean.run/v1", "run_id": rid, "stage": "q1-dates", "status": "ok",
            "started": "2026-12-12T00:00:00", "finished": "2026-12-12T00:00:01", "inputs": [],
            "corpus_pins": {"ordinance-kr": {"head": head}}, "corpus_lock_sha256": "0" * 64,
            "params": {}, "code_commit": "a" * 40, "outputs": [{"file": "law_dates.jsonl", "sha256": "0" * 64}],
        }), encoding="utf-8")
    bad, ok = legacy.import_q1(cfg, say=lambda s: None)
    store = runs.Store(cfg.out, cfg.workspace)
    assert {r.id for r in store.all()} == {bad.id, ok.id}
    assert store.adoption_problem(store.get(bad.id), pins.pinned()).startswith(runs.NO_ADOPT)
    assert store.adoption_problem(store.get(ok.id), pins.pinned()) is None
    assert legacy.import_q1(cfg, say=lambda s: None) == []
