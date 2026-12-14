# SPDX-License-Identifier: Apache-2.0
"""The job dashboard, one drawing for two places: a script run alone (lawlean/platform/tui.py, verify/dash.py) and the
job view of the terminal client (lawlean/tui/jobscreen.py). Standard library only, drawn with dashkit.
작업 대시보드: 스크립트 단독 실행과 TUI 작업 화면이 같은 함수로 그린다.

Input is a job record as the daemon serves it (job_id, run_id, stage, status, started_at, ended_at, error, progress)
whose ``progress`` is what lawlean/platform/progress.py reads, plus the optional ``progress["dash"]`` model that a
script publishes (``publish``):

    dash = {"endpoints": [{name, model, state, inflight, ok, fail, rpm, tps, daily, last_error, p50, p95}],
            "threads": [{name, phase, sec, key, attempt, info, last}],      # one row per worker thread
            "tables": [{title, cols: [[key, head, align, prio]], rows: [{...}], roles: [...]}],   # any other table
            "series": [[ok, fail], ...],        # completions per minute, oldest first, the last one still filling
            "tokens": {in, out, tps, cost},     # cost is None when the backend reports no price
            "retried": n, "retries_waiting": n, "queue": n,
            "errors": [{kind, n, last}], "load": {cpu, ram, gpu}, "identity": {...}, "state": ""}

``screen`` is a pure function (job, log, size, theme, now in; lines out). Panels: overall, endpoints, workers, targets,
throughput, errors, machine, identity. At 140 columns or more two columns (progress left, throughput and errors right),
below that one column; when the window is short the least important panels shrink to one summary line each (whole
items only, never cut in the middle of a word). Colours come from the theme roles (ok, warn, bad, dim, accent);
NO_COLOR turns them off and the badge then reads in brackets.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import shutil
import subprocess
import time
from typing import Any, Callable

from lawlean.platform import dashkit as D

WIDE = 140            # columns from which the dashboard uses two columns
MAX_ENDPOINTS, MAX_THREADS, MAX_TABLE_ROWS, CELL = 12, 24, 20, 60
KO = {
    "overall": "전체", "endpoints": "엔드포인트", "workers": "작업자", "targets": "대상", "throughput": "처리량",
    "errors": "오류", "machine": "장비", "identity": "실행 정보", "log": "로그", "endpoint": "엔드포인트",
    "state": "상태", "model": "모델", "busy": "진행", "ok": "성공", "fail": "실패", "per min": "분당",
    "tok/s": "tok/s", "daily": "일일", "last error": "마지막 오류", "worker": "작업자", "phase": "단계",
    "age": "경과", "item": "조문", "try": "시도", "last": "직전 결과", "info": "정보", "accepted": "수락",
    "rejected": "실패", "retried": "재시도", "rate": "속도", "elapsed": "경과", "left": "남음", "idle": "대기",
    "queue": "대기열", "retries waiting": "재시도 대기", "tokens": "토큰", "cost": "비용", "more": "개 더",
    "job": "작업", "run": "실행", "backend": "백엔드", "profile": "프로필", "now": "지금", "ETA": "남은 예상",
    "no price table": "가격표 없음", "corpus": "코퍼스", "prompt": "프롬프트", "output": "산출물",
    "finished in": "걸린 시간", "last 10 min": "최근 10분", "avg": "평균", "in": "입력", "out": "출력",
}


PHASES_KO = {"prep": "준비", "lex": "어휘 잠금", "req": "요청", "judge": "검사", "idle": "대기", "wait": "대기"}


def _t(lang: str, text: str) -> str:
    return KO.get(text, text) if lang == "ko" else text


# ---------------------------------------------------------------- small pure helpers

def hms(sec: float | None) -> str:
    if sec is None:
        return "-"
    sec = int(max(0, sec))
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def items_line(items: list[tuple[str, str]], width: int, gap: str = "  ") -> D.Line:
    """Whole items one after the other while they fit; an item that does not fit is left out, not cut."""
    ln, used = D.Line(), 0
    for text, role in items:
        w = D.dw(text) + (D.dw(gap) if ln.segs else 0)
        if used + w > width:
            break
        if ln.segs:
            ln.add(gap)
        ln.add(text, role)
        used += w
    if not ln.segs and items:                          # even the first one is too wide: cut it, the only cut
        ln.add(D.cut(items[0][0], width), items[0][1])
    return ln


def eta_range(remaining: float, rates: list[float]) -> tuple[float, float] | None:
    """Seconds left as (soonest, latest) from the rates (items per second) of different windows; None without a rate."""
    rs = [r for r in rates if r and r > 0]
    if not rs or remaining <= 0:
        return None
    return remaining / max(rs), remaining / min(rs)


def eta_text(lo: float, hi: float) -> str:
    return hms(lo) if hi < lo * 1.15 + 30 else f"{hms(lo)} - {hms(hi)}"


def series_from(events: list[tuple[float, int, int]], now: float, minutes: int = 10) -> list[list[int]]:
    """Per-minute [ok, fail] counts for the last `minutes` minutes (the last bucket is the minute still filling) from
    events (time, ok, fail)."""
    cells = [[0, 0] for _ in range(minutes)]
    for t, ok, fail in events:
        k = minutes - 1 - int((now - t) // 60)
        if 0 <= k < minutes:
            cells[k][0] += ok
            cells[k][1] += fail
    return cells


_KINDS = (("timeout", re.compile(r"time.?out|timed out", re.I)), ("connection", re.compile(r"connect|reset|refused|dns", re.I)),
          ("json / format", re.compile(r"json|parse|schema|format", re.I)), ("too long", re.compile(r"too_long|context|length", re.I)))


def error_kind(text: str) -> str:
    m = re.search(r"\bhttp[ _]?(\d{3})\b|\b(?:status|code)[ =:]*(\d{3})\b", text, re.I)
    if m:
        return "HTTP " + (m.group(1) or m.group(2))
    for name, rx in _KINDS:
        if rx.search(text):
            return name
    return " ".join(text.split()[:3])[:24] or "error"


def group_errors(texts: list[str], keep: int = 6) -> list[dict]:
    """[{kind, n, last}] by kind, most frequent first; `last` is the latest example."""
    by: dict[str, dict] = {}
    for t in texts:
        k = error_kind(t)
        e = by.setdefault(k, {"kind": k, "n": 0, "last": ""})
        e["n"] += 1
        e["last"] = t[:CELL * 2]
    return sorted(by.values(), key=lambda e: -e["n"])[:keep]


def pct(xs: list[float], p: float) -> float | None:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None


# ---------------------------------------------------------------- machine load (cheap, cached)

_load: dict[str, Any] = {"t": 0.0, "v": None, "cpu_prev": None}
_gpu: dict[str, Any] = {"t": 0.0, "v": None}


def _ram() -> tuple[int, int] | None:
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("tp", ctypes.c_ulonglong),
                            ("ap", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong),
                            ("tx", ctypes.c_ulonglong), ("ax", ctypes.c_ulonglong), ("ae", ctypes.c_ulonglong)]
            ms = MS()
            ms.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
            return int(ms.tp - ms.ap), int(ms.tp)
        info = {}
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                k, _, v = line.partition(":")
                info[k] = int(v.split()[0]) * 1024
        return info["MemTotal"] - info["MemAvailable"], info["MemTotal"]
    except Exception:  # noqa: BLE001
        return None


def _cpu() -> float | None:
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            idle, kern, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
            ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
            v = [(f.dwHighDateTime << 32) | f.dwLowDateTime for f in (idle, kern, user)]
            prev, _load["cpu_prev"] = _load["cpu_prev"], v
            if not prev:
                return None
            d = [a - b for a, b in zip(v, prev)]
            total = d[1] + d[2]
            return max(0.0, min(100.0, 100.0 * (total - d[0]) / total)) if total > 0 else None
        return min(100.0, 100.0 * os.getloadavg()[0] / (os.cpu_count() or 1))
    except Exception:  # noqa: BLE001
        return None


def _gpus() -> list[dict] | None:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--query-gpu=name,utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=2).stdout
    except Exception:  # noqa: BLE001
        return None
    gpus = []
    for row in out.strip().splitlines():
        p = [x.strip() for x in row.split(",")]
        if len(p) == 4 and all(x.isdigit() for x in p[1:]):
            gpus.append({"name": p[0][:24], "util": int(p[1]), "mem": int(p[2]) * 2**20, "mem_total": int(p[3]) * 2**20})
    return gpus or None


def machine(ttl: float = 5.0) -> dict:
    """{cpu: percent|None, ram: [used, total]|None, gpu: [{name, util, mem, mem_total}]|None}, recomputed at most every
    `ttl` seconds (nvidia-smi only when it is installed)."""
    now = time.monotonic()
    if _load["v"] is not None and now - _load["t"] < ttl:
        return _load["v"]
    if now - _gpu["t"] >= ttl or _gpu["v"] is None and _gpu["t"] == 0.0:
        _gpu["t"], _gpu["v"] = now, _gpus()
    cpu, ram = _cpu(), _ram()
    _load["t"] = now
    _load["v"] = {"cpu": None if cpu is None else round(cpu), "ram": list(ram) if ram else None, "gpu": _gpu["v"]}
    return _load["v"]


# ---------------------------------------------------------------- publishing

def table_model(title: str, cols: list[tuple], rows: list[dict], roles: list[str] | None = None) -> dict:
    """A table any script can publish: cols are (key, head, align, prio); cells are cut so that the file stays small."""
    return {"title": title, "cols": [list(c) for c in cols],
            "rows": [{k: (v if isinstance(v, (int, float)) else str(v)[:CELL]) for k, v in r.items()}
                     for r in rows[:MAX_TABLE_ROWS]], "roles": list((roles or [""] * len(rows))[:MAX_TABLE_ROWS])}


def publish(**model: Any) -> None:
    """Hand the dashboard model to the job's progress file (no-op without LAWLEAN_PROGRESS; throttled there)."""
    from lawlean.platform import progress
    progress.update(dash=model)


