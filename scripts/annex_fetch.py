#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fetch the files of pinned annexes (별표) that the collected official annex list does not cover.

  python scripts/annex_fetch.py --dry-run                 # how many files are missing, no network
  python scripts/annex_fetch.py                           # fetch them; run again to continue

The links come from the front matter of the pinned statute files; the machinery is the law.go.kr collector's
(collect_lawgo_all.py: ledger, retries, guards, dashboard), with at most 2 workers and a gap of 0.5 s or more. Files go
to <cache>/files/<flSeq mod 100>/<flSeq>.<ext>; a file that is there is never asked again or overwritten. No key is
needed. Writes a run directory with annex_fetch.json (every wanted file and whether it is there now) and its manifest.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import collect_lawgo_all as collector  # noqa: E402
import lawgo_dashboard as dash  # noqa: E402
from lawgo_catalog import Spec  # noqa: E402
from lawlean.annex import fetch  # noqa: E402
from lawlean.llmops import lawgo, runs  # noqa: E402
from lawlean.platform import atomicio, config, dashkit  # noqa: E402

MAX_WORKERS, MIN_GAP = 2, 0.5
SPEC = Spec("annex_files", "files", 11, dir="files")


def write_new(path: Path, data: bytes) -> bool:
    """Create `path` with `data`; False, and nothing changed, when it exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}-{threading.get_ident()}.part")
    try:
        tmp.write_bytes(data)
        try:
            os.link(tmp, path)                          # atomic, and fails when the name is taken
        except FileExistsError:
            return False
        except OSError:                                 # a file system without hard links
            try:
                with path.open("xb") as fh:
                    fh.write(data)
            except FileExistsError:
                return False
        return True
    finally:
        tmp.unlink(missing_ok=True)


def keep_earlier(path: Path) -> Path:
    """`path`, after an earlier report there was renamed to the next free name (a continued run writes it again)."""
    if path.exists():
        n = 1
        while path.with_name(f"{path.stem}.{n}{path.suffix}").exists():
            n += 1
        path.rename(path.with_name(f"{path.stem}.{n}{path.suffix}"))
    return path


class AnnexCollector(collector.Collector):
    """The collector with the jobs given instead of read from cached list answers."""

    def __init__(self, jobs, *args, **kw):
        super().__init__(*args, **kw)
        self.jobs = jobs

    def held(self, job) -> bool:                       # under any extension the store knows
        return any(self.store.path(job.spec, job.stem, ext).exists() for ext in collector.EXTS)

    def save(self, job, data: bytes, ext: str) -> bool:
        return not self.held(job) and write_new(self.store.path(job.spec, job.stem, ext), data)

    def build_stage(self, stage: int) -> None:
        self.stage = stage
        self.add(self.jobs)
        self.stats[SPEC.name]["built"] = True

    def apply_controls(self) -> None:                  # the daemon's controls may not exceed the limits
        super().apply_controls()
        self.n_workers, self.gap = min(self.n_workers, MAX_WORKERS), max(self.gap, MIN_GAP)

    def key_press(self, k: str) -> None:
        super().key_press(k)
        self.n_workers, self.gap = min(self.n_workers, MAX_WORKERS), max(self.gap, MIN_GAP)


def main(argv: list[str] | None = None, *, get=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", type=Path, help="pinned legalize-kr checkout; default: <data>/legalize-kr")
    ap.add_argument("--cache", type=Path, help="law.go.kr cache; default: <data>/collection/lawgo-api")
    ap.add_argument("--dest", type=Path, help="write annex_fetch.json here (platform adapter) instead of a new run")
    ap.add_argument("--runs", type=Path, help="run store; default: <workspace>/out/runs")
    ap.add_argument("--dry-run", action="store_true", help="count the missing files, no network, nothing written")
    ap.add_argument("--include-deleted", action="store_true", help="also fetch annexes the pinned title says are deleted")
    ap.add_argument("--workers", type=int, default=MAX_WORKERS, help="1 or 2")
    ap.add_argument("--gap", type=float, default=MIN_GAP, help="pause of each worker between requests, 0.5 s or more")
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0, help="stop after N requests")
    ap.add_argument("--retry-failed", action="store_true", help="ask again for items that failed for a permanent cause")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the dashboard")
    a = ap.parse_args(argv)
    cfg = config.load()
    corpus = a.corpus or cfg.data / "legalize-kr"
    cache = a.cache or cfg.data / "collection" / lawgo.COLLECTION
    if not (corpus / "kr").is_dir():
        sys.exit(f"no pinned corpus at {corpus}")
    index_there = any((cache / "licbyl").rglob("*.json"))
    if not index_there:
        sys.exit(f"no licbyl answers in {cache}: every annex would look missing")
    wanted, counts = fetch.wanted(corpus, cache, a.include_deleted)
    print(json.dumps(counts, ensure_ascii=False))
    jobs = []
    for stem, row in wanted.items():
        link = collector.file_link(row["link"])
        jobs.append(collector.Job(SPEC, stem, url=link[1]))
    if a.dry_run:
        print(f"would fetch {len(jobs):,} files from the pinned links")
        if a.dest:
            atomicio.write_text(keep_earlier(a.dest / "annex_fetch.json"), json.dumps({"dry_run": True, "counts": counts}) + "\n")
        return 0
    store = collector.Store(cache, cfg.data.parent)
    workers, gap = max(1, min(MAX_WORKERS, a.workers)), max(MIN_GAP, a.gap)
    use_tui = dashkit.use_tui(a.plain)
    c = AnnexCollector(jobs, store, [SPEC], {SPEC.name: SPEC}, "", get or collector.http_get, workers, gap,
                       max(0, a.retries), a.limit, plain=not use_tui, retry_failed={"*"} if a.retry_failed else set())
    board = dash.LawgoDashboard("auto", None) if use_tui else None
    c.run(list(argv if argv is not None else sys.argv[1:]), board)
    print(f"{c.reason}: requests {c.asked:,}, saved {c.ok:,}, failed {c.failed:,}")

    dest = a.dest or runs.new_run_dir(a.runs or cfg.out / "runs", "annex-fetch")
    dest.mkdir(parents=True, exist_ok=True)
    result = fetch.outcome(wanted, cache / "files")
    status = collections.Counter(r["status"] for r in result)
    atomicio.write_text(keep_earlier(dest / "annex_fetch.json"), json.dumps(
        {"source": "https://www.law.go.kr (flDownload links of the pinned corpus)", "counts": {**counts, **status},
         "requests": c.asked, "saved": c.ok, "failed": c.failed, "stopped": c.reason, "files": result},
        ensure_ascii=False, indent=1) + "\n")
    if not a.dest:
        runs.write_manifest(dest, "annex_fetch", params={k: str(v) for k, v in vars(a).items() if v not in (None, False)},
                            inputs=[{"corpus": corpus.as_posix(), "commit": fetch.commit_of(corpus)}],
                            outputs=[dest / "annex_fetch.json"])
    print(dest)
    return 0 if c.reason == "finished" and not c.failed else 1


if __name__ == "__main__":
    sys.exit(main())
