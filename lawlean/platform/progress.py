# SPDX-License-Identifier: Apache-2.0
"""Structured progress of a long job (lawlean.progress/v1), for the daemon and the terminal client.

The daemon gives a job a directory in ``LAWLEAN_PROGRESS``. The job's main process writes ``main.json`` (phase and
counts), each worker process its own ``worker-<name>.json``; `read` merges them. Without the variable every call
does nothing, so scripts report unconditionally.

    progress.phase("recheck", total=n, unit="article")     # once per phase; forgets the workers
    progress.update(done=…, ok=…, failed=…)                # counts of the main process
    progress.worker("w1", "L000001", done=…, total=…)      # item "" = idle; a busy one's counts add to the main ones
    progress.error("L000001.A2: …")
    progress.update(groups=[{name, done, total, ok, failed}], latency=…, controls={paused, workers, gap})
    progress.control()                                     # what a client asked for (control.json)
    progress.peek(columns=[...], rows=[[...]], counts={...})   # a live excerpt of the current step, at most every ~10 s

`peek` (any process of the job may send it, analyses and other jobs alike) is a small excerpt of the step in progress:
recent rows and counts. It is rate limited here (PEEK_EVERY) and capped in size (PEEK_ROWS, PEEK_CELL), is written to
``peek.json`` (the latest writer wins), is cleared when a new phase starts, and `read` returns it as ``peek``.

A worker's counts must be what the main process has not counted yet: report idle before handing a result back.
A parent that runs scripts as subprocesses names their phases with ``LAWLEAN_PROGRESS_PHASE`` (a prefix).
Writing never fails a job. 긴 작업의 진행 상황 전달.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

ENV, PHASE_ENV = "LAWLEAN_PROGRESS", "LAWLEAN_PROGRESS_PHASE"
EVERY = 1.0          # seconds between unforced writes
KEEP = 10            # errors kept
_main: dict = {}
_written: dict[str, tuple[float, str]] = {}       # file name -> (time, item)
_errors: dict[str, list] = {}                     # file name -> [(time, text)]
_lock = threading.RLock()                         # threads of one process share the files above
CONTROL = "control.json"
PEEK = "peek.json"
PEEK_EVERY = 10.0    # seconds between peeks of one process
PEEK_ROWS = 20       # rows kept
PEEK_CELL = 120      # characters kept per cell
PEEK_COLS = 20       # columns and count entries kept
PEEK_NAME = 40       # characters kept per column name and count name
PEEK_BYTES = 16384   # size cap of the whole payload, in UTF-8 bytes (Korean text takes 3 per character)
_peeked = 0.0
_home: str | None = None


def _now() -> float:
    return time.time()


def _dir() -> Path | None:
    global _home, _peeked
    d = os.environ.get(ENV)
    with _lock:
        if d != _home:                       # another job in this process (tests, inline runs): start clean
            _home = d
            _main.clear()
            _written.clear()
            _errors.clear()
            _peeked = 0.0
    return Path(d) if d else None


def _write(name: str, doc: dict) -> None:
    d = _dir()
    if d is None:
        return
    try:
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / f"{name}.tmp"
        tmp.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        for _ in range(5):                        # Windows refuses while the reader holds the target
            try:
                os.replace(tmp, d / name)
                return
            except PermissionError:
                time.sleep(0.02)
    except OSError:
        pass


def control() -> dict:
    """What a client asked of the job: any of paused (bool), workers (int), gap (seconds)."""
    d = _dir()
    return (_load(d / CONTROL) or {}) if d else {}


def set_control(directory: Path, changes: dict) -> dict:
    """Merge `changes` into the job's control file. The daemon calls this."""
    directory.mkdir(parents=True, exist_ok=True)
    doc = {**(_load(directory / CONTROL) or {}), **changes}
    tmp = directory / f"{CONTROL}.tmp"
    tmp.write_text(json.dumps(doc), encoding="utf-8")
    for i in range(20):
        try:
            os.replace(tmp, directory / CONTROL)
            break
        except PermissionError:
            if i == 19:
                raise
            time.sleep(0.05)
    return doc


def _flush(force: bool) -> None:
    now = time.time()
    if not force and now - _written.get("main.json", (0, ""))[0] < EVERY:
        return
    _written["main.json"] = (now, "")
    _write("main.json", {**_main, "errors": _errors.get("main.json", [])})


def peek_due() -> bool:
    """True when `peek` would write now: a job reads progress and the last peek is older than PEEK_EVERY.
    Check it before building rows that cost something."""
    return _dir() is not None and _now() - _peeked >= PEEK_EVERY


