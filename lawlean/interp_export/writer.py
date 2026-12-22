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

from lawlean.platform import parallel

from . import index as idx, par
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


def reassemble(dest: Path, split: dict, out: Path | None) -> str:
    """Rebuild the whole file from its part blobs and the order list; returns the sha256 of the result (`out` None:
    only hashed, nothing written)."""
    h = hashlib.sha256()
    files = [(dest / p["blob"]).open("rb") for p in split["parts"]]
    o = out.open("wb") if out else None
    try:
        for i, count in split["order"]:
            for _ in range(count):
                line = files[i].readline()
                h.update(line)
                if o:
                    o.write(line)
    finally:
        for fh in files:
            fh.close()
        if o:
            o.close()
    return h.hexdigest()


# ---- parallel path. The rows of a big .jsonl are cut into line ranges of RANGE_BYTES; a range task writes one part
# file per law value seen in it; per law one task joins the range parts (hash while writing to a temp file, then an
# atomic rename onto the content-addressed blob). Names, parts and `order` are merged in range order, so the record
# equals split_file's; blobs of the same sha written by several tasks are identical bytes behind an atomic rename.
RANGE_BYTES = 16 << 20
COPY_BATCH_BYTES = 64 << 20
COPY_BATCH_FILES = 64


def _split_head(f: FileRec, smap: StageMap) -> tuple[str | None, str | None]:
    """(law key, None), or (None, why unsplittable), or (None, None) for an empty file."""
    if f.path.suffix.lower() != ".jsonl":
        return None, f"{f.path.suffix or 'no extension'} is not line-splittable"
    with f.path.open("rb") as fh:
        line = fh.readline()
    if not line:
        return None, None
    try:
        row = json.loads(line)
    except ValueError:
        row = None
    if not isinstance(row, dict):
        return None, "first line is not a JSON object"
    keys = smap.doc["law_json_keys"]
    by = next((k for k in keys if k in row), None)
    if by is None:
        return None, f"no law key ({', '.join(keys)}) in the first row"
    return by, None


def _t_split_range(task: tuple) -> tuple:
    """-> (law values in first-seen order, [[bytes, rows] per value], order runs [[value index, rows]])."""
    path, by, start, end, scratch = task
    names: dict[str, int] = {}
    stats: list[list[int]] = []
    handles: list = []
    order: list[list[int]] = []
    try:
        for line in par.range_lines(Path(path), start, end):
            try:
                row = json.loads(line)
            except ValueError:
                row = None
            val = str(row.get(by)) if isinstance(row, dict) and by in row else "_unparsed"
            i = names.get(val)
            if i is None:
                i = names[val] = len(handles)
                stats.append([0, 0])
                handles.append(open(f"{scratch}.{i}", "wb"))
            stats[i][0] += len(line)
            stats[i][1] += 1
            handles[i].write(line)
            if order and order[-1][0] == i:
                order[-1][1] += 1
            else:
                order.append([i, 1])
    except Exception as e:
        raise par.fail(f"file {path} (bytes {start}-{end})", e) from None
    finally:
        for h in handles:
            h.close()
    return list(names), stats, order


def _t_split_dry(task: tuple) -> dict:
    path, dom, f, smap = task
    try:
        return split_file(f, smap, dom, None)
    except Exception as e:
        raise par.fail(f"file {path}", e) from None


def _t_join(task: tuple) -> tuple:
    """Concatenate the range parts of one law value, hash them, move the result onto its blob -> (sha256, bytes)."""
    pieces, tmp, blob_root = task
    h, n = hashlib.sha256(), 0
    try:
        with open(tmp, "wb") as out:
            for piece in pieces:
                with open(piece, "rb") as fh:
                    for blk in iter(lambda: fh.read(1 << 20), b""):
                        h.update(blk)
                        n += len(blk)
                        out.write(blk)
                os.unlink(piece)
        sha = h.hexdigest()
        tgt = Path(blob_root) / sha[:2] / sha
        par.publish(Path(tmp), tgt)
        return sha, n
    except Exception as e:
        raise par.fail(f"part of a split file ({pieces[0] if pieces else tmp})", e) from None


