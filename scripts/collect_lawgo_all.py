# SPDX-License-Identifier: Apache-2.0
"""Collect everything the law.go.kr Open API offers (except case law) as raw responses, with a live dashboard.

  python scripts/collect_lawgo_all.py --probe          # one request per service: layout and refusals
  python scripts/collect_lawgo_all.py                  # collect; run again to continue
  python scripts/collect_lawgo_all.py --dry-run        # what is left, no network

Needs LAWGO_OC (environment or ~/.lawlean/secrets.json). The key is never written or shown: responses and messages
are scrubbed. What is collected and in which order: lawgo_catalog.py.

Official English law names only (rows carry 법령명영문): --targets elawList

Output: <workspace>/data/collection/lawgo-api/<dir>/... (one raw response per request; existing files are not asked
again), _manifests/<target>.json (request dates, counts, failures), _manifests/run-<time>.json, _probe/.

Dashboard (scripts/lawgo_dashboard.py): overall, stage and target progress with ETAs, speed, workers, network and
disk state, failures by cause, events. Keys: p or space pause/resume, + - workers, ] [ gap, arrows select a target,
s s skip it for this run, t table order, l more log, ? help, q quit safely (again: now). Ctrl+C acts like q.
Without a terminal, with --plain or LAWLEAN_TUI=0, progress is printed as lines. --glyphs ascii for a classic console
whose font draws box characters two columns wide (chosen automatically for CJK code pages).

Item ledger (lawlean/llmops/lawgo_ledger.py): <cache>/_ledger/<target>.jsonl, one row per item (answered, no_match,
failed with its cause, attempts, first and last date), kept for good. "No match" is an answer: cached, never counted as
a failure, never asked again unless --retry-failed no_match. Items that failed for a permanent cause (refused,
not-a-file, empty, not-json) are not asked again by default ("known failures, not retried"): --retry-failed [all|cause
...] or --retry-older-than DAYS ask again. Network-type failures are always retried on a later run. The screen is drawn
at a fixed rate from a snapshot, jobs are built on another thread, failures are logged as one line per target and
cause per second (all detail in _manifests/run-<time>.log).

A timeout, lost connection, HTTP 429/5xx or cut-off JSON is retried. A target that never answered is dropped for this
run after 10 failures in a row, one that did answer after 200; the others go on. 40 network or key failures in a row,
or a quota message, stop the run.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import lawgo_dashboard as dash  # noqa: E402
from lawgo_catalog import STAGES, Spec, specs  # noqa: E402
from lawlean.llmops import lawgo, lawgo_ledger as ledgers  # noqa: E402
from lawlean.platform import config, dashkit, progress  # noqa: E402

PAGE = 100
TARGET_GUARD = 10
TARGET_GUARD_ANSWERED = 200
GLOBAL_GUARD = 40
MAX_WORKERS = 32
GAPS = (0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0)
BACKOFF = (3.0, 15.0, 45.0)
FILE_HOST = "https://www.law.go.kr"
EXTS = (".json", ".html", ".xml", ".pdf", ".hwp", ".hwpx", ".bin")
USER_AGENT = "fetch-client/1.0"      # generic: no project or personal name goes into a request
KEY_REFUSED = re.compile("검증에 실패|인증")
QUOTA = re.compile(r"한도|초과|일일.*(횟수|건수)|quota|too many", re.I)
FILE_LINK = re.compile(r"(/(?:LSW/)?)flDownload\.do\?([^\"' <>]*)")
LINK_NUMBER = re.compile(r"[?&](?:MST|ID)=(\d+)")
NO_MATCH_WARN = 100                  # a target whose first answers are all "no match" probably asks the wrong thing
FRAME = 0.1                          # seconds between two frames of the dashboard
TICK = 0.02                          # the main loop looks at keys and the clock this often
SNAP_WAIT = 0.03                     # a frame waits this long for the lock, then draws the last snapshot
CHUNK = 1000                         # jobs queued per lock hold
FAIL_YIELD = 0.002                   # a worker rests this long after a failed item
LOG_EVERY = 1.0                      # one summary line per target and cause per second
BUCKET = 10.0                        # seconds per cell of the speed sparkline
HTTP_CODE = re.compile(r"HTTP Error (\d{3})")


def find_workspace() -> Path:
    for p in HERE.parents:
        if (p / "data" / "legalize-kr").is_dir() or (p / "data" / "collection").is_dir():
            return p
    return HERE.parents[1]


def http_get(url: str, timeout: float = 90) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout) as r:
        return r.read()


# ── jobs ─────────────────────────────────────────────────────────────────────────────────────────────

class Job:
    __slots__ = ("spec", "stem", "service", "params", "page", "url", "variant")

    def __init__(self, spec: Spec, stem: str, service: str = "", params: dict | None = None, page: int = 1,
                 url: str = "", variant: str = ""):
        self.spec, self.stem, self.service, self.params = spec, stem, service, params or {}
        self.page, self.url, self.variant = page, url, variant


def shard_of(stem: str) -> str:
    return stem[-2:].rjust(2, "0")


def safe(s: str) -> str:
    return re.sub(r"[^0-9A-Za-z._-]", "_", str(s))


def list_job(spec: Spec, suffix: str, extra: dict, page: int = 1, stem: str = "all") -> Job:
    params = {"target": spec.target, "type": spec.fmt, **spec.params, **extra, "display": str(PAGE), "page": str(page)}
    return Job(spec, f"{stem}{suffix}{'' if page == 1 else f'-p{page}'}", "lawSearch.do", params, page, variant=suffix)


class Store:
    """The cache on disk: which files exist and what the list answers hold."""

    def __init__(self, root: Path, workspace: Path):
        self.root, self.workspace = root, workspace
        self.have: dict[str, set[str]] = {}
        self.lock = threading.RLock()
        self._delegation = None

    def stems(self, folder: str) -> set[str]:
        """Cached stems of a folder. Scanned once; a scanned folder is returned without any lock, so a worker
        never waits for a scan that another thread is doing."""
        got = self.have.get(folder)
        if got is not None:
            return got
        with self.lock:
            if folder not in self.have:
                found = set()
                for base, _, names in os.walk(self.root / folder):
                    found.update(n.rsplit(".", 1)[0] for n in names if n.endswith(EXTS))
                self.have[folder] = found
            return self.have[folder]

    def path(self, spec: Spec, stem: str, ext: str) -> Path:
        d = self.root / spec.folder
        return (d / shard_of(stem) if spec.shard or spec.kind == "files" else d) / (stem + ext)

    def files(self, folder: str):
        for base, _, names in os.walk(self.root / folder):
            for n in sorted(names):
                if n.endswith(".json"):
                    yield Path(base) / n

    def rows(self, folder: str, fields: tuple) -> list[dict]:
        """Rows (objects holding the first field) of every cached answer of a folder."""
        out, seen = [], set()
        for f in self.files(folder):
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for d in lawgo.dicts(doc):
                if d.get(fields[0]):
                    key = tuple(str(d.get(x, "")) for x in fields)
                    if key not in seen:
                        seen.add(key)
                        out.append(d)
        return out

    def laws(self) -> list[dict]:
        out = {}
        for d in self.rows("lawList", ("법령일련번호",)):
            if d.get("법령ID"):
                uid = "L" + str(d["법령ID"]).zfill(6)
                out[uid] = {"uid": uid, "law_id": str(d["법령ID"]).zfill(6), "mst": str(d["법령일련번호"]),
                            "kind": str(d.get("법령구분명", ""))}
        return [out[k] for k in sorted(out)]

    def delegation(self) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
        """(serials, names) of the instruments statutes delegate to, per API target."""
        n = len(self.stems("lsDelegated"))
        if self._delegation is None or self._delegation[0] != n:
            self._delegation = (n, self._read_delegation())
        return self._delegation[1]

    def _read_delegation(self) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
        serial_keys = {"위임행정규칙일련번호": "admrul", "위임자치법규일련번호": "ordin", "위임규정일련번호": "school"}
        title_keys = {"위임행정규칙제목": "admrul", "위임자치법규제목": "ordin", "위임규정제목": "school"}
        serials = {t: set() for t in ("admrul", "ordin", "school")}
        names = {t: set() for t in ("admrul", "ordin", "school")}
        for f in self.files("lsDelegated"):
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for d in lawgo.dicts(doc):
                for keys, out in ((serial_keys, serials), (title_keys, names)):
                    for k, t in keys.items():
                        v = d.get(k)
                        for x in v if isinstance(v, list) else [v] if v else []:
                            if x:
                                out[t].add(str(x) if out is serials else lawgo.norm_title(str(x)))
        runs = sorted((self.workspace / "out" / "runs").glob("*-lawgo-network-*/nodes.jsonl"))
        if runs:
            for n in lawgo.jsonl(runs[-1]):
                kinds = {"admrule": ("admrul",), "ordinance": ("ordin",), "rule": ("admrul", "ordin")}
                for t in kinds.get(n.get("kind"), ()):
                    names[t].add(lawgo.norm_title(n.get("name", "")))
        return serials, names


def body_job(spec: Spec, ident: tuple) -> Job:
    params = {"target": spec.target, "type": spec.fmt, **spec.params, spec.id_param: ident[0]}
    if spec.target == "eflaw":
        params["efYd"] = ident[1]
    return Job(spec, "-".join(safe(x) for x in ident), "lawService.do", params)


def term_job(spec: Spec, value: str) -> Job:
    return Job(spec, hashlib.sha1(value.encode("utf-8")).hexdigest()[:20], "lawService.do",
               {"target": spec.target, "type": spec.fmt, spec.id_param: value})


def term_values(spec: Spec, rows: list[dict]) -> list[str]:
    """What a term service is asked for, per list row: a name, the row's term ids, or the number in its link."""
    out = []
    for d in rows:
        v = str(d.get(spec.id_fields[0], ""))
        if spec.id_param == "MST":
            m = LINK_NUMBER.search(v)
            v = m[1] if m else ""
        if v:
            out.append(v)
    return list(dict.fromkeys(out))


