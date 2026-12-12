"""Access to the sibling lawlean repo (slot segmentation, article store, formula parser, prompts).

The repo is found through $LAWLEAN_REPO, else ../lawlean next to this repo. It is only read: bytecode writing is
switched off before its modules are imported.
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def repo() -> Path:
    env = os.environ.get("LAWLEAN_REPO")
    for p in ([Path(env)] if env else [ROOT.parent / "lawlean", ROOT.parent.parent / "lawlean"]):
        if (p / "lawlean" / "corpus" / "slots.py").is_file():
            return p
    raise SystemExit("lawlean repo not found: set LAWLEAN_REPO")


sys.dont_write_bytecode = True
sys.path.insert(0, str(repo()))

from lawlean.corpus.ids import make_uid  # noqa: E402
from lawlean.corpus.slots import article_slots  # noqa: E402
from lawlean.lean.symir import Parser, SymError  # noqa: E402
from lawlean.llm.claude import results_from_file  # noqa: E402
from lawlean.llm.store import Store  # noqa: E402


def ir_schema() -> dict:
    """Identity of the IR the targets are written in. The schema is not frozen, so the prompt hash stands in."""
    prompt = repo() / "prompts" / "task_sym.md"
    return {"name": "sym", "frozen": False, "prompt_sha256": hashlib.sha256(prompt.read_bytes()).hexdigest()}


__all__ = ["make_uid", "article_slots", "Parser", "SymError", "results_from_file", "Store", "ir_schema", "repo"]