def _t_copy(task: tuple) -> int:
    batch, tmpdir = task
    for src, dst, rel in batch:
        try:
            par.atomic_copy(Path(src), Path(dst), tmpdir=Path(tmpdir))
        except Exception as e:
            raise par.fail(f"blob {rel}", e) from None
    return len(batch)


def _t_verify(task: tuple) -> str:
    dest, sp = task
    try:
        return reassemble(Path(dest), sp, None)
    except Exception as e:
        raise par.fail(f"reassembly check of {sp.get('whole_sha256')}", e) from None


def split_files_parallel(items: list[tuple[str, FileRec]], smap: StageMap, dest: Path | None, scratch: Path,
                         workers: int) -> list[dict]:
    """The split record of each (domain, file), as split_file gives it. With `dest` None the blobs go under `scratch`
    (dry run: they are only hashed)."""
    if dest is None:        # dry run: one in-memory pass per file (no part files), same record as split_file
        return list(par.omap(_t_split_dry, [(str(f.path), dom, f, smap) for dom, f in items], workers, chunksize=1))
    heads = [_split_head(f, smap) for _, f in items]
    out: list[dict | None] = [None] * len(items)
    tasks, owner = [], []
    for i, ((dom, f), (by, why)) in enumerate(zip(items, heads)):
        if why is not None:
            out[i] = {"unsplittable": why}
        elif by is None:
            out[i] = {"by": None, "parts": [], "order": [], "whole_sha256": f.sha256, "whole_size": f.size}
        else:
            for k, (a, b) in enumerate(par.cuts(f.size, RANGE_BYTES)):
                tasks.append((str(f.path), by, a, b, str(scratch / f"{i}.{k}")))
                owner.append((i, k))
    per_file: dict[int, list] = {}
    for (i, k), res in zip(owner, par.omap(_t_split_range, tasks, workers, chunksize=1)):
        per_file.setdefault(i, []).append((k, res))
    base = dest
    joins, jowner, merged = [], [], {}
    for i, results in sorted(per_file.items()):
        dom = items[i][0]
        names: list[str] = []
        gidx: dict[str, int] = {}
        order: list[list[int]] = []
        pieces: dict[str, list[str]] = {}
        rows: dict[str, int] = {}
        for k, (rnames, rstats, rorder) in results:
            local = []
            for j, nm in enumerate(rnames):
                if nm not in gidx:
                    gidx[nm] = len(names)
                    names.append(nm)
                local.append(gidx[nm])
                pieces.setdefault(nm, []).append(f"{scratch / f'{i}.{k}'}.{j}")
                rows[nm] = rows.get(nm, 0) + rstats[j][1]
            for li, cnt in rorder:
                if order and order[-1][0] == local[li]:
                    order[-1][1] += cnt
                else:
                    order.append([local[li], cnt])
        merged[i] = (names, order, rows)
        for j, nm in enumerate(names):
            joins.append((pieces[nm], str(scratch / f"{i}.join{j}"), str(base / "blobs" / dom)))
            jowner.append((i, nm))
    shas = dict(zip(jowner, par.omap(_t_join, joins, workers, chunksize=1)))
    for i, (names, order, rows) in merged.items():
        dom, f = items[i]
        parts = [{"law": nm, "sha256": shas[(i, nm)][0], "size": shas[(i, nm)][1], "lines": rows[nm],
                  "blob": blob_rel(dom, shas[(i, nm)][0])} for nm in names]
        out[i] = {"by": heads[i][0], "parts": parts, "order": order, "whole_sha256": f.sha256, "whole_size": f.size}
    return out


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


def _blobs_serial(todo: list, smap: StageMap, dest: Path, dry: bool, thr: int, res: Result, progress) -> dict:
    """The reference path (workers=1): blobs and splits one file at a time."""
    splits: dict = {}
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
    return splits


