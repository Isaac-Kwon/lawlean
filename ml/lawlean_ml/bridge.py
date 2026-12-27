# SPDX-License-Identifier: Apache-2.0
"""Access to the lawlean package (slot segmentation, article store, formula parser, prompts).

lawlean-ml lives in the lawlean repository as ``ml/``, so the repository is this directory's parent. Order: $LAWLEAN_REPO,
the parent of ``ml/``, then ``lawlean`` beside this directory (the former sibling-repository layout). The repo is only
read: bytecode writing is switched off before its modules are imported.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def repo() -> Path:
    env = os.environ.get("LAWLEAN_REPO")
    for p in ([Path(env)] if env else [ROOT.parent, ROOT.parent / "lawlean", ROOT.parent.parent / "lawlean"]):
        if (p / "lawlean" / "corpus" / "slots.py").is_file():
            return p
    raise SystemExit("lawlean repo not found: set LAWLEAN_REPO")


sys.dont_write_bytecode = True
sys.path.insert(0, str(repo()))

from lawlean.corpus.ids import make_uid  # noqa: E402
from lawlean.corpus.slots import article_slots  # noqa: E402
from lawlean.lean.symir import Parser, SymError  # noqa: E402
from lawlean.graph import legal  # noqa: E402
from lawlean.llm.claude import results_from_file  # noqa: E402
from lawlean.llm.store import Store  # noqa: E402


# sym/v1 = the sym grammar and prompt of lawlean commit 79968e2: sha256 of the files with LF line ends
SYM_V1 = {
    "lawlean/lean/symir.py": "06e8d65b64041b411ea55370a3faebf9bf7a6cee14e7df49b8847dc749ee7a5d",
    "prompts/task_sym.md": "90ae4b3642293a2663e16e575448fa851e38f0c681e4ffae5e023a43aaedea44",
    "prompts/schemas/ir.json": "7b6dfec2732325a510dd8c8beb07830f3662b340d38602d3ccf3a0e0e264ca6a",
}


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def ir_schema() -> dict:
    """Identity of the IR the targets are written in: the hashes of the three lawlean files that define it.
    `drift` names those that differ from sym/v1; whether that makes a new version is the owner's call."""
    files = {name: file_sha256(repo() / name) for name in SYM_V1}
    return {"name": "sym", "version": "sym/v1", "files": files,
            "drift": sorted(n for n in SYM_V1 if files[n] != SYM_V1[n]),
            "prompt_sha256": files["prompts/task_sym.md"]}


_sym_trial = None


def sym_trial():
    """lawlean scripts/sym_trial.py: the validator of one answer (structure, then the Lean emitter)."""
    global _sym_trial
    if _sym_trial is None:
        spec = importlib.util.spec_from_file_location("lawlean_sym_trial", repo() / "scripts" / "sym_trial.py")
        _sym_trial = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_sym_trial)
    return _sym_trial


class SplitSlots(ValueError):
    """An answer made with split slots (corpus.slots.article_slots(split=True)); ml still segments without them."""


def require_unsplit(answer, where: str = "") -> None:
    """Fail loudly instead of joining an answer to the wrong clause: a lettered slot id (N3b) exists only in the
    split segmentation, and in such an answer N3 covers less than ml's N3."""
    rows = answer.get("norms") if isinstance(answer, dict) else None
    for n in rows if isinstance(rows, list) else []:
        slot = n.get("slot") if isinstance(n, dict) else None
        if isinstance(slot, str) and slot[-1:].isalpha():
            raise SplitSlots(f"{where or 'answer'}: slot {slot} is of the split segmentation, which ml does not read yet")


def validate(answer: dict, uid: str, slots: list[dict], law_id: str) -> tuple[dict, list[str]]:
    """lawlean's validator on one answer by itself (no law lexicon: unknown symbols are auto-declared by the
    emitter). tgt / obj axes are not required, as in lawlean's own recheck. Returns (doc, errors); the answer is
    not modified."""
    require_unsplit(answer, uid)
    empty = {"norms": [], "sanctions": [], "deemings": []}
    try:
        return sym_trial().check(copy.deepcopy(answer), uid, slots, [], uid.split(".")[0], empty, require_axes=False)
    except Exception as e:  # noqa: BLE001 — a malformed answer is a failed answer
        return {}, [f"malformed answer: {type(e).__name__}: {str(e)[:120]}"]


__all__ = ["make_uid", "article_slots", "Parser", "SymError", "results_from_file", "Store", "ir_schema", "repo",
           "legal", "validate", "SplitSlots", "require_unsplit", "sym_trial", "file_sha256"]
