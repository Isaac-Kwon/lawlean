"""Collect everything the law.go.kr Open API offers (except case law) as raw responses, with a live dashboard.

  python scripts/collect_lawgo_all.py --probe          # one request per service: layout and refusals
  python scripts/collect_lawgo_all.py                  # collect; run again to continue
  python scripts/collect_lawgo_all.py --dry-run        # what is left, no network

Needs LAWGO_OC (environment or ~/.lawlean/secrets.json). The key is never written or shown: responses and messages
are scrubbed. What is collected and in which order: lawgo_catalog.py.

Official English law names only (rows carry 법령명영문): --targets elawList

Output: <workspace>/data/collection/lawgo-api/<dir>/... (one raw response per request; existing files are not asked
again), _manifests/<target>.json (request dates, counts, failures), _manifests/run-<time>.json, _probe/.

Dashboard keys: p or space pause/resume, + - workers, ] [ gap, q quit safely (again: now). Ctrl+C acts like q.
Without a terminal, or with --plain, progress is printed as lines.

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
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

from lawgo_catalog import Spec, specs  # noqa: E402
from lawlean.llmops import lawgo  # noqa: E402
from lawlean.platform import config  # noqa: E402

PAGE = 100
TARGET_GUARD = 10
TARGET_GUARD_ANSWERED = 200
GLOBAL_GUARD = 40
MAX_WORKERS = 32
GAPS = (0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0)
BACKOFF = (3.0, 15.0, 45.0)
FILE_HOST = "https://www.law.go.kr"
EXTS = (".json", ".html", ".xml", ".pdf", ".hwp", ".hwpx", ".bin")
KEY_REFUSED = re.compile("검증에 실패|인증")
QUOTA = re.compile(r"한도|초과|일일.*(횟수|건수)|quota|too many", re.I)
FILE_LINK = re.compile(r"(/(?:LSW/)?)flDownload\.do\?([^\"' <>]*)")
LINK_NUMBER = re.compile(r"[?&](?:MST|ID)=(\d+)")
TERM_NO_MATCH_GUARD = 100            # a term target whose first answers are all "no match" asks the wrong thing


def find_workspace() -> Path:
    for p in HERE.parents:
        if (p / "data" / "legalize-kr").is_dir() or (p / "data" / "collection").is_dir():
            return p
    return HERE.parents[1]


def http_get(url: str, timeout: float = 90) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lawlean"}), timeout=timeout) as r:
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


def dropped(stats: dict) -> bool:
    if stats["saved"] >= TERM_NO_MATCH_GUARD and stats["nomatch"] == stats["saved"]:
        return True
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
    if lawgo.no_match(doc):
        # an id taken from a list must have a body: do not cache "no match" for it, or a wrong parameter would
        # fill the directory with nothing
        if job.spec.kind == "body" or (job.spec.kind == "term" and job.spec.id_param == "trmSeqs"):
            raise Fail("no-match", json.dumps(doc, ensure_ascii=False)[:200])
    # a refusal holds only texts; the English law body is {"Law": {...}}
    elif set(doc) <= {"result", "msg", "Law"} and not isinstance(doc.get("Law"), (dict, list)):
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
                 workers: int = 8, gap: float = 0.2, retries: int = 2, limit: int = 0, plain: bool = True):
        self.store, self.chosen, self.catalog, self.key, self.get = store, chosen, catalog, key, get
        self.n_workers, self.gap, self.retries, self.limit, self.plain = workers, gap, retries, limit, plain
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
                               "first": "", "last": "", "failures": collections.deque(maxlen=200), "built": False}
                      for s in chosen}
        self.queued: set[tuple] = set()
        self.workers: list[threading.Thread] = []
        self.items: dict[int, str] = {}
        self.logs: collections.deque = collections.deque(maxlen=200)
        self.times: collections.deque = collections.deque(maxlen=3000)
        self.t0 = time.monotonic()
        self.manifest_at = time.monotonic()

    def log(self, msg: str) -> None:
        line = f"{time.strftime('%H:%M:%S')} {lawgo.scrub(msg, self.key)}"
        with self.lock:
            self.logs.append(line)
        if self.plain:
            print(line, flush=True)

    def halt(self, why: str) -> None:
        with self.cond:
            if not self.stop.is_set():
                self.reason = why
                self.stop.set()
                self.log(f"stopping: {why}")
            self.cond.notify_all()

    # ── queue
    def add(self, jobs: list[Job], front: bool = False) -> None:
        with self.cond:
            new = []
            for j in jobs:
                s = self.stats[j.spec.name]
                key = (j.spec.folder, j.stem)
                if key in self.queued:
                    continue
                self.queued.add(key)
                s["total"] += 1
                if j.stem in self.store.stems(j.spec.folder):
                    s["cached"] += 1
                else:
                    new.append(j)
            if front:
                self.queue.extendleft(reversed(new))
            else:
                self.queue.extend(new)
            self.cond.notify_all()

    def build_stage(self, stage: int) -> None:
        self.stage = stage
        for spec in self.chosen:
            if spec.stage == stage:
                self.log(f"stage {stage}: preparing {spec.name}")
                jobs = jobs_of(spec, self.store, self.catalog)
                if (not jobs and spec.kind in ("body", "term")
                        and self.store.stems(self.catalog[spec.source].folder)):
                    self.log(f"WARNING {spec.name}: no ids found in the answers of {spec.source}; check them")
                self.add(jobs)
                self.stats[spec.name]["built"] = True

    # ── workers
    def wait_turn(self, last: float) -> bool:
        while not self.stop.is_set():
            now = time.monotonic()
            if not self.paused and now >= self.cooldown and now >= last + self.gap:
                return True
            self.stop.wait(0.05)
        return False

    def work(self, i: int) -> None:
        last = 0.0
        while not self.stop.is_set():
            with self.cond:
                if i >= self.n_workers or not self.queue:
                    self.items[i] = ""
                    self.cond.wait(0.2)
                    continue
                job = self.queue.popleft()
                if dropped(self.stats[job.spec.name]):
                    self.stats[job.spec.name]["dropped"] += 1
                    continue
                if self.limit and self.asked >= self.limit:
                    self.queue.appendleft(job)
                    self.halt(f"--limit {self.limit} reached")
                    break
                self.asked += 1
                self.in_flight += 1
                self.items[i] = f"{job.spec.name} {job.stem}"
            try:
                last = self.do(job, last)
            except Exception as e:  # noqa: BLE001 — full disk and the like
                self.halt(f"{type(e).__name__}: {e}")
            finally:
                with self.cond:
                    self.in_flight -= 1
                    self.cond.notify_all()
        self.items[i] = ""

    def do(self, job: Job, last: float) -> float:
        stats = self.stats[job.spec.name]
        for attempt in range(self.retries + 1):
            if not self.wait_turn(last):
                return last
            try:
                data, ext = request(job, self.key, self.get)
                last = time.monotonic()
                break
            except Fail as e:
                last = time.monotonic()
                if e.transient and attempt < self.retries:
                    self.stop.wait(BACKOFF[min(attempt, len(BACKOFF) - 1)])
                    continue
                self.failure(job, e)
                return last
        write_bytes(self.store.path(job.spec, job.stem, ext), data)
        with self.cond:
            self.store.stems(job.spec.folder).add(job.stem)
            stats["saved"] += 1
            stats["row"] = 0
            if job.spec.kind == "term" and ext == ".json" and lawgo.no_match(json.loads(data)):
                stats["nomatch"] += 1
                if stats["nomatch"] == stats["saved"] == TERM_NO_MATCH_GUARD:
                    self.log(f"WARNING {job.spec.name}: the first {TERM_NO_MATCH_GUARD} answers are all 'no match'; "
                             "dropped for this run. Check the parameter, then delete its directory")
            self.row = 0
            self.ok += 1
            stats["last"] = now_iso()
            stats["first"] = stats["first"] or stats["last"]
            self.times.append(time.monotonic())
        if job.service == "lawSearch.do" and "page" in job.params and job.page == 1 and ext == ".json":
            self.add(later_pages(job, data.decode("utf-8")), front=True)
        return last

    def failure(self, job: Job, e: Fail) -> None:
        stats = self.stats[job.spec.name]
        with self.cond:
            stats["failed"] += 1
            stats["last"] = now_iso()
            stats["first"] = stats["first"] or stats["last"]
            stats["failures"].append({"item": job.stem, "cause": e.cause, "message": str(e)[:200]})
            self.failed += 1
            if e.cause != "empty":
                stats["row"] += 1
            # only what says something about the network or the key counts toward stopping everything
            if e.cause in ("network", "bad-json", "bad-body", "not-json") or KEY_REFUSED.search(str(e)):
                self.row += 1
        self.log(f"fail {job.spec.name} {job.stem} {e.cause}: {e}")
        if e.cause == "quota":
            self.halt("the API reports a request limit; run again later")
        elif self.row >= GLOBAL_GUARD:
            self.halt(f"{GLOBAL_GUARD} failures in a row: check the key, the registered IP and the quota")
        elif dropped(stats) and e.cause != "empty":
            self.log(f"{job.spec.name}: {stats['row']} failures in a row, dropped for this run")
        elif e.transient and self.row >= 3:
            self.cooldown = time.monotonic() + min(60.0, 5.0 * self.row)

    # ── manifests
    def manifests(self, run_name: str, argv: list[str], final: bool = False) -> None:
        d = self.store.root / "_manifests"
        commit = getattr(self, "commit", None)
        if commit is None:
            commit = self.commit = git_commit()
        base = {"source": "https://open.law.go.kr (www.law.go.kr/DRF)",
                "license": "law.go.kr Open API terms of use", "visibility": "private", "api_key": "removed",
                "code_commit": commit}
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
                   "last_run": {k: s[k] for k in ("total", "cached", "saved", "failed", "dropped")},
                   "failures": s["failures"]}
            lawgo.write_atomic(p, json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
        run = {"schema": "lawlean.collection-run/v1", **base, "command": argv, "started": run_name,
               "updated": now_iso(), "finished": final, "stopped": self.reason, "requests": self.asked,
               "saved": self.ok, "failed": self.failed, "targets": [s.name for s in self.chosen]}
        lawgo.write_atomic(d / f"run-{run_name}.json", json.dumps(run, ensure_ascii=False, indent=1) + "\n")

    # ── main loop
    def run(self, argv: list[str], console=None) -> None:
        run_name = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        stages = sorted({s.stage for s in self.chosen})
        last_status = 0.0
        if console:
            console.enter()
        try:
            for stage in stages:
                if self.stop.is_set():
                    break
                self.build_stage(stage)
                while not self.stop.is_set():
                    try:
                        while len(self.workers) < self.n_workers:
                            t = threading.Thread(target=self.work, args=(len(self.workers),), daemon=True)
                            self.workers.append(t)
                            t.start()
                        with self.lock:
                            if not self.queue and not self.in_flight:
                                break
                        if console:
                            for k in console.keys():
                                self.key_press(k)
                            console.draw(screen(self, *console.size()))
                        elif time.monotonic() - last_status >= 15:
                            last_status = time.monotonic()
                            print(status_line(self), flush=True)
                        if time.monotonic() - self.manifest_at > 60:
                            self.manifest_at = time.monotonic()
                            self.manifests(run_name, argv)
                        with self.cond:
                            self.cond.wait(0.25)
                    except KeyboardInterrupt:
                        self.interrupt()
                if not self.stop.is_set():
                    self.manifests(run_name, argv)
            if not self.stop.is_set():
                self.reason = "finished"
        except KeyboardInterrupt:
            self.halt("interrupted")
        finally:
            self.stop.set()
            try:
                for t in self.workers:
                    while t.is_alive() and not self.force:
                        t.join(0.3)
            except KeyboardInterrupt:
                pass
            if console:
                console.leave()
            self.manifests(run_name, argv, final=True)

    def interrupt(self) -> None:
        if self.stop.is_set():
            self.force = True
        self.halt("interrupted; run again to continue")

    def key_press(self, k: str) -> None:
        if k in ("p", " "):
            self.paused = not self.paused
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


def clip(s: str, width: int) -> str:
    out, n = [], 0
    for ch in s:
        n += 2 if unicodedata.east_asian_width(ch) in "WF" else 1
        if n > width:
            break
        out.append(ch)
    return "".join(out)


def bar(done: int, total: int, width: int = 20) -> str:
    k = int(width * done / total) if total else 0
    return "#" * k + "." * (width - k)


def screen(c: Collector, cols: int, rows: int) -> list[str]:
    q, later = remaining(c)
    r = rate_of(c)
    state = "STOPPING" if c.stop.is_set() else "PAUSED" if c.paused else "COOLDOWN" if time.monotonic() < c.cooldown \
        else "RUNNING"
    with c.lock:
        stats = [(s, dict(c.stats[s.name])) for s in c.chosen]
        items = [c.items.get(i, "") for i in range(c.n_workers)]
        logs = list(c.logs)
    done = sum(s["cached"] + s["saved"] + s["failed"] for _, s in stats)
    total = sum(s["total"] for _, s in stats)
    out = [f"lawgo collect all  {state}  up {hms(time.monotonic() - c.t0)}  stage {c.stage}  workers {c.n_workers}"
           f"  gap {c.gap:g}s",
           f"prepared [{bar(done, total, 30)}] {done:,}/{total:,}  not prepared ~{later:,}",
           f"saved {c.ok:,}  failed {c.failed:,}  {r:.1f} req/s  eta this stage {hms(q / r) if r else '-'}"
           f"  everything ~{hms((q + later) / r) if r else '-'} (guess)", ""]
    active = [(s, x) for s, x in stats if x["built"] and x["total"] > x["cached"] + x["saved"] + x["failed"]]
    recent = [(s, x) for s, x in stats if x["built"] and (s, x) not in active and (x["saved"] or x["failed"])]
    room = max(3, (rows - 10) // 2)
    for s, x in (active[:room] + recent[-max(0, room - len(active)):] if room > len(active) else active[:room]):
        d = x["cached"] + x["saved"] + x["failed"]
        out.append(f"{s.name:<22} [{bar(d, x['total'])}] {d:>7,}/{x['total']:<7,} new {x['saved']:,}"
                   f" fail {x['failed']:,}{'  DROPPED' if dropped(x) else ''}")
    out.append("")
    nw = max(1, rows - len(out) - 6)
    out += [f"w{i + 1:<3} {it or '-'}" for i, it in enumerate(items[:nw])]
    out.append("")
    out += logs[-max(1, rows - len(out) - 2):]
    out = out[:rows - 2] + [""] * max(0, rows - 2 - len(out))
    out.append("p pause   +/- workers   ]/[ gap   q quit (again: now)")
    return [clip(x, cols - 1) for x in out]


class Console:
    def __init__(self) -> None:
        self.out = sys.__stdout__
        self.posix = None

    def enter(self) -> None:
        if os.name == "nt":
            os.system("")                      # enables escape sequences
        elif sys.stdin.isatty():
            import termios
            import tty
            self.posix = (sys.stdin.fileno(), termios.tcgetattr(sys.stdin.fileno()))
            tty.setcbreak(self.posix[0])
        self.out.write("\x1b[?1049h\x1b[?25l\x1b[2J")

    def leave(self) -> None:
        self.out.write("\x1b[?25h\x1b[?1049l")
        self.out.flush()
        if self.posix:
            import termios
            termios.tcsetattr(self.posix[0], termios.TCSADRAIN, self.posix[1])

    def size(self) -> tuple[int, int]:
        s = shutil.get_terminal_size((120, 40))
        return max(40, s.columns), max(16, s.lines)

    def draw(self, lines: list[str]) -> None:
        self.out.write("".join(f"\x1b[{i + 1};1H{x}\x1b[K" for i, x in enumerate(lines)) + "\x1b[J")
        self.out.flush()

    def keys(self) -> list[str]:
        out = []
        if os.name == "nt":
            import msvcrt
            while msvcrt.kbhit():
                out.append(msvcrt.getwch())
        elif self.posix:
            import select
            while select.select([sys.stdin], [], [], 0)[0]:
                out.append(sys.stdin.read(1))
        return out


# ── dry run and probe ────────────────────────────────────────────────────────────────────────────────

def dry_run(store: Store, chosen: list[Spec], catalog: dict[str, Spec], workers: int, gap: float) -> list[tuple]:
    """(stage, target, requests left, is a guess)."""
    rows = []
    for s in chosen:
        source_ready = not s.source or bool(store.stems(catalog[s.source].folder))
        if s.kind == "law":
            source_ready = bool(store.stems("lawList"))
        jobs = jobs_of(s, store, catalog) if source_ready or s.kind == "delegated" else []
        left = sum(j.stem not in store.stems(s.folder) for j in jobs)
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
    ap.add_argument("--plain", action="store_true")
    ap.add_argument("--cache", type=Path, help="default: <workspace>/data/collection/lawgo-api")
    ap.add_argument("--workspace", type=Path, help="default: found from the script's location")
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
        dry_run(store, chosen, catalog, a.workers, a.gap)
        return 0
    key = key if key is not None else config.get_secret(lawgo.KEY_NAME)
    if not key:
        sys.exit(f"{lawgo.KEY_NAME} is not set (environment or ~/.lawlean/secrets.json)")
    get = get or http_get
    if a.probe:
        out = probe(store, chosen, catalog, key, get, a.gap)
        return 0 if all(r["result"] in ("ok", "no-match") for r in out) else 1
    use_tui = not a.plain and sys.__stdout__ is not None and sys.__stdout__.isatty()
    workers = max(1, min(MAX_WORKERS, a.workers))
    c = Collector(store, chosen, catalog, key, get, workers, max(0.0, a.gap), max(0, a.retries), a.limit,
                  plain=not use_tui)
    c.run(list(argv if argv is not None else sys.argv[1:]), Console() if use_tui else None)
    print(f"{c.reason}: requests {c.asked:,}, saved {c.ok:,}, failed {c.failed:,}")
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