# ---------------------------------------------------------------- the job as the screen needs it

def state_of(job: dict) -> str:
    return str(job.get("status") or "running")


def badge(status: str, th: D.Theme) -> tuple[str, str]:
    role = {"running": "RUNNING", "succeeded": "FINISHED", "failed": "FAILED", "cancelled": "STOPPED", "paused": "PAUSED",
            "interrupted": "PAUSED", "queued": "QUEUED", "waiting": "QUEUED"}.get(status, "")
    return (f" {status.upper()} " if th.color else f"[{status.upper()}]"), role


def _ts(v: str | None) -> float | None:
    try:
        return dt.datetime.fromisoformat(v).timestamp() if v else None
    except ValueError:
        return None


def elapsed_of(job: dict, now: float) -> float | None:
    start = _ts(job.get("started_at"))
    if start is None:
        return None
    end = _ts(job.get("ended_at")) if state_of(job) not in ("running", "paused") else None
    return max(0.0, (end or now) - start)


def derive(p: dict, el: float | None, running: bool) -> dict:
    """The rates and the ETA range of a progress dict (what progress.read gives is kept)."""
    d = p.get("dash") or {}
    done, total = p.get("done") or 0, p.get("total") or 0
    rate = p.get("rate")
    if rate is None and el and done:
        rate = done / el * 60
    rates = [(rate or 0) / 60]
    s = d.get("series") or []
    if len(s) >= 2:                                   # complete minutes only: the last bucket is still filling
        full = s[:-1]
        rates.append(sum(a + b for a, b in full[-3:]) / (60 * len(full[-3:])))
        rates.append(sum(a + b for a, b in full) / (60 * len(full)))
    rng = eta_range(max(0, total - done), rates) if running and total else None
    return {"rate": rate or 0.0, "range": rng, "now_rate": (sum(s[-2]) if len(s) >= 2 else None)}


