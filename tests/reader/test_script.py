# SPDX-License-Identifier: Apache-2.0
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "reader.py"), *args], capture_output=True, text=True,
                          encoding="utf-8", env={"PYTHONUTF8": "1", "PATH": ""}, cwd=ROOT)


def test_both_subcommands_have_help_and_required_inputs():
    for sub, flag in (("impact", "--graph"), ("bundle", "--extract-rules")):
        r = run(sub, "--help")
        assert r.returncode == 0 and flag in r.stdout and "--dest" in r.stdout and "--plain" in r.stdout


def test_missing_input_is_an_error():
    r = run("bundle", "--graph", "x")
    assert r.returncode != 0 and "--extract-rules" in r.stderr
