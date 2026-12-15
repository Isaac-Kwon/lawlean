# SPDX-License-Identifier: Apache-2.0
"""The collected interpretations: 법제처 법령해석례 (`expc`), the interpretations of each ministry (`<ministry>CgmExpc`) and
the audit-office pre-consulting opinions (`baiPvcs`), read from the pinned cache files and put in one shape."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

from lawlean.corpus.ids import normalize_title

from .job import Job, law_uid, records, ymd

MOLEG = "expc"
BAI = "baiPvcs"
MINISTRY_SUFFIX = "CgmExpc"
# (title, serial, date, body) keys of each kind of answer
KEYS = {
    MOLEG: ("안건명", "법령해석례일련번호", "해석일자", "해석기관명"),
    BAI: ("의견서명", "감사원사전컨설팅의견서일련번호", "회답일자", "신청기관명"),
}
MINISTRY = ("안건명", "법령해석일련번호", "해석일자", "해석기관명")
TEXT_FIELDS = ("안건명", "질의요지", "관련법령")


@dataclass
class Interp:
    source: str                    # the cache target the answer is in
    serial: str
    path: str                      # relative to the cache
    title: str
    date: str                      # YYYYMMDD or ""
    body: str                      # the interpreting body (for the audit office: the applicant)
    case_no: str
    x: dict = field(repr=False, default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.source}:{self.serial}"

    def text(self, name: str) -> str:
        v = self.x.get(name)
        return v.strip() if isinstance(v, str) else ""


def ministry_targets(cache: Path) -> list[str]:
    """Targets of the ministries' interpretations that have answers in the cache."""
    return sorted(d.name for d in Path(cache).iterdir() if d.is_dir() and d.name.endswith(MINISTRY_SUFFIX)) \
        if Path(cache).is_dir() else []


def interp_targets(cache: Path) -> tuple[str, ...]:
    return (MOLEG, *ministry_targets(cache))


def of_target(source: str) -> str:
    return "bai" if source == BAI else "moleg" if source == MOLEG else "ministry"


def parse(source: str, path: str, doc) -> Interp | None:
    """One cached answer; None when it holds no interpretation."""
    keys = KEYS.get(source, MINISTRY)
    x = next((v for v in doc.values() if isinstance(v, dict)), None) if isinstance(doc, dict) else None
    if not x or not (x.get(keys[0]) or x.get("질의요지") or x.get("종합의견")):
        return None
    serial = str(x.get(keys[1]) or Path(path).stem).strip()
    return Interp(source, serial, path, str(x.get(keys[0]) or "").strip(), ymd(x.get(keys[2])),
                  str(x.get(keys[3]) or "").strip(), str(x.get("안건번호") or x.get("접수번호") or "").strip(), x)


def read(job: Job, targets, phase: str = "read interpretations") -> Iterator[Interp]:
    """Every interpretation of the snapshot's files of these targets, in path order."""
    want = set(targets)
    paths = [p for p in job.snapshot_paths if p.split("/")[0] in want]
    for i, rel in enumerate(paths, 1):
        try:
            doc = json.loads((job.cache / rel).read_bytes())
        except (OSError, ValueError):
            continue
        rec = parse(rel.split("/")[0], rel, doc)
        if rec is not None:
            job.tick(phase, i, len(paths), f"{rec.body} {rec.title[:60]}")
            yield rec


def load(cache: Path, path: str) -> Interp | None:
    """One answer by its cache path (for the excerpts of a result)."""
    try:
        return parse(path.split("/")[0], path, json.loads((Path(cache) / path).read_bytes()))
    except (OSError, ValueError):
        return None


def old_names(job: Job) -> dict[str, str]:
    """Normalised law title -> law id over every version the lists name (old titles included)."""
    out: dict[str, str] = {}
    for target in ("lawList", "eflawList"):
        for doc in job.cached(target, "read law titles"):
            for r in records(doc, "법령ID"):
                if r.get("법령명한글") and r.get("법령ID"):
                    out.setdefault(normalize_title(r["법령명한글"]), str(r["법령ID"]).zfill(6))
    return out


__all__ = ["Interp", "interp_targets", "ministry_targets", "read", "load", "old_names", "law_uid", "BAI", "MOLEG"]
