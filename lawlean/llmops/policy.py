"""Request concurrency policy.

  - Anthropic Message Batch upload: one upload worker (request building and result validation still use N).
  - Non-batch requests: N workers, as configured.
  - Benchmarks against Anthropic: one worker.
"""
from __future__ import annotations

import sys
from typing import Callable


def _warn(msg: str) -> None:
    print(f"[policy] warning: {msg}", file=sys.stderr)


def batch_upload_workers(backend: str, batch: bool, requested: int | None, default: int = 1,
                         warn: Callable[[str], None] = _warn) -> int:
    """Upload threads. Anthropic batches always get 1; anything else keeps the requested number."""
    if backend == "anthropic" and batch:
        if requested and requested > 1:
            warn(f"Anthropic batch upload uses 1 worker (asked for {requested})")
        return 1
    return requested or default


def bench_workers(backend: str, workers: list[int], warn: Callable[[str], None] = _warn) -> list[int]:
    """Worker settings a benchmark may run. Anthropic: only 1."""
    if backend != "anthropic":
        return workers
    if any(w > 1 for w in workers):
        warn(f"Anthropic benchmarks use 1 worker (asked for {workers})")
    return [1]
