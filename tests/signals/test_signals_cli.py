# SPDX-License-Identifier: Apache-2.0
"""The CLI face of the signal stages: commands, help, form options, place in `pipeline official`, skip messages, the script."""
import json
import subprocess
import sys
from pathlib import Path

import pytest
import signals_world as sw

from lawlean.cli import schema
from lawlean.cli.main import main
from lawlean.signals import registry

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("item", registry.ITEMS, ids=lambda i: i.command)
def test_help_and_form_options(item, capsys):
    with pytest.raises(SystemExit) as e:
        main(["analysis", item.command, "--help"])
    assert e.value.code == 0
    out = capsys.readouterr().out
    cmd = schema.find("analysis", item.command)
    names = {o.name for o in cmd.options}
    assert {*registry.COMMON, *item.params} <= names
    for p in item.params:
        assert "--" + p.replace("_", "-") in out
    assert cmd.summary_ko == item.summary_ko and cmd.description_ko
    assert all(o.help_ko for o in cmd.options if o.name in (*registry.COMMON, *item.params))


def test_run_options_choose_runs():
    opts = {o.name: o for o in schema.find("analysis", "signal-validation").options}
    assert opts["interp_index"].provider == "runs" and opts["interp_index"].provider_args == {"stage": "official_interp_index"}
    assert opts["complexity"].provider == "runs" and opts["years"].type == "integer" and opts["reps"].type == "integer"


def test_pipeline_official_runs_the_items_after_what_they_read():
    steps = schema.PIPELINES["official"][1]
    for i in registry.ITEMS:
        assert i.stage in steps
        assert steps.index("official_interp_index") < steps.index(i.stage)
        assert steps.index("official_term_conflicts") < steps.index(i.stage)


def test_skip_messages(tmp_path):
    data = tmp_path / "data"
    (data / "collection" / "lawgo-api").mkdir(parents=True)
    assert "no signal runs" in registry.skip_reason(data, "official_signal_validation", {})
    assert "interpretation-index" in registry.skip_reason(data, "official_interp_cases", {})
    runs = tmp_path / "out" / "runs"
    (runs / "cx").mkdir(parents=True)
    (tmp_path / "out" / "current").mkdir()
    (tmp_path / "out" / "current" / "tool_analysis_survey_complexity.txt").write_text("cx", encoding="utf-8")
    assert "no outside evidence" in registry.skip_reason(data, "official_signal_validation", {})
    (runs / "ix").mkdir()
    (tmp_path / "out" / "current" / "official_interp_index.txt").write_text("ix", encoding="utf-8")
    assert registry.skip_reason(data, "official_signal_validation", {}) is None
    assert registry.skip_reason(data, "official_interp_cases", {}) is None
    assert registry.skip_reason(data, "official_interp_index", {}) is None            # not an item of this registry


def test_script_runs_end_to_end_and_writes_a_manifest_free_dest(tmp_path):
    w = sw.world(tmp_path / "w")
    dest = tmp_path / "dest"
    cmd = [sys.executable, str(ROOT / "scripts" / "signals_check.py"), "--item", "validation", "--graph", str(w["graph"]),
           "--cache", str(w["cache"]), "--data", str(tmp_path / "data"), "--dest", str(dest), "--plain", "--reps", "20",
           "--complexity", str(w["runs"] / "run-cx"), "--interp-index", str(w["runs"] / "run-ix"),
           "--delegation-scope", str(w["runs"] / "run-ds")]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=str(tmp_path),
                         env={**__import__("os").environ, "PYTHONUTF8": "1", "LAWLEAN_WORKSPACE": str(w["root"])})
    assert out.returncode == 0, out.stderr[-2000:]
    summary = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
    assert summary["counts"]["pairs"] > 0 and {s["input"] for s in summary["skipped"]} >= {"boilerplate", "verify", "hist_n1"}
