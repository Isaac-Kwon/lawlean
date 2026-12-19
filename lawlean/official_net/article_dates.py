# SPDX-License-Identifier: Apache-2.0
"""Article-level effective dates from the law.go.kr bodies (LAWGO_ANALYSES B3), and what the analyses of lane LG5 share.

eflaw bodies give per article its own effective date (`조문시행일자`), the kind of its last change (`조문제개정유형`) and
whether this version changes it (`조문변경여부`). An article whose date is later than its version's date comes from a
부칙 with staggered dates. A version not yet in force shows which articles will change when it takes effect.
"""
from __future__ import annotations

import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.corpus import ids
from lawlean.llmops import lawgo, lawgo_net
from lawlean.platform import view

from .common import Board, Cache, MissingData, Result
from .versions import digits, eflaw_versions

C = view.col
SEED = 20261215
RE_BODY = re.compile(r"(\d+)-(\d{8})\.json")


# ── what the analyses of this lane share ────────────────────────────────────────────────────────────

def add_scope(ap) -> None:
    """The common restriction and sampling options of LAWGO_ANALYSES §6 (skipped when run.py already added them)."""
    if "--laws" in ap._option_string_actions:
        return
    ap.add_argument("--laws", action="append", metavar="LAW",
                    help="restrict to this law (uid, law id or title; `@file` reads one per line); repeat for several")
    ap.add_argument("--sample", type=int, default=0, metavar="N",
                    help="also write N seeded rows to sample.jsonl for hand judgement")


class Scope:
    """The `--laws` restriction. `has(*names)` is true when any name (uid, id or title) is selected or no restriction."""

    def __init__(self, values: list[str] | None) -> None:
        self.raw = []
        for v in values or []:
            if v.startswith("@"):
                self.raw += [x.strip() for x in Path(v[1:]).read_text(encoding="utf-8").splitlines() if x.strip()]
            elif v.strip():
                self.raw.append(v.strip())
        self.keys = set()
        for v in self.raw:
            self.keys |= {v, lawgo.norm_title(v)}
            if v.isdigit():
                self.keys.add("L" + v.zfill(6))

    def __bool__(self) -> bool:
        return bool(self.keys)

    def has(self, *names) -> bool:
        return not self.keys or any(n and (str(n) in self.keys or lawgo.norm_title(str(n)) in self.keys) for n in names)


def sample_of(rows: list[dict], n: int) -> list[dict]:
    if n <= 0 or not rows:
        return []
    return rows if len(rows) <= n else [rows[i] for i in sorted(random.Random(SEED).sample(range(len(rows)), n))]


def patch_view(dest: Path, tables: dict[str, int] | None = None, charts: list[dict] | None = None) -> None:
    """Add outputs (name -> row count of `<name>.jsonl`) and charts to the written view.json."""
    path = Path(dest) / view.FILE
    doc = json.loads(path.read_text(encoding="utf-8"))
    for name, n in (tables or {}).items():
        doc["outputs"].append({"id": name, "path": f"{name}.jsonl", "kind": "table", "rows": n})
    for ch in charts or []:
        doc["views"].append({"id": ch["id"], "kind": "chart", "title": ch["title"], "title_ko": ch["title_ko"],
                             "chart": ch["chart"], "series": ch["series"]})
    problems = view.validate(doc)
    if problems:
        raise ValueError("view.json breaks lawlean.view/v1: " + "; ".join(problems[:5]))
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def emit(res: Result, a, dest: Path, cache: Cache, rows: list[dict], columns: list[dict], counts: dict,
         method: list[str], meta: dict, chart: dict | None = None, extra: dict[str, list] | None = None,
         charts: list[dict] | None = None, scope: Scope | None = None) -> None:
    """Result.write plus the lane's common outputs: the --sample file, extra tables and charts in view.json."""
    extra = dict(extra or {})
    if a.sample and not res.sample:           # a Result built with the arguments writes sample.jsonl itself
        extra["sample"] = sample_of(rows, a.sample)
    meta = {**meta, "laws_filter": scope.raw if scope else [], "sample": a.sample}
    method = [*method, "`--laws` restricts the run to the named laws; `--sample N` writes N seeded rows to sample.jsonl."]
    res.write(dest, cache, rows, columns, counts, method, meta, chart, extra)
    patch_view(dest, {k: len(v) for k, v in extra.items()}, charts)


