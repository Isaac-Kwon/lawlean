# SPDX-License-Identifier: Apache-2.0
"""Writes that never change a file in place.

A stage's work directory shows its inputs as hard links to files of other runs. Opening such a name with mode "w"
truncates the one shared inode and so rewrites the input of every run that links it. Every writer that may be handed a
path of an input view goes through this module: the data is written to a temporary file in the same directory and
then moved over the name (os.replace), which swaps the directory entry and leaves the old inode, and its other
links, as they were. The bytes written are the same as with a plain open(path, "w").
"""
from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path
from typing import Iterable, Iterator


@contextlib.contextmanager
def open_text(path: Path | str, newline: str = "\n") -> Iterator:
    """Text file (UTF-8) that appears under `path` only when the block ends without an error."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    try:
        with tmp.open("w", encoding="utf-8", newline=newline) as fh:
            yield fh
        _replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _replace(tmp: Path, path: Path) -> None:
    import time
    for i in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:                  # Windows: the target is open in another process for a moment
            if i == 4:
                raise
            time.sleep(0.1)


def write_text(path: Path | str, text: str, newline: str = "\n") -> Path:
    path = Path(path)
    with open_text(path, newline) as fh:
        fh.write(text)
    return path


def write_bytes(path: Path | str, data: bytes) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_bytes(data)
        _replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return path


def write_jsonl(path: Path | str, rows: Iterable, separators: tuple[str, str] | None = None) -> int:
    """One JSON object per line; returns the number of rows."""
    n = 0
    kw = {"separators": separators} if separators else {}
    with open_text(path) as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, **kw) + "\n")
            n += 1
    return n
