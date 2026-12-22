# SPDX-License-Identifier: Apache-2.0
"""Adapter for the older `sym_run/<tag>/` layout: one directory per tag with `answers.jsonl`, `lean/`, `plan.tsv`,
`report.json` (or `report.md`) and no run manifest. The adapter synthesises a manifest-like record for each tag, marked
`synthesised: true`, so that the exporter places, redacts, hashes and indexes the tag like any run.

Fields of the record: stage `sym_run`, `run_tag`, `model` (from report.json `model`, else the first backtick-quoted word
after "model" in report.md), `created_at` (from a `YYYYMMDD_HHMMSS` tag, else the modification time of the report or
answers file, UTC), status `synthesised`.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

STAGE = "sym_run"
_TAG_TS = re.compile(r"^(\d{8})_(\d{6})")
_MD_MODEL = re.compile(r"model\s*`([^`]+)`")


def run_id(tag: str) -> str:
    return f"{STAGE}-{tag}"


def synth_manifest(d: Path) -> dict:
    tag = d.name
    model = ""
    rj = d / "report.json"
    if rj.is_file():
        try:
            model = str(json.loads(rj.read_text(encoding="utf-8")).get("model") or "")
        except (OSError, ValueError):
            model = ""
    if not model and (d / "report.md").is_file():
        m = _MD_MODEL.search((d / "report.md").read_text(encoding="utf-8", errors="replace"))
        model = m.group(1) if m else ""
    ts = _TAG_TS.match(tag)
    if ts:
        created = f"{ts.group(1)[:4]}-{ts.group(1)[4:6]}-{ts.group(1)[6:]}T{ts.group(2)[:2]}:{ts.group(2)[2:4]}:{ts.group(2)[4:]}"
    else:
        ref = next((p for p in (rj, d / "report.md", d / "answers.jsonl") if p.is_file()), None)
        created = datetime.fromtimestamp(ref.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S") if ref else ""
    return {"schema": "lawlean.run/v1", "synthesised": True, "source_layout": "sym_run", "stage": STAGE, "run_tag": tag,
            "run_id": run_id(tag), "status": "synthesised", "model": model, "created_at": created}
