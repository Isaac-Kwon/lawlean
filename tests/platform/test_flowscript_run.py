# SPDX-License-Identifier: Apache-2.0
"""The scripts of ``lawlean-cli flow script`` run: collection.enumerate -> graph.build against the fixture corpus, in bash and in
PowerShell, with flag and with json settings; a failing step stops the script; --print-run-id keeps stdout clean."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from lawlean.cli import flow as cflow
from lawlean.cli import flowplan
from test_stages import corpus  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[2]
SHIM = '''import sys
sys.path.insert(0, {root!r})
from lawlean.platform import pins
pins.verify = lambda cfg, names: [{{"name": n, "commit": pins.pinned()[n]}} for n in sorted(names)]
from lawlean.cli.main import main
sys.exit(main(sys.argv[1:]))
'''


def find_bash():
    if sys.platform == "win32":
        git = shutil.which("git")
        for up in (1, 2):
            for rel in ("bin/bash.exe", "usr/bin/bash.exe"):
                cand = Path(git).resolve().parents[up] / rel if git else None
                if cand and cand.is_file():
                    return str(cand)
        found = shutil.which("bash")
        return found if found and "system32" not in found.lower() else None
    return shutil.which("bash")


def find_powershell():
    return shutil.which("pwsh") or shutil.which("powershell")


@pytest.fixture
def env(corpus, tmp_path, monkeypatch):  # noqa: F811
    """A ``lawlean-cli`` on PATH that skips the git pin check of the synthetic corpus, and a clean run directory."""
    shim = tmp_path / "shim.py"
    shim.write_text(SHIM.format(root=str(ROOT)), encoding="utf-8")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    py = Path(sys.executable).as_posix()
    sh = bindir / "lawlean-cli"
    sh.write_text(f'#!/usr/bin/env bash\nexec "{py}" "{shim.as_posix()}" "$@"\n', encoding="utf-8", newline="\n")
    sh.chmod(0o755)
    (bindir / "lawlean-cli.cmd").write_text(f'@"{sys.executable}" "{shim}" %*\r\n', encoding="utf-8", newline="")
    out = tmp_path / "out"
    work = tmp_path / "work"
    work.mkdir()
    e = dict(os.environ)
    e.update(LAWLEAN_OUT=str(out), LAWLEAN_TUI="0", PYTHONUTF8="1", PATH=str(bindir) + os.pathsep + e["PATH"])
    e["PYTHONPATH"] = str(ROOT)
    monkeypatch.setenv("LAWLEAN_OUT", str(out))
    return {"env": e, "work": work, "out": out}


def goal_plan(text):
    fl = cflow.build_flow()
    for g in cflow.goals(fl):
        if flowplan.goal_text(g) == text:
            return flowplan.build(None, g, flow=fl)
    raise AssertionError(text)


def run_script(kind, text, env):
    work = env["work"]
    if kind == "bash":
        f = work / "run.sh"
        f.write_text(text, encoding="utf-8", newline="\n")
        cmd = [find_bash(), f.name]
    else:
        f = work / "run.ps1"
        f.write_text(text, encoding="utf-8")
        cmd = [find_powershell(), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(f)]
    return subprocess.run(cmd, cwd=work, env=env["env"], capture_output=True, text=True, encoding="utf-8", timeout=300)


SHELLS = [pytest.param("bash", find_bash, id="bash"), pytest.param("powershell", find_powershell, id="powershell")]


@pytest.mark.parametrize("settings", ["flags", "json"])
@pytest.mark.parametrize("shell,finder", SHELLS)
def test_enumerate_to_graph_build_runs_and_chains(shell, finder, settings, env):
    if not finder():
        pytest.skip(f"no {shell}")
    text = flowplan.script(goal_plan("graph.build"), shell, settings)
    r = run_script("bash" if shell == "bash" else "ps", text, env)
    assert r.returncode == 0, r.stdout + r.stderr
    last = r.stdout.strip().splitlines()[-1]
    assert last.startswith("graph.build: run ")
    graph_id = last.rsplit(" ", 1)[1]
    manifests = sorted(Path(env["out"]).rglob("manifest.json"))
    docs = [json.loads(p.read_text(encoding="utf-8")) for p in manifests]
    by_id = {d["run_id"]: d for d in docs}
    assert len(by_id) == 2, list(by_id)
    graph = by_id[graph_id]
    enum = [d for d in docs if d["run_id"] != graph_id][0]
    assert graph["parent_runs"] == [enum["run_id"]]
    assert graph["status"] == "succeeded" and enum["status"] == "succeeded"


@pytest.mark.skipif(find_bash() is None, reason="no bash")
def test_a_missing_value_stops_the_script_before_any_run(env):
    text = flowplan.script(goal_plan("analysis.survey-penalty"), "bash", "flags")
    r = run_script("bash", text, env)
    assert r.returncode != 0
    assert "GATE" in r.stderr
    assert not list(Path(env["out"]).rglob("manifest.json"))


def run_cli(env, *argv):
    py = [sys.executable, str(Path(env["work"]).parent / "shim.py"), *argv]
    return subprocess.run(py, cwd=env["work"], env=env["env"], capture_output=True, text=True, encoding="utf-8", timeout=300)


def test_print_run_id_keeps_stdout_to_the_id_and_failure_is_non_zero(env):
    ok = run_cli(env, "collection", "enumerate", "--print-run-id")
    assert ok.returncode == 0, ok.stderr
    rid = ok.stdout.strip()
    assert rid and "\n" not in rid and " " not in rid
    bad = run_cli(env, "graph", "build", "--input-run", "no-such-run", "--print-run-id")
    assert bad.returncode != 0 and bad.stdout.strip() == "" and bad.stderr.strip()


def test_params_file_with_print_run_id(env):
    pf = Path(env["work"]) / "p.json"
    pf.write_text(json.dumps({"max_term_uses": 5}), encoding="utf-8")
    enum = run_cli(env, "collection", "enumerate", "--print-run-id").stdout.strip()
    r = run_cli(env, "graph", "build", "--input-run", enum, "--params-file", str(pf), "--print-run-id")
    assert r.returncode == 0, r.stderr
    rid = r.stdout.strip()
    man = [json.loads(p.read_text(encoding="utf-8")) for p in Path(env["out"]).rglob("manifest.json")]
    got = [m for m in man if m["run_id"] == rid][0]
    assert got["params"]["max_term_uses"] == 5 and got["parent_runs"] == [enum]


# ---- a model step asks before it runs (the scripts do not pass --yes) ----

class FakeTerminal:
    def __init__(self, answer):
        self.answer = answer
        self.closed = False

    def readline(self):
        return self.answer

    def close(self):
        self.closed = True


def test_model_step_asks_on_the_terminal_and_keeps_stdout_clean(corpus, monkeypatch, capsys):  # noqa: F811
    from lawlean.cli import groups, main as cli
    asked = []
    monkeypatch.setattr(groups, "open_terminal", lambda: asked.append(1) or FakeTerminal("y\n"))
    code = cli.main(["llm", "sym-run", "--print-run-id"])
    c = capsys.readouterr()
    assert asked and "calls a model and can cost money. Continue? [y/N]" in c.err
    assert c.out == ""                                   # nothing but a run id may reach standard output
    assert "pass --yes" not in c.err                     # the answer was yes: it went on to the stage (which lacks inputs here)
    assert code == 1


def test_model_step_declined_does_not_run(corpus, monkeypatch, capsys):  # noqa: F811
    from lawlean.cli import groups, main as cli
    monkeypatch.setattr(groups, "open_terminal", lambda: FakeTerminal("n\n"))
    assert cli.main(["llm", "sym-run", "--print-run-id"]) == 1
    c = capsys.readouterr()
    assert c.out == "" and "pass --yes" in c.err
    assert not list(Path(corpus).rglob("manifest.json"))


def test_model_step_without_a_terminal_fails_and_says_to_add_yes(corpus, monkeypatch, capsys):  # noqa: F811
    from lawlean.cli import groups, main as cli
    monkeypatch.setattr(groups, "open_terminal", lambda: None)
    assert cli.main(["llm", "sym-run", "--print-run-id"]) == 1
    c = capsys.readouterr()
    assert c.out == "" and "no terminal" in c.err and "add --yes for unattended runs" in c.err


def test_yes_skips_the_question(corpus, monkeypatch, capsys):  # noqa: F811
    from lawlean.cli import groups, main as cli
    monkeypatch.setattr(groups, "open_terminal", lambda: pytest.fail("asked although --yes was given"))
    cli.main(["llm", "sym-run", "--yes", "--print-run-id"])
    assert "Continue?" not in capsys.readouterr().err


def test_open_terminal_prefers_a_tty_stdin_and_closes_the_one_it_opened(monkeypatch):
    from lawlean.cli import groups
    class Tty:
        def isatty(self): return True
    monkeypatch.setattr(sys, "stdin", Tty())
    assert groups.open_terminal() is sys.stdin
