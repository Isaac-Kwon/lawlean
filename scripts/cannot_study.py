#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""HS1: the "할 수 없다" study. Finds every "<verb> 수 없다" form in the pinned legalize-kr text, groups the hits by the verb
they attach to and its class, and writes the labelling packets (JSONL, about 300 sentences each). No model is called.

  python scripts/cannot_study.py [--limit N] [--out-dir DIR]

Without --out-dir a run is made under out/runs (manifest: every input file with sha256, corpus pin, code commit, command).
--limit reads only the first N law files (a trial; the run is marked so in its params). Status lines go to stderr (`--plain`
is accepted for the stage wrapper). Results are review candidates, not errors.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.platform import runs                                      # noqa: E402
from lawlean.quality import runio                                      # noqa: E402
from lawlean.quality.stagerun import stage_run                         # noqa: E402
from lawlean.survey import common                                      # noqa: E402
from lawlean.survey.cannot import run as cannot                        # noqa: E402

STAGE = "cannot_study"


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, help="read only the first N law files (trial)")
    ap.add_argument("--out-dir", type=Path, help="write the files here instead of a new run (trial, no manifest)")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines (the default)")
    a = ap.parse_args(argv)
    ws = runio.workspace()
    repo = ws / "data" / "legalize-kr"
    pin_date = common.pinned_at()
    t0 = time.monotonic()
    say = lambda m: print(f"[{int(time.monotonic() - t0):4d}s] HS1 {m}", file=sys.stderr, flush=True)
    if a.out_dir:
        a.out_dir.mkdir(parents=True, exist_ok=True)
        s = cannot.run(repo, a.out_dir, pin_date, a.limit, say)
        print(json.dumps({k: s[k] for k in ("hits", "in_force", "not_yet_in_force")}, ensure_ascii=False))
        return 0
    pins = runio.pins(ws / "data", ("legalize-kr",))
    say("hashing inputs")
    files = sorted((repo / "kr").glob("*/*.md"))
    if a.limit:
        files = files[: a.limit]
    inputs = files + [cannot.PROMPT]
    params = {"command": "scripts/cannot_study.py" + (f" --limit {a.limit}" if a.limit else ""), "limit": a.limit, "pin_date": pin_date,
              "prompt_sha256": cannot.prompt_sha(), "packet_size": cannot.PACKET_SIZE}
    with stage_run(ws, STAGE, params, inputs, pins) as sr:
        s = cannot.run(repo, sr.dir, pin_date, a.limit, say)
        for p in sorted(sr.dir.rglob("*")):
            if p.is_file() and "logs" not in p.parts and p.name != "manifest.json":
                sr.artifacts.append((p.relative_to(sr.dir).as_posix(), "survey"))
        sr.counts = {"unit": "hit", "total": s["hits"]}
    print(sr.dir)
    print(json.dumps({k: s[k] for k in ("hits", "in_force", "not_yet_in_force", "representatives")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
