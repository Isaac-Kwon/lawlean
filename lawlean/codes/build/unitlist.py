# SPDX-License-Identifier: Apache-2.0
"""Unit listing of the six codes (F6.1 output `units_<code>.jsonl`) as the build's reference.

Fields used per row: unit_id, code, kind, parent_id, article_id, title, path, order, text, text_sha256, deleted,
children, future_tag, subtree_sha256 (articles). Any listing with these fields works (the tests use a small fixture).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

# Korean name -> (ascii id used in chunk ids, Lean directory/module name, listing file)
CODES = {
    "헌법": ("constitution", "Constitution"),
    "민법": ("civil", "Civil"),
    "상법": ("commercial", "Commercial"),
    "형법": ("criminal", "Criminal"),
    "민사소송법": ("civil_procedure", "CivilProcedure"),
    "형사소송법": ("criminal_procedure", "CriminalProcedure"),
}
# Order in which a later code may reuse the words of an earlier one.
CODE_ORDER = ["헌법", "민법", "상법", "형법", "민사소송법", "형사소송법"]
BY_ASCII = {a: k for k, (a, _) in CODES.items()}
REQUIRED = ("unit_id", "code", "kind", "article_id", "order", "text", "text_sha256", "deleted", "children")


class UnitListError(Exception):
    pass


@dataclass
class CodeUnits:
    code: str
    rows: list[dict]
    by_id: dict[str, dict] = field(default_factory=dict)
    articles: list[dict] = field(default_factory=list)
    law: str = ""

    def __post_init__(self) -> None:
        self.rows.sort(key=lambda r: r["order"])
        self.by_id = {r["unit_id"]: r for r in self.rows}
        self.articles = [r for r in self.rows if r["kind"] == "article"]
        self.law = self.rows[0]["unit_id"].split(".")[0] if self.rows else ""

    def subtree(self, uid: str) -> list[dict]:
        out, stack = [], [uid]
        while stack:
            r = self.by_id[stack.pop(0)]
            out.append(r)
            stack = list(r["children"]) + stack
        return out

    def full(self, short: str) -> str:
        """`A12_2.P1` -> `L001444.A12_2.P1`; a full id is returned unchanged."""
        return short if short.startswith("L") and "." in short and short.split(".")[0][1:].isdigit() else f"{self.law}.{short}"

    def short(self, uid: str) -> str:
        return uid.split(".", 1)[1] if "." in uid else uid


def load_code(path: Path, code: str | None = None) -> CodeUnits:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        r = json.loads(line)
        missing = [k for k in REQUIRED if k not in r]
        if missing:
            raise UnitListError(f"{path}:{n}: row lacks {missing}")
        rows.append(r)
    if not rows:
        raise UnitListError(f"{path}: empty")
    code = code or rows[0]["code"]
    return CodeUnits(code, rows)


def load_dir(d: Path, codes: list[str] | None = None) -> dict[str, CodeUnits]:
    """All `units_<ascii>.jsonl` of a directory (by code name); missing codes are left out."""
    out: dict[str, CodeUnits] = {}
    for ko, (asc, _) in CODES.items():
        if codes and ko not in codes:
            continue
        p = d / f"units_{asc}.jsonl"
        if p.exists():
            out[ko] = load_code(p, ko)
    if not out:
        raise UnitListError(f"{d}: no units_<code>.jsonl found")
    return out


def check_integrity(cu: CodeUnits) -> list[str]:
    """Rows whose stored text hash is not the sha256 of the stored text (the listing is not self-consistent)."""
    bad = []
    for r in cu.rows:
        if hashlib.sha256(r["text"].encode("utf-8")).hexdigest() != r["text_sha256"]:
            bad.append(r["unit_id"])
    return bad


def find_latest_listing(runs_dir: Path) -> Path | None:
    """Newest `*codes_units*` run directory that holds a units listing."""
    cands = sorted(p for p in runs_dir.glob("*codes_units*") if (p / "units_constitution.jsonl").exists())
    return cands[-1] if cands else None
