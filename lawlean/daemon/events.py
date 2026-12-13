# SPDX-License-Identifier: Apache-2.0
"""Job events for /v1/events: numbered per daemon start (epoch), with a replay buffer."""
from __future__ import annotations

import collections
import secrets
import threading

from lawlean.platform import runs

BUFFER = 2000


class Hub:
    def __init__(self, size: int = BUFFER):
        self.epoch = secrets.token_hex(8)
        self.lock = threading.Lock()
        self.buffer: collections.deque[dict] = collections.deque(maxlen=size)
        self.seq = 0
        self.listeners: set = set()          # callables taking one event; must not block

    def publish(self, type_: str, data: dict, job_id: str | None = None) -> None:
        with self.lock:
            self.seq += 1
            ev = {"epoch": self.epoch, "seq": self.seq, "type": type_, "time": runs.now(), "data": data}
            if job_id:
                ev["job_id"] = job_id
            self.buffer.append(ev)
            for fn in list(self.listeners):
                try:
                    fn(ev)
                except RuntimeError:         # the listener's event loop is closing
                    self.listeners.discard(fn)

    def subscribe(self, fn, epoch: str | None, since: int | None) -> tuple[list[dict], bool, int]:
        """Register `fn`. -> (events to replay, whether the client must reload instead, current seq)."""
        with self.lock:
            self.listeners.add(fn)
            if since is None:
                return [], False, self.seq
            oldest = self.buffer[0]["seq"] if self.buffer else self.seq + 1
            if epoch != self.epoch or since > self.seq or since < oldest - 1:
                return [], True, self.seq
            return [e for e in self.buffer if e["seq"] > since], False, self.seq

    def unsubscribe(self, fn) -> None:
        with self.lock:
            self.listeners.discard(fn)
