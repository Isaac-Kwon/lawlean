# SPDX-License-Identifier: Apache-2.0
"""The step view and the result view of the TUI: pure functions from a view.json document (docs/contracts/view.md)
to the lines of a screen, drawn with the shared dashboard component (lawlean/platform/dashkit.py).

    step_lines(doc, size)             steps of the stage with status and counts, then its outputs
    result_lines(doc, size, top=0)    labels, then the views (counts, tables, charts as text, precision, notes); `top` is
                                      the index of the first view shown, so the screen scrolls by view

A run without view.json has no such screen: `missing_lines` says so and lists nothing else.
"""
from __future__ import annotations

from lawlean.platform import dashkit as D

KEYS_STEPS = [("esc", "back"), ("tab", "results"), ("t", "job")]   # `t` opens the job of the run (RunView.action_job)
KEYS_RESULT = [("esc", "back"), ("tab", "steps"), ("up down", "scroll")]
STATUS_ROLE = {"done": "ok", "failed": "bad", "skipped": "warn", "pending": "dim"}
LABEL_ROLE = {"review_candidates": "warnb", "practice_unverified": "warnb", "provisional": "warn", "rule_based": "dim",
              "info": "dim"}


def fmt(value, type_: str = "text") -> str:
    """One cell as text, by column type."""
    if value is None or value == "":
        return ""
    try:
        if type_ == "int":
            return f"{int(float(value)):,}"
        if type_ == "number":
            x = float(value)
            return f"{x:,.0f}" if x == int(x) and abs(x) >= 1000 else f"{x:.4g}"
        if type_ == "percent":
            return f"{float(value):.1%}"
        if type_ == "bool":
            return "yes" if str(value).lower() in ("1", "true", "yes") else "no"
    except (TypeError, ValueError):
        pass
    return str(value)


def num_text(v) -> str:
    return f"{v:,}" if isinstance(v, int) else f"{v:,.4g}"


def pick(doc: dict, ko: bool, key: str) -> str:
    return (doc.get(key + "_ko") if ko else "") or doc.get(key) or ""


def labels_line(doc: dict, labels: list[str] | None, ko: bool = False) -> D.Line:
    known = {x["id"]: x for x in doc.get("labels", [])}
    ln = D.Line()
    for lab in labels if labels is not None else list(known):
        x = known.get(lab)
        if x:
            ln.add(f"[{(x.get('text_ko') if ko else '') or x['text']}]", LABEL_ROLE.get(x["kind"], "dim")).add(" ")
    return ln


def missing_lines(size: tuple[int, int], th: D.Theme, run_id: str = "") -> list[str]:
    return D.batch_screen(size, th, D.Line((f"run {run_id}".strip(), "title")),
                          [D.Line("This run has no view.json; the manifest and its files are the whole record.")],
                          keys=[("esc", "back")])


def step_lines(doc: dict, size: tuple[int, int], glyphs: str = "unicode", color: bool = True, ko: bool = False) -> list[str]:
    th = D.Theme(glyphs, color)
    W = size[0] - 4
    head = [D.Line((pick(doc, ko, "title"), "title"), ("  " + doc["stage"], "dim"))]
    if doc.get("summary"):
        head.append(D.Line(doc["summary"]))
    head.append(labels_line(doc, None, ko))
    rows = []
    for s in doc["steps"]:
        counts = "  ".join(f"{k} {num_text(v)}" for k, v in (s.get("counts") or {}).items())
        rows.append({"step": s["id"], "title": pick(s, ko, "title"), "status": (s["status"], STATUS_ROLE[s["status"]]),
                     "counts": counts or s.get("note", ""), "outputs": ", ".join(s.get("outputs") or [])})
    cols = [D.Col("step", "step", "l"), D.Col("title", "what", "l", flex=(10, 40)), D.Col("status", "state", "l"),
            D.Col("counts", "counts", "l", prio=2, flex=(8, 60)), D.Col("outputs", "outputs", "l", prio=1, flex=(6, 40))]
    tables = [D.table_section("steps", cols, rows, th, W)]
    out_rows = [{"id": o["id"], "kind": o["kind"], "rows": f"{o['rows']:,}" if o.get("rows") is not None else "",
                 "path": o["path"], "mid": "intermediate" if o.get("intermediate") else ""} for o in doc["outputs"]]
    if out_rows:
        tables.append(D.table_section("outputs", [D.Col("id", "output", "l"), D.Col("kind", "kind", "l"),
                                                  D.Col("rows", "rows"), D.Col("mid", "", "l", prio=2),
                                                  D.Col("path", "file", "l", flex=(8, 60))], out_rows, th, W))
    return D.batch_screen(size, th, D.Line((f"steps: {doc['stage']}", "title")), head, tables, keys=KEYS_STEPS)


