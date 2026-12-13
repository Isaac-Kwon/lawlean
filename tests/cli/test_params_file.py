# SPDX-License-Identifier: Apache-2.0
"""--params-file / --print-params / --print-run-id on the schema commands."""
import json

import pytest

from lawlean.cli import main as cli
from lawlean.cli import schema


def run(capsys, *argv):
    code = cli.main(list(argv))
    c = capsys.readouterr()
    return code, c.out, c.err


def test_every_run_command_has_the_meta_options():
    for cmd in schema.commands():
        if cmd.kind in ("stage", "tool"):
            names = {o.name for o in cmd.options}
            assert {"params_file", "print_params", "print_run_id"} <= names, cmd.id
        elif cmd.kind == "pipeline":
            names = {o.name for o in cmd.options}
            assert {"params_file", "print_params"} <= names and "print_run_id" not in names, cmd.id


def test_print_params_and_round_trip(ws, tmp_path, capsys):
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"max_term_uses": 7, "workers": 2}), encoding="utf-8")
    code, out, _ = run(capsys, "graph", "build", "--params-file", str(f), "--print-params")
    assert code == 0
    got = json.loads(out)
    assert got["max_term_uses"] == 7 and got["workers"] == 2
    again = tmp_path / "q.json"
    again.write_text(out, encoding="utf-8")
    code, out2, _ = run(capsys, "graph", "build", "--params-file", str(again), "--print-params")
    assert code == 0 and json.loads(out2) == got


def test_flags_override_the_file(ws, tmp_path, capsys):
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"max_term_uses": 7, "workers": 2}), encoding="utf-8")
    code, out, _ = run(capsys, "graph", "build", "--params-file", str(f), "--workers", "4", "--print-params")
    got = json.loads(out)
    assert code == 0 and got["workers"] == 4 and got["max_term_uses"] == 7


def test_unknown_key_is_an_error_naming_it(ws, tmp_path, capsys):
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"no_such_option": 1}), encoding="utf-8")
    code, out, err = run(capsys, "graph", "build", "--params-file", str(f), "--print-params")
    assert code == 1 and "no_such_option" in err and out == ""


def test_wrong_type_and_bad_file_are_errors(ws, tmp_path, capsys):
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"workers": "many"}), encoding="utf-8")
    code, _, err = run(capsys, "graph", "build", "--params-file", str(f), "--print-params")
    assert code == 1 and "workers" in err
    f.write_text("[1, 2]", encoding="utf-8")
    code, _, err = run(capsys, "graph", "build", "--params-file", str(f), "--print-params")
    assert code == 1 and err.strip()
    code, _, err = run(capsys, "graph", "build", "--params-file", str(tmp_path / "absent.json"), "--print-params")
    assert code == 1 and err.strip()


def test_print_run_id_is_refused_for_native_and_job(ws, capsys):
    code, out, err = run(capsys, "graph", "build", "--print-run-id", "--job")
    assert code == 1 and out == "" and err.strip()
