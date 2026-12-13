# SPDX-License-Identifier: Apache-2.0
"""The plan view of the TUI: the steps of a goal plan with waiting / running / done per step.

A plan before it is submitted (the output of ``lawlean.cli.flowplan.build``) and a plan the daemon runs
(``GET /v1/plans/{id}``) both go through ``step_rows`` and ``plan_lines``: pure functions, drawn with the shared dashboard
component like the job view (``jobscreen``). Enter on a step opens that job's own screen (progress, peek, log).
"""
from __future__ import annotations

from lawlean.platform import dashkit

ROLE = {"succeeded": "ok", "failed": "bad", "cancelled": "bad", "interrupted": "warn", "running": "warnb", "queued": "",
        "waiting": "dim", "waiting_external": "warn", "preview": "dim"}
KEYS_PREVIEW = [("esc", "back"), ("up down", "select"), ("s", "submit the plan")]
KEYS_LIVE = [("esc", "back"), ("up down", "select"), ("enter", "job"), ("c", "cancel the plan")]


def preview_rows(plan: dict) -> list[dict]:
    """Rows for a plan that has not been submitted: the step, its command and what it waits for."""
    return [{"id": s["id"], "command": s["command"], "stage": s["request"]["stage"], "status": "preview", "job": None,
             "after": list(s["depends_on"]), "llm": s["resource_class"] == "llm", "progress": "", "note": ""}
            for s in plan["steps"]]


def live_rows(view: dict) -> list[dict]:
    """Rows from the daemon's plan view (``{"plan_id", "steps": [{"id", "job"}]}``)."""
    rows = []
    for s in view["steps"]:
        j = s["job"]
        p = j.get("progress") or {}
        note = j.get("error") or ""
        if j["status"] == "waiting" and j.get("waiting_for"):
            note = "waits for " + ", ".join(j["waiting_for"])
        rows.append({"id": s["id"], "command": j["stage"], "stage": j["stage"], "status": j["status"], "job": j["job_id"],
                     "after": list(j.get("depends_on") or []), "llm": j.get("resource_class") == "llm",
                     "progress": f"{p['done']}/{p['total']}" if p.get("total") else "", "note": note})
    return rows


def counts(rows: list[dict]) -> str:
    n = {}
    for r in rows:
        n[r["status"]] = n.get(r["status"], 0) + 1
    return ", ".join(f"{v} {k}" for k, v in n.items())


def plan_lines(title: str, rows: list[dict], size: tuple[int, int], selected: int = 0, glyphs: str = "unicode",
               color: bool = True, extra: list[str] | None = None, plan_id: str | None = None) -> list[str]:
    th = dashkit.Theme(glyphs, color)
    D = dashkit
    live = plan_id is not None
    head = [D.Line(f"plan {plan_id}" if live else "not submitted yet"), D.Line(counts(rows))]
    head += [D.Line((x, "warn")) for x in extra or []]
    done = sum(r["status"] == "succeeded" for r in rows)
    if live and rows:
        head.append(D.progress_line(done, len(rows), max(20, size[0] - 4), th, f"{done}/{len(rows)} steps"))
    cols = [D.Col("mark", "", "l"), D.Col("id", "step", "l"), D.Col("command", "command", "l", flex=(10, 36)),
            D.Col("status", "status", "l"), D.Col("progress", "done", "r", prio=3),
            D.Col("after", "after", "l", prio=2), D.Col("note", "note", "l", prio=1, flex=(8, 60))]
    data, roles = [], []
    for i, r in enumerate(rows):
        data.append({"mark": ">" if i == selected else " ", "id": r["id"], "command": r["command"] + (" *" if r["llm"] else ""),
                     "status": r["status"], "progress": r["progress"], "after": ",".join(r["after"]), "note": r["note"]})
        roles.append(ROLE.get(r["status"], ""))
    tables = [D.table_section("steps (* calls a model)", cols, data, th, size[0] - 4, roles)]
    return D.batch_screen(size, th, D.Line((title, "title")), head, tables, [], keys=KEYS_LIVE if live else KEYS_PREVIEW)
