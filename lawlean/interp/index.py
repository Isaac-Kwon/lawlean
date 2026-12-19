# SPDX-License-Identifier: Apache-2.0
"""E1: article-level index of the interpretations. The reference extractor of the graph stage reads the case title, the
question and the related-law field of every interpretation; each citation becomes a unit of the pinned corpus. The number
of interpretations that cite a unit (or a unit below it) marks the provisions that need interpreting."""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from lawlean.platform import view

from . import sources
from .graph import Graph, ancestors, article_of, level_of
from .job import IJob, jsonl, ymd

CITES = "cites.jsonl"
DEFAULT_FIELDS = "안건명,질의요지,관련법령"
THRESHOLD = 10                  # interpretations that make a provision "contested"
RECURRING = 3
CLASSES = {
    "contested": ("cited by at least `threshold` interpretations", "해석 사례가 기준 건수 이상인 규정"),
    "recurring": ("cited by 3 to threshold-1 interpretations", "해석 사례가 3건 이상 기준 건수 미만인 규정"),
    "few": ("cited by 1 or 2 interpretations", "해석 사례가 1~2건인 규정"),
}


def split_fields(value) -> tuple[str, ...]:
    return tuple(x.strip() for x in str(value or DEFAULT_FIELDS).replace(";", ",").split(",") if x.strip())


def cites_of(graph: Graph, rec: sources.Interp, fields: tuple[str, ...]) -> list[dict]:
    """The distinct units one interpretation cites, with the fields that cite them."""
    found: dict[str, dict] = {}
    for name in fields:
        text = rec.text(name)
        if not text:
            continue
        for c in (graph.related(text) if name == "관련법령" else graph.cites(text)):
            if c.get("range_end") and c["uid"] in found:
                continue
            e = found.setdefault(c["uid"], {**graph.place(c), "fields": []})
            if name not in e["fields"]:
                e["fields"].append(name)
    return [{"key": rec.key, "source": rec.source, "serial": rec.serial, "body": rec.body, "date": rec.date,
             "title": rec.title[:160], "case_no": rec.case_no, "path": rec.path, **e, "fields": ",".join(e["fields"]),
             "surface": e["surface"][:80]} for e in found.values()]


def build(job: IJob, graph: Graph, targets, fields: tuple[str, ...], only: set[str] | None = None) -> tuple[list[dict], dict]:
    """(cites, counts) of every interpretation of `targets`; `only` keeps the citations of these laws."""
    cites: list[dict] = []
    by_source: Counter = Counter()
    cited: Counter = Counter()
    n = 0
    for rec in sources.read(job, targets):
        n += 1
        by_source[rec.source] += 1
        mine = [c for c in cites_of(graph, rec, fields) if only is None or c["law_uid"] in only]
        if mine:
            cited[rec.source] += 1
            cites += mine
        if n % 500 == 0:
            job.tick("extract citations", n, item=f"{rec.body} {rec.title[:60]}", cites=len(cites))
    return cites, {"interpretations": n, "with_citation": sum(cited.values()), "by_source": dict(sorted(by_source.items()))}


def current_index(runs: Path | None) -> str | None:
    """The directory of the current E1 run (out/current/official_interp_index.txt beside the runs directory), or None."""
    if runs is None:
        return None
    ref = Path(runs).parent / "current" / "official_interp_index.txt"
    if not ref.is_file():
        return None
    run = Path(runs) / ref.read_text(encoding="utf-8").strip()
    return str(run) if any((run / d / CITES).is_file() for d in (".", "tool")) else None


def use_index(a) -> bool:
    """True when the citations come from an E1 run. Without --index (and without --fields, which would change the reading) the
    current E1 run is used when there is one, so `pipeline official` reads the interpretations once."""
    if not getattr(a, "index", None) and not getattr(a, "fields", None):
        a.index = current_index(getattr(a, "runs", None))
    return bool(a.index)


def get_cites(job: IJob, graph: Graph, a, targets, fields: tuple[str, ...], only: set[str] | None):
    """The citations of an earlier E1 run (`a.index`), or built now from the snapshot."""
    if getattr(a, "index", None):
        run = Path(a.index)
        path = next((p for p in (run / CITES, run / "tool" / CITES) if p.is_file()), None)
        if path is None:
            raise SystemExit(f"no {CITES} in the index run {a.index}")
        rows = [c for c in jsonl(path) if only is None or c["law_uid"] in only]
        job.step("index", "Read the citations of the index run", "색인 실행의 인용 읽기", {"cites": len(rows)})
        return rows, {"interpretations": len({c["key"] for c in rows}), "index_run": run.name}
    cites, stats = build(job, graph, targets, fields, only)
    job.step("index", "Read the interpretations and extract their citations", "해석례를 읽고 인용 추출",
             {**{k: v for k, v in stats.items() if k != "by_source"}, "cites": len(cites)})
    return cites, stats