def file_link(value: str) -> tuple[str, str] | None:
    """(stem, URL) of an appendix link. The path and `gubun` are kept: ordinance files (gubun=ELIS) are numbered
    apart from the others."""
    m = FILE_LINK.search(value)
    if not m:
        return None
    q = dict(urllib.parse.parse_qsl(m[2]))
    seq, gubun = q.get("flSeq", ""), safe(q.get("gubun", ""))
    if not seq.isdigit():
        return None
    query = (f"gubun={gubun}&" if gubun else "") + f"flSeq={seq}"
    return (f"{gubun}-{seq}" if gubun else seq), f"{FILE_HOST}{m[1]}flDownload.do?{query}"


def file_links(d: dict):
    for k, v in d.items():
        if "파일" in k:
            for x in v if isinstance(v, list) else [v]:
                found = file_link(str(x))
                if found:
                    yield found


def law_job(spec: Spec, law: dict) -> Job:
    value = law["law_id"] if spec.id_param == "ID" else law["mst"]
    params = {"target": spec.target, "type": spec.fmt, **spec.params, spec.id_param: value}
    service = "lawSearch.do" if spec.name == "lsRlt" else "lawService.do"
    return Job(spec, f"{law['uid']}-{law['mst']}", service, params)


def file_jobs(spec: Spec, store: Store, catalog: dict[str, Spec]) -> list[Job]:
    """One job per linked file, those of delegated instruments first."""
    serials, _ = store.delegation()
    wanted = serials["admrul"] | serials["ordin"] | serials["school"]
    jobs: dict[str, tuple[int, Job]] = {}
    for src in spec.sources:
        for f in store.files(catalog[src].folder):
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for d in lawgo.dicts(doc):
                first = 0 if str(d.get("관련행정규칙일련번호") or d.get("관련자치법규일련번호") or "") in wanted else 1
                for stem, url in file_links(d):
                    if stem not in jobs:
                        jobs[stem] = (first, Job(spec, stem, url=url))
    return [j for _, j in sorted(jobs.values(), key=lambda x: x[0])]


def jobs_of(spec: Spec, store: Store, catalog: dict[str, Spec], today: dt.date | None = None) -> list[Job]:
    """All jobs of a spec that the cache allows to name (cached ones included). List pages after the first are
    added when page 1 is known."""
    if spec.kind == "list":
        jobs = []
        for suffix, extra in spec.variants:
            jobs.append(list_job(spec, suffix, extra))
            first = store.path(spec, jobs[-1].stem, "." + spec.fmt.lower())
            if spec.fmt == "JSON" and first.is_file():
                jobs += later_pages(jobs[-1], first.read_text(encoding="utf-8"))
        return jobs
    if spec.kind == "law":
        jobs = [law_job(spec, law) for law in store.laws() if not spec.only or law["kind"] == spec.only]
        return jobs + cached_pages(spec, store, jobs)
    if spec.kind == "files":
        return file_jobs(spec, store, catalog)
    if spec.kind == "days":
        day, out = today or dt.date.today(), []
        while day >= dt.date.fromisoformat(spec.since):
            out.append(list_job(spec, "", {"regDt": day.strftime("%Y%m%d")}, stem=day.strftime("%Y%m%d")))
            day -= dt.timedelta(days=1)
        return out + cached_pages(spec, store, out)
    if spec.kind == "months":
        out, end = [], (today or dt.date.today()).replace(day=1) - dt.timedelta(days=1)
        while end >= dt.date.fromisoformat(spec.since):
            first = end.replace(day=1)
            out.append(list_job(spec, "", {"fromRegDt": first.strftime("%Y%m%d"), "toRegDt": end.strftime("%Y%m%d")},
                                stem=first.strftime("%Y%m")))
            end = first - dt.timedelta(days=1)
        return out + cached_pages(spec, store, out)
    source = catalog[spec.source]
    if spec.kind == "term":
        return [term_job(spec, v) for v in term_values(spec, store.rows(source.folder, spec.id_fields))]
    if spec.kind == "body":
        return [body_job(spec, tuple(str(d.get(x, "")) for x in spec.id_fields))
                for d in store.rows(source.folder, spec.id_fields)]
    serials, names = store.delegation()
    ids = []
    if not spec.name.endswith("ByName"):
        ids = sorted(serials[spec.target], reverse=True)
    name_field = {"admrul": "행정규칙명", "ordin": "자치법규명", "school": "행정규칙명"}[spec.target]
    ids += [str(d[spec.id_fields[0]]) for d in store.rows(source.folder, spec.id_fields)
            if lawgo.norm_title(str(d.get(name_field, ""))) in names[spec.target]]
    return [body_job(spec, (i,)) for i in dict.fromkeys(ids) if i.isdigit()]


def cached_pages(spec: Spec, store: Store, firsts: list[Job]) -> list[Job]:
    """Pages after the first of the searches already cached (a run stopped between pages)."""
    out: list[Job] = []
    have = store.stems(spec.folder)
    for j in firsts:
        if j.service == "lawSearch.do" and "page" in j.params and j.stem in have:
            path = store.path(spec, j.stem, ".json")
            if path.is_file():
                out += later_pages(j, path.read_text(encoding="utf-8"))
    return out


def total_of(doc) -> int:
    """Rows of the whole list. The term knowledge-base lists call it 검색결과개수 instead of totalCnt."""
    for key in ("totalCnt", "검색결과개수"):
        for d in lawgo.dicts(doc):
            if str(d.get(key, "")).isdigit():
                return int(d[key])
    return 0


def page_size(doc) -> int:
    """Rows of this page as answered: some services ignore `display` (lsAbrv answers with everything at once)."""
    n = max((len(v) for d in lawgo.dicts(doc) for v in d.values()
             if isinstance(v, list) and v and isinstance(v[0], dict)), default=0)
    return n if n >= 20 else PAGE           # 20 is the API's default page size; fewer says nothing


