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
    progress.step("laws", done, total)                     # phase() when the name changes, then update(done=…)
    progress.update(dash={...})                            # the dashboard model of lawlean/platform/dashview.py
    progress.control()                                     # what a client asked for (control.json)
    progress.peek(columns=[...], rows=[[...]], counts={...})   # a live excerpt of the current step, at most every ~10 s

`peek` (any process of the job may send it, analyses and other jobs alike) is a small excerpt of the step in progress:
recent rows and counts. It is rate limited here (PEEK_EVERY) and capped in size (PEEK_ROWS, PEEK_CELL), is written to
``peek.json`` (the latest writer wins), is cleared when a new phase starts, and `read` returns it as ``peek``.

    progress.panel(title="…", counts={"accepted": n}, lines=["law L000001 article 3"], columns=[…], rows=[[…]])   # per-stage region
    progress.sample("L000001.A3", input="article text …", output="model answer …", worker="w2")    # Live I/O tab

`panel` is the stage's own declaration of the region the dashboard keeps for it (a title, named counts, a few text lines and
a small table; at most every PANEL_EVERY seconds; `read` returns it as ``panel``). `sample` puts one item that the job read
and wrote into a small ring buffer (SAMPLE_KEEP items, SAMPLE_FIELD bytes per field, SAMPLE_BYTES per file, secrets
removed by `redact`), flushed at most every SAMPLE_EVERY seconds to ``samples-<pid>.json``; `read_samples` merges the
files, newest first. Samples are not part of `read` (they would travel with every job list); the daemon serves them as
GET /v1/jobs/{id}/samples. docs/contracts/view.md §7.