# ---------------------------------------------------------------- panels

class Ctx:
    def __init__(self, job: dict, th: D.Theme, lang: str, now: float):
        self.job, self.th, self.lang, self.now = job, th, lang, now
        self.p = job.get("progress") or {}
        self.d = self.p.get("dash") or {}
        self.status = state_of(job)
        self.running = self.status == "running"
        self.el = elapsed_of(job, now)
        self.x = derive(self.p, self.el, self.running)

    def t(self, text: str) -> str:
        return _t(self.lang, text)


class Panel:
    def __init__(self, key: str, title: str, lines: list[D.Line], brief: D.Line, rtitle: str = ""):
        self.key, self.title, self.lines, self.brief, self.rtitle = key, title, lines, brief, rtitle


def _table(cols: list[D.Col], rows: list[dict], th: D.Theme, width: int, roles: list[str] | None = None) -> list[D.Line]:
    return D.table_section("", cols, rows, th, width, roles).lines


def p_overall(c: Ctx, W: int) -> Panel | None:
    p, th = c.p, c.th
    if not p and not c.job.get("error"):
        return None
    done, total, t = p.get("done") or 0, p.get("total") or 0, c.t
    frac = done / total if total else 0.0
    count = f"{done:,}/{total:,} ({frac:.1%})" if total else f"{done:,} {p.get('unit') or ''}".strip()
    lines = [D.progress_line(done, total or max(done, 1), W, th, count)]
    ok, bad = p.get("ok") or 0, p.get("failed") or 0
    d = c.d
    row = D.Line()
    if ok or bad:
        row.add(t("accepted") + " ").add(f"{ok:,}", "ok").add("  " + t("rejected") + " ").add(f"{bad:,}", "bad" if bad else "")
    if d.get("retried") is not None:
        row.add("  " + t("retried") + f" {d['retried']:,}")
    rate = c.x["rate"]
    if rate:
        row.add("  " + t("rate") + f" {rate:,.1f}/min")
    if row.segs:
        lines.append(row)
    eta = D.Line()
    if c.running and c.x["range"]:
        eta.add(t("ETA") + " ", "dim").add(eta_text(*c.x["range"]), "accb")
    elif not c.running and c.el is not None and c.status == "succeeded":
        eta.add(t("finished in") + " ", "dim").add(hms(c.el), "okb")
    if p.get("note"):
        eta.add(("  " if eta.segs else "") + "▶ " + str(p["note"]), "acc")
    if eta.segs:
        lines.append(eta)
    ctl = p.get("controls")
    if ctl:
        held = "HELD (space continues)  " if ctl.get("paused") else ""
        lat = f"  latency {p['latency']:.2f} s" if p.get("latency") else ""
        top = f" / max {ctl['workers_max']}" if ctl.get("workers_max") else ""
        lines.append(D.Line((f"{held}workers {ctl['workers']}{top}  gap {ctl['gap']:g} s{lat}", "warn" if held else "dim")))
    if d.get("state"):
        lines.append(D.Line((d["state"], "warn")))
    brief = items_line([(count, ""), (f"{rate:,.1f}/min" if rate else "", "dim"),
                        ((t("ETA") + " " + eta_text(*c.x["range"])) if c.x["range"] and c.running else "", "acc")][:3], W)
    return Panel("overall", t("overall"), lines, brief)


