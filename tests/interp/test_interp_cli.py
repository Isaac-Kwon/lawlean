# SPDX-License-Identifier: Apache-2.0
"""The CLI face of the interpretation analyses: commands, help, form options, place in `pipeline official`, skip messages."""
import pytest

import interp_fixtures as fx
from lawlean.cli import schema
from lawlean.cli.main import main
from lawlean.interp import registry
from lawlean.platform import parity


@pytest.mark.parametrize("item", registry.ITEMS, ids=lambda i: i.command)
def test_help_and_form_options(item, capsys):
    with pytest.raises(SystemExit) as e:
        main(["analysis", item.command, "--help"])
    assert e.value.code == 0
    out = capsys.readouterr().out
    cmd = schema.find("analysis", item.command)
    names = {o.name for o in cmd.options}
    assert {*registry.COMMON, *item.params} <= names                  # every option is a field of the form
    for p in item.params:
        assert "--" + p.replace("_", "-") in out
    assert cmd.summary_ko == item.summary_ko


def test_options_with_fixed_kinds():
    opts = {o.name: o for o in schema.find("analysis", "interp-vs-questions").options}
    assert opts["index"].provider == "runs" and opts["index"].provider_args == {"stage": "official_interp_index"}
    assert opts["top"].type == "integer" and opts["questions"].free_text_kind in ("path", "file")
    assert {o.name: o for o in schema.find("analysis", "interp-stale").options}["min_amendments"].type == "integer"


def test_pipeline_official_places_the_items_after_the_index():
    steps = schema.PIPELINES["official"][1]
    ids = [i.stage for i in registry.ITEMS]
    assert all(s in steps for s in ids)
    assert steps.index("official_interp_index") < min(steps.index(s) for s in ids[1:])


def test_skip_messages(tmp_path):
    data = tmp_path / "data"
    (data / "collection" / "lawgo-api").mkdir(parents=True)
    for i in registry.ITEMS:
        assert "no collected" in registry.skip_reason(data, i.stage, {})
    fx.cache(data / "collection" / "lawgo-api")
    assert registry.skip_reason(data, "official_interp_bodies", {}) is None
    assert registry.skip_reason(data, "official_interp_bai", {}) is None
    assert "review sheet" in registry.skip_reason(data, "official_interp_questions", {"questions": str(tmp_path / "none.md")})
    # an E1 run of the current output stands in for the interpretations themselves
    cache = data / "collection" / "lawgo-api"
    for d in ("expc", "mohwCgmExpc", "mfdsCgmExpc", "moelCgmExpc"):
        for f in (cache / d).glob("*.json"):
            f.unlink()
    assert "expc" in registry.skip_reason(data, "official_interp_bodies", {})
    run = tmp_path / "out" / "runs" / "r1"
    (run / "tool").mkdir(parents=True)
    (run / "tool" / "cites.jsonl").write_text("", encoding="utf-8")
    (tmp_path / "out" / "current").mkdir()
    (tmp_path / "out" / "current" / "official_interp_index.txt").write_text("r1", encoding="utf-8")
    assert registry.skip_reason(data, "official_interp_bodies", {}) is None


def test_parity_has_no_problems_for_the_stages():
    problems = [p for p in parity.check() if "interp" in str(p)] if hasattr(parity, "check") else []
    assert not problems
