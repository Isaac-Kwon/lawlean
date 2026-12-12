"""Live terminal dashboard for the LLM scripts (13, 04, 14): overall progress bar, ETA, accept rate, one row per
endpoint (state, in flight, done, ok/fail, req/min, tok/s, daily use, last error) and a log pane that takes
everything the script prints (pool cooldowns, Ctrl-C notices, warnings) instead of letting it scroll.
No dependencies (plain ANSI, alternate screen). Off when stderr is not a terminal, with -q, --no-tui or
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
import re
import shutil
import sys
import threading
import time
import unicodedata
from typing import Any

from lawlean.llm import runlog

_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
ENABLED = os.environ.get("LAWLEAN_TUI", "1") != "0"


def _w(ch: str) -> int:
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def fit(s: str, width: int) -> str:
    """Cut or pad to `width` terminal columns (Korean counts double)."""
    out, n = [], 0
    for ch in s:
        k = _w(ch)
        if n + k > width:
            break
        out.append(ch)
        n += k
    return "".join(out) + " " * (width - n)


def _hms(sec: float) -> str:
    sec = int(max(0, sec))
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


class _Capture:
    """Replaces sys.stdout/sys.stderr while the dashboard runs: lines go to the log pane and, when the stream
    is log.tee_to's tee, to its log file (not to the screen)."""

    def __init__(self, under, dash: "Dash") -> None:
        self._u, self._d, self._line = under, dash, ""

    def write(self, text: str) -> int:
        for ch in _ANSI.sub("", text):
            if ch == "\r":
                self._line = ""
            elif ch == "\n":
                self._emit()
            else:
                self._line += ch
        return len(text)

    def _emit(self) -> None:
        line, self._line = self._line.rstrip(), ""
        if not line:
            return
        self._d.log(line)
        fh = getattr(self._u, "_fh", None)
        if fh is not None and not fh.closed:
            fh.write(line + "\n")
            fh.flush()

    def flush(self) -> None:
        pass

    def isatty(self) -> bool:
        return False            # keeps other progress bars from drawing over the screen

    def __getattr__(self, name):
        return getattr(self._u, name)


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
        sys.stdout, sys.stderr = _Capture(self.out, self), _Capture(self.err, self)
        self.term.write("\x1b[?1049h\x1b[?25l")      # alternate screen, hide cursor
        self.term.flush()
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
            self.term.write("\x1b[?25h\x1b[?1049l")
            self.term.flush()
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
        barw = max(10, min(50, width - 10))
        fill = int(frac * barw)
        now = "\x1b[1;36m▶ 지금: " + (note or "작업 중") + f"  (이 단계 {_hms(pel)})\x1b[0m"
        return [h1, now, "[" + "█" * fill + "░" * (barw - fill) + "]" + txt]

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
        cols, lines = shutil.get_terminal_size((120, 40))
        out = [fit(x, cols) for x in self._head_lines(cols)]
        out.append(fit("", cols))
        r = lambda t, n: " " * (n - sum(_w(c) for c in t)) + t   # noqa: E731  right-align by columns
        hdr = (fit("엔드포인트", 12) + fit("상태", 16) + fit("모델", 26) + r("진행", 5) + r("성공", 7) + r("실패", 6)
               + r("분당", 6) + r("tok/s", 7) + "  " + fit("일일", 12) + "마지막 오류")
        out.append("\x1b[1m" + fit(hdr, cols) + "\x1b[0m")
        for s in self._rows():
            infl = "-" if s.get("inflight") is None else str(s["inflight"])
            row = (fit(s["name"], 12) + fit(s["state"], 16) + fit(str(s["model"]), 26) + f"{infl:>5}{s['ok']:>7}{s['fail']:>6}"
                   f"{s['rpm']:>6}{s['tps']:>7.1f}  " + fit(str(s.get("daily", "-")), 12) + (s.get("last_error") or ""))
            color = "\x1b[32m" if s["state"].startswith("작동") else "\x1b[33m" if s["state"].startswith(("쿨다운", "대기")) else "\x1b[31m"
            out.append(color + fit(row, cols) + "\x1b[0m")
        wk = getattr(self, "workers", None)
        if wk:
            names = {"prep": "준비", "lex": "어휘 잠금", "req": "요청", "judge": "검사", "idle": "대기", "-": "-"}
            out.append(fit("", cols))
            out.append("\x1b[1m" + fit(fit("작업자", 14) + fit("단계", 10) + fit("경과", 9) + fit("조문", 22) + fit("시도", 5) + "정보", cols) + "\x1b[0m")
            ws = list(wk())     # busy workers first, the most recently started on top; idle ones at the bottom
            ws.sort(key=lambda w: (w.get("phase") in ("idle", "-", None), w.get("sec", 0)))
            for w in ws:
                sec = w.get("sec", 0)
                row = (fit(w["name"].replace("ThreadPoolExecutor-", "w"), 14) + fit(names.get(w.get("phase"), w.get("phase", "")), 10)
                       + fit(_hms(sec), 9) + fit(str(w.get("key", "")), 22) + fit(str((w.get("attempt") or 0) + 1), 5) + str(w.get("info", "")))
                color = "\x1b[31m" if sec > 900 and w.get("phase") != "idle" else "\x1b[33m" if sec > 300 and w.get("phase") != "idle" else ""
                out.append(color + fit(row, cols) + ("\x1b[0m" if color else ""))
        out.append(fit("── 로그 " + "─" * cols, cols))
        room = max(3, lines - len(out) - 1)
        with self.lock:
            tail = list(self.logs)[-room:]
        out += [fit(x, cols) for x in tail]
        out += [" " * cols] * max(0, lines - 1 - len(out))
        self.term.write("\x1b[H" + "\n".join(out[:lines - 1]) + "\x1b[J")
        self.term.flush()


def start(title: str, total: int, client: Any, intr: Any = None, sub: str = "", unit: str = "조문"):
    """The dashboard if stderr is a terminal and the TUI is on, else a no-op stand-in."""
    from lawlean.platform import log
    if not ENABLED or not getattr(log, "TUI", True) or log.LEVEL < 1 or not sys.__stderr__.isatty():
        return Null()
    return Dash(title, total, client, intr, sub, unit)
