# SPDX-License-Identifier: Apache-2.0
"""The parent law of a subordinate statute where titles repeat.

Stage 01 links a 시행령 or 시행규칙 by title, and the corpus holds several laws of one title: a statute of 1921 beside the
one in force, a repealed act beside its successor. This is the one place that chooses among namesakes; stage 01 writes
the choice, and every reader of an existing laws.jsonl applies it on loading (the file of a closed run is not edited).

Rule, for ``parent_uid`` and ``law_uid_root``:

* The newest namesake of the parent's title (in force, then latest promulgation, then most articles).
* Except for a subordinate law that is itself superseded (a later law has its own title): then the newest namesake of the
  parent promulgated no later than it. A decree of the Republic (from 1948-08-15) is not given a law from before.
* When no namesake passes that test (only the text of its latest amendment is in the corpus, which may be later than the
  old decree), it cannot be told, and the newest is kept.

A promulgation date is that of the latest amendment in the corpus, so the date test is only used for a superseded law: a
decree in force may well be older than the latest amendment of its act.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .ids import normalize_title

REPUBLIC = "1948-08-15"
KEYS = ("parent_uid", "law_uid_root")


def _title(row: dict) -> str:
    return row.get("title_norm") or normalize_title(row.get("title") or "")


def fix_parents(rows, promulgated=None) -> list[tuple[str, str, str, str]]:
    """Set ``parent_uid`` and ``law_uid_root`` of the laws.jsonl rows (in place) to the right namesake; ``rows`` must hold
    every law they name. ``promulgated``: uid -> ISO date (default: the row's). A parent that stage 02 took from law.go.kr
    (``parent_by``) is not a title match and stays. -> [(uid, key, old, new)] of what changed; a second call changes
    nothing."""
    rows = list(rows)
    by_uid = {r["uid"]: r for r in rows}
    date = promulgated or (lambda uid: str(by_uid[uid].get("promulgated") or ""))
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[_title(r)].append(r)

    def newest(group: list[dict]) -> dict:
        return sorted(group, key=lambda r: (r.get("status") == "시행", date(r["uid"]), r.get("n_articles") or 0))[-1]

    changed = []
    for r in rows:
        if r.get("parent_by"):
            continue
        mine = date(r["uid"])
        superseded = bool(mine) and any(date(o["uid"]) > mine for o in groups[_title(r)])
        for key in KEYS:
            old = by_uid.get(r.get(key) or "")
            if old is None:
                continue
            group = groups[_title(old)]
            if len(group) < 2:
                continue
            of_its_time = [p for p in group if superseded and date(p["uid"]) and date(p["uid"]) <= mine
                           and not (mine >= REPUBLIC > date(p["uid"]))]
            best = newest(of_its_time or group)["uid"]
            if best != r[key]:
                changed.append((r["uid"], key, r[key], best))
                r[key] = best
    return changed


def load_laws(path: Path) -> list[dict]:
    """The rows of a laws.jsonl with their parents chosen as above."""
    with Path(path).open(encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    fix_parents(rows)
    return rows
