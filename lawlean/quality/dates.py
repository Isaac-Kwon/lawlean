# SPDX-License-Identifier: Apache-2.0
"""Date table of the pinned corpus snapshot and a date-based "as of D" view (PLAN §0.8, Q1.1).

Files are read from git objects at the pinned commit (not from the working tree), so a moved checkout cannot
change the table. Dates come from each file's frontmatter, never from git history: the corpus clones are shallow. Values are
kept as written (pre-1970 dates stay; nothing collapses to 1970-01-01); `*_iso` fields hold the normalized
YYYY-MM-DD form or None. admrule-kr and ordinance-kr replace some pre-1970 dates with 1970-01-01 and keep the
original in `<key>원문` (flag `<key>보정`); the original is used and the record is marked `date_restored`.
The placeholder 9999-12-31 (no effective date) gives effective_iso None.

Only the pinned snapshot exists, so "as of D" classifies the snapshot version of each document:
  in_force          promulgated <= D and effective <= D
  pending           promulgated <= D < effective (promulgated, not yet in force; the text in force at D,
                    if any, is an older version that is not available)
  unavailable       promulgated > D (this text did not exist at D; older versions are not available)
  repealed          in force by date but the frontmatter status says 폐지
  unknown           no usable date
For every status other than in_force, `older_version_available` is False: the adapter never guesses a prior text.

Stages use `LawDates` instead of git-date reads; `open_history` stands in for history.History and reports
"history unavailable" on a shallow clone instead of failing.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import threading
from pathlib import Path
from typing import Any, Iterable, Iterator

import yaml

from .runio import git

Loader = getattr(yaml, "CBaseLoader", yaml.BaseLoader)  # every scalar stays a string, as written
RE_DATE = re.compile(r"^(\d{4})\D?(\d{1,2})\D?(\d{1,2})\.?$")

# corpus name → (repo directory, id key, serial key, number key, title key, uid prefix)
CORPUS_SPECS = {
    "law": ("legalize-kr", "법령ID", "법령MST", "공포번호", "제목", "L"),
    "admrule": ("admrule-kr", "행정규칙ID", "행정규칙일련번호", "발령번호", "행정규칙명", "R"),
    "ordinance": ("ordinance-kr", "자치법규ID", "자치법규일련번호", "공포번호", "자치법규명", "O"),
}


def iso_date(value: Any) -> str | None:
    m = RE_DATE.match(str(value or "").strip())
    if not m:
        return None
    try:
        return dt.date(*map(int, m.groups())).isoformat()
    except ValueError:
        return None


def frontmatter(text: str) -> dict[str, Any]:
    """The YAML frontmatter block only (up to the closing '---')."""
    text = text.lstrip("\ufeff")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    return (yaml.load(text[3:end], Loader=Loader) or {}) if end != -1 else {}


def blobs(repo: Path, commit: str, wanted) -> Iterator[tuple[str, str]]:
    """(path, text) of every file of `commit` accepted by wanted(path), read with one `git cat-file --batch`."""
    listing = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "-z", commit], capture_output=True, check=True).stdout
    files = []
    for entry in listing.split(b"\0"):
        if entry:
            meta, path = entry.split(b"\t", 1)
            path = path.decode("utf-8", "surrogateescape")
            if wanted(path):
                files.append((path, meta.split()[2]))
    files.sort()
    proc = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def feed() -> None:
        for _, sha in files:
            proc.stdin.write(sha + b"\n")
        proc.stdin.close()

    threading.Thread(target=feed, daemon=True).start()
    for path, sha in files:
        head = proc.stdout.readline().split()
        if len(head) != 3:
            raise RuntimeError(f"missing object for {path}")
        body = proc.stdout.read(int(head[2]) + 1)[:-1]
        yield path, body.decode("utf-8", "replace")
    proc.wait()


def wanted(corpus: str):
    if corpus == "law":
        return lambda p: p.startswith("kr/") and p.count("/") == 2 and p.endswith(".md")
    return lambda p: p == "본문.md" or p.endswith("/본문.md")


def record(corpus: str, rel: str, text: str) -> dict[str, Any]:
    _, id_key, serial_key, number_key, title_key, prefix = CORPUS_SPECS[corpus]
    try:
        m = frontmatter(text)
    except yaml.YAMLError as e:
        return {"uid": None, "corpus": corpus, "file": rel, "error": type(e).__name__}

    def s(key: str) -> str | None:
        v = m.get(key)
        return str(v).strip() if isinstance(v, str) and v.strip() else None

    def written(key: str) -> str | None:
        return (s(key + "원문") if s(key + "보정") == "true" else None) or s(key)

    ident = s(id_key) or ("S" + s(serial_key) if s(serial_key) and corpus != "law" else None)
    status = s("상태")
    if corpus == "admrule":
        status = "현행" if s("현행여부") == "Y" else s("현행여부")
    promulgated = written("공포일자") if corpus != "admrule" else written("발령일자")
    effective = written("시행일자")
    return {
        "uid": f"{prefix}{ident}" if ident else None, "corpus": corpus, "title": s(title_key),
        "kind": s("법령구분") or s("행정규칙종류") or s("자치법규종류"), "status": status,
        "mst": s(serial_key), "number": s(number_key),
        "promulgated": written("공포일자"), "issued": written("발령일자"), "effective": effective,
        "date_restored": any(s(k + "보정") == "true" for k in ("공포일자", "발령일자", "시행일자")),
        # 발령일자 plays the role of 공포일자 for administrative rules
        "promulgated_iso": iso_date(promulgated),
        "effective_iso": None if (effective or "").startswith("9999") else iso_date(effective), "file": rel,
    }


def meta_dates(meta: dict) -> dict[str, str]:
    """promulgated / effective of a parsed frontmatter dict, as stage 01 writes them to laws.jsonl: the restored
    original (원문) when the corpus replaced a date, YYYY-MM-DD when it parses, else as written ("" if absent)."""
    def written(key: str) -> str:
        v = meta.get(key + "원문") if str(meta.get(key + "보정", "")).lower() == "true" else None
        s = str(v or meta.get(key) or "").strip()
        return iso_date(s) or s
    return {"promulgated": written("공포일자"), "effective": written("시행일자")}


def iter_corpus(corpus: str, data: Path, commit: str, limit: int | None = None) -> Iterator[dict]:
    for i, (rel, text) in enumerate(blobs(data / CORPUS_SPECS[corpus][0], commit, wanted(corpus))):
        if i == limit:
            return
        yield record(corpus, rel, text)


def classify(rec: dict, on: str) -> str:
    p, e = rec.get("promulgated_iso"), rec.get("effective_iso")
    if p and p > on:
        return "unavailable"
    if not e:
        return "unknown"
    if e > on:
        return "pending"
    return "repealed" if "폐지" in (rec.get("status") or "") else "in_force"


def as_of(records: Iterable[dict], on: str) -> Iterator[dict]:
    day = iso_date(on)
    if not day:
        raise ValueError(f"not a date: {on!r}")
    for r in records:
        st = classify(r, day)
        yield {**r, "as_of": day, "as_of_status": st, "older_version_available": False}


class LawDates:
    """uid → date record, the adapter that replaces git-date reads in the stages."""

    def __init__(self, records: Iterable[dict]) -> None:
        self.by_uid: dict[str, dict] = {}
        for r in records:
            uid = r.get("uid")
            if not uid:
                continue
            old = self.by_uid.get(uid)  # several files share an ID: keep the latest promulgation
            if not old or (r.get("promulgated_iso") or "") >= (old.get("promulgated_iso") or ""):
                self.by_uid[uid] = r

    @classmethod
    def load(cls, path: Path) -> "LawDates":
        path = path / "law_dates.jsonl" if path.is_dir() else path
        with path.open(encoding="utf-8") as fh:
            return cls(map(json.loads, fh))

    @classmethod
    def for_run(cls, out: Path, laws: Iterable[dict]) -> "LawDates":
        """The table the stages read: the frontmatter dates in laws.jsonl rows, overridden by OUT/law_dates.jsonl
        (scripts/q1_law_dates.py) for laws whose row there has the same 법령MST."""
        table = cls({"uid": l["uid"], "mst": str(l.get("mst")), "status": l.get("status"), "promulgated_iso": iso_date(l.get("promulgated")),
                     "effective_iso": None if str(l.get("effective")).startswith("9999") else iso_date(l.get("effective"))}
                    for l in laws)
        path = Path(out) / "law_dates.jsonl"
        if path.is_file():
            for uid, r in cls.load(path).by_uid.items():
                if uid not in table.by_uid or str(r.get("mst")) == table.by_uid[uid]["mst"]:
                    table.by_uid[uid] = r
        return table

    def get(self, uid: str) -> dict:
        return self.by_uid.get(uid.split(".")[0].split("@")[0], {})

    def promulgated(self, uid: str) -> str:
        return self.get(uid).get("promulgated_iso") or ""

    def effective(self, uid: str) -> str:
        return self.get(uid).get("effective_iso") or ""

    def status_at(self, uid: str, on: str) -> str:
        r = self.get(uid)
        return classify(r, iso_date(on) or "") if r else "unknown"


class HistoryUnavailable(RuntimeError):
    """An older text was asked for, but the corpus clone is shallow."""


def is_shallow(git_dir: Path) -> bool:
    return git(git_dir, "rev-parse", "--is-shallow-repository") == "true"


class NoHistory:
    """Stands in for history.History when there is none: no paths, no versions."""
    by_path: dict = {}

    def find_paths(self, name: str) -> set[str]:
        return set()

    def version_at(self, path: str, cutoff: str, mode: str = "at") -> None:
        return None

    def close(self) -> None:
        pass


def open_history(git_dir: Path, log_cache: Path | None = None) -> tuple[Any, str]:
    """(History, "") when the clone has history; (None, "history unavailable: …") otherwise."""
    try:
        if not Path(git_dir).exists():
            return None, f"history unavailable: {git_dir} does not exist"
        if is_shallow(Path(git_dir)):
            return None, "history unavailable: the corpus clone is shallow (pinned snapshot only)"
        from lawlean.corpus.history import History
        gd = Path(git(Path(git_dir), "rev-parse", "--absolute-git-dir"))
        return History(gd, log_cache), ""
    except (RuntimeError, OSError) as e:
        return None, f"history unavailable: {e}"
