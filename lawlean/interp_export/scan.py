# SPDX-License-Identifier: Apache-2.0
"""Scan a runs root: place every run, hash its in-scope files, attribute them to laws, find files to split."""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import symrun
from .stagemap import Placement, StageMap

TEXT_EXT = {".jsonl", ".json", ".tsv", ".csv", ".md", ".lean", ".codes", ".py", ".txt", ".toml"}
_TS = re.compile(r"^(\d{8})-(\d{6})-")
SHARED = "*"      # file of a multi-law run that names no single law: listed under every law of the run
NO_LAW = "_run"   # a run with no law evidence at all, and the run-level files of a run that covers many laws


@dataclass
class FileRec:
    rel: str
    path: Path
    size: int
    sha256: str
    lines: int | None
    law: str
    redacted: bool = False
    orig_sha256: str | None = None      # sha256 of the run file before redaction (set only when redacted)


@dataclass
class RunRec:
    run_id: str
    dir: Path
    placement: Placement
    created: str
    status: str
    manifest_sha256: str | None
    files: list[FileRec] = field(default_factory=list)
    out_bytes: int = 0            # size of an out-of-scope run (not hashed)
    laws: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)   # {"manifest": [...], "paths": [...]}: where the laws came from
    binary_skipped: list[str] = field(default_factory=list)   # unknown binary files kept out of the export
    many: bool = False            # covers more laws than stage_map `shared_max_laws`: run-level files live once, under `_run`
    law_count: int = 0            # number of laws the run covers (set for a many-law run)


def hash_file(path: Path) -> tuple[str, int | None]:
    h, n, count = hashlib.sha256(), 0, path.suffix.lower() in TEXT_EXT
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
            if count:
                n += block.count(b"\n")
        if count and fh.tell() and block and not block.endswith(b"\n"):
            n += 1
    return h.hexdigest(), (n if count else None)


def _created(manifest: dict | None, run_id: str) -> str:
    for k in ("created_at", "started"):
        v = (manifest or {}).get(k)
        if isinstance(v, str) and v:
            return v
    m = _TS.match(run_id)
    return f"{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]}T{m.group(2)[:2]}:{m.group(2)[2:4]}:{m.group(2)[4:]}" if m else ""


def _walk(d: Path) -> list[tuple[str, Path]]:
    out = []
    for dp, dn, fn in os.walk(d):
        dn[:] = [x for x in dn if x not in (".lake", "__pycache__")]
        for f in fn:
            p = Path(dp) / f
            out.append((p.relative_to(d).as_posix(), p))
    return sorted(out)


