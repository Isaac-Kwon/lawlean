# SPDX-License-Identifier: Apache-2.0
"""analyses/tax/chain.json: the reader view of a tax_chain run (TX4 `tax_view.json`) in the lawlean-data layout (TX6).

The file is the run's view document with the statute text taken out (analyses/ never carries statute text; the
viewer reads it from the pinned corpus), written as canonical compact JSON.  It is listed in the analyses manifest
with family `tax`, and the input run is recorded as a source with its manifest hash and code commit.
"""
from __future__ import annotations

import json
from pathlib import Path

from .analyses import ExportError, Log, _run_manifest, put, run_dirs, source_ref

VIEW = "tax_view.json"
REL = "tax/chain.json"
FAMILY = "tax"
# keys that hold statute text or an article/table heading in the view; dropped from every record
TEXT_KEYS = {"text", "context", "heading"}
NOTE = "statute text is not exported; read it from the pinned corpus by the unit uid"


def _strip(obj):
    if isinstance(obj, dict):
        return {k: _strip(v) for k, v in obj.items() if k not in TEXT_KEYS}
    if isinstance(obj, list):
        return [_strip(v) for v in obj]
    return obj


def adopted_run(out_root: Path, run_id: str | None = None) -> Path:
    """The named tax_chain run, or the newest successful, not superseded one that has a view file."""
    if run_id:
        run = out_root / "runs" / run_id
        if not (run / VIEW).is_file():
            raise ExportError(f"tax_chain run {run_id} has no {VIEW}")
        return run
    for p in reversed(run_dirs(out_root, "tax_chain")):
        m = _run_manifest(p)
        if m.get("status") in ("succeeded", "ok") and not m.get("superseded_by") and (p / VIEW).is_file():
            return p
    raise ExportError(f"no adopted tax_chain run with a {VIEW}")


def view_bytes(run: Path) -> bytes:
    doc = _strip(json.loads((run / VIEW).read_text(encoding="utf-8")))
    doc["meta"] = dict(doc.get("meta") or {}, run=run.name, text_note=NOTE)
    return (json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def export_tax(root: Path, out_root: Path, run_id: str | None, log: Log):
    """Write analyses/tax/chain.json under `root`; returns (file entries, source ref, run)."""
    run = adopted_run(out_root, run_id)
    data = view_bytes(run)
    f = put(root, REL, data, family=FAMILY)
    log(f"tax: {REL} from {run.name} ({len(data)} bytes)")
    return [f], source_ref(run, {VIEW: f["sha256"]}), run
