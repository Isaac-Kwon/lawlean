# SPDX-License-Identifier: Apache-2.0
"""Shared plumbing of the reader stages: progress screen, input records with sha256, run manifests."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Callable

from lawlean.platform import dashkit, progress as job_progress, runfiles, runs
from lawlean.quality import runio
from lawlean.quality.stagerun import stage_run


def _source(p: Path, run_id: str | None) -> tuple[Path, str | None]:
    """The producing run's file (a graph view holds links to it) and that run's id."""
    r = runfiles.real(p)
    return r, (runfiles.run_id_of(r) or run_id) if r != p and run_id else run_id


def file_input(p: Path, run_id: str | None = None) -> dict:
    p, run_id = _source(p, run_id)
    return {"type": "file", "run": run_id, "file": p.name, "path": str(p), "sha256": runs.sha256_file(p),
            "bytes": p.stat().st_size}


def dir_input(p: Path, run_id: str | None = None) -> dict:
    p, run_id = _source(p, run_id)
    d = runs.describe(p, p.name, "dir")
    return {"type": "dir", "run": run_id, "file": p.name + "/", "path": str(p), "sha256": d["sha256"], "bytes": d["bytes"],
            "files": d["files"]}


def make_progress(title: str, plain: bool):
    board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
    ticker = dashkit.Ticker(10.0)
    t0 = time.monotonic()
    last = [0.0]

    def progress(s: dict) -> None:
        now = time.monotonic()
        job_progress.step(s["phase"], s["done"], s["total"] or None)       # the job's progress file (`lawlean --attach`)
        if board is None:
            if ticker.due() or s["phase"] in ("writing", "done"):
                print(f"[{int(now - t0):4d}s] {s['phase']}: {s['done']:,}/{s['total'] or '?'}", file=sys.stderr, flush=True)
            return
        if now - last[0] < 0.25:
            return
        last[0] = now
        if "q" in board.keys():
            raise KeyboardInterrupt
        th, size = board.theme(), board.size()
        done, total = s["done"], s["total"]
        head = [dashkit.progress_line(done, max(total, 1), size[0] - 5, th,
                                      f"{s['phase']}  {done:,}/{total:,}" if total else f"{s['phase']}  {done:,}")]
        board.draw(dashkit.batch_screen(size, th, dashkit.Line((title, "title")), head,
                                        rtitle=dashkit.Line((f"{int(now - t0)} s", "dim")), keys=[("q", "stop")]))

    return board, progress


def execute(stage: str, title: str, params: dict, inputs: list[dict], plain: bool, dest: Path | None,
            body: Callable[[Callable[[str], Path], Callable], dict], extra_manifest: dict | None = None) -> tuple[Path, dict]:
    """Run ``body(path_of, progress)`` (it returns {"counts": ..., "artifacts": {name: artifact}}) and write the
    manifests. With ``dest`` (the platform adapter) the outputs and ``reader_manifest.json`` go there; without it a new
    run directory with a lawlean.run/v1 manifest is made. ``inputs`` are records of file_input/dir_input."""
    ws = runio.workspace()
    pins = runio.pins(ws / "data", ("legalize-kr",))
    board, progress = make_progress(title, plain)
    files = [Path(i["path"]) for i in inputs if i["type"] == "file" and _inside(Path(i["path"]), ws)]
    try:
        if board:
            board.enter()
        try:
            if dest:
                dest.mkdir(parents=True, exist_ok=True)
                res = body(lambda n: dest / n, progress)
                where = dest
                write_view(dest, stage, title, res)
                write_manifest(where / "reader_manifest.json", stage, params, inputs, pins, res, extra_manifest)
            else:
                with stage_run(ws, stage, params, files, pins) as sr:
                    res = body(lambda n: sr.output(n, "reader"), progress)
                    sr.counts = res.get("run_counts")
                    if write_view(sr.dir, stage, title, res):
                        sr.artifacts.append(("view.json", "view"))
                    for i in inputs:
                        if i["type"] == "dir":
                            sr.run.m["inputs"].append({"type": "file", "file": i["file"], "sha256": i["sha256"]})
                    write_manifest(sr.dir / "reader_manifest.json", stage, params, inputs, pins, res, extra_manifest)
                    sr.artifacts.append(("reader_manifest.json", "reader"))
                where = sr.dir
        finally:
            if board:
                board.leave()
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        raise SystemExit(130)
    return where, res


def write_view(directory: Path, stage: str, title: str, res: dict) -> bool:
    """view.json of a reader run (docs/contracts/view.md); a failure to describe never fails the run."""
    from lawlean.platform import view
    try:
        view.auto(directory, stage, title, counts=res.get("counts") or {}, labels=["rule_based"])
    except (OSError, ValueError) as e:
        print(f"warning: view.json not written: {e}", file=sys.stderr)
        return False
    return True


def _inside(p: Path, ws: Path) -> bool:
    try:
        p.resolve().relative_to(ws.resolve())
        return True
    except ValueError:
        return False


def write_manifest(path: Path, stage: str, params: dict, inputs: list[dict], pins: dict, res: dict, extra: dict | None) -> None:
    m = {"schema": "lawlean.reader-manifest/v1", "stage": stage, "params": params,
         "code_commit": runio.git(runio.ROOT, "rev-parse", "HEAD"),
         "corpus_pins": {n: c["pin"] for n, c in pins.items()},
         "inputs": [{k: v for k, v in i.items() if k != "path"} | {"path": _rel(i["path"])} for i in inputs],
         "counts": res.get("counts"), "outputs": res.get("outputs"), **(extra or {})}
    path.write_text(json.dumps(m, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8", newline="\n")


def _rel(p: str) -> str:
    """Workspace-relative path (no user directories in the manifest)."""
    try:
        return Path(p).resolve().relative_to(runio.workspace().resolve()).as_posix()
    except ValueError:
        return Path(p).name


def write_jsonl(path: Path, rows, count: bool = False) -> int:
    n = 0
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
            n += 1
    return n