def _state_role(s: str) -> str:
    return "ok" if s.startswith("작동") or s in ("ok", "working", "running") else \
        "warn" if s.startswith(("쿨다운", "대기")) or s in ("cooldown", "waiting") else "bad"


_STATE_EN = (("작동 (가득)", "working (full)"), ("작동", "working"), ("쿨다운 중", "cooling down"), ("쿨다운", "cooldown"),
             ("대기", "waiting"), ("타임아웃", "timeout"), ("없음", "none"))


def state_text(s: str, lang: str) -> str:
    """Pool states come from the pool in Korean; the English screens show them in English."""
    if lang == "ko" or not s:
        return s
    for ko, en in _STATE_EN:
        s = s.replace(ko, en)
    return s


NARROW_EP = 110       # an endpoint panel narrower than this puts "daily" and "last error" on lines of their own


def p_endpoints(c: Ctx, W: int) -> Panel | None:
    eps = c.d.get("endpoints") or []
    if not eps:
        return None
    t, C = c.t, D.Col
    rows, roles = [], []
    for s in eps[:MAX_ENDPOINTS]:
        ms = lambda v: "-" if v is None else f"{v:.1f}s"          # noqa: E731
        rows.append({"name": s.get("name", ""), "state": state_text(str(s.get("state", "")), c.lang), "model": str(s.get("model", "")),
                     "infl": "-" if s.get("inflight") is None else str(s["inflight"]), "ok": f"{s.get('ok', 0):,}",
                     "fail": f"{s.get('fail', 0):,}", "p50": ms(s.get("p50")), "p95": ms(s.get("p95")),
                     "rpm": str(s.get("rpm", 0)), "tps": f"{s.get('tps', 0):.1f}", "daily": str(s.get("daily", "-")),
                     "err": s.get("last_error") or ""})
        roles.append(_state_role(str(s.get("state", ""))))
    cols = [C("name", t("endpoint"), "l"), C("state", t("state"), "l"), C("model", t("model"), "l", 3, (8, 26)),
            C("infl", t("busy"), prio=2), C("ok", t("ok")), C("fail", t("fail")), C("p50", "p50", prio=4),
            C("p95", "p95", prio=4), C("rpm", t("per min"), prio=5), C("tps", t("tok/s"), prio=6),
            C("daily", t("daily"), "l", 7), C("err", t("last error"), "l", 1, (6, 80))]
    notes: list[D.Line] = []
    if W < NARROW_EP:
        cols = [x for x in cols if x.key not in ("daily", "err")]
        for s, r in zip(eps[:MAX_ENDPOINTS], rows):
            bits = ([f"{t('daily')} {r['daily']}"] if r["daily"] not in ("-", "") else []) + \
                   ([f"{t('last error')}: {state_text(r['err'], c.lang)}"] if r["err"] else [])
            if bits:
                notes.append(D.Line(("  " + r["name"] + "  ", "dim"), ("  ".join(bits), "dim")))
    n_ok = sum(1 for r in roles if r == "ok")
    brief = items_line([(f"{len(rows)}", ""), (f"{n_ok} ok", "ok"),
                        (f"{len(rows) - n_ok} " + ("cooldown / limit" if c.lang != "ko" else "대기·제한"), "warn" if len(rows) > n_ok else "dim")], W)
    return Panel("endpoints", t("endpoints"), _table(cols, rows, c.th, W, roles) + notes, brief)


