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

from . import par, redact, symrun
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


SKIP_DIRS = (".lake", "__pycache__")


def _walk(d: Path) -> list[tuple[str, int]]:
    """[(relative posix path, size)] of the files under `d`, sorted by path. Symlinks to directories are not followed
    (nor listed); the size of a file comes with the directory listing, no extra call."""
    out: list[tuple[str, int]] = []
    stack = [("", str(d))]
    while stack:
        prefix, path = stack.pop()
        with os.scandir(path) as it:
            for e in it:
                if e.is_dir():
                    if not e.is_symlink() and e.name not in SKIP_DIRS:
                        stack.append((f"{prefix}{e.name}/", e.path))
                else:
                    out.append((prefix + e.name, e.stat().st_size))
    out.sort()
    return out


def _t_walk(d: str) -> list[tuple[str, int]]:
    try:
        return _walk(Path(d))
    except Exception as e:
        raise par.fail(f"run {Path(d).name}: listing files", e) from None


# ---- parallel plan: the scan runs in three phases. 1: the parent places each run and lists its files; 2: tasks (batches
# of small files; line ranges of big text files) redact, hash and sniff the files in worker processes; 3: the parent
# assembles the records in run order. The tasks are cut and merged in a fixed order, so any worker count gives the
# same records as workers=1.
BATCH_BYTES = 4 << 20          # small files are grouped into one task up to this many bytes (or BATCH_FILES files)
BATCH_FILES = 200
RANGE_BYTES = 2 << 20          # a redactable text file of at least 2 * RANGE_BYTES is redacted in line ranges of this size


@dataclass
class _Plan:
    rec: RunRec
    scope: str
    kept: list = field(default_factory=list)        # [(rel, Path)] in file order
    path_laws: dict = field(default_factory=dict)
    known: list = field(default_factory=list)
    shared_laws: set = field(default_factory=set)
    need_sniff: dict = field(default_factory=dict)
    by_path: bool = False                           # some file of the run is attributed to a law by a path rule
    cap: int = 8                                    # stage_map shared_max_laws
    res: dict = field(default_factory=dict)         # rel -> task result
    big: list = field(default_factory=list)         # [(rel, src, dst, [part paths], [changed flags], need_sniff)]
    pending: int = 0


_W: dict = {}


def _init(smap: StageMap, uid_slug, red_args) -> None:
    from .redact import Redactor
    _W.update(smap=smap, uid_slug=uid_slug, red=Redactor(**red_args) if red_args is not None else None)


def _file(rel: str, src: Path, dst: Path | None, need_sniff: bool) -> tuple:
    """Redact (when a redactor is set), hash and sniff one file: ("binary",) or ("ok", path, size, sha, lines, orig, sniffed)."""
    red, p, orig = _W["red"], src, None
    if red is not None:
        dst.parent.mkdir(parents=True, exist_ok=True)
        res = red.file(src, dst, rel)
        if res.kind == "binary":
            dst.unlink(missing_ok=True)
            return ("binary",)
        if res.changed:
            orig = hash_file(src)[0]
            p = dst
        else:
            dst.unlink(missing_ok=True)
    sha, lines = hash_file(p)
    return ("ok", str(p), p.stat().st_size, sha, lines, orig, _sniff(_W["smap"], p, _W["uid_slug"]) if need_sniff else None)


def _delta(red, before: dict) -> dict:
    return {k: red.stats[k] - before[k] for k in before} if red is not None else {}


def _t_batch(task: tuple) -> tuple:
    run, items = task
    red = _W["red"]
    before = dict(red.stats) if red is not None else {}
    out, cur = [], ""
    try:
        for rel, src, dst, need in items:
            cur = rel
            out.append(_file(rel, Path(src), Path(dst) if dst else None, need))
    except par.WorkerError:
        raise
    except Exception as e:
        raise par.fail(f"run {run}, file {cur}", e) from None
    return out, _delta(red, before)


def _t_range(task: tuple) -> bool:
    run, rel, src, part, ext, start, end = task
    try:
        return _W["red"].lines(Path(src), Path(part), ext, start, end)
    except Exception as e:
        raise par.fail(f"run {run}, file {rel} (bytes {start}-{end})", e) from None


