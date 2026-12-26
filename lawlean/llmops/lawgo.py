# SPDX-License-Identifier: Apache-2.0
"""law.go.kr Open API: collect the links the ministry publishes (PLAN B3.2, B3.3).

  python -m lawlean.llmops.lawgo collect   --units PIPELINE_OUT [--gap 1] [--daily-limit N] [--dry-run]
  python -m lawlean.llmops.lawgo build                                  # API-only network from the cache
  python -m lawlean.llmops.lawgo reconcile --graph GRAPH_RUN [--network RUN]
  python -m lawlean.llmops.lawgo fetch     --units PIPELINE_OUT --law L011357 [--dry-run]
  python -m lawlean.llmops.lawgo compare   --units PIPELINE_OUT --graph GRAPH_RUN --law L011357

LAWGO_OC: environment variable or ~/.lawlean/secrets.json. The API also checks the caller's registered
IP/domain. The key is never written: URLs are printed without it and responses (their detail links repeat it)
are scrubbed before they are cached.

Cache: <data>/collection/lawgo-api/<target>/<law uid>-<MST>[-pN].json (lists: <target>/all[-pN].json) and
manifest.json (lawlean.collection/v1). A cached file is not fetched again (--refresh to replace it).
collect runs --workers requests in flight, each worker pausing --gap seconds between its own; timeouts, lost
connections, HTTP 429/5xx and cut-off JSON are retried (--retries). Under the daemon it is the stage lawgo_collect,
with live pause, worker count and gap. Cache files are written to a temporary file and renamed.
An answer "일치하는 … 없습니다" is an empty result and is cached. {} is not cached and counts as failed, but does not
count toward the stop after failures in a row, and collect exits 0 when nothing else failed. What failed in the
last run (failed.json) is asked last.
collect also keeps usage.json (requests per day, for --daily-limit) and failed.json beside the manifest.

  target       service       what                                                               collect
  lsDelegated  lawService    per article: delegated decrees, rules, ordinances, cited laws      every law
  licbyl       lawSearch     appended tables and forms of the law                               every law
  lsRlt        lawSearch     related laws (law level)                                           every law
  lsStmd       lawService    law hierarchy                                                      every law
  thdCmpCite   lawService    3-way comparison, citation: act article <- decree/rule articles    acts
  thdCmpDeleg  lawService    3-way comparison, delegation: act article -> decree/rule articles  acts
  lawList      lawSearch     all current laws (id, MST, name): the network's nodes              paged list
  lnkLsOrdJo   lawSearch     ordinance articles linked to statute articles                      opt-in list

build writes <workspace>/out/runs/<id>-lawgo-network-xxxx/{nodes.jsonl, edges.jsonl, stats.json} from the cache
alone; reconcile compares it with a 02 graph (lawgo_net.py). compare is the older per-law comparison. A one-sided
row is a review candidate, not an error: the API lists what the ministry linked, the graph what the text says,
and the API serves the current version of the related laws.
lsDelegated, lsRlt and lsStmd are parsed as live answers lay them out (2026-12-12); licbyl, thdCmp and the two
lists follow the field names of the published guides and are not yet verified against live answers.
"""
from __future__ import annotations

import argparse
import csv
import collections
import datetime as dt
import http.client
import json
import math
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from lawlean.llmops import runs
from lawlean.platform import config, progress, workercap
from lawlean.corpus.parents import load_laws

BASE = "https://www.law.go.kr/DRF/"
KEY_NAME = "LAWGO_OC"
STAGE = "lawgo-compare"
COLLECTION = "lawgo-api"
TARGETS = ("lsDelegated", "licbyl", "lsRlt", "lsStmd")          # the per-law targets of `fetch`
ACT_TARGETS = ("thdCmpCite", "thdCmpDeleg")                      # per law, statutes only
LISTS = {"lawList": "law", "lnkLsOrdJo": "lnkLsOrdJo"}           # corpus-wide paged lists: name -> API target
COLLECT = ("lawList", *TARGETS, *ACT_TARGETS)                    # default of `collect`
ALL_TARGETS = (*COLLECT, "lnkLsOrdJo")
MAX_FAILURES = 10
MAX_WORKERS = 16
MIN_GAP = 0.2                    # seconds; a live control cannot go below it
BACKOFF = (5.0, 15.0, 45.0)      # seconds before retry 1, 2, 3 …
PAGE = 100
RE_OC = re.compile(r"(?i)([?&;]OC=)[^&\"'\s\\<>]*")


def jsonl(path: Path):
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def laws_of(units: Path) -> dict[str, dict]:
    return {r["uid"]: r for r in load_laws(Path(units) / "laws.jsonl")}


def request_of(target: str, law: dict | None, page: int = 1) -> tuple[str, dict]:
    """(service, parameters without OC). `law` is None for the corpus-wide lists."""
    if target in LISTS:
        return "lawSearch.do", {"target": LISTS[target], "type": "JSON", "display": str(PAGE), "page": str(page)}
    if target in ACT_TARGETS:
        return "lawService.do", {"target": "thdCmp", "type": "JSON", "MST": str(law["mst"]),
                                 "knd": "1" if target == "thdCmpCite" else "2"}
    p = {"target": target, "type": "JSON"}
    if target in ("lsDelegated", "lsStmd"):
        return "lawService.do", {**p, "MST": str(law["mst"])}
    if target == "lsRlt":
        return "lawSearch.do", {**p, "ID": law["law_id"]}
    # licbyl: search=2 looks up by the law's name; rows are filtered by law id afterwards
    return "lawSearch.do", {**p, "search": "2", "query": law["title"], "display": str(PAGE), "page": str(page)}