def later_pages(first: Job, text: str) -> list[Job]:
    try:
        doc = json.loads(text)
    except ValueError:
        return []
    total, size = total_of(doc), page_size(doc)
    out = []
    for page in range(2, (total + size - 1) // size + 1):
        params = {**first.params, "page": str(page)}
        out.append(Job(first.spec, f"{first.stem}-p{page}", first.service, params, page, variant=first.variant))
    return out


# ── one request ──────────────────────────────────────────────────────────────────────────────────────

class Fail(RuntimeError):
    def __init__(self, cause: str, message: str, transient: bool = False):
        super().__init__(message)
        self.cause, self.transient = cause, transient


def cause_key(e: Fail) -> str:
    """The cause the dashboard counts: network failures split into HTTP codes, timeouts and connections."""
    msg = str(e)
    if e.cause == "network":
        m = HTTP_CODE.search(msg)
        if m:
            code = int(m[1])
            return "http-429" if code == 429 else "http-5xx" if code >= 500 else "http-4xx"
        return "timeout" if "timed out" in msg.lower() or "timeout" in msg.lower() else "connection"
    if e.cause == "refused" and KEY_REFUSED.search(msg):
        return "refused-key"
    return e.cause


def dropped(stats: dict) -> bool:
    """Only failures drop a target. A no-match answer is an answer and never counts here."""
    return stats["row"] >= (TARGET_GUARD_ANSWERED if stats["saved"] or stats["cached"] else TARGET_GUARD)


def request(job: Job, key: str, get) -> tuple[bytes, str]:
    """(bytes to save, extension). Raises Fail with a scrubbed message."""
    url = job.url or lawgo.url_of(job.service, job.params, key)
    try:
        raw = get(url)
    except Exception as e:  # noqa: BLE001 — the message may hold the URL with the key
        raise Fail("network", lawgo.scrub(f"{type(e).__name__}: {e}", key), lawgo.is_transient(e)) from None
    if job.url:                                                     # an appendix file
        head = raw[:200].lstrip().lower()
        if not raw or head.startswith((b"<!doctype", b"<html", b"<script")):
            raise Fail("not-a-file", "the download answered with a page or nothing")
        ext = (".pdf" if raw.startswith(b"%PDF") else ".hwp" if raw.startswith(b"\xd0\xcf\x11\xe0")
               else ".hwpx" if raw.startswith(b"PK") else ".bin")
        return raw, ext
    try:
        text = lawgo.scrub(raw.decode("utf-8"), key)
    except UnicodeDecodeError:
        raise Fail("bad-body", "body is not UTF-8", True) from None
    body = text.encode("utf-8")
    fmt = job.params.get("type", "JSON")
    if fmt != "JSON":
        if not text.strip() or ("검증에 실패" in text or "미신청" in text):
            raise Fail("refused", "refused or empty: " + re.sub(r"\s+|<[^>]*>", " ", text)[:200])
        return body, "." + fmt.lower()
    try:
        doc = json.loads(text)
    except ValueError:
        cut = text.lstrip()[:1] in ("{", "[")
        sample = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", text[:600])).strip()[:160]
        raise Fail("bad-json" if cut else "not-json", "not JSON: " + sample, cut) from None
    if doc in ({}, []):
        raise Fail("empty", "empty answer")
    if not isinstance(doc, dict):
        return body, ".json"
    # "일치하는 ... 없습니다" is the API's valid answer for "nothing here": cached like any answer, the ledger marks it
    # no_match. A refusal holds only texts; the English law body is {"Law": {...}}
    if not lawgo.no_match(doc) and set(doc) <= {"result", "msg", "Law"} and not isinstance(doc.get("Law"), (dict, list)):
        msg = json.dumps(doc, ensure_ascii=False)[:200]
        raise Fail("quota" if QUOTA.search(msg) else "refused", msg)
    return body, ".json"


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}-{threading.get_ident()}.part")
    try:
        tmp.write_bytes(data)
        for i in range(20):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if i == 19:
                    raise
                time.sleep(0.05)
    finally:
        tmp.unlink(missing_ok=True)


# ── run ──────────────────────────────────────────────────────────────────────────────────────────────

def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def git_commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


