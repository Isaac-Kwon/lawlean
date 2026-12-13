# SPDX-License-Identifier: Apache-2.0
"""Compute profiles: hardware described only as a memory budget plus capability flags.

The machine → profile mapping lives in a local TOML file outside every repo (``compute-profiles.local.toml`` at
the workspace root, or ``$LAWLEAN_ML_PROFILES``); ``profiles.example.toml`` shows its shape. Code, records and
documents name profiles only, never machines. This module imports nothing from lawlean.

    from lawlean_ml import profiles
    p = profiles.current()            # $LAWLEAN_ML_PROFILE, or $LAWLEAN_ML_MACHINE looked up in the local file
    p = profiles.get("local-12g")
    profiles.can_run(p, profiles.get("infer-10g"))
"""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

LOCAL_NAME = "compute-profiles.local.toml"
ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Profile:
    name: str
    memory_gb: float           # accelerator memory budget; 0 = no accelerator
    caps: frozenset            # capability flags
    persistent: bool           # False = ephemeral session
    offline: bool              # True = bundle runs only (no network, fixed software stack)
    use: str

    @property
    def ephemeral(self) -> bool:
        return not self.persistent


def _p(name, memory_gb, caps, persistent, offline, use):
    return Profile(name, memory_gb, frozenset(caps.split()), persistent, offline, use)


PROFILES: dict[str, Profile] = {p.name: p for p in (
    _p("infer-10g", 10, "bf16 flash-attn int4-marlin", False, True, "deployment size target; GGUF inference only"),
    _p("train-20g", 20, "bf16 fp8 fp4", True, False, "QLoRA training cap; fast inference"),
    _p("large-unified", 96, "bf16 fp4 unified", True, False, "BF16 LoRA, preference/RL training, teacher and fallback"),
    _p("local-12g", 12, "bf16 fp8 fp4 flash-attn", True, False, "encoders, small SFT, sweeps, GGUF measurement"),
    _p("legacy-15g", 15, "", False, True, "encoders only; GGUF + grammar as last resort"),
    _p("cpu", 0, "", True, False, "rules, triage, eval, smoke tests"),
)}


class ProfileError(ValueError):
    pass


def get(name: str) -> Profile:
    try:
        return PROFILES[name]
    except KeyError:
        raise ProfileError(f"unknown profile {name!r}; known: {', '.join(PROFILES)}") from None


def local_file(path: str | Path | None = None) -> Path | None:
    """The explicit path, $LAWLEAN_ML_PROFILES, or the first LOCAL_NAME found above the repo root."""
    given = path or os.environ.get("LAWLEAN_ML_PROFILES")
    if given:
        return Path(given)
    for d in list(ROOT.parents)[:3]:      # <workspace>/lawlean-ml or <workspace>/.wt/<worktree>
        if (d / LOCAL_NAME).is_file():
            return d / LOCAL_NAME
    return None


def load_machines(path: str | Path | None = None) -> dict[str, dict]:
    """[machines.<name>] tables of the local file ({} without one). Every entry names a known profile.
    The names and descriptions are local data: never copy them into a repository or a record."""
    f = local_file(path)
    if f is None or not f.is_file():
        return {}
    with f.open("rb") as fh:
        machines = tomllib.load(fh).get("machines", {})
    for m in machines.values():
        get(m.get("profile"))
    return machines


def current(name: str | None = None, path: str | Path | None = None) -> Profile:
    name = name or os.environ.get("LAWLEAN_ML_PROFILE")
    if name:
        return get(name)
    machine = os.environ.get("LAWLEAN_ML_MACHINE")
    if machine:
        entry = load_machines(path).get(machine)
        if entry is None:
            raise ProfileError("LAWLEAN_ML_MACHINE names no entry of the local profile file")
        return get(entry["profile"])
    raise ProfileError("no profile: pass a name, or set LAWLEAN_ML_PROFILE or LAWLEAN_ML_MACHINE")


def can_run(have: Profile, need: Profile) -> bool:
    """A job declares the smallest profile it needs: enough memory and every capability it names."""
    return have.memory_gb >= need.memory_gb and need.caps <= have.caps
