# SPDX-License-Identifier: Apache-2.0
"""The dashboard of collect_lawgo_all.py, drawn with lawlean/platform/dashkit.py.

render(snap, cols, rows, ui) turns a snapshot (a plain dict, made by collect_lawgo_all.snapshot) into exactly `rows`
lines of `cols - 1` columns. Top to bottom: the overall bar, counts, speed with a sparkline; stages; network and
disk; workers; the target table (scrolls); failures by cause; events; settings; keys. Sections fold into one-line
summaries on small terminals and sit side by side on wide ones.
"""
from __future__ import annotations

import time

from lawlean.platform.dashkit import (Col, Dashboard, Frame, Line, Section, Theme, age, allocate, bar, clock, cut_left,
                                      dur, dw, head_line, help_section, keys_line, knum, layout_cols, num, pad,
                                      pct_of, per_s, rpad, size, sparkline, table_line, window)

PAIR_NET_DISK = 110          # columns from which network and disk sit side by side
PAIR_STAGE_WORK = 180        # ... and stages and workers

HINTS = {
    "timeout": "server slow: raise the gap (]) or lower the workers (-)",
    "connection": "network trouble: connection, proxy or firewall",
    "http-429": "throttled by the server: raise the gap (])",
    "http-5xx": "server error: usually passes; retried",
    "http-4xx": "request rejected (HTTP 4xx)",
    "bad-json": "answer cut off: retried",
    "not-json": "an error page instead of data: server trouble, key or registered IP",
    "bad-body": "body is not UTF-8: server trouble or a proxy page",
    "refused": "service refused: not approved for this key, or a wrong parameter",
    "refused-key": "key or registered IP rejected: check LAWGO_OC and the IP registered for it",
    "quota": "the API reports a request limit: the run stops; continue later",
    "no-match": "the API says there is nothing for this id: kept as an answer (ledger: no_match)",
    "empty": "empty answer; not cached",
    "not-a-file": "the download answered with a page: link gone or blocked",
    "error": "unexpected error",
}

HELP = [
    ("keys", ""),
    ("  p  space", "pause or resume (requests already sent finish)"),
    ("  +  -", "one worker more or less (1 to {max_workers})"),
    ("  ]  [", "longer or shorter pause of each worker between requests: {gaps} s"),
    ("  Up Down PgUp PgDn Home End", "select a row of the target table (it scrolls)"),
    ("  s s", "skip the selected target for this run (press twice; its items come back next run); again: undo"),
    ("  t", "table order: current first, or catalog order"),
    ("  l", "more room for the event log"),
    ("  ?  h  Esc", "this help on or off"),
    ("  q  Ctrl+C", "quit after the requests in flight (twice: at once); run the same command to continue"),
    ("worker states", ""),
    ("  request", "waiting for the answer; 'for' = since sent ('!' after 30 s)"),
    ("  gap", "pause between two requests of one worker"),
    ("  backoff", "waiting before a retry (timeout, connection, HTTP 429/5xx, cut-off JSON)"),
    ("  cooldown", "every worker waits after failures in a row"),
    ("  paused idle parked", "you paused / the queue is empty / above the worker count"),
    ("target status", ""),
    ("  now queued", "a worker is on it / prepared, its turn comes"),
    ("  waiting", "its stage is not prepared yet: the total is the catalog's estimate (~)"),
    ("  done dropped skipped", "nothing left / stopped after failures in a row / skipped by you (this run)"),
    ("  no ids", "prepared, but its source list gave nothing to ask"),
    ("numbers", ""),
    ("  done", "cached + saved + failed + dropped + skipped; cached = on disk before, not asked again"),
    ("  ~", "an estimate from the catalog, not a measurement"),
    ("  ETA", "speed of the last 10 minutes (the average when none); stages run in order"),
    ("  size", "bytes saved this run; avg per saved file; projected = disk now + what is left x average size"),
]

STATUS_ORDER = ("now", "queued", "done", "waiting", "dropped", "skipped", "no ids")


def default_ui() -> dict:
    return {"sel": 0, "top": 0, "order": "current", "log": False, "help": False, "confirm": "", "toast": "",
            "toast_at": 0.0, "glyphs": "unicode", "color": True, "sel_name": ""}


def render(snap: dict, cols: int, rows: int, ui: dict | None = None) -> list[str]:
    ui = ui if ui is not None else default_ui()
    th = Theme(ui.get("glyphs", "unicode"), ui.get("color", True))
    return Screen(snap, max(30, cols - 1), max(8, rows), ui, th).build()[:max(1, rows)]


