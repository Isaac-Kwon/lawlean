# SPDX-License-Identifier: Apache-2.0
"""Configuration and secrets.

Precedence, lowest first: built-in defaults, ``~/.lawlean/settings.json``, the OS user config (``config.toml``, the
older form), workspace ``lawlean.toml``, environment, command-line flags.

* settings.json: ``~/.lawlean/settings.json`` (override with ``LAWLEAN_SETTINGS_FILE``); format in
  ``lawlean/platform/settings.py`` and ``docs/contracts/settings.schema.json``. It also holds ``defaults``
  (workers, workers_max), ``pool`` and ``hosts``; see ``settings_workers``, ``settings_workers_max``,
  ``pool_setting`` and ``hosts``.
* OS user config (older form): ``%APPDATA%/lawlean/config.toml`` (Windows), ``~/Library/Application Support/lawlean`` (macOS),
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

from lawlean.platform import settings as _settings
from lawlean.platform.settings import SettingsError  # noqa: F401  (re-exported)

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
    workers: int = 0                                           # settings.json defaults.workers (0 = automatic)
    workers_max: int = 0                                       # settings.json defaults.workers_max (0 = not set)
    pool: dict | None = None                                   # settings.json pool, inline object
    pool_file: Path | None = None                              # settings.json pool {"file": ...}
    sources: dict[str, str] = field(default_factory=dict)      # dotted key -> file, "env NAME" or "built-in default"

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


def settings_file() -> Path:
    return _settings.settings_file()


def _resolve(base: Path, value: str) -> Path:
    return (base / Path(value).expanduser()).resolve()


def load(workspace: Path | None = None) -> Config:
    ws = (workspace or find_workspace()).resolve()
    cfg = Config(workspace=ws, data=ws / "data", out=ws / "out")
    src = cfg.sources
    src["paths.data"] = src["paths.out"] = "built-in default"
    st = _settings.load_settings()
    # settings.json first (lowest), then the older config.toml, then the workspace file
    layers: list[tuple[Path, dict, str]] = [(st.base, st.data, str(st.path))]
    for f in (user_config_file(), ws / "lawlean.toml"):
        layers.append((f.parent, _read_toml(f), str(f)))
    for base, doc, label in layers:
        paths = doc.get("paths", {})
        if "data" in paths:
            cfg.data = _resolve(base, paths["data"])
            src["paths.data"] = label
        if "out" in paths:
            cfg.out = _resolve(base, paths["out"])
            src["paths.out"] = label
        for section, target in (("corpus", cfg.corpora), ("collection", cfg.collections)):
            for k, v in doc.get(section, {}).items():
                target[k] = _resolve(base, v)
                src[f"{section}.{k}"] = label
        for section, target in (("backends", cfg.backends), ("presets", cfg.presets)):
            for k, v in doc.get(section, {}).items():
                target[k] = v
                src[f"{section}.{k}"] = label
        for k, v in doc.get("daemon", {}).items():
            cfg.daemon[k] = v
            src[f"daemon.{k}"] = label
    d = st.data.get("defaults", {})
    cfg.workers, cfg.workers_max = int(d.get("workers", 0)), int(d.get("workers_max", 0))
    for k in ("workers", "workers_max"):
        if k in d:
            src[f"defaults.{k}"] = str(st.path)
    pool = st.data.get("pool")
    if pool:
        src["pool"] = str(st.path)
        if "file" in pool:
            cfg.pool_file = _resolve(st.base, pool["file"])
        else:
            cfg.pool = pool
    if os.environ.get("LAWLEAN_DATA"):
        cfg.data = Path(os.environ["LAWLEAN_DATA"]).resolve()
        src["paths.data"] = "env LAWLEAN_DATA"
    if os.environ.get("LAWLEAN_OUT"):
        cfg.out = Path(os.environ["LAWLEAN_OUT"]).resolve()
        src["paths.out"] = "env LAWLEAN_OUT"
    return cfg


# ---- settings.json values for other code (the flag, then the environment, always win over these) ----

def settings_workers() -> int:
    """``defaults.workers`` of settings.json: the worker count to use when --workers is not given (0 = not set)."""
    return int(_settings.load_settings().section("defaults").get("workers", 0))


def settings_workers_max() -> int:
    """``defaults.workers_max`` of settings.json, for the live worker cap (0 = not set). Lane TD's cap code calls this
    after LAWLEAN_WORKERS_MAX: environment first, then this value, then its own default."""
    return int(_settings.load_settings().section("defaults").get("workers_max", 0))


def pool_setting() -> tuple[dict, str] | None:
    """The backend pool of settings.json as ``(pool_config, source)`` or None. ``{"file": p}`` is read from the file
    (a relative path is relative to settings.json). LAWLEAN_BACKENDS and --backends win over it; the caller checks."""
    st = _settings.load_settings()
    pool = st.data.get("pool")
    if not pool:
        return None
    if "file" in pool:
        f = _resolve(st.base, pool["file"])
        try:
            return json.loads(f.read_text(encoding="utf-8-sig")), str(f)
        except OSError as e:
            raise ValueError(f"{st.path}: pool.file {f}: {e.strerror or e}") from None
        except json.JSONDecodeError as e:
            raise ValueError(f"{f}: not valid JSON (line {e.lineno})") from None
    return pool, str(st.path)


HOSTS_LOCAL = "hosts.local.toml"
PROFILES_LOCAL = "compute-profiles.local.toml"


def hosts(workspace: Path | None = None, with_source: bool = False) -> dict[str, dict]:
    """Remote host aliases: ``{alias: {"destination": ssh destination, "workspace": remote path, "profile": name}}``.

    Merged lowest first: settings.json ``hosts``, a ``[hosts]`` table of ``<W>/compute-profiles.local.toml``, then
    ``<W>/hosts.local.toml`` (a ``[hosts]`` table, or the alias tables at the top). An alias present in a later
    source overrides the keys it sets; the others stay. The returned dicts carry ``"source"`` (the file the alias
    came from last), which readers may ignore.
    """
    ws = (workspace or find_workspace()).resolve()
    out: dict[str, dict] = {}
    for alias, h in _settings.load_settings().section("hosts").items():
        out[alias] = {**h, "source": str(_settings.settings_file())}
    for name, nested in ((PROFILES_LOCAL, True), (HOSTS_LOCAL, False)):
        f = ws / name
        doc = _read_toml(f)
        table = doc.get("hosts") if isinstance(doc.get("hosts"), dict) else (None if nested else doc)
        for alias, h in (table or {}).items():
            if isinstance(h, dict):
                out[alias] = {**out.get(alias, {}), **h, "source": str(f)}
    if not with_source:
        for h in out.values():
            h.pop("source", None)
    return out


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
