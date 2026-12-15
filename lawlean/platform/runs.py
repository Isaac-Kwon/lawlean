# SPDX-License-Identifier: Apache-2.0
"""Run library: manifests, hashes, status, locks and current pointers (docs/contracts/run.md)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator

from .config import repo_root

SCHEMA = "lawlean.run/v1"
NO_ADOPT = "no-adopt:"
# Stages whose runs differ by one parameter (a corpus, a task) and do not replace each other: besides
# current/<stage>.txt each value has its own pointer current/<stage>/<value>.txt.
VARIANT_PARAM = {"01b_enumerate_ext": "corpus", "02b_ext_graph": "corpus", "04_llm_batch": "task"}
CORPUS_VARIANTS = ("admrule", "ordinance", "precedent")

TRANSITIONS = {
    "queued": {"running", "cancelled", "failed"},
    "running": {"succeeded", "failed", "cancelled", "interrupted", "waiting_external"},
    "waiting_external": {"running", "cancelled"},
    "interrupted": {"queued", "running", "cancelled"},
    "succeeded": set(),
    "failed": {"queued", "running"},
    "cancelled": set(),
}


class RunError(Exception):
    pass


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def new_run_id(stage_id: str) -> str:
    return f"{dt.datetime.now():%Y%m%d-%H%M%S}-{stage_id}-{secrets.token_hex(2)}"


# ---------- hashes ----------

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_listing(p: Path) -> list[tuple[str, Path]]:
    return sorted((f.relative_to(p).as_posix(), f) for f in p.rglob("*") if f.is_file())


def describe(path: Path, rel: str, artifact: str) -> dict:
    """An `outputs` entry. A directory is recorded with a trailing slash (run.md §3.2)."""
    if path.is_dir():
        lines, size = [], 0
        files = dir_listing(path)
        for name, f in files:
            lines.append(f"{sha256_file(f)}  {name}\n")
            size += f.stat().st_size
        return {"path": rel.rstrip("/") + "/", "artifact": artifact, "bytes": size,
                "sha256": sha256_bytes("".join(lines).encode("utf-8")), "files": len(files)}
    d = {"path": rel, "artifact": artifact, "sha256": sha256_file(path), "bytes": path.stat().st_size}
    if path.suffix in (".jsonl", ".csv", ".tsv"):
        with path.open("rb") as fh:
            n = sum(chunk.count(b"\n") for chunk in iter(lambda: fh.read(1 << 20), b""))
        d["rows"] = n if path.suffix == ".jsonl" else max(0, n - 1)
    return d


# ---------- files ----------

def replace(src: Path, dst: Path, tries: int = 50) -> None:
    """os.replace, retried: Windows refuses while another process (the daemon reading progress) holds
    either path open."""
    for i in range(tries):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.1)


def atomic_write(path: Path, text: str, mode: int | None = None) -> None:
    """tmp then replace. ``mode`` is the file mode the file has from its first byte on (POSIX), for a file with a secret."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    if mode is None:
        tmp.write_bytes(text.encode("utf-8"))
    else:
        tmp.unlink(missing_ok=True)          # a leftover would keep its old mode
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode), "wb") as fh:
            fh.write(text.encode("utf-8"))
    replace(tmp, path)


def dumps(doc) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


class Lock:
    """OS-level exclusive lock on runs/<id>/.lock; the file's existence means nothing."""

    def __init__(self, path: Path):
        self.path, self.fh = path, None

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.path, "a+b")
        try:
            if sys.platform == "win32":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self.fh = fh
        return True

    def release(self) -> None:
        if self.fh is None:
            return
        if sys.platform == "win32":
            import msvcrt
            self.fh.seek(0)
            msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
        self.fh.close()
        self.fh = None


# ---------- validation ----------

def validate(manifest: dict) -> list[str]:
    """Schema errors plus the run-link rules JSON Schema cannot express."""
    schema = json.loads((repo_root() / "schemas" / "run.v1.json").read_text(encoding="utf-8"))
    errs = [f"{'/'.join(map(str, e.path)) or '.'}: {e.message}"
            for e in sorted(Draft202012Validator(schema).iter_errors(manifest), key=lambda e: list(map(str, e.path)))]
    if errs:
        return errs
    if manifest["run_id"][16:-5] != manifest["stage"]["id"]:
        errs.append("run_id stage part differs from stage.id")
    want = {i["run_id"] for i in manifest["inputs"] if i.get("type") == "run"}
    if manifest.get("base_run"):
        want.add(manifest["base_run"])
    if set(manifest["parent_runs"]) != want:
        errs.append("parent_runs must equal the runs named by inputs and base_run")
    return errs


