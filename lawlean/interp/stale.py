# SPDX-License-Identifier: Apache-2.0
"""E5: has the law outrun the interpretation? Every interpretation is dated; the law it cites has versions (`eflawList`). A
cited unit that is missing or deleted today, an article whose text changed in a version that took effect after the interpretation
(`조문변경여부` Y in the body of that version), a law rewritten as a whole (전부개정) after it, or a law amended often since
are candidates for an interpretation that no longer describes the current text."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict

from lawlean.corpus.ids import law_uid
from lawlean.platform import view

from . import index, sources
from .graph import Graph
from .job import IJob, records, ymd

RE_ARTICLE = re.compile(r"\.A(\d+)(?:_(\d+))?")
CLASSES = {
    "unit_deleted": ("the cited unit is deleted in the pinned text", "인용된 단위가 기준 본문에서 삭제됨"),
    "unit_missing": ("the cited unit does not exist in the pinned text", "인용된 단위가 기준 본문에 없음"),
    "article_changed": ("the article changed in a version in force after the interpretation", "해석 이후 시행된 버전에서 조문이 바뀜"),
    "law_rewritten": ("the law was rewritten as a whole after the interpretation", "해석 이후 법령이 전부개정됨"),
    "law_amended": ("the law was amended at least `min_amendments` times after the interpretation", "해석 이후 법령이 기준 횟수 이상 개정됨"),
    "renamed_unchecked": ("the cited law name is an old title; the unit is not checked against the current text", "인용된 법령명이 옛 이름이어서 기준 본문과 대조하지 않음"),
}
STRONG = ("unit_deleted", "unit_missing", "article_changed")      # the stale flag
WEAK = ("law_rewritten", "law_amended", "renamed_unchecked")     # signals only: listed in the `weak` column, never in the stale flag
ORDER = (*STRONG, "weak_signal")
REWRITE = "전부개정"


def article_key(uid: str) -> tuple[str, str] | None:
    """L011357.A28_8.P1 -> ("28", "8"); an article without a branch number gives ("15", "0")."""
    m = RE_ARTICLE.search(uid)
    return (m.group(1), m.group(2) or "0") if m else None


def versions_of(job: IJob) -> dict[str, list[dict]]:
    """Law uid -> versions from eflawList, oldest first: {mst, effective, promulgated, kind}; those after the reference date left out."""
    seen: dict[str, dict[str, dict]] = defaultdict(dict)
    for doc in job.cached("eflawList", "read versions"):
        for r in records(doc, "법령ID"):
            if not r.get("법령ID"):
                continue
            eff = ymd(r.get("시행일자"))
            if not eff:
                continue
            seen[law_uid(r["법령ID"])][str(r.get("법령일련번호") or eff)] = {
                "mst": str(r.get("법령일련번호") or ""), "effective": eff, "promulgated": ymd(r.get("공포일자")),
                "kind": str(r.get("제개정구분명") or "")}
    ref = job.date.replace("-", "")
    return {u: sorted((v for v in vs.values() if v["effective"] <= ref), key=lambda v: (v["effective"], v["mst"]))
            for u, vs in seen.items()}


class Bodies:
    """Articles marked changed in the body of a version (`조문변경여부` Y). The bodies are read from the cache, not from the snapshot (the
    cache holds tens of thousands of them); every file read is listed with its size and sha256 in bodies_read.jsonl."""

    def __init__(self, job: IJob) -> None:
        self.job, self.memo, self.read, self.missing = job, {}, [], 0

    def changed(self, ver: dict) -> set[tuple[str, str]] | None:
        rel = f"eflaw/{ver['mst']}-{ver['effective']}.json"
        if rel in self.memo:
            return self.memo[rel]
        path = self.job.cache / rel
        out = None
        if path.is_file():
            raw = path.read_bytes()
            try:
                doc = json.loads(raw)
                units = (doc.get("법령") or {}).get("조문", {}).get("조문단위") or []
                units = [units] if isinstance(units, dict) else units
                out = {(str(u.get("조문번호") or ""), str(u.get("조문가지번호") or "0") or "0") for u in units
                       if isinstance(u, dict) and u.get("조문여부") == "조문" and u.get("조문변경여부") == "Y"}
                self.read.append({"path": rel, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "changed_articles": len(out)})
            except (ValueError, AttributeError):
                out = None
        if out is None:
            self.missing += 1
        self.memo[rel] = out
        return out


COLS = [view.col("interpretation", "Interpretation", "text", "해석례"), view.col("body", "Body", "text", "해석기관"),
        view.col("date", "Interpretation date", "date", "해석일자"), view.col("uid", "Cited provision", "unit_id", "인용 규정"),
        view.col("class", "Class", "text", "분류"), view.col("stale", "Stale flag", "text", "낡음 표시"),
        view.col("weak", "Weak signals", "text", "약한 신호"), view.col("law_title", "Law", "text", "법령"),
        view.col("amendments", "Amendments since", "int", "이후 개정 횟수"), view.col("rewritten", "Rewritten on", "date", "전부개정 시행일"),
        view.col("changed_on", "Article changed on", "date", "조문 변경 시행일"), view.col("title", "Title", "text", "안건명"),
        view.col("path", "Cache file", "text", "캐시 파일")]
COLS_LAW = [view.col("uid", "Law", "law_id", "법령"), view.col("title", "Title", "text", "법령명"),
            view.col("interpretations", "Interpretations", "int", "해석 건수"), view.col("stale", "Candidates", "int", "후보 건수"),
            view.col("stale_interpretations", "Interpretations with a candidate", "int", "후보가 있는 해석 건수"),
            view.col("share", "Share", "percent", "비율")]


def run(job: IJob) -> None:
    a = job.args
    fields = index.split_fields(getattr(a, "fields", None))
    min_am = int(getattr(a, "min_amendments", None) or 1)
    reuse = index.use_index(a)
    job.snapshot((*index.snapshot_targets(job.cache, reuse),), required=() if reuse else (sources.MOLEG, "eflawList"))
    graph = Graph(job, sources.old_names(job))
    only = job.selected(graph.laws)
    cites, stats = index.get_cites(job, graph, a, sources.interp_targets(job.cache), fields, only)
    vers = versions_of(job)
    job.step("versions", "Read the versions of the laws", "법령의 버전 읽기",
             {"laws_with_versions": len(vers), "versions": sum(len(v) for v in vers.values())})
    bodies = Bodies(job)
    seen: set[tuple] = set()
    rows: list[dict] = []
    per_law: Counter = Counter()
    stale_keys: dict[str, set] = defaultdict(set)      # law -> interpretations with at least one strong row (a share counts interpretations once)
    cited_law: dict[str, set] = defaultdict(set)
    n = 0
    for c in cites:
        cited_law[c["law_uid"]].add(c["key"])
        if not c["date"] or not c["law_in_corpus"]:
            continue
        mark = (c["key"], c["unit"] or c["uid"])
        if mark in seen:
            continue
        seen.add(mark)
        n += 1
        after = [v for v in vers.get(c["law_uid"], []) if v["effective"] > c["date"] and v["kind"] != "제정"]
        rewritten = next((v["effective"] for v in reversed(after) if REWRITE in v["kind"]), "")
        changed_on = ""
        key = article_key(c["uid"])
        if key and not c["missing"] and not c["deleted"]:
            for v in after:
                got = bodies.changed(v)
                if got and key in got:
                    changed_on = v["effective"]
                    break
        renamed = bool(c.get("old_name")) and c["missing"]
        strong = ("unit_deleted" if c["deleted"] else "unit_missing" if c["missing"] and not renamed and c["law_in_corpus"] and "." in c["uid"] else
                  "article_changed" if changed_on else "")
        weak = [k for k, on in (("law_rewritten", bool(rewritten)), ("law_amended", len(after) >= min_am),
                                ("renamed_unchecked", renamed)) if on]
        if n % 500 == 0:
            job.tick("compare", n, len(cites), rows=len(rows))
        if not strong and not weak:
            continue
        klass = strong or "weak_signal"
        if strong:
            per_law[c["law_uid"]] += 1
            stale_keys[c["law_uid"]].add(c["key"])
        rows.append({"interpretation": c["key"], "body": c["body"], "date": c["date"], "uid": c["unit"] or c["uid"], "class": klass,
                     "stale": bool(strong), "weak": ",".join(weak),
                     "law_title": graph.title(c["law_uid"]), "amendments": len(after), "rewritten": rewritten, "changed_on": changed_on,
                     "title": c["title"], "path": c["path"]})
    rank = {k: i for i, k in enumerate(ORDER)}
    rows.sort(key=lambda r: (rank[r["class"]], r["date"], r["interpretation"], r["uid"]))
    laws = [{"uid": u, "title": graph.title(u), "interpretations": len(k), "stale": per_law[u],
             "stale_interpretations": len(stale_keys[u]), "share": round(len(stale_keys[u]) / len(k), 4) if k else 0.0} for u, k in cited_law.items() if per_law[u]]
    laws.sort(key=lambda r: (-r["stale"], r["uid"]))
    o_bodies = job.table("bodies_read.jsonl", bodies.read, intermediate=True)
    o_laws = job.table("by_law.jsonl", laws, intermediate=True)
    by_class = dict(Counter(r["class"] for r in rows))
    job.step("bodies", "Read the bodies of the versions that took effect after an interpretation", "해석 이후 시행된 버전의 본문 읽기",
             {"bodies_read": len(bodies.read), "bodies_missing": bodies.missing}, [o_bodies])
    o_rows = job.table("rows.jsonl", rows)
    job.step("classify", "Class by what changed since the interpretation", "해석 이후 바뀐 것으로 분류", {"rows": len(rows), **by_class}, [o_rows, o_laws])
    counts = {**{k: v for k, v in stats.items() if k != "by_source"}, "rows": len(rows), "cites": len(cites), "cites_compared": n,
              "bodies_read": len(bodies.read), "bodies_missing": bodies.missing, "class": by_class,
              "stale_rows": sum(1 for r in rows if r["stale"]), "weak_only_rows": sum(1 for r in rows if not r["stale"])}
    job.finish("official_interp_stale", "Interpretations that the law has outrun", "해석 이후 법령이 바뀐 해석례", METHOD.format(
        min_am=min_am, date=job.date), counts,
               [(o_rows, "Interpretations of changed provisions", "바뀐 규정의 해석례", COLS, rows),
                (o_laws, "Laws by candidates", "법령별 후보", COLS_LAW, laws)],
               meta={"min_amendments": min_am, "fields": list(fields)},
               chart=("Candidates per law", "법령별 후보 건수", [(l["title"], l["stale"]) for l in laws[:20]]))


METHOD = """# Interpretations that the law has outrun (E5)

