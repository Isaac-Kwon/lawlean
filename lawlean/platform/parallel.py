# SPDX-License-Identifier: Apache-2.0
"""Ordered process-pool map for the slow per-item corpus loops (wave 13).

    for result in parallel.pmap(fn, items, workers, initializer=_init, initargs=(state,), desc="...", unit="..."):
        ...                      # results come back in input order, so the parent can write files as the serial loop did

workers: 0 = default min(8, CPUs); 1 = no processes at all (fn runs in this process; `initializer` is called once
here), the reference path for byte-identical comparison and for debugging. Windows starts workers by spawn, so `fn`
and `initializer` must be module-level functions and shared read-only state goes through `initargs` once per
worker, never per task. Items are cut into chunks (`chunksize`), at most `workers * ahead` chunks are in flight, so
a slow consumer does not pile up results. Ctrl-C in the parent cancels pending chunks and terminates the workers
(they ignore SIGINT themselves), so no process is left behind.

[한국어] 느린 항목별 반복용 순서 보존 프로세스 풀 map. workers=1 은 프로세스 없이 직렬 실행(기준 경로).
"""
from __future__ import annotations

import os
import signal
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Callable, Iterable, Iterator, Sequence

from lawlean.platform import config, log

AHEAD = 3          # chunks in flight per worker


def default_workers(workers: int = 0) -> int:
    """0 (or less) = defaults.workers of ~/.lawlean/settings.json, else min(8, CPUs); otherwise the number asked for."""
    if workers and workers > 0:
        return workers
    return config.settings_workers() or min(8, os.cpu_count() or 2)


def add_args(ap) -> None:
    ap.add_argument("--workers", type=int, default=0,
                    help="processes for the per-item loops (0 = min(8, CPUs), 1 = serial reference path)")


def _quiet_init(initializer: Callable | None, initargs: tuple) -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)   # the parent decides what an interrupt means
    if initializer is not None:
        initializer(*initargs)


def _run_chunk(fn: Callable, chunk: Sequence) -> list:
    return [fn(x) for x in chunk]


def pmap(fn: Callable[[Any], Any], items: Sequence, workers: int = 0, *, initializer: Callable | None = None,
         initargs: tuple = (), chunksize: int = 0, desc: str = "", unit: str = "건", quiet: bool = False) -> Iterator[Any]:
    """`fn(item)` for every item, results in input order, behind a progress bar (`quiet`: no bar, for callers that
    print their own progress)."""
    items = items if isinstance(items, Sequence) else list(items)
    n = default_workers(workers)
    if n <= 1 or len(items) < 2:
        if initializer is not None:
            initializer(*initargs)
        gen = (fn(x) for x in items)
        yield from gen if quiet else log.track(gen, total=len(items), desc=desc, unit=unit)
        return
    n = min(n, len(items))
    size = chunksize or max(1, min(64, len(items) // (n * 8) or 1))
    chunks = [items[i:i + size] for i in range(0, len(items), size)]
    ex = ProcessPoolExecutor(n, initializer=_quiet_init, initargs=(initializer, initargs))
    done = False
    try:
        def results() -> Iterator[Any]:
            pending: deque = deque()
            it = iter(chunks)
            for c in it:
                pending.append(ex.submit(_run_chunk, fn, c))
                if len(pending) >= n * AHEAD:
                    break
            while pending:
                part = pending.popleft().result()
                nxt = next(it, None)
                if nxt is not None:
                    pending.append(ex.submit(_run_chunk, fn, nxt))
                yield from part

        yield from results() if quiet else log.track(results(), total=len(items), desc=f"{desc} ({n} proc)", unit=unit)
        done = True
    finally:
        procs = list((getattr(ex, "_processes", None) or {}).values())
        manager = getattr(ex, "_executor_manager_thread", None)
        ex.shutdown(wait=done, cancel_futures=True)
        if not done:
            for p in procs:
                if p.is_alive():
                    p.terminate()
            # The executor's manager thread reaps the workers too. Joining a worker while that thread is between waitpid
            # and storing the exit code reports a dead worker as running, so let the thread finish first.
            if manager is not None:
                manager.join(5)
            for p in procs:
                p.join(5)
