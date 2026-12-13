# SPDX-License-Identifier: Apache-2.0
"""The item ledger of the law.go.kr collection: for every item a target was asked for, what became of it.

One plain-text file per target, `<collection>/_ledger/<target>.jsonl`, one JSON row per item, sorted by item, so a
rewrite is deterministic and a git diff shows only what changed. A row holds:

  item      the cache stem (the file name without its extension; the same string the collector uses)
  status    answered   the API gave data
            no_match   the API said "no such thing" (일치하는 ... 없습니다): the item does not exist for this
                       query; stored as an answer and never asked again unless the user says so
            failed     nothing usable came back; `cause` says why
  cause     for failed: network causes (timeout, connection, http-5xx, bad-json, bad-body) may pass on a later
            run; refused, not-a-file, empty, not-json are permanent until the user retries them
  attempts  requests sent for this item over all runs (0: unknown, a gap of a cache older than the ledger)
  failures  how many of the outcomes were failures
  first     date of the first attempt ("" when unknown)
  last      date of the last attempt ("" when unknown)

An item that is not in the ledger and has no cached answer was never requested: state `not_requested`. A failed
item that later succeeds becomes `answered` and keeps `attempts`, `failures` and `first`.

Rows hold no key, host or path. Analyses read the ledger with `ledger()` and `item_state()`.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import threading
from pathlib import Path

from lawlean.llmops import lawgo

DIR = "_ledger"
ANSWERED, NO_MATCH, FAILED, NOT_REQUESTED = "answered", "no_match", "failed", "not_requested"
STATUSES = (ANSWERED, NO_MATCH, FAILED)
# a failure of these causes gives the same result every time: not retried unless asked for
PERMANENT = frozenset({"refused", "not-a-file", "empty", "not-json"})
EXTS = (".json", ".html", ".xml", ".pdf", ".hwp", ".hwpx", ".bin")
SMALL = 600                          # a "no match" answer is a few dozen bytes; larger files are not read in backfill


def today() -> str:
    return dt.date.today().isoformat()


def path_of(root: Path, target: str) -> Path:
    return Path(root) / DIR / f"{target}.jsonl"


def _row(item: str, status: str, cause: str = "", attempts: int = 0, failures: int = 0, first: str = "",
         last: str = "") -> dict:
    return {"item": item, "status": status, "cause": cause, "attempts": attempts, "failures": failures,
            "first": first, "last": last}


def read_rows(path: Path) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return rows
    for ln in text.splitlines():
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("item") and d.get("status") in STATUSES:
            rows[str(d["item"])] = _row(str(d["item"]), d["status"], str(d.get("cause", "")),
                                        int(d.get("attempts", 0) or 0), int(d.get("failures", 0) or 0),
                                        str(d.get("first", "")), str(d.get("last", "")))
    return rows


class Ledger:
    """The rows of one target, held in memory; save() rewrites the file when something changed."""

    def __init__(self, root: Path, target: str):
        self.root, self.target = Path(root), target
        self.path = path_of(root, target)
        self.exists = self.path.is_file()
        self.rows: dict[str, dict] = read_rows(self.path)
        self.dirty = False
        self.lock = threading.Lock()

    def record(self, item: str, status: str, cause: str = "", attempts: int = 1, when: str | None = None) -> None:
        when = when or today()
        with self.lock:
            r = self.rows.get(item)
            if r is None:
                r = self.rows[item] = _row(item, status, cause, 0, 0, when, when)
            r["status"], r["cause"] = status, cause if status == FAILED else ""
            r["attempts"] += attempts
            r["failures"] += status == FAILED
            r["first"] = r["first"] or when
            r["last"] = when
            self.dirty = True

    def status(self, item: str) -> str:
        r = self.rows.get(item)
        return r["status"] if r else ""

    def skips(self, item: str, retry: frozenset | set = frozenset(), older_than: int | None = None,
              on: str | None = None) -> bool:
        """True for a known permanent failure that this run does not retry. `retry`: "*" for every cause, or
        cause names. `older_than`: days; a failure last tried longer ago is retried."""
        r = self.rows.get(item)
        if not r or r["status"] != FAILED or r["cause"] not in PERMANENT:
            return False
        if "*" in retry or r["cause"] in retry:
            return False
        if older_than is not None and r["last"]:
            cutoff = (dt.date.fromisoformat(on or today()) - dt.timedelta(days=older_than)).isoformat()
            if r["last"] < cutoff:
                return False
        return True

    def save(self) -> bool:
        with self.lock:
            if not self.dirty:
                return False
            lines = [json.dumps(self.rows[k], ensure_ascii=False) for k in sorted(self.rows)]
            self.dirty = False
        if not lines and not self.path.exists():
            return False
        lawgo.write_atomic(self.path, "\n".join(lines) + ("\n" if lines else ""))
        self.exists = True
        return True

    def backfill(self, folder: str) -> int:
        """A cache older than the ledger: every cached file is an answer (a tiny one that says "no match" is
        no_match), every failure the manifest listed is failed. Attempts and dates are unknown (0 and "")."""
        n = 0
        stack = [self.root / folder]
        while stack:
            try:
                it = os.scandir(stack.pop())
            except OSError:
                continue
            with it:
                for e in it:
                    if e.is_dir(follow_symlinks=False):
                        stack.append(Path(e.path))
                        continue
                    if not e.name.endswith(EXTS):
                        continue
                    stem = e.name.rsplit(".", 1)[0]
                    if stem in self.rows:
                        continue
                    status = ANSWERED
                    if e.name.endswith(".json"):
                        try:
                            if e.stat().st_size < SMALL:           # the size comes with the directory listing
                                doc = json.loads(Path(e.path).read_text(encoding="utf-8"))
                                if isinstance(doc, dict) and lawgo.no_match(doc):
                                    status = NO_MATCH
                        except (OSError, ValueError):
                            pass
                    self.rows[stem] = _row(stem, status)
                    n += 1
        try:
            man = json.loads((self.root / "_manifests" / f"{self.target}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            man = {}
        for f in man.get("failures", []) if isinstance(man, dict) else []:
            item = str(f.get("item", "")) if isinstance(f, dict) else ""
            cause = str(f.get("cause", "")) if isinstance(f, dict) else ""
            if item and item not in self.rows:
                # an older collector reported "no match" as a failure and did not keep the answer: it is no_match
                self.rows[item] = (_row(item, NO_MATCH, "", 0, 0) if cause == "no-match"
                                   else _row(item, FAILED, cause, 0, 1))
                n += 1
        if n:
            self.dirty = True
        return n


def ledger(root: Path, target: str) -> dict[str, dict]:
    """Every row of a target: {item: row}. Empty when the target has no ledger (see Ledger.backfill)."""
    return read_rows(path_of(root, target))


def item_state(root: Path, target: str, item: str, folder: str | None = None) -> str:
    """answered | no_match | failed | not_requested. Without a ledger row, a cached file in `folder` (default: the
    target's name) counts as answered."""
    row = ledger(root, target).get(item)
    if row:
        return row["status"]
    d = Path(root) / (folder or target)
    if d.is_dir():
        for ext in EXTS:
            if any(d.rglob(item + ext)):
                return ANSWERED
    return NOT_REQUESTED
