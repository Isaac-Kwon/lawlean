# SPDX-License-Identifier: Apache-2.0
"""The job view of the TUI, drawn with the shared dashboard component (lawlean/platform/dashkit.py).

``job_lines`` is a pure function: a job record of the daemon plus the log tail in, the lines of the screen out
(status, progress bar, groups, workers, recent errors, log). The scripts' own dashboards draw with the same
module, so a job looks the same in the TUI as the script does when it runs alone.
"""
from __future__ import annotations

import datetime as dt

from lawlean.platform import dashkit

KEYS = [("esc", "back"), ("c", "cancel"), ("p", "stop"), ("r", "resume"), ("space", "hold"), ("+ -", "workers"),
        ("[ ]", "gap")]


def progress_lines(job: dict) -> list[str]:
    """Phase, counts, rate and ETA of a job that reports them (progress.py)."""
    p = job.get("progress") or {}
    if "phase" not in p:
        return []
    count = f"{p['done']:,}/{p['total']:,} ({p['done'] / p['total']:.1%})" if p.get("total") else f"{p['done']:,}"
    checked = f"  accepted {p['ok']:,}  rejected {p['failed']:,}" if p.get("ok") or p.get("failed") else ""
    eta = f"  ETA {dt.timedelta(seconds=p['eta_sec'])}" if p.get("eta_sec") is not None else ""
    rate = f"  {p['rate']:,}/min{eta}" if job.get("status") == "running" else ""
    lines = [f"{p['phase']}: {count} {p.get('unit') or ''}{checked}{rate}"]
    c = p.get("controls")
    if c:
        held = "HELD (space continues)  " if c["paused"] else ""
        latency = f"  latency {p['latency']:.2f} s" if p.get("latency") else ""
        lines.append(f"{held}workers {c['workers']}  gap {c['gap']:g} s{latency}")
    if p.get("note"):
        lines.append(p["note"])
    return lines


def job_lines(job: dict, log: list[str], size: tuple[int, int], glyphs: str = "unicode", color: bool = True) -> list[str]:
    th = dashkit.Theme(glyphs, color)
    D = dashkit
    p = job.get("progress") or {}
    title = D.Line((f"{job['stage']}", "title"), (f"  {job['status']}", "dim"))
    head = [D.Line(f"job {job['job_id']}  run {job['run_id']}")]
    if p.get("total"):
        head.append(D.progress_line(p.get("done") or 0, p["total"], max(20, size[0] - 4), th))
    head += [D.Line(x) for x in progress_lines(job)]
    if job.get("error"):
        head.append(D.Line((f"error: {job['error']}", "fail")))
    tables = []
    groups = p.get("groups") or []
    if groups:
        cols = [D.Col("name", "target", "l", flex=(8, 40)), D.Col("done", "done"), D.Col("ok", "ok", prio=2),
                D.Col("failed", "failed", prio=1)]
        rows = [{"name": g["name"], "done": f"{g['done']:,}/{g['total']:,}", "ok": g["ok"], "failed": g["failed"]}
                for g in groups]
        tables.append(D.table_section("targets", cols, rows, th, size[0] - 4))
    workers = p.get("workers") or []
    if workers:
        cols = [D.Col("name", "worker", "l"), D.Col("item", "working on", "l", flex=(10, 40)),
                D.Col("state", "state", "l", prio=3), D.Col("done", "done"), D.Col("ok", "ok", prio=2),
                D.Col("failed", "failed", prio=1), D.Col("latency", "latency", prio=4)]
        rows = []
        for w in workers:
            busy = bool(w["item"]) or w.get("latency") is not None
            rows.append({"name": w["name"], "item": w["item"] or "idle", "state": w.get("state", ""),
                         "done": ("" if not busy else f"{w['done']}/{w['total']}" if w.get("total") else w["done"]),
                         "ok": w["ok"] if busy else "", "failed": w["failed"] if busy else "",
                         "latency": f"{w['latency']:.2f} s" if w.get("latency") is not None else ""})
        tables.append(D.table_section("workers", cols, rows, th, size[0] - 4))
    errors = p.get("errors") or []
    if errors:
        tables.append(D.Section(D.Line(("recent errors", "title")), [D.Line(e) for e in errors[-6:]]))
    return D.batch_screen(size, th, title, head, tables, log, keys=KEYS)
