# SPDX-License-Identifier: Apache-2.0
"""Live terminal dashboard for the LLM scripts (13, 04, 14): overall progress bar, ETA range, accept rate, one row per
endpoint (state, in flight, done, ok/fail, latency, req/min, tok/s, daily use, last error), one row per worker, throughput,
errors by kind, machine load, and a log pane that takes everything the script prints. The screen and the job view of the
terminal client are one drawing (lawlean/platform/dashview.py): this module only collects the model and publishes it
through lawlean/platform/progress.py (``dash`` in main.json), so a job in the daemon looks the same in `lawlean` as the
script does alone. Without a terminal (daemon jobs, -q, --no-tui, LAWLEAN_TUI=0) nothing is drawn but the model is still
published when LAWLEAN_PROGRESS is set; otherwise the scripts print their usual progress lines. Ctrl-C keeps its meaning
(lawlean/platform/interrupt.py).
LLM 스크립트 실시간 화면. 화면과 TUI 작업 화면은 같은 그림이고, 이 모듈은 모델을 모아 진행 파일로 내보낸다.

  dash = tui.start("13 sym_run", total, client, intr, sub=str(od))
  dash.update(done, ok=.., fail=.., note="..")
  dash.stop()          # before printing the final report
"""
from __future__ import annotations

import atexit
import collections
import os
import sys
import threading
import time
from pathlib import Path
from typing import Any

from lawlean.llm import runlog
from lawlean.platform import dashkit, dashview, pins, progress

ENABLED = os.environ.get("LAWLEAN_TUI", "1") != "0"


def _hms(sec: float) -> str:
    return dashview.hms(sec)


class Null:
    active = False

    def update(self, *a: Any, **k: Any) -> None:
        pass

    def log(self, msg: str) -> None:
        print(msg, file=sys.stderr, flush=True)

    def stop(self) -> None:
        pass


