# SPDX-License-Identifier: Apache-2.0
"""Seeded samples of 30 items per class for an independent judge. This module and the stage do not judge.

Classes: in_range, out_of_range, partial_overlap, not_comparable (pairs of range_values.tsv) and outlier (outliers.tsv).
`samples.tsv` columns carry what the judge needs and empty `verdict` and `reason` to be filled by the judge. The draw is
independent of the row order (rows are sorted by key first) and repeatable for one seed.
"""
from __future__ import annotations

from pathlib import Path

from lawlean.survey import common

CLASSES = ("in_range", "out_of_range", "partial_overlap", "not_comparable", "outlier")
SAMPLE_COLS = ["group", "key", "src", "dst", "law", "concept", "range", "value", "result", "reason", "force", "surface",
               "dst_surface", "sentence", "dst_sentence", "verdict", "reason_judged"]


def flat(s: dict) -> dict:
    out = {c: s.get(c, "") for c in SAMPLE_COLS}
    out["group"] = s["group"]
    out["sentence"] = s.get("sentence") or s.get("surface", "")
    out["force"] = s.get("src_force") or s.get("force", "")
    out["value"] = s.get("value", "")
    out["src"] = s.get("src") or s.get("examples", "")
    out["verdict"] = s.get("verdict", "")
    out["reason_judged"] = s.get("reason", "")        # merge_judgements puts the judge's reason in `reason`
    out["reason"] = s.get("why", "")                   # the stage's own reason (comparison or not-comparable cause)
    return out


def draw(run_dir: Path, seed: int, n: int = common.SAMPLE_N) -> list[dict]:
    """Samples from the result files of a finished run (the `sample` command)."""
    out = []
    pairs = common.read_tsv(run_dir / "range_values.tsv")
    for g in ("in_range", "out_of_range", "partial_overlap", "not_comparable"):
        rows = [{**p, "why": p["reason"]} for p in pairs if p["result"] == g]
        out += common.merge_judgements(common.sample_rows(rows, "key", seed, n), None, g)
    path = run_dir / "outliers.tsv"
    if path.exists():
        rows = common.read_tsv(path)
        for r in rows:
            r["key"] = f"{r['concept']}|{r['vtype']}|{r['cmp']}|{r['base']}|{r['anchor']}|{r['force']}|{r['value']}"
        out += common.merge_judgements(common.sample_rows(rows, "key", seed, n), None, "outlier")
    return out
