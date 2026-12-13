# SPDX-License-Identifier: Apache-2.0
"""The separate Lean tree (export.md §1, "Two trees"): its export.json, and splitting a single tree into two."""
from __future__ import annotations

import gzip
import json
import shutil
from pathlib import Path

from lawlean.export.serial import ExportError, json_doc, write_bytes

SCHEMA = "lawlean.lean/v1"
URL = "../lawlean-lean/"  # where the data tree says its Lean files are, relative to itself
DATA_ROOTS = ("export.json", "provenance.json", "laws", "index", "parquet")


def is_lean(rel: str) -> bool:
    parts = rel.split("/")
    return len(parts) > 3 and parts[0] == "laws" and parts[2] == "lean"


def check_apart(data: Path, lean: Path) -> None:
    a, b = data.resolve(), lean.resolve()
    if a == b or a in b.parents or b in a.parents:
        raise ExportError("the data tree and the Lean tree must be separate directories")


def lean_export(lean: Path, data_doc: dict) -> dict:
    """export.json of the Lean tree, counted from the files in it. `data_doc` is the data tree's export.json."""
    groups, files, decls = set(), 0, 0
    for p in sorted((lean / "laws").rglob("*")):
        if not p.is_file():
            continue
        files += 1
        groups.add(p.relative_to(lean / "laws").parts[0])
        if p.name in ("index.json", "index.json.gz"):
            raw = p.read_bytes()
            decls += len(json.loads(gzip.decompress(raw) if p.suffix == ".gz" else raw)["decls"])
    doc = {"schema": SCHEMA, "source_runs": data_doc["source_runs"], "exporter": data_doc["exporter"],
           "counts": {"groups": len(groups), "files": files, "decls": decls}}
    if data_doc.get("encoding"):
        doc["encoding"] = data_doc["encoding"]
    return doc


def write_lean_export(lean: Path, data_doc: dict) -> None:
    write_bytes(lean, "export.json", json_doc(lean_export(lean, data_doc)))


def plan(source: Path) -> list[tuple[str, int]]:
    """(relative path, bytes) of every file of the single tree, export.json left out (it is written anew)."""
    if not (source / "export.json").is_file():
        raise ExportError(f"{source} has no export.json")
    out = []
    for root in DATA_ROOTS:
        top = source / root
        for p in sorted(top.rglob("*")) if top.is_dir() else [top] if top.is_file() else []:
            if p.is_file():
                out.append((p.relative_to(source).as_posix(), p.stat().st_size))
    return [x for x in out if x[0] != "export.json"]


def split(source: Path, data: Path, lean: Path, progress=lambda done, total, rel: None) -> dict:
    """Copy `source` (only read) into a data tree and a Lean tree. Files are copied as stored, so a packed tree
    gives two packed trees. Returns {"data": {files, bytes}, "lean": {files, bytes}}."""
    files = plan(source)
    doc = json.loads((source / "export.json").read_text(encoding="utf-8"))
    if doc.get("lean"):
        raise ExportError("this tree is already split")
    for d in (data, lean):
        check_apart(source, d)
        if d.exists() and any(d.iterdir()):
            raise ExportError(f"{d} is not empty; a split is written into new directories")
    check_apart(data, lean)
    made: set[Path] = set()
    stats = {"data": {"files": 0, "bytes": 0}, "lean": {"files": 0, "bytes": 0}}
    for n, (rel, size) in enumerate(files, 1):
        side = "lean" if is_lean(rel) else "data"
        target = (lean if side == "lean" else data) / rel
        if target.parent not in made:
            target.parent.mkdir(parents=True, exist_ok=True)
            made.add(target.parent)
        shutil.copyfile(source / rel, target)
        stats[side]["files"] += 1
        stats[side]["bytes"] += size
        progress(n, len(files), rel)
    lean.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    write_lean_export(lean, doc)
    write_bytes(data, "export.json", json_doc({**doc, "lean": {"url": URL}}))
    for side, root in (("data", data), ("lean", lean)):
        stats[side]["files"] += 1
        stats[side]["bytes"] += (root / "export.json").stat().st_size
    return stats