def url_of(service: str, params: dict, key: str = "") -> str:
    q = {"OC": key, **params} if key else params
    base = os.environ.get("LAWLEAN_LAWGO_BASE", "")           # a mock server in tests; only on this machine,
    if not base.startswith("http://127.0.0.1:"):              # so that the key cannot be sent elsewhere
        base = BASE
    return base + service + "?" + urllib.parse.urlencode(q)


def scrub(text: str, key: str) -> str:
    text = RE_OC.sub(r"\1", text)
    return text.replace(key, "") if len(key) >= 3 else text


USER_AGENT = "fetch-client/1.0"      # generic: no project or personal name goes into a request


def http_get(url: str, timeout: float = 60) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout) as r:
        return r.read().decode("utf-8")


def cache_path(cache: Path, target: str, law: dict | None, page: int = 1) -> Path:
    name = "all" if law is None else f"{law['uid']}-{law['mst']}"
    return Path(cache) / target / f"{name}{'' if page == 1 else f'-p{page}'}.json"


def total_count(doc: dict) -> int:
    return int(next((d["totalCnt"] for d in dicts(doc) if d.get("totalCnt")), 0))


def no_match(doc: dict) -> bool:
    """{"Law": "일치하는 ... 없습니다"}: the API's answer for "nothing to show", not a refusal."""
    msg = doc.get("Law")
    return set(doc) == {"Law"} and isinstance(msg, str) and "일치하는" in msg and "없" in msg


def write_atomic(path: Path, text: str) -> None:
    """A stop in the middle of a write must not leave a file that counts as cached."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}-{threading.get_ident()}.part")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        for i in range(20):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:          # Windows: a reader holds the target
                if i == 19:
                    raise
                time.sleep(0.05)
    finally:
        tmp.unlink(missing_ok=True)


class FetchError(RuntimeError):
    def __init__(self, message: str, transient: bool = False, empty: bool = False):
        super().__init__(message)
        self.transient, self.empty = transient, empty


def is_transient(e: BaseException) -> bool:
    if isinstance(e, urllib.error.HTTPError):
        return e.code == 429 or e.code >= 500
    return isinstance(e, (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, OSError))


class Client:
    def __init__(self, key: str, cache: Path, get=http_get, gap: float = 1.0, sleep=time.sleep, retries: int = 0):
        self.key, self.cache, self.get, self.gap, self.sleep = key, Path(cache), get, gap, sleep
        self.retries = retries
        self.fetched = self.cached = self.requests = 0
        self.gate = None        # called before each real request (collect: pause, cool-down, limits)
        self.answered = None    # called after each real request with (seconds, ok)
        self.wait = time.sleep  # the pause before a retry

    def fetch(self, target: str, law: dict | None, page: int = 1, refresh: bool = False) -> dict:
        path = cache_path(self.cache, target, law, page)
        if path.exists() and not refresh:
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
                self.cached += 1
                return doc
            except ValueError:
                pass            # damaged: fetch it again
        attempt = 0
        while True:
            if self.gate:
                self.gate(self)
            if self.requests:
                self.sleep(self.gap)
            self.requests += 1
            t0 = time.monotonic()
            try:
                doc = self._get(target, law, page)
            except FetchError as e:
                if self.answered:
                    self.answered(time.monotonic() - t0, False)
                if not e.transient or attempt >= self.retries:
                    raise
                attempt += 1
                self.wait(BACKOFF[min(attempt, len(BACKOFF)) - 1])
                continue
            if self.answered:
                self.answered(time.monotonic() - t0, True)
            self.fetched += 1
            write_atomic(path, json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
            who = f"{target} {law['uid'] if law else f'page {page}'}"
            progress.sample(who, f"{target} page {page}" + (f" law {law['uid']}" if law else ""),       # never the request URL: it holds the key
                            json.dumps(doc, ensure_ascii=False), threading.current_thread().name)
            return doc

    def _get(self, target: str, law: dict | None, page: int) -> dict:
        who = f"{target} {law['uid'] if law else f'page {page}'}"
        try:
            text = self.get(url_of(*request_of(target, law, page), self.key))
            doc = json.loads(scrub(text, self.key))
        except json.JSONDecodeError:
            raise FetchError(f"{who}: not JSON (check {KEY_NAME} and the registered IP)",
                             transient=text.lstrip()[:1] in ("{", "[")) from None
        except Exception as e:  # noqa: BLE001 — the message may hold the URL with the key
            raise FetchError(f"{who}: {scrub(f'{type(e).__name__}: {e}', self.key)}", is_transient(e)) from None
        if doc == {} or doc == []:           # nothing for this law: not cached, but no sign of a broken key
            raise FetchError(f"{who}: empty answer {json.dumps(doc)}", empty=True)
        # a rejected key comes back as {"result": "...", "msg": "..."} with status 200: do not cache it
        if not isinstance(doc, dict) or not doc or (set(doc) <= {"result", "msg", "Law"} and not no_match(doc)):
            raise FetchError(f"{who}: refused: {json.dumps(doc, ensure_ascii=False)[:200]}")
        return doc

    def fetch_law(self, target: str, law: dict | None, refresh: bool = False) -> None:
        doc = self.fetch(target, law, 1, refresh)
        if target == "licbyl" or target in LISTS:
            for page in range(2, math.ceil(total_count(doc) / PAGE) + 1):
                self.fetch(target, law, page, refresh)


def write_collection(cache: Path, pins: list[dict]) -> Path:
    """manifest.json over every cached response (docs/contracts/dataset.md)."""
    items = [{"path": f.relative_to(cache).as_posix(), "kind": "table", "sha256": runs.sha256(f), "origin": "rule"}
             for f in sorted(cache.glob("*/*.json"))]
    cache.mkdir(parents=True, exist_ok=True)
    (cache / ".gitattributes").write_text("* -text\n", encoding="utf-8", newline="\n")
    m = {"schema": "lawlean.collection/v1", "name": COLLECTION, "version": "0.1.0",
         "description": "Cached law.go.kr Open API responses (links between laws), API key removed",
         "license": "law.go.kr Open API terms of use", "visibility": "private",
         "source": "https://open.law.go.kr", "corpus_pins": pins, "items": items}
    p = cache / "manifest.json"
    p.write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return p


def corpus_pins() -> list[dict]:
    lock = runs.ROOT / "corpus.lock.json"
    if not lock.exists():
        return []
    doc = json.loads(lock.read_text(encoding="utf-8"))
    rows = doc.get("corpora") or doc.get("pins") or []
    rows = [{"name": k, **v} for k, v in rows.items()] if isinstance(rows, dict) else rows
    return [{"name": r["name"], "commit": r["commit"]} for r in rows if "commit" in r]


# ── parsing ──────────────────────────────────────────────────────────────────────────────────────────

def dicts(node):
    if isinstance(node, dict):
        yield node
        node = list(node.values())
    if isinstance(node, list):
        for v in node:
            yield from dicts(v)


def number(s) -> int:
    m = re.search(r"\d+", str(s or ""))
    return int(m.group(0)) if m else 0


def article_no(no, branch=None) -> str:
    """'15' or '15_2'. Accepts '15', '0015', the six-digit form '001502' and a separate branch field."""
    s = str(no).strip()
    if re.fullmatch(r"\d{6}", s):
        no, branch = s[:4], s[4:]
    n, b = number(no), number(branch)
    return f"{n}_{b}" if b else str(n)


# field of a delegation record → kind of target
DELEGATED = {"위임법령제목": "law", "위임행정규칙제목": "admrule", "위임자치법규제목": "ordinance",
             "위임규정제목": "rule", "조약제목": "treaty"}


def article_numbers(entry: dict) -> list[str]:
    """The article numbers of one 위임법령조문정보 entry. Ranges come as "129,130,131" with matching branches;
    "0" stands for the instrument as a whole."""
    nos = str(entry.get("위임법령조문번호") or "").split(",")
    branches = str(entry.get("위임법령조문가지번호") or "").split(",")
    branches += [""] * len(nos)
    return [article_no(n, b) for n, b in zip(nos, branches) if number(n)]


RE_ALIAS = re.compile(r"^(법|영)(?=\s|$|\s*(?:제\d|별표))")


def own_aliases(name: str) -> dict[str, str]:
    """In a decree or rule, "법" is the act it serves and, in a rule, "영" the act's decree."""
    base = re.sub(r"\s*시행(령|규칙)$", "", name or "")
    return {"법": base, "영": base + " 시행령"} if base != (name or "") else {}


