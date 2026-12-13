# SPDX-License-Identifier: Apache-2.0
"""Configuration and secrets.

Precedence, lowest first: built-in defaults, user config, workspace ``lawlean.toml``, environment.

* user config: ``%APPDATA%/lawlean/config.toml`` (Windows), ``~/Library/Application Support/lawlean`` (macOS),
  ``$XDG_CONFIG_HOME/lawlean`` or ``~/.config/lawlean`` elsewhere; override with ``LAWLEAN_USER_CONFIG``.
* workspace: ``LAWLEAN_WORKSPACE``, else the first directory from the current one upwards that has
  ``lawlean.toml``, else the first parent of the checkout that holds ``data/``.
* secrets: ``~/.lawlean/secrets.json`` (override with ``LAWLEAN_SECRETS_FILE``), a flat JSON object such as
  ``{"ANTHROPIC_API_KEY": "..."}``. An environment variable of the same name wins. Keep it outside every repo.

Example ``lawlean.toml``::

    [paths]
    data = "data"            # relative paths are relative to the file that sets them
    out = "out"
    [corpus]
    legalize-kr = "D:/corpus/legalize-kr"
    [backends.local]
    backend = "ollama"
    host = "http://127.0.0.1:11434"
    [presets.pilot]
    stage = "01_enumerate"
    params = { only = ["..."] }
"""
from __future__ import annotations

import json
import os
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

SECRET_NAMES = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY", "LAWGO_OC")


def repo_root() -> Path:
    env = os.environ.get("LAWLEAN_REPO")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def user_config_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "lawlean"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "lawlean"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lawlean"


def user_config_file() -> Path:
    env = os.environ.get("LAWLEAN_USER_CONFIG")
    return Path(env) if env else user_config_dir() / "config.toml"


def find_workspace(start: Path | None = None) -> Path:
    env = os.environ.get("LAWLEAN_WORKSPACE")
    if env:
        return Path(env).resolve()
    here = (start or Path.cwd()).resolve()
    for p in (here, *here.parents):
        if (p / "lawlean.toml").is_file():
            return p
    root = repo_root()
    for p in root.parents:
        if (p / "data" / "legalize-kr").is_dir():
            return p
    return root.parent


@dataclass
class Config:
    workspace: Path
    data: Path
    out: Path
    corpora: dict[str, Path] = field(default_factory=dict)     # explicit paths only
    collections: dict[str, Path] = field(default_factory=dict)
    backends: dict[str, dict] = field(default_factory=dict)
    presets: dict[str, dict] = field(default_factory=dict)
    daemon: dict = field(default_factory=dict)                 # [daemon]: port, origins, limits, caps

    def corpus(self, name: str) -> Path:
        """Lookup order of docs/contracts/dataset.md §2. Missing input is an error."""
        tried = [self.corpora[name]] if name in self.corpora else []
        tried += [self.data / "corpus" / name, self.data / name]
        for p in tried:
            if p.is_dir():
                return p
        raise FileNotFoundError(f"corpus {name} not found (looked in: {', '.join(map(str, tried))})")

    def collection(self, name: str) -> Path:
        tried = [self.collections[name]] if name in self.collections else []
        tried.append(self.data / "collection" / name)
        for p in tried:
            if p.is_dir():
                return p
        raise FileNotFoundError(f"collection {name} not found (looked in: {', '.join(map(str, tried))})")

    def rel(self, p: Path) -> str:
        """Workspace-relative path with '/' (repo files become ``lawlean/<path>``, run.md §3)."""
        p = Path(p).resolve()
        for base, prefix in ((repo_root(), "lawlean/"), (self.workspace.resolve(), "")):
            if p.is_relative_to(base):
                return prefix + p.relative_to(base).as_posix()
        return p.as_posix()


def _read_toml(p: Path) -> dict:
    if not p.is_file():
        return {}
    with p.open("rb") as fh:
        return tomllib.load(fh)


def load(workspace: Path | None = None) -> Config:
    ws = (workspace or find_workspace()).resolve()
    cfg = Config(workspace=ws, data=ws / "data", out=ws / "out")
    for f in (user_config_file(), ws / "lawlean.toml"):
        doc = _read_toml(f)
        base = f.parent
        paths = doc.get("paths", {})
        if "data" in paths:
            cfg.data = (base / paths["data"]).resolve()
        if "out" in paths:
            cfg.out = (base / paths["out"]).resolve()
        cfg.corpora.update({k: (base / v).resolve() for k, v in doc.get("corpus", {}).items()})
        cfg.collections.update({k: (base / v).resolve() for k, v in doc.get("collection", {}).items()})
        cfg.backends.update(doc.get("backends", {}))
        cfg.presets.update(doc.get("presets", {}))
        cfg.daemon.update(doc.get("daemon", {}))
    if os.environ.get("LAWLEAN_DATA"):
        cfg.data = Path(os.environ["LAWLEAN_DATA"]).resolve()
    if os.environ.get("LAWLEAN_OUT"):
        cfg.out = Path(os.environ["LAWLEAN_OUT"]).resolve()
    return cfg


def secrets_file() -> Path:
    env = os.environ.get("LAWLEAN_SECRETS_FILE")
    return Path(env) if env else Path.home() / ".lawlean" / "secrets.json"


def get_secret(name: str) -> str | None:
    if os.environ.get(name):
        return os.environ[name]
    f = secrets_file()
    if not f.is_file():
        return None
    try:
        doc = json.loads(f.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        # never echo the file content: it holds keys
        raise ValueError(f"{f}: not valid JSON (line {e.lineno})") from None
    v = doc.get(name) if isinstance(doc, dict) else None
    return v if isinstance(v, str) and v else None


def secret_env() -> dict[str, str]:
    """Known secrets to add to a child process environment."""
    return {n: v for n in SECRET_NAMES if (v := get_secret(n))}
