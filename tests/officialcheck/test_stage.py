# SPDX-License-Identifier: Apache-2.0
"""The stages and commands of the officialcheck items: registry, pipeline official and a run through the executor."""
import pytest

import fixtures as fx

from lawlean.cli import pipeline, schema
from lawlean.officialcheck import registry
from lawlean.platform import config, executor, view


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    (ws / "data").mkdir(parents=True)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(ws))
    monkeypatch.setenv("LAWLEAN_USER_CONFIG", str(tmp_path / "user.toml"))
    monkeypatch.setenv("LAWLEAN_SECRETS_FILE", str(tmp_path / "secrets.json"))
    for name in ("LAWLEAN_DATA", "LAWLEAN_OUT"):
        monkeypatch.delenv(name, raising=False)
    return ws


def test_commands_are_registered_and_join_the_official_pipeline():
    steps = schema.PIPELINES["official"][1]
    for item in registry.ITEMS:
        cmd = schema.find("analysis", item.command)
        assert cmd.target == item.stage and item.stage in steps and cmd.summary_ko
        assert all(o.help_ko for o in cmd.options if o.name in registry.PARAMS)


def test_pipeline_skips_an_item_without_its_answers(isolated):
    cfg = config.load()
    assert "lsAbrv" in pipeline.skip_reason(cfg, "official_aliases", {})
    fx.answer(cfg.data / "collection" / "lawgo-api", "lsAbrv/all.json", {})
    assert pipeline.skip_reason(cfg, "official_aliases", {}) is None


def test_stage_run_writes_a_view(isolated, monkeypatch):
    cfg = config.load()
    fx.names_cache(cfg.data / "collection" / "lawgo-api")
    src = fx.graph(isolated / "src")
    monkeypatch.setattr(executor.pins, "verify", lambda *a, **k: [])
    argv = executor.expand_command(cfg, __import__("lawlean.platform.stages", fromlist=["get"]).get("official_renames"),
                                   {"settle": 0, "sample": 2}, src)
    assert argv[argv.index("--item") + 1] == "renames" and "--snapshot" not in argv
    import subprocess
    r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert view.load(src / "tool")["stage"] == "official_renames"
    assert view.find(src) is not None


def test_the_tui_pipeline_skips_an_item_without_its_answers(isolated):
    """`pipeline official` in the TUI (chain_next) passes each step's parameters to skip_reason."""
    from types import SimpleNamespace

    from lawlean.tui.app import Lawlean
    said = []
    session = SimpleNamespace(local=True, alias="", chain={"name": "pipeline official", "skip": True, "i": 0,
                                                           "steps": [("official_aliases", {})]})
    fake = SimpleNamespace(cfg=config.load(), notify=lambda text, **kw: said.append(text))
    fake.chain_next = lambda s: Lawlean.chain_next(fake, s)
    fake.chain_next(session)
    assert "official_aliases skipped" in said[0] and said[-1].endswith("finished") and session.chain is None


def test_triage_commands_help_and_skips(isolated, capsys):
    from lawlean.cli import main
    cfg = config.load()
    for cmd in ("official-unknown-words", "official-everyday-terms"):
        with pytest.raises(SystemExit):
            main.main(["analysis", cmd, "--help"])
        out = capsys.readouterr().out
        assert "--laws" in out and "--sample" in out and ("--findings" in out) == (cmd == "official-unknown-words")
    assert "dlytrmList" in pipeline.skip_reason(cfg, "official_everyday_terms", {})
    assert "no findings" in pipeline.skip_reason(cfg, "official_unknown_words", {})
    cache = cfg.data / "collection" / "lawgo-api"
    for t in ("lstrm", "dlytrmList"):
        fx.answer(cache, f"{t}/a.json", {})
    assert pipeline.skip_reason(cfg, "official_unknown_words", {}) is not None      # still no findings
    assert pipeline.skip_reason(cfg, "official_unknown_words", {"findings": "x"}) is None
    assert pipeline.skip_reason(cfg, "official_everyday_terms", {}) is None