A worker's counts must be what the main process has not counted yet: report idle before handing a result back.
A parent that runs scripts as subprocesses names their phases with ``LAWLEAN_PROGRESS_PHASE`` (a prefix).
Writing never fails a job. 긴 작업의 진행 상황 전달.
"""
from __future__ import annotations

import atexit
import json
import os
import re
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
PANEL = "panel.json"
PANEL_EVERY = 2.0    # seconds between panel writes of one process
PANEL_ROWS, PANEL_COLS, PANEL_COUNTS, PANEL_LINES, PANEL_CELL = 6, 6, 16, 4, 80
SAMPLE_KEEP = 20     # items kept per process
SAMPLE_FIELD = 2048  # bytes of UTF-8 kept per field (input, output, note)
SAMPLE_BYTES = 32768 # size cap of one samples file
SAMPLE_EVERY = 1.0   # seconds between flushes of the ring buffer
SAMPLES = "samples-{}.json"
_panelled = 0.0
_ring: list[dict] = []
_ring_flushed = 0.0
_ring_dirty = False
_ring_exit = False


def _now() -> float:
    return time.time()


def _dir() -> Path | None:
    global _home, _peeked, _panelled, _ring_flushed, _ring_dirty
    d = os.environ.get(ENV)
    with _lock:
        if d != _home:                       # another job in this process (tests, inline runs): start clean
            _home = d
            _main.clear()
            _written.clear()
            _errors.clear()
            _ring.clear()
            _peeked = _panelled = _ring_flushed = 0.0
            _ring_dirty = False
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
    if _ring_dirty:
        _flush_samples(False)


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


def panel(title: str = "", counts: dict | None = None, lines: list | tuple = (), columns: list | tuple = (),
          rows: list | tuple = (), force: bool = False) -> bool:
    """The stage's own region on the dashboard: `title`, `counts` ({name: number}), up to PANEL_LINES text `lines` and a
    table (`columns`, `rows`, the most recent last). Returns True when written; a call within PANEL_EVERY of the last one
    does nothing unless `force`. Everything is cut to the PANEL_* caps."""
    global _panelled
    if _dir() is None:
        return False
    now = _now()
    with _lock:
        if not force and now - _panelled < PANEL_EVERY:
            return False
        _panelled = now
    cut = lambda c: c if isinstance(c, (int, float)) and not isinstance(c, bool) or c is None else redact(str(c))[:PANEL_CELL]   # noqa: E731
    doc = {"title": redact(title)[:PANEL_CELL], "t": now,
           "counts": {redact(str(k))[:PANEL_CELL]: v for k, v in list((counts or {}).items())[:PANEL_COUNTS]
                      if isinstance(v, (int, float)) and not isinstance(v, bool)},
           "lines": [redact(str(x))[:PANEL_CELL * 2] for x in list(lines)[:PANEL_LINES]],
           "columns": [str(c)[:PANEL_CELL] for c in list(columns)[:PANEL_COLS]],
           "rows": [[cut(c) for c in list(r)[:PANEL_COLS]] for r in list(rows)[-PANEL_ROWS:]]}
    _write(PANEL, doc)
    return True


_HEADER = re.compile(r"(?im)\b(authorization|proxy-authorization|x-api-key|cookie|set-cookie)\b(\s*[:=]\s*)[^\n]*")
_SECRET = re.compile(r"(?i)(?<![A-Za-z0-9])((?:[A-Za-z0-9]+[_-])*(?:api[_-]?key|token|secret|passw(?:or)?d)(?:[_-][A-Za-z0-9]+)*|oc)"
                     r"([\"']?\s*[:=]\s*)(\"[^\"]*\"|'[^']*'|[^\s&,;}\"']+)")
_BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}")
_KEYLIKE = re.compile(r"\b(sk|pk|rk|nvapi|hf|ghp|gho|xox[abp])[-_][A-Za-z0-9_-]{16,}")


def redact(text: str) -> str:
    """Secrets and HTTP header values removed from a text that is about to be written to a progress file."""
    text = _HEADER.sub(lambda m: f"{m.group(1)}{m.group(2)}[removed]", text)
    text = _SECRET.sub(lambda m: f"{m.group(1)}{m.group(2)}" + ('"[removed]"' if m.group(3)[:1] == '"' else "[removed]"), text)
    text = _BEARER.sub(lambda m: f"{m.group(1)} [removed]", text)
    return _KEYLIKE.sub("[removed]", text)


def _bytes(text: str, limit: int) -> str:
    """At most `limit` bytes of UTF-8, cut on a character boundary, with a mark when something was cut."""
    raw = text.encode("utf-8")
    if len(raw) <= limit:
        return text
    return raw[:limit - 3].decode("utf-8", "ignore") + "..."


def sample(item: str, input: str = "", output: str = "", worker: str = "", note: str = "", force: bool = False) -> None:
    """Put one item the job read and wrote into the ring buffer of this process (the Live I/O tab). Cheap: nothing is
    written unless the last flush is older than SAMPLE_EVERY (the next progress call flushes it)."""
    global _ring_exit, _ring_dirty
    if _dir() is None:
        return
    entry = {"item": _bytes(redact(str(item)), 200), "worker": _bytes(redact(str(worker)), 60), "t": _now(),
             "input": _bytes(redact(str(input)), SAMPLE_FIELD), "output": _bytes(redact(str(output)), SAMPLE_FIELD),
             "note": _bytes(redact(str(note)), 200)}
    with _lock:
        _ring.append(entry)
        del _ring[:-SAMPLE_KEEP]
        _ring_dirty = True
        if not _ring_exit:
            _ring_exit = True
            atexit.register(lambda: _flush_samples(True))
        _flush_samples(force)


def _flush_samples(force: bool) -> None:
    global _ring_flushed, _ring_dirty
    now = _now()
    with _lock:
        if not _ring_dirty or (not force and now - _ring_flushed < SAMPLE_EVERY):
            return
        keep = list(_ring)
        while len(keep) > 1 and len(json.dumps(keep, ensure_ascii=False).encode("utf-8")) > SAMPLE_BYTES:
            keep = keep[1:]                              # the oldest go first
        _ring_flushed, _ring_dirty = now, False
    _write(SAMPLES.format(os.getpid()), {"pid": os.getpid(), "items": keep})


def read_samples(directory: Path, limit: int = 5) -> dict:
    """{"t": now, "items": [...]} the newest `limit` samples of all processes of a job, newest first."""
    items = []
    for p in sorted(directory.glob("samples-*.json")):
        doc = _load(p)
        items += [i for i in (doc or {}).get("items", []) if isinstance(i, dict)]
    items.reverse()                                   # equal clock readings: the later sample first
    items.sort(key=lambda i: i.get("t", 0), reverse=True)
    return {"t": time.time(), "items": items[:max(1, min(int(limit), SAMPLE_KEEP))]}


def phase(name: str, total: int | None = None, unit: str = "item", done: int = 0) -> None:
    d = _dir()
    if d is None:
        return
    for p in (*d.glob("worker-*.json"), *d.glob("samples-*.json"), d / PEEK, d / PANEL):
        try:
            p.unlink()
        except OSError:
            pass
    global _peeked, _panelled, _ring_dirty
    _peeked = _panelled = 0.0
    _ring.clear()
    _ring_dirty = False
    prefix = os.environ.get(PHASE_ENV)
    _main.clear()
    _main.update(phase=f"{prefix}: {name}" if prefix else name, total=total, unit=unit, done=done, done0=done,
                 ok=0, failed=0, note="", t0=time.time())
    _flush(True)


def step(name: str, done: int, total: int | None = None, unit: str = "item", **counts) -> None:
    """For a script's own progress callback: starts the phase `name` when it is not the current one, then reports `done`."""
    if _dir() is None:
        return
    if not str(_main.get("phase", "")).endswith(name) or not _main:
        phase(name, total, unit)
    update(done=done, total=total, **counts)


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
        _errors["main.json"] = [*_errors.get("main.json", []), (time.time(), redact(text)[:300])][-KEEP:]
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
    out.update({k: main[k] for k in ("groups", "latency", "controls", "dash") if k in main})
    for k in ("done", "ok", "failed"):
        out[k] = (main.get(k) or 0) + sum(w[k] for w in workers if w["item"] and not w.get("counted"))
    errors = sorted(e for d in (main, *workers) for e in d.get("errors", []))
    shown = _load(directory / PEEK)
    if shown:
        out["peek"] = shown
    panel_doc = _load(directory / PANEL)
    if panel_doc:
        out["panel"] = panel_doc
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