class Screen:
    def __init__(self, snap: dict, W: int, H: int, ui: dict, th: Theme):
        self.s, self.W, self.H, self.ui, self.th, self.g = snap, W, H, ui, th, th.g
        self.IW = W - 4

    # ── header and overview
    def header(self) -> tuple[Line, Line]:
        s, now = self.s, self.s["now"]
        t = Line(("lawgo collector ", "title"), (f" {s['state']} ", s["state"]))
        if s["reason"] and s["state"] in ("STOPPING", "STOPPED", "FINISHED"):
            t.add(" " + s["reason"], "okb" if s["state"] == "FINISHED" else "badb")
        t.add(f"  {time.strftime('%H:%M:%S', time.localtime(now))}", "b").add(f"  up {dur(s['up'])}")
        if self.W >= 100:
            t.add(f"  since {clock(s['started'], now)}", "dim")
        if s["paused_total"] >= 1:
            t.add(f"  paused {dur(s['paused_total'])}", "dim")
        r = Line((f"stage {s['stage']}", "b"), (f" ({s['stage_pos']}/{s['n_stages']})", "dim"))
        if self.W >= 100:
            r.add(f"  · {s['n_targets']} targets · LAWGO_OC set, hidden", "dim")
        return t, r

    def overall(self, k: int) -> list[Line]:
        s, IW, now = self.s, self.IW, self.s["now"]
        o = s["all"]
        wide = IW >= 100
        frac = o["done"] / o["total"] if o["total"] else 0.0
        eta = s["eta"]
        n = num if wide else knum
        tail = [(f" {frac * 100:5.1f}%", "b"), (f"  {n(o['done'])}/{'~' if o['guess'] else ''}{n(o['total'])}", "")]
        if eta is not None and not o["left"]:
            tail += [("  nothing left", "okb")]
        elif eta is not None:
            tail += [("  ETA ", "dim"), (dur(eta), "warnb"), (f" ({clock(now + eta, now)})", "dim")]
        else:
            tail += [("  ETA -", "dim")]
        if IW - 4 - sum(dw(t) for t, _ in tail) < 10:
            tail = tail[:1] + ([("  ETA ", "dim"), (dur(eta), "warnb")] if eta is not None else [])
        bw = max(4, IW - 4 - sum(dw(t) for t, _ in tail))
        lines = [Line(("all ", "b")).extend(bar(frac, bw, self.th, "bar_bad" if o["failed"] else "bar")).extend(tail)]
        c = Line()
        for label, v, role in (("saved", o["saved"], "ok"), ("cached", o["cached"], ""),
                               ("failed", o["failed"], "badb" if o["failed"] else "dim"),
                               ("dropped", o["dropped"], "badb" if o["dropped"] else "dim"),
                               ("skipped", o["skipped"], "warnb" if o["skipped"] else "dim")):
            if label in ("dropped", "skipped") and not v and not wide:
                continue
            c.add(f"{label} ", "dim").add(n(v), role).add("  ")
        c.add("left ", "dim").add(n(o["left"]), "b")
        if o["later"]:
            c.add(f" (~{n(o['later'])} not prepared)", "dim")
        if IW >= 130:
            c.add(f"  queue {num(s['queue'])}, in flight {s['in_flight']}", "dim")
        lines.append(c)
        r = s["rates"]
        sp = Line(("speed now ", "dim"), (per_s(r["10s"]), "accb"))
        if IW >= 70:
            sp.add("  1m ", "dim").add(per_s(r["1m"]))
        if IW >= 90:
            sp.add("  10m ", "dim").add(per_s(r["10m"]))
        sp.add("  avg ", "dim").add(per_s(r["avg"]))
        cells = s["cells"]
        room = IW - sp.width() - 2 - (24 if wide else 0)
        if room >= 8:
            shown = cells[-room:]
            sp.add("  ").extend(sparkline(shown, self.th))
            if wide:
                sp.add(f" 10 s/cell, peak {per_s(max([x[0] for x in shown] + [0]) / 10)}", "dim")
        lines.append(sp)
        if k >= 4:
            ln = Line(("this run ", "dim"), ("requests ", "dim"), (num(s["asked"]), ""), ("  answers ", "dim"),
                      (num(s["ok"]), "ok"), ("  retried ", "dim"), (num(s["retried"]), "warn" if s["retried"] else ""),
                      ("  data ", "dim"), (size(s["bytes_run"]), ""))
            if s["last_ok_age"] is not None:
                ln.add("  last answer ", "dim").add(f"{age(s['last_ok_age'])} ago")
            if IW >= 120:
                ln.add(f"  run {s['run_name']}", "dim")
            lines.append(ln)
        if k >= 5:
            hours = s["hours"]
            ln = Line(("per hour ", "dim"))
            room = IW - 9 - 40
            if room >= 6 and len(hours) > 1:
                ln.extend(sparkline([(h, 0) for h in hours[-room:]], self.th))
                ln.add(f"  last {min(len(hours), room)} h, peak {num(max(hours[-room:]))}/h, this hour "
                       f"{num(hours[-1])}", "dim")
            else:
                ln.add("shown after the first hour", "dim")
            lines.append(ln)
        return lines[:k]

    # ── stages
    def stage_rows(self, wide: bool) -> list[dict]:
        now = self.s["now"]
        out = []
        for st in self.s["stages"]:
            frac = st["done"] / st["total"] if st["total"] else 1.0
            word = st["status"]
            eta = st["eta"]
            out.append({
                "sel": (self.g["sel"] if word == "now" else "", "accb"),
                "n": (str(st["n"]), "b" if word == "now" else ""),
                "status": (word, {"done": "ok", "now": "accb", "later": "dim"}.get(word, "")),
                "desc": (st["desc"] if wide else st["short"], "dim" if word == "later" else ""),
                "_frac": frac, "_barrole": "bar_done" if word == "done" else "bar",
                "pct": f"{frac * 100:.0f}%",
                "done": f"{knum(st['done'])}/{'~' if st['guess'] else ''}{knum(st['total'])}",
                "eta": ("-" if word == "done" or eta is None else "in " + dur(eta), "warn" if word == "now" else ""),
                "at": (clock(now + eta, now) if eta is not None and word != "done" else "", "dim"),
                "targets": (f"{st['targets']} target{'s' if st['targets'] != 1 else ''}", "dim"),
            })
        return out

    def stages(self, n: int, width: int) -> Section:
        cols = [Col("sel", "", "l"), Col("n", "st"), Col("status", "", "l"),
                Col("desc", "what it gets", "l", 0, (12, 100)), Col("bar", "progress", "l", 3, (6, 16)),
                Col("pct", "%"), Col("done", "done/total", "r", 1), Col("eta", "ETA", "r", 2), Col("at", "at", "r", 4),
                Col("targets", "", "r", 5)]
        rows = self.stage_rows(width >= 110)
        cols = layout_cols(cols, rows, width)
        cur = next((i for i, st in enumerate(self.s["stages"]) if st["status"] == "now"), 0)
        start = max(0, min(cur - 1, len(rows) - n))
        lines = [table_line(cols, r, self.th) for r in rows[start:start + n]]
        rt = Line((f"{start + 1}-{start + len(lines)} of {len(rows)}", "dim")) if n < len(rows) else None
        return Section(Line(("stages", "title"), ("  in order; ETA = when each ends", "dim")), lines, rt)

    def stage_inline(self) -> Line:
        st = next((x for x in self.s["stages"] if x["status"] == "now"), None)
        ln = Line(("stage ", "dim"))
        if not st:
            return ln.add("-", "dim")
        frac = st["done"] / st["total"] if st["total"] else 1.0
        ln.add(f"{st['n']} ", "b").add(f"{frac * 100:.0f}%  ")
        if st["eta"] is not None:
            ln.add("ends in ", "dim").add(dur(st["eta"]), "warn").add("  ")
        return ln.add(st["desc"] if self.IW >= 110 else st["short"])

    # ── targets
    def target_rows(self) -> list[dict]:
        out = []
        for t in self.s["targets"]:
            frac = t["done"] / t["total"] if t["total"] else (1.0 if t["built"] else 0.0)
            st = t["status"]
            active = st not in ("done", "dropped", "skipped")
            out.append({
                "sel": "",
                "name": (t["name"], "b" if st == "now" else "dim" if st == "waiting" else ""),
                "st": str(t["stage"]),
                "status": (st, {"now": "accb", "done": "ok", "dropped": "badb", "skipped": "warnb", "waiting": "dim",
                                "no ids": "warn"}.get(st, "")),
                "_frac": frac,
                "_barrole": "bar_bad" if st in ("dropped", "skipped") else "bar_done" if st == "done" else "bar",
                "pct": f"{frac * 100:.0f}%" if t["total"] else "-",
                "done": f"{knum(t['done'])}/{'~' if t['guess'] else ''}{knum(t['total'])}",
                "saved": (knum(t["saved"]), "ok" if t["saved"] else "dim"),
                "cached": (knum(t["cached"]), "" if t["cached"] else "dim"),
                "failed": (knum(t["failed"]), "badb" if t["failed"] else "dim"),
                "dropped": (f"{knum(t['dropped'])}/{knum(t['skipped'])}",
                            "badb" if t["dropped"] else "warnb" if t["skipped"] else "dim"),
                "size": (size(t["bytes"]) if t["bytes"] else "-", "" if t["bytes"] else "dim"),
                "avg": (size(t["bytes"] / t["saved"]) if t["saved"] else "-", "dim"),
                "rate": (f"{t['rate'] * 60:.0f}" if t["rate"] else "-", "" if t["rate"] else "dim"),
                "p50": (f"{t['p50']:.2f}" if t["p50"] else "-", "dim"),
                "eta": (dur(t["eta"]) if t["eta"] is not None and active else "-", "warn" if st == "now" else "dim"),
                "last": (age(t["last_age"]) if t["last_age"] is not None else "-", "dim"),
                "kind": (t["kind"], "dim"),
            })
        return out

    def order(self) -> list[int]:
        ts = self.s["targets"]
        if self.ui.get("order") == "catalog":
            return list(range(len(ts)))
        rank = {"now": 0, "queued": 1, "no ids": 3, "dropped": 3, "skipped": 3, "waiting": 4, "done": 5}

        def key(i: int):
            t = ts[i]
            r = rank.get(t["status"], 2)
            if t["status"] == "done" and (t["saved"] or t["failed"]):
                r = 2                                   # finished in this run: right after the current ones
            return r, (t["last_age"] or 0) if r == 2 else 0, t["stage"], i
        return sorted(range(len(ts)), key=key)

    def targets(self, n: int, width: int) -> Section:
        ts = self.s["targets"]
        cols = [Col("sel", "", "l"), Col("st", "st"), Col("name", "target", "l", 0, (8, 24)),
                Col("status", "status", "l"), Col("bar", "progress", "l", 3, (6, 40)), Col("pct", "%"),
                Col("done", "done/total", "r", 1), Col("saved", "saved", "r", 2), Col("cached", "cached", "r", 5),
                Col("failed", "failed", "r", 2), Col("dropped", "drop/skip", "r", 6), Col("size", "size", "r", 4),
                Col("avg", "avg", "r", 8), Col("rate", "/min", "r", 4), Col("p50", "p50 s", "r", 7),
                Col("eta", "ETA", "r", 3), Col("last", "last", "r", 8), Col("kind", "kind", "l", 9)]
        rows = self.target_rows()
        order = self.order()
        sel, top = window(self.ui.get("sel", 0), self.ui.get("top", 0), n, len(order))
        self.ui["sel"], self.ui["top"] = sel, top
        self.ui["sel_name"] = ts[order[sel]]["name"] if order else ""
        self.ui["sel_skipped"] = bool(order) and ts[order[sel]]["status"] == "skipped"
        shown = order[top:top + n]
        if order:
            rows[order[sel]]["sel"] = (self.g["sel"], "accb")
        cols = layout_cols(cols, [rows[i] for i in shown] or [{}], width)
        lines = [head_line(cols, self.th)]
        for i in shown:
            if i == order[sel] and self.ui.get("confirm") == ts[i]["name"]:
                verb = "undo the skip of" if ts[i]["status"] == "skipped" else "skip"
                lines.append(Line((f"{self.g['sel']} press s again to {verb} {ts[i]['name']} for this run;"
                                   " any other key cancels", "warnb")))
            else:
                lines.append(table_line(cols, rows[i], self.th))
        counts: dict[str, int] = {}
        for t in ts:
            counts[t["status"]] = counts.get(t["status"], 0) + 1
        rt = Line((", ".join(f"{counts[k]} {k}" for k in STATUS_ORDER if k in counts), "dim"))
        if n < len(order):
            rt.add(f"  rows {top + 1}-{top + len(shown)} of {len(order)}", "dim")
        order_word = "catalog order" if self.ui.get("order") == "catalog" else "current first"
        return Section(Line(("targets", "title"), (f"  {order_word} (t)", "dim")), lines, rt)

    # ── workers
    def workers(self, n: int, width: int) -> Section:
        s = self.s
        rows = []
        for w in s["workers"]:
            st = w["state"]
            slow = st == "request" and w["age"] > 30
            rows.append({
                "name": (f"w{w['i'] + 1}", "dim"),
                "state": (st, {"request": "acc", "backoff": "warn", "cooldown": "warn", "paused": "warn",
                               "parked": "dim", "idle": "dim"}.get(st, "")),
                "age": (age(w["age"]) + ("!" if slow else ""), "warnb" if slow else "dim"),
                "target": (w["target"] or "-", "" if w["target"] else "dim"),
                "item": (w["item"], ""),
                "try": (f"try {w['attempt']}" if w["attempt"] > 1 else "", "warn"),
                "ok": (f"{knum(w['ok'])} ok", "ok" if w["ok"] else "dim"),
                "fail": (f"{knum(w['fail'])} fail", "badb" if w["fail"] else "dim"),
                "last": ((w["last"] + (f", {age(w['last_age'])} ago" if w["last_age"] is not None else ""))
                         if w["last"] else "-", ("ok" if w["last_ok"] else "bad") if w["last"] else "dim"),
            })
        cols = [Col("name", "w", "l"), Col("state", "state", "l"), Col("age", "for"),
                Col("target", "target", "l", 0, (6, 22)), Col("item", "item", "l", 1, (6, 28)),
                Col("try", "", "l", 4), Col("ok", "ok", "r", 2), Col("fail", "fail", "r", 2),
                Col("last", "last result", "l", 3, (8, 44))]
        cols = layout_cols(cols, rows or [{}], width)
        if n >= len(rows):
            lines = [table_line(cols, r, self.th) for r in rows]
        else:
            lines = [table_line(cols, r, self.th) for r in rows[:n - 1]]
            lines.append(Line((f"… {len(rows) - n + 1} more: {state_counts(s['workers'][n - 1:])}", "dim")))
        title = Line(("workers ", "title"), (str(s["n_workers"]), "b"), (f"  {state_counts(s['workers'])}", "dim"))
        return Section(title, lines)

    def worker_inline(self) -> Line:
        s = self.s
        busy = [w["age"] for w in s["workers"] if w["state"] == "request"]
        oldest = max(busy, default=0)
        return Line(("workers ", "dim"), (str(s["n_workers"]), "b"), (f"  {state_counts(s['workers'])}", ""),
                    (f"  oldest request {age(oldest)}{'!' if oldest > 30 else ''}" if busy else "",
                     "warnb" if oldest > 30 else "dim"))

    # ── network and disk
    def net_lines(self, width: int) -> list[Line]:
        s = self.s
        net = s["net"]
        failed = s["all"]["failed"]
        lines = [Line(("answers ", "dim"), (num(s["ok"]), "ok"), ("  failed ", "dim"),
                      (num(failed), "badb" if failed else "dim"), (f" ({failed / max(1, s['ok'] + failed):.1%})", "dim"),
                      ("  retried ", "dim"), (num(s["retried"]), "warn" if s["retried"] else "dim"))]
        h = Line(("http ", "dim"))
        for key, label in (("http-429", "429"), ("http-5xx", "5xx"), ("http-4xx", "4xx"), ("timeout", "timeout"),
                           ("connection", "conn"), ("bad-json", "cut"), ("not-json", "page"), ("refused", "refused"),
                           ("refused-key", "key refused"), ("no-match", "no match"), ("empty", "empty"),
                           ("not-a-file", "not a file")):
            v = net["causes"].get(key, 0)
            if v or key in ("http-429", "http-5xx", "timeout", "refused"):
                h.add(f"{label} ", "dim").add(f"{knum(v)}  ", "badb" if v else "dim")
        h.add("quota ", "dim").add("REACHED" if net["quota"] else "ok", "badb" if net["quota"] else "dim")
        lines.append(h)
        g = Line(("in a row ", "dim"))
        k, top = s["row"], s["guard"]
        cells = max(0, min(top, width - 52))
        if cells >= 10:
            on = min(cells, round(k / top * cells))
            g.add(self.g["on"] * on, "badb").add(self.g["off"] * (cells - on), "dim").add(" ")
        g.add(f"{k}/{top}", "badb" if k else "").add(" stops all", "dim")
        if s["cooldown_left"] > 0:
            g.add("  COOLDOWN ", "warnb").add(f"{s['cooldown_left']:.0f}s left", "warn")
        else:
            g.add("  cooldown none", "dim")
        if s["paused"]:
            g.add("  PAUSED", "warnb")
        lines.append(g)
        lat = s["lat"]
        if lat:
            mean = sum(lat) / len(lat)
            ln = Line(("latency p50 ", "dim"), (f"{pct_of(lat, .5):.2f}", "b"), ("  p90 ", "dim"),
                      (f"{pct_of(lat, .9):.2f}", ""), ("  p99 ", "dim"), (f"{pct_of(lat, .99):.2f}", ""),
                      ("  max ", "dim"), (f"{lat[-1]:.1f} s", "warnb" if lat[-1] > 30 else ""),
                      (f"  mean {mean:.2f}  (last {num(len(lat))})", "dim"))
            ceiling = s["n_workers"] / (s["gap"] + mean) if s["gap"] + mean > 0 else 0
            ln.add(f"  ceiling ~{per_s(ceiling)}", "dim")
            lines.append(ln)
        else:
            lines.append(Line(("latency ", "dim"), ("no answers yet", "dim")))
        return lines

    def net_inline(self) -> Line:
        s = self.s
        lat = s["lat"]
        ln = Line(("net ", "dim"))
        if lat:
            ln.add("p50 ", "dim").add(f"{pct_of(lat, .5):.2f}s").add("  p90 ", "dim").add(f"{pct_of(lat, .9):.2f}s  ")
        failed = s["all"]["failed"]
        ln.add("failed ", "dim").add(knum(failed), "badb" if failed else "dim")
        top = sorted(s["net"]["causes"].items(), key=lambda kv: -kv[1])[:3]
        if top:
            ln.add(" (" + ", ".join(f"{k} {knum(v)}" for k, v in top) + ")", "dim")
        ln.add("  in a row ", "dim").add(f"{s['row']}/{s['guard']}", "badb" if s["row"] else "")
        if s["cooldown_left"] > 0:
            ln.add(f"  COOLDOWN {s['cooldown_left']:.0f}s", "warnb")
        if s["net"]["quota"]:
            ln.add("  QUOTA REACHED", "badb")
        return ln

    def disk_lines(self, width: int) -> list[Line]:
        s, d = self.s, self.s["disk"]
        if d["bytes"] is not None:
            ln = Line(("on disk ", "dim"), (size(d["bytes"]), "b"), (f"  {num(d['files'])} files", ""),
                      (f"  counted {age(d['scan_age'])} ago" + (", counting again" if d["scanning"] else ""), "dim"))
        else:
            ln = Line(("on disk ", "dim"), ("counting… ", "dim"),
                      (f"{size(d['partial'][0])} in {num(d['partial'][1])} files so far", "dim"))
        lines = [ln]
        lines.append(Line(("this run ", "dim"), ("+" + size(s["bytes_run"]), "ok"), (f"  {num(s['ok'])} files", "dim"),
                          ("  writing ", "dim"), (f"{size(s['bytes_10m'] / 600)}/s", ""),
                          (f"  avg file {size(d['avg_file'])}" if d["avg_file"] else "", "dim")))
        ln = Line(("projected ", "dim"))
        if d["projected"] is not None:
            ln.add("~" + size(d["projected"]), "b").add(f" at the end, +{size(d['to_come'])} to come", "dim")
        else:
            ln.add("after the first answers", "dim")
        lines.append(ln)
        ln = Line(("free ", "dim"))
        if d["free"] is not None:
            low = d["to_come"] is not None and d["free"] < d["to_come"] * 1.2
            ln.add(size(d["free"]), "badb" if low else "").add(f" of {size(d['disk_total'])}", "dim")
            ln.add("  LOW: less than the projected rest" if low else "  enough for the projected rest",
                   "badb" if low else "dim")
        else:
            ln.add("-", "dim")
        lines.append(ln)
        lines.append(Line(("cache ", "dim"), (cut_left(d["root"], max(10, width - 6), self.g["ell"]), "dim")))
        return lines

    def disk_inline(self) -> Line:
        s, d = self.s, self.s["disk"]
        known = d["bytes"] is not None
        ln = Line(("disk ", "dim"), (("" if known else "≥") + size(d["bytes"] if known else d["partial"][0]), "b"),
                  (f" (+{size(s['bytes_run'])} this run)", "dim"))
        if d["projected"] is not None:
            ln.add("  projected ", "dim").add("~" + size(d["projected"]))
        if d["free"] is not None:
            low = d["to_come"] is not None and d["free"] < d["to_come"] * 1.2
            ln.add("  free ", "dim").add(size(d["free"]) + (" LOW" if low else ""), "badb" if low else "")
        return ln

    # ── failures, events, settings, keys
    def failures(self, n: int, hints: bool) -> Section:
        cs = self.s["causes"]
        lines = []
        for c in cs:
            lines.append(Line((pad(c["cause"], 11), "badb"), (rpad(knum(c["n"]), 7), "b"),
                              (rpad(f"+{knum(c['r'])} retried" if c["r"] else "", 14), "warn"),
                              (rpad(f"{age(c['age'])} ago", 10), "dim"), (f"  {c['target']} {c['item']}  ", ""),
                              (c["msg"], "dim")))
            if hints and c["hint"]:
                lines.append(Line((" " * 13 + "-> " + c["hint"], "warn")))
        lines = lines[:n]
        total = sum(c["n"] for c in cs)
        return Section(Line(("failures by cause", "title"), ("  newest first", "dim")), lines,
                       Line((f"{len(cs)} cause{'s' if len(cs) != 1 else ''}, {num(total)} failed, "
                             f"{num(sum(c['r'] for c in cs))} retried", "dim")))

    def events(self, n: int) -> Section:
        lines = []
        for x in self.s["logs"][-n:]:
            body = x[9:]
            role = ("bad" if body.startswith(("fail ", "stopping")) else
                    "warn" if "WARNING" in body or "dropped" in body or "skip" in body else
                    "acc" if body.startswith("stage") else "")
            lines.append(Line((x[:9], "dim"), (body, role)))
        return Section(Line(("events", "title")), lines, Line((f"{len(self.s['logs'])} kept; l: more room", "dim")))

    def settings(self) -> Line:
        s = self.s
        return Line(("settings ", "dim"), ("workers ", "dim"), (f"{s['n_workers']}", "b"),
                    (f" (max {s['max_workers']})", "dim"), ("  gap ", "dim"), (f"{s['gap']:g} s", "b"),
                    ("  retries ", "dim"), (str(s["retries"]), ""),
                    (f" after {'/'.join(f'{b:g}' for b in s['backoff'])} s", "dim"),
                    ("  limit ", "dim"), (num(s["limit"]) if s["limit"] else "none", ""),
                    (f"  a target drops after {s['target_guard'][0]} failures in a row"
                     f" ({s['target_guard'][1]} once it answered), all stop after {s['guard']}", "dim"),
                    (f"  manifests written {age(s['manifest_age'])} ago", "dim"))

    def keys(self) -> Line:
        g = self.g
        keys = [("p", "resume" if self.s["paused"] else "pause"), ("+/-", "workers"), ("]/[", "gap"),
                (f"{g['up']}{g['down']}", "select"), ("s", "skip"), ("t", "order"), ("l", "log"), ("?", "help"),
                ("q", "quit")]
        toast = self.ui.get("toast", "") if self.s["mono"] - self.ui.get("toast_at", 0) < 6 else ""
        return keys_line(keys, self.th, self.W, toast, keep=("?", "q", "p"))

    # ── assembly
    def build(self) -> list[str]:
        s, ui, W, H, IW = self.s, self.ui, self.W, self.H, self.IW
        nt, nw, ns, nf, nl = (len(s["targets"]), len(s["workers"]), len(s["stages"]), len(s["causes"]),
                              len(s["logs"]))
        pair_nd, pair_sw = W >= PAIR_NET_DISK, W >= PAIR_STAGE_WORK
        NET, DISK = 4, 5

        def cost(x: dict) -> int:
            n = 3 + x["over"] + sum(1 for k in ("stages", "net", "disk", "workers") if x[k] == 0)
            if x["stages"] > 0 and x["workers"] > 0 and pair_sw:
                n += 1 + max(x["stages"], x["workers"])
            else:
                n += sum(1 + x[k] for k in ("stages", "workers") if x[k] > 0)
            if x["net"] > 0 and x["disk"] > 0 and pair_nd:
                n += 1 + max(NET, DISK)
            else:
                n += (1 + NET if x["net"] > 0 else 0) + (1 + DISK if x["disk"] > 0 else 0)
            n += 2 + x["targets"] if x["targets"] > 0 else 0
            n += sum(1 + x[k] for k in ("fails", "log") if x[k] > 0)
            return n + x["settings"]

        start = {"over": 2, "stages": -1, "net": -1, "disk": -1, "workers": -1, "targets": 0, "fails": 0, "log": 0,
                 "settings": 0}
        if ui.get("help"):
            c = start
        else:
            ladder = [("targets", min(3, nt), 1), ("stages", 0), ("net", 0), ("workers", 0), ("disk", 0),
                      ("over", 3)]
            if nf:
                ladder.append(("fails", min(2, nf), 1))
            if ui.get("log") and nl:
                ladder.append(("log", max(3, H // 3), 3))
            ladder += [("workers", min(4, nw), 2), ("stages", min(5, ns), 3), ("net", 1), ("disk", 1),
                       ("targets", min(8, nt), 4), ("over", 4), ("workers", nw, 4), ("stages", ns, 5)]
            if nf:
                ladder.append(("fails", min(2 * nf, 8), 2))
            ladder += [("settings", 1), ("over", 5), ("targets", min(15, nt), 8)]
            if nl:
                ladder.append(("log", 3))
            ladder.append(("targets", nt, 15))
            if nf:
                ladder.append(("fails", 2 * nf, 8))
            c = allocate(start, ladder, cost, H)
            if c["targets"] >= nt and nl:                       # whatever is left goes to the events
                c = allocate(c, [("log", max(c["log"], nl), 1)], cost, H)
        hints = c["fails"] >= 2 * nf

        f = Frame(W, self.th)
        f.top(*self.header())
        for ln in self.overall(c["over"]):
            f.line(ln)
        for k, make in (("stages", self.stage_inline), ("workers", self.worker_inline), ("net", self.net_inline),
                        ("disk", self.disk_inline)):
            if c[k] == 0 and not ui.get("help"):
                f.line(make())
        if ui.get("help"):
            f.section(help_section([(k, v.format(max_workers=s["max_workers"], gaps=" ".join(f"{x:g}" for x in s["gaps"])))
                                    for k, v in HELP], H - len(f) - 3))
        else:
            if c["stages"] > 0 and c["workers"] > 0 and pair_sw:
                h = max(c["stages"], c["workers"])
                wa, wb = f.split_widths(0.5)
                f.pair(self.stages(h, wa), self.workers(h, wb), 0.5)
            elif c["stages"] > 0:
                f.section(self.stages(c["stages"], IW))
            if c["net"] > 0 and c["disk"] > 0 and pair_nd:
                wa, wb = f.split_widths(0.55)
                f.pair(Section(Line(("network", "title")), self.net_lines(wa)),
                       Section(Line(("disk", "title")), self.disk_lines(wb)), 0.55)
            else:
                if c["net"] > 0:
                    f.section(Section(Line(("network", "title")), self.net_lines(IW)))
                if c["disk"] > 0:
                    f.section(Section(Line(("disk", "title")), self.disk_lines(IW)))
            if c["workers"] > 0 and not (c["stages"] > 0 and pair_sw):
                f.section(self.workers(c["workers"], IW))
            if c["targets"] > 0:
                f.section(self.targets(c["targets"], IW))
            if c["fails"] > 0:
                f.section(self.failures(c["fails"], hints))
            if c["log"] > 0:
                f.section(self.events(c["log"]))
        f.fill(H - 2 - c["settings"])
        if c["settings"]:
            f.line(self.settings())
        f.out = f.out[:H - 2]
        f.bottom(Line((s["reason"], "badb")) if s["state"] in ("STOPPING", "STOPPED") and s["reason"] else None)
        f.raw(self.keys())
        return f.out


def state_counts(ws: list[dict]) -> str:
    c: dict[str, int] = {}
    for w in ws:
        c[w["state"]] = c.get(w["state"], 0) + 1
    return ", ".join(f"{v} {k}" for k, v in sorted(c.items(), key=lambda kv: -kv[1]))


class LawgoDashboard(Dashboard):
    """dashkit's Dashboard with the collector's keys."""

    def __init__(self, glyphs: str = "auto", color: bool | None = None, console=None):
        super().__init__(glyphs, color, console)
        self.ui.update({k: v for k, v in default_ui().items() if k not in self.ui})

    def handle_key(self, k: str, c=None) -> bool:      # c: the Collector
        if super().handle_key(k) or c is None:
            return True
        ui = self.ui
        if k in ("s", "S"):
            name = ui.get("sel_name", "")
            if name and self.armed(name):
                self.say(c.toggle_skip(name))
        elif k in ("t", "T"):
            ui["order"] = "catalog" if ui["order"] != "catalog" else "current"
            ui["sel"] = ui["top"] = 0
            self.say("order: " + ("catalog" if ui["order"] == "catalog" else "current first"))
        elif k in ("l", "L"):
            ui["log"] = not ui["log"]
            self.say("more room for the events" if ui["log"] else "events: normal room")
        elif k in ("p", "P", " "):
            c.key_press("p")
            self.say("paused; requests in flight finish" if c.paused else "resumed")
        elif k in ("+", "="):
            c.key_press("+")
            self.say(f"workers {c.n_workers}")
        elif k in ("-", "_"):
            c.key_press("-")
            self.say(f"workers {c.n_workers}")
        elif k in ("]", "}", "[", "{"):
            c.key_press("]" if k in ("]", "}") else "[")
            self.say(f"gap {c.gap:g} s")
        elif k in ("q", "Q", "\x03"):
            again = c.stop.is_set()
            c.key_press("q")
            self.say("stopping now" if again else "stopping after the requests in flight; q again: now")
        else:
            return False
        return True
