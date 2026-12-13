# SPDX-License-Identifier: Apache-2.0
"""Corpus pin check before a stage runs (the logic of scripts/dev/check_pins.py, per corpus)."""
from __future__ import annotations

import importlib.util
import json

from . import runs
from .config import Config, repo_root


class PinError(Exception):
    pass


def lock_path():
    return repo_root() / "corpus.lock.json"


def lock_sha256() -> str:
    return runs.sha256_bytes(lock_path().read_bytes().replace(b"\r\n", b"\n"))


def pinned() -> dict[str, str]:
    doc = json.loads(lock_path().read_text(encoding="utf-8"))
    return {c["name"]: c["commit"] for c in doc["corpora"]}


def pinned_at() -> str:
    return json.loads(lock_path().read_text(encoding="utf-8"))["pinned_at"]


def _check_pins_module():
    spec = importlib.util.spec_from_file_location("lawlean_check_pins", repo_root() / "scripts" / "dev" / "check_pins.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verify(cfg: Config, names: set[str]) -> list[dict]:
    """[{name, commit}] for the corpora in `names`; raises PinError on a missing pin, path or mismatch."""
    check = _check_pins_module()
    pins, out = pinned(), []
    for name in sorted(names):
        if name not in pins:
            raise PinError(f"pin_mismatch: corpus {name} has no pin in corpus.lock.json")
        try:
            repo = cfg.corpus(name)
            head = check.git(repo, "rev-parse", "HEAD").strip()
        except (FileNotFoundError, RuntimeError) as e:
            raise PinError(f"pin_mismatch: {name}: {e}") from None
        if head != pins[name]:
            raise PinError(f"pin_mismatch: {name}: HEAD {head[:12]} != pin {pins[name][:12]}")
        out.append({"name": name, "commit": head})
    return out