def rollup(cites: list[dict]) -> dict[str, dict]:
    """uid -> {keys: interpretations citing it or a unit below it, direct: those citing it itself, bodies, sources, dates}."""
    out: dict[str, dict] = defaultdict(lambda: {"keys": set(), "direct": set(), "bodies": Counter(), "sources": Counter(),
                                               "dates": []})
    for c in cites:
        target = c["unit"] or c["law_uid"]
        for uid in ancestors(target):
            e = out[uid]
            if c["key"] in e["keys"]:
                continue
            e["keys"].add(c["key"])
            e["bodies"][c["body"] or "?"] += 1
            e["sources"][c["source"]] += 1
            if c["date"]:
                e["dates"].append(c["date"])
        if c["unit"] and c["exact"]:
            out[c["unit"]]["direct"].add(c["key"])
    return out


def klass(count: int, threshold: int) -> str:
    return "contested" if count >= threshold else "recurring" if count >= RECURRING else "few"


COLS = [view.col("uid", "Provision", "unit_id", "규정"), view.col("class", "Class", "text", "분류"),
        view.col("count", "Interpretations", "int", "해석 건수"), view.col("direct", "Citing this unit itself", "int", "이 단위를 직접 인용"),
        view.col("level", "Level", "text", "단위 종류"), view.col("law_title", "Law", "text", "법령"),
        view.col("bodies", "Interpreting bodies", "text", "해석기관"), view.col("first", "First", "date", "처음"),
        view.col("last", "Last", "date", "마지막")]
COLS_LAW = [view.col("uid", "Law", "law_id", "법령"), view.col("title", "Title", "text", "법령명"),
            view.col("count", "Interpretations", "int", "해석 건수"), view.col("units", "Units cited", "int", "인용된 단위 수"),
            view.col("deleted_cited", "Deleted units cited", "int", "삭제된 단위 인용"), view.col("missing_cited", "Missing units cited", "int", "없는 단위 인용")]


def unit_rows(graph: Graph, roll: dict[str, dict], threshold: int) -> list[dict]:
    rows = []
    for uid, e in roll.items():
        if "." not in uid:
            continue
        dates = sorted(e["dates"])
        rows.append({"uid": uid, "class": klass(len(e["keys"]), threshold), "count": len(e["keys"]), "direct": len(e["direct"]),
                     "level": level_of(uid), "law_uid": uid.split(".")[0], "law_title": graph.title(uid),
                     "bodies": "; ".join(f"{b} {n}" for b, n in e["bodies"].most_common(3)),
                     "sources": " ".join(f"{s}:{n}" for s, n in sorted(e["sources"].items())),
                     "first": dates[0] if dates else "", "last": dates[-1] if dates else "",
                     "deleted": uid in graph.deleted})
    rows.sort(key=lambda r: (-r["count"], r["uid"]))
    return rows


def law_rows(graph: Graph, roll: dict[str, dict], cites: list[dict]) -> list[dict]:
    units, deleted, missing = defaultdict(set), Counter(), Counter()
    for c in cites:
        if c["unit"]:
            units[c["law_uid"]].add(c["unit"])
        if c["deleted"]:
            deleted[c["law_uid"]] += 1
        if c["missing"]:
            missing[c["law_uid"]] += 1
    rows = [{"uid": uid, "title": graph.title(uid), "count": len(e["keys"]), "units": len(units[uid]),
             "deleted_cited": deleted[uid], "missing_cited": missing[uid]} for uid, e in roll.items() if "." not in uid]
    rows.sort(key=lambda r: (-r["count"], r["uid"]))
    return rows


def article_counts(roll: dict[str, dict]) -> Counter:
    """Interpretations per article uid (articles only)."""
    return Counter({uid: len(e["keys"]) for uid, e in roll.items() if uid.count(".") == 1})


def snapshot_targets(cache: Path, index: bool = False) -> tuple[str, ...]:
    """The cache targets E1 reads: the interpretations (unless an index run is reused) and the law lists for old titles."""
    return (*(() if index else sources.interp_targets(cache)), "lawList", "eflawList")