def _table_section(v: dict, doc: dict, th: D.Theme, W: int, ko: bool) -> D.Section:
    cols = [D.Col(c["key"], pick(c, ko, "title"), "l" if c["type"] in ("text", "date", "unit_id", "law_id", "run_id") else "r",
                  prio=i, flex=(6, 50) if c["type"] in ("text", "unit_id", "law_id") else None)
            for i, c in enumerate(v["columns"])]
    cols[0].prio = 0
    types = {c["key"]: c["type"] for c in v["columns"]}
    rows = [{k: fmt(r.get(k), t) for k, t in types.items()} for r in v.get("rows", [])]
    total = v.get("total")
    sec = D.table_section(pick(v, ko, "title"), cols, rows, th, W)
    shown = len(rows)
    sec.rtitle = D.Line((f"{shown:,} of {total:,} rows" if total is not None and total > shown else f"{shown:,} rows", "dim"))
    return sec


def _view_section(v: dict, doc: dict, th: D.Theme, W: int, ko: bool) -> D.Section:
    title = D.Line((pick(v, ko, "title"), "title"), "  ", *[(t, r) for t, r in labels_line(doc, v.get("labels"), ko).segs])
    kind = v["kind"]
    if v.get("held"):                      # held back: say so and why, never the content
        why = (v.get("held_reason_ko") if ko else "") or v.get("held_reason") or ""
        return D.Section(title, [D.Line(("held back" + (f": {why}" if why else ""), "warnb"))])
    if kind == "table":
        sec = _table_section(v, doc, th, W, ko)
        sec.title = title
        return sec
    if kind == "counts":
        lines, group = [], None
        for it in v["items"]:
            if it.get("group") != group:
                group = it.get("group")
                if group:
                    lines.append(D.Line((group, "b")))
            of = f" of {num_text(it['of'])}" if it.get("of") is not None else ""
            lines.append(D.Line(("  " if group else "") + f"{pick(it, ko, 'title') or it['key']}: ").add(num_text(it["value"]) + of, "b"))
        return D.Section(title, lines)
    if kind == "precision":
        n = v["sample_n"]
        pct = lambda x: f"{x / n:.0%}" if n else "-"  # noqa: E731
        lines = [D.Line(f"hand-judged sample of {n:,}: correct {v['correct']:,} ({pct(v['correct'])}), "
                        f"partly {v['partly']:,} ({pct(v['partly'])}), wrong {v['wrong']:,} ({pct(v['wrong'])})")]
        if v.get("judged_by") or v.get("date"):
            lines.append(D.Line((f"judged by {v.get('judged_by', '')} {v.get('date', '')}".strip(), "dim")))
        for g, c in (v.get("by_group") or {}).items():
            lines.append(D.Line(f"  {g}: {c.get('correct', 0)}/{c.get('sample_n', 0)} correct"))
        return D.Section(title, lines)
    if kind == "chart":
        lines = [D.Line((f"{v['chart']} chart (drawn in the GUI)", "dim"))]
        for s in v.get("series", [])[:4]:
            pts = s["points"]
            top = max((abs(p[-1]) for p in pts if isinstance(p[-1], (int, float))), default=0) or 1
            for p in pts[:8]:
                frac = abs(p[-1]) / top if isinstance(p[-1], (int, float)) else 0
                lines.append(D.Line(f"  {str(p[0])[:20]:<20} ").extend(D.bar(frac, 20, th)).add(f" {p[-1]}"))
        if v.get("source"):
            lines.append(D.Line((f"from {v['source']}: x {v.get('x', '')}, y {v.get('y', '')}", "dim")))
        return D.Section(title, lines)
    return D.Section(title, [D.Line(x) for x in (v.get("markdown") or "").splitlines()])


def result_lines(doc: dict, size: tuple[int, int], top: int = 0, glyphs: str = "unicode", color: bool = True,
                 ko: bool = False) -> list[str]:
    th = D.Theme(glyphs, color)
    W = size[0] - 4
    views = doc["views"]
    top = max(0, min(top, max(0, len(views) - 1)))
    head = [D.Line((pick(doc, ko, "title"), "title"), ("  " + doc["stage"], "dim")), labels_line(doc, None, ko)]
    tables = [_view_section(v, doc, th, W, ko) for v in views[top:]]
    rtitle = D.Line((f"view {top + 1}/{len(views)}", "dim")) if views else None
    return D.batch_screen(size, th, D.Line((f"result: {doc['stage']}", "title")), head, tables, rtitle=rtitle, keys=KEYS_RESULT)
