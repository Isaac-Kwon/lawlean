# SPDX-License-Identifier: Apache-2.0
import json

from lawlean.cli import main as cli
from test_stages import corpus  # noqa: F401  (fixture)


def out(capsys):
    return capsys.readouterr().out


def test_run_list_show_diff_and_presets(corpus, capsys):  # noqa: F811
    assert cli.main(["run", "01_enumerate", "--law", "시험법", "-q"]) == 0
    first = out(capsys).strip()
    assert cli.main(["presets", "save", "one", "--stage", "01_enumerate", "--set", "only=시험법"]) == 0
    assert cli.main(["run", "01_enumerate", "--preset", "one", "-q"]) == 0
    second = out(capsys).strip().splitlines()[-1]
    assert cli.main(["presets", "ls"]) == 0 and "one" in out(capsys)
    assert cli.main(["runs", "ls"]) == 0
    listing = out(capsys)
    assert first in listing and second in listing
    assert cli.main(["runs", "show", first]) == 0 and json.loads(out(capsys))["run_id"] == first
    assert cli.main(["runs", "diff", first, second]) == 0
    assert "scope" in out(capsys)          # --law records a scope, --set only does not


def test_errors_are_messages(corpus, capsys):  # noqa: F811
    assert cli.main(["run", "nope"]) == 1
    assert "unknown stage" in capsys.readouterr().err
    assert cli.main(["run", "01_enumerate", "--preset", "absent"]) == 1
    assert cli.main(["run", "02_build_graph"]) == 1
    assert "missing_input" in capsys.readouterr().err


def test_export_hook(monkeypatch, capsys):
    import sys
    import types
    seen = []
    mod = types.ModuleType("lawlean.export.cli")
    mod.main = lambda argv: seen.append(argv) or 0
    monkeypatch.setitem(sys.modules, "lawlean.export.cli", mod)
    assert cli.main(["export", "--to", "x"]) == 0
    assert seen == [["--to", "x"]]
    monkeypatch.setitem(sys.modules, "lawlean.export.cli", None)
    assert cli.main(["export"]) == 2