def run(job: IJob) -> None:
    a = job.args
    fields = split_fields(getattr(a, "fields", None))
    threshold = int(getattr(a, "threshold", None) or THRESHOLD)
    job.snapshot(snapshot_targets(job.cache), required=(sources.MOLEG,))
    graph = Graph(job, sources.old_names(job))
    only = job.selected(graph.laws)
    cites, stats = build(job, graph, sources.interp_targets(job.cache), fields, only)
    job.step("cites", "Extract the citations of every interpretation", "해석례의 인용 추출",
             {**{k: v for k, v in stats.items() if k != "by_source"}, "cites": len(cites)},
             [job.table(CITES, cites, intermediate=True)])
    roll = rollup(cites)
    rows = unit_rows(graph, roll, threshold)
    laws = law_rows(graph, roll, cites)
    by_class = dict(Counter(r["class"] for r in rows))
    o_laws = job.table("index_laws.jsonl", laws, intermediate=True)
    unresolved = [{"name": n, "count": k} for n, k in graph.unresolved.most_common()]
    o_unres = job.table("unresolved_names.jsonl", unresolved, intermediate=True)
    missing = [c for c in cites if c["missing"] or c["deleted"] or not c["law_in_corpus"]]
    o_miss = job.table("missing_units.jsonl", missing, intermediate=True)
    job.step("units", "Count interpretations per unit and law", "단위·법령별 해석 건수",
             {"units": len(rows), "laws": len(laws), **by_class}, [o_laws])
    job.step("unmatched", "Names that match no law, units that do not exist", "맞지 않는 법령명과 없는 단위",
             {"unresolved_names": len(unresolved), "cites_to_missing_or_deleted_units": len(missing)}, [o_unres, o_miss])
    o_rows = job.table("rows.jsonl", rows)
    job.step("classify", "Class by the number of interpretations", "해석 건수로 분류", {"rows": len(rows), **by_class}, [o_rows])
    counts = {**stats, "rows": len(rows), "cites": len(cites), "units_cited": len(rows), "laws_cited": len(laws), "unresolved_names": len(unresolved),
              "cites_to_missing_units": sum(c["missing"] for c in cites), "cites_to_deleted_units": sum(c["deleted"] for c in cites),
              "interpretations_without_date": sum(1 for k in {c["key"] for c in cites if not c["date"]}), "class": by_class}
    arts = [r for r in rows if r["level"] == "article"][:20]
    job.finish("official_interp_index", "Article-level index of interpretations", "해석례의 조문별 색인", METHOD.format(
        fields=", ".join(fields), threshold=threshold), counts,
               [(o_rows, "Provisions by number of interpretations", "해석 건수별 규정", COLS, rows),
                (o_laws, "Laws by number of interpretations", "해석 건수별 법령", COLS_LAW, laws)],
               meta={"fields": list(fields), "threshold": threshold},
               chart=("Most interpreted articles", "해석이 많은 조문", [(f"{r['law_title']} {r['uid'].split('.', 1)[1]}", r["count"]) for r in arts]))


METHOD = """# Article-level index of interpretations (E1)

Sources: the interpretations of 법제처 (`expc`) and of every ministry (`*CgmExpc`) in the pinned law.go.kr cache.

1. **Snapshot** the cache files read (path, size, sha256).
2. **Citations.** The reference extractor of the graph stage reads these fields of each interpretation: {fields}.
   The related-law field (`관련법령`, ministry answers only) lists "법령명 제N조(제목)" entries separated by " / "; each entry is
   read as a bracketed law name followed by its articles. Only citations that carry a law name count ("같은 법 제N조"
   follows the law named before it); an unnamed "제N조" or "이 법" is not attributed to any law.
3. **Place.** A citation lands on the unit of the pinned corpus it names. When the unit (a paragraph, item) does not exist
   the closest unit above it is used, and `exact` is false. A cited article that does not exist, or that is deleted, is
   listed in `missing_units.jsonl`. Law names are those of the pinned corpus; titles of earlier versions in the law lists
   (`lawList`, `eflawList`) are read as the law they belonged to.
4. **Count.** For each unit, the number of distinct interpretations that cite it or a unit below it (`count`) and those
   that cite the unit itself (`direct`). Classes: `contested` (count at least {threshold}), `recurring` (3 up to the
   threshold), `few` (1 or 2).

Caveats: the count is a signal of how often a provision is asked about, not of defects. The 법제처 answers have no related-law
field, so their citations come from the title and the question only. Rows are review candidates, not errors.
"""
