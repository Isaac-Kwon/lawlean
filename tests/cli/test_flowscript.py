# SPDX-License-Identifier: Apache-2.0
"""lawlean-cli flow script: every emitted script parses, uses only commands and options of the schema, leaves no <placeholder> in a
command line, and the docs asset holds the same text as the command."""
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from lawlean.cli import flow as cflow
from lawlean.cli import flowplan, schema
from lawlean.cli import main as cli

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "docs" / "fixtures" / "flow_expected_scripts.json"
STEP_LINE = re.compile(r"^(?:S\d+=\$\(|\$S\d+ = )(lawlean-cli .*?)\)?$")
ANGLE = re.compile(r"<[^<>\s][^<>]*>")


@pytest.fixture(scope="module")
def fl():
    return cflow.build_flow()


@pytest.fixture(scope="module")
def plans(fl):
    out = {}
    for g in cflow.goals(fl):
        out[flowplan.goal_text(g)] = flowplan.build(None, g, flow=fl)
    return out


def find_bash():
    if sys.platform == "win32":                       # the WSL launcher in System32 is no bash of this machine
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


def step_lines(text: str) -> list[str]:
    return [m.group(1) for m in (STEP_LINE.match(line) for line in text.splitlines()) if m]


def test_every_script_names_only_commands_and_options_of_the_schema(plans):
    for goal, plan in plans.items():
        for shell in flowplan.SHELLS:
            for settings in flowplan.SETTINGS:
                text = flowplan.script(plan, shell, settings)
                body = "\n".join(line.replace("<<PARAMS_EOF", "") for line in text.splitlines())
                assert not ANGLE.search(body), (goal, shell, settings, ANGLE.search(body).group(0))
                lines = step_lines(text)
                assert len(lines) == len(plan["steps"]), (goal, shell, settings)
                for line in lines:
                    assert not ANGLE.search(line), (goal, line)
                    tokens = shlex.split(line, posix=True)
                    cmd = schema.find(tokens[1], tokens[2])
                    flags = {f for o in cmd.options for f in o.flags}
                    assert flowplan.PRINT_RUN_ID == tokens[-1]
                    for t in tokens[3:]:
                        if t.startswith("--"):
                            assert t in flags, (goal, line, t)
                if settings == "json" and shell == "bash":
                    for body, step in zip(re.findall(r"<<PARAMS_EOF\n(.*?)\nPARAMS_EOF", text, re.S), plan["steps"]):
                        keys = set(json.loads(re.sub(r"\$(\w+)", r"\1", body)))
                        cmd = schema.find(*step["command"].split(".", 1))
                        assert keys <= {o.name for o in cmd.options}, (goal, step["id"], keys)


def test_no_placeholder_is_left_in_any_command_line_and_values_come_first(plans):
    plan = plans["analysis.survey-penalty"]
    text = flowplan.script(plan, "bash", "flags")
    assert "GATE=''" in text and ': "${GATE:?' in text and "--gate \"$GATE\"" in text
    assert text.index("GATE=''") < text.index("S1=$(")
    ps = flowplan.script(plan, "powershell", "flags")
    assert "$GATE = ''" in ps and "--gate $GATE" in ps and "throw 'fill in $GATE" in ps
    filled = flowplan.build(None, {"kind": "command", "id": "analysis.survey-penalty"}, sets={"gate": "my run"}, flow=None)
    assert "--gate 'my run'" in flowplan.script(filled, "bash", "flags")
    assert "GATE=" not in flowplan.script(filled, "bash", "flags")


def test_header_lists_environment_with_required_and_secrets_never_valued(plans):
    text = flowplan.script(plans["llm.sym-run"], "bash", "flags")
    assert "# export LAWLEAN_OUT=" in text and "ANTHROPIC_API_KEY='...'" in text
    assert "never write it here" in text and "LAWLEAN_SECRETS_FILE" in text
    assert "LAWLEAN_PROGRESS" not in text                          # internal variables are never shown
    ps = flowplan.script(plans["llm.sym-run"], "powershell", "flags")
    assert "# $env:LAWLEAN_OUT = '...'" in ps


def test_step_env_marks_required_secrets_and_the_backend_key(fl):
    node = next(n for n in fl["nodes"] if n["id"] == "collection.lawgo-collect")
    env = {e["name"]: e for e in cflow.step_env(node, {}, fl["env"])}
    assert env["LAWGO_OC"]["required"] and env["LAWGO_OC"]["secret"] and env["LAWGO_OC"]["default"] is None
    assert env["LAWGO_OC"]["where"] == "LAWLEAN_SECRETS_FILE"
    sym = next(n for n in fl["nodes"] if n["id"] == "llm.sym-run")
    plain = {e["name"]: e for e in cflow.step_env(sym, {}, fl["env"])}
    assert not plain["ANTHROPIC_API_KEY"]["required"] and plain["ANTHROPIC_API_KEY"]["when"] == "the backend is anthropic"
    chosen = {e["name"]: e for e in cflow.step_env(sym, {"backend": "anthropic"}, fl["env"])}
    assert chosen["ANTHROPIC_API_KEY"]["required"] and not chosen["OPENAI_API_KEY"]["required"]
    assert plain["LAWLEAN_BACKEND"]["default"] == "ollama" and not plain["LAWLEAN_BACKEND"]["required"]
    for node in fl["nodes"]:
        assert not {"LAWLEAN_PROGRESS", "LAWLEAN_PROGRESS_PHASE", "PYTHONPATH", "TERM"} & {
            e["name"] for e in cflow.step_env(node, {}, fl["env"])}