def _t_join(task: tuple) -> tuple:
    """Join the redacted line ranges of one big file (or drop them when nothing changed), then hash and sniff it."""
    run, rel, src, dst, parts, changed, need = task
    red = _W["red"]
    try:
        orig, p = None, Path(src)
        if changed:
            orig = hash_file(p)[0]
            with Path(dst).open("wb") as out:
                for part in parts:
                    with open(part, "rb") as fh:
                        for blk in iter(lambda: fh.read(1 << 20), b""):
                            out.write(blk)
            p = Path(dst)
        for part in parts:
            os.unlink(part)
        sha, lines = hash_file(p)
        delta = {"files": 1, "changed": 1 if changed else 0, "binary": 0}
        return ("ok", str(p), p.stat().st_size, sha, lines, orig, _sniff(_W["smap"], p, _W["uid_slug"]) if need else None), delta
    except Exception as e:
        raise par.fail(f"run {run}, file {rel}", e) from None


def scan(root: Path, smap: StageMap, progress: Callable[[str, int, int], None] | None = None,
         complete_only: bool = False, redactor=None, stage_dir: Path | None = None,
         layout: str = "runs", uid_slug: dict[str, str] | None = None, workers: int = 1) -> list[RunRec]:
    """With a `redactor` (interp_export.redact.Redactor) every in-scope file is redacted before it is hashed: a changed
    file is written under `stage_dir` and the record points there (`redacted`, `orig_sha256`); unknown binary files are
    left out and listed in `RunRec.binary_skipped`.

    Law of a file (docs/interp-export.md): path rule; else the only law the manifest names; else the only law whose unit
    ids fill the file (`uid_slug` {law uid: slug} gives the slug key for every route, path rules and manifest included;
    unknown uids stay as uids); else, when the run names several laws, SHARED (listed under each); else NO_LAW.
    A run that covers more than `shared_max_laws` laws is "many": its per-law files (path rule) go to their law and every
    other file stays run-level (NO_LAW, one `_run` entry, no sniffing, never SHARED). Sniffing is only for runs without
    a path rule.

    `workers`: processes for the redact/hash/sniff work (1 = this process; 0 = the shared default); the records do not
    depend on it."""
    if (redactor is not None or layout == "sym_run") and stage_dir is None:
        raise ValueError("stage_dir is required with a redactor or the sym_run layout")
    dirs = sorted(p for p in root.iterdir() if p.is_dir())
    walks = list(par.omap(_t_walk, [str(d) for d in dirs], workers, chunksize=1)) if dirs else []
    plans: list[_Plan] = []
    tasks: list[tuple] = []           # phase 2 tasks in order: ("batch", plan index, task) | ("range", plan index, rel, task)
    exts = set(smap.doc.get("asset_exts", []))
    for pi, d in enumerate(dirs):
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
        plan = _Plan(rec, place.scope)
        plans.append(plan)
        files = [f for f in walks[pi] if not (synth and f[0] == "manifest.json")]
        if synth:
            files.append(("manifest.json", synth.stat().st_size))
        if place.scope == "unplaced" and not place.stage and files and all(Path(r).suffix.lower() in exts for r, _ in files):
            place.scope, place.stage, place.reason = "out", "assets", "assets (images only)"
        if complete_only and place.scope in ("in", "study") and rec.status in smap.doc.get("noncomplete_status", []):
            place.reason = f"{place.scope} {place.producer}: status {rec.status}"
            place.scope = "skipped"
        plan.scope = place.scope
        if place.scope in ("in", "study"):
            plan.kept = [(r, size) for r, size in files if not smap.excluded(r)]
            param_laws = smap.laws_of_params(manifest, uid_slug)
            plan.path_laws = {r: smap.law_of_path(r, uid_slug) for r, _ in plan.kept}
            by_path = {v for v in plan.path_laws.values() if v}
            plan.by_path = bool(by_path)
            plan.known = sorted(by_path | set(param_laws))
            plan.cap = smap.shared_max_laws
            rec.evidence = {"manifest": param_laws, "paths": sorted(by_path)}
            plan.shared_laws = set(plan.known) if 1 < len(plan.known) <= plan.cap else set()
            batch, nbytes = [], 0

            def flush() -> None:
                nonlocal batch, nbytes
                if batch:
                    tasks.append(("batch", pi, (d.name, batch)))
                    plan.pending += 1
                batch, nbytes = [], 0

            for r, size in plan.kept:
                p = synth if (synth and r == "manifest.json") else d / r
                # decided here, in the parent, from the whole run: sniffing is only for a run without a path rule, not a
                # many-law run (known > cap) and not a single known law (it decides the file), as in the serial rules
                need = (place.scope == "in" and not plan.path_laws[r] and not plan.by_path
                        and len(plan.known) != 1 and len(plan.known) <= plan.cap)
                plan.need_sniff[r] = need
                dst = (stage_dir / d.name / r) if redactor is not None else None
                ext = p.suffix.lower()
                if (redactor is not None and size >= 2 * RANGE_BYTES and ext not in redact.JSON_EXT
                        and redactor.classify(p) == "text"):
                    # a big text file: redacted in line ranges by several tasks, joined and hashed in phase 3
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    cuts = list(range(0, size, RANGE_BYTES)) + [size]
                    parts = [Path(f"{dst}.part{k}") for k in range(len(cuts) - 1)]
                    for k, part in enumerate(parts):
                        tasks.append(("range", pi, r, (d.name, r, str(p), str(part), ext, cuts[k], cuts[k + 1])))
                        plan.pending += 1
                    plan.big.append([r, p, dst, parts, [None] * len(parts), need])
                    continue
                batch.append((r, str(p), str(dst) if dst else None, need))
                nbytes += size
                if nbytes >= BATCH_BYTES or len(batch) >= BATCH_FILES:
                    flush()
            flush()
        elif place.scope != "skipped":
            rec.out_bytes = sum(size for _, size in files)

    red_args = None
    if redactor is not None:
        red_args = dict(workspace=redactor.workspace, home=redactor.home, tokens=list(redactor.tokens),
                        extra_roots=list(redactor.extra_roots), own_user=redactor.own_user)
    done = 0

    def report(pi: int) -> None:
        nonlocal done
        done += 1
        if progress:
            progress(dirs[pi].name, done, len(dirs))

    for pi, plan in enumerate(plans):         # runs with nothing to hash are done now
        if not plan.pending:
            report(pi)
    stats_in = []
    results = par.omap(_t_batch_or_range, [(t[0], t[-1]) for t in tasks], workers, initializer=_init,
                       initargs=(smap, uid_slug, red_args), chunksize=1)
    for t, out in zip(tasks, results):
        plan = plans[t[1]]
        if t[0] == "batch":
            outs, delta = out
            names = [it[0] for it in t[2][1]]
            for rel, o in zip(names, outs):
                plan.res[rel] = o
            stats_in.append(delta)
        else:
            for big in plan.big:
                if big[0] == t[2]:
                    big[4][next(i for i, x in enumerate(big[4]) if x is None)] = out
                    break
        plan.pending -= 1
        if not plan.pending:
            report(t[1])
    for delta in stats_in:
        for k, v in delta.items():
            redactor.stats[k] += v
    joins = [(pi, big) for pi, plan in enumerate(plans) for big in plan.big]
    if joins:
        jtasks = [(plans[pi].rec.dir.name, b[0], str(b[1]), str(b[2]), [str(x) for x in b[3]], any(b[4]), b[5]) for pi, b in joins]
        for (pi, big), (o, delta) in zip(joins, par.omap(_t_join, jtasks, workers, initializer=_init,
                                                         initargs=(smap, uid_slug, red_args), chunksize=1)):
            plans[pi].res[big[0]] = o
            for k, v in delta.items():
                redactor.stats[k] += v
    return _assemble(plans, smap)


