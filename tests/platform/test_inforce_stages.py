# SPDX-License-Identifier: Apache-2.0
"""collection inforce-list|inforce-fetch|inforce-convert: the key check, the run directories and the dry run."""
import json

import pytest

from lawlean.cli import schema
from lawlean.platform import config, executor, parity, stages


def test_commands_and_secret():
    for name in ("inforce-list", "inforce-fetch", "inforce-convert"):
        assert schema.find("collection", name).kind == "stage"
    for name in ("inforce-fetch", "inforce-convert"):
        assert schema.find("collection", name).option("list_run").provider == "runs"
    fetch = stages.get("inforce_fetch")
    assert parity.secrets_needed(fetch, {}) == ("LAWGO_OC",)
    assert parity.secrets_needed(fetch, {"dry_run": True}) == ()


def test_fetch_needs_the_key_before_a_run_is_created(isolated, monkeypatch):
    monkeypatch.delenv("LAWGO_OC", raising=False)
    cfg = config.load()
    with pytest.raises(executor.StageError, match="LAWGO_OC"):
        executor.prepare(cfg, "inforce_fetch", {})
    assert not list((cfg.out / "runs").glob("*"))


def test_argv_names_the_workspace_and_the_list_run(isolated):
    cfg = config.load()
    run = cfg.out / "runs" / "20260101-000000-inforce_list-abcd"
    run.mkdir(parents=True)
    stage = stages.get("inforce_convert")
    argv = executor.expand_command(cfg, stage, {"list_run": run.name}, isolated / "work")
    assert argv[argv.index("--list-run") + 1].replace("\\", "/") == run.as_posix()
    assert argv[argv.index("--overlay") + 1].endswith("/collection/inforce-20261209")
    assert "--list-run" not in executor.expand_command(cfg, stage, {}, isolated / "work")


def test_fetch_dry_run_and_convert_as_stages(isolated, monkeypatch):
    monkeypatch.delenv("LAWGO_OC", raising=False)
    cfg = config.load()
    listed = cfg.out / "runs" / "20260101-000000-inforce_list-abcd"
    listed.mkdir(parents=True)
    rec = {"uid": "L000123", "law_id": "000123", "title": "T", "file": "kr/t/law.md", "pinned_mst": "99",
           "pinned_effective": "20270101", "mst": "77", "ef": "20260601", "need_overlay": True, "multi_ef": []}
    (listed / "inforce.jsonl").write_text(json.dumps(rec) + "\n", encoding="utf-8")
    monkeypatch.setattr(executor.pins, "verify", lambda *a, **k: [])     # no corpus checkout in this workspace

    dry = executor.execute(cfg, "inforce_fetch", {"dry_run": True})
    assert dry.status == "succeeded", dry.m
    assert json.loads((dry.dir / "summary.json").read_text(encoding="utf-8"))["stopped_by"] == ["dry_run"]
    assert (cfg.data / "collection" / "inforce-20261209" / "requests.jsonl").is_file()

    done = executor.execute(cfg, "inforce_convert", {"list_run": listed.name})
    assert done.status == "succeeded", done.m
    got = json.loads((done.dir / "inforce_convert.json").read_text(encoding="utf-8"))
    assert got["version_list_run"] == listed.name and got["missing"] == ["77-20260601"]