def peek(columns: list | tuple = (), rows: list | tuple = (), counts: dict | None = None, title: str = "",
         note: str = "", force: bool = False) -> bool:
    """Send a live excerpt of the current step: `columns` (names), `rows` (lists of cells, the most recent last) and
    `counts` ({name: number}). Returns True when it was written; a call within PEEK_EVERY of the last one does nothing
    unless `force`. Cells are cut to PEEK_CELL characters, rows to the last PEEK_ROWS, columns and counts to PEEK_COLS entries; the
    payload is at most PEEK_BYTES bytes of UTF-8 (the oldest rows go first)."""
    global _peeked
    if _dir() is None:
        return False
    now = _now()
    with _lock:
        if not force and now - _peeked < PEEK_EVERY:
            return False
        _peeked = now
    cut = lambda c: c if isinstance(c, (int, float, bool)) or c is None else str(c)[:PEEK_CELL]   # noqa: E731
    doc = {"title": title[:PEEK_CELL], "note": note[:PEEK_CELL * 2], "t": now, "step": _main.get("phase", ""),
           "columns": [str(c)[:PEEK_NAME] for c in list(columns)[:PEEK_COLS]],
           "rows": [[cut(c) for c in list(r)[:PEEK_COLS]] for r in list(rows)[-PEEK_ROWS:]],
           "counts": dict(list({str(k)[:PEEK_NAME]: v for k, v in (counts or {}).items()
                                if isinstance(v, (int, float)) and not isinstance(v, bool)}.items())[:PEEK_COLS])}
    while len(json.dumps(doc, ensure_ascii=False).encode("utf-8")) > PEEK_BYTES and doc["rows"]:
        doc["rows"] = doc["rows"][1:]
    _write(PEEK, doc)
    return True


def phase(name: str, total: int | None = None, unit: str = "item", done: int = 0) -> None:
    d = _dir()
    if d is None:
        return
    for p in (*d.glob("worker-*.json"), d / PEEK):
        try:
            p.unlink()
        except OSError:
            pass
    global _peeked
    _peeked = 0.0
    prefix = os.environ.get(PHASE_ENV)
    _main.clear()
    _main.update(phase=f"{prefix}: {name}" if prefix else name, total=total, unit=unit, done=done, done0=done,
                 ok=0, failed=0, note="", t0=time.time())
    _flush(True)


def update(done: int | None = None, total: int | None = None, ok: int | None = None, failed: int | None = None,
           note: str | None = None, force: bool = False, **extra) -> None:
    if _dir() is None or not _main:
        return
    with _lock:
        _main.update({k: v for k, v in (("done", done), ("total", total), ("ok", ok), ("failed", failed),
                                        ("note", note), *extra.items()) if v is not None})
        _flush(force)


def error(text: str) -> None:
    if _dir() is None:
        return
    with _lock:
        _errors["main.json"] = [*_errors.get("main.json", []), (time.time(), text[:300])][-KEEP:]
        if _main:
            _flush(True)


def worker(name: str, item: str = "", done: int = 0, total: int | None = None, ok: int = 0, failed: int = 0,
           errors: list | tuple = (), force: bool = False, counted: bool = False, state: str = "",
           latency: float | None = None) -> None:
    """State of one worker. `errors` are the new ones since the last call. counted=True: the main counts already
    hold this worker's, so do not add them."""
    if _dir() is None:
        return
    file = f"worker-{name}.json"
    now = time.time()
    if errors:
        _errors[file] = [*_errors.get(file, []), *((now, e[:300]) for e in errors)][-KEEP:]
    last, last_item = _written.get(file, (0, None))
    if not force and (item, state) == last_item and now - last < EVERY:
        return
    _written[file] = (now, (item, state))
    _write(file, {"name": name, "item": item, "done": done, "total": total, "ok": ok, "failed": failed, "t": now,
                  "errors": _errors.get(file, []), "counted": counted, "state": state, "latency": latency})


def _load(path: Path) -> dict | None:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def read(directory: Path) -> dict | None:
    """The merged progress of a job, or None when it has reported nothing."""
    main = _load(directory / "main.json")
    if main is None:
        return None
    workers = [w for w in map(_load, sorted(directory.glob("worker-*.json"))) if w]
    out = {k: main.get(k) for k in ("phase", "unit", "total", "note")}
    out.update({k: main[k] for k in ("groups", "latency", "controls") if k in main})
    for k in ("done", "ok", "failed"):
        out[k] = (main.get(k) or 0) + sum(w[k] for w in workers if w["item"] and not w.get("counted"))
    errors = sorted(e for d in (main, *workers) for e in d.get("errors", []))
    shown = _load(directory / PEEK)
    if shown:
        out["peek"] = shown
    out["errors"] = [text for _, text in errors[-KEEP:]]
    out["workers"] = [{k: w[k] for k in ("name", "item", "done", "total", "ok", "failed", "state", "latency")
                       if k in w} for w in workers]
    try:
        written = (directory / "main.json").stat().st_mtime
    except OSError:
        written = time.time()
    elapsed = max(max([w["t"] for w in workers] + [written]) - main["t0"], 1e-3)
    rate = (out["done"] - main.get("done0", 0)) / elapsed          # per second, this phase only
    out["rate"] = round(rate * 60, 1)
    out["eta_sec"] = max(0, int((out["total"] - out["done"]) / rate)) if rate > 0 and out["total"] else None
    return out
