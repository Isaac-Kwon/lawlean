# SPDX-License-Identifier: Apache-2.0
"""Run directory and manifest of a terms stage (lawlean.run/v1, schemas/run.v1.json).

Inputs that are files of another run are recorded as run inputs (run id, file, sha256) and so make the run a child of
that run; files of the repository (the data files) are recorded as file inputs relative to the repository root. With
`out` (the platform tool wrapper) the files go there and `terms_manifest.json` lists every input and output with sha256.
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from lawlean.platform import atomicio, runs
from lawlean.quality import runio

ROOT = Path(__file__).resolve().parents[2]


class Life:
    def __init__(self, dir: Path, sr=None) -> None:
        self.dir, self.sr, self.counts, self.notes = dir, sr, {}, {}

    def out(self, name: str, artifact: str = "terms") -> Path:
        p = (self.sr.output(name, artifact) if self.sr else self.dir / name)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


def sha(p: Path) -> str:
    return runio.sha256(p)


def _inputs(paths: list[Path], ws: Path) -> list[dict]:
    out = []
    runs_dir = (ws / "out" / "runs").resolve()
    for p in paths:
        rp = p.resolve()
        if runs_dir in rp.parents:
            rel = rp.relative_to(runs_dir).parts
            out.append({"type": "run", "run_id": rel[0], "file": "/".join(rel[1:]), "sha256": sha(rp), "artifact": "terms"})
            continue
        base = ROOT if ROOT in rp.parents else ws
        out.append({"type": "file", "file": rp.relative_to(base).as_posix(), "sha256": sha(rp)})
    return out


def _pins(ws: Path, strict: bool) -> dict:
    try:
        return runio.pins(ws / "data", ("legalize-kr",))
    except Exception:
        if strict:
            raise
        return {}


@contextmanager
def lifecycle(stage: str, params: dict, inputs: list[Path], out: Path | None, ws: Path | None = None) -> Iterator[Life]:
    ws = ws or runio.workspace()
    inputs = [Path(p) for p in inputs]
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        life = Life(out)
        yield life
        pins = _pins(ws, strict=False)
        doc = {"schema": "lawlean.terms-manifest/v1", "stage": stage, "params": params, "counts": life.counts,
               "corpus_pins": {n: c["pin"] for n, c in pins.items()},
               "inputs": [{"file": p.name, "sha256": sha(p)} for p in inputs],
               "outputs": [{"file": p.name, "sha256": sha(p)} for p in sorted(out.iterdir()) if p.is_file() and p.name != "terms_manifest.json"]}
        atomicio.write_text(out / "terms_manifest.json", json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
        return
    pins = _pins(ws, strict=True)
    ins = _inputs(inputs, ws)
    run = runs.create(ws / "out", stage, params=params, code=runs.code_info(), inputs=ins,
                      corpus={"lock_sha256": runs.sha256_file(ROOT / "corpus.lock.json"),
                              "pins": [{"name": n, "commit": c["pin"]} for n, c in pins.items()]},
                      parent_runs=sorted({i["run_id"] for i in ins if i["type"] == "run"}))
    from lawlean.quality.stagerun import StageRun
    sr = StageRun(run, ws)
    run.set_status("running")
    try:
        life = Life(run.dir, sr)
        yield life
    except BaseException as e:
        run.set_status("failed", error={"message": f"{type(e).__name__}: {e}"[:500]})
        raise
    run.m["outputs"] = [runs.describe(sr.dir / n, n, a) for n, a in sr.artifacts]
    total = int(next(iter(life.counts.values()), 0)) if life.counts else 0
    run.m["counts"] = {"unit": "row", "total": total}
    if life.notes:
        run.m["note"] = json.dumps(life.notes, ensure_ascii=False, sort_keys=True)[:1000]
    run.set_status("succeeded")
