# SPDX-License-Identifier: Apache-2.0
"""Live terminal dashboard for the LLM scripts (13, 04, 14): overall progress bar, ETA, accept rate, one row per
endpoint (state, in flight, done, ok/fail, req/min, tok/s, daily use, last error) and a log pane that takes
everything the script prints (pool cooldowns, Ctrl-C notices, warnings) instead of letting it scroll.
Drawn with lawlean/platform/dashkit.py (standard library). Off when stderr is not a terminal, with -q, --no-tui or
LAWLEAN_TUI=0; then the scripts print their usual progress lines. Ctrl-C keeps its meaning (lawlean/platform/interrupt.py).
LLM 스크립트 실시간 화면: 전체 진행 막대, 엔드포인트별 상태, 로그 창. 터미널이 아니면 기존 줄 출력.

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
from typing import Any

from lawlean.llm import runlog
from lawlean.platform import dashkit

ENABLED = os.environ.get("LAWLEAN_TUI", "1") != "0"
PHASES = {"prep": "준비", "lex": "어휘 잠금", "req": "요청", "judge": "검사", "idle": "대기", "-": "-"}


def _hms(sec: float) -> str:
    sec = int(max(0, sec))
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


class Null:
    active = False

    def update(self, *a: Any, **k: Any) -> None:
        pass

    def log(self, msg: str) -> None:
        print(msg, file=sys.stderr, flush=True)

    def stop(self) -> None:
        pass


class Dash:
    active = True

    def __init__(self, title: str, total: int, client: Any, intr: Any = None, sub: str = "", unit: str = "조문",
                 refresh: float = 1.0) -> None:
        self.title, self.total, self.client, self.intr, self.sub, self.unit = title, total, client, intr, sub, unit
        self.done = self.ok = self.fail = 0
        self.note = ""
        self.t0 = time.time()
        self.logs: collections.deque[str] = collections.deque(maxlen=300)
        self.lock = threading.RLock()   # re-entrant: the Ctrl-C handler may print while the main thread holds it
        self.refresh = refresh
        self._stop = threading.Event()
        self.term = sys.__stderr__
        self.out, self.err = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = dashkit.Capture(self.out, self.log), dashkit.Capture(self.err, self.log)
        self.screen = dashkit.Dashboard(console=dashkit.Console(self.term))
        self.screen.enter()
        self.th = threading.Thread(target=self._loop, daemon=True)
        self.th.start()
        atexit.register(self.stop)
        try:
            from lawlean.platform import interrupt
            interrupt.ON_EXIT.append(self._restore)   # Ctrl-C ×3 (os._exit) must still restore the terminal
        except Exception:  # noqa: BLE001
            pass

    # ---------------------------------------------------------------- api
    def update(self, done: int | None = None, total: int | None = None, ok: int | None = None,
               fail: int | None = None, note: str | None = None) -> None:
        with self.lock:
            if (total is not None and total != self.total) or (done is not None and done < self.done):
                self.pt0 = time.time()           # a new phase (other total or a restart from 0): its own rate/ETA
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

    def log(self, msg: str) -> None:
        with self.lock:
            self.logs.append(time.strftime("%H:%M:%S ") + msg)

    def _restore(self) -> None:
        try:
            self.screen.leave()
        except Exception:  # noqa: BLE001
            pass

    def stop(self) -> None:
        if self._stop.is_set():
            return
        self._stop.set()
        self.th.join(timeout=3)
        self._restore()
        sys.stdout, sys.stderr = self.out, self.err
        tail = list(self.logs)[-15:]
        if tail:
            print("── 마지막 로그 ──\n" + "\n".join(tail), file=sys.stderr)
        print(self._head_lines(200)[1], file=sys.stderr, flush=True)

    # ---------------------------------------------------------------- drawing
    def _loop(self) -> None:
        while not self._stop.wait(self.refresh):
            try:
                self._draw()
            except Exception as e:  # noqa: BLE001  (never kill the run over drawing)
                self.log(f"[tui] {e!r}")

    def _head_lines(self, width: int) -> list[str]:
        """Title, current step and bar as text: printed once more after the screen is gone."""
        h1, now, frac, txt = self._status()
        barw = max(10, min(50, width - 10))
        fill = int(frac * barw)
        return [h1, "\x1b[1;36m" + now + "\x1b[0m", "[" + "█" * fill + "░" * (barw - fill) + "]" + txt]

    def _status(self) -> tuple[str, str, float, str]:
        el = time.time() - self.t0
        with self.lock:
            done, total, ok, fail, note = self.done, self.total, self.ok, self.fail, self.note
        state = ""
        if self.intr is not None and getattr(self.intr, "n", 0):
            state = ["", "  [Ctrl-C 1: 진행 중 요청 마무리 중]", "  [Ctrl-C 2: 보고서 쓰는 중]"][min(2, self.intr.n)]
        h1 = f"lawlean {self.title}  {self.sub}  {time.strftime('%H:%M:%S')}  경과 {_hms(el)}{state}"
        frac = done / total if total else 0
        pel = time.time() - getattr(self, "pt0", self.t0)
        rate = done / (pel / 60) if pel > 0 else 0
        eta = (total - done) / rate * 60 if rate > 0 else 0
        acc = f"수락 {ok} 실패 {fail} ({ok / max(1, ok + fail):.0%})" if ok + fail else ""
        txt = f" {done:,}/{total:,} ({frac:.1%}) · {acc} · {rate:,.1f}/분 · 이 단계 남은 예상 {_hms(eta)}"
        ex = getattr(self, "extra", None)
        if ex:
            h1 += f"  ·  {ex()}"
        return h1, f"▶ 지금: {note or '작업 중'}  (이 단계 {_hms(pel)})", frac, txt

    def _rows(self) -> list[dict]:
        snap = self.client.snapshot() if hasattr(self.client, "snapshot") else [{
            "name": getattr(self.client, "name", "") or getattr(self.client, "backend", ""), "model": self.client.model,
            "state": "작동", "inflight": getattr(self.client, "inflight", None), "daily": "-",
            "last_error": getattr(self.client, "last_error", "")}]
        rl = runlog._current        # noqa: SLF001
        now = time.time()
        per: dict[str, dict] = collections.defaultdict(lambda: {"ok": 0, "fail": 0, "rpm": 0, "tok60": 0})
        if rl is not None:
            with rl.lock:
                reqs = list(rl.reqs)
            t_now = now - rl.t0
            for r in reqs:
                p = per[(r.get("ctx") or {}).get("endpoint", "")]
                p["ok" if r["ok"] else "fail"] += 1
                if t_now - r["t"] <= 60:
                    p["rpm"] += 1
                    p["tok60"] += r["output"] if r["ok"] else 0
        for s in snap:
            p = per.get(s["name"]) or (per.get("") if len(snap) == 1 else None) or {"ok": 0, "fail": 0, "rpm": 0, "tok60": 0}
            for k, v in (("ok", p["ok"]), ("fail", p["fail"]), ("rpm", p["rpm"]), ("tps", p["tok60"] / 60)):
                s.setdefault(k, v)          # a snapshot may bring its own counts (e.g. batch rows)
        return snap

    def _draw(self) -> None:
        self.screen.draw(self._screen_lines(self.screen.size(), self.screen.theme()))

    def _screen_lines(self, size: tuple[int, int], th: dashkit.Theme) -> list[str]:
        C, L, S = dashkit.Col, dashkit.Line, dashkit.Section
        width = size[0] - 5
        h1, now, _, txt = self._status()
        with self.lock:
            done, total = self.done, self.total
        head = [L((now, "accb")), dashkit.progress_line(done, total, width, th, txt.strip())]
        rows, roles = [], []
        for s in self._rows():
            infl = "-" if s.get("inflight") is None else str(s["inflight"])
            rows.append({"name": s["name"], "state": s["state"], "model": str(s["model"]), "infl": infl,
                         "ok": str(s["ok"]), "fail": str(s["fail"]), "rpm": str(s["rpm"]), "tps": f"{s['tps']:.1f}",
                         "daily": str(s.get("daily", "-")), "err": s.get("last_error") or ""})
            roles.append("ok" if s["state"].startswith("작동") else
                         "warn" if s["state"].startswith(("쿨다운", "대기")) else "bad")
        cols = [C("name", "엔드포인트", "l"), C("state", "상태", "l"), C("model", "모델", "l", 3, (8, 26)),
                C("infl", "진행", prio=2), C("ok", "성공"), C("fail", "실패"), C("rpm", "분당", prio=4),
                C("tps", "tok/s", prio=5), C("daily", "일일", "l", 6), C("err", "마지막 오류", "l", 1, (6, 80))]
        tables = [dashkit.table_section("엔드포인트", cols, rows, th, width, roles)] if rows else []
        wk = getattr(self, "workers", None)
        if wk:
            ws = list(wk())     # busy workers first, the most recently started on top; idle ones at the bottom
            ws.sort(key=lambda w: (w.get("phase") in ("idle", "-", None), w.get("sec", 0)))
            rows, roles = [], []
            for w in ws:
                sec, busy = w.get("sec", 0), w.get("phase") != "idle"
                rows.append({"name": w["name"].replace("ThreadPoolExecutor-", "w"),
                             "phase": PHASES.get(w.get("phase"), w.get("phase") or ""), "sec": _hms(sec),
                             "key": str(w.get("key", "")), "try": str((w.get("attempt") or 0) + 1),
                             "info": str(w.get("info", ""))})
                roles.append("bad" if sec > 900 and busy else "warn" if sec > 300 and busy else "")
            cols = [C("name", "작업자", "l"), C("phase", "단계", "l"), C("sec", "경과"), C("key", "조문", "l", 0, (6, 22)),
                    C("try", "시도", prio=2), C("info", "정보", "l", 1, (4, 80))]
            tables.append(dashkit.table_section("작업자", cols, rows, th, width, roles))
        with self.lock:
            log = list(self.logs)
        return dashkit.batch_screen(size, th, L((h1, "title")), head, tables, log)


def start(title: str, total: int, client: Any, intr: Any = None, sub: str = "", unit: str = "조문"):
    """The dashboard if stderr is a terminal and the TUI is on, else a no-op stand-in."""
    from lawlean.platform import log
    if not ENABLED or not getattr(log, "TUI", True) or log.LEVEL < 1 or not sys.__stderr__.isatty():
        return Null()
    return Dash(title, total, client, intr, sub, unit)
