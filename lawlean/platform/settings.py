# SPDX-License-Identifier: Apache-2.0
"""The user settings file ``~/.lawlean/settings.json`` (override with ``LAWLEAN_SETTINGS_FILE``).

It sits next to ``~/.lawlean/secrets.json`` (API keys only) and holds everything else a person sets once per
machine. Precedence, lowest first: built-in defaults, settings.json, the OS ``config.toml`` (the older form, kept
for compatibility), the workspace ``lawlean.toml``, the environment, command-line flags.

Top-level keys (anything else is an error that names the key and the file; the JSON schema is
``docs/contracts/settings.schema.json``, produced by ``json_schema()`` and checked by a test)::

    paths       {"data": "...", "out": "..."}        relative paths are relative to the settings file
    corpus      {"legalize-kr": "path", ...}         explicit corpus locations
    collection  {"name": "path", ...}
    backends    {"name": {...}}                      as [backends.name] of lawlean.toml
    presets     {"name": {...}}                      as [presets.name] of lawlean.toml
    daemon      {...}                                as [daemon] of lawlean.toml
    defaults    {"workers": N, "workers_max": M}     workers: used when --workers is absent; workers_max: live cap
    pool        {"endpoints": [...], ...} | {"file": "path"}   the backend pool of lawlean/llm/pool.py
    hosts       {"alias": {"destination": "...", "workspace": "...", "profile": "..."}}   remote hosts
    _doc*       free text for readers of the file (ignored)

No secrets here: a key whose name looks like one (``..._KEY``, token, password, secret) is refused; keys belong in
secrets.json, and a pool endpoint names the key with ``api_key_env``.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SECRET_LIKE = re.compile(r"(^|_)(api_?key|key|token|password|passwd|secret|credentials?)$", re.IGNORECASE)
SECRET_NAMES_UPPER = ("LAWGO_OC",)
SECTIONS = ("paths", "corpus", "collection", "backends", "presets", "daemon", "defaults", "pool", "hosts")
HOST_KEYS = ("destination", "workspace", "profile")
POOL_KEYS = ("endpoints", "workers", "defaults")


def settings_file() -> Path:
    env = os.environ.get("LAWLEAN_SETTINGS_FILE")
    return Path(env) if env else Path.home() / ".lawlean" / "settings.json"


def secrets_hint() -> str:
    env = os.environ.get("LAWLEAN_SECRETS_FILE")
    return str(Path(env) if env else Path.home() / ".lawlean" / "secrets.json")


@dataclass
class Settings:
    path: Path
    exists: bool = False
    data: dict = field(default_factory=dict)

    @property
    def base(self) -> Path:
        return self.path.parent

    def section(self, name: str) -> Any:
        return self.data.get(name, {})


class SettingsError(ValueError):
    pass


def _secret_like(key: str) -> bool:
    return bool(SECRET_LIKE.search(key)) or key.upper() in SECRET_NAMES_UPPER


def _find_secret(node: Any, trail: str = "") -> str | None:
    if isinstance(node, dict):
        for k, v in node.items():
            here = f"{trail}.{k}" if trail else str(k)
            if _secret_like(str(k)):
                return here
            hit = _find_secret(v, here)
            if hit:
                return hit
    elif isinstance(node, list):
        for i, v in enumerate(node):
            hit = _find_secret(v, f"{trail}[{i}]")
            if hit:
                return hit
    return None


def _is_int(v: Any, minimum: int) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= minimum


def _check(path: Path, ok: bool, key: str, want: str) -> None:
    if not ok:
        raise SettingsError(f"{path}: {key}: expected {want}")


def _str_map(path: Path, key: str, v: Any) -> None:
    _check(path, isinstance(v, dict) and all(isinstance(x, str) for x in v.values()), key, "an object of name -> text")


def _obj_map(path: Path, key: str, v: Any) -> None:
    _check(path, isinstance(v, dict) and all(isinstance(x, dict) for x in v.values()), key, "an object of name -> object")


def validate(doc: Any, path: Path) -> dict:
    """The document as a dict, or SettingsError naming the key and the file."""
    if not isinstance(doc, dict):
        raise SettingsError(f"{path}: the file must hold a JSON object")
    hit = _find_secret(doc)
    if hit:
        raise SettingsError(f"{path}: key {hit!r} looks like a secret; settings.json holds no secrets. Put keys in "
                            f"{secrets_hint()} (a pool endpoint names the variable with api_key_env)")
    known = set(SECTIONS) | {"$schema"}
    for k in doc:
        if k not in known and not k.startswith("_doc"):
            raise SettingsError(f"{path}: unknown key {k!r} (known: {', '.join(sorted(known))}, and _doc* for notes)")
    for k, v in doc.items():
        if k == "$schema" or k.startswith("_doc"):
            _check(path, isinstance(v, str), k, "text")
    if "paths" in doc:
        p = doc["paths"]
        _check(path, isinstance(p, dict), "paths", "an object")
        for k, v in p.items():
            _check(path, k in ("data", "out"), f"paths.{k}", "only data and out")
            _check(path, isinstance(v, str), f"paths.{k}", "text")
    for k in ("corpus", "collection"):
        if k in doc:
            _str_map(path, k, doc[k])
    for k in ("backends", "presets"):
        if k in doc:
            _obj_map(path, k, doc[k])
    if "daemon" in doc:
        _check(path, isinstance(doc["daemon"], dict), "daemon", "an object")
    if "defaults" in doc:
        d = doc["defaults"]
        _check(path, isinstance(d, dict), "defaults", "an object")
        for k, v in d.items():
            _check(path, k in ("workers", "workers_max"), f"defaults.{k}", "only workers and workers_max")
            _check(path, _is_int(v, 0 if k == "workers" else 1), f"defaults.{k}",
                   "a whole number >= 0 (0 = automatic)" if k == "workers" else "a whole number >= 1")
    if "pool" in doc:
        _validate_pool(doc["pool"], path)
    if "hosts" in doc:
        h = doc["hosts"]
        _check(path, isinstance(h, dict), "hosts", "an object of alias -> object")
        for alias, v in h.items():
            _check(path, isinstance(v, dict), f"hosts.{alias}", "an object")
            for k, x in v.items():
                _check(path, k in HOST_KEYS, f"hosts.{alias}.{k}", f"one of {', '.join(HOST_KEYS)}")
                _check(path, isinstance(x, str), f"hosts.{alias}.{k}", "text")
            _check(path, "destination" in v, f"hosts.{alias}", "a destination (the ssh destination)")
    return doc


def _validate_pool(p: Any, path: Path) -> None:
    _check(path, isinstance(p, dict), "pool", "an object")
    if "file" in p:
        _check(path, set(p) == {"file"} and isinstance(p["file"], str), "pool", 'only {"file": "path"}')
        return
    for k in p:
        _check(path, k in POOL_KEYS, f"pool.{k}", f"one of {', '.join(POOL_KEYS)}, or file")
    eps = p.get("endpoints")
    _check(path, isinstance(eps, list) and len(eps) >= 1, "pool.endpoints", "a non-empty list")
    for i, e in enumerate(eps):
        _check(path, isinstance(e, dict) and isinstance(e.get("name"), str) and e["name"], f"pool.endpoints[{i}]",
               "an object with a name")
    if "workers" in p:
        _check(path, _is_int(p["workers"], 0), "pool.workers", "a whole number >= 0")
    if "defaults" in p:
        _check(path, isinstance(p["defaults"], dict), "pool.defaults", "an object")


def load_settings(path: Path | None = None) -> Settings:
    """Read and validate the settings file. A missing file is an empty Settings; a bad one is a SettingsError."""
    f = path or settings_file()
    if not f.is_file():
        return Settings(f)
    try:
        doc = json.loads(f.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise SettingsError(f"{f}: not valid JSON (line {e.lineno})") from None   # never echo the content
    except OSError as e:
        raise SettingsError(f"{f}: {e.strerror or e}") from None
    return Settings(f, True, validate(doc, f))


def json_schema() -> dict:
    """The JSON schema of the file; ``docs/contracts/settings.schema.json`` is this, written out."""
    text = {"type": "string"}
    host = {"type": "object", "additionalProperties": False, "required": ["destination"],
            "properties": {"destination": {**text, "description": "ssh destination (an alias of ~/.ssh/config or user@host)"},
                           "workspace": {**text, "description": "the lawlean workspace directory on that host"},
                           "profile": {**text, "description": "compute profile name of that host"}}}
    pool_inline = {"type": "object", "additionalProperties": False, "required": ["endpoints"],
                   "properties": {"endpoints": {"type": "array", "minItems": 1,
                                                "items": {"type": "object", "required": ["name"],
                                                          "properties": {"name": {"type": "string", "minLength": 1}}}},
                                  "workers": {"type": "integer", "minimum": 0},
                                  "defaults": {"type": "object"}}}
    pool_file = {"type": "object", "additionalProperties": False, "required": ["file"], "properties": {"file": text}}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "lawlean-settings.schema.json",
        "title": "lawlean user settings (~/.lawlean/settings.json)",
        "description": "Read by lawlean.platform.settings. No secrets: keys whose names look like secrets are refused.",
        "type": "object",
        "additionalProperties": False,
        "patternProperties": {"^_doc": text},
        "properties": {
            "$schema": text,
            "paths": {"type": "object", "additionalProperties": False, "properties": {"data": text, "out": text}},
            "corpus": {"type": "object", "additionalProperties": text},
            "collection": {"type": "object", "additionalProperties": text},
            "backends": {"type": "object", "additionalProperties": {"type": "object"}},
            "presets": {"type": "object", "additionalProperties": {"type": "object"}},
            "daemon": {"type": "object"},
            "defaults": {"type": "object", "additionalProperties": False,
                         "properties": {"workers": {"type": "integer", "minimum": 0},
                                        "workers_max": {"type": "integer", "minimum": 1}}},
            "pool": {"oneOf": [pool_inline, pool_file]},
            "hosts": {"type": "object", "additionalProperties": host},
        },
    }