def title_of(entry: dict, titles: list[str], aliases: dict[str, str] | None = None) -> int | None:
    """Which of several parallel titles an article entry names, by its link text, its line or the short word
    ("법", "영") that opens the line."""
    for field in ("링크텍스트", "라인텍스트"):
        text = norm_title(str(entry.get(field) or ""))
        hits = sorted((len(norm_title(t)), i) for i, t in enumerate(titles) if t and norm_title(t) in text)
        # a title inside a longer one ("X" in "X 시행령") gives way; two unrelated titles decide nothing
        if hits and all(norm_title(titles[i]) in norm_title(titles[hits[-1][1]]) for _, i in hits):
            return hits[-1][1]
    for field in ("링크텍스트", "라인텍스트"):
        m = RE_ALIAS.match(str(entry.get(field) or ""))
        full = norm_title((aliases or {}).get(m[1], "")) if m else ""
        hit = next((i for i, t in enumerate(titles) if full and norm_title(t) == full), None)
        if hit is not None:
            return hit
    return None


def target_links(record: dict, titles: list[str], aliases: dict[str, str] | None = None) -> list[list[dict]]:
    """Per title, the links to the delegated or cited instrument: {target_article ("" = as a whole), position
    (조항호목, where in the source law), link (링크텍스트)}. With several titles the entries are
    one flat list; an entry naming no title belongs to the one named before it. An entry that opens a 「name」
    outside the titles ends that run: live title lists do not always hold every instrument of the entries."""
    info = record.get("위임법령조문정보")
    entries = info if isinstance(info, list) else [info or record]
    out: list[list[dict]] = [[] for _ in titles]
    current = 0 if len(titles) == 1 else None
    for e in entries:
        if not isinstance(e, dict):
            continue
        if re.match(r"별표|별지", str(e.get("링크텍스트") or "")):
            continue  # the number of such an entry is the table's or form's, not an article's
        named = title_of(e, titles, aliases)
        if named is not None:
            current = named
        elif str(e.get("링크텍스트") or "").startswith("「"):
            current = None
        if current is not None:
            for x in article_numbers(e) or [""]:
                row = {"target_article": x, "position": str(e.get("조항호목") or ""),
                       "link": str(e.get("링크텍스트") or "")}
                if row not in out[current]:
                    out[current].append(row)
    # the name of an instrument adds nothing where the same place also names its articles
    numbered = [{r["position"] for r in rows if r["target_article"]} for rows in out]
    return [[r for r in rows if r["target_article"] or r["position"] not in seen]
            for rows, seen in zip(out, numbered)]


