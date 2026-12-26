# SPDX-License-Identifier: Apache-2.0
"""Idempotency keys of submits the daemon has not answered, shared by the TUI and the CLI.

A submit carries a key that stays with its host and request until the daemon answers it (as the web client does), so
repeating a submit whose answer was lost gives the job or plan already queued, not a second one. The keys are kept in
``<out>/submit_keys.json``, so the repeat is safe after a restart too, and from the other of the two programs. The file
holds a hash of each request, not the request. A key older than ``KEEP`` is dropped: the same command given that much
later is taken as a new one."""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from lawlean.platform import runs

from . import client as daemon_client

FILE = "submit_keys.json"
KEEP = 7 * 24 * 3600          # seconds


class SubmitKeys:
    def __init__(self, out: Path):
        self.path = Path(out) / FILE
        self._unsaved: dict[str, dict] = {}      # used when the file cannot be written: safe until this process ends

    @staticmethod
    def _id(host: str, request) -> str:
        return hashlib.sha256(json.dumps([host, request], sort_keys=True).encode("utf-8")).hexdigest()

    def _read(self) -> dict[str, dict]:
        try:
            doc = json.loads(self.path.read_text(encoding="utf-8"))
            kept = {k: v for k, v in doc.items() if time.time() - v["at"] < KEEP and isinstance(v["key"], str)}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            kept = {}
        return {**kept, **self._unsaved}

    @contextmanager
    def _entries(self):
        """The entries, to read and change, while no other process does."""
        lock = runs.Lock(self.path.with_suffix(".lock"))
        try:
            for _ in range(100):               # another process holds it for the time of one small write
                if lock.acquire():
                    break
                time.sleep(0.02)
        except OSError:
            pass
        try:
            entries = self._read()
            before = dict(entries)
            yield entries
            if entries != before:
                try:
                    runs.atomic_write(self.path, json.dumps(entries) + "\n", mode=0o600)
                    self._unsaved = {}
                except OSError:
                    self._unsaved = entries
        finally:
            lock.release()

    def key(self, host: str, request) -> str:
        with self._entries() as entries:
            return entries.setdefault(self._id(host, request), {"key": uuid.uuid4().hex, "at": time.time()})["key"]

    def forget(self, host: str, *requests) -> None:
        with self._entries() as entries:
            for request in requests:
                entries.pop(self._id(host, request), None)
                self._unsaved.pop(self._id(host, request), None)

    def pending(self) -> int:
        """How many submits have no answer yet."""
        return len(self._read())


def send(client, keys: SubmitKeys, host: str, path: str, bodies: list, stop_when_refused: bool = False) -> list[tuple]:
    """POST each body with its key; -> [(body, answer, error)] for those that were sent. Nothing more is sent once an
    answer is lost. The keys are forgotten when the whole list is answered; while one answer is lost, those of the
    queued ones are kept as well, so that sending the same list again queues none of it twice."""
    done: list[tuple] = []
    for body in bodies:
        headers = {"Idempotency-Key": keys.key(host, body)}
        try:
            done.append((body, client.post(path, body, headers), None))
        except daemon_client.Unreachable as e:
            done.append((body, None, e))
            break
        except daemon_client.DaemonError as e:
            done.append((body, None, e))
            if stop_when_refused:
                break
    lost = any(isinstance(e, daemon_client.Unreachable) for _, _, e in done)
    keys.forget(host, *[body for body, _, error in done
                        if not lost or (error is not None and not isinstance(error, daemon_client.Unreachable))])
    return done
