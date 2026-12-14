# SPDX-License-Identifier: Apache-2.0
"""Choice providers: the valid values of an option, read from the real state of the workspace.

A provider is a function ``(cfg, **args) -> list[{"value", "label"}]``. Values are what the command takes; labels
are what a person reads. Providers never call the network or a paid API, never return host names, and are cheap:
the run catalog is read once per change of ``out/runs`` and kept in memory.

    choices(cfg, "runs", artifact="laws")        runs whose outputs include the artifact
    choices(cfg, "laws")                         law uid and title of the current enumeration run

``PROVIDERS`` documents each provider (``where`` says where the values come from); ``lawlean-cli schema --json``
publishes those descriptions, never the values.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from lawlean.platform import config, presets, runs, stages


@dataclass(frozen=True)
class Provider:
    name: str
    where: str
    fn: Callable


PROVIDERS: dict[str, Provider] = {}


def provider(name: str, where: str):
    def deco(fn):
        PROVIDERS[name] = Provider(name, where, fn)
        return fn
    return deco


def item(value, label: str = "") -> dict:
    return {"value": str(value), "label": label or str(value)}


# ---------- the run catalog (cached by the state of out/runs) ----------

_cache: dict = {}


def _stamp(cfg) -> tuple:
    d = cfg.out / "runs"
    try:
        return (str(d), d.stat().st_mtime_ns, len(list(d.iterdir())) if d.is_dir() else 0)
    except OSError:
        return (str(d), 0, 0)


def catalog(cfg) -> list[runs.Run]:
    key = _stamp(cfg)
    if _cache.get("key") != key:
        _cache["key"] = key
        _cache["runs"] = runs.Store(cfg.out, cfg.workspace).all()
    return _cache["runs"]


def current_ids(cfg) -> dict[str, str]:
    d = cfg.out / "current"
    if not d.is_dir():
        return {}
    return {**{p.stem: p.read_text(encoding="utf-8").strip() for p in d.glob("*.txt")},
            **runs.variant_current_ids(cfg.out)}


# ---------- providers ----------

@provider("runs", "Runs in out/runs and out/legacy. Arguments: stage (several separated by commas), artifact (the run must output it; several separated by commas mean any of them), stage, "
                  "status (default succeeded). The run that is current for its stage is marked.")
def p_runs(cfg, artifact: str | None = None, stage: str | None = None, status: str | None = "succeeded", **_):
    cur = set(current_ids(cfg).values())
    out = []
    for r in reversed(catalog(cfg)):
        if status and r.status not in (status, "ok" if status == "succeeded" else status):   # "ok": runs made by a script run alone
            continue
        if stage and r.stage not in stage.split(","):
            continue
        if artifact and not any(o.get("artifact") in artifact.split(",") for o in r.m["outputs"]):
            continue
        out.append(item(r.id, f"{r.stage}  {r.m['created_at'][:16]}{'  (current)' if r.id in cur else ''}"))
    return out


@provider("run_stages", "Stage and tool ids of the stage registry (lawlean-cli stages ls).")
def p_run_stages(cfg, **_):
    return [item(s.id, s.title) for s in stages.STAGES]


@provider("laws", "Laws of the current 01_enumerate run: uid and title (the corpus at the pinned commit).")
def p_laws(cfg, **_):
    cur = current_ids(cfg).get("01_enumerate")
    r = next((r for r in catalog(cfg) if r.id == cur), None)
    if not r or not r.outputs("laws"):
        return []
    key = ("laws", r.id)
    if key not in _cache:
        rows = []
        with r.path(r.outputs("laws")[0]).open(encoding="utf-8") as fh:
            for ln in fh:
                d = json.loads(ln)
                rows.append(item(d["uid"], f"{d['title']}  {d.get('kind') or ''}".strip()))
        _cache[key] = rows
    return _cache[key]


@provider("corpora", "Corpora pinned in corpus.lock.json, with whether a checkout is present.")
def p_corpora(cfg, **_):
    lock = json.loads((config.repo_root() / "corpus.lock.json").read_text(encoding="utf-8"))
    out = []
    for c in lock["corpora"]:
        try:
            cfg.corpus(c["name"])
            here = "checked out"
        except FileNotFoundError:
            here = "not found"
        out.append(item(c["name"], f"pinned {c['commit'][:8]}  {here}"))
    return out


@provider("corpus_kinds", "Corpus kinds of the pipeline: law, admrule, ordinance, precedent.")
def p_corpus_kinds(cfg, **_):
    return [item(k) for k in ("law", "admrule", "ordinance", "precedent")]


@provider("profiles", "Compute profile names of lawlean-ml (names and memory budgets only, never machines). "
                      "Empty when lawlean-ml is not installed.")
def p_profiles(cfg, **_):
    from lawlean.platform import mlpath
    ml = mlpath.ml_dir(cfg.workspace)
    if ml is not None and str(ml) not in sys.path:
        sys.path.append(str(ml))
    try:
        from lawlean_ml import profiles as ml_profiles
    except ImportError:
        return []
    return [item(p.name, f"{p.memory_gb:g} GB  {p.use}") for p in ml_profiles.PROFILES.values()]


@provider("hosts", "Remote host aliases of hosts.local.toml in the workspace, with the compute profile of each (no machine "
                   "names, no paths). `local` is this computer.")
def p_hosts(cfg, **_):
    from lawlean.platform import hosts
    out = [item(hosts.LOCAL, "this computer")]
    try:
        out += [item(h.alias, h.profile or "remote host") for h in hosts.load(cfg.workspace).values()]
    except hosts.HostError:
        pass
    return out


@provider("backend_profiles", "Backend sections [backends.*] of the user and workspace configuration (names only).")
def p_backend_profiles(cfg, **_):
    return [item(n, v.get("backend", "")) for n, v in sorted(cfg.backends.items())]


@provider("models", "Model names: priced Anthropic models, models recorded in run manifests, and local model files "
                    "under models/ (names only).")
def p_models(cfg, **_):
    seen: dict[str, str] = {}
    try:
        from lawlean.llm.claude import PRICES
        seen.update({m: "Anthropic, priced" for m in PRICES})
    except ImportError:
        pass
    for r in catalog(cfg):
        m = r.m.get("model")
        name = m.get("name") if isinstance(m, dict) else None
        if isinstance(name, str) and name:
            seen.setdefault(name, "used in a run")
    d = cfg.workspace / "models"
    if d.is_dir():
        for p in sorted(d.iterdir()):
            seen.setdefault(p.stem, "local file")
    return [item(k, v) for k, v in sorted(seen.items())]


@provider("batches", "Anthropic Message Batches recorded in run directories (batches.json, batch_state.json); "
                     "read from the local record, the API is never called.")
def p_batches(cfg, **_):
    found: dict[str, str] = {}
    base = cfg.out / "runs"
    dirs = sorted((d for d in base.iterdir() if d.is_dir()), reverse=True) if base.is_dir() else []
    for d in dirs:
        f = d / "batches.json"
        if f.is_file():
            try:
                for b in json.loads(f.read_text(encoding="utf-8")):
                    found.setdefault(b["id"], f"{b.get('status', '')}  {str(b.get('created_at', ''))[:10]}  {d.name}")
            except (ValueError, KeyError, TypeError):
                pass
        f = d / "batch_state.json"
        if f.is_file():
            try:
                for rd in json.loads(f.read_text(encoding="utf-8")).get("rounds", []):
                    for bid in rd.get("ids", []):
                        found.setdefault(bid, f"round {rd.get('round', '')}  {d.name}")
            except (ValueError, TypeError, AttributeError):
                pass
    return [item(k, v) for k, v in found.items()]


@provider("presets", "Saved parameter sets: out/presets and [presets.*] of the configuration. Argument: stage.")
def p_presets(cfg, stage: str | None = None, **_):
    return [item(n, p.get("description") or p.get("stage", "")) for n, p in sorted(presets.all_presets(cfg).items())
            if not stage or p.get("stage") == stage]


@provider("lawgo_targets", "Target names of the law.go.kr collector catalog (scripts/lawgo_catalog.py).")
def p_lawgo_targets(cfg, **_):
    path = config.repo_root() / "scripts" / "lawgo_catalog.py"
    if "lawgo_targets" not in _cache:
        spec = importlib.util.spec_from_file_location("_lawlean_lawgo_catalog", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        _cache["lawgo_targets"] = [item(s.name, f"{s.kind}, stage {s.stage}") for s in mod.specs()]
    return _cache["lawgo_targets"]


@provider("workspace_repos", "Sibling repositories of the workspace that take exported files: lawlean-data "
                             "and lawlean-lean.")
def p_workspace_repos(cfg, **_):
    return [item(n, "checkout present") for n in ("lawlean-data", "lawlean-lean") if (cfg.workspace / n).is_dir()]


@provider("lean_dirs", "Directories that hold a Lean project (lakefile): the lawlean repository and sibling repos.")
def p_lean_dirs(cfg, **_):
    out = []
    for base in (config.repo_root() / "lean", cfg.workspace / "lawlean-lean"):
        if base.is_dir():
            out.append(item(cfg.rel(base), "Lean project"))
    return out


@provider("data_dirs", "The data directory and the corpus and collection directories below it.")
def p_data_dirs(cfg, **_):
    d = cfg.data
    return [item(cfg.rel(p), "data") for p in [d, *sorted(q for q in d.iterdir() if q.is_dir())]] if d.is_dir() else []


@provider("out_dirs", "The run directory (out/runs) and the output directory (out).")
def p_out_dirs(cfg, **_):
    return [item(cfg.rel(cfg.out / "runs"), "all runs"), item(cfg.rel(cfg.out), "outputs")]


@provider("sym_runs", "Runs that hold sym answers (artifact sym_answers), newest first.")
def p_sym_runs(cfg, **_):
    return p_runs(cfg, artifact="sym_answers")


@provider("boolean", "A switch: true or false.")
def p_boolean(cfg, **_):
    return [item("true"), item("false")]


def choices(cfg, name: str, **args) -> list[dict]:
    if name not in PROVIDERS:
        raise KeyError(f"unknown choice provider {name!r}")
    return PROVIDERS[name].fn(cfg, **args)