def p_workers(c: Ctx, W: int) -> Panel | None:
    t, C = c.t, D.Col
    threads = c.d.get("threads") or []
    if threads:
        ws = sorted(threads, key=lambda w: (w.get("phase") in ("idle", "-", None), w.get("sec", 0)))[:MAX_THREADS]
        rows, roles = [], []
        for w in ws:
            sec, busy = w.get("sec", 0), w.get("phase") not in ("idle", "-", None)
            rows.append({"name": str(w.get("name", "")).replace("ThreadPoolExecutor-", "w"),
                         "phase": (PHASES_KO.get(w.get("phase"), w.get("phase")) if c.lang == "ko" else w.get("phase")) or "", "age": hms(sec) if busy else "", "item": str(w.get("key", "")),
                         "try": str((w.get("attempt") or 0) + 1) if busy else "", "last": str(w.get("last", "")),
                         "info": str(w.get("info", ""))})
            roles.append("bad" if sec > 900 and busy else "warn" if sec > 300 and busy else "")
        cols = [C("name", t("worker"), "l"), C("phase", t("phase"), "l"), C("age", t("age")), C("item", t("item"), "l", 0, (6, 22)),
                C("try", t("try"), prio=2), C("last", t("last"), "l", 3, (6, 30)), C("info", t("info"), "l", 1, (4, 60))]
        busy_n = sum(1 for w in threads if w.get("phase") not in ("idle", "-", None))
        oldest = max([w.get("sec", 0) for w in threads if w.get("phase") not in ("idle", "-", None)] or [0])
        brief = items_line([(f"{len(threads)}", ""), (f"{busy_n} " + t("busy"), "ok"),
                            (f"{len(threads) - busy_n} " + t("idle"), "dim"),
                            (f"{t('age')} {hms(oldest)}" if busy_n else "", "dim")], W)
        return Panel("workers", t("workers"), _table(cols, rows, c.th, W, roles), brief)
    ws = c.p.get("workers") or []
    if not ws:
        return None
    cols = [C("name", "worker", "l"), C("item", "working on", "l", flex=(10, 40)), C("state", "state", "l", prio=3),
            C("done", "done"), C("ok", "ok", prio=2), C("failed", "failed", prio=1), C("latency", "latency", prio=4)]
    rows, busy_n = [], 0
    for w in ws:
        busy = bool(w["item"]) or w.get("latency") is not None
        busy_n += bool(w["item"])
        rows.append({"name": w["name"], "item": w["item"] or "idle", "state": w.get("state", ""),
                     "done": ("" if not busy else f"{w['done']}/{w['total']}" if w.get("total") else w["done"]),
                     "ok": w["ok"] if busy else "", "failed": w["failed"] if busy else "",
                     "latency": f"{w['latency']:.2f} s" if w.get("latency") is not None else ""})
    brief = items_line([(f"{len(ws)}", ""), (f"{busy_n} busy", "ok"), (f"{len(ws) - busy_n} idle", "dim")], W)
    return Panel("workers", t("workers"), _table(cols, rows, c.th, W), brief)


def p_targets(c: Ctx, W: int) -> list[Panel]:
    out = []
    groups = c.p.get("groups") or []
    if groups:
        cols = [D.Col("name", "target", "l", flex=(8, 40)), D.Col("done", "done"), D.Col("ok", "ok", prio=2),
                D.Col("failed", "failed", prio=1)]
        rows = [{"name": g["name"], "done": f"{g['done']:,}/{g['total']:,}", "ok": g["ok"], "failed": g["failed"]} for g in groups]
        full = sum(g["done"] for g in groups), sum(g["total"] for g in groups)
        out.append(Panel("targets", c.t("targets"), _table(cols, rows, c.th, W), items_line(
            [(f"{len(groups)}", ""), (f"{full[0]:,}/{full[1]:,}", "")], W)))
    for i, tb in enumerate(c.d.get("tables") or []):
        cols = [D.Col(k, h, a, int(pr)) for k, h, a, pr in tb.get("cols", [])]
        if cols and cols[-1].align == "l":
            cols[-1].flex = cols[-1].flex or (6, 80)
        out.append(Panel(f"table{i}", str(tb.get("title", "")), _table(cols, tb.get("rows", []), c.th, W, tb.get("roles")),
                         items_line([(f"{len(tb.get('rows', []))}", "")], W)))
    return out


def p_throughput(c: Ctx, W: int) -> Panel | None:
    d, t, th = c.d, c.t, c.th
    lines, brief = [], []
    s = d.get("series") or []
    if s:
        cells = [(a, b) for a, b in s]
        row = D.Line((t("last 10 min") + " ", "dim")).extend(D.sparkline(cells, th))
        now_rate = sum(s[-2]) if len(s) >= 2 else None
        if now_rate is not None:
            row.add("  " + t("now") + " ", "dim").add(f"{now_rate:,}/min", "accb")
        tot = sum(a + b for a, b in s)
        row.add("  " + t("avg") + " ", "dim").add(f"{tot / len(s):,.1f}/min")
        lines.append(row)
        brief.append((f"{now_rate if now_rate is not None else sum(s[-1]):,}/min", ""))
    tk = d.get("tokens")
    if tk:
        row = D.Line((t("tokens") + " " + t("in") + " ", "dim"), (D.knum(tk.get("in", 0)), ""),
                     ("  " + t("out") + " ", "dim"), (D.knum(tk.get("out", 0)), ""),
                     ("  tok/s ", "dim"), (f"{tk.get('tps', 0):.1f}", "accb"))
        lines.append(row)
        brief.append((f"{tk.get('tps', 0):.0f} tok/s", ""))
        cost = tk.get("cost")
        lines.append(D.Line((t("cost") + " ", "dim")).add(f"${cost:,.2f}", "b") if cost else
                     D.Line((t("cost") + " ", "dim"), ("n/a", "warn"), (" (" + t("no price table") + ")", "dim")))
        brief.append((f"${cost:,.2f}" if cost else t("cost") + " n/a", "dim"))
    q = []
    if d.get("queue") is not None:
        q.append((t("queue") + f" {d['queue']:,} " + t("left"), ""))
    elif c.p.get("total") and c.running:
        q.append((t("queue") + f" {max(0, c.p['total'] - (c.p.get('done') or 0)):,} " + t("left"), ""))
    if d.get("retries_waiting") is not None:
        q.append((t("retries waiting") + f" {d['retries_waiting']:,}", "warn" if d["retries_waiting"] else "dim"))
    if q:
        lines.append(items_line(q, W))
        brief.append(q[0])
    if not lines:
        return None
    return Panel("throughput", t("throughput"), lines, items_line(brief, W))