def _t_batch_or_range(task: tuple):
    kind, payload = task
    return _t_batch(payload) if kind == "batch" else _t_range(payload)


def _assemble(plans: list[_Plan], smap: StageMap) -> list[RunRec]:
    recs: list[RunRec] = []
    for plan in plans:
        rec, scope = plan.rec, plan.scope
        if scope in ("in", "study"):
            for r, _ in plan.kept:
                o = plan.res[r]
                if o[0] == "binary":
                    rec.binary_skipped.append(r)
                    continue
                _, p, size, sha, lines, orig, sniffed = o
                if scope == "study":
                    law = plan.path_laws[r] or ""
                elif plan.path_laws[r]:
                    law = plan.path_laws[r]
                elif len(plan.known) == 1:
                    law = plan.known[0]
                elif len(plan.known) > plan.cap:    # many laws: a run-level file, never read for ids, never shared
                    law = NO_LAW
                elif plan.by_path:                  # a run with per-law path rules: the other files are run-level
                    law = SHARED if len(plan.known) > 1 else NO_LAW
                else:                               # sniffed in a worker (only a run without a path rule, 0 or 2..cap known laws)
                    sniffed = sniffed or []
                    if len(sniffed) == 1 and not plan.known:
                        law = sniffed[0]
                    elif len(sniffed) > 1 or len(plan.known) > 1:
                        law = SHARED
                        plan.shared_laws |= set(sniffed)
                    else:
                        law = NO_LAW
                rec.files.append(FileRec(r, Path(p), size, sha, lines, law, orig is not None, orig))
            real = ({f.law for f in rec.files} | plan.shared_laws) - {SHARED, NO_LAW, ""}
            if scope == "in" and len(real | set(plan.known)) > plan.cap:
                # a run over many laws: only files that a path rule gave to a law are per-law, the rest is run-level
                rec.many = True
                rec.law_count = len(real | set(plan.known))
                for f in rec.files:
                    if not plan.path_laws.get(f.rel):
                        f.law = NO_LAW
                own = {f.law for f in rec.files} - {NO_LAW}
                rec.laws = sorted(own) + [NO_LAW]
            else:
                if scope == "in" and real:      # files without evidence belong to the laws their run evidently covers
                    for f in rec.files:
                        if f.law == NO_LAW:
                            f.law = next(iter(real)) if len(real) == 1 else SHARED
                rec.laws = sorted(real) if scope == "in" else sorted({f.law for f in rec.files} - {""})
                if not rec.laws:
                    rec.laws = [NO_LAW] if scope == "in" else []
        recs.append(rec)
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


