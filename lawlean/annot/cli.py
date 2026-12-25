# SPDX-License-Identifier: Apache-2.0
"""What the annotation scripts share: the store argument, run directories and their manifests."""
from __future__ import annotations

import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from lawlean.annot import store
from lawlean.quality import runio
from lawlean.quality.stagerun import stage_run


def utf8_streams() -> None:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")


def add_common(ap) -> None:
    ap.add_argument("--store", type=Path, help="annotation store: an annot_import run directory or a records.jsonl file, inside the workspace")
    ap.add_argument("--out-dir", type=Path, help="write the files here instead of a new run (no manifest)")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")


def store_path(ws: Path, value: Path | None) -> Path:
    if value is None:
        found = store.latest_run(ws)
        if not found:
            raise SystemExit("no annot_import run found; give --store")
        return found
    for p in (Path(value), ws / "out" / "runs" / value):
        if p.exists():
            return p.resolve()
    raise SystemExit(f"store not found: {value}")


class Output:
    """The output directory of a script, the files it writes there and, for a new run, its manifest."""

    def __init__(self, directory: Path) -> None:
        self.dir = Path(directory)
        self.artifacts: list[str] = []
        self.counts: int | None = None

    def path(self, name: str) -> Path:
        self.artifacts.append(name)
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


@contextmanager
def output(ws: Path, stage: str, out_dir: Path | None, params: dict, inputs: set[Path] | list[Path]) -> Iterator[Output]:
    """`inputs` are the files read so far (hashed into the manifest; those outside the workspace are left out)."""
    if out_dir:
        out = Output(out_dir)
        out.dir.mkdir(parents=True, exist_ok=True)
        yield out
        return
    inside = sorted({p.resolve() for p in inputs if p.resolve().is_relative_to(ws.resolve())})
    with stage_run(ws, stage, params, inside, runio.pins(ws / "data", ("legalize-kr",))) as sr:
        out = Output(sr.dir)
        yield out
        sr.artifacts += [(n, "annot") for n in out.artifacts]
        if out.counts is not None:
            sr.counts = {"unit": "row", "total": out.counts}


def command(script: str, argv: list[str] | None) -> str:
    return f"scripts/{script} " + " ".join(sys.argv[1:] if argv is None else argv)