def p_errors(c: Ctx, W: int) -> Panel | None:
    t = c.t
    kinds = c.d.get("errors") or []
    if kinds:
        lines = []
        for e in kinds[:5]:
            lines.append(D.Line((f"x{e['n']:<4}", "bad"), (f"{e['kind']:<14} ", "b"), (e.get("last", ""), "dim")))
        total = sum(e["n"] for e in kinds)
        brief = items_line([(f"{len(kinds)} kinds", ""), (f"{total:,} total", "bad"), (kinds[0]["kind"], "dim")], W)
        return Panel("errors", t("errors"), lines, brief, f"{total:,}")
    errs = c.p.get("errors") or []
    if errs:
        return Panel("errors", t("errors"), [D.Line(e) for e in errs[-6:]],
                     items_line([(f"{len(errs)}", "bad"), (errs[-1], "dim")], W))
    return None


def _gb(n: float) -> str:
    return f"{n / 2**30:.1f}"


def p_machine(c: Ctx, W: int) -> Panel | None:
    m = c.d.get("load")
    if not m:
        return None
    lines, brief = [], []
    row = D.Line()
    if m.get("cpu") is not None:
        row.add("cpu ", "dim").add(f"{m['cpu']}%", "warn" if m["cpu"] > 90 else "")
        brief.append((f"cpu {m['cpu']}%", ""))
    if m.get("ram"):
        used, total = m["ram"]
        row.add("   ram ", "dim").add(f"{_gb(used)}/{_gb(total)} GB", "warn" if used > .9 * total else "")
        brief.append((f"ram {_gb(used)}/{_gb(total)} GB", ""))
    if row.segs:
        lines.append(row)
    for i, g in enumerate(m.get("gpu") or []):
        lines.append(D.Line((f"gpu{i} ", "dim"), (f"{g['util']}%", ""), (f"  {_gb(g['mem'])}/{_gb(g['mem_total'])} GB  ", ""),
                            (g["name"], "dim")))
        brief.append((f"gpu{i} {g['util']}%", ""))
    return Panel("machine", c.t("machine"), lines, items_line(brief, W)) if lines else None


def p_identity(c: Ctx, W: int) -> Panel | None:
    ident = c.d.get("identity") or {}
    t = c.t
    lines, brief = [], []
    if ident.get("corpus"):
        pins = "  ".join(f"{k} {str(v)[:8]}" for k, v in ident["corpus"].items())
        lines.append(D.Line((t("corpus") + " ", "dim"), (pins, "")))
        brief.append(("corpus " + str(next(iter(ident["corpus"].values())))[:8], ""))
    row = D.Line()
    if ident.get("prompt"):
        row.add(t("prompt") + " ", "dim").add(str(ident["prompt"])[:8])
        brief.append(("prompt " + str(ident["prompt"])[:8], ""))
    if ident.get("commit"):
        row.add(("   " if row.segs else "") + "commit ", "dim").add(str(ident["commit"])[:8])
    if ident.get("out_bytes") is not None:
        row.add(("   " if row.segs else "") + t("output") + " ", "dim").add(D.size(ident["out_bytes"]))
        brief.append((t("output") + " " + D.size(ident["out_bytes"]), ""))
    if row.segs:
        lines.append(row)
    return Panel("identity", t("identity"), lines, items_line(brief, W)) if lines else None


def wrap_items(items: list[tuple[str, str]], width: int, gap: str = "  ") -> list[D.Line]:
    """Whole items, as many to a line as fit."""
    lines, row, used = [], [], 0
    for it in items:
        w = D.dw(it[0]) + (D.dw(gap) if row else 0)
        if row and used + w > width:
            lines.append(items_line(row, width, gap))
            row, used, w = [], 0, D.dw(it[0])
        row.append(it)
        used += w
    if row:
        lines.append(items_line(row, width, gap))
    return lines


def p_stage(c: Ctx, W: int) -> Panel | None:
    """The stage's own region (progress.panel, docs/contracts/view.md section 7): what it declared, drawn generically."""
    doc = c.p.get("panel")
    if not doc or not (doc.get("counts") or doc.get("lines") or doc.get("rows")):
        return None
    lines: list[D.Line] = []
    pairs = [(f"{k} {v:,}" if isinstance(v, int) else f"{k} {v:g}", "") for k, v in (doc.get("counts") or {}).items()]
    lines += wrap_items(pairs, W)
    lines += [D.Line(str(x)) for x in doc.get("lines") or []]
    cols_names, rows = [str(x) for x in doc.get("columns") or []], doc.get("rows") or []
    if rows:
        n = max(len(cols_names), max(len(r) for r in rows))
        names = (cols_names + [""] * n)[:n]
        cols = [D.Col(f"c{i}", nm, "r" if all(isinstance(r[i], (int, float)) for r in rows if i < len(r)) else "l", i,
                      None if i == 0 else (4, 40)) for i, nm in enumerate(names)]
        cols[0].prio = 0
        lines += _table(cols, [{f"c{i}": ("" if v is None else v) for i, v in enumerate(r)} for r in rows], c.th, W)
    brief = items_line(pairs[:3] + [(str(x), "dim") for x in (doc.get("lines") or [])[:1]], W)
    return Panel("stage", doc.get("title") or str(c.job.get("stage", "")), lines, brief)


