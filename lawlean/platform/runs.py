"""Run library: manifests, hashes, status, locks and current pointers (docs/contracts/run.md)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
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


def atomic_write(path: Path, text: str) -> None:
    """tmp then replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(text.encode("utf-8"))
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

    def save(self) -> None:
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


def read(manifest_path: Path, workspace: Path | None = None) -> Run | None:
    """None for a missing file or a manifest that is not lawlean.run/v1."""
    try:
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(m, dict) or m.get("schema") != SCHEMA or not isinstance(m.get("stage"), dict):
        return None
    d = manifest_path.parent
    root = d
    ref = d / "ref.json"        # by-reference import: outputs live elsewhere in the workspace
    if ref.is_file():
        rel = json.loads(ref.read_text(encoding="utf-8"))["root"]
        root = (workspace or d.parents[2]) / rel
    return Run(d, m, root)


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
        return self.get(p.read_text(encoding="utf-8").strip())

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
        atomic_write(self.pointer(run.stage), run.id + "\n")
