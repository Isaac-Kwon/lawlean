#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""HS3: the modal study. Classes every clause-final predicate of the pinned legalize-kr text by the harness's own modality
patterns (prohibition, cannot, obligation, may, negation, deeming, presumption, declarative), groups the hits by (modality,
attached verb), draws a seeded stratified sample of about --target lines (groups of at most K hits in full, larger groups
capped at K, groups under --min-group pooled per modality as (rare) and capped at --rare-cap), and writes packets of about 250 lines (<modality>_NN.jsonl) and one open-coding file of 300 lines per
modality. The `cannot` modality is counted but not sampled unless --include-cannot (HS1 did it: scripts/cannot_study.py).
No model is called.

  python scripts/modal_study.py [--limit N] [--target 30000] [--seed S] [--workers N] [--include-cannot] [--replaces RUN_ID] [--out-dir DIR]

Without --out-dir a run is made under out/runs (manifest: every input file with sha256, corpus pin, code commit, command, K, seed).
--limit reads only the first N law files (a trial; the run is marked so in its params). Status lines go to stderr (`--plain`
is accepted for the stage wrapper). Results are review candidates, not errors.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.platform import runs                                      # noqa: E402
from lawlean.quality import runio                                      # noqa: E402
from lawlean.quality.stagerun import stage_run                         # noqa: E402
from lawlean.survey import common                                      # noqa: E402
from lawlean.survey.modal import run as modal                          # noqa: E402

STAGE = "modal_study"


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, help="read only the first N law files (trial)")
    ap.add_argument("--target", type=int, default=modal.TARGET_TOTAL, help="about this many sample lines over all sampled modalities")
    ap.add_argument("--seed", type=int, default=modal.SEED, help="sampling seed")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="scan processes (1 = in this process)")
    ap.add_argument("--min-group", type=int, default=modal.MIN_GROUP, help="verb groups with fewer distinct sentences are pooled as (rare)")
    ap.add_argument("--rare-cap", type=int, default=modal.RARE_CAP, help="sample cap of each modality's (rare) pool")
    ap.add_argument("--include-cannot", action="store_true", help="also sample and pack the cannot modality (done by HS1)")
    ap.add_argument("--replaces", metavar="RUN_ID", help="run id of an earlier modal study this run replaces (recorded in the manifest params as `replaces`)")
    ap.add_argument("--out-dir", type=Path, help="write the files here instead of a new run (trial, no manifest)")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines (the default)")
    a = ap.parse_args(argv)
    ws = runio.workspace()
    repo = ws / "data" / "legalize-kr"
    pin_date = common.pinned_at()
    t0 = time.monotonic()
    say = lambda m: print(f"[{int(time.monotonic() - t0):4d}s] HS3 {m}", file=sys.stderr, flush=True)
    kw = {"limit": a.limit, "say": say, "workers": a.workers, "target": a.target, "seed": a.seed, "include_cannot": a.include_cannot,
          "min_group": a.min_group, "rare_cap": a.rare_cap}
    keys = ("hits", "distinct_hits", "sampling")
    if a.out_dir:
        a.out_dir.mkdir(parents=True, exist_ok=True)
        s = modal.run(repo, a.out_dir, pin_date, **kw)
        print(json.dumps({k: s[k] for k in keys}, ensure_ascii=False))
        return 0
    pins = runio.pins(ws / "data", ("legalize-kr",))
    say("hashing inputs")
    files = sorted((repo / "kr").glob("*/*.md"))
    if a.limit:
        files = files[: a.limit]
    inputs = files + [modal.OPENCODE_PROMPT]
    params = {"command": "scripts/modal_study.py" + "".join(f" {f} {v}" for f, v in (("--limit", a.limit), ("--target", a.target), ("--seed", a.seed), ("--min-group", a.min_group), ("--rare-cap", a.rare_cap)) if v is not None)
              + (" --include-cannot" if a.include_cannot else ""),
              "limit": a.limit, "pin_date": pin_date, "target_total": a.target, "seed": a.seed, "include_cannot": a.include_cannot,
              "min_group": a.min_group, "rare_cap": a.rare_cap, "workers": a.workers, "opencode_prompt_sha256": modal.prompt_sha(), "packet_target": 250, "opencode_lines": 300}
    if a.replaces:
        params["replaces"] = a.replaces
    with stage_run(ws, STAGE, params, inputs, pins) as sr:
        s = modal.run(repo, sr.dir, pin_date, **kw)
        for p in sorted(sr.dir.rglob("*")):
            if p.is_file() and "logs" not in p.parts and p.name != "manifest.json":
                sr.artifacts.append((p.relative_to(sr.dir).as_posix(), "survey"))
        sr.counts = {"unit": "row", "total": s["hits"]}
        sr.run.m["params"].update({"K": s["sampling"]["K"], "sample_total": s["sampling"]["sample_total"],
                                   "hits_by_modality": {m: v["hits"] for m, v in s["by_modality"].items()}})
    print(sr.dir)
    print(json.dumps({k: s[k] for k in keys}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
