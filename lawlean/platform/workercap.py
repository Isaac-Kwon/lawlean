# SPDX-License-Identifier: Apache-2.0
"""The most workers a running job may be given (the `workers_max` of its controls), computed per job: the largest of
DEFAULT (16), the capacity of the backend pool for a model job (sum of max_concurrency) and the worker count the job
has now. LAWLEAN_WORKERS_MAX overrides it. The daemon reports it; the clients read it from there.
작업자 수 상한: 작업마다 계산한다 (기본 16, 모델 작업은 풀 용량, 현재 작업자 수 중 가장 큰 값). 환경 변수로 덮어쓴다.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ENV = "LAWLEAN_WORKERS_MAX"
DEFAULT = 16


def pool_capacity(path: str | None = None) -> int:
    """Sum of max_concurrency of the enabled endpoints of a LAWLEAN_BACKENDS file; 0 without one."""
    path = path or os.environ.get("LAWLEAN_BACKENDS")
    if not path:
        return 0
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        defaults = doc.get("defaults") or {}
        return sum(int({**defaults, **e}.get("max_concurrency") or 4) for e in doc.get("endpoints") or []
                   if e.get("enabled", True))
    except (OSError, ValueError, TypeError, AttributeError):
        return 0


def cap(current: int = 0, llm: bool = False, capacity: int | None = None) -> int:
    """The cap of a job now running `current` workers. `capacity` is the pool capacity (None: read it)."""
    raw = os.environ.get(ENV, "").strip()
    if raw.isdigit() and int(raw) >= 1:
        return int(raw)
    pool = (pool_capacity() if capacity is None else capacity) if llm else 0
    return max(DEFAULT, pool, int(current or 0))