def code_info() -> dict:
    def git(*a):
        r = subprocess.run(["git", "-C", str(repo_root()), *a], capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            raise RunError(f"git {' '.join(a)} failed: {r.stderr.strip()}")
        return r.stdout.strip()
    return {"repo": "lawlean", "commit": git("rev-parse", "HEAD"),
            "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}


# ---------- runs ----------

@dataclass
class Run:
    dir: Path              # directory of manifest.json
    m: dict
    root: Path             # where outputs[].path is relative to (differs from dir for by-reference imports)

    @property
    def id(self) -> str:
        return self.m["run_id"]

    @property
    def stage(self) -> str:
        return self.m["stage"]["id"]

    @property
    def status(self) -> str:
        return self.m["status"]

    def outputs(self, artifact: str) -> list[dict]:
        return [o for o in self.m["outputs"] if o["artifact"] == artifact]

    def path(self, output: dict) -> Path:
        return self.root / output["path"].rstrip("/")

    @property
    def inferred(self) -> bool:
        return "inferred" in self.m

    def save(self) -> None:
        if self.inferred:
            raise RunError(f"{self.id}: the manifest was written outside the executor and is read-only")
        errs = validate(self.m)
        if errs:
            raise RunError(f"invalid manifest {self.id}: " + "; ".join(errs[:5]))
        atomic_write(self.dir / "manifest.json", dumps(self.m))

    def set_status(self, status: str, error: dict | None = None) -> None:
        cur = self.m["status"]
        if status not in TRANSITIONS[cur]:
            raise RunError(f"{self.id}: {cur} -> {status} is not an allowed transition")
        self.m["status"] = status
        if status == "running":
            self.m.setdefault("started_at", now())
            self.m.pop("ended_at", None)
            self.m.pop("error", None)
        elif status in ("succeeded", "failed", "cancelled", "interrupted"):
            self.m.setdefault("started_at", self.m["created_at"])
            self.m["ended_at"] = now()
        if error:
            self.m["error"] = error
        self.save()


def create(out: Path, stage_id: str, version: int = 1, **fields) -> Run:
    """New run directory and `queued` manifest. `fields` overrides manifest keys."""
    runs = out / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    while True:
        rid = new_run_id(stage_id)
        try:
            (runs / rid).mkdir()
            break
        except FileExistsError:
            continue
    d = runs / rid
    (d / "logs").mkdir()
    m = {"schema": SCHEMA, "run_id": rid, "stage": {"id": stage_id, "version": version}, "origin": "executed",
         "status": "queued", "created_at": now(), "host": socket.gethostname(), "inputs": [],
         "corpus": {"lock_sha256": None, "pins": []}, "params": {}, "code": None, "model": None,
         "outputs": [], "parent_runs": []}
    m.update(fields)
    run = Run(d, m, d)
    run.save()
    return run


ALIASES = {"graph": "02_build_graph", "analyses": "03_analyses", "enumerate": "01_enumerate"}
SCRIPT_RE = re.compile(r"(?:^|[\s/\\])scripts[/\\]([\w.]+\.py)")


def infer_stage(m: dict) -> tuple[str, str]:
    """(stage id, how) of a manifest that does not carry ``stage.id``. Order: ``stage_id`` written by the script,
    the script named in params.command, the stage name (as a stage or tool id, or an alias), the run id suffix.
    A name that matches nothing is kept as written (how = "as-written")."""
    from . import stages
    if isinstance(m.get("stage_id"), str) and m["stage_id"]:
        return m["stage_id"], "stage_id"
    cmd = (m.get("params") or {}).get("command") if isinstance(m.get("params"), dict) else None
    cmd = " ".join(cmd) if isinstance(cmd, list) else cmd
    found = SCRIPT_RE.search(cmd) if isinstance(cmd, str) else None
    if found:
        hits = [s.id for s in stages.STAGES if s.script == found.group(1) and s.kind == "stage"] or \
               [s.id for s in stages.STAGES if s.script == found.group(1)]
        if len(hits) == 1:
            return hits[0], "script"
    run_id = str(m.get("run_id") or "")
    for how, name in (("stage-name", m.get("stage") if isinstance(m.get("stage"), str) else None),
                      ("run-id", run_id[16:-5] or None)):
        if not name:
            continue
        norm = name.replace("-", "_")
        for cand in (name, ALIASES.get(name), norm, f"tool_{norm}"):
            if cand and cand in stages.BY_ID:
                return cand, how
        tails = [s.id for s in stages.STAGES if s.id.endswith("_" + norm) and s.kind == "tool"]
        if len(tails) == 1:
            return tails[0], how
    name = m.get("stage") if isinstance(m.get("stage"), str) else run_id[16:-5]
    return name or "unknown", "as-written"


def _artifact_of(path: str) -> str:
    from . import stages
    path = path.replace("\\", "/")
    for artifact, paths in stages.ART.items():
        for p in paths:
            if path == p or (p.endswith("/") and path.startswith(p)):
                return artifact
    return ""


def normalize(m: dict) -> dict:
    """An older or standalone manifest (``stage`` a plain string, ``file`` instead of ``path``, status ``ok``) as
    lawlean.run/v1 fields, in memory only; the file is never rewritten. ``stage.inferred`` says how the stage id was
    found, ``inferred`` lists every field that was filled in. Such a run cannot be adopted or saved."""
    if isinstance(m.get("stage"), dict) and m["stage"].get("id"):
        return m
    sid, how = infer_stage(m)
    n = dict(m)
    filled = ["stage"]
    n["stage"] = {"id": sid, "version": 1, "inferred": how}
    def put(key, value):
        if key not in n or n[key] is None:
            n[key] = value
            filled.append(key)
    status = {"ok": "succeeded"}.get(n.get("status"), n.get("status")) or "succeeded"
    if status != n.get("status"):
        filled.append("status")
    n["status"] = status if status in TRANSITIONS else "succeeded"
    put("created_at", n.get("created") or n.get("started") or n.get("started_at") or n.get("updated") or "")
    put("ended_at", n.get("finished") or n.get("updated") or n.get("created_at"))
    put("origin", "standalone")
    put("inputs", [])
    put("parent_runs", [])
    put("params", {})
    outs = []
    for o in n.get("outputs") or []:
        o = {"file": o} if isinstance(o, str) else o if isinstance(o, dict) else {}
        path = o.get("path") or o.get("file") or ""
        outs.append({**o, "path": path, "artifact": o.get("artifact") or _artifact_of(path)})
    n["outputs"] = outs
    pins = n.get("corpus_pins") if isinstance(n.get("corpus_pins"), dict) else {}
    put("corpus", {"lock_sha256": n.get("corpus_lock_sha256"),
                   "pins": [{"name": k, "commit": (v or {}).get("commit") if isinstance(v, dict) else v}
                            for k, v in pins.items()]})
    put("code", n.get("code") if isinstance(n.get("code"), dict) else
        {"repo": "lawlean", "commit": n.get("code_commit") or "", "dirty": bool(n.get("code_dirty"))})
    n["note"] = n.get("note") or NO_ADOPT + " manifest written outside the executor; fields inferred"
    n["inferred"] = sorted(set(filled))
    return n


def read(manifest_path: Path, workspace: Path | None = None) -> Run | None:
    """None for a missing file or a manifest that is not lawlean.run/v1 (or lawlean-ml.run/v1). An older manifest
    without ``stage.id`` is read through ``normalize``."""
    try:
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(m, dict) or m.get("schema") not in (SCHEMA, "lawlean-ml.run/v1") or not m.get("run_id"):
        return None
    if not isinstance(m.get("stage"), dict) or not m["stage"].get("id"):
        if not isinstance(m.get("stage"), (str, dict)):
            return None
        m = normalize(m)
    d = manifest_path.parent
    root = d
    ref = d / "ref.json"        # by-reference import: outputs live elsewhere in the workspace
    if ref.is_file():
        rel = json.loads(ref.read_text(encoding="utf-8"))["root"]
        root = (workspace or d.parents[2]) / rel
    return Run(d, m, root)


def variants(run: Run) -> set[str]:
    """The corpora (or the task) a run of a VARIANT_PARAM stage holds; empty when that is not known."""
    name = VARIANT_PARAM.get(run.stage)
    if not name:
        return set()
    params = run.m.get("params")
    found = {params[name]} if isinstance(params, dict) and isinstance(params.get(name), str) else set()
    if name == "corpus":            # an imported manifest may lack params: the artifact names tell
        found |= {c for c in CORPUS_VARIANTS for o in run.m["outputs"] if o["artifact"].endswith("_" + c)}
    return found


def variant_current_ids(out: Path) -> dict[str, str]:
    """{"<stage>/<variant>": run_id} of the per-variant pointers."""
    found = {}
    for stage_id in VARIANT_PARAM:
        for p in sorted((out / "current" / stage_id).glob("*.txt")):
            found[f"{stage_id}/{p.stem}"] = p.read_text(encoding="utf-8").strip()
    return found


def is_overlay_graph(run: Run) -> bool:
    params = run.m.get("params")
    return run.stage == "02_build_graph" and isinstance(params, dict) and bool(params.get("overlay"))


class Store:
    """All runs below one out/ directory."""

    def __init__(self, out: Path, workspace: Path):
        self.out, self.workspace = out, workspace

    def all(self) -> list[Run]:
        found: dict[str, Run] = {}
        for base, pattern in ((self.out / "runs", "*/manifest.json"), (self.out / "legacy", "**/manifest.json")):
            if base.is_dir():
                for p in base.glob(pattern):
                    r = read(p, self.workspace)
                    if r:
                        found[r.id] = r
        return sorted(found.values(), key=lambda r: (r.m["created_at"], r.id))

    def get(self, ref: str) -> Run:
        """By run_id, or by a unique prefix or suffix of it."""
        runs = self.all()
        exact = [r for r in runs if r.id == ref]
        hits = exact or [r for r in runs if r.id.startswith(ref) or r.id.endswith(ref)]
        if len(hits) != 1:
            raise RunError(f"no run matches {ref!r}" if not hits else
                           f"{ref!r} is ambiguous: {', '.join(r.id for r in hits)}")
        return hits[0]

    def mark_interrupted(self) -> list[str]:
        """A `running` manifest whose lock can be taken has no live process."""
        done = []
        for r in self.all():
            if r.status == "running":
                lock = Lock(r.dir / ".lock")
                if lock.acquire():
                    try:
                        r = read(r.dir / "manifest.json", self.workspace)     # it may have finished meanwhile
                        if r and r.status == "running":
                            r.set_status("interrupted")
                            done.append(r.id)
                    finally:
                        lock.release()
        return done

    # ---------- current pointers ----------

    def pointer(self, stage_id: str) -> Path:
        return self.out / "current" / f"{stage_id}.txt"

    def current(self, stage_id: str) -> Run | None:
        p = self.pointer(stage_id)
        if not p.is_file():
            return None
        ref = p.read_text(encoding="utf-8").strip()
        try:
            return self.get(ref)
        except RunError as e:
            if not self.dangling(stage_id):
                raise
            raise RunError(f"current/{stage_id}.txt names run {ref}, which does not exist under {self.out / 'runs'} "
                           f"(deleted or moved?). Run `lawlean-cli runs ls --stage {stage_id}` and make a run current "
                           f"with `lawlean-cli runs adopt <run_id>`") from e

    def variant_pointer(self, stage_id: str, variant: str) -> Path:
        return self.out / "current" / stage_id / f"{variant}.txt"

    def current_for(self, stage_id: str, variant: str, pins: dict[str, str]) -> Run | None:
        """The current run of one corpus or task of a stage: its own pointer, else the stage's current run when that
        holds the variant, else (no pointer was ever written for it) the newest whole run of it that can be adopted."""
        p = self.variant_pointer(stage_id, variant)
        if p.is_file():
            ref = p.read_text(encoding="utf-8").strip()
            try:
                return self.get(ref)
            except RunError as e:
                raise RunError(f"current/{stage_id}/{variant}.txt names run {ref}, which does not exist under "
                               f"{self.out / 'runs'} (deleted or moved?). Make a run current with "
                               "`lawlean-cli runs adopt <run_id>`") from e
        cur = self.current(stage_id)
        if cur and (not variants(cur) or variant in variants(cur)):
            return cur
        for r in reversed(self.all()):
            if r.stage == stage_id and variant in variants(r) and not r.m.get("scope") \
                    and not self.adoption_problem(r, pins):
                return r
        return None

    def dangling(self, stage_id: str) -> bool:
        """The pointer file exists but names no run."""
        p = self.pointer(stage_id)
        if not p.is_file():
            return False
        return self._gone(p)

    def _gone(self, pointer: Path) -> bool:
        ref = pointer.read_text(encoding="utf-8").strip()
        return not any(r.id == ref for r in self.all())

    def variant_reason(self, run: Run) -> str | None:
        """Why a run is a variant that does not become current by itself, or None: it, or a run it was made from, is a
        graph built on an overlay (`02_build_graph` with `overlay`). The pinned-text graph and what is derived from it
        stay current; `runs adopt` can still make a variant current on request."""
        seen, queue = set(), [run]
        while queue:
            r = queue.pop()
            seen.add(r.id)
            if is_overlay_graph(r):
                return (f"overlay variant ({r.id} is a graph of overlaid texts): not made current by itself; "
                        "`lawlean-cli runs adopt` does it on request")
            for rid in r.m.get("parent_runs") or []:
                if rid not in seen:
                    parent = read(self.out / "runs" / rid / "manifest.json", self.workspace)
                    if parent:
                        queue.append(parent)
        return None

    def adopt_first(self, run: Run, pins: dict[str, str]) -> tuple[bool, str | None]:
        """The one adoption rule, for every stage: a succeeded run with no adoption problem becomes current when the
        stage has no usable pointer (none, or one naming a run that is gone). Otherwise the current run stays.
        -> (is current now, why not)."""
        why = self.adoption_problem(run, pins) or self.variant_reason(run)
        if why:
            return False, why
        cur = self.pointer(run.stage)
        if cur.is_file() and not self.dangling(run.stage):
            if cur.read_text(encoding="utf-8").strip() == run.id:
                return True, None
            # the same rule per corpus or task: the first run of one the current run does not hold
            held = variants(self.current(run.stage))
            new = []
            for v in sorted(variants(run)):
                p = self.variant_pointer(run.stage, v)
                if self._gone(p) if p.is_file() else v not in held:
                    new.append(v)
            if new:
                for v in new:
                    atomic_write(self.variant_pointer(run.stage, v), run.id + "\n")
                return True, None
            kind = "scoped run, " if run.m.get("scope") else ""
            return False, (f"{kind}current/{run.stage}.txt already names "
                           f"{cur.read_text(encoding='utf-8').strip()}; only the first successful run of a stage "
                           "(or any run when the pointer is missing or dangling) becomes current by itself")
        self.adopt(run, pins)
        return True, None

    def adoption_problem(self, run: Run, pins: dict[str, str]) -> str | None:
        """Why a run must not become current, or None."""
        if run.status != "succeeded":
            return f"status is {run.status}"
        if (run.m.get("note") or "").startswith(NO_ADOPT):
            return run.m["note"]
        for p in run.m["corpus"]["pins"]:
            if pins.get(p["name"]) != p["commit"]:
                return f"corpus {p['name']} was read at {p['commit'][:12]}, not the pinned commit"
        return None

    def adopt(self, run: Run, pins: dict[str, str]) -> None:
        why = self.adoption_problem(run, pins)
        if why:
            raise RunError(f"cannot adopt {run.id}: {why}")
        if run.stage in VARIANT_PARAM:
            if self.pointer(run.stage).is_file() and not self.dangling(run.stage):
                old = self.current(run.stage)
                for v in variants(old):     # replacing the stage pointer must not move another corpus or task
                    if not self.variant_pointer(run.stage, v).is_file():
                        atomic_write(self.variant_pointer(run.stage, v), old.id + "\n")
            for v in variants(run):
                atomic_write(self.variant_pointer(run.stage, v), run.id + "\n")
        atomic_write(self.pointer(run.stage), run.id + "\n")
