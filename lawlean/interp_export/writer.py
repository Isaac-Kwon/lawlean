# SPDX-License-Identifier: Apache-2.0
"""Write the export: content-addressed blobs per track, the stage indexes, the by-law split of large files."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import index as idx
from .measure import STUDIES, domain
from .scan import FileRec, RunRec
from .stagemap import StageMap


def blob_rel(dom: str, sha: str) -> str:
    return f"blobs/{dom}/{sha[:2]}/{sha}"


def _jdump(doc) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def _put(dest: Path, rel: str, text: str, dry: bool) -> int:
    if not dry:
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    return len(text.encode("utf-8"))


def split_file(f: FileRec, smap: StageMap, dom: str, dest: Path | None) -> dict:
    """Split a .jsonl by the law key of its rows: one part blob per law value (rows in file order) and `order`, the
    run-length list [[part index, row count], ...] that restores the original row order. Returns the index record, or
    {"unsplittable": why}. With dest None nothing is written (the record is the same)."""
    if f.path.suffix.lower() != ".jsonl":
        return {"unsplittable": f"{f.path.suffix or 'no extension'} is not line-splittable"}
    keys = smap.doc["law_json_keys"]
    by = None
    names: list[str] = []
    hashes: list = []
    sizes: list[int] = []
    lines: list[int] = []
    handles: list = []
    order: list[list[int]] = []
    tmp = (dest / "blobs" / dom / ".tmp") if dest else None
    if tmp:
        tmp.mkdir(parents=True, exist_ok=True)
    try:
        with f.path.open("rb") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except ValueError:
                    row = None
                if by is None:
                    if not isinstance(row, dict):
                        return {"unsplittable": "first line is not a JSON object"}
                    by = next((k for k in keys if k in row), None)
                    if by is None:
                        return {"unsplittable": f"no law key ({', '.join(keys)}) in the first row"}
                val = str(row.get(by)) if isinstance(row, dict) and by in row else "_unparsed"
                if val not in names:
                    names.append(val)
                    hashes.append(hashlib.sha256())
                    sizes.append(0)
                    lines.append(0)
                    handles.append((tmp / f"part{len(names) - 1}").open("wb") if tmp else None)
                i = names.index(val)
                hashes[i].update(line)
                sizes[i] += len(line)
                lines[i] += 1
                if handles[i]:
                    handles[i].write(line)
                if order and order[-1][0] == i:
                    order[-1][1] += 1
                else:
                    order.append([i, 1])
    finally:
        for h in handles:
            if h:
                h.close()
    parts = []
    for i, name in enumerate(names):
        sha = hashes[i].hexdigest()
        if tmp:
            target = dest / blob_rel(dom, sha)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(tmp / f"part{i}", target)
        parts.append({"law": name, "sha256": sha, "size": sizes[i], "lines": lines[i], "blob": blob_rel(dom, sha)})
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"by": by, "parts": parts, "order": order, "whole_sha256": f.sha256, "whole_size": f.size}


def reassemble(dest: Path, split: dict, out: Path) -> str:
    """Rebuild the whole file from its part blobs and the order list; returns the sha256 of the result."""
    h = hashlib.sha256()
    files = [(dest / p["blob"]).open("rb") for p in split["parts"]]
    try:
        with out.open("wb") as o:
            for i, count in split["order"]:
                for _ in range(count):
                    line = files[i].readline()
                    h.update(line)
                    o.write(line)
    finally:
        for fh in files:
            fh.close()
    return h.hexdigest()


@dataclass
class Result:
    blobs: int = 0
    blob_bytes: int = 0
    index_files: int = 0
    index_bytes: int = 0
    split_files: int = 0
    reused: int = 0
    warnings: list[str] = field(default_factory=list)
    not_written: list[dict] = field(default_factory=list)

    def asdict(self) -> dict:
        return dict(self.__dict__)


def export(recs: list[RunRec], smap: StageMap, dest: Path, dry: bool = False, split_bytes: int | None = None,
           progress: Callable[[str, int, int], None] | None = None, aliases: dict[str, str] | None = None, aliases_source: str | None = None) -> Result:
    thr = split_bytes or smap.split_threshold
    res = Result()
    uniq: dict[tuple[str, str], FileRec] = {}
    for r in recs:
        if r.placement.scope in ("in", "study"):
            dom = domain(r)
            for f in r.files:
                uniq.setdefault((dom, f.sha256), f)
    splits: dict = {}
    todo = sorted(uniq.items(), key=lambda kv: kv[0])
    for n, ((dom, sha), f) in enumerate(todo):
        if progress:
            progress("blobs", n + 1, len(todo))
        target = dest / blob_rel(dom, sha)
        if f.size > thr:
            sp = split_file(f, smap, dom, None if dry else dest)
            if "parts" in sp:
                splits[(dom, sha)] = sp
                res.split_files += 1
                for part in sp["parts"]:
                    res.blobs += 1
                    res.blob_bytes += part["size"]
                    if part["size"] > thr:
                        res.warnings.append(f"part {part['law']} of {f.rel} is still over the threshold")
                continue
            if f.size > smap.github_limit:
                res.not_written.append({"domain": dom, "file": f.rel, "sha256": sha, "size": f.size, "why": sp["unsplittable"]})
                continue
            res.warnings.append(f"{f.rel} ({f.size} bytes) is over the split threshold and cannot be split: {sp['unsplittable']}")
        if not dry and target.exists():
            res.reused += 1
            continue
        if not dry:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f.path, target)
        res.blobs += 1
        res.blob_bytes += f.size
    if not dry:
        for (dom, sha), sp in splits.items():
            tmp = dest / "reassemble.tmp"
            got = reassemble(dest, sp, tmp)
            tmp.unlink()
            if got != sha:
                raise RuntimeError(f"split of {sha} does not reassemble (got {got})")
    laws = idx.build_indexes(recs, smap, splits)
    studies = idx.build_study_indexes(recs, smap, splits)

    def put(rel: str, doc) -> None:
        res.index_bytes += _put(dest, rel, _jdump(doc), dry)
        res.index_files += 1

    for (law, track), doc in laws.items():
        put(f"laws/{law}/{track}/stages.json", doc)
    for stage, doc in studies.items():
        put(f"studies/{stage}/stages.json", doc)
    put("out_of_scope.json", [{"run_id": r.run_id, "stage": r.placement.stage, "reason": r.placement.reason,
                               "category": "assets" if r.placement.stage == "assets" else "out_of_scope",
                               "bytes": r.out_bytes, "manifest_sha256": r.manifest_sha256}
                              for r in recs if r.placement.scope == "out"])
    put("unplaced.json", [{"run_id": r.run_id, "stage": r.placement.stage, "model": r.placement.model,
                           "reason": r.placement.reason} for r in recs if r.placement.scope == "unplaced"])
    put("skipped.json", [{"run_id": r.run_id, "stage": r.placement.stage, "status": r.status, "reason": r.placement.reason}
                         for r in recs if r.placement.scope == "skipped"])
    put("not_written.json", res.not_written)
    put("index.json", {"schema": "lawlean.interp-export-index/v1", "tracks": smap.tracks, "studies": sorted(studies),
                       "map_sha256": hashlib.sha256(json.dumps(smap.doc, sort_keys=True).encode()).hexdigest(),
                       "override_sha256": smap.override_sha256,
                       "laws": {f"{law}/{track}": len(d["entries"]) for (law, track), d in laws.items()},
                       "aliases": dict(sorted((aliases or {}).items())),
                       **({"aliases_source": aliases_source} if aliases_source else {}),
                       "split_files": res.split_files, "blobs": res.blobs})
    return res
