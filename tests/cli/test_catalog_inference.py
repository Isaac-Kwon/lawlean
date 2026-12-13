# SPDX-License-Identifier: Apache-2.0
"""Older manifests (stage as a plain string, no stage.id) are found by the run catalog and the choices."""
import json

import pytest

from lawlean.cli import groups, providers
from lawlean.cli.main import job_requests
from lawlean.platform import config, executor, runs
from lawlean.quality import runio


def old_manifest(ws, run_id, stage, command=None, outputs=("edges.jsonl", "law_edges.csv"), **extra):
    d = ws / "out" / "runs" / run_id
    d.mkdir(parents=True)
    for o in outputs:
        (d / o).parent.mkdir(parents=True, exist_ok=True)
        (d / o).write_text("x\n", encoding="utf-8")
    m = {"schema": "lawlean.run/v1", "run_id": run_id, "stage": stage, "status": "ok",
         "updated": "2026-12-13T12:49:27+01:00", "code_commit": "abc", "model": "",
         "params": {"command": command} if command else {}, "inputs": [{"file": "laws.jsonl", "sha256": "0"}],
         "corpus_lock_sha256": "1", "outputs": [{"file": o, "sha256": "2"} for o in outputs], **extra}
    (d / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    return d


def store(ws):
    return runs.Store(config.load().out, ws)


def test_stage_is_inferred_from_the_script_first(ws):
    old_manifest(ws, "20261213-124225-graph-g74a", "graph", "scripts/02_build_graph.py --out X --no-tui")
    r = store(ws).get("20261213-124225-graph-g74a")
    assert r.stage == "02_build_graph" and r.m["stage"]["inferred"] == "script"
    assert r.status == "succeeded" and r.inferred
    assert {o["artifact"] for o in r.m["outputs"]} >= {"edges", "law_graph"}
    with pytest.raises(runs.RunError):
        r.save()                                   # the file is never rewritten


def test_stage_from_name_alias_and_run_id_suffix(ws):
    old_manifest(ws, "20261213-124936-analyses-g74b", "analyses")
    r = store(ws).get("g74b")
    assert (r.stage, r.m["stage"]["inferred"]) == ("03_analyses", "stage-name")
    old_manifest(ws, "20261213-130000-nothing-known-aaaa", "something-else")
    assert store(ws).get("aaaa").m["stage"]["inferred"] == "as-written"
    d = old_manifest(ws, "20261213-130100-graph-bbbb", None)
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    m["stage"] = {}
    (d / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    assert store(ws).get("bbbb").m["stage"]["inferred"] == "run-id"


def test_old_run_is_listed_by_choices_and_accepted_as_input_run(ws, capsys):
    old_manifest(ws, "20261213-124225-graph-g74a", "graph", "scripts/02_build_graph.py --out X")
    providers._cache.clear()
    cfg = config.load()
    res = groups.resolve_choices(cfg, "analysis", "analyses", "input_run")
    assert "20261213-124225-graph-g74a" in [i["value"] for i in res["items"]]
    [body] = job_requests(cfg, "03_analyses", {}, ["20261213-124225-graph-g74a"])
    assert body["inputs"]["edges"] == "20261213-124225-graph-g74a"
    with pytest.raises(runs.RunError):
        store(ws).get("20261213-999999-graph-zzzz")


def test_an_inferred_run_is_not_adopted(ws):
    old_manifest(ws, "20261213-124225-graph-g74a", "graph", "scripts/02_build_graph.py --out X")
    from lawlean.platform import pins
    r = store(ws).get("g74a")
    assert "outside the executor" in store(ws).adoption_problem(r, pins.pinned())


def test_a_script_run_alone_writes_its_stage_id(ws, monkeypatch):
    monkeypatch.setattr(runio, "workspace", lambda: ws)
    with runio.Run("q1-dates", params={"x": 1}) as run:
        (run.dir / "out.txt").write_text("a", encoding="utf-8")
    m = json.loads((run.dir / "manifest.json").read_text(encoding="utf-8"))
    assert m["stage_id"] == "q1-dates"
    providers._cache.clear()
    r = store(ws).get(run.run_id)
    assert r.m["stage"]["inferred"] == "stage_id" and r.stage == "q1-dates"
