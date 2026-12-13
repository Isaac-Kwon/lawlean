# SPDX-License-Identifier: Apache-2.0
"""Experiment record lawlean-ml.experiment/v1.

One JSON object per experiment (training, evaluation or measurement):

  {schema, id, created, kind,
   data:  [{run_id, manifest_sha256}],     # lawlean runs, by id and hash only
   sym:   {version, files},                 # IR version of the targets (bridge.ir_schema)
   base_model, hyperparameters, profile,    # profile name, never a machine
   libraries: {name: version},
   eval:  {score name: value},
   notes}

A record holds no hostname, user name or absolute path; validate() refuses one that does.
"""
from __future__ import annotations

import datetime as dt
import json
from importlib import metadata
from pathlib import Path

from . import privacy, profiles

SCHEMA = "lawlean-ml.experiment/v1"
KINDS = ("triage", "eval", "train", "measure", "data")
KEYS = ("schema", "id", "created", "kind", "data", "sym", "base_model", "hyperparameters", "profile",
        "libraries", "eval", "notes")


def library_versions(names) -> dict[str, str]:
    out = {}
    for name in names:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = None
    return out


def record(ident: str, kind: str, profile: str, *, data=(), sym=None, base_model=None, hyperparameters=None,
           libraries=(), scores=None, notes="") -> dict:
    """Build and validate one record. `libraries` is a list of distribution names; versions are looked up."""
    rec = {"schema": SCHEMA, "id": ident, "created": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           "kind": kind, "data": list(data), "sym": sym, "base_model": base_model,
           "hyperparameters": hyperparameters or {}, "profile": profile,
           "libraries": library_versions(libraries), "eval": scores or {}, "notes": notes}
    problems = validate(rec)
    if problems:
        raise ValueError("; ".join(problems))
    return rec


def validate(rec: dict) -> list[str]:
    errs = []
    if rec.get("schema") != SCHEMA:
        errs.append(f"schema must be {SCHEMA}")
    errs += [f"missing {k}" for k in KEYS if k not in rec]
    errs += [f"unknown field {k}" for k in rec if k not in KEYS]
    if rec.get("kind") not in KINDS:
        errs.append(f"kind must be one of {', '.join(KINDS)}")
    if rec.get("profile") not in profiles.PROFILES:
        errs.append("profile must be a profile name")
    for d in rec.get("data") or []:
        if not isinstance(d, dict) or set(d) != {"run_id", "manifest_sha256"}:
            errs.append("data entries are {run_id, manifest_sha256}")
    text = json.dumps(rec, ensure_ascii=False).replace("\\\\", "\\")
    errs += [f"privacy: {kind}" for kind, _ in privacy.scan_text(text, privacy.denylist())]
    return errs


def write(rec: dict, directory: Path) -> Path:
    problems = validate(rec)
    if problems:
        raise ValueError("; ".join(problems))
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{rec['id']}.experiment.json"
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path
