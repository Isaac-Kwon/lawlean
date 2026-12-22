# SPDX-License-Identifier: Apache-2.0
"""What the history analyses share: the version list per law, a process-pool reader of the eflaw bodies (which records
every file it read for the cache snapshot), article text helpers and the result writer with a per-class sample."""
from __future__ import annotations

import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from lawlean.llmops import lawgo, lawgo_net
from lawlean.official_net.article_dates import C, Scope, bar, items, patch_view  # noqa: F401  (re-exported)
from lawlean.official_net.common import PIN_DATE, SEED, Board, Cache, MissingData, Result, jsonl_write  # noqa: F401
from lawlean.official_net.versions import digits
from lawlean.platform import parallel

REPEAL = ("폐지", "타법폐지", "일괄폐지")
OWN = ("일부개정", "전부개정")
PER_CLASS = 30                      # rows per class in sample.jsonl unless --sample says otherwise
RE_BODY = re.compile(r"(\d+)-(\d{8})\.json")
# an amendment note inside a text: <개정 2014.12.30>, [본조신설 2011. 6. 8.], <신설 2020.3.1>
RE_NOTE = re.compile(r"<[^<>]*\d{4}\s*\.\s*\d{1,2}\s*\.\s*\d{1,2}[^<>]*>|\[[^\[\]]*\d{4}\s*\.\s*\d{1,2}\s*\.\s*\d{1,2}[^\[\]]*\]")
RE_SPACE = re.compile(r"\s+")
RE_STUB = re.compile(r"^제\d+조(?:의\d+)*\s*[(<\[（]?\s*삭제\s*[)>\]）]?$")


class Stats(Counter):
    """Counts that also holds other values: `update` sets keys (Counter's would add)."""

    def update(self, iterable=None, /, **kwargs) -> None:
        if iterable is not None:
            dict.update(self, iterable)
        dict.update(self, kwargs)


# ── dates ────────────────────────────────────────────────────────────────────────────────────────────

def to_date(s: str) -> date | None:
    s = digits(s)
    try:
        return date(int(s[:4]), int(s[4:6]), int(s[6:8])) if len(s) == 8 else None
    except ValueError:
        return None


def days_between(a: str, b: str) -> int | None:
    """Days from a to b (both YYYYMMDD), None when either is not a date."""
    x, y = to_date(a), to_date(b)
    return (y - x).days if x and y else None


# ── text of an eflaw body ────────────────────────────────────────────────────────────────────────────

def flat(x) -> str:
    """The text of a value that is a string, or lists/objects of strings (개정문, 제개정이유)."""
    if isinstance(x, str):
        return x
    if isinstance(x, list):
        return "\n".join(flat(i) for i in x)
    if isinstance(x, dict):
        return "\n".join(flat(v) for v in x.values())
    return ""


def article_key(a: dict) -> str:
    """"N" or "N_M" (제N조의M), the key of lawgo_net's article numbers."""
    no, br = lawgo.number(a.get("조문번호")), lawgo.number(a.get("조문가지번호"))
    return f"{no}_{br}" if br else str(no)


def parts_of(a: dict, depth: int = 1):
    """(depth, text) of the article head and of every paragraph, item and sub-item below it (조=1, 항=2, 호=3, 목=4;
    an item directly under the article has depth 2)."""
    yield depth, str(a.get("조문내용") or a.get("항내용") or a.get("호내용") or a.get("목내용") or "")
    for key, tag in (("항", "항내용"), ("호", "호내용"), ("목", "목내용")):
        for child in items(a.get(key)):
            yield from parts_of(child, depth + 1)


def article_text(a: dict) -> str:
    return "\n".join(t for _, t in parts_of(a) if t)


def norm_text(text: str) -> str:
    """Text without amendment notes and spacing: what two versions are compared on."""
    return RE_SPACE.sub("", RE_NOTE.sub("", text))


def is_deleted(text: str) -> bool:
    """A 삭제 stub: `제14조 삭제 <2012.2.22>`."""
    return bool(RE_STUB.match(RE_SPACE.sub(" ", RE_NOTE.sub("", text)).strip()))


def text_hash(text: str) -> str:
    return hashlib.blake2b(norm_text(text).encode("utf-8"), digest_size=8).hexdigest()


def live_articles(doc: dict) -> list[dict]:
    """Articles (not chapter headings) of an eflaw body."""
    body = doc.get("법령") if isinstance(doc, dict) else None
    if not isinstance(body, dict):
        return []
    return [a for a in items((body.get("조문") or {}).get("조문단위")) if a.get("조문여부", "조문") == "조문"]


# ── the versions of every law ────────────────────────────────────────────────────────────────────────

