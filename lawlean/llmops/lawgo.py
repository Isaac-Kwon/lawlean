"""law.go.kr Open API: collect the links the ministry publishes and compare them with the 02 graph (PLAN B3.2).

  python -m lawlean.llmops.lawgo fetch --units PIPELINE_OUT --law L011357 --dry-run   # URLs only, no network
  python -m lawlean.llmops.lawgo fetch --units PIPELINE_OUT --law L011357             # needs LAWGO_OC
  python -m lawlean.llmops.lawgo compare --units PIPELINE_OUT --graph GRAPH_RUN --law L011357

LAWGO_OC: environment variable or ~/.lawlean/secrets.json. The API also checks the caller's registered
IP/domain. The key is never written: URLs are printed without it and responses (their detail links repeat it)
are scrubbed before they are cached.

Cache: <data>/collection/lawgo-api/<target>/<law uid>-<MST>[-pN].json and manifest.json (lawlean.collection/v1).
A cached file is not fetched again (--refresh to replace it).

  target       service       what
  lsDelegated  lawService    per article: delegated decrees, rules, ordinances, cited laws (asked by MST)
  licbyl       lawSearch     appended tables and forms of the law
  lsRlt        lawSearch     related laws (law level)
  lsStmd       lawService    law hierarchy (cached; not compared yet)

compare writes <workspace>/out/runs/<id>-lawgo-compare-xxxx/{compare.jsonl, report.md}. Rows are "both",
"api_only" or "graph_only". A one-sided row is a review candidate, not an error: the API lists what the ministry
linked, the graph what the text says, and the API serves the current version of the related laws.
Response layouts follow the field names of the published guides and are not yet verified against live answers.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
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
TARGETS = ("lsDelegated", "licbyl", "lsRlt", "lsStmd")
PAGE = 100
RE_OC = re.compile(r"(?i)([?&;]OC=)[^&\"'\s\\<>]*")


def jsonl(path: Path):
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def laws_of(units: Path) -> dict[str, dict]:
    return {r["uid"]: r for r in jsonl(Path(units) / "laws.jsonl")}


def request_of(target: str, law: dict, page: int = 1) -> tuple[str, dict]:
    """(service, parameters without OC)."""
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


class Client:
    def __init__(self, key: str, cache: Path, get=http_get, gap: float = 1.0, sleep=time.sleep):
        self.key, self.cache, self.get, self.gap, self.sleep = key, Path(cache), get, gap, sleep
        self.fetched = self.cached = 0

    def fetch(self, target: str, law: dict, page: int = 1, refresh: bool = False) -> dict:
        path = self.cache / target / f"{law['uid']}-{law['mst']}{'' if page == 1 else f'-p{page}'}.json"
        if path.exists() and not refresh:
            self.cached += 1
            return json.loads(path.read_text(encoding="utf-8"))
        if self.fetched:
            self.sleep(self.gap)
        try:
            text = self.get(url_of(*request_of(target, law, page), self.key))
            doc = json.loads(scrub(text, self.key))
        except json.JSONDecodeError:
            raise RuntimeError(f"{target} {law['uid']}: not JSON (check {KEY_NAME} and the registered IP)") from None
        except Exception as e:  # noqa: BLE001 — the message may hold the URL with the key
            raise RuntimeError(f"{target} {law['uid']}: {scrub(f'{type(e).__name__}: {e}', self.key)}") from None
        # a rejected key comes back as {"result": "...", "msg": "..."} with status 200: do not cache it
        if not isinstance(doc, dict) or not doc or set(doc) <= {"result", "msg", "Law"}:
            raise RuntimeError(f"{target} {law['uid']}: refused: {json.dumps(doc, ensure_ascii=False)[:200]}")
        self.fetched += 1
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        return doc

    def fetch_law(self, target: str, law: dict, refresh: bool = False) -> None:
        doc = self.fetch(target, law, 1, refresh)
        if target == "licbyl":
            total = int(next((d["totalCnt"] for d in dicts(doc) if d.get("totalCnt")), 0))
            for page in range(2, (total + PAGE - 1) // PAGE + 1):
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


def delegated_links(doc: dict) -> list[dict]:
    """[{article, kind, title, type, text}]. The source article number is taken from the closest enclosing
    object that has one (directly or in a child without target fields, such as an article-info block)."""
    out: list[dict] = []

    def source(d: dict) -> str | None:
        for c in [d, *(v for v in d.values() if isinstance(v, dict))]:
            if c.get("조문번호") and not any(k in c for k in DELEGATED):
                return article_no(c["조문번호"], c.get("조문가지번호"))
        return None

    def walk(node, article, kind_of):
        if isinstance(node, list):
            for v in node:
                walk(v, article, kind_of)
        elif isinstance(node, dict):
            article = source(node) or article
            kind_of = node.get("위임구분") or kind_of
            for field, kind in DELEGATED.items():
                titles = node.get(field)
                for t in titles if isinstance(titles, list) else [titles]:
                    if t and article:
                        out.append({"article": article, "kind": kind, "title": str(t), "type": str(kind_of or "")})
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
    return re.sub(r"[\s·ㆍ「」]", "", s or "")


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


# ── command line ─────────────────────────────────────────────────────────────────────────────────────

def parser() -> argparse.ArgumentParser:
    ws = runs.workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("fetch", "compare"))
    ap.add_argument("--units", type=Path, required=True, help="01_enumerate output (laws.jsonl)")
    ap.add_argument("--graph", type=Path, help="02_build_graph output (compare)")
    ap.add_argument("--law", action="append", required=True, help="law uid, e.g. L011357 (repeatable)")
    ap.add_argument("--targets", default=",".join(TARGETS))
    ap.add_argument("--cache", type=Path, default=ws / "data" / "collection" / COLLECTION)
    ap.add_argument("--runs", type=Path, default=ws / "out" / "runs")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    return ap


def main(argv: list[str] | None = None, client: Client | None = None) -> int:
    a = parser().parse_args(argv)
    laws = laws_of(a.units)
    unknown = [u for u in a.law if u not in laws]
    if unknown:
        sys.exit(f"not in {a.units}/laws.jsonl: {', '.join(unknown)}")
    targets = [t for t in a.targets.split(",") if t]
    if set(targets) - set(TARGETS):
        sys.exit(f"--targets: choose from {', '.join(TARGETS)}")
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
