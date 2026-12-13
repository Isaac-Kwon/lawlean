# SPDX-License-Identifier: Apache-2.0
"""Input runs of the lawmap stage: resolve a run id or path, read the graph and the finding counts per law."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from . import build


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def resolve_run(ws: Path, ref: str | Path) -> Path:
    """A run directory from a path or from a run id under <workspace>/out/runs."""
    p = Path(ref)
    if p.is_dir():
        return p.resolve()
    q = ws / "out" / "runs" / str(ref)
    if q.is_dir():
        return q.resolve()
    raise FileNotFoundError(f"no run directory {ref}")


def run_id_of(p: Path) -> str | None:
    for q in (p, *p.parents):
        if q.parent.name == "runs":
            return q.name
    return None


def superseded_by(run: Path) -> str | None:
    try:
        return json.loads((run / "manifest.json").read_text(encoding="utf-8")).get("superseded_by")
    except (OSError, ValueError):
        return None


def broken_refs(run: Path) -> tuple[dict, Path]:
    """analyses run -> broken reference candidates per citing law, by grade."""
    f = run / "analysis" / "broken_refs.csv"
    with f.open(encoding="utf-8", newline="") as fh:
        rows = [(build.law_of(r["src"]), r["grade"]) for r in csv.DictReader(fh)]
    return build.count_findings(rows), f


def check_defects(run: Path) -> tuple[dict, Path]:
    """17_check run -> defect candidates per law, by code."""
    f = run / "check" / "defects.jsonl"
    return build.count_findings((d["law"], d["code"]) for d in build.iter_jsonl(f)), f


def rule_checks(run: Path) -> tuple[dict, Path]:
    """q7 run -> rule-check candidates per law, by check."""
    f = run / "items.jsonl"
    return build.count_findings((d["law"], d["check"]) for d in build.iter_jsonl(f)), f


def verify_refs(run: Path) -> tuple[dict, list[Path]]:
    """verify_refs run -> disagreements with law.go.kr per citing law: article pairs seen by one side only, and
    flagged same-law anaphora."""
    pairs, flags = run / "cross_pairs.jsonl", run / "same_flagged.jsonl"
    rows = [(d["key"][0], d["status"]) for d in build.iter_jsonl(pairs) if d["status"] != "both"]
    rows += [(build.law_of(d["src"]), "flag:" + d["flag"]) for d in build.iter_jsonl(flags)]
    return build.count_findings(rows), [pairs, flags]


# the files each finding source reads, relative to its run directory
SOURCE_FILES = {"analyses": ("analysis/broken_refs.csv",), "checks": ("check/defects.jsonl",),
                "rules": ("items.jsonl",), "verify": ("cross_pairs.jsonl", "same_flagged.jsonl")}


def source_files(key: str, run: Path) -> list[Path]:
    return [run / f for f in SOURCE_FILES[key]]
