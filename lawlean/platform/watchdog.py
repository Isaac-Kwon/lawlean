# SPDX-License-Identifier: Apache-2.0
"""Stall watchdog for the threaded LLM scripts: when no request has been in flight for `idle` seconds while work
is still pending, write every thread's stack (faulthandler), the pool state and what the workers are doing to
<dir>/stall_<time>.txt, and say so in the log. Repeats at most every 5 minutes while the stall lasts.
요청이 하나도 나가지 않는 상태가 이어지면 스레드 스택과 풀 상태를 파일로 남긴다 (멈춤 원인 진단용).

  phases = watchdog.Phases()                   # with phases.on("req"): ... around each step of a worker
  watchdog.start(out_dir, client, phases, pending=lambda: n_not_done)
"""
from __future__ import annotations

import collections
import faulthandler
import json
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable


class Phases:
    """Counts how many workers are in each step (lexicon lock, request, validation, …)."""

    def __init__(self) -> None:
        self.c: collections.Counter = collections.Counter()
        self.lock = threading.Lock()
        self.w: dict[str, dict] = {}       # thread name → {phase, key, try, since, info}

    def job(self, key: str = "", attempt: int = 0, info: str = "") -> None:
        """What this worker thread is working on (shown per worker in the TUI)."""
        with self.lock:
            st = self.w.setdefault(threading.current_thread().name, {"phase": "-", "since": time.time()})
            st.update(key=key, attempt=attempt, info=info)

    def done(self, result: str) -> None:
        """What this worker thread finished last (shown in the dashboard)."""
        with self.lock:
            self.w.setdefault(threading.current_thread().name, {"phase": "-", "since": time.time()})["last"] = result

    def on(self, name: str):
        ph = self

        class _Ctx:
            def __enter__(self):
                with ph.lock:
                    ph.c[name] += 1
                    st = ph.w.setdefault(threading.current_thread().name, {"key": "", "attempt": 0, "info": ""})
                    st["phase"], st["since"] = name, time.time()

            def __exit__(self, *exc):
                with ph.lock:
                    ph.c[name] -= 1
                    st = ph.w.get(threading.current_thread().name)
                    if st is not None:
                        st["phase"], st["since"] = "idle", time.time()
        return _Ctx()

    def workers(self) -> list[dict]:
        now = time.time()
        with self.lock:
            return [dict(v, name=k, sec=now - v.get("since", now)) for k, v in sorted(self.w.items())]

    def snapshot(self) -> dict:
        with self.lock:
            return {k: v for k, v in self.c.items() if v}

    def text(self) -> str:
        s = self.snapshot()
        names = {"prep": "준비", "lex": "어휘 잠금", "req": "요청", "judge": "검사", "wait": "대기"}
        return ", ".join(f"{names.get(k, k)} {v}" for k, v in s.items()) or "없음"


def inflight(client: Any) -> int:
    if hasattr(client, "eps"):
        return sum(e.inflight for e in client.eps)
    return int(getattr(client, "inflight", 0) or 0)


def start(d: Path, client: Any, phases: Phases | None = None, pending: Callable[[], int] | None = None,
          idle: float = 90, every: float = 300) -> threading.Thread:
    d = Path(d)

    def loop() -> None:
        since, last_dump = None, 0.0
        while True:
            time.sleep(10)
            try:
                busy = inflight(client) > 0
                left = pending() if pending else 1
                now = time.time()
                if busy or not left:
                    since = None
                    continue
                since = since or now
                if now - since < idle or now - last_dump < every:
                    continue
                last_dump = now
                p = d / f"stall_{time.strftime('%Y%m%d_%H%M%S')}.txt"
                with p.open("w", encoding="utf-8") as fh:
                    fh.write(f"# 요청 0건이 {now - since:.0f}초째, 남은 일 {left}\n")
                    if phases:
                        fh.write(f"# 작업자 단계: {phases.text()}\n")
                    if hasattr(client, "snapshot"):
                        fh.write("# 엔드포인트\n" + json.dumps(client.snapshot(), ensure_ascii=False, indent=1) + "\n")
                    fh.write("# 스레드 스택\n")
                    fh.flush()
                    faulthandler.dump_traceback(file=fh, all_threads=True)
                print(f"[watchdog] 요청 0건 {now - since:.0f}초 · 작업자 {phases.text() if phases else '?'} → {p}",
                      file=sys.stderr, flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"[watchdog] {e!r}", file=sys.stderr)

    th = threading.Thread(target=loop, daemon=True, name="watchdog")
    th.start()
    return th


# ---------------------------------------------------------------- C-level dumps (work even if a thread holds the GIL)
_fh = None
_secs = 0


def arm(d: Path, seconds: int = 300) -> Path:
    """Dump every thread's stack to <d>/stall_traces.txt when nothing calls kick() for `seconds`, again every
    `seconds` while it lasts; `kill -USR1 <pid>` dumps at once. faulthandler does this from C, so it also catches
    a thread stuck inside a regex or C call that holds the GIL (then even the screen stops updating).
    kick() 가 `seconds` 동안 불리지 않으면 스택을 파일에 남긴다. kill -USR1 <pid> 로 즉시 덤프."""
    global _fh, _secs
    import os
    import signal
    p = Path(d) / "stall_traces.txt"
    _fh = p.open("a", encoding="utf-8")
    _fh.write(f"\n===== pid {os.getpid()} 시작 {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
    _fh.flush()
    _secs = seconds
    if hasattr(signal, "SIGUSR1"):
        faulthandler.register(signal.SIGUSR1, file=_fh, all_threads=True)
    faulthandler.dump_traceback_later(seconds, repeat=True, file=_fh)
    return p


def kick() -> None:
    """Progress was made: restart the countdown."""
    if _fh is not None:
        faulthandler.dump_traceback_later(_secs, repeat=True, file=_fh)


def disarm() -> None:
    if _fh is not None:
        faulthandler.cancel_dump_traceback_later()
