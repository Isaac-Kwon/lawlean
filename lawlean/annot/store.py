# SPDX-License-Identifier: Apache-2.0
"""The JSONL annotation store: one `records.jsonl` in an `annot_import` run (or any path). Small, stable reading and writing API."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Iterable, Iterator

from lawlean.annot import record
from lawlean.platform import atomicio

RECORDS = "records.jsonl"
STAGE = "annot_import"


def read_records(path: Path) -> Iterator[dict]:
    """Records of a run directory or of a records file."""
    path = Path(path)
    if path.is_dir():
        path = path / RECORDS
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def write_records(path: Path, records: Iterable[dict], validate: bool = True) -> int:
    """Write records (validated, atomically) to a records file; returns the count. ValueError on the first invalid record
    or on a repeated id."""
    rows, seen = [], set()
    for r in records:
        if validate:
            bad = record.validate(r)
            if bad:
                raise ValueError(f"record {r.get('id')}: {'; '.join(bad[:3])}")
        if r["id"] in seen:
            raise ValueError(f"record id repeated: {r['id']}")
        seen.add(r["id"])
        rows.append(r)
    atomicio.write_jsonl(Path(path), rows)
    return len(rows)


def latest_run(workspace: Path) -> Path | None:
    """The newest successful `annot_import` run under <workspace>/out/runs."""
    for d in sorted((Path(workspace) / "out" / "runs").glob(f"*-{STAGE}-*"), reverse=True):
        try:
            m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if m.get("status") == "succeeded" and (d / RECORDS).is_file():
            return d
    return None


class AnnotStore:
    """All records of one store in memory. Two labellings of one span are two records with the same key."""

    def __init__(self, records: list[dict]) -> None:
        self.records = records
        self._uid: dict[str, list[dict]] | None = None

    @classmethod
    def open(cls, path: Path) -> "AnnotStore":
        return cls(list(read_records(path)))

    def __len__(self) -> int:
        return len(self.records)

    def __iter__(self) -> Iterator[dict]:
        return iter(self.records)

    def by_uid(self, uid: str) -> list[dict]:
        if self._uid is None:
            self._uid = defaultdict(list)
            for r in self.records:
                self._uid[r["uid"]].append(r)
        return self._uid.get(uid, [])

    def by_key(self) -> dict[tuple, list[dict]]:
        """(uid, start, end, text_sha256) -> the records of that span."""
        out: dict[tuple, list[dict]] = defaultdict(list)
        for r in self.records:
            out[record.key_of(r)].append(r)
        return dict(out)