def test_plan_steps_carry_env_and_argv(plans):
    for step in plans["analysis.survey-penalty"]["steps"]:
        assert step["env"] and all("name" in e and "required" in e for e in step["env"])
    assert plans["analysis.survey-penalty"]["steps"][3]["argv"][1] == {"name": "gate", "flag": "--gate", "value": "<gate run>"}


def test_expected_scripts_fixture_holds_the_text_of_the_command(capsys, plans, fl):
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert fixture == json.loads(json.dumps(flowplan.expected_scripts(fl)))
    assert fixture["schema"] == flowplan.EXPECTED_SCRIPTS_SCHEMA
    assert set(fixture["goals"]) == {flowplan.goal_text(g) for g in cflow.EXPECTED_GOALS} and len(fixture["goals"]) == 3
    for goal, by_shell in fixture["goals"].items():
        for shell in flowplan.SHELLS:
            for settings in flowplan.SETTINGS:
                assert cli.main(["flow", "script", goal, "--shell", shell, "--settings", settings]) == 0
                assert capsys.readouterr().out == by_shell[shell][settings]


def test_flow_document_carries_what_a_script_builder_needs(fl):
    text = fl["script_text"]
    assert text is cflow.SCRIPT_TEXT and "{goal}" in text["title"] and text["model"]
    assert fl["env"]["ANTHROPIC_API_KEY"]["secret"] and fl["env"]["ANTHROPIC_API_KEY"]["summary_ko"]
    node = next(n for n in fl["nodes"] if n["id"] == "llm.sym-run")
    assert node["env"] and "secrets" in node and node["required_options"] is not None


def test_model_steps_ask_instead_of_passing_yes(plans):
    for shell in flowplan.SHELLS:
        text = flowplan.script(plans["llm.sym-run"], shell, "flags")
        assert "--yes" not in [t for line in step_lines(text) for t in line.split()]
        assert "# " + cflow.SCRIPT_TEXT["model"] in text
    assert "asks before calling the model; add --yes for unattended runs" in flowplan.script(plans["llm.sym-run"], "bash", "json")


def test_script_options_and_json_output(capsys):
    assert cli.main(["flow", "script", "graph.build", "--shell", "powershell", "--json"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["schema"] == flowplan.SCRIPT_SCHEMA and doc["shell"] == "powershell" and "$S2 = lawlean-cli graph build" in doc["script"]
    assert cli.main(["flow", "script", "analysis.survey-penalty", "--set", "gate=g1", "--choose", "nothing=x"]) == 1


def test_bash_scripts_parse(plans, tmp_path):
    bash = find_bash()
    if not bash:
        pytest.skip("no bash")
    files = []
    for goal, plan in plans.items():
        for settings in flowplan.SETTINGS:
            f = tmp_path / f"{len(files)}.sh"
            f.write_text(flowplan.script(plan, "bash", settings), encoding="utf-8", newline="\n")
            files.append(f)
    check = tmp_path / "check.sh"
    check.write_text('for f in "$@"; do bash -n "$f" || echo "FAIL $f"; done\n', encoding="utf-8", newline="\n")
    # names relative to the directory: full paths of every plan overflow the Windows command line
    r = subprocess.run([bash, str(check), *[f.name for f in files]], capture_output=True, text=True, encoding="utf-8",
                       cwd=tmp_path)
    assert "FAIL" not in r.stdout + r.stderr, r.stdout + r.stderr


def test_powershell_scripts_parse(plans, tmp_path):
    ps = find_powershell()
    if not ps:
        pytest.skip("no PowerShell")
    d = tmp_path / "ps"
    d.mkdir()
    for i, (goal, plan) in enumerate(plans.items()):
        for settings in flowplan.SETTINGS:
            (d / f"{i}-{settings}.ps1").write_text(flowplan.script(plan, "powershell", settings), encoding="utf-8")
    check = tmp_path / "parse.ps1"
    check.write_text(
        "$bad = 0\n"
        f"foreach ($f in Get-ChildItem -LiteralPath '{d}' -Filter *.ps1) {{\n"
        "  $t = $null; $e = $null\n"
        "  [void][System.Management.Automation.Language.Parser]::ParseFile($f.FullName, [ref]$t, [ref]$e)\n"
        "  if ($e.Count) { $bad++; Write-Output ('FAIL ' + $f.Name + ' ' + $e[0].Message) }\n"
        "}\n"
        "Write-Output ('checked ' + (Get-ChildItem -LiteralPath '" + str(d) + "' -Filter *.ps1).Count)\n", encoding="utf-8")
    r = subprocess.run([ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(check)], capture_output=True, text=True)
    assert "FAIL" not in r.stdout and r.stdout.strip().startswith("checked"), r.stdout + r.stderr