def bar(id: str, title: str, title_ko: str, points: list, kind: str = "bar", name: str = "") -> dict:
    return {"id": id, "title": title, "title_ko": title_ko, "chart": kind, "series": [{"name": name or title, "points": points}]}


def items(node) -> list[dict]:
    """A list of objects from a value law.go.kr gives either as one object or as a list."""
    return [x for x in lawgo_net.rows_of(node) if isinstance(x, dict)]


def article_uid(law: str, no, branch) -> str:
    return ids.make_uid(law.removeprefix("L"), [("article", lawgo.number(no), lawgo.number(branch))])


def pending_versions(cache: Cache, board: Board | None = None) -> dict[str, list[dict]]:
    """{law uid: [version rows]} of eflawPendingList (versions not yet in force), in the shape of `eflaw_versions`."""
    out: dict[str, list[dict]] = defaultdict(list)
    if not cache.files("eflawPendingList", "all*.json"):
        return out
    for d in cache.list_docs("eflawPendingList", board=board):
        if d.get("법령ID") and d.get("법령일련번호"):
            out[lawgo_net.law_id(d["법령ID"])].append({
                "mst": str(d["법령일련번호"]), "name": str(d.get("법령명한글", "")), "code": str(d.get("현행연혁코드", "")),
                "type": str(d.get("제개정구분명", "")), "effective": digits(d.get("시행일자")),
                "promulgated": digits(d.get("공포일자"))})
    return out


def body_files(cache: Cache) -> dict[str, Path]:
    """{"<MST>-<effective date>": path} of the cached eflaw bodies."""
    return {f.stem: f for f in cache.files("eflaw", "*.json") if RE_BODY.fullmatch(f.name)}


def law_body(cache: Cache, path: Path) -> dict | None:
    doc = cache.load(path)
    return doc.get("법령") if isinstance(doc, dict) else None


def articles_of(body: dict) -> list[dict]:
    return items((body.get("조문") or {}).get("조문단위"))


# ── B3 ───────────────────────────────────────────────────────────────────────────────────────────────

CLASSES = {
    "pending_change": ("an article of a version not yet in force that this version changes",
                       "아직 시행 전인 버전에서 이 버전이 바꾸는 조문"),
    "later_than_version": ("the article takes effect later than its version (staggered 부칙 dates)",
                           "버전의 시행일보다 늦게 시행되는 조문 (부칙의 단계적 시행)"),
    "no_article_date": ("the article has no effective date", "조문시행일자가 없는 조문"),
}


def in_force_and_pending(versions: list[dict], date: str) -> tuple[dict | None, list[dict]]:
    now = [v for v in versions if v["effective"] and v["effective"] <= date]
    return (now[-1] if now else None), [v for v in versions if v["effective"] > date]


