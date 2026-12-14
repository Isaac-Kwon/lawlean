# SPDX-License-Identifier: Apache-2.0
"""``lawlean-cli config show [--json]`` and ``lawlean-cli config init``.

show: every effective value with the file (or environment variable, or built-in default) it came from. Secrets are
never read out: each is "set in secrets.json", "set in the environment" or "not set".
init: writes a commented example ~/.lawlean/settings.json (``_doc*`` keys carry the comments) when none exists.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from lawlean.platform import config, settings

DEFAULT = "built-in default"
EXAMPLE_DOC = "docs/contracts/settings.schema.json"


def _secret_state(name: str) -> str:
    if os.environ.get(name):
        return "set in the environment"
    f = config.secrets_file()
    try:
        doc = json.loads(f.read_text(encoding="utf-8-sig")) if f.is_file() else {}
    except (OSError, ValueError):
        return "not set (secrets file unreadable)"
    return "set in secrets.json" if isinstance(doc, dict) and doc.get(name) else "not set"


def _file_row(key: str, path: Path) -> dict:
    return {"key": key, "value": str(path), "source": "exists" if path.is_file() else "missing"}


def rows(cfg: config.Config) -> list[dict]:
    """The effective values as ``{"key", "value", "source"}`` in display order."""
    src = cfg.sources
    out: list[dict] = []

    def add(key: str, value, source: str) -> None:
        out.append({"key": key, "value": value, "source": source})

    ws_env = os.environ.get("LAWLEAN_WORKSPACE")
    add("workspace", str(cfg.workspace), "env LAWLEAN_WORKSPACE" if ws_env else
        (str(cfg.workspace / "lawlean.toml") if (cfg.workspace / "lawlean.toml").is_file() else "found from the checkout"))
    add("paths.data", str(cfg.data), src.get("paths.data", DEFAULT))
    add("paths.out", str(cfg.out), src.get("paths.out", DEFAULT))
    for section, table in (("corpus", cfg.corpora), ("collection", cfg.collections), ("backends", cfg.backends),
                           ("presets", cfg.presets), ("daemon", cfg.daemon)):
        for k, v in table.items():
            add(f"{section}.{k}", str(v) if isinstance(v, Path) else v, src.get(f"{section}.{k}", DEFAULT))
    add("defaults.workers", cfg.workers or None, src.get("defaults.workers", DEFAULT + " (min(8, CPUs))"))
    wm_env = os.environ.get("LAWLEAN_WORKERS_MAX", "").strip()
    if wm_env.isdigit() and int(wm_env) >= 1:
        add("defaults.workers_max", int(wm_env), "env LAWLEAN_WORKERS_MAX")
    else:
        add("defaults.workers_max", cfg.workers_max or None, src.get("defaults.workers_max", DEFAULT))
    pool_env = os.environ.get("LAWLEAN_BACKENDS")
    if pool_env:
        add("pool", {"file": pool_env}, "env LAWLEAN_BACKENDS")
    elif cfg.pool_file or cfg.pool:
        why = " (overridden by LAWLEAN_BACKEND)" if os.environ.get("LAWLEAN_BACKEND") else ""
        add("pool", {"file": str(cfg.pool_file)} if cfg.pool_file else
            {"endpoints": [e.get("name") for e in cfg.pool.get("endpoints", [])], "workers": cfg.pool.get("workers")},
            src["pool"] + why)
    else:
        add("pool", None, DEFAULT + " (a single backend)")
    for alias, h in sorted(config.hosts(cfg.workspace, with_source=True).items()):
        add(f"hosts.{alias}", {k: v for k, v in h.items() if k != "source"}, h.get("source", DEFAULT))
    for name in config.SECRET_NAMES:
        add(f"secrets.{name}", _secret_state(name), str(config.secrets_file()))
    return out


def files() -> list[dict]:
    return [_file_row("settings_file", settings.settings_file()), _file_row("user_config", config.user_config_file()),
            _file_row("workspace_file", config.find_workspace() / "lawlean.toml"),
            _file_row("secrets_file", config.secrets_file())]


def cmd_show(cfg: config.Config, a) -> int:
    values, fl = rows(cfg), files()
    if getattr(a, "json", False):
        print(json.dumps({"workspace": str(cfg.workspace), "data": str(cfg.data), "out": str(cfg.out),
                          "user_config": str(config.user_config_file()), "secrets_file": str(config.secrets_file()),
                          "secrets_set": sorted(config.secret_env()), "settings_file": str(settings.settings_file()),
                          "precedence": PRECEDENCE, "files": fl, "values": values}, ensure_ascii=False, indent=1))
        return 0
    print("precedence, lowest first: " + " < ".join(PRECEDENCE))
    for r in fl:
        print(f"  {r['key']:<15} {r['value']}  ({r['source']})")
    print()
    width = max(len(r["key"]) for r in values)
    for r in values:
        v = r["value"] if isinstance(r["value"], str) else ("-" if r["value"] is None else json.dumps(r["value"], ensure_ascii=False))
        print(f"{r['key']:<{width}}  {v}   <- {r['source']}")
    return 0


PRECEDENCE = ["built-in defaults", "settings.json", "config.toml (older form)", "lawlean.toml (workspace)",
              "environment", "command-line flags"]


def example() -> dict:
    """The file `config init` writes: empty sections with their explanation, so nothing takes effect until filled in."""
    return {
        "_doc": f"lawlean user settings. Precedence, lowest first: {', '.join(PRECEDENCE)}. No secrets here: API keys "
                f"go in secrets.json next to this file. Schema: {EXAMPLE_DOC}. Keys starting with _doc are notes.",
        "_doc_paths": "paths: {\"data\": \"...\", \"out\": \"...\"}; relative paths are relative to this file.",
        "paths": {},
        "_doc_corpus": "corpus: {\"legalize-kr\": \"D:/corpus/legalize-kr\"}; explicit corpus locations.",
        "corpus": {},
        "_doc_defaults": "defaults: {\"workers\": 8, \"workers_max\": 16}. workers is used when --workers is not given; "
                         "workers_max is the most workers a running job may be given.",
        "defaults": {},
        "_doc_pool": "pool: the backend pool, either the object of a backends file ({\"endpoints\": [{\"name\": ..., "
                     "\"backend\": ..., \"base_url\": ..., \"model\": ..., \"max_concurrency\": 4, \"api_key_env\": "
                     "\"OPENROUTER_API_KEY\"}]}) or {\"file\": \"pool.json\"}. LAWLEAN_BACKENDS wins when set. "
                     "Add the key \"pool\" to use it.",
        "_doc_presets": "presets: {\"pilot\": {\"stage\": \"01_enumerate\", \"params\": {}}}",
        "presets": {},
        "_doc_hosts": "hosts: remote hosts by alias, {\"gpu1\": {\"destination\": \"ssh-alias\", \"workspace\": "
                      "\"/path/to/workspace\", \"profile\": \"large-unified\"}}",
        "hosts": {},
    }


def cmd_init(cfg: config.Config, a) -> int:
    path = settings.settings_file()
    if path.exists():
        msg = {"path": str(path), "created": False}
        if getattr(a, "json", False):
            print(json.dumps(msg))
        else:
            print(f"{path} exists; not overwritten", file=sys.stderr)
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = example()
    settings.validate(doc, path)                  # the example must always pass its own loader
    with path.open("x", encoding="utf-8", newline="\n") as fh:      # "x": never overwrite, even in a race
        fh.write(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
    if getattr(a, "json", False):
        print(json.dumps({"path": str(path), "created": True}))
    else:
        print(f"wrote {path}")
    return 0


def add_parser(sub) -> None:
    p = sub.add_parser("config", help="show the effective configuration with where each value comes from, or write an example settings file")
    p.set_defaults(func=cmd_show)
    s = p.add_subparsers(dest="config_cmd", metavar="command")
    sp = s.add_parser("show", help="every effective value and the file, environment variable or default it came from")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_show)
    ip = s.add_parser("init", help="write a commented example ~/.lawlean/settings.json if none exists (never overwrites)")
    ip.add_argument("--json", action="store_true")
    ip.set_defaults(func=cmd_init)
