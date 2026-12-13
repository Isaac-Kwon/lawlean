# SPDX-License-Identifier: Apache-2.0
"""A lawlean.run/v1 run (docs/contracts/run.md) for the in-process quality tools of lane Q."""
from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from lawlean.platform import runs

from .runio import ROOT


class StageRun:
    def __init__(self, run: runs.Run, workspace: Path) -> None:
        self.run, self.workspace, self.dir = run, workspace, run.dir
        self.artifacts: list[tuple[str, str]] = []     # (file name, artifact type)
        self.counts: dict | None = None

    def output(self, name: str, artifact: str) -> Path:
        self.artifacts.append((name, artifact))
        return self.dir / name


@contextmanager
def stage_run(workspace: Path, stage_id: str, params: dict, inputs: list[Path], corpora: dict[str, dict],
              out: Path | None = None) -> Iterator[StageRun]:
    """`inputs` are files under the workspace; `corpora` is the result of runio.pins()."""
    lock = ROOT / "corpus.lock.json"
    run = runs.create(
        out or workspace / "out", stage_id,
        params=params, code=runs.code_info(),
        inputs=[{"type": "file", "file": p.resolve().relative_to(workspace.resolve()).as_posix(),
                 "sha256": runs.sha256_file(p)} for p in inputs],
        corpus={"lock_sha256": runs.sha256_file(lock),
                "pins": [{"name": n, "commit": c["pin"]} for n, c in corpora.items()]})
    moved = [n for n, c in corpora.items() if not c["head_matches_pin"]]
    sr = StageRun(run, workspace)
    run.set_status("running")
    try:
        if moved:
            raise runs.RunError(f"corpus HEAD differs from the pin: {', '.join(moved)}")
        yield sr
    except BaseException as e:
        run.set_status("failed", error={"message": f"{type(e).__name__}: {e}"[:500]})
        raise
    run.m["outputs"] = [runs.describe(sr.dir / n, n, a) for n, a in sr.artifacts]
    if sr.counts:
        run.m["counts"] = sr.counts
    run.set_status("succeeded")


def write_jsonl(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_text(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
