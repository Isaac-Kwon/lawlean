# SPDX-License-Identifier: Apache-2.0
"""The stall watchdog ends: on stop(), when no work is left, and its C-level timer on disarm()."""
import faulthandler
import threading

from lawlean.platform import watchdog


class Client:
    inflight = 0


def test_stop_ends_the_thread(tmp_path):
    th = watchdog.start(tmp_path, Client(), pending=lambda: 1)
    assert th.is_alive()
    th.stop()
    assert not th.is_alive()


def test_ends_by_itself_when_no_work_is_left(tmp_path):
    th = watchdog.start(tmp_path, Client(), pending=lambda: 0, tick=0.01)
    th.join(timeout=30)
    assert not th.is_alive()
    assert not list(tmp_path.glob("stall_*.txt"))


def test_a_stall_is_still_dumped(tmp_path):
    second = threading.Event()
    calls = []

    def pending() -> int:
        calls.append(1)
        if len(calls) > 1:                    # the first round, with its dump, is over
            second.set()
        return 3

    th = watchdog.start(tmp_path, Client(), pending=pending, idle=0, tick=0.01)
    assert second.wait(timeout=30)
    th.stop()
    [p] = tmp_path.glob("stall_*.txt")
    assert "Thread" in p.read_text(encoding="utf-8")


def test_kick_after_disarm_does_not_arm_again(tmp_path, monkeypatch):
    armed = []
    monkeypatch.setattr(faulthandler, "dump_traceback_later", lambda *a, **k: armed.append(a))
    watchdog.arm(tmp_path, 300)
    watchdog.kick()
    assert len(armed) == 2
    watchdog.disarm()
    watchdog.kick()
    assert len(armed) == 2