def law_versions(cache: Cache, board: Board | None, scope: Scope) -> list[dict]:
    """One item per law: {uid, title, ministry, kind, versions:[{mst, effective, promulgated, type, code, rel}]}, sorted
    by uid, versions oldest first. A version with no cached body gets rel=""; the count of those is `missing` in the item."""
    laws: dict[str, dict] = {}
    seen: set[tuple[str, str]] = set()
    for d in cache.list_docs("eflawList", board=board):
        if not d.get("법령ID") or not d.get("법령일련번호"):
            continue
        uid, mst = lawgo_net.law_id(d["법령ID"]), str(d["법령일련번호"])
        title = str(d.get("법령명한글", ""))
        if not scope.has(uid, d.get("법령ID"), title) or (uid, mst) in seen:
            continue
        seen.add((uid, mst))
        law = laws.setdefault(uid, {"uid": uid, "title": title, "ministry": "", "kind": "", "versions": []})
        v = {"mst": mst, "effective": digits(d.get("시행일자")), "promulgated": digits(d.get("공포일자")),
             "type": str(d.get("제개정구분명", "")), "code": str(d.get("현행연혁코드", "")), "rel": "",
             "title": title, "ministry": str(d.get("소관부처명") or ""), "kind": str(d.get("법령구분명") or ""),
             "number": str(d.get("공포번호") or "")}
        law["versions"].append(v)
    files = {f.stem: f for f in cache.files("eflaw", "*.json") if RE_BODY.fullmatch(f.name)}
    for law in laws.values():
        law["versions"].sort(key=lambda r: (r["effective"], r["promulgated"], int(r["mst"]) if r["mst"].isdigit() else 0))
        for v in law["versions"]:
            f = files.get(f"{v['mst']}-{v['effective']}")
            if f is not None:
                v["rel"] = f.relative_to(cache.root).as_posix()
        newest = law["versions"][-1]
        law.update({"title": newest["title"], "ministry": newest["ministry"], "kind": newest["kind"]})
        law["missing"] = sum(1 for v in law["versions"] if not v["rel"])
    return [laws[k] for k in sorted(laws)]


# ── reading bodies in worker processes ───────────────────────────────────────────────────────────────

_STATE: dict = {}


def _init(root: str, only: dict | None, state: dict | None) -> None:
    _STATE.clear()
    _STATE.update(root=Path(root), only=only, state=state or {})


def state() -> dict:
    """The read-only state handed to the workers by `run_units`."""
    return _STATE["state"]


class Reader:
    """Reads cached files inside a worker: records (size, sha256) of each and honours a snapshot (`only`)."""

    def __init__(self) -> None:
        self.recs: dict[str, tuple[int, str]] = {}
        self.skipped: Counter = Counter()

    def load(self, rel: str):
        path = _STATE["root"] / rel
        only = _STATE["only"]
        try:
            data = path.read_bytes()
        except OSError:
            self.skipped["unreadable"] += 1
            return None
        sha = hashlib.sha256(data).hexdigest()
        if only is not None and only.get(rel) != sha:
            self.skipped["changed_since_snapshot"] += 1
            return None
        try:
            doc = json.loads(data)
        except ValueError:
            self.skipped["not_json"] += 1
            return None
        self.recs[rel] = (len(data), sha)
        return doc

    def done(self, payload):
        return payload, self.recs, dict(self.skipped)


def run_units(cache: Cache, board: Board, work: list, fn, workers: int, desc: str, share: dict | None = None):
    """`fn(item) -> Reader.done(payload)` for every item, in order, in a process pool (workers=1: this process).
    The files each worker read are added to the cache record here. Yields the payloads."""
    only = cache.only if cache.only is not None else None
    for i, (payload, recs, skipped) in enumerate(parallel.pmap(fn, work, workers, initializer=_init,
                                                              initargs=(str(cache.root), only, share), desc=desc,
                                                              unit="law")):
        board.tick(i + 1, len(work))
        cache.read.update(recs)
        cache.skipped.update(skipped)
        yield payload


# ── result files ─────────────────────────────────────────────────────────────────────────────────────

def per_class_sample(rows: list[dict], n: int) -> list[dict]:
    """Up to n rows of every class, seeded, in class then row order."""
    by: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by[r["class"]].append(i)
    out = []
    for cls in sorted(by):
        idx = by[cls]
        pick = idx if len(idx) <= n else sorted(random.Random(f"{SEED}:{cls}").sample(idx, n))
        out += [rows[i] for i in pick]
    return out


def emit(res: Result, a, dest: Path, cache: Cache, rows: list[dict], columns: list[dict], counts: dict,
         method: list[str], meta: dict, chart: dict | None = None, extra: dict[str, list] | None = None,
         charts: list[dict] | None = None, scope: Scope | None = None, streamed: dict[str, int] | None = None) -> None:
    """Result.write plus the extra tables, the charts and sample.jsonl (up to `--sample` rows of every class).
    `streamed` names extra tables a stage already wrote to `<name>.jsonl` (name -> rows)."""
    n = PER_CLASS if getattr(a, "sample", None) is None else int(a.sample)
    extra = dict(extra or {})
    picked = per_class_sample(rows, n) if n > 0 else []
    if n > 0:
        extra["sample"] = picked
    meta = {**meta, "laws_filter": scope.wanted if scope else [], "sample_per_class": n, "sample_rows": len(picked),
            "sample_seed": SEED}
    method = [*method, f"sample.jsonl: up to {n} rows of every class, picked with seed {SEED} for hand judgement.",
              "`--laws` restricts the run to the named laws."]
    res.sample = 0                                     # the per-class sample above replaces Result's own
    res.write(dest, cache, rows, columns, counts, method, meta, chart, extra)
    patch_view(dest, {**{k: len(v) for k, v in extra.items()}, **(streamed or {})}, charts)