Inputs: the citations of the interpretations (E1, `--index` or built from the same snapshot), the versions of each law
(`eflawList`: effective date, kind of amendment) and, for article-level changes, the bodies of the versions (`eflaw`, read from the
cache; every file read is in `bodies_read.jsonl` with size and sha256).

1. For each (interpretation, cited unit) with a date: the versions of the cited law that took effect after the interpretation date
   and no later than {date}; the first version (제정) is not an amendment.
2. Stale flag (strong signals, first that applies): `unit_deleted` / `unit_missing` (the pinned text has no such unit; not
   set when the law name is an old title, see below); `article_changed` (a body of such a version marks the article `조문변경여부` Y).
   Weak signals go to the `weak` column and never set the flag: `law_rewritten` (a 전부개정 after the date), `law_amended` (at least
   {min_am} amendments after the date), `renamed_unchecked` (the cited name is an old title of a law that is now named otherwise,
   so a missing unit may belong to a different law of the same old name). A row with weak signals only has class `weak_signal`.
   The share per law counts interpretations once, however many units of the law they cite.
3. Interpretations dated after the last version, or without a full date, give no row.

Caveats: an amended law may leave the cited article unchanged; the weak signals are not candidates by themselves; `article_changed`
and the missing units are the strong ones. A body that is not in the cache is counted in `bodies_missing`. Rows are review candidates,
not errors; an interpretation may still hold after the change.
"""
