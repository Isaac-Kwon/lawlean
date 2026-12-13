# SPDX-License-Identifier: Apache-2.0
"""Ctrl-C for the multithreaded LLM scripts: 1st press = no new requests, wait for in-flight ones;
2nd = stop waiting and write the report now; 3rd = exit at once (even mid-report).
Ctrl-C 1번: 새 요청 안 함·진행 중인 요청 마저 / 2번: 기다리지 않고 바로 보고서 / 3번: 즉시 종료.

  intr = interrupt.install()
  for f in interrupt.completed(futs, intr): ...       # instead of as_completed (polls, so presses are seen)
  interrupt.shutdown(ex, intr)                         # instead of ex.shutdown / leaving `with`
  ... write report ...
  interrupt.exit_if_abandoned(intr)                    # skip joining abandoned worker threads
"""
from __future__ import annotations

import os
import signal
import sys
import threading
from concurrent.futures import FIRST_COMPLETED, Future, wait
from typing import Iterable, Iterator


ON_EXIT: list = []      # callbacks run before os._exit (e.g. the TUI restores the terminal)


def _hard_exit(code: int) -> None:
    for fn in ON_EXIT:
        try:
            fn()
        except Exception:  # noqa: BLE001
            pass
    os._exit(code)


class Interrupt:
    def __init__(self) -> None:
        self.n = 0
        self.stop = threading.Event()      # no new work
        self.abandon = threading.Event()   # stop waiting for in-flight work

    def __call__(self, sig, frame) -> None:  # noqa: ARG002
        self.n += 1
        if self.n == 1:
            self.stop.set()
            print("\n[Ctrl-C 1] 새 요청 중단, 진행 중인 요청을 마치는 중 — 한 번 더: 바로 보고서, 두 번 더: 즉시 종료",
                  file=sys.stderr, flush=True)
        elif self.n == 2:
            self.abandon.set()
            print("\n[Ctrl-C 2] 기다리지 않고 지금 상태로 보고서를 씀 — 한 번 더: 즉시 종료", file=sys.stderr, flush=True)
        else:
            print("\n[Ctrl-C 3] 즉시 종료", file=sys.stderr, flush=True)
            _hard_exit(130)


def install() -> Interrupt:
    intr = Interrupt()
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGINT, intr)
    return intr


def completed(futs: Iterable[Future], intr: Interrupt, poll: float = 0.5) -> Iterator[Future]:
    """Like as_completed, but returns control every `poll` s so Ctrl-C presses take effect; after the 1st press
    not-yet-started futures are cancelled, after the 2nd it stops yielding."""
    pending = set(futs)
    cancelled = False
    while pending and not intr.abandon.is_set():
        if intr.stop.is_set() and not cancelled:
            for f in pending:
                f.cancel()
            cancelled = True
        done, pending = wait(pending, timeout=poll, return_when=FIRST_COMPLETED)
        for f in done:
            if not f.cancelled():
                yield f


def shutdown(ex, intr: Interrupt) -> None:
    ex.shutdown(wait=not intr.abandon.is_set(), cancel_futures=True)


def exit_if_abandoned(intr: Interrupt, code: int = 130) -> None:
    """After the report: if in-flight work was abandoned, exit without joining the worker threads."""
    if intr.abandon.is_set():
        sys.stdout.flush()
        sys.stderr.flush()
        _hard_exit(code)