# key, side in two columns, collapse order (higher collapses first; 0 never), builder
PANELS: list[tuple[str, str, int, Callable]] = [
    ("overall", "L", 0, p_overall), ("endpoints", "L", 3, p_endpoints), ("workers", "L", 2, p_workers),
    ("targets", "L", 4, p_targets), ("stage", "R", 1, p_stage), ("throughput", "R", 5, p_throughput), ("errors", "R", 6, p_errors),
    ("machine", "R", 8, p_machine), ("identity", "R", 9, p_identity)]


def build_panels(c: Ctx, widths: dict[str, int], only: tuple[str, ...] | None = None) -> list[tuple[Panel, int, str]]:
    out = []
    for key, side, prio, fn in PANELS:
        if only is not None and key not in only:
            continue
        got = fn(c, widths[side])
        for pn in ([got] if isinstance(got, Panel) else got or []):
            if pn.lines:
                out.append((pn, prio, side))
    return out


# ---------------------------------------------------------------- layout

def heading(title: str, rtitle: str, width: int, th: D.Theme) -> D.Line:
    h = th.g["h"]
    ln = D.Line((h * 2 + " ", "dim"), (title, "title"))
    if rtitle:
        ln.add(" (" + rtitle + ")", "dim")
    used = ln.width() + 1
    if used < width:
        ln.add(" " + h * (width - used - 1), "dim")
    return ln


def _fit(items: list[list], budget: int, per_panel_head: int, rule: int) -> None:
    """Collapse panels (highest collapse number first) until the stack fits `budget` lines; then cut the longest
    tables. items: [Panel, prio, mode, keep] lists, changed in place (mode "brief", keep = lines kept)."""
    def cost() -> int:
        full = sum(per_panel_head + (it[3] if it[3] is not None else len(it[0].lines)) for it in items if it[2] == "full")
        brief = sum(1 for it in items if it[2] == "brief")
        return full + brief + (rule if brief and not per_panel_head else 0) + (rule * sum(1 for it in items if it[2] == "full") if not per_panel_head else 0)

    while cost() > budget:
        cand = [it for it in items if it[2] == "full" and it[1] > 0]
        if not cand:
            break
        max(cand, key=lambda it: it[1])[2] = "brief"
    while cost() > budget:
        cand = [it for it in items if it[2] == "full" and it[1] > 0 and (it[3] or len(it[0].lines)) > 3]
        if not cand:
            break
        big = max(cand, key=lambda it: it[3] or len(it[0].lines))
        big[3] = (big[3] or len(big[0].lines)) - 1


def _cut(panel: Panel, keep: int | None, lang: str) -> list[D.Line]:
    if keep is None or keep >= len(panel.lines):
        return panel.lines
    hidden = len(panel.lines) - keep + 1
    return panel.lines[:keep - 1] + [D.Line((f"{hidden} " + _t(lang, "more"), "dim"))]


def header_lines(c: Ctx, W: int, tabs: D.Line | None) -> tuple[D.Line, D.Line | None, list[D.Line]]:
    th, t, job, p = c.th, c.t, c.job, c.p
    title = D.Line(("lawlean ", "dim"), (str(job.get("stage", "")), "title"), (" ", ""))
    text, role = badge(c.status, th)
    title.add(text, role)
    rt = D.Line()
    if c.el is not None:
        rt.add(t("elapsed") + " ", "dim").add(hms(c.el))
    if c.running and c.x["range"]:
        rt.add("   " + t("ETA") + " ", "dim").add(eta_text(*c.x["range"]), "accb")
    ident, params = (c.d.get("identity") or {}), job.get("params") or {}
    items = [(t("job") + f" {job['job_id']}" if job.get("job_id") and job["job_id"] != "-" else "", ""),
             (t("run") + f" {job['run_id']}" if job.get("run_id") else "", "")]
    model = ident.get("model") or params.get("model")
    backend = ident.get("backend") or params.get("backend")
    for label, val in (("model", model), ("backend", backend), ("profile", ident.get("profile"))):
        if val:
            items.append((f"{t(label)} {val}", "acc" if label == "model" else ""))
    head = []
    if tabs is not None:
        head.append(tabs)
    if job.get("waiting_for"):
        items.append((f"waits for {', '.join(job['waiting_for'])}", "warn"))
    items = [i for i in items if i[0]]
    if items:
        head.append(items_line(items, W))
    if job.get("error"):
        head.append(D.Line((f"error: {job['error']}", "bad")))
    return title, rt, head