def scan(root: Path, smap: StageMap, progress: Callable[[str, int, int], None] | None = None,
         complete_only: bool = False, redactor=None, stage_dir: Path | None = None,
         layout: str = "runs", uid_slug: dict[str, str] | None = None) -> list[RunRec]:
    """With a `redactor` (interp_export.redact.Redactor) every in-scope file is redacted before it is hashed: a changed
    file is written under `stage_dir` and the record points there (`redacted`, `orig_sha256`); unknown binary files are
    left out and listed in `RunRec.binary_skipped`.

    Law of a file (docs/interp-export.md): path rule; else the only law the manifest names; else the only law whose unit
    ids fill the file (`uid_slug` {law uid: slug} gives the slug key for every route, path rules and manifest included;
    unknown uids stay as uids); else, when the run names several laws, SHARED (listed under each); else NO_LAW.
    A run that covers more than `shared_max_laws` laws is "many": its per-law files (path rule) go to their law and every
    other file stays run-level (NO_LAW, one `_run` entry, no sniffing, never SHARED). Sniffing is only for runs without
    a path rule."""
    if (redactor is not None or layout == "sym_run") and stage_dir is None:
        raise ValueError("stage_dir is required with a redactor or the sym_run layout")
    dirs = sorted(p for p in root.iterdir() if p.is_dir())
    recs: list[RunRec] = []
    for i, d in enumerate(dirs):
        mp = d / "manifest.json"
        manifest = None
        synth = None
        if layout == "sym_run":
            manifest = symrun.synth_manifest(d)
            mp = stage_dir / "_synth" / d.name / "manifest.json"
            mp.parent.mkdir(parents=True, exist_ok=True)
            mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
            synth = mp
        elif mp.is_file():
            try:
                manifest = json.loads(mp.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                manifest = None
        place = smap.place(manifest, d.name)
        rec = RunRec(symrun.run_id(d.name) if synth else d.name, d, place, _created(manifest, d.name),
                     str((manifest or {}).get("status", "")) if manifest else "",
                     hash_file(mp)[0] if mp.is_file() else None)
        files = [f for f in _walk(d) if not (synth and f[0] == "manifest.json")]
        if synth:
            files.append(("manifest.json", synth))
        exts = set(smap.doc.get("asset_exts", []))
        if place.scope == "unplaced" and not place.stage and files and all(Path(r).suffix.lower() in exts for r, _ in files):
            place.scope, place.stage, place.reason = "out", "assets", "assets (images only)"
        if complete_only and place.scope in ("in", "study") and rec.status in smap.doc.get("noncomplete_status", []):
            place.reason = f"{place.scope} {place.producer}: status {rec.status}"
            place.scope = "skipped"
        if place.scope in ("in", "study"):
            kept = [(r, p) for r, p in files if not smap.excluded(r)]
            param_laws = smap.laws_of_params(manifest, uid_slug)
            path_laws = {r: smap.law_of_path(r, uid_slug) for r, _ in kept}
            by_path = {v for v in path_laws.values() if v}
            known = sorted(by_path | set(param_laws))
            cap = smap.shared_max_laws
            rec.evidence = {"manifest": param_laws, "paths": sorted(by_path)}
            shared_laws: set[str] = set(known) if 1 < len(known) <= cap else set()
            for r, p in kept:
                orig = None
                if redactor is not None:
                    dst = stage_dir / d.name / r
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    res = redactor.file(p, dst, r)
                    if res.kind == "binary":
                        rec.binary_skipped.append(r)
                        dst.unlink(missing_ok=True)
                        continue
                    if res.changed:
                        orig = hash_file(p)[0]
                        p = dst
                    else:
                        dst.unlink(missing_ok=True)
                sha, lines = hash_file(p)
                if place.scope == "study":
                    law = path_laws[r] or ""
                elif path_laws[r]:
                    law = path_laws[r]
                elif len(known) == 1:
                    law = known[0]
                elif len(known) > cap:          # many laws: a run-level file, never read for ids, never shared
                    law = NO_LAW
                elif by_path:                   # a run with per-law path rules: the other files are run-level
                    law = SHARED if len(known) > 1 else NO_LAW
                else:
                    sniffed = _sniff(smap, p, uid_slug)
                    if len(sniffed) == 1 and len(known) <= 1:
                        law = sniffed[0]
                    elif len(sniffed) > 1 or len(known) > 1:
                        law = SHARED
                        shared_laws |= set(sniffed)
                    else:
                        law = NO_LAW
                rec.files.append(FileRec(r, p, p.stat().st_size, sha, lines, law, orig is not None, orig))
            real = ({f.law for f in rec.files} | shared_laws) - {SHARED, NO_LAW, ""}
            if place.scope == "in" and len(real | set(known)) > cap:
                # a run over many laws: only files that a path rule gave to a law are per-law, the rest is run-level
                rec.many = True
                rec.law_count = len(real | set(known))
                for f in rec.files:
                    if not path_laws.get(f.rel):
                        f.law = NO_LAW
                own = {f.law for f in rec.files} - {NO_LAW}
                rec.laws = sorted(own) + [NO_LAW]
            else:
                if place.scope == "in" and real:      # files without evidence belong to the laws their run evidently covers
                    for f in rec.files:
                        if f.law == NO_LAW:
                            f.law = next(iter(real)) if len(real) == 1 else SHARED
                rec.laws = sorted(real) if place.scope == "in" else sorted({f.law for f in rec.files} - {""})
                if not rec.laws:
                    rec.laws = [NO_LAW] if place.scope == "in" else []
        elif place.scope != "skipped":
            rec.out_bytes = sum(p.stat().st_size for _, p in files)
        recs.append(rec)
        if progress:
            progress(d.name, i + 1, len(dirs))
    recs.sort(key=lambda r: (r.created, r.run_id))
    return recs


def _sniff(smap: StageMap, path: Path, uid_slug: dict[str, str] | None) -> list[str]:
    cfg = smap.doc.get("unit_id_sniff") or {}
    if path.suffix.lower() not in TEXT_EXT:
        return []
    try:
        if path.stat().st_size > int(cfg.get("max_bytes", 1 << 24)):
            return []
        return smap.laws_of_text(path.read_bytes(), uid_slug)
    except OSError:
        return []


def entry_files(rec: RunRec, law: str) -> list[FileRec]:
    """Files of `rec` listed under `law`: the files of that law, plus manifest.json and the shared files (every law of the run).
    A many-law run lists only the files of that law (`_run`: the run-level files) and manifest.json."""
    if rec.placement.scope == "study":
        return list(rec.files)
    if rec.many:      # per-law files under their law, run-level files once under `_run`; manifest.json everywhere
        return [f for f in rec.files if f.law == law or f.rel == "manifest.json"]
    return [f for f in rec.files if f.law == law or f.law == SHARED or f.rel == "manifest.json"]


def split_plan(rec: FileRec, smap: StageMap) -> dict:
    """How a file over the threshold would be split by law: {'by': key, 'parts': {law: bytes}} or {'unsplittable': why}."""
    if rec.path.suffix.lower() != ".jsonl":
        return {"unsplittable": f"{rec.path.suffix or 'no extension'} is not line-splittable"}
    keys = smap.doc["law_json_keys"]
    by, parts = None, defaultdict(int)
    with rec.path.open("rb") as fh:
        for line in fh:
            if by is None:
                try:
                    row = json.loads(line)
                except ValueError:
                    return {"unsplittable": "first line is not JSON"}
                by = next((k for k in keys if isinstance(row, dict) and k in row), None)
                if by is None:
                    return {"unsplittable": f"no law key ({', '.join(keys)}) in the first row"}
            try:
                parts[str(json.loads(line).get(by))] += len(line)
            except (ValueError, AttributeError):
                parts["_unparsed"] += len(line)
    return {"by": by, "parts": dict(parts), "largest_part": max(parts.values(), default=0)}
