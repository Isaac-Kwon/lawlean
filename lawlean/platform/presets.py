# SPDX-License-Identifier: Apache-2.0
"""Named parameter sets: out/presets/<name>.json, plus [presets.*] of the config files (read only)."""
from __future__ import annotations

import json
import re

from jsonschema import Draft202012Validator

from . import runs, stages
from .config import Config

NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


class PresetError(Exception):
    pass


def _check_name(name: str) -> None:
    if not NAME.match(name):
        raise PresetError(f"preset name {name!r} must match {NAME.pattern}")


def save(cfg: Config, name: str, stage_id: str, params: dict, description: str = "") -> dict:
    _check_name(name)
    stage = stages.get(stage_id)
    schema = {k: v for k, v in stage.schema().items() if k != "required"}     # a preset may be partial
    errs = list(Draft202012Validator(schema).iter_errors(params))
    if errs:
        raise PresetError("; ".join(e.message for e in errs))
    doc = {"name": name, "stage": stage_id, "params": params, **({"description": description} if description else {})}
    runs.atomic_write(cfg.out / "presets" / f"{name}.json", runs.dumps(doc))
    return doc


def all_presets(cfg: Config) -> dict[str, dict]:
    found = {n: {"name": n, "params": {}, **v} for n, v in cfg.presets.items()}
    d = cfg.out / "presets"
    if d.is_dir():
        for p in sorted(d.glob("*.json")):
            found[p.stem] = json.loads(p.read_text(encoding="utf-8"))
    return found


def load(cfg: Config, name: str, stage_id: str) -> dict:
    _check_name(name)
    p = all_presets(cfg).get(name)
    if not p:
        raise PresetError(f"no preset {name!r}")
    if p.get("stage") != stage_id:
        raise PresetError(f"preset {name!r} is for stage {p.get('stage')}, not {stage_id}")
    return dict(p.get("params") or {})