def screen(job: dict, log: list[str], size: tuple[int, int], th: D.Theme, now: float | None = None, lang: str = "en",
           keys: list[tuple[str, str]] = (), tabs: D.Line | None = None, extra: list[D.Section] = (),
           only: tuple[str, ...] | None = None, extra_fn: Callable[[int, int], list[D.Section]] | None = None) -> list[str]:
    """The whole dashboard for a terminal of (columns, rows). `extra` sections go below the panels (the JobView's
    progress tab); `tabs` is a line above the status (the JobView's tab bar); `only` names the panels to draw; `extra_fn(room, width)` makes sections for the lines that are left (the Live I/O tab)."""
    cols, rows = size
    now = time.time() if now is None else now
    c = Ctx(job, th, lang, now)
    W, H = max(20, cols - 1), max(6, rows - (1 if keys else 0))
    f = D.Frame(W, th)
    title, rt, head = header_lines(c, f.IW, tabs)
    f.top(title, rt if rt.segs else None)
    for ln in head:
        f.line(ln)
    log_min = min(4, H // 6) if log else 0
    wide = cols >= WIDE
    body = H - len(f) - 1 - log_min                   # lines for the panels, the bottom border taken off
    if extra:
        body -= sum(1 + len(s.lines) for s in extra)
    if wide:
        wa, wb = f.split_widths(0.58)
        built = build_panels(c, {"L": wa, "R": wb}, only)
        built = [(pn, prio, "L" if pn.key == "throughput" else side) for pn, prio, side in built]   # balance the columns
        items = [[pn, prio, "full", None, side] for pn, prio, side in built]
        left_ = [it for it in items if it[4] == "L"]
        right_ = [it for it in items if it[4] == "R"]
        for _ in range(60):
            lc = sum(1 + (it[3] or len(it[0].lines)) if it[2] == "full" else 1 for it in left_)
            rc = sum(1 + (it[3] or len(it[0].lines)) if it[2] == "full" else 1 for it in right_)
            if 1 + max(lc, rc) <= body:
                break
            side = left_ if lc >= rc else right_
            cand = [it for it in side if it[2] == "full" and it[1] > 0]
            if not cand:
                other = right_ if side is left_ else left_
                cand = [it for it in other if it[2] == "full" and it[1] > 0]
            if not cand:
                break
            max(cand, key=lambda it: it[1])[2] = "brief"
        for _ in range(40):                              # still too tall: cut the biggest table
            lc = sum(1 + (it[3] or len(it[0].lines)) if it[2] == "full" else 1 for it in left_)
            rc = sum(1 + (it[3] or len(it[0].lines)) if it[2] == "full" else 1 for it in right_)
            if 1 + max(lc, rc) <= body:
                break
            cand = [it for it in (left_ if lc >= rc else right_) if it[2] == "full" and it[1] > 0 and (it[3] or len(it[0].lines)) > 3]
            if not cand:
                break
            big = max(cand, key=lambda it: it[3] or len(it[0].lines))
            big[3] = (big[3] or len(big[0].lines)) - 1

        def column(its: list, width: int) -> D.Section:
            lines: list[D.Line] = []
            for pn, _, mode, keep, _s in its:
                if mode == "full":
                    lines.append(heading(pn.title, pn.rtitle, width, th))
                    lines += _cut(pn, keep, lang)
                else:
                    lines.append(D.Line((pn.title + " ", "title")).extend(pn.brief.segs))
            return D.Section(None, lines)
        a, b = column(left_, wa), column(right_, wb)
        if a.lines or b.lines:
            f.pair(a, b, 0.58)
    else:
        built = build_panels(c, {"L": f.IW, "R": f.IW}, only)
        order = {k: i for i, (k, *_r) in enumerate(PANELS)}
        built.sort(key=lambda b: order.get(b[0].key.rstrip("0123456789") or b[0].key, 3))
        items = [[pn, prio, "full", None] for pn, prio, _s in built]
        _fit(items, body, 1, 0)
        shown = [it for it in items if it[2] == "full"]
        for pn, _, _m, keep in shown:
            f.section(D.Section(D.Line((pn.title, "title")), _cut(pn, keep, lang), D.Line((pn.rtitle, "dim")) if pn.rtitle else None))
        short = [it for it in items if it[2] == "brief"]
        if short:
            f.section(D.Section(D.Line(("summary", "title") if lang != "ko" else ("요약", "title")),
                                [D.Line((it[0].title + " ", "title")).extend(it[0].brief.segs) for it in short]))
    for sec in extra:
        f.section(sec)
    if extra_fn is not None:
        for sec in extra_fn(max(2, H - len(f) - 1), f.IW):
            f.section(sec)
    room = H - len(f) - 2
    if log and room >= 2:
        f.section(D.Section(D.Line((_t(lang, "log"), "title")), [D.Line(x) for x in list(log)[-room:]]))
    del f.out[H - 1:]
    f.fill(H - 1)
    f.bottom()
    if keys:
        f.raw(D.keys_line(list(keys), th, W, keep=("q",)))
    return f.out


def view_job(**kw: Any) -> dict:
    """A job record for a script that draws its own dashboard (the same shape the daemon serves)."""
    return {"job_id": "-", "run_id": None, "status": "running", **kw}

