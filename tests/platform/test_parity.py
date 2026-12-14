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