def _blobs_parallel(todo: list, smap: StageMap, dest: Path, dry: bool, thr: int, res: Result, progress, workers: int) -> dict:
    """Same decisions, counts, warnings and files as _blobs_serial: the split work and the blob copies run in a pool,
    the bookkeeping is replayed in the sorted order of `todo`."""
    pre = {key: (not dry and (dest / blob_rel(*key)).exists()) for key, _ in todo}      # blobs there before this run
    big = [(i, key[0], f) for i, (key, f) in enumerate(todo) if f.size > thr]
    scratch = dest / "blobs" / ".tmp"          # dry run: nothing is written, the split is only hashed
    if big and not dry:
        scratch.mkdir(parents=True, exist_ok=True)
    try:
        recs = dict(zip([b[0] for b in big], split_files_parallel([(b[1], b[2]) for b in big], smap, None if dry else dest,
                                                                 scratch, workers)))
        splits: dict = {}
        planned: set[str] = set()
        copies: list[tuple[str, str, str, int]] = []
        for n, ((dom, sha), f) in enumerate(todo):
            if f.size > thr:
                sp = recs[n]
                if "parts" in sp:
                    splits[(dom, sha)] = sp
                    res.split_files += 1
                    for part in sp["parts"]:
                        res.blobs += 1
                        res.blob_bytes += part["size"]
                        planned.add(part["blob"])
                        if part["size"] > thr:
                            res.warnings.append(f"part {part['law']} of {f.rel} is still over the threshold")
                    continue
                if f.size > smap.github_limit:
                    res.not_written.append({"domain": dom, "file": f.rel, "sha256": sha, "size": f.size, "why": sp["unsplittable"]})
                    continue
                res.warnings.append(f"{f.rel} ({f.size} bytes) is over the split threshold and cannot be split: {sp['unsplittable']}")
            rel = blob_rel(dom, sha)
            if not dry and (pre[(dom, sha)] or rel in planned):
                res.reused += 1
                continue
            if not dry:
                copies.append((str(f.path), str(dest / rel), rel, f.size))
                planned.add(rel)
            res.blobs += 1
            res.blob_bytes += f.size
        if copies:
            groups = par.batches([((c[0], c[1], c[2]), c[3]) for c in copies], COPY_BATCH_BYTES, COPY_BATCH_FILES)
            done = 0
            copy_tmp = dest / "blobs" / ".tmp" / "copy"
            for got in par.omap(_t_copy, [(g, str(copy_tmp)) for g in groups], workers, chunksize=1):
                done += got
                if progress:
                    progress("blobs", done, len(copies))
    finally:
        if not dry:
            shutil.rmtree(scratch, ignore_errors=True)
    if not dry and splits:
        got = list(par.omap(_t_verify, [(str(dest), sp) for sp in splits.values()], workers, chunksize=1))
        for ((dom, sha), sp), g in zip(splits.items(), got):
            if g != sha:
                raise RuntimeError(f"split of {sha} does not reassemble (got {g})")
    return splits


def export(recs: list[RunRec], smap: StageMap, dest: Path, dry: bool = False, split_bytes: int | None = None,
           progress: Callable[[str, int, int], None] | None = None, aliases: dict[str, str] | None = None,
           aliases_source: str | None = None, workers: int = 1) -> Result:
    thr = split_bytes or smap.split_threshold
    res = Result()
    uniq: dict[tuple[str, str], FileRec] = {}
    for r in recs:
        if r.placement.scope in ("in", "study"):
            dom = domain(r)
            for f in r.files:
                uniq.setdefault((dom, f.sha256), f)
    todo = sorted(uniq.items(), key=lambda kv: kv[0])
    nproc = parallel.default_workers(workers)
    if nproc > 1:
        splits = _blobs_parallel(todo, smap, dest, dry, thr, res, progress, nproc)
    else:
        splits = _blobs_serial(todo, smap, dest, dry, thr, res, progress)
    laws = idx.build_indexes(recs, smap, splits, workers)
    studies = idx.build_study_indexes(recs, smap, splits, workers)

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