def article_dates(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    board.step("eflawList")
    versions = eflaw_versions(cache, board)
    board.step("eflawPendingList")
    for uid, vs in pending_versions(cache, board).items():
        have = {v["mst"] for v in versions.get(uid, [])}
        versions.setdefault(uid, []).extend(v for v in vs if v["mst"] not in have)
        versions[uid].sort(key=lambda r: (r["effective"], r["promulgated"]))
    files = body_files(cache)
    if not files:
        raise MissingData(f"no cached eflaw bodies in {cache.root}")
    plan = []                                           # (law uid, role, version)
    for uid, vs in sorted(versions.items()):
        if not scope.has(uid, *{v["name"] for v in vs[-1:]}):
            continue
        now, later = in_force_and_pending(vs, a.date)
        plan += [(uid, "in_force", now)] if now else []
        plan += [(uid, "pending", v) for v in later]
    board.step("bodies", len(plan))
    rows, unit_dates, no_body = [], [], []
    stats: Counter = Counter()
    pending_laws: dict[str, dict] = {}
    for i, (uid, role, v) in enumerate(plan):
        board.tick(i + 1, len(plan))
        path = files.get(f"{v['mst']}-{v['effective']}")
        body = law_body(cache, path) if path else None
        if body is None:
            no_body.append({"law": uid, "title": v["name"], "role": role, "mst": v["mst"], "effective": v["effective"]})
            stats[f"{role}.no_body"] += 1
            continue
        stats[f"{role}.versions"] += 1
        changed_here = 0
        for art in articles_of(body):
            if art.get("조문여부") != "조문":
                stats["headings"] += 1
                continue
            stats[f"{role}.articles"] += 1
            when, changed = digits(art.get("조문시행일자")), art.get("조문변경여부") == "Y"
            cls = None
            if not when:
                cls = "no_article_date"
            elif role == "pending" and changed:
                cls = "pending_change"
            elif when > v["effective"]:
                cls = "later_than_version"
            stats[f"{role}.{'changed' if changed else 'unchanged'}"] += 1
            if when and when > v["effective"]:
                stats[f"{role}.later_than_version"] += 1
            elif when and when < v["effective"]:
                stats[f"{role}.carried_over"] += 1
            auid = article_uid(uid, art.get("조문번호"), art.get("조문가지번호"))
            if role == "in_force":
                unit_dates.append({"uid": auid, "law": uid, "effective": when, "change_type": art.get("조문제개정유형", ""),
                                   "changed": changed, "version_mst": v["mst"], "version_effective": v["effective"]})
            if cls:
                rows.append({"uid": auid, "law": uid, "title": v["name"], "role": role, "version_mst": v["mst"],
                             "version_effective": v["effective"], "article_effective": when,
                             "change_type": art.get("조문제개정유형", ""), "changed": changed, "class": cls})
            changed_here += role == "pending" and changed
        if role == "pending":
            p = pending_laws.setdefault(uid, {"law": uid, "title": v["name"], "pending_versions": 0, "changed_articles": 0,
                                              "first_effective": v["effective"], "types": []})
            p["pending_versions"] += 1
            p["changed_articles"] += changed_here
            p["types"].append(v["type"])
        board.peek(rows, dict(Counter(r["class"] for r in rows)))
    order = {c: n for n, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["law"], r["version_effective"], r["uid"]))
    res = Result("official_article_dates", "Article-level effective dates", "조문 단위 시행일", CLASSES)
    res.step("versions", "Versions in force on the reference date and versions not yet in force",
             "기준일에 시행 중인 버전과 시행 전 버전",
             [{"law": u, "role": r, "mst": v["mst"], "effective": v["effective"]} for u, r, v in plan],
             {"laws": len({p[0] for p in plan}), "versions": len(plan), "no_body": len(no_body)})
    res.step("articles", "Read the article dates of each body", "각 본문의 조문 시행일 읽기",
             unit_dates, {"in_force_articles": len(unit_dates)})
    res.step("pending", "Which articles change when a pending version takes effect",
             "시행 예정 버전이 시행될 때 바뀌는 조문", sorted(pending_laws.values(), key=lambda p: p["law"]),
             {"pending_laws": len(pending_laws)})
    res.step("classify", "Classify the articles whose date is not the plain case", "일반적이지 않은 시행일의 조문 분류", rows)
    pending = sorted(pending_laws.values(), key=lambda p: (-p["changed_articles"], p["law"]))
    emit(res, a, dest, cache, rows,
         [C("uid", "Article", "unit_id", "조문"), C("title", "Law", "text", "법령명"), C("role", "Version", "text", "버전"),
          C("version_effective", "Version effective", "text", "버전 시행일"),
          C("article_effective", "Article effective", "text", "조문 시행일"), C("change_type", "Change", "text", "개정 유형"),
          C("changed", "Changed here", "bool", "이 버전에서 변경"), C("class", "Class", "text", "분류")],
         {"laws": len({p[0] for p in plan}), "versions_read": sum(stats[f"{r}.versions"] for r in ("in_force", "pending")),
          "bodies_not_cached": len(no_body), "pending_laws": len(pending_laws), **dict(sorted(stats.items()))},
         ["Versions come from eflawList and eflawPendingList: per law the version in force on the reference date and every later one.",
          "The body of each is the cached `eflaw/<MST>-<effective date>.json`; a version without a cached body is listed in",
          "  summary counts (`bodies_not_cached`) and in steps/versions.jsonl.",
          "Per article: `조문시행일자` (when this article's text took effect), `조문제개정유형`, `조문변경여부` (changed by this version).",
          "Headings (`조문여부` 전문) are not articles. `unit_dates.jsonl` lists every article of the version in force with its date:",
          "  the table the date statistics use below law level. Split statistics by the version's effective date: 349 pinned laws",
          "  hold text that is not yet in force.",
          "A date earlier than the version's is the normal case (the article was last changed then)."],
         {"date": a.date}, extra={"unit_dates": unit_dates, "pending_laws": pending, "no_body": no_body},
         chart={"title": "Pending laws with most changed articles", "title_ko": "시행 전 변경 조문이 많은 법령",
                "points": [[p["title"], p["changed_articles"]] for p in pending[:20]]}, scope=scope)
