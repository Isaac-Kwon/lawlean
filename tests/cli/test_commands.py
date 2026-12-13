# SPDX-License-Identifier: Apache-2.0
"""Execution of schema commands, long lists, providers on a fake workspace, completion and old script lines."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from lawlean.cli import groups, providers
from lawlean.cli.main import expand_files, main
from lawlean.platform import argvrun, config, executor, runs, stages

ROOT = Path(__file__).resolve().parents[2]


def test_long_list_goes_through_a_file(tmp_path):
    names = [f"법령{i:05d}-시행규칙" for i in range(5000)]
    script = tmp_path / "echo_args.py"
    script.write_text("import sys, json, pathlib\npathlib.Path(sys.argv[1]).write_text(json.dumps(sys.argv[2:]), encoding='utf-8')\n",
                      encoding="utf-8")
    result = tmp_path / "got.json"
    argv = [sys.executable, str(script), str(result)] + [x for n in names for x in ("--only", n)]
    assert argvrun.too_long(argv)
    wrapped = argvrun.wrap(argv, tmp_path / "run")
    assert sum(len(a) for a in wrapped) < 500          # nothing long is left on the command line
    assert subprocess.run(wrapped, cwd=ROOT, env={**__import__("os").environ, "PYTHONPATH": str(ROOT)}).returncode == 0
    assert json.loads(result.read_text(encoding="utf-8")) == [x for n in names for x in ("--only", n)]


def test_short_argument_lists_are_left_alone(tmp_path):
    argv = [sys.executable, "x.py", "--a", "1"]
    assert argvrun.wrap(argv, tmp_path) == argv


def test_expand_files_reads_one_value_per_line(tmp_path):
    f = tmp_path / "laws.txt"
    f.write_text("# comment\nL1\n\nL2\n", encoding="utf-8")
    assert expand_files(["A", f"@{f}"]) == ["A", "L1", "L2"]
    with pytest.raises(executor.StageError):
        expand_files(["@" + str(tmp_path / "missing.txt")])


def test_list_option_accepts_a_file_in_the_schema():
    from lawlean.cli import schema
    law = schema.find("analysis", "term-clusters").option("law")
    assert law.accepts_file and law.multiple
    assert not schema.find("graph", "build").option("max_term_uses").accepts_file


def test_5000_laws_from_a_file_reach_the_script(ws, tmp_path, monkeypatch):
    names = [f"법령{i:05d}" for i in range(5000)]
    f = tmp_path / "names.txt"
    f.write_text("\n".join(names), encoding="utf-8")
    seen = {}

    def fake_execute(cfg, stage_id, params=None, input_runs=None, laws=None, **kw):
        seen.update(stage=stage_id, params=params, laws=laws)
        raise SystemExit(0)

    monkeypatch.setattr(executor, "execute", fake_execute)
    with pytest.raises(SystemExit):
        main(["analysis", "term-clusters", "--law", f"@{f}"])
    assert seen["stage"] == "08_term_clusters" and seen["params"]["law"] == names


def test_executor_command_for_5000_laws_is_wrapped(ws):
    cfg = config.load()
    stage = stages.get("08_term_clusters")
    names = [f"법령{i:05d}-시행규칙-가나다라마바사" for i in range(5000)]
    argv = executor.expand_command(cfg, stage, {"law": names}, ws / "work")
    assert argvrun.too_long(argv)
    assert sum(len(a) for a in argvrun.wrap(argv, ws / "run")) < 1000


def test_tool_command_runs_as_a_run_with_manifest(ws, capsys):
    (ws / "d").mkdir()
    rc = main(["quality", "linkcheck", str(ws / "d")])
    out = capsys.readouterr().out.strip().splitlines()
    assert rc == 0 and out
    run = runs.Store(config.load().out, ws).get(out[-1])
    assert run.stage == "tool_quality_linkcheck" and run.status == "succeeded"
    assert run.m["params"]["paths"] == [str(ws / "d")]


def test_run_ids_become_directories_for_tools(ws):
    cfg = config.load()
    d = cfg.out / "runs" / "20261201-000000-x-abcd"
    d.mkdir(parents=True)
    stage = stages.get("tool_llm_bench_diag")
    argv = executor.expand_command(cfg, stage, {"raw": "20261201-000000-x-abcd"}, ws / "w")
    assert str(d) in argv


def test_providers_read_the_workspace(ws):
    cfg = config.load()
    assert providers.choices(cfg, "runs") == []
    assert providers.choices(cfg, "batches") == []
    assert [i["value"] for i in providers.choices(cfg, "boolean")] == ["true", "false"]
    names = [i["value"] for i in providers.choices(cfg, "corpora")]
    assert names == ["legalize-kr", "admrule-kr", "ordinance-kr"]
    assert providers.choices(cfg, "workspace_repos") == []
    (ws / "lawlean-data").mkdir()
    assert [i["value"] for i in providers.choices(cfg, "workspace_repos")] == ["lawlean-data"]
    d = cfg.out / "runs" / "20261201-000000-x-abcd"
    d.mkdir(parents=True)
    (d / "batches.json").write_text(json.dumps([{"id": "msgbatch_x", "status": "ended", "created_at": "2026-12-01T00:00"}]),
                                    encoding="utf-8")
    providers._cache.clear()
    assert [i["value"] for i in providers.choices(cfg, "batches")] == ["msgbatch_x"]


def test_completion(ws):
    cfg = config.load()
    assert "graph" in groups.complete(cfg, ["gr"])
    assert "build" in groups.complete(cfg, ["graph", "bu"])
    assert "--max-term-uses" in groups.complete(cfg, ["graph", "build", "--max"])
    assert "ollama" in groups.complete(cfg, ["llm", "sym-run", "--backend", ""])
    assert "backend" in groups.complete(cfg, ["choices", "llm", "sym-run", "bac"])


@pytest.mark.parametrize("script", ["01_enumerate.py", "02_build_graph.py", "03_analyses.py", "13_sym_run.py",
                                    "17_check.py", "lawgo_api.py", "q6_coverage.py", "07_visualize.py",
                                    "verify_refs.py", "quantities.py", "split_export.py", "dev/check_pins.py"])
def test_old_script_command_lines_still_work(script):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--help"], capture_output=True, text=True,
                       encoding="utf-8", cwd=ROOT, env={**__import__("os").environ, "PYTHONUTF8": "1"})
    assert r.returncode == 0 and "usage" in r.stdout.lower(), r.stderr[-300:]


def test_tracked_loops_report_structured_progress(tmp_path, monkeypatch):
    """01_enumerate and every other script that loops with log.track report phase and counts to the daemon."""
    from lawlean.platform import log, progress
    monkeypatch.setenv(progress.ENV, str(tmp_path / "p"))
    monkeypatch.setattr(log, "LEVEL", 0)
    seen = list(log.track(range(7), desc="law directories", unit="dir"))
    assert seen == list(range(7))
    got = progress.read(tmp_path / "p")
    assert got["phase"] == "law directories" and got["done"] == 7 and got["total"] == 7 and got["unit"] == "dir"
