# SPDX-License-Identifier: Apache-2.0
"""Ordered process-pool map of the interp exporter on top of lawlean.platform.parallel.

Every phase that is parallel (scan, split planning, blob writing, index building, post-scan) runs the same module-level
task function over a list of tasks cut in a deterministic order; results come back in task order, so the parent merges
them exactly as the serial loop did and the written tree is byte-identical for any worker count. workers=1 runs the
tasks in this process (the reference path). A failing task raises WorkerError naming the run (and file), and the pool
is torn down (the helper terminates the workers on any error and on Ctrl-C).

[한국어] 내보내기의 순서 보존 프로세스 풀. 작업자 수와 관계없이 결과 순서가 같아 산출물이 바이트 단위로 같다.
"""
from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any, Callable, Iterator, Sequence

from lawlean.platform import parallel


class WorkerError(RuntimeError):
    """A task of the exporter failed; the message names the run and file."""


def fail(what: str, exc: BaseException) -> WorkerError:
    return WorkerError(f"{what}: {type(exc).__name__}: {exc}")


def omap(fn: Callable[[Any], Any], tasks: Sequence, workers: int = 1, *, initializer: Callable | None = None,
         initargs: tuple = (), chunksize: int = 1) -> Iterator[Any]:
    """Results of `fn(task)` in task order. workers: 1 = in this process, 0 = the helper's default."""
    return parallel.pmap(fn, tasks, workers, initializer=initializer, initargs=initargs, chunksize=chunksize, quiet=True)


def publish(tmp: Path, dst: Path) -> None:
    """Move a finished temp file onto its content-addressed name. If the blob is already there (another task wrote the
    same bytes) the temp file is dropped, so concurrent writers never fight over the target."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        os.unlink(tmp)
        return
    try:
        os.replace(tmp, dst)
    except PermissionError:          # Windows: the target was just created and is held by another writer
        if not dst.exists():
            raise
        os.unlink(tmp)


def atomic_copy(src: Path, dst: Path, block: int = 1 << 20, tmpdir: Path | None = None) -> None:
    """Copy `src` to `dst` through a temp file and an atomic rename: concurrent writers of the same content-addressed
    blob never expose a partial file (the last rename wins; the bytes are the same). The temp file is created with
    open(..., "xb"), so it gets the default mode (umask applied) like the final blob of the serial path. `tmpdir` (same
    volume as `dst`) keeps temp files out of the blob directories: a caller that removes it after an aborted pool leaves
    no stray `.tmp` behind."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tdir = tmpdir if tmpdir is not None else dst.parent
    tdir.mkdir(parents=True, exist_ok=True)
    tmp = tdir / f".{dst.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
    try:
        with open(tmp, "xb") as out, src.open("rb") as fin:
            for blk in iter(lambda: fin.read(block), b""):
                out.write(blk)
        publish(tmp, dst)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def cuts(size: int, chunk: int) -> list[tuple[int, int]]:
    """Byte ranges [start, end) covering `size` bytes in pieces of `chunk` (one empty-file range for size 0)."""
    return [(s, min(s + chunk, size)) for s in range(0, size, chunk)] or [(0, 0)]


def range_lines(path: Path, start: int, end: int) -> Iterator[bytes]:
    """The lines of a binary file that start in [start, end). A range begins at the first line start at or after
    `start` (the line crossing `start` belongs to the previous range), so ranges cut at the same offsets cover every
    line exactly once."""
    with open(path, "rb") as fh:
        pos = start
        if start:
            fh.seek(start - 1)
            pos = start - 1 + len(fh.readline())
        for raw in fh:
            if pos >= end:
                break
            pos += len(raw)
            yield raw


def batches(sized: Sequence[tuple[Any, int]], max_bytes: int, max_items: int) -> list[list[Any]]:
    """Group (item, size) pairs in order into batches of at most `max_items` items and about `max_bytes` bytes (an
    item of at least `max_bytes` is a batch of its own), the unit of work of a pool task."""
    out: list[list[Any]] = []
    cur: list[Any] = []
    nbytes = 0
    for item, size in sized:
        if cur and (nbytes + size > max_bytes or len(cur) >= max_items):
            out.append(cur)
            cur, nbytes = [], 0
        cur.append(item)
        nbytes += size
    if cur:
        out.append(cur)
    return out
