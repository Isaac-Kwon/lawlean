#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Q1.1: date table of the pinned snapshot (frontmatter only) and date-based views.

  python scripts/q1_law_dates.py build                       # → out/runs/<id>/law_dates.jsonl + .duckdb
  python scripts/q1_law_dates.py at --run <dir> --at 2000-01-01 [--corpus law] [--list pending]
  python scripts/q1_law_dates.py verify --run <dir>          # pre-1970 count, 5 samples against the source
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import log  # noqa: E402
from lawlean.quality import dates  # noqa: E402
from lawlean.quality.runio import Run, git, pins, workspace  # noqa: E402

COLS = ("uid", "corpus", "title", "kind", "status", "mst", "number", "promulgated", "issued", "effective",
        "promulgated_iso", "effective_iso", "date_restored", "file")


def to_duckdb(jsonl: Path, db: Path) -> None:
    import duckdb
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in (*COLS, "error"))
    con = duckdb.connect(str(db))
    con.execute(f"CREATE TABLE law_dates AS SELECT * REPLACE (CAST(promulgated_iso AS DATE) AS promulgated_iso, "
                f"CAST(effective_iso AS DATE) AS effective_iso) FROM read_json('{jsonl.as_posix()}', "
                f"format='newline_delimited', columns={{{spec}}})")
    con.close()


def build(a) -> None:
    names = tuple(dates.CORPUS_SPECS[c][0] for c in a.corpus)
    state = pins(a.data, names)
    for n, st in state.items():
        if not st["head_matches_pin"]:
            print(f"WARNING {n}: checkout HEAD {st['head'][:12]} != pin {st['pin'][:12]}; reading the pinned commit",
                  file=sys.stderr)
    with Run("q1-dates", params={"corpora": a.corpus, "source": "git objects at pin"}, corpora=state) as run:
        out = run.dir / "law_dates.jsonl"
        stats: Counter = Counter()
        with out.open("w", encoding="utf-8", newline="\n") as fh:
            for corpus in a.corpus:
                commit = state[dates.CORPUS_SPECS[corpus][0]]["pin"]
                for r in log.track(dates.iter_corpus(corpus, a.data, commit), desc=corpus, unit="files"):
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                    stats[f"{corpus}.files"] += 1
                    if r.get("error"):
                        stats[f"{corpus}.errors"] += 1
                        continue
                    for k in ("uid", "promulgated_iso", "effective_iso"):
                        if not r.get(k):
                            stats[f"{corpus}.no_{k}"] += 1
                    if r.get("date_restored"):
                        stats[f"{corpus}.date_restored"] += 1
                    if (r.get("promulgated_iso") or "9") < "1970-01-01":
                        stats[f"{corpus}.pre1970"] += 1
        to_duckdb(out, run.dir / "law_dates.duckdb")
        run.stats = dict(sorted(stats.items()))
    print(json.dumps({"run": str(run.dir), **run.stats}, ensure_ascii=False, indent=1))


def view(a) -> None:
    with (a.run / "law_dates.jsonl").open(encoding="utf-8") as fh:
        rows = (r for r in map(json.loads, fh) if not r.get("error") and r["corpus"] in a.corpus)
        stats: Counter = Counter()
        shown = []
        for r in dates.as_of(rows, a.at):
            stats[f"{r['corpus']}.{r['as_of_status']}"] += 1
            if a.list == r["as_of_status"] and len(shown) < a.limit:
                shown.append(f"{r['uid']}\t{r['promulgated']}\t{r['effective']}\t{r['title']}")
    _, note = dates.open_history(a.data / "legalize-kr")
    print(json.dumps({"as_of": a.at, **dict(sorted(stats.items()))}, ensure_ascii=False, indent=1))
    print("older versions: not available" + (f" ({note})" if note else ""))
    for line in shown:
        print(line)


def verify(a) -> None:
    """Independent re-read of the source (regex, not the YAML parser) for a few records."""
    with (a.run / "law_dates.jsonl").open(encoding="utf-8") as fh:
        rows = [r for r in map(json.loads, fh) if not r.get("error")]
    pre = [r for r in rows if (r.get("promulgated_iso") or "9") < "1970-01-01"]
    rng = random.Random(a.seed)
    sample = rng.sample(pre, min(2, len(pre)))
    restored = [r for r in rows if r.get("date_restored")]
    sample += rng.sample(restored, min(1, len(restored)))
    for corpus in ("law", "admrule", "ordinance"):
        pool = [r for r in rows if r["corpus"] == corpus]
        if pool:
            sample.append(rng.choice(pool))
    state = pins(a.data)
    bad = 0
    for r in sample:
        repo = dates.CORPUS_SPECS[r["corpus"]][0]
        src = git(a.data / repo, "show", f"{state[repo]['pin']}:{r['file']}").lstrip("\ufeff")
        head = src.split("\n---", 1)[0]
        got = {}
        for field, key in (("promulgated", "공포일자"), ("issued", "발령일자"), ("effective", "시행일자")):
            if re.search(rf"^{key}보정:\s*true", head, re.M):
                key += "원문"
            m = re.search(rf"^{key}:\s*['\"]?([^'\"\r\n]*?)['\"]?\s*$", head, re.M)
            got[field] = (m.group(1) or None) if m else None
        ok = all(r.get(k) == v for k, v in got.items())
        bad += not ok
        print(("OK  " if ok else "BAD ") + f"{r['uid']} 공포={r['promulgated']} 발령={r['issued']} "
              f"시행={r['effective']} {r['file']}")
    print(f"pre-1970 promulgations: {len(pre)}; samples {len(sample)}, mismatches {bad}")
    sys.exit(1 if bad or not pre else 0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "at", "verify"])
    ap.add_argument("--data", type=Path, default=workspace() / "data")
    ap.add_argument("--corpus", action="append", choices=list(dates.CORPUS_SPECS))
    ap.add_argument("--run", type=Path)
    ap.add_argument("--at")
    ap.add_argument("--list", choices=["in_force", "pending", "unavailable", "repealed", "unknown"])
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    a.corpus = a.corpus or list(dates.CORPUS_SPECS)
    if a.cmd != "build" and not a.run:
        ap.error("--run is required")
    if a.cmd == "at" and not a.at:
        ap.error("--at is required")
    {"build": build, "at": view, "verify": verify}[a.cmd](a)


if __name__ == "__main__":
    main()