def delegated_links(doc: dict) -> list[dict]:
    """[{article, kind, title, type, serial, target_article, position, link}], one row per place, link text and
    target article ("" if none given).
    The source article number is taken from the closest enclosing object that has one (directly or in a child
    without target fields, such as an article-info block). Titles, serial numbers and 위임구분 may be parallel
    lists; rule and ordinance titles sit in lists of their own below the record that names the 위임구분."""
    out: list[dict] = []

    def source(d: dict) -> str | None:
        for c in [d, *(v for v in d.values() if isinstance(v, dict))]:
            if c.get("조문번호") and not any(k in c for k in DELEGATED):
                return article_no(c["조문번호"], c.get("조문가지번호"))
        return None

    aliases = own_aliases(next((str(d["법령명"]) for d in dicts(doc) if d.get("법령명")), ""))

    def many(v) -> list:
        return v if isinstance(v, list) else [v]

    def walk(node, article, kind_of):
        if isinstance(node, list):
            for v in node:
                walk(v, article, kind_of)
        elif isinstance(node, dict):
            article = source(node) or article
            kind_of = node.get("위임구분") or kind_of
            types = many(kind_of)
            for field, kind in DELEGATED.items():
                if not node.get(field) or not article:
                    continue
                titles = [str(t or "") for t in many(node[field])]
                serials = many(node.get(field.removesuffix("제목") + "일련번호"))
                for i, (title, links) in enumerate(zip(titles, target_links(node, titles, aliases))):
                    if not title:
                        continue
                    row = {"article": article, "kind": kind, "title": title,
                           "type": str(types[min(i, len(types) - 1)] or ""),
                           "serial": str((serials[i] if i < len(serials) else "") or "")}
                    out.extend({**row, **x} for x in links or [{"target_article": "", "position": "", "link": ""}])
            for v in node.values():
                walk(v, article, kind_of)

    walk(doc, None, None)
    return list({tuple(sorted(r.items())): r for r in out}.values())


def table_links(docs: list[dict], law: dict) -> set[int]:
    """Numbers of the law's appended tables (별표; forms are skipped)."""
    out = set()
    for d in (d for doc in docs for d in dicts(doc)):
        if d.get("별표종류") == "별표" and str(d.get("관련법령ID", "")).zfill(6) == law["law_id"]:
            out.add(number(str(d.get("별표번호", "")).lstrip("0")))
    return out


def related_laws(doc: dict) -> set[str]:
    return {"L" + str(d["관련법령ID"]).zfill(6) for d in dicts(doc) if d.get("관련법령ID")}


# ── comparison ───────────────────────────────────────────────────────────────────────────────────────

def norm_title(s: str) -> str:
    return re.sub(r"[\s·ㆍ‧・.「」]", "", s or "")


def status(api: set, graph: set):
    for k in sorted(api | graph, key=str):
        yield k, "both" if k in api and k in graph else "api_only" if k in api else "graph_only"