class Collector:
    def __init__(self, store: Store, chosen: list[Spec], catalog: dict[str, Spec], key: str, get=http_get,
                 workers: int = 8, gap: float = 0.2, retries: int = 2, limit: int = 0, plain: bool = True,
                 retry_failed: frozenset | set = frozenset(), retry_older: int | None = None):
        self.store, self.chosen, self.catalog, self.key, self.get = store, chosen, catalog, key, get
        self.n_workers, self.gap, self.retries, self.limit, self.plain = workers, gap, retries, limit, plain
        self.retry_failed, self.retry_older = frozenset(retry_failed), retry_older   # "*", causes, "no_match"
        self.ledgers: dict[str, ledgers.Ledger] = {}
        self._ledger_lock = threading.Lock()
        self._manifest_busy = threading.Lock()
        self.lock = threading.RLock()
        self.cond = threading.Condition(self.lock)
        self.queue: collections.deque[Job] = collections.deque()
        self.stop = threading.Event()
        self.paused = self.force = False
        self.reason = ""
        self.stage = 0
        self.in_flight = self.asked = 0
        self.ok = self.failed = 0
        self.row = 0                        # failures in a row
        self.cooldown = 0.0
        self.stats = {s.name: {"total": 0, "cached": 0, "saved": 0, "failed": 0, "row": 0, "dropped": 0, "nomatch": 0,
                               "skipped": 0, "known": 0, "purged": False, "first": "", "last": "", "failures": collections.deque(maxlen=200),
                               "built": False, "bytes": 0, "last_at": None,
                               "times": collections.deque(maxlen=600), "lat": collections.deque(maxlen=200)}
                      for s in chosen}
        self.queued: set[tuple] = set()
        self.workers: list[threading.Thread] = []
        self.logs: collections.deque = collections.deque(maxlen=200)
        self.times: collections.deque = collections.deque(maxlen=3000)
        self.t0 = time.monotonic()
        self.started = time.time()
        self.manifest_at = time.monotonic()
        # for the dashboard only: nothing below changes what is asked or written
        self.wstate: list[dict] = []
        self.lat: collections.deque = collections.deque(maxlen=2000)
        self.retried = 0
        self.causes: dict[str, dict] = {}
        self.buckets: dict[int, list] = {}           # BUCKET-second cell -> [answers, failures, bytes]
        self.hours: dict[int, int] = {}              # hour since start -> answers
        self.bytes_run = 0
        self.skipped: set[str] = set()
        self.paused_total, self.paused_at = 0.0, None
        self.last_ok_at: float | None = None
        self.run_name = ""
        self.disk: dashkit.DiskScan | None = None
        self._free: tuple[float, tuple | None] = (0.0, None)
        self.preparing = ""
        self.redraw = None
        self.asked_for: dict = {}                    # the daemon client's controls last applied
        self.on_frame = None                         # called with time.monotonic() after each drawn frame
        self.prep: threading.Thread | None = None    # builds the jobs of a stage; the main thread only draws
        self.fbatch: dict[tuple, list] = {}          # (target, cause) -> [count, first time, item, message]
        self.detail: queue.SimpleQueue = queue.SimpleQueue()   # every failure in full, for the log file
        self.detail_thread: threading.Thread | None = None
        self._grabbed = None                         # last snapshot of the shared state (see snapshot())

    def log(self, msg: str) -> None:
        line = f"{time.strftime('%H:%M:%S')} {lawgo.scrub(msg, self.key)}"
        self.logs.append(line)                       # a deque: append needs no lock
        if self.plain:
            print(line, flush=True)

    def ledger_of(self, name: str) -> ledgers.Ledger:
        led = self.ledgers.get(name)
        if led is None:
            with self._ledger_lock:
                led = self.ledgers.get(name)
                if led is None:
                    led = self.ledgers[name] = ledgers.Ledger(self.store.root, name)
        return led

    def halt(self, why: str) -> None:
        with self.cond:
            if not self.stop.is_set():
                self.reason = why
                self.stop.set()
                self.log(f"stopping: {why}")
            self.cond.notify_all()

    # ── queue
    def add(self, jobs: list[Job], front: bool = False) -> None:
        """Queue the jobs that are not cached. Known permanent failures are counted and left out (see
        --retry-failed). The folders are scanned before any lock is taken, and the jobs go in CHUNK at a time, so
        no worker or frame waits for a long hold."""
        for folder in {j.spec.folder for j in jobs}:
            self.store.stems(folder)
        retry_nm = "no_match" in self.retry_failed
        retry = {x for x in self.retry_failed if x != "no_match"}
        for at in range(0, len(jobs), CHUNK):
            new = []
            with self.cond:
                for j in jobs[at:at + CHUNK]:
                    name = j.spec.name
                    s = self.stats[name]
                    key = (j.spec.folder, j.stem)
                    if key in self.queued:
                        continue
                    self.queued.add(key)
                    led = self.ledger_of(name)
                    cached = j.stem in self.store.stems(j.spec.folder)
                    if cached and retry_nm and led.status(j.stem) == ledgers.NO_MATCH:
                        cached = False
                    if not cached and led.skips(j.stem, retry, self.retry_older):
                        s["known"] += 1
                        continue
                    s["total"] += 1
                    if cached:
                        s["cached"] += 1
                    elif name in self.skipped:
                        s["skipped"] += 1
                    elif s["purged"]:
                        s["dropped"] += 1
                    else:
                        new.append(j)
                if front:
                    self.queue.extendleft(reversed(new))
                else:
                    self.queue.extend(new)
                self.cond.notify_all()

    def purge(self, name: str, what: str) -> int:
        """Take every queued job of a target out in one pass under one lock hold, and count them as `what`
        ("dropped" or "skipped"). The workers never see them."""
        with self.cond:
            keep = collections.deque(j for j in self.queue if j.spec.name != name)
            n = len(self.queue) - len(keep)
            self.queue = keep
            self.stats[name][what] += n
            if what == "dropped":
                self.stats[name]["purged"] = True       # later jobs of this target are counted, not queued
        return n

    def build_stage(self, stage: int) -> None:
        """Runs on its own thread: reading answers and scanning folders never delays a frame."""
        self.stage = stage
        todo = [s for s in self.chosen if s.stage == stage]
        for k, spec in enumerate(todo, 1):
            if self.stop.is_set():
                break
            self.preparing = f"{spec.name} {k}/{len(todo)}"
            self.log(f"stage {stage}: preparing {spec.name} ({k}/{len(todo)})")
            led = self.ledger_of(spec.name)
            if not led.exists and not led.rows and self.store.stems(spec.folder):
                n = led.backfill(spec.folder)
                if n:
                    self.log(f"{spec.name}: ledger built from {n:,} cached answers and failure records "
                             "(attempts and dates unknown)")
            jobs = jobs_of(spec, self.store, self.catalog)
            if (not jobs and spec.kind in ("body", "term")
                    and self.store.stems(self.catalog[spec.source].folder)):
                self.log(f"WARNING {spec.name}: no ids found in the answers of {spec.source}; check them")
            self.add(jobs)
            s = self.stats[spec.name]
            if s["known"]:
                self.log(f"{spec.name}: {s['known']:,} known failures, not retried "
                         "(--retry-failed [cause...] or --retry-older-than DAYS to ask again)")
            s["built"] = True
        self.preparing = ""

    # ── workers
    def wset(self, i: int | None, state: str, fresh: bool = False, **kw) -> None:
        """What worker i is doing, for the dashboard."""
        if i is None or i >= len(self.wstate):
            return
        w = self.wstate[i]
        if fresh or w["state"] != state:
            w["state"], w["since"] = state, time.monotonic()
        w.update(kw)

    def wait_turn(self, last: float, i: int | None = None) -> bool:
        while not self.stop.is_set():
            now = time.monotonic()
            if not self.paused and now >= self.cooldown and now >= last + self.gap:
                return True
            self.wset(i, "paused" if self.paused else "cooldown" if now < self.cooldown else "gap")
            self.stop.wait(0.05)
        return False

    def work(self, i: int) -> None:
        last = 0.0
        while not self.stop.is_set():
            with self.cond:
                if i >= self.n_workers or not self.queue:
                    self.wset(i, "parked" if i >= self.n_workers else "idle", target="", item="", attempt=0)
                    self.cond.wait(0.2)
                    continue
                job = self.queue.popleft()
                if job.spec.name in self.skipped:
                    self.stats[job.spec.name]["skipped"] += 1
                    continue
                if dropped(self.stats[job.spec.name]):
                    self.stats[job.spec.name]["dropped"] += 1
                    continue
                if self.limit and self.asked >= self.limit:
                    self.queue.appendleft(job)
                    self.halt(f"--limit {self.limit} reached")
                    break
                self.asked += 1
                self.in_flight += 1
                self.wset(i, "gap", target=job.spec.name, item=job.stem, attempt=0)
            try:
                last = self.do(job, last, i)
            except Exception as e:  # noqa: BLE001 — full disk and the like
                self.halt(f"{type(e).__name__}: {e}")
            finally:
                with self.cond:
                    self.in_flight -= 1
                    self.cond.notify_all()
        self.wset(i, "stopped", target="", item="")

    # a subclass that must never replace a file overrides these two
    def held(self, job: Job) -> bool:
        """Asked right before each request: True skips it."""
        return False

    def save(self, job: Job, data: bytes, ext: str) -> bool:
        """Write an answer; False when it was not written because the file is there."""
        write_bytes(self.store.path(job.spec, job.stem, ext), data)
        return True

    def skip_held(self, job: Job, last: float, asked: bool = False) -> float:
        with self.cond:
            self.stats[job.spec.name]["skipped"] += 1
            self.asked -= not asked                     # no request was sent
            self.store.stems(job.spec.folder).add(job.stem)
        return last

    def do(self, job: Job, last: float, i: int | None = None) -> float:
        stats = self.stats[job.spec.name]
        for attempt in range(self.retries + 1):
            if not self.wait_turn(last, i):
                return last
            if self.held(job):
                return self.skip_held(job, last)
            self.wset(i, "request", fresh=True, attempt=attempt + 1)
            sent = time.monotonic()
            try:
                data, ext = request(job, self.key, self.get)
                last = time.monotonic()
                with self.lock:
                    self.lat.append(last - sent)
                    stats["lat"].append(last - sent)
                break
            except Fail as e:
                last = time.monotonic()
                if e.transient and attempt < self.retries:
                    self.note(job, e, last - sent, True, i)
                    self.wset(i, "backoff")
                    self.stop.wait(BACKOFF[min(attempt, len(BACKOFF) - 1)])
                    continue
                self.failure(job, e, last - sent, attempt + 1, i)
                return last
        if not self.save(job, data, ext):
            return self.skip_held(job, last, asked=True)
        nomatch = False
        if ext == ".json" and len(data) < 600:                      # a "no match" answer is a few dozen bytes
            try:
                doc = json.loads(data)
                nomatch = isinstance(doc, dict) and lawgo.no_match(doc)
            except ValueError:
                pass
        with self.cond:
            self.store.stems(job.spec.folder).add(job.stem)
            stats["saved"] += 1
            stats["row"] = 0
            if nomatch:
                stats["nomatch"] += 1
            if stats["nomatch"] == stats["saved"] == NO_MATCH_WARN:
                self.log(f"WARNING {job.spec.name}: the first {NO_MATCH_WARN} answers are all 'no match'; check "
                         "the parameter (the answers are kept; the run goes on)")
            self.row = 0
            self.ok += 1
            stats["last"] = now_iso()
            stats["first"] = stats["first"] or stats["last"]
            now = time.monotonic()
            self.times.append(now)
            stats["times"].append(now)
            stats["bytes"] += len(data)
            stats["last_at"] = now
            self.bytes_run += len(data)
            self.last_ok_at = now
            cell = self.buckets.setdefault(int((now - self.t0) // BUCKET), [0, 0, 0])
            cell[0] += 1
            cell[2] += len(data)
            hour = int((now - self.t0) // 3600)
            self.hours[hour] = self.hours.get(hour, 0) + 1
        self.ledger_of(job.spec.name).record(job.stem, ledgers.NO_MATCH if nomatch else ledgers.ANSWERED, "",
                                             attempt + 1)
        if i is not None and i < len(self.wstate):
            w = self.wstate[i]
            w["ok"] += 1
            w["last"], w["last_ok"], w["last_at"] = f"ok {dashkit.size(len(data))} {last - sent:.2f}s", True, now
        if job.service == "lawSearch.do" and "page" in job.params and job.page == 1 and ext == ".json":
            self.add(later_pages(job, data.decode("utf-8")), front=True)
        return last

    def note(self, job: Job, e: Fail, latency: float, retried: bool, i: int | None = None) -> None:
        """A failed attempt that will be retried: counts per cause, for the dashboard."""
        key = cause_key(e)
        msg = lawgo.scrub(str(e), self.key)[:300]
        now = time.monotonic()
        with self.lock:
            self.lat.append(latency)
            c = self.causes.setdefault(key, {"n": 0, "r": 0})
            c["r"] += 1
            c.update(at=now, target=job.spec.name, item=job.stem, msg=msg)
            self.retried += 1
        if i is not None and i < len(self.wstate):
            w = self.wstate[i]
            w["last"], w["last_ok"], w["last_at"] = f"{key} (retry)", False, now

    def failure(self, job: Job, e: Fail, latency: float = 0.0, tries: int = 1, i: int | None = None) -> None:
        """The final failure of an item. One short lock hold: counters, the cause table, and a tally that is
        written out as one summary line per target and cause per second (flush_failures). The full detail goes to
        the log file."""
        name, key = job.spec.name, cause_key(e)
        msg = lawgo.scrub(str(e), self.key)[:300]                  # outside the lock
        stats, now = self.stats[name], time.monotonic()
        with self.lock:
            self.lat.append(latency)
            c = self.causes.setdefault(key, {"n": 0, "r": 0})
            c["n"] += 1
            c.update(at=now, target=name, item=job.stem, msg=msg)
            self.buckets.setdefault(int((now - self.t0) // BUCKET), [0, 0, 0])[1] += 1
            stats["failed"] += 1
            stats["last"] = now_iso()
            stats["first"] = stats["first"] or stats["last"]
            stats["failures"].append({"item": job.stem, "cause": e.cause, "message": msg[:200]})
            self.failed += 1
            if e.cause != "empty":
                stats["row"] += 1
            # only what says something about the network or the key counts toward stopping everything
            if e.cause in ("network", "bad-json", "bad-body", "not-json") or KEY_REFUSED.search(str(e)):
                self.row += 1
            row, new_drop = self.row, False
            if dropped(stats) and e.cause != "empty" and not stats["purged"]:
                stats["purged"] = new_drop = True
            b = self.fbatch.get((name, key))
            if b is None:
                self.fbatch[(name, key)] = [1, now, job.stem, msg]
            else:
                b[0] += 1
        self.detail.put(f"{now_iso()}\t{name}\t{job.stem}\t{key}\t{msg}")
        self.ledger_of(name).record(job.stem, ledgers.FAILED, key, tries)
        if i is not None and i < len(self.wstate):
            w = self.wstate[i]
            w["fail"] += 1
            w["last"], w["last_ok"], w["last_at"] = key, False, now
        time.sleep(FAIL_YIELD)                                     # a failure that costs no network time must not
        if e.cause == "quota":                                     # starve the drawing thread of the GIL
            self.halt("the API reports a request limit; run again later")
        elif row >= GLOBAL_GUARD:
            self.halt(f"{GLOBAL_GUARD} failures in a row: check the key, the registered IP and the quota")
        elif new_drop:
            n = self.purge(name, "dropped")
            self.log(f"{name}: {stats['row']} failures in a row, dropped for this run ({n:,} queued items removed)")
        elif e.transient and row >= 3:
            self.cooldown = time.monotonic() + min(60.0, 5.0 * row)

    def flush_failures(self, force: bool = False) -> None:
        """One summary line per target and cause, at most one per LOG_EVERY seconds each."""
        now = time.monotonic()
        with self.lock:
            due = [k for k, b in self.fbatch.items() if force or now - b[1] >= LOG_EVERY]
            out = [(k, self.fbatch.pop(k)) for k in due]
        for (name, key), (n, t0, item, msg) in out:
            span = max(1, round(now - t0))
            self.log(f"fail {name} {key} ×{n:,} in {span} s (e.g. {item}: {msg[:90]})" if n > 1
                     else f"fail {name} {item} {key}: {msg[:140]}")

    def start_detail_log(self, run_name: str) -> None:
        path = self.store.root / "_manifests" / f"run-{run_name}.log"

        def writer() -> None:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "a", encoding="utf-8", newline="\n") as fh:
                    while True:
                        try:
                            line = self.detail.get(timeout=0.5)
                        except queue.Empty:
                            fh.flush()
                            continue
                        if line is None:
                            break
                        fh.write(line + "\n")
            except OSError:
                pass

        self.detail_thread = threading.Thread(target=writer, daemon=True, name="detail-log")
        self.detail_thread.start()

    def stop_detail_log(self) -> None:
        if self.detail_thread:
            self.detail.put(None)
            self.detail_thread.join(5)

    def toggle_skip(self, name: str) -> str:
        """Skip a target for this run (its queued items are passed over and come back next run), or undo that."""
        with self.cond:
            if name in self.skipped:
                self.skipped.discard(name)
                msg = f"{name}: no longer skipped (items already passed over come back next run)"
            else:
                self.skipped.add(name)
                msg = f"{name}: skipped for this run"
        if name in self.skipped:
            self.purge(name, "skipped")
        self.log(msg)
        return msg

    # ── manifests
    def manifests(self, run_name: str, argv: list[str], final: bool = False) -> None:
        d = self.store.root / "_manifests"
        commit = getattr(self, "commit", None)
        if commit is None:
            commit = self.commit = git_commit()
        base = {"source": "https://open.law.go.kr (www.law.go.kr/DRF)",
                "license": "law.go.kr Open API terms of use", "visibility": "private", "api_key": "removed",
                "code_commit": commit}
        for led in list(self.ledgers.values()):
            led.save()
        with self.lock:
            snap = {n: {**s, "failures": list(s["failures"])} for n, s in self.stats.items()}
        for name, s in snap.items():
            if not (s["saved"] or s["failed"]):
                continue
            spec = self.catalog[name]
            p = d / f"{name}.json"
            try:
                old = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                old = {}
            doc = {"schema": "lawlean.collection-target/v1", "name": name, "api_target": spec.target,
                   "directory": spec.folder, "parameters": spec.params, **base,
                   "first_request": old.get("first_request") or s["first"], "last_request": s["last"],
                   "files_in_directory": len(self.store.stems(spec.folder)),
                   "last_run": {k: s[k] for k in ("total", "cached", "saved", "failed", "dropped", "skipped", "known",
                                                  "nomatch")},
                   "failures": s["failures"]}
            lawgo.write_atomic(p, json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
        run = {"schema": "lawlean.collection-run/v1", **base, "command": argv, "started": run_name,
               "updated": now_iso(), "finished": final, "stopped": self.reason, "requests": self.asked,
               "saved": self.ok, "failed": self.failed, "targets": [s.name for s in self.chosen]}
        lawgo.write_atomic(d / f"run-{run_name}.json", json.dumps(run, ensure_ascii=False, indent=1) + "\n")

    def manifests_soon(self, run_name: str, argv: list[str]) -> None:
        """Write the manifests and ledgers on a thread of their own (disk and fsync must not delay a frame). One at
        a time; a request made while one runs is covered by the final write."""
        if not self._manifest_busy.acquire(blocking=False):
            return

        def go() -> None:
            try:
                self.manifests(run_name, argv)
            finally:
                self._manifest_busy.release()

        threading.Thread(target=go, daemon=True, name="manifests").start()

    # ── main loop
    def spawn(self) -> None:
        while len(self.workers) < self.n_workers:
            i = len(self.workers)
            self.wstate.append({"i": i, "state": "idle", "since": time.monotonic(), "target": "", "item": "",
                                "attempt": 0, "ok": 0, "fail": 0, "last": "", "last_ok": True, "last_at": None})
            t = threading.Thread(target=self.work, args=(i,), daemon=True)
            self.workers.append(t)
            t.start()

    def run(self, argv: list[str], console=None) -> None:
        """The main thread only draws and does housekeeping, at a fixed rate; it never waits for the workers, and
        the jobs of a stage are built on another thread (the dashboard shows "preparing <target> n/m")."""
        run_name = self.run_name = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        stages = sorted({s.stage for s in self.chosen})
        ticker = dashkit.Ticker(15)
        last_draw, slow_at = [0.0], [0.0]

        def show(force: bool = False) -> None:
            pressed = console.keys()
            for k in pressed:
                console.handle_key(k, self)
            if force or pressed or time.monotonic() - last_draw[0] >= FRAME:
                last_draw[0] = time.monotonic()
                self.disk.poke((self.bytes_run, self.ok))
                console.draw(screen(self, *console.size(), console.ui))
                if self.on_frame:
                    self.on_frame(time.monotonic())

        def prepare(stage: int) -> None:
            try:
                self.build_stage(stage)
            except Exception as e:  # noqa: BLE001
                self.halt(f"preparing stage {stage} failed: {type(e).__name__}: {e}")

        if console:
            self.disk = dashkit.DiskScan(self.store.root)
            self.redraw = show
            console.enter()
        self.start_detail_log(run_name)
        # many busy worker threads would hand the GIL to the drawing thread only every few ms each: a short
        # switch interval keeps the frame gap small (restored when the run ends)
        switch = sys.getswitchinterval()
        sys.setswitchinterval(0.001)
        progress.phase("collecting", unit="request")
        try:
            for stage in stages:
                if self.stop.is_set():
                    break
                self.stage = stage
                self.prep = threading.Thread(target=prepare, args=(stage,), daemon=True, name="prepare")
                self.prep.start()
                while not self.stop.is_set():
                    try:
                        self.spawn()
                        preparing = self.prep.is_alive()
                        with self.lock:
                            if not preparing and not self.queue and not self.in_flight:
                                break
                        if console:
                            show()
                        elif ticker.due():
                            print(status_line(self), flush=True)
                        now = time.monotonic()
                        if now - slow_at[0] >= 0.25:
                            slow_at[0] = now
                            self.apply_controls()
                            self.report()
                            self.flush_failures()
                        if now - self.manifest_at > 60:
                            self.manifest_at = now
                            self.manifests_soon(run_name, argv)
                        self.stop.wait(TICK)
                    except KeyboardInterrupt:
                        self.interrupt()
                if not self.stop.is_set():
                    self.manifests_soon(run_name, argv)
                    self.manifest_at = time.monotonic()
            if not self.stop.is_set():
                self.reason = "finished"
        except KeyboardInterrupt:
            self.halt("interrupted")
        finally:
            self.stop.set()
            with self.cond:
                self.cond.notify_all()                       # idle workers wake now, not after their 0.2 s wait
            try:
                for t in self.workers + ([self.prep] if self.prep else []):
                    while t.is_alive() and not self.force:
                        t.join(TICK)
                        if console:
                            show()
                if console:
                    show(True)
            except KeyboardInterrupt:
                pass
            if console:
                console.leave()
            sys.setswitchinterval(switch)
            self.flush_failures(True)
            self.stop_detail_log()
            with self._manifest_busy:
                self.manifests(run_name, argv, final=True)
            self.report()

    # ── under the daemon (stage lawgo_collect_all); both do nothing when run by hand
    def apply_controls(self) -> None:
        """Hold, workers and gap as the lawlean TUI asks; only a changed value is applied."""
        got = progress.control()
        new = {k: v for k, v in got.items() if self.asked_for.get(k) != v}
        self.asked_for = got
        if "paused" in new and bool(new["paused"]) != self.paused:
            self.key_press("p")
        if "workers" in new:
            self.n_workers = max(1, min(MAX_WORKERS, int(new["workers"])))
        if "gap" in new:
            self.gap = max(0.0, float(new["gap"]))

    def report(self) -> None:
        with self.lock:
            groups = [{"name": n, "done": s["cached"] + s["saved"] + s["failed"], "total": s["total"],
                       "ok": s["saved"], "failed": s["failed"]} for n, s in self.stats.items() if s["total"]]
            lat = sorted(self.lat)
            workers = [dict(w) for w in self.wstate]
        progress.update(done=sum(g["done"] for g in groups), total=sum(g["total"] for g in groups), ok=self.ok,
                        failed=self.failed, note=f"stage {self.stage}", groups=groups,
                        latency=lat[len(lat) // 2] if lat else None,
                        controls={"paused": self.paused, "workers": self.n_workers, "gap": self.gap})
        for w in workers:
            busy = w["state"] not in ("idle", "parked", "stopped")
            progress.worker(f"w{w['i'] + 1}", w["item"] if busy else "", ok=w["ok"], failed=w["fail"],
                            counted=True, state=w["state"])

    def interrupt(self) -> None:
        if self.stop.is_set():
            self.force = True
        self.halt("interrupted; run again to continue")

    def key_press(self, k: str) -> None:
        if k in ("p", " "):
            self.paused = not self.paused
            if self.paused:
                self.paused_at = time.monotonic()
            elif self.paused_at is not None:
                self.paused_total += time.monotonic() - self.paused_at
                self.paused_at = None
            self.log("paused" if self.paused else "resumed")
        elif k in ("+", "="):
            self.n_workers = min(MAX_WORKERS, self.n_workers + 1)
        elif k == "-":
            self.n_workers = max(1, self.n_workers - 1)
        elif k in ("]", "["):
            i = min(range(len(GAPS)), key=lambda j: abs(GAPS[j] - self.gap))
            self.gap = GAPS[max(0, min(len(GAPS) - 1, i + (1 if k == "]" else -1)))]
        elif k in ("q", "\x03"):
            self.interrupt()


# ── display ──────────────────────────────────────────────────────────────────────────────────────────

def hms(s: float) -> str:
    s = int(max(0, s))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def rate_of(c: Collector) -> float:
    now = time.monotonic()
    recent = sum(1 for t in list(c.times) if now - t <= 60)
    return recent / max(1.0, min(60.0, now - c.t0))


def remaining(c: Collector) -> tuple[int, int]:
    """(queued and in flight, guessed requests of the stages not prepared yet)."""
    with c.lock:
        return len(c.queue) + c.in_flight, sum(s.est for s in c.chosen if not c.stats[s.name]["built"])


def status_line(c: Collector) -> str:
    q, later = remaining(c)
    r = rate_of(c)
    return (f"{time.strftime('%H:%M:%S')} stage {c.stage}  saved {c.ok:,} failed {c.failed:,}  {r:.1f}/s  queued {q:,}"
            f" (~{later:,} later)  eta stage {hms(q / r) if r else '-'} all ~{hms((q + later) / r) if r else '-'}"
            f"  workers {c.n_workers} gap {c.gap:g}{'  PAUSED' if c.paused else ''}")


def snapshot(c: Collector) -> dict:
    """Everything the dashboard shows, as plain data (lawgo_dashboard.render)."""
    mono, now = time.monotonic(), time.time()
    # Copy the shared state in one short lock hold. If the workers hold the lock longer than SNAP_WAIT, draw the
    # last copy: a frame never waits for them.
    got = c.lock.acquire(timeout=SNAP_WAIT) if c._grabbed else c.lock.acquire()
    if got:
        try:
            cur = int((mono - c.t0) // BUCKET)
            for k in [k for k in c.buckets if k < cur - 720]:
                del c.buckets[k]
            c._grabbed = ({n: {**{k: v for k, v in s.items() if k not in ("times", "lat", "failures")},
                                "times": list(s["times"]), "lat": list(s["lat"])} for n, s in c.stats.items()},
                          [dict(w) for w in c.wstate], list(c.lat), {k: dict(v) for k, v in c.causes.items()},
                          dict(c.buckets), dict(c.hours), list(c.times), list(c.logs), len(c.queue), c.in_flight)
        finally:
            c.lock.release()
    stats, workers, lat, causes, buckets, hours_d, times, logs, queue, in_flight = c._grabbed
    lat = sorted(lat)
    cur = int((mono - c.t0) // BUCKET)
    cells = [tuple(buckets.get(i, (0, 0, 0))) for i in range(max(0, cur - 239), cur + 1)]
    hours = [hours_d.get(i, 0) for i in range(int((mono - c.t0) // 3600) + 1)]
    up = mono - c.t0
    paused = c.paused_total + (mono - c.paused_at if c.paused and c.paused_at is not None else 0.0)
    active = max(1.0, up - paused)

    def window_rate(ts: list[float], w: float) -> float:
        return sum(1 for t in ts if mono - t <= w) / max(1.0, min(w, up))

    r10m = sum(x[0] for x in cells[-60:]) / max(1.0, min(600.0, up))
    rates = {"10s": window_rate(times, 10), "1m": window_rate(times, 60), "10m": r10m, "avg": c.ok / active}
    speed = rates["10m"] or rates["avg"]
    busy = {w["target"] for w in workers if w["state"] not in ("idle", "parked", "stopped") and w["target"]}

    # disk
    d = c.disk
    res = d.result if d else None
    disk_now = files_now = None
    if res:
        disk_now = res[0] + c.bytes_run - res[3][0]
        files_now = res[1] + c.ok - res[3][1]
    avg_file = (disk_now / files_now if files_now else None) or (c.bytes_run / c.ok if c.ok else None)
    folders = d.folders if d else {}
    if mono - c._free[0] > 5:
        c._free = (mono, dashkit.disk_free(c.store.root))

    targets, cum, to_come, any_size = [], 0, 0.0, False
    for spec in c.chosen:
        x = stats[spec.name]
        built = x["built"]
        total = x["total"] if built else spec.est
        done = x["cached"] + x["saved"] + x["failed"] + x["dropped"] + x["skipped"] if built else 0
        left = max(0, total - done)
        if spec.name in c.skipped:
            status = "skipped"
        elif built and dropped(x):
            status = "dropped"
        elif not built:
            status = "waiting"
        elif total == 0:
            status = "no ids"
        elif left == 0:
            status = "done"
        elif spec.name in busy:
            status = "now"
        else:
            status = "queued"
        eta = None
        if status in ("now", "queued", "waiting") and left:
            cum += left
            eta = cum / speed if speed else None
            fb = folders.get(spec.folder, [0, 0])
            avg = (x["bytes"] / x["saved"] if x["saved"] >= 5 else fb[0] / fb[1] if fb[1] else avg_file)
            if avg:
                to_come += left * avg
                any_size = True
        tl = sorted(x["lat"])
        targets.append({"name": spec.name, "stage": spec.stage, "kind": spec.kind, "folder": spec.folder,
                        "built": built, "guess": not built, "total": total, "done": done, "left": left,
                        "cached": x["cached"], "saved": x["saved"], "failed": x["failed"], "dropped": x["dropped"],
                        "skipped": x["skipped"], "bytes": x["bytes"], "status": status, "eta": eta,
                        "rate": window_rate(x["times"], 60) if x["times"] else 0.0,
                        "p50": tl[len(tl) // 2] if tl else 0.0, "_cum": cum,
                        "last_age": mono - x["last_at"] if x["last_at"] else None})

    stage_nums = sorted({s.stage for s in c.chosen})
    stages = []
    for n in stage_nums:
        ts = [t for t in targets if t["stage"] == n]
        total, done = sum(t["total"] for t in ts), sum(t["done"] for t in ts)
        built = all(t["built"] for t in ts)
        open_ = [t for t in ts if t["eta"] is not None]
        if n < c.stage or (built and not open_ and n <= c.stage):
            status = "done"
        elif n == c.stage:
            status = "now"
        elif n == next((m for m in stage_nums if m > c.stage), None):
            status = "next"
        else:
            status = "later"
        short, desc = STAGES.get(n, (f"stage {n}", f"stage {n}"))
        stages.append({"n": n, "short": short, "desc": desc, "targets": len(ts), "total": total, "done": done,
                       "guess": not built, "status": status,
                       "eta": max(t["_cum"] for t in open_) / speed if open_ and speed else None})

    o = {k: sum(t[k] for t in targets) for k in ("done", "total", "saved", "cached", "failed", "dropped", "skipped")}
    o["left"] = sum(t["left"] for t in targets if t["status"] in ("now", "queued", "waiting"))
    o["later"] = sum(t["total"] for t in targets if not t["built"])
    o["guess"] = any(not t["built"] for t in targets)

    state = ("FINISHED" if c.reason == "finished" else
             ("STOPPING" if any(t.is_alive() for t in c.workers) else "STOPPED") if c.stop.is_set() else
             "PREPARING" if c.preparing else "PAUSED" if c.paused else
             "COOLDOWN" if mono < c.cooldown else "RUNNING")
    free = c._free[1]
    disk = {"root": str(c.store.root), "bytes": disk_now, "files": files_now, "scanning": bool(d and d.scanning),
            "scan_age": mono - res[2] if res else None, "partial": list(d.partial) if d else [0, 0],
            "avg_file": avg_file, "free": free[0] if free else None, "disk_total": free[1] if free else None,
            "to_come": to_come if any_size or o["left"] == 0 else None,
            "projected": disk_now + to_come if disk_now is not None and (any_size or o["left"] == 0) else None}
    ws = []
    for w in workers:
        st = w["state"]
        if st == "idle" and w["i"] >= c.n_workers:
            st = "parked"
        ws.append({**w, "state": st, "age": mono - w["since"],
                   "item": w["item"], "last_age": mono - w["last_at"] if w["last_at"] else None})
    cause_rows = [{"cause": k, "n": v["n"], "r": v["r"], "age": mono - v["at"], "target": v["target"],
                   "item": v["item"], "msg": lawgo.scrub(v["msg"], c.key), "hint": dash.HINTS.get(k, "")}
                  for k, v in sorted(causes.items(), key=lambda kv: -kv[1]["at"])]
    return {
        "now": now, "mono": mono, "state": state, "reason": c.reason or (f"preparing {c.preparing}" if c.preparing
                                                                          else ""),
        "up": up, "paused_total": paused, "started": c.started, "run_name": c.run_name,
        "stage": c.stage, "n_stages": len(stage_nums), "n_targets": len(c.chosen),
        "stage_pos": stage_nums.index(c.stage) + 1 if c.stage in stage_nums else 0,
        "all": o, "eta": o["left"] / speed if speed and o["left"] else (0.0 if not o["left"] and c.stage else None),
        "rates": rates, "cells": [(x[0], x[1]) for x in cells], "hours": hours,
        "bytes_10m": sum(x[2] for x in cells[-60:]) * 600 / max(1.0, min(600.0, up)),
        "asked": c.asked, "ok": c.ok, "retried": c.retried, "bytes_run": c.bytes_run, "queue": queue,
        "in_flight": in_flight, "last_ok_age": mono - c.last_ok_at if c.last_ok_at else None,
        "stages": stages, "targets": targets, "workers": ws, "lat": lat, "causes": cause_rows,
        "net": {"causes": {k: v["n"] + v["r"] for k, v in causes.items()}, "quota": "quota" in causes},
        "row": c.row, "guard": GLOBAL_GUARD, "cooldown_left": max(0.0, c.cooldown - mono), "paused": c.paused,
        "disk": disk, "logs": logs,
        "n_workers": c.n_workers, "max_workers": MAX_WORKERS, "gap": c.gap, "gaps": GAPS, "retries": c.retries,
        "backoff": BACKOFF, "limit": c.limit, "target_guard": (TARGET_GUARD, TARGET_GUARD_ANSWERED),
        "manifest_age": mono - c.manifest_at,
    }


def screen(c: Collector, cols: int, rows: int, ui: dict | None = None) -> list[str]:
    """The dashboard as `rows` lines; the key is scrubbed from every line once more."""
    return [lawgo.scrub(x, c.key) for x in dash.render(snapshot(c), cols, rows, ui)]


# ── dry run and probe ────────────────────────────────────────────────────────────────────────────────

def dry_run(store: Store, chosen: list[Spec], catalog: dict[str, Spec], workers: int, gap: float) -> list[tuple]:
    """(stage, target, requests left, is a guess)."""
    rows = []
    for s in chosen:
        source_ready = not s.source or bool(store.stems(catalog[s.source].folder))
        if s.kind == "law":
            source_ready = bool(store.stems("lawList"))
        jobs = jobs_of(s, store, catalog) if source_ready or s.kind == "delegated" else []
        led = ledgers.Ledger(store.root, s.name)
        left = sum(j.stem not in store.stems(s.folder) and not led.skips(j.stem, set(), None) for j in jobs)
        guess = not source_ready and not left
        if s.kind == "list" and any(j.stem not in store.stems(s.folder) for j in jobs if j.page == 1):
            left, guess = max(left, s.est), True
        if s.kind == "files":
            guess = True
            left = left or s.est
        if s.kind == "law" and not source_ready:
            left, guess = max(0, s.est - len(store.stems(s.folder))), True
        elif guess:
            left = s.est
        rows.append((s.stage, s.name, left, guess))
    total = sum(r[2] for r in rows)
    for stage, name, left, guess in rows:
        print(f"{stage:>2}  {name:<24} {'~' if guess else ' '}{left:>9,}")
    low, high = (total * (s + gap) / workers / 3600 for s in (1.0, 2.0))
    print(f"total about {total:,} requests; {workers} workers, gap {gap:g}, 1 to 2 s per answer (assumed): "
          f"about {low:.0f} to {high:.0f} h. '~' are guesses, not measurements.")
    done = 0
    for stage in sorted({r[0] for r in rows}):
        done += sum(r[2] for r in rows if r[0] == stage)
        print(f"  through stage {stage:>2}: {done:>10,} requests, about {done * (1.0 + gap) / workers / 3600:.1f} h")
    return rows


def probe(store: Store, chosen: list[Spec], catalog: dict[str, Spec], key: str, get, gap: float = 0.2) -> list[dict]:
    """One request per spec. Answers go to _probe/, never into the data directories."""
    out: list[dict] = []
    seen_rows: dict[str, list] = {}
    serials, _ = store.delegation()
    laws = store.laws()
    links: list[Job] = []

    def sample_rows(spec: Spec) -> list:
        if spec.name not in seen_rows:
            run_one(spec, list_job(spec, *spec.variants[0]))
        return seen_rows.get(spec.name, [])

    def run_one(spec: Spec, job: Job) -> None:
        res = {"target": spec.name, "api_target": spec.target, "result": "ok", "detail": ""}
        try:
            for attempt in range(3):
                try:
                    data, ext = request(job, key, get)
                    break
                except Fail as e:
                    if not e.transient or attempt == 2:
                        raise
                    time.sleep(gap * 10)
            write_bytes(store.root / "_probe" / f"{spec.name}{ext}", data)
            res["detail"] = f"{len(data):,} bytes"
            if ext == ".json":
                doc = json.loads(data)
                if spec.kind == "list":
                    rows = [d for d in lawgo.dicts(doc) if spec.id_fields and d.get(spec.id_fields[0])]
                    seen_rows[spec.name] = rows
                    res["detail"] += f", total {total_of(doc):,}"
                    if spec.id_fields:
                        res["detail"] += f", rows with {spec.id_fields[0]}: {len(rows)}"
                        if not rows:
                            res["result"] = "CHECK"
                    for d in lawgo.dicts(doc):
                        links.extend(Job(catalog["files"], stem, url=url) for stem, url in file_links(d))
                elif lawgo.no_match(doc):
                    # the sample came from a list, so a term service should know it
                    res["result"] = "CHECK" if spec.kind == "term" else "no-match"
        except Fail as e:
            res["result"], res["detail"] = e.cause.upper(), str(e)[:160]
        if spec.kind == "list":
            seen_rows.setdefault(spec.name, [])
        out.append(res)
        print(f"{res['result']:<10} {spec.name:<24} {res['detail']}", flush=True)
        time.sleep(gap)

    for spec in chosen:
        job = None
        if spec.kind == "list":
            sample_rows(spec)
            continue
        if spec.kind == "days":
            job = jobs_of(spec, store, catalog, dt.date.today() - dt.timedelta(days=2))[0]
        elif spec.kind == "months":
            job = jobs_of(spec, store, catalog)[0]
        elif spec.kind == "law":
            if not laws:
                for d in sample_rows(catalog["lawList"]):
                    laws.append({"uid": "L" + str(d.get("법령ID", "")).zfill(6), "law_id": str(d.get("법령ID", "")),
                                 "mst": str(d.get("법령일련번호", "")), "kind": str(d.get("법령구분명", ""))})
            pick = [x for x in laws if not spec.only or x["kind"] == spec.only]
            job = law_job(spec, pick[0]) if pick else None
        elif spec.kind == "files":
            job = links[0] if links else None
        elif spec.kind == "delegated" and serials[spec.target]:
            job = body_job(spec, (max(serials[spec.target]),))
        else:
            rows = sample_rows(catalog[spec.source])
            if rows and spec.kind == "term":
                values = term_values(spec, rows)
                job = term_job(spec, values[0]) if values else None
            elif rows:
                job = body_job(spec, tuple(str(rows[0].get(x, "")) for x in spec.id_fields))
        if job is None:
            out.append({"target": spec.name, "api_target": spec.target, "result": "NO-SAMPLE", "detail": ""})
            print(f"{'NO-SAMPLE':<10} {spec.name}", flush=True)
            continue
        run_one(spec, job)
    lawgo.write_atomic(store.root / "_probe" / "report.json",
                       json.dumps({"date": now_iso(), "results": out}, ensure_ascii=False, indent=1) + "\n")
    bad = [r for r in out if r["result"] not in ("ok", "no-match")]
    print(f"\n{len(out) - len(bad)} of {len(out)} answered as expected; {len(bad)} to check: "
          + ", ".join(f"{r['target']}({r['result']})" for r in bad))
    print(f"answers: {store.root / '_probe'}")
    return out


# ── command line ─────────────────────────────────────────────────────────────────────────────────────

# collected only when named in --targets (owner): current texts already held in the pinned local corpora,
# and past versions, not needed for now
SKIP_BY_DEFAULT = ("law", "admrul", "ordin",
                   "eflawHist", "admrulHistList", "ordinHistList", "schoolHistList",
                   "admrulHist", "ordinHist", "schoolHist", "lsHstInf", "lsJoHstInf")


def select(names: str, everything: list[Spec]) -> list[Spec]:
    """The chosen specs plus the lists their ids come from."""
    catalog = {s.name: s for s in everything}
    if not names:
        return [s for s in everything if s.name not in SKIP_BY_DEFAULT]
    want = [n for n in names.split(",") if n]
    unknown = [n for n in want if n not in catalog]
    if unknown:
        sys.exit(f"--targets: unknown {', '.join(unknown)} (see --list)")
    chosen = set(want)
    for n in want:
        s = catalog[n]
        chosen.update(x for x in (s.source, *s.sources) if x)
        if s.kind == "law":
            chosen.add("lawList")
    return [s for s in everything if s.name in chosen]


def retry_set(values: list[str] | None) -> frozenset:
    """--retry-failed values: none given on the command line -> nothing; no value or 'all' -> every cause."""
    if values is None:
        return frozenset()
    if not values or "all" in values:
        return frozenset({"*"})
    return frozenset(v.replace("-", "_") if v.replace("-", "_") == "no_match" else v for v in values)


def main(argv: list[str] | None = None, *, get=None, key: str | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--targets", default="", help="comma list of target names (--list shows them)")
    ap.add_argument("--list", action="store_true", help="show the targets in priority order")
    ap.add_argument("--probe", action="store_true", help="one request per target")
    ap.add_argument("--dry-run", action="store_true", help="count what is left, no network")
    ap.add_argument("--limit", type=int, default=0, help="stop after N requests")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--gap", type=float, default=0.2, help="pause of each worker between requests (seconds)")
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--retry-failed", nargs="*", metavar="CAUSE", default=None,
                    help="ask again for items that failed for a permanent cause (refused, not-a-file, empty, "
                         "not-json): no value or 'all' for every cause, or name them. 'no_match' asks again for "
                         "items the API said do not exist. Network-type failures are always retried.")
    ap.add_argument("--retry-older-than", type=int, metavar="DAYS",
                    help="also ask again for permanent failures last tried more than DAYS days ago")
    ap.add_argument("--plain", action="store_true", help="status lines instead of the dashboard")
    ap.add_argument("--glyphs", choices=("auto", "unicode", "basic", "ascii"), default="auto",
                    help="dashboard characters (auto: ascii in a classic console with a CJK code page)")
    ap.add_argument("--no-color", action="store_true", help="dashboard without colours (also NO_COLOR)")
    ap.add_argument("--cache", type=Path, help="default: <workspace>/data/collection/lawgo-api")
    ap.add_argument("--workspace", type=Path, help="default: found from the script's location")
    ap.add_argument("--summary", type=Path, help="also write the counts of this run to this file")
    a = ap.parse_args(argv)
    ws = a.workspace or find_workspace()
    store = Store(a.cache or ws / "data" / "collection" / lawgo.COLLECTION, ws)
    everything = specs()
    catalog = {s.name: s for s in everything}
    chosen = select(a.targets, everything)
    if a.list:
        for s in chosen:
            print(f"{s.stage:>2}  {s.name:<24} {s.kind:<10} {s.target}")
        return 0
    print(f"cache: {store.root}", flush=True)
    if a.dry_run:
        rows = dry_run(store, chosen, catalog, a.workers, a.gap)
        if a.summary:
            lawgo.write_atomic(a.summary, json.dumps({"stopped": "dry-run", "targets": len(rows)}) + "\n")
        return 0
    key = key if key is not None else config.get_secret(lawgo.KEY_NAME)
    if not key:
        sys.exit(f"{lawgo.KEY_NAME} is not set (environment or ~/.lawlean/secrets.json)")
    get = get or http_get
    if a.probe:
        out = probe(store, chosen, catalog, key, get, a.gap)
        if a.summary:
            lawgo.write_atomic(a.summary, json.dumps({"stopped": "probe", "results": dict(collections.Counter(
                r["result"] for r in out))}) + "\n")
        return 0 if all(r["result"] in ("ok", "no-match") for r in out) else 1
    retry = retry_set(a.retry_failed)
    use_tui = dashkit.use_tui(a.plain)
    workers = max(1, min(MAX_WORKERS, a.workers))
    c = Collector(store, chosen, catalog, key, get, workers, max(0.0, a.gap), max(0, a.retries), a.limit,
                  plain=not use_tui, retry_failed=retry, retry_older=a.retry_older_than)
    board = dash.LawgoDashboard(a.glyphs, False if a.no_color else None) if use_tui else None
    c.run(list(argv if argv is not None else sys.argv[1:]), board)
    print(f"{c.reason}: requests {c.asked:,}, saved {c.ok:,}, failed {c.failed:,}")
    if a.summary:
        lawgo.write_atomic(a.summary, json.dumps({"stopped": c.reason, "requests": c.asked, "saved": c.ok,
                                                  "failed": c.failed}) + "\n")
    for name, s in c.stats.items():
        if s["failed"]:
            last = s["failures"][-1]
            print(f"  {name}: failed {s['failed']:,}, dropped {s['dropped']:,}; last {last['cause']}: "
                  f"{last['message']}")
    if c.reason != "finished":
        print("run the same command to continue")
    return 0 if c.reason == "finished" and not c.failed else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
