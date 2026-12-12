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
import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from lawlean.llmops import runs
from lawlean.platform import config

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
PAGE = 100
RE_OC = re.compile(r"(?i)([?&;]OC=)[^&\"'\s\\<>]*")


def jsonl(path: Path):
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def laws_of(units: Path) -> dict[str, dict]:
    return {r["uid"]: r for r in jsonl(Path(units) / "laws.jsonl")}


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
    return BASE + service + "?" + urllib.parse.urlencode(q)


def scrub(text: str, key: str) -> str:
    text = RE_OC.sub(r"\1", text)
    return text.replace(key, "") if len(key) >= 3 else text


def http_get(url: str, timeout: float = 60) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lawlean"}), timeout=timeout) as r:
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
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


class Client:
    def __init__(self, key: str, cache: Path, get=http_get, gap: float = 1.0, sleep=time.sleep):
        self.key, self.cache, self.get, self.gap, self.sleep = key, Path(cache), get, gap, sleep
        self.fetched = self.cached = self.requests = 0
        self.on_request = None  # called after each real request (daily counter)

    def fetch(self, target: str, law: dict | None, page: int = 1, refresh: bool = False) -> dict:
        path = cache_path(self.cache, target, law, page)
        if path.exists() and not refresh:
            self.cached += 1
            return json.loads(path.read_text(encoding="utf-8"))
        if self.requests:
            self.sleep(self.gap)
        who = f"{target} {law['uid'] if law else f'page {page}'}"
        self.requests += 1
        if self.on_request:
            self.on_request()
        try:
            text = self.get(url_of(*request_of(target, law, page), self.key))
            doc = json.loads(scrub(text, self.key))
        except json.JSONDecodeError:
            raise RuntimeError(f"{who}: not JSON (check {KEY_NAME} and the registered IP)") from None
        except Exception as e:  # noqa: BLE001 — the message may hold the URL with the key
            raise RuntimeError(f"{who}: {scrub(f'{type(e).__name__}: {e}', self.key)}") from None
        # a rejected key comes back as {"result": "...", "msg": "..."} with status 200: do not cache it
        if not isinstance(doc, dict) or not doc or (set(doc) <= {"result", "msg", "Law"} and not no_match(doc)):
            raise RuntimeError(f"{who}: refused: {json.dumps(doc, ensure_ascii=False)[:200]}")
        self.fetched += 1
        write_atomic(path, json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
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


def delegation_class(to: str) -> str:
    """law (decree, ministry or constitutional-body rule), ordinance or rule (notices) — from the graph's word."""
    if "조례" in to or to == "교육규칙":
        return "ordinance"
    return "law" if to.endswith(("령", "규칙")) else "rule"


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

    def used(self) -> int:
        return self.days.get(self.today(), 0)

    def add(self) -> None:
        self.days[self.today()] = self.used() + 1
        write_atomic(self.path, json.dumps(self.days) + "\n")


def collect(client: Client, jobs, daily: int = 0, limit: int = 0, refresh: bool = False,
            say=lambda s: print(s, file=sys.stderr, flush=True), every: int = 100) -> dict:
    usage, failed, in_a_row, stopped = Usage(client.cache), [], 0, ""
    client.on_request = usage.add
    fetch = client.fetch

    def guarded(target, law, page=1, again=False):
        if again or not cache_path(client.cache, target, law, page).exists():
            if daily and usage.used() >= daily:
                raise Stop(f"daily limit of {daily} requests reached; run again tomorrow")
            if limit and client.requests >= limit:
                raise Stop(f"--limit {limit} reached")
        return fetch(target, law, page, again)

    client.fetch = guarded
    started = time.monotonic()
    try:
        for n, (target, law) in enumerate(jobs, 1):
            before = client.requests
            try:
                client.fetch_law(target, law, refresh)
                if client.requests > before:
                    in_a_row = 0
            except RuntimeError as e:
                failed.append(str(e))
                say(str(e))
                in_a_row += 1
                if in_a_row >= MAX_FAILURES:
                    stopped = f"{MAX_FAILURES} failures in a row: check the key, the registered IP and the quota"
                    break
            if n % every == 0 or n == len(jobs):
                left = (time.monotonic() - started) / n * (len(jobs) - n)
                say(f"{n}/{len(jobs)} jobs, {client.fetched} fetched, {len(failed)} failed, about {duration(left)} left")
    except Stop as e:
        stopped = str(e)
    except KeyboardInterrupt:
        stopped = "interrupted; run again to continue"
    finally:
        client.fetch = fetch
        if client.fetched or client.cached:
            write_collection(client.cache, corpus_pins())
        if client.requests:
            write_atomic(client.cache / "failed.json", json.dumps(failed, ensure_ascii=False, indent=1) + "\n")
    return {"jobs": len(jobs), "fetched": client.fetched, "cached": client.cached, "failed": len(failed),
            "today": usage.used(), "stopped": stopped}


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
    ap.add_argument("--gap", type=float, default=1.0, help="seconds between requests (collect)")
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
        result = collect(client, jobs, a.daily_limit, a.limit, a.refresh)
        print(json.dumps(result, ensure_ascii=False))
        return 1 if result["failed"] else 0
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
                        inputs=[{"file": p.as_posix(), "sha256": runs.sha256(p)} for p in inputs],
                        outputs=[rd / "compare.jsonl", rd / "report.md"])
    print(json.dumps({"run": str(rd), "rows": len(rows), "not_cached": len(missing)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
