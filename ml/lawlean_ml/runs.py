# SPDX-License-Identifier: Apache-2.0
"""Run directories of lawlean-ml: <out>/<stamp>-<stage>-<hex>/ with a manifest (lawlean-ml.run/v1).

The manifest holds no host name, user name or absolute path: inputs are a label, a file name and a hash.
"""
from __future__ import annotations

import datetime as dt
import json
import secrets
import subprocess
from pathlib import Path

from .load import sha256

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "lawlean-ml.run/v1"


def new_run(out: Path, stage: str) -> Path:
    d = out / f"{dt.datetime.now():%Y%m%d-%H%M%S}-{stage}-{secrets.token_hex(2)}"
    d.mkdir(parents=True)
    return d


def commit() -> dict:
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {"repo": "lawlean-ml", "commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain", "-uno"))}


def input_ref(path: Path, label: str, run_id: str | None = None) -> dict:
    return {"label": label, "file": path.name, "sha256": sha256(path), **({"run_id": run_id} if run_id else {})}


def write_manifest(run: Path, stage: str, inputs: list[dict], params: dict, extra: dict | None = None) -> None:
    outputs = [{"path": p.relative_to(run).as_posix(), "sha256": sha256(p), "bytes": p.stat().st_size}
               for p in sorted(run.rglob("*")) if p.is_file() and p.name != "manifest.json"]
    (run / "manifest.json").write_text(json.dumps({
        "schema": SCHEMA, "run_id": run.name, "stage": stage, "created": dt.datetime.now().isoformat(timespec="seconds"),
        "code": commit(), "inputs": inputs, "params": params, "outputs": outputs, **(extra or {}),
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows) -> int:
    n = 0
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    return n


def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip():
                yield json.loads(ln)
