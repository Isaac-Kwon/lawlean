# SPDX-License-Identifier: Apache-2.0
"""The environment variables of lawlean are listed in lawlean/cli/envvars.py: a scan of the code must find no name that is
missing there, and every entry must be complete."""
import ast
import json
import re
from pathlib import Path

import pytest

from lawlean.cli import envvars, schema
from lawlean.cli.main import main

ROOT = Path(__file__).resolve().parents[2]
HANGUL = schema.HANGUL
NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


def env_like(node) -> bool:
    if isinstance(node, ast.Attribute):
        return node.attr == "environ"
    return isinstance(node, ast.Name) and node.id in ("env", "environ", "environment")


def scan() -> dict[str, str]:
    """name -> 'file:line' of every constant name read from an environment mapping, getenv or get_secret."""
    found: dict[str, str] = {}
    for base in ("lawlean", "scripts"):
        for p in sorted((ROOT / base).rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"))
            for n in ast.walk(tree):
                arg = None
                if isinstance(n, ast.Call) and n.args:
                    f = n.func
                    if isinstance(f, ast.Attribute) and f.attr == "get" and env_like(f.value):
                        arg = n.args[0]
                    elif isinstance(f, ast.Attribute) and f.attr == "getenv" or isinstance(f, ast.Name) and f.id == "getenv":
                        arg = n.args[0]
                    elif isinstance(f, (ast.Attribute, ast.Name)) and getattr(f, "attr", getattr(f, "id", "")) == "get_secret":
                        arg = n.args[0]
                elif isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Load) and env_like(n.value):
                    arg = n.slice
                elif isinstance(n, ast.Compare) and any(isinstance(o, ast.In) for o in n.ops) \
                        and any(env_like(c) for c in n.comparators):
                    arg = n.left
                elif isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r"LAWLEAN_[A-Z0-9_]+", n.value):
                    arg = n          # a name written out anywhere, e.g. in a dict of the child environment
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and NAME.match(arg.value):
                    found.setdefault(arg.value, f"{p.relative_to(ROOT).as_posix()}:{n.lineno}")
    for name in re.findall(r'"([A-Z0-9_]+_(?:API_KEY|OC))"', (ROOT / "lawlean/platform/config.py").read_text(encoding="utf-8")):
        found.setdefault(name, "lawlean/platform/config.py")       # SECRET_NAMES, read through get_secret(name)
    return found


def test_every_environment_variable_the_code_reads_is_listed():
    listed = set(envvars.BY_NAME)
    missing = {k: v for k, v in scan().items() if k not in listed}
    assert not missing, f"add these to lawlean/cli/envvars.py: {missing}"


def test_every_listed_variable_is_used_somewhere():
    found = set(scan())
    stale = [n for n in envvars.BY_NAME if n not in found]
    assert not stale, f"listed but never read in lawlean/ or scripts/: {stale}"


def test_entries_are_complete_and_secrets_carry_no_default():
    for e in envvars.ENV:
        assert e.scope in envvars.SCOPES, e.name
        assert e.summary and e.when_unset and HANGUL.search(e.summary_ko) and HANGUL.search(e.when_unset_ko), e.name
        if e.secret:
            assert e.default is None, e.name
        if e.type == "enum":
            assert e.allowed, e.name
    assert {e.name for e in envvars.ENV if e.secret} >= {"ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY", "LAWGO_OC"}


def test_schema_json_lists_env_and_per_command_names():
    doc = schema.document()
    names = {e["name"] for e in doc["env"]}
    assert names == set(envvars.BY_NAME)
    ids = {c["id"] for c in doc["commands"]}
    for e in doc["env"]:
        assert set(e["commands"]) <= ids, e["name"]
        assert set(e) == {"name", "summary", "summary_ko", "type", "allowed", "default", "when_unset", "when_unset_ko",
                          "secret", "scope", "commands"}
    for c in doc["commands"]:
        assert set(c["env"]) <= names
        assert all(c["id"] in next(e for e in doc["env"] if e["name"] == n)["commands"] for n in c["env"])
    assert "LAWLEAN_BACKEND" in next(c for c in doc["commands"] if c["id"] == "llm.sym-run")["env"]
    text = json.dumps(doc)
    assert "sk-" not in text


def test_env_command_masks_secrets(monkeypatch, capsys, ws):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-value-123")
    assert main(["env", "ANTHROPIC_API_KEY", "--json"]) == 0
    out = capsys.readouterr().out
    row = json.loads(out)[0]
    assert row["secret"] and row["current"] == "set (hidden)" and row["default"] is None
    assert "sk-test-value-123" not in out
    assert main(["env", "--scope", "all"]) == 0
    assert "sk-test-value-123" not in capsys.readouterr().out
    assert main(["env", "NOPE"]) == 2


def test_user_config_default_text_names_the_file_the_code_reads(monkeypatch):
    """The documented default of LAWLEAN_USER_CONFIG is the file config.user_config_file() gives with the variable unset."""
    import os
    import sys

    from lawlean.platform import config
    monkeypatch.delenv("LAWLEAN_USER_CONFIG", raising=False)
    text = next(e.when_unset for e in envvars.ENV if e.name == "LAWLEAN_USER_CONFIG")
    text_ko = next(e.when_unset_ko for e in envvars.ENV if e.name == "LAWLEAN_USER_CONFIG")
    part = {"win32": r"%APPDATA%/lawlean/config\.toml", "darwin": r"~/Library/Application Support/lawlean/config\.toml"}.get(
        sys.platform, r"\$XDG_CONFIG_HOME/lawlean/config\.toml (?:or|또는) ~/\.config/lawlean/config\.toml")
    for t in (text, text_ko):
        assert re.search(part, t), t
    if sys.platform == "win32":
        named = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "lawlean" / "config.toml"
    elif sys.platform == "darwin":
        named = Path.home() / "Library" / "Application Support" / "lawlean" / "config.toml"
    else:
        named = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lawlean" / "config.toml"
    assert config.user_config_file() == named
    assert "lawlean.toml" not in text and "lawlean.toml" not in text_ko
