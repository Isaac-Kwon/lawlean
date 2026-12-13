# SPDX-License-Identifier: Apache-2.0
"""The job queue, out/jobs.sqlite. All access goes through one locked connection."""
from __future__ import annotations

import json
import secrets
import sqlite3
import threading
from pathlib import Path

COLUMNS = ("job_id", "run_id", "stage", "status", "resource_class", "priority", "created_at", "started_at",
           "ended_at", "params", "scope", "base_run", "error", "idem_key", "request", "endpoint", "batch")


class Queue:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS jobs (seq INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT UNIQUE, "
            "run_id TEXT UNIQUE, stage TEXT, status TEXT, resource_class TEXT, priority INTEGER DEFAULT 0, "
            "created_at TEXT, started_at TEXT, ended_at TEXT, params TEXT, scope TEXT, base_run TEXT, error TEXT, "
            "idem_key TEXT UNIQUE, request TEXT, endpoint TEXT, batch INTEGER DEFAULT 0)")

    def close(self) -> None:
        with self.lock:
            self.db.close()

    def add(self, **job) -> str:
        job["job_id"] = "j" + secrets.token_hex(8)
        for key in ("params", "scope"):
            job[key] = json.dumps(job[key], ensure_ascii=False) if job.get(key) is not None else None
        keys = [k for k in COLUMNS if k in job]
        with self.lock:
            self.db.execute(f"INSERT INTO jobs ({', '.join(keys)}) VALUES ({', '.join('?' * len(keys))})",
                            [job[k] for k in keys])
        return job["job_id"]

    def update(self, job_id: str, **changes) -> None:
        sets = ", ".join(f"{k} = ?" for k in changes)
        with self.lock:
            self.db.execute(f"UPDATE jobs SET {sets} WHERE job_id = ?", [*changes.values(), job_id])

    def _rows(self, where: str = "", args=(), tail: str = "") -> list[dict]:
        with self.lock:
            rows = self.db.execute(f"SELECT * FROM jobs {where} {tail}", args).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            for key in ("params", "scope"):
                d[key] = json.loads(d[key]) if d[key] else None
            out.append(d)
        return out

    def get(self, job_id: str) -> dict | None:
        return next(iter(self._rows("WHERE job_id = ?", (job_id,))), None)

    def by_key(self, idem_key: str) -> dict | None:
        return next(iter(self._rows("WHERE idem_key = ?", (idem_key,))), None)

    def with_status(self, *status: str) -> list[dict]:
        """Highest priority first, then oldest."""
        return self._rows(f"WHERE status IN ({', '.join('?' * len(status))})", status, "ORDER BY priority DESC, seq")

    def page(self, status: str | None, limit: int, before: int | None) -> tuple[list[dict], int | None]:
        """Newest first; the cursor is the seq of the last row returned."""
        where, args = [], []
        if status:
            where.append("status = ?")
            args.append(status)
        if before:
            where.append("seq < ?")
            args.append(before)
        rows = self._rows("WHERE " + " AND ".join(where) if where else "", args, f"ORDER BY seq DESC LIMIT {limit + 1}")
        return rows[:limit], rows[limit - 1]["seq"] if len(rows) > limit else None
