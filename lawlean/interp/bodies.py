# SPDX-License-Identifier: Apache-2.0
"""E6: who interprets whose law? The interpreting body of each interpretation is set against the ministries that administer the laws
it cites (`소관부처명` of the law lists, or the ministries of the graph run). A ministry answering about its own law, the 법제처
answering about any law, and a ministry answering about a law of another ministry are three different things; the last is a
candidate for a person to look at (competence, or a shared law)."""
from __future__ import annotations

from collections import Counter, defaultdict

from lawlean.corpus.ids import law_uid

from lawlean.platform import view

from . import index, sources
from .graph import Graph
from .job import IJob, records

MOLEG_NAME = "법제처"
CLASSES = {
    "own_ministry": ("the interpreting body is a ministry of the cited law", "해석기관이 인용된 법령의 소관부처임"),
    "moleg": ("the interpreting body is the 법제처", "해석기관이 법제처임"),
    "other_ministry": ("the interpreting body is not a ministry of the cited law", "해석기관이 인용된 법령의 소관부처가 아님"),
    "no_ministry": ("no ministry is known for the cited law", "인용된 법령의 소관부처를 알 수 없음"),
}


def squash(name: str) -> str:
    return "".join(str(name or "").split())


def split_ministries(value) -> list[str]:
    return [x.strip() for x in str(value or "").replace(";", ",").split(",") if x.strip()]


def ministries_of(job: IJob, graph: Graph) -> dict[str, list[str]]:
    """Law uid -> ministries: the law lists first (comma separated field), the graph run's `ministries` as the fallback."""
    out: dict[str, list[str]] = {}
    for doc in job.cached("lawList", "read ministries"):
        for r in records(doc, "법령ID"):
            ms = split_ministries(r.get("소관부처명"))
            if ms and r.get("법령ID"):
                out.setdefault(law_uid(r["법령ID"]), ms)
    for uid, d in graph.laws.items():
        got = d.get("ministries") or d.get("ministry") or []
        got = split_ministries(got) if isinstance(got, str) else [str(x) for x in got]
        if got and uid not in out:
            out[uid] = got
    return out


def classify(body: str, ministries: list[str]) -> str:
    if squash(body) == MOLEG_NAME:
        return "moleg"
    if not ministries:
        return "no_ministry"
    return "own_ministry" if squash(body) in {squash(m) for m in ministries} else "other_ministry"


COLS = [view.col("body", "Interpreting body", "text", "해석기관"), view.col("ministry", "Ministry of the law", "text", "법령 소관부처"),
        view.col("class", "Class", "text", "분류"), view.col("interpretations", "Interpretations", "int", "해석 건수"),
        view.col("laws", "Laws", "int", "법령 수"), view.col("top_laws", "Laws cited most", "text", "많이 인용된 법령")]
COLS_BODY = [view.col("body", "Interpreting body", "text", "해석기관"), view.col("interpretations", "Interpretations", "int", "해석 건수"),
             view.col("own_ministry", "Own ministry", "int", "소관부처 해석"), view.col("moleg", "법제처 answering", "int", "법제처 해석"),
             view.col("other_ministry", "Other ministry's law", "int", "다른 부처 법령"),
             view.col("other_share", "Share of other ministry", "percent", "다른 부처 법령 비율")]