class Dash:
    """Collects the dashboard model of a script. `draw=False` only publishes it (a job under the daemon)."""

    def __init__(self, title: str, total: int, client: Any, intr: Any = None, sub: str = "", unit: str = "조문",
                 refresh: float = 1.0, draw: bool = True) -> None:
        self.title, self.total, self.client, self.intr, self.sub, self.unit = title, total, client, intr, sub, unit
        self.active = draw
        self.done = self.ok = self.fail = 0
        self.note = ""
        self.t0 = self.pt0 = time.time()
        self.logs: collections.deque[str] = collections.deque(maxlen=300)
        self.lock = threading.RLock()   # re-entrant: the Ctrl-C handler may print while the main thread holds it
        self.refresh = refresh
        self.identity: dict = {}        # a script may add prompt, profile ...
        self.out_dir: Path | None = None
        self.run_id = Path(sub.split("  ")[0]).name if sub else None
        self._ri = 0                    # runlog requests already counted
        self._ep: dict[str, dict] = collections.defaultdict(lambda: {"ok": 0, "fail": 0, "lat": collections.deque(maxlen=200)})
        self._recent: collections.deque = collections.deque()      # (time, endpoint, output tokens) of the last minute
        self._tok = {"in": 0, "out": 0, "cost": 0.0, "retried": 0}
        self._errs: collections.deque[str] = collections.deque(maxlen=300)
        self._events: collections.deque = collections.deque(maxlen=6000)    # (time, ok, fail) per update
        self._scan: dashkit.DiskScan | None = None
        self._stop = threading.Event()
        self.term = sys.__stderr__
        self.out, self.err = sys.stdout, sys.stderr
        self.reports = not os.environ.get(progress.PHASE_ENV)       # a parent that names the phases keeps its own progress
        self.channel = os.environ.get(progress.ENV)                # the progress directory this dashboard publishes to
        if self.reports:
            progress.phase(title, total or None, unit=unit)
        if draw:
            sys.stdout, sys.stderr = dashkit.Capture(self.out, self.log), dashkit.Capture(self.err, self.log)
            self.screen = dashkit.Dashboard(console=dashkit.Console(self.term))
            self.screen.enter()
        self.th = threading.Thread(target=self._loop, daemon=True)
        self.th.start()
        atexit.register(self.stop)
        if draw:
            try:
                from lawlean.platform import interrupt
                interrupt.ON_EXIT.append(self._restore)   # Ctrl-C x3 (os._exit) must still restore the terminal
            except Exception:  # noqa: BLE001
                pass

    # ---------------------------------------------------------------- api
    def update(self, done: int | None = None, total: int | None = None, ok: int | None = None,
               fail: int | None = None, note: str | None = None) -> None:
        with self.lock:
            if (total is not None and total != self.total) or (done is not None and done < self.done):
                self.pt0 = time.time()           # a new phase (other total or a restart from 0): its own rate/ETA
                self._events.clear()
                if total is not None and self.reports:
                    progress.phase(self.title, total or None, unit=self.unit)
            before = (self.ok, self.fail)
            if done is not None:
                self.done = done
            if total is not None:
                self.total = total
            if ok is not None:
                self.ok = ok
            if fail is not None:
                self.fail = fail
            if note is not None:
                self.note = note
            if (self.ok, self.fail) != before and self.ok >= before[0] and self.fail >= before[1]:
                self._events.append((time.time(), self.ok - before[0], self.fail - before[1]))

    def log(self, msg: str) -> None:
        with self.lock:
            self.logs.append(time.strftime("%H:%M:%S ") + msg)
        if not self.active:
            print(msg, file=self.err, flush=True)

    def _restore(self) -> None:
        if not self.active:
            return
        try:
            self.screen.leave()
        except Exception:  # noqa: BLE001
            pass

    def stop(self) -> None:
        if self._stop.is_set():
            return
        self._stop.set()
        self.th.join(timeout=3)
        self._publish(True)
        if not self.active:
            return
        self._restore()
        sys.stdout, sys.stderr = self.out, self.err
        tail = list(self.logs)[-15:]
        if tail:
            print("── 마지막 로그 ──\n" + "\n".join(tail), file=sys.stderr)
        print(self._head_lines(200)[1], file=sys.stderr, flush=True)

    # ---------------------------------------------------------------- the model
    def _loop(self) -> None:
        while not self._stop.wait(self.refresh):
            try:
                if self.active:
                    self._draw()
                self._publish()
            except Exception as e:  # noqa: BLE001  (never kill the run over drawing)
                self.log(f"[tui] {e!r}")

    def _publish(self, force: bool = False) -> None:
        if not self.reports or os.environ.get(progress.ENV) != self.channel:
            return           # another job owns the progress state now (a dashboard that was never stopped): leave it alone
        d = self._progress_doc()
        progress.update(done=d["done"], total=d["total"], ok=d["ok"], failed=d["failed"], note=d["note"], dash=d["dash"],
                        force=force)

    def _absorb(self) -> None:
        """Count the requests the run log has recorded since the last call."""
        rl = runlog._current        # noqa: SLF001
        if rl is None:
            return
        with rl.lock:
            new = rl.reqs[self._ri:]
            self._ri = len(rl.reqs)
        for r in new:
            ep = (r.get("ctx") or {}).get("endpoint", "")
            e = self._ep[ep]
            if r["ok"]:
                e["ok"] += 1
                e["lat"].append(r["latency"])
                self._tok["in"] += r["prompt"]
                self._tok["out"] += r["output"]
            else:
                e["fail"] += 1
                if r.get("error"):
                    self._errs.append(r["error"])
            self._tok["cost"] += r.get("cost") or 0.0
            self._tok["retried"] += r["attempt"] > 1
            self._recent.append((rl.t0 + r["t"], ep, r["output"] if r["ok"] else 0))

    def _rows(self) -> list[dict]:
        snap = self.client.snapshot() if hasattr(self.client, "snapshot") else [{
            "name": getattr(self.client, "name", "") or getattr(self.client, "backend", ""), "model": self.client.model,
            "state": "작동", "inflight": getattr(self.client, "inflight", None), "daily": "-",
            "last_error": getattr(self.client, "last_error", "")}]
        self._absorb()
        now = time.time()
        while self._recent and now - self._recent[0][0] > 60:
            self._recent.popleft()
        per: dict[str, dict] = collections.defaultdict(lambda: {"rpm": 0, "tok60": 0})
        for t, ep, out in self._recent:
            per[ep]["rpm"] += 1
            per[ep]["tok60"] += out
        for s in snap:
            key = s["name"] if s["name"] in self._ep or s["name"] in per else ("" if len(snap) == 1 else s["name"])
            e, p = self._ep[key], per[key]
            lat = list(e["lat"])
            for k, v in (("ok", e["ok"]), ("fail", e["fail"]), ("rpm", p["rpm"]), ("tps", p["tok60"] / 60),
                         ("p50", dashview.pct(lat, .5)), ("p95", dashview.pct(lat, .95))):
                s.setdefault(k, v)          # a snapshot may bring its own counts (e.g. batch rows)
        return snap

    def model(self) -> dict:
        """The dashboard model (docs in lawlean/platform/dashview.py), at most a few KB."""
        now = time.time()
        eps = [{k: (v if isinstance(v, (int, float)) or v is None else str(v)[:dashview.CELL]) for k, v in s.items()}
               for s in self._rows()[:dashview.MAX_ENDPOINTS]]
        wk = getattr(self, "workers", None)
        threads = [{k: (v if isinstance(v, (int, float)) else str(v)[:dashview.CELL]) for k, v in w.items()
                    if k in ("name", "phase", "sec", "key", "attempt", "info", "last")}
                   for w in list(wk() if wk else [])[:dashview.MAX_THREADS]]
        with self.lock:
            events = list(self._events)
        tok_s = sum(o for _, _, o in self._recent) / 60
        cost = self._tok["cost"]
        out_bytes = None
        if self.out_dir is not None:
            if self._scan is None:
                self._scan = dashkit.DiskScan(self.out_dir, 60.0)
            self._scan.poke()
            out_bytes = self._scan.result[0] if self._scan.result else self._scan.partial[0]
        state = ""
        if self.intr is not None and getattr(self.intr, "n", 0):
            state = ["", "Ctrl-C 1: finishing the requests in flight", "Ctrl-C 2: writing the report"][min(2, self.intr.n)]
        m: dict = {"endpoints": eps, "threads": threads, "series": dashview.series_from(events, now),
                   "tokens": {"in": self._tok["in"], "out": self._tok["out"], "tps": round(tok_s, 1),
                              "cost": round(cost, 4) if cost > 0 else None},
                   "retried": self._tok["retried"], "errors": dashview.group_errors(list(self._errs)),
                   "load": dashview.machine(), "identity": {**self._identity(), "out_bytes": out_bytes}, "state": state}
        return m

    def _identity(self) -> dict:
        if not hasattr(self, "_ident"):
            ident: dict = {"model": str(getattr(self.client, "model", "") or ""),
                           "backend": str(getattr(self.client, "backend", "") or "")}
            try:
                ident["corpus"] = {k: v[:8] for k, v in pins.pinned().items()}
            except Exception:  # noqa: BLE001
                pass
            self._ident = ident
        return {**self._ident, **self.identity}

    # ---------------------------------------------------------------- drawing
    def _progress_doc(self) -> dict:
        with self.lock:
            done, total, ok, fail, note = self.done, self.total, self.ok, self.fail, self.note
        pel = time.time() - self.pt0
        rate = done / (pel / 60) if pel > 0 else 0.0
        ex = getattr(self, "extra", None)
        return {"phase": self.title, "unit": self.unit, "done": done, "total": total, "ok": ok, "failed": fail,
                "note": (note or "작업 중") + (f"  ·  {ex()}" if ex else ""), "rate": round(rate, 1), "dash": self.model()}

    def job(self) -> dict:
        iso = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(self.t0))
        iso = iso[:-2] + ":" + iso[-2:] if iso[-5:-4] in "+-" else iso
        return dashview.view_job(stage=self.title, run_id=self.run_id, started_at=iso, progress=self._progress_doc())

    def _head_lines(self, width: int) -> list[str]:
        """Title, current step and bar as text: printed once more after the screen is gone."""
        p = self._progress_doc()
        frac = p["done"] / p["total"] if p["total"] else 0
        barw = max(10, min(50, width - 10))
        fill = int(frac * barw)
        h1 = f"lawlean {self.title}  {self.sub}  {time.strftime('%H:%M:%S')}  경과 {_hms(time.time() - self.t0)}"
        acc = f"수락 {p['ok']} 실패 {p['failed']} ({p['ok'] / max(1, p['ok'] + p['failed']):.0%})" if p["ok"] + p["failed"] else ""
        txt = f" {p['done']:,}/{p['total']:,} ({frac:.1%}) · {acc} · {p['rate']:,.1f}/분"
        return [h1, "\x1b[1;36m▶ 지금: " + p["note"] + "\x1b[0m", "[" + "█" * fill + "░" * (barw - fill) + "]" + txt]

    def _draw(self) -> None:
        self.screen.draw(self._screen_lines(self.screen.size(), self.screen.theme()))

    def _screen_lines(self, size: tuple[int, int], th: dashkit.Theme) -> list[str]:
        with self.lock:
            log = list(self.logs)
        job = self.job()
        return dashview.screen(job, log, size, th, lang="ko")


def start(title: str, total: int, client: Any, intr: Any = None, sub: str = "", unit: str = "조문"):
    """The dashboard if stderr is a terminal and the TUI is on; else, when the job reports progress to the daemon, a
    dashboard that only publishes its model; else a no-op stand-in."""
    from lawlean.platform import log
    draw = ENABLED and getattr(log, "TUI", True) and log.LEVEL >= 1 and sys.__stderr__.isatty()
    run = Path(sub.split("  ")[0]) if sub else None
    if not os.environ.get(progress.ENV) and run is not None and (run / "manifest.json").is_file():
        os.environ[progress.ENV] = str(run / "progress")      # a run directory: `lawlean --attach` reads it from there
    if not draw and not os.environ.get(progress.ENV):
        return Null()
    return Dash(title, total, client, intr, sub, unit, draw=draw)
