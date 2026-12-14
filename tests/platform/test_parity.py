# SPDX-License-Identifier: Apache-2.0
"""P5.13: every option of every script is a parameter of its command or declared managed (lawlean/platform/parity.py)."""
from __future__ import annotations

import pytest

from lawlean.cli import schema
from lawlean.platform import parity, stages


@pytest.fixture(scope="module")
def table():
    return parity.table()          # reads the argparse definitions in a fresh interpreter; touches no workspace folder


def test_no_gaps(table):
    rows, problems = table
    assert not problems, "\n".join(problems)
    assert rows and all(r["status"] in ("exposed", "managed") for r in rows)


def test_every_command_with_a_script_is_in_the_table(table):
    rows, _ = table
    have = {r["command"] for r in rows}
    want = {c.id for c in schema.commands() if c.kind != "native" and c.id != "export.precedent"}
    assert want <= have, sorted(want - have)


def test_new_script_option_is_a_gap():
    stage = stages.get("lawgo_collect_all")
    spec = {"options": [{"flags": ["--brand-new"], "dest": "brand_new", "type": "bool", "multiple": False,
                         "positional": False, "choices": None}], "subcommands": {}}
    _, problems = parity.stage_rows(stage, spec)
    assert any("--brand-new" in p and "neither a parameter nor declared managed" in p for p in problems)


def test_stale_managed_declaration_is_found():
    stage = stages.get("lawgo_collect_all")
    _, problems = parity.stage_rows(stage, {"options": [], "subcommands": {}})
    assert any("--workspace is declared managed but the script has no such option" in p for p in problems)


def test_exposed_parameter_with_the_wrong_type_is_found():
    stage = stages.get("lawgo_collect_all")
    spec = {"options": [{"flags": ["--workers"], "dest": "workers", "type": "str", "multiple": True,
                         "positional": False, "choices": None}], "subcommands": {}}
    _, problems = parity.stage_rows(stage, spec)
    assert any("does not match --workers" in p for p in problems)


def test_stopping_parameters_leave_a_summary_and_need_no_secret():
    stage = stages.get("lawgo_collect_all")
    assert parity.secrets_needed(stage, {"dry_run": True}) == ()
    assert parity.secrets_needed(stage, {"list": True}) == ()
    assert parity.secrets_needed(stage, {"probe": True}) == ("LAWGO_OC",)
    assert parity.secrets_needed(stages.get("01c_ccourt"), {"mode": "import"}) == ()
    doc = parity.summary(stage.id, {"list": True}, parity.stopped_by(stage.id, {"list": True}))
    assert doc["stopped_by"] == ["list"] and doc["what"]


def test_stop_parameters_exist_on_their_stage():
    for sid, stops in parity.STOPS.items():
        assert set(stops) <= set(stages.get(sid).params), sid


def test_expand_command_count_many_and_bool(tmp_path):
    from lawlean.platform import config, executor
    (tmp_path / "ws" / "data" / "legalize-kr").mkdir(parents=True)
    cfg = config.load(tmp_path / "ws")
    st = stages.get("lawgo_collect_all")
    argv = executor.expand_command(cfg, st, {"retry_failed": ["refused", "empty"], "list": True, "plain": True,
                                             "glyphs": "ascii"}, tmp_path)
    assert argv[argv.index("--retry-failed") + 1:argv.index("--retry-failed") + 3] == ["refused", "empty"]
    assert argv.count("--retry-failed") == 1 and "--list" in argv and "--plain" in argv and argv[argv.index("--glyphs") + 1] == "ascii"
    argv = executor.expand_command(cfg, stages.get("01_enumerate"), {"verbose": 2}, tmp_path)
    assert argv.count("--verbose") == 2


def test_many_expands_to_one_flag_with_all_values_and_empty_gives_none(tmp_path):
    from lawlean.platform import config, executor
    (tmp_path / "ws").mkdir()
    cfg = config.load(tmp_path / "ws")
    st = stages.get("lawgo_collect_all")
    argv = executor.expand_command(cfg, st, {"retry_failed": ["a", "b", "c"]}, tmp_path)
    i = argv.index("--retry-failed")
    assert argv[i:i + 4] == ["--retry-failed", "a", "b", "c"] and argv.count("--retry-failed") == 1
    assert "--retry-failed" not in executor.expand_command(cfg, st, {"retry_failed": []}, tmp_path)
    assert "--retry-failed" not in executor.expand_command(cfg, st, {}, tmp_path)


def test_count_expands_to_repeated_flags_and_zero_gives_none(tmp_path):
    from lawlean.platform import config, executor
    (tmp_path / "ws" / "data" / "legalize-kr").mkdir(parents=True)
    cfg = config.load(tmp_path / "ws")
    st = stages.get("01_enumerate")
    for n in (1, 3):
        assert executor.expand_command(cfg, st, {"verbose": n}, tmp_path).count("--verbose") == n
    assert "--verbose" not in executor.expand_command(cfg, st, {"verbose": 0}, tmp_path)


def _stage_run(isolated, monkeypatch, params, writes=None):
    from lawlean.platform import config, executor, pins, runs
    cfg = config.load(isolated)
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]} for n in sorted(names)])

    def fake_spawn(stage, argv, env, work, log_path, echo):       # the script is not started
        for rel, text in (writes or {}).items():
            (work / rel).write_text(text, encoding="utf-8")
        return 0

    monkeypatch.setattr(executor, "_spawn", fake_spawn)
    run = executor.execute(cfg, "lawgo_collect_all", params)
    return cfg, runs.Store(cfg.out, cfg.workspace), run


def test_stop_run_writes_summary_skips_output_check_and_is_not_adopted(isolated, monkeypatch):
    cfg, store, run = _stage_run(isolated, monkeypatch, {"dry_run": True})      # no key set: a dry run needs none
    assert run.status == "succeeded", run.m.get("error")
    doc = __import__("json").loads((run.dir / "summary.json").read_text(encoding="utf-8"))
    assert doc["stopped_by"] == ["dry_run"] and doc["stage"] == "lawgo_collect_all" and doc["what"]
    assert any(o["path"] == "summary.json" for o in run.m["outputs"])
    assert not store.pointer("lawgo_collect_all").is_file()                      # out/current is unchanged
    assert store.adoption_problem(run, {}) is not None


def test_run_without_stop_still_fails_on_missing_outputs(isolated, monkeypatch):
    monkeypatch.setenv("LAWGO_OC", "x")
    _, store, run = _stage_run(isolated, monkeypatch, {})
    assert run.status == "failed" and "missing outputs" in run.m["error"]["message"]
    assert not store.pointer("lawgo_collect_all").is_file()