def run(job: IJob) -> None:
    a = job.args
    fields = index.split_fields(getattr(a, "fields", None))
    reuse = index.use_index(a)
    job.snapshot((*index.snapshot_targets(job.cache, reuse),), required=() if reuse else (sources.MOLEG,))
    graph = Graph(job, sources.old_names(job))
    only = job.selected(graph.laws)
    cites, stats = index.get_cites(job, graph, a, sources.interp_targets(job.cache), fields, only)
    mins = ministries_of(job, graph)
    job.step("ministries", "Read the ministries of the laws", "법령의 소관부처 읽기", {"laws_with_ministry": len(mins)})
    # (body, ministry, class) -> interpretations, laws
    pairs: dict[tuple, dict] = defaultdict(lambda: {"keys": set(), "laws": Counter()})
    per_body: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for c in cites:
        body = c["body"] or "?"
        ms = mins.get(c["law_uid"], [])
        if squash(body) == MOLEG_NAME or not ms:
            options = [("", classify(body, ms))]
        else:
            options = [(m, "own_ministry") for m in ms if squash(m) == squash(body)] or [(m, "other_ministry") for m in ms]
        for m, cls in options:
            e = pairs[(body, m, cls)]
            e["keys"].add(c["key"])
            e["laws"][graph.title(c["law_uid"]) or c["law_uid"]] += 1
        classes = {cls for _, cls in options}
        # an interpretation counts once per body under its best class
        best = next(k for k in ("own_ministry", "moleg", "other_ministry", "no_ministry") if k in classes)
        per_body[body][best].add(c["key"] + "|" + c["law_uid"])
    rows = [{"body": b, "ministry": m, "class": cls, "interpretations": len(e["keys"]), "laws": len(e["laws"]),
             "top_laws": "; ".join(f"{t} {n}" for t, n in e["laws"].most_common(3))} for (b, m, cls), e in pairs.items()]
    rows.sort(key=lambda r: (r["class"] != "other_ministry", -r["interpretations"], r["body"], r["ministry"]))
    bodies = []
    for b, d in per_body.items():
        n = sum(len(v) for v in d.values())
        bodies.append({"body": b, "interpretations": len({k.split("|")[0] for v in d.values() for k in v}),
                       **{k: len(d.get(k, ())) for k in ("own_ministry", "moleg", "other_ministry")},
                       "other_share": round(len(d.get("other_ministry", ())) / n, 4) if n else 0.0})
    bodies.sort(key=lambda r: (-r["other_ministry"], r["body"]))
    o_bodies = job.table("by_body.jsonl", bodies, intermediate=True)
    by_class = Counter()
    for r in rows:
        by_class[r["class"]] += r["interpretations"]
    job.step("pairs", "Set each interpreting body against the ministries of the laws it cites", "해석기관과 인용 법령 소관부처의 대조",
             {"pairs": len(rows), "bodies": len(bodies)}, [o_bodies])
    o_rows = job.table("rows.jsonl", rows)
    job.step("classify", "Class by who interprets whose law", "누가 누구의 법령을 해석하는지 분류", {"rows": len(rows), **by_class}, [o_rows])
    counts = {**{k: v for k, v in stats.items() if k != "by_source"}, "rows": len(rows), "bodies": len(bodies), "cites": len(cites),
              "interpretations_by_class": dict(by_class)}
    job.finish("official_interp_bodies", "Interpreting bodies against the ministries of the cited laws", "해석기관과 인용 법령의 소관부처",
               METHOD, counts,
               [(o_rows, "Body x ministry", "해석기관 x 소관부처", COLS, rows), (o_bodies, "Per interpreting body", "해석기관별", COLS_BODY, bodies)],
               meta={"fields": list(fields), "index_run": getattr(a, "index", None) and str(a.index).replace("\\", "/").rsplit("/", 1)[-1]},
               chart=("Interpretations on another ministry's law", "다른 부처 법령에 대한 해석 건수",
                      [(b["body"], b["other_ministry"]) for b in bodies[:20] if b["other_ministry"]]))


METHOD = """# Interpreting bodies against the ministries of the cited laws (E6)

Inputs: the citations of the interpretations (E1, `--index` or built from the same snapshot) and the ministries of each law
(`소관부처명` of `lawList`, comma separated when a law has several; the `ministries` of the graph run when the list has none).

1. Each citation gives (interpreting body, cited law). The body is `해석기관명` (for ministry answers the ministry that answered).
2. Class: `moleg` when the body is the 법제처; `own_ministry` when the body is one of the ministries of the cited law;
   `other_ministry` when it is not (a candidate for a person: a shared law, a transferred task, a renamed ministry, or a body
   outside its competence); `no_ministry` when no ministry is known for the law.
3. Rows are per (body, ministry, class); `by_body.jsonl` counts the pairs (interpretation, law) per body and class.

Caveats: ministry names change over time and the law lists give today's ministry; an older interpretation by a predecessor
body shows up as `other_ministry`. Names are compared after removing spaces only. Rows are review candidates, not errors.
"""