def graph_of(graph: Path, uid: str) -> dict:
    """The law's side of the 02 graph, at article level."""
    deleg, cites, tables, related = set(), set(), set(), set()
    for e in jsonl(Path(graph) / "edges.jsonl"):
        parts = e["src"].split(".")
        if parts[0] != uid or len(parts) < 2:
            continue
        art = parts[1][1:]
        if e["kind"] == "delegation":
            if e.get("to") != "정관":          # articles of association are not an instrument the API links
                deleg.add((art, delegation_class(e.get("to", ""))))
        elif e["kind"] == "ref" and e.get("dst"):
            dst = e["dst"].split(".")[0]
            if dst != uid:
                cites.add((art, dst))
        elif e["kind"] == "attachment" and str(e.get("surface", "")).startswith("별표"):
            tables.add(number(e.get("table")))
    with (Path(graph) / "law_edges.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if uid in (r["source"], r["target"]):
                related.add(r["target"] if r["source"] == uid else r["source"])
    return {"delegation": deleg, "citation": cites, "table": tables, "related": related - {uid}}


# rules of constitutional bodies are statutes; 취업규칙, 운영규칙, a commission's 위원회규칙 … are not
STATUTE_RULES = {"대법원규칙", "국회규칙", "헌법재판소규칙", "중앙선거관리위원회규칙", "선거관리위원회규칙", "감사원규칙"}


def delegation_class(to: str) -> str:
    """law (decree, ministry or constitutional-body rule), ordinance or rule (notices and other rules) — from the
    graph's word."""
    if "조례" in to or to == "교육규칙":
        return "ordinance"
    return "law" if to.endswith("령") or to in STATUTE_RULES else "rule"


def compare(law: dict, laws: dict[str, dict], graph: Path, delegated: dict | None, tables: list[dict],
            related: dict | None) -> list[dict]:
    """Rows for one law. A part without a cached response is left out."""
    uid = law["uid"]
    by_title = {norm_title(r["title"]): u for u, r in laws.items()}
    g = graph_of(graph, uid)
    rows = []

    def add(kind: str, api: set, mine: set, show):
        for k, st in status(api, mine):
            rows.append({"law": uid, "kind": kind, "status": st, **show(k)})

    if delegated is not None:
        links = delegated_links(delegated)
        deleg, cites, unmapped = set(), set(), set()
        for x in links:
            dst = by_title.get(norm_title(x["title"]))
            if x["kind"] == "law" and "인용" in x["type"]:
                if dst and dst != uid:
                    cites.add((x["article"], dst))
                elif not dst:
                    unmapped.add(x["title"])
            elif x["kind"] != "treaty" and dst != uid:
                # an administrative rule is delegated by notice (고시 etc.), the graph's class "rule"
                cls = {"law": "law", "ordinance": "ordinance"}.get(x["kind"], "rule")
                deleg.add((x["article"], cls))
        add("delegation", deleg, g["delegation"], lambda k: {"article": k[0], "target": k[1]})
        add("citation", cites, g["citation"], lambda k: {"article": k[0], "target": k[1]})
        rows += [{"law": uid, "kind": "unmapped_title", "status": "api_only", "target": t} for t in sorted(unmapped)]
    if tables:
        add("table", table_links(tables, law), g["table"], lambda k: {"target": str(k)})
    if related is not None:
        add("related", related_laws(related) - {uid}, g["related"], lambda k: {"target": k})
    return rows


def cached(cache: Path, target: str, law: dict) -> list[dict]:
    files = sorted((cache / target).glob(f"{law['uid']}-{law['mst']}*.json"))
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def report(rows: list[dict], laws: dict[str, dict], missing: list[str]) -> str:
    out = ["# law.go.kr links vs the reference graph", "",
           "One-sided rows are review candidates, not errors.", "",
           "| law | kind | both | api only | graph only |", "|---|---|---|---|---|"]
    n = Counter((r["law"], r["kind"], r["status"]) for r in rows)
    for law, kind in sorted({(r["law"], r["kind"]) for r in rows}):
        out.append(f"| {laws[law]['title']} | {kind} | {n[law, kind, 'both']} | {n[law, kind, 'api_only']} | "
                   f"{n[law, kind, 'graph_only']} |")
    if missing:
        out += ["", "Not cached (not compared): " + ", ".join(missing)]
    return "\n".join(out) + "\n"


# ── full-corpus collection ───────────────────────────────────────────────────────────────────────────

class Stop(Exception):
    """A limit was reached; the next run continues."""


def plan(laws: dict[str, dict], targets: list[str]) -> list[tuple[str, dict | None]]:
    jobs: list[tuple[str, dict | None]] = [(t, None) for t in targets if t in LISTS]
    for law in laws.values():
        jobs += [(t, law) for t in targets
                 if t in TARGETS or (t in ACT_TARGETS and law.get("kind") == "법률")]
    return jobs


def pending(cache: Path, target: str, law: dict | None, n_laws: int) -> int:
    """Requests still needed. Pages beyond the first are known only once the first is cached; before that
    a list of laws is estimated from the corpus size and every other job counts as one request."""
    first = cache_path(cache, target, law)
    if not first.exists():
        return math.ceil(n_laws / PAGE) if target == "lawList" else 1
    if target != "licbyl" and target not in LISTS:
        return 0
    pages = math.ceil(total_count(json.loads(first.read_text(encoding="utf-8"))) / PAGE)
    return sum(not cache_path(cache, target, law, p).exists() for p in range(2, pages + 1))


def duration(seconds: float) -> str:
    return f"{int(seconds // 3600)} h {int(seconds % 3600 // 60)} min"


def estimate(jobs, cache: Path, n_laws: int, gap: float, latency: float, daily: int) -> dict:
    by = Counter()
    for t, law in jobs:
        by[t] += pending(cache, t, law, n_laws)
    n = sum(by.values())
    return {"laws": n_laws, "requests_left": n, "by_target": dict(by), "gap_s": gap, "assumed_latency_s": latency,
            "time": duration(n * (gap + latency)), "daily_limit": daily,
            "days": math.ceil(n / daily) if daily else None,
            "note": "lower bound: extra result pages of licbyl and lnkLsOrdJo are not known before page 1"}


class Usage:
    """Requests per local day, kept beside the cache so that a restart still respects the limit."""

    def __init__(self, cache: Path, today=lambda: dt.date.today().isoformat()):
        self.path, self.today = Path(cache) / "usage.json", today
        self.days = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.lock = threading.Lock()

    def used(self) -> int:
        return self.days.get(self.today(), 0)

    def add(self, daily: int = 0) -> bool:
        """Count one request; False when `daily` is already reached."""
        with self.lock:
            if daily and self.used() >= daily:
                return False
            self.days[self.today()] = self.used() + 1
            write_atomic(self.path, json.dumps(self.days) + "\n")
            return True


class _Collection:
    """One `collect`: a queue of jobs, worker threads that share the limits, and the progress report."""

    def __init__(self, client: Client, jobs, daily: int, limit: int, refresh: bool, say, every: int,
                 workers: int, retries: int):
        self.first, self.jobs, self.daily, self.limit, self.refresh = client, list(jobs), daily, limit, refresh
        self.say, self.every = say, every
        client.retries = max(client.retries, retries)
        self.usage = Usage(client.cache)
        self.n_workers = max(1, min(MAX_WORKERS, workers))
        self.gap, self.paused = client.gap, False
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self.stopped = ""
        self.queue: collections.deque = collections.deque()
        self.clients: list[Client] = []
        self.threads: list[threading.Thread] = []
        self.failed: list[str] = []
        self.asked = self.done = self.in_a_row = self.empty = 0
        self.tried: set[tuple] = set()           # keys of the jobs finished in this run
        self.before = self.last_failures(client.cache)
        self.cooldown_until = 0.0
        self.latencies: collections.deque = collections.deque(maxlen=200)
        self.groups = {t: {"name": t, "done": 0, "total": 0, "ok": 0, "failed": 0} for t, _ in self.jobs}
        self.started = time.monotonic()

    @staticmethod
    def last_failures(cache: Path) -> list[str]:
        try:
            doc = json.loads((cache / "failed.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        return [m for m in doc if isinstance(m, str)]

    @staticmethod
    def key_of(message: str) -> tuple:
        """("lsStmd", "L000001") or ("lawList", "page") from "lsStmd L000001: …"."""
        return tuple(message.split(":")[0].split()[:2])

    # ── shared state
    def apply_controls(self) -> None:
        c = progress.control()
        with self.lock:
            self.paused = bool(c.get("paused", self.paused))
            if "workers" in c:
                self.n_workers = max(1, min(workercap.cap(self.n_workers), int(c["workers"])))     # the cap the daemon reported
            if "gap" in c:
                self.gap = max(MIN_GAP, float(c["gap"]))

    def report(self, force: bool = False) -> None:
        with self.lock:
            ok = sum(g["ok"] for g in self.groups.values())
            progress.update(done=self.done, ok=ok, failed=len(self.failed), force=force, note=self.stopped,
                            groups=[dict(g) for g in self.groups.values()],
                            latency=round(sum(self.latencies) / len(self.latencies), 3) if self.latencies else None,
                            controls={"paused": self.paused, "workers": self.n_workers, "gap": self.gap})
            fetched = sum(c.fetched for c in self.clients)
            retried = max(0, sum(c.requests for c in self.clients) - fetched - len(self.failed))
            counts = {"pages and laws fetched": fetched, "from cache": sum(c.cached for c in self.clients),
                      "failed": len(self.failed), "retried requests": retried}
            if self.daily:
                counts["API quota left today"] = max(0, self.daily - self.usage.used())
            last = self.failed[-1] if self.failed else ""
            progress.panel("law.go.kr collection", counts, [f"last failure: {last}"] if last else [])   # the stage region
            if progress.peek_due():              # the progress state view: the targets and how far each is
                progress.peek(["target", "done", "total", "ok", "failed"],
                              [[g["name"], g["done"], g["total"], g["ok"], g["failed"]] for g in self.groups.values()],
                              {"done": self.done, "ok": ok, "failed": len(self.failed)}, title="collecting")

    def halt(self, why: str) -> None:
        self.stopped = self.stopped or why
        self.stop.set()

    def finished(self, job, error: str = "", requested: bool = True, empty: bool = False) -> None:
        with self.lock:
            self.tried.add((job[0], job[1]["uid"] if job[1] else "page"))
            g = self.groups[job[0]]
            g["done"] += 1
            g["failed" if error else "ok"] += 1
            self.done += 1
            if error:
                self.failed.append(error)
                self.say(error)
                progress.error(error)
                self.empty += empty
                self.in_a_row += not empty
                if self.in_a_row >= MAX_FAILURES:
                    self.halt(f"{MAX_FAILURES} failures in a row: check the key, the registered IP and the quota")
            elif requested:
                self.in_a_row = 0
            if self.done % self.every == 0 or self.done == len(self.jobs):
                left = (time.monotonic() - self.started) / self.done * (len(self.jobs) - self.done)
                self.say(f"{self.done}/{len(self.jobs)} jobs, {sum(c.fetched for c in self.clients)} fetched, "
                         f"{len(self.failed)} failed, about {duration(left)} left")
            self.report()

    # ── one worker
    def worker(self, i: int, client: Client) -> None:
        name, mine = f"w{i + 1}", {"done": 0, "ok": 0, "failed": 0, "latency": None, "item": "", "transient": 0}

        def tell(state: str, force: bool = False) -> None:
            progress.worker(name, mine["item"], done=mine["done"], ok=mine["ok"], failed=mine["failed"],
                            counted=True, state=state, latency=mine["latency"], force=force)

        def gate(c: Client) -> None:
            while not self.stop.is_set():
                with self.lock:
                    if self.paused:
                        state = "held"
                    elif time.monotonic() < self.cooldown_until:
                        state = "cooldown"
                    else:
                        break
                tell(state)
                self.stop.wait(0.2)
            with self.lock:
                if self.stop.is_set():
                    raise Stop(self.stopped)
                if self.limit and self.asked >= self.limit:
                    raise Stop(f"--limit {self.limit} reached")
                if not self.usage.add(self.daily):
                    raise Stop(f"daily limit of {self.daily} requests reached; run again tomorrow")
                self.asked += 1
                c.gap = self.gap
            tell("request")

        def answered(seconds: float, ok: bool) -> None:
            with self.lock:
                mine["latency"] = round(seconds, 3)
                if ok:
                    self.latencies.append(seconds)
                    mine["transient"] = 0
            tell("gap")

        def wait(seconds: float) -> None:
            tell("retry", force=True)
            self.stop.wait(seconds)

        client.gate, client.answered, client.wait = gate, answered, wait
        try:
            while not self.stop.is_set():
                with self.lock:
                    if not self.queue:
                        break
                    job = self.queue.popleft() if i < self.n_workers else None
                if job is None:                       # fewer workers were asked for
                    mine["item"] = ""
                    tell("parked")
                    self.stop.wait(0.2)
                    continue
                target, law = job
                mine["item"] = f"{target} {law['uid'] if law else ''}".strip()
                before = client.requests
                try:
                    client.fetch_law(target, law, self.refresh)
                except Stop as e:
                    self.halt(str(e))
                    break
                except RuntimeError as e:
                    mine["done"] += 1
                    mine["failed"] += 1
                    with self.lock:                  # several in a row: everybody holds off
                        if getattr(e, "transient", False):
                            mine["transient"] += 1
                            if self.in_a_row >= 2 and client.retries:
                                hold = min(60.0, 10.0 * (self.in_a_row - 1))
                                self.cooldown_until = max(self.cooldown_until, time.monotonic() + hold)
                    self.finished(job, str(e), empty=getattr(e, "empty", False))
                    continue
                mine["done"] += 1
                mine["ok"] += 1
                self.finished(job, requested=client.requests > before)
        except Exception as e:  # noqa: BLE001 — a full disk and the like: stop, do not lose the other results
            self.halt(scrub(f"{type(e).__name__}: {e}", client.key))
            progress.error(self.stopped)
        finally:
            mine["item"] = ""
            tell("done", force=True)

    def spawn(self) -> None:
        while len(self.threads) < self.n_workers and self.queue:
            i = len(self.threads)
            c = self.first if i == 0 else Client(self.first.key, self.first.cache, self.first.get, self.gap,
                                                 self.first.sleep, self.first.retries)
            self.clients.append(c)
            t = threading.Thread(target=self.worker, args=(i, c), daemon=True)
            self.threads.append(t)
            t.start()

    # ── the whole
    def run(self) -> dict:
        todo = []
        for target, law in self.jobs:
            self.groups[target]["total"] += 1
        for target, law in self.jobs:                # what is cached needs no worker
            if not self.refresh and pending(self.first.cache, target, law, 0) == 0 and \
                    cache_path(self.first.cache, target, law).exists():
                try:
                    self.first.fetch_law(target, law)
                    self.groups[target]["done"] += 1
                    self.groups[target]["ok"] += 1
                    self.done += 1
                    self.tried.add((target, law["uid"] if law else "page"))
                    continue
                except RuntimeError:
                    pass
            todo.append((target, law))
        failed_before = {self.key_of(m) for m in self.before}      # asked last, so they cannot stop the rest
        todo.sort(key=lambda j: (j[0], j[1]["uid"] if j[1] else "page") in failed_before)
        self.queue.extend(todo)
        progress.phase("collecting", total=len(self.jobs), unit="job", done=self.done)
        try:
            self.apply_controls()
            self.report(force=True)
            self.spawn()
            while any(t.is_alive() for t in self.threads):
                self.apply_controls()
                with self.lock:
                    self.spawn()
                self.report()
                for t in self.threads:
                    if t.is_alive():
                        t.join(0.3)
                        break
        except KeyboardInterrupt:
            self.halt("interrupted; run again to continue")
            for t in self.threads:
                t.join(5)
        finally:
            clients = self.clients or [self.first]
            fetched, cached = sum(c.fetched for c in clients), sum(c.cached for c in clients)
            if self.first not in clients:
                fetched, cached = fetched + self.first.fetched, cached + self.first.cached
            self.first.gate = self.first.answered = None
            if fetched or cached:
                write_collection(self.first.cache, corpus_pins())
            if any(c.requests for c in clients):
                write_atomic(self.first.cache / "failed.json",
                             json.dumps(self.failed + [m for m in self.before if self.key_of(m) not in self.tried],
                                        ensure_ascii=False, indent=1) + "\n")
            self.report(force=True)
        return {"jobs": len(self.jobs), "fetched": fetched, "cached": cached, "failed": len(self.failed),
                "empty": self.empty,           # of the failed: {} answers
                "today": self.usage.used(), "stopped": self.stopped}


def collect(client: Client, jobs, daily: int = 0, limit: int = 0, refresh: bool = False,
            say=lambda s: print(s, file=sys.stderr, flush=True), every: int = 100, workers: int = 1,
            retries: int = 0) -> dict:
    return _Collection(client, jobs, daily, limit, refresh, say, every, workers, retries).run()


# ── command line ─────────────────────────────────────────────────────────────────────────────────────

def parser() -> argparse.ArgumentParser:
    ws = runs.workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("collect", "build", "reconcile", "fetch", "compare"))
    ap.add_argument("--units", type=Path, help="01_enumerate output (laws.jsonl); reconcile defaults to --graph")
    ap.add_argument("--graph", type=Path, help="02_build_graph output (compare, reconcile)")
    ap.add_argument("--network", type=Path, help="build output (reconcile; default: the newest one)")
    ap.add_argument("--law", action="append", help="law uid, e.g. L011357 (repeatable; fetch, compare, collect)")
    ap.add_argument("--targets", help=f"comma list from {', '.join(ALL_TARGETS)}")
    ap.add_argument("--gap", type=float, default=1.0, help="seconds between a worker's requests (collect)")
    ap.add_argument("--workers", type=int, default=4, help=f"requests in flight, at most {MAX_WORKERS} (collect)")
    ap.add_argument("--retries", type=int, default=2, help="retries of a transient failure (collect)")
    ap.add_argument("--summary", type=Path, help="also write the result of collect to this file")
    ap.add_argument("--to", type=Path, help="write build or reconcile here instead of a new run directory")
    ap.add_argument("--view", type=Path, help="write view.json here (reconcile; default: inside the run)")
    ap.add_argument("--daily-limit", type=int, default=0, help="requests per day, 0 = none (collect)")
    ap.add_argument("--limit", type=int, default=0, help="stop after N requests in this run (collect)")
    ap.add_argument("--latency", type=float, default=0.5, help="assumed seconds per answer (collect --dry-run)")
    ap.add_argument("--sample", type=int, default=5, help="rows per type, level and side (reconcile)")
    ap.add_argument("--cache", type=Path, default=ws / "data" / "collection" / COLLECTION)
    ap.add_argument("--runs", type=Path, default=ws / "out" / "runs")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    return ap


def main(argv: list[str] | None = None, client: Client | None = None) -> int:
    a = parser().parse_args(argv)
    from lawlean.platform import runfiles
    with runfiles.Views(runs.workspace(), a.to) as views:       # --graph and --units may be run ids or contract runs
        if a.graph and a.command in ("reconcile", "compare"):
            a.graph = views.graph(a.graph, required=("edges.jsonl", "law_edges.csv"))
        if a.units:
            a.units = views.graph(a.units)
        return dispatch(a, client)


def dispatch(a, client: Client | None) -> int:
    from lawlean.platform import runfiles
    if a.command in ("build", "reconcile"):
        from lawlean.llmops import lawgo_net  # imports this module
        return lawgo_net.run(a)
    if not a.units:
        sys.exit(f"{a.command} needs --units")
    if a.command != "collect" and not a.law:
        sys.exit(f"{a.command} needs --law")
    laws = laws_of(a.units)
    unknown = [u for u in a.law or [] if u not in laws]
    if unknown:
        sys.exit(f"not in {a.units}/laws.jsonl: {', '.join(unknown)}")
    allowed = ALL_TARGETS if a.command == "collect" else TARGETS
    default = COLLECT if a.command == "collect" else TARGETS
    targets = [t for t in a.targets.split(",") if t] if a.targets else list(default)
    if set(targets) - set(allowed):
        sys.exit(f"--targets: choose from {', '.join(allowed)}")
    if a.command == "collect":
        chosen = {u: laws[u] for u in a.law} if a.law else laws
        jobs = plan(chosen, targets)
        if a.dry_run:
            print(json.dumps(estimate(jobs, a.cache, len(chosen), a.gap, a.latency, a.daily_limit),
                             ensure_ascii=False, indent=1))
            return 0
        if client is None:
            key = config.get_secret(KEY_NAME)
            if not key:
                sys.exit(f"{KEY_NAME} is not set (environment or ~/.lawlean/secrets.json); use --dry-run")
            client = Client(key, a.cache, gap=a.gap)
        result = collect(client, jobs, a.daily_limit, a.limit, a.refresh, workers=a.workers, retries=a.retries)
        print(json.dumps(result, ensure_ascii=False))
        if a.summary:
            write_atomic(a.summary, json.dumps(result, ensure_ascii=False, indent=1) + "\n")
        return 1 if result["failed"] > result["empty"] else 0
    if a.command == "fetch":
        if a.dry_run:
            for uid in a.law:
                for t in targets:
                    print(url_of(*request_of(t, laws[uid])))
            return 0
        if client is None:
            key = config.get_secret(KEY_NAME)
            if not key:
                sys.exit(f"{KEY_NAME} is not set (environment or ~/.lawlean/secrets.json); use --dry-run")
            client = Client(key, a.cache)
        failed = []
        for uid in a.law:
            for t in targets:
                try:
                    client.fetch_law(t, laws[uid], a.refresh)
                except RuntimeError as e:
                    failed.append(str(e))
        if client.fetched or client.cached:
            write_collection(client.cache, corpus_pins())
        print(json.dumps({"fetched": client.fetched, "cached": client.cached, "failed": failed},
                         ensure_ascii=False))
        return 1 if failed else 0

    if not a.graph:
        sys.exit("compare needs --graph")
    rows, missing, inputs = [], [], [Path(a.graph) / "edges.jsonl", Path(a.graph) / "law_edges.csv"]
    for uid in a.law:
        law = laws[uid]
        got = {t: cached(a.cache, t, law) for t in ("lsDelegated", "licbyl", "lsRlt")}
        missing += [f"{uid} {t}" for t, v in got.items() if not v]
        rows += compare(law, laws, a.graph, (got["lsDelegated"] or [None])[0], got["licbyl"],
                        (got["lsRlt"] or [None])[0])
        inputs += sorted(a.cache.glob(f"*/{uid}-{law['mst']}*.json"))
    rd = runs.new_run_dir(a.runs, STAGE)
    (rd / "compare.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                      encoding="utf-8")
    (rd / "report.md").write_text(report(rows, laws, missing), encoding="utf-8")
    runs.write_manifest(rd, STAGE, params={"laws": a.law, "not_cached": missing},
                        inputs=[{"file": p.as_posix(), "sha256": runs.sha256(p)} for p in map(runfiles.real, inputs)],
                        outputs=[rd / "compare.jsonl", rd / "report.md"])
    print(json.dumps({"run": str(rd), "rows": len(rows), "not_cached": len(missing)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