def _plan_range(task: tuple) -> dict:
    path, by, start, end = task
    parts: dict[str, int] = {}
    try:
        for line in par.range_lines(Path(path), start, end):
            try:
                key = str(json.loads(line).get(by))
            except (ValueError, AttributeError):
                key = "_unparsed"
            parts[key] = parts.get(key, 0) + len(line)
    except Exception as e:
        raise par.fail(f"file {path} (bytes {start}-{end})", e) from None
    return parts


def split_plans(files: list[FileRec], smap: StageMap, workers: int = 1) -> list[dict]:
    """`split_plan` of each file, the row scan of the big files cut into byte ranges and run by `workers` processes;
    the per-law byte counts are summed in range order, so the result equals the serial one (key order included)."""
    keys = smap.doc["law_json_keys"]
    out: list[dict | None] = [None] * len(files)
    tasks, owner = [], []
    for i, f in enumerate(files):
        if f.path.suffix.lower() != ".jsonl":
            out[i] = {"unsplittable": f"{f.path.suffix or 'no extension'} is not line-splittable"}
            continue
        with f.path.open("rb") as fh:
            first = fh.readline()
        by = None
        if first:
            try:
                row = json.loads(first)
            except ValueError:
                out[i] = {"unsplittable": "first line is not JSON"}
                continue
            by = next((k for k in keys if isinstance(row, dict) and k in row), None)
            if by is None:
                out[i] = {"unsplittable": f"no law key ({', '.join(keys)}) in the first row"}
                continue
        out[i] = {"by": by, "parts": {}}
        if first:
            for a, b in par.cuts(f.path.stat().st_size, RANGE_BYTES):
                tasks.append((str(f.path), by, a, b))
                owner.append(i)
    for i, parts in zip(owner, par.omap(_plan_range, tasks, workers, chunksize=1)):
        acc = out[i]["parts"]
        for k, v in parts.items():
            acc[k] = acc.get(k, 0) + v
    for o in out:
        if "parts" in o:
            o["largest_part"] = max(o["parts"].values(), default=0)
    return out
