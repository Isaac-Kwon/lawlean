# SPDX-License-Identifier: Apache-2.0
"""C1 official short names and C2 renamed laws, checked against the references of the graph."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict

from lawlean.corpus.ids import normalize_title
from lawlean.platform import view

from .job import Job, jsonl, law_uid, records, title_norm, write_json

HANGUL = re.compile(r"[가-힣]")
DOTS = str.maketrans({"·": "ㆍ", "・": "ㆍ", "‧": "ㆍ"})
RE_OLD_MARK = re.compile(r"(?<![가-힣])구\s*[「]?\s*$")


def versions(job: Job, targets: tuple[str, ...]):
    """(target, row) of every law row of the list answers."""
    for t in targets:
        for doc in job.cached(t):
            for r in records(doc, "법령ID"):
                if r.get("법령명한글"):
                    yield t, r


class Names:
    """Names written without 「」 just before a reference: the longest known name that ends the text wins."""

    def __init__(self, names) -> None:
        self.names = {n.translate(DOTS) for n in names if len(n) >= 2}
        self.lengths = sorted({len(n) for n in self.names}, reverse=True)
        self.last = {n[-1] for n in self.names}

    def before(self, text: str, start: int) -> str | None:
        tail = text[:start].translate(DOTS).rstrip()
        if not tail or tail[-1] not in self.last:
            return None
        for n in self.lengths:
            c = tail[-n:]
            if len(c) == n and c in self.names and (len(tail) == n or not HANGUL.match(tail[-n - 1])):
                return c
        return None


def scan_refs(job: Job, known: dict[str, set[str]], titles: set[str], only: set[str] | None):
    """(edge, unit text, name normalised, bare) for each reference whose law name is in `known` {normalised name: law
    uids}: either the graph read it as a law name, or the name stands bare right before the reference."""
    texts = {}
    units = set()
    for i, u in enumerate(jsonl(job.graph / "units.jsonl"), 1):
        units.add(u["uid"])
        texts[u["uid"]] = u.get("text", "")
        if i % 2000 == 0:
            job.tick("read units", i)
    job.units = units
    raw = [n for n in known if n]
    bare = Names(job.spellings | titles)
    for i, e in enumerate(jsonl(job.graph / "edges.jsonl"), 1):
        if i % 2000 == 0:
            job.tick("read edges", i)
        if e.get("kind") != "ref" or (only is not None and e["src"].split(".")[0] not in only):
            continue
        text = texts.get(e["src"], "")
        name = e.get("law_name")
        if name:
            n = normalize_title(name)
            if n in known:
                yield e, text, n, False
            continue
        if not raw or str(e.get("via", "")).startswith(("ext", "alias", "same_law")) or "start" not in e:
            continue
        hit = bare.before(text, e["start"])
        if hit and normalize_title(hit) in known:
            yield e, text, normalize_title(hit), True


def law_of(uid: str | None) -> str | None:
    return uid.split(".")[0] if uid else None


COLS_REF = [view.col("uid", "Citing unit", "unit_id", "인용한 단위"), view.col("class", "Class", "text", "분류"),
            view.col("name", "Name as cited", "text", "인용한 이름"), view.col("surface", "Reference", "text", "인용 문구"),
            view.col("official_law", "Official law", "law_id", "공식 법령"),
            view.col("official_title", "Official title", "text", "공식 법령명"),
            view.col("graph_target", "Graph target", "text", "그래프 대상")]


def _ref_row(job: Job, e: dict, name: str, cls: str, uid: str, title: str) -> dict:
    dst = e.get("dst")
    return {"uid": e["src"], "class": cls, "name": name, "surface": e.get("surface", ""), "official_law": uid,
            "official_title": title, "graph_target": dst or "",
            "broken": bool(dst and "." in dst and dst not in job.units), "via": e.get("via", "")}


# ── C1 ───────────────────────────────────────────────────────────────────────────────────────────────

def aliases(job: Job) -> None:
    job.snapshot(("lsAbrv", "lawList", "eflawList"), required=("lsAbrv",))
    laws = job.laws()
    titles = {title_norm(d): u for u, d in laws.items()}
    found: dict[str, dict] = {}
    job.spellings = set()
    for target, r in versions(job, ("lsAbrv", "lawList", "eflawList")):
        short = str(r.get("법령약칭명") or "").strip()
        if not short or normalize_title(short) == normalize_title(r["법령명한글"]):
            continue
        a = found.setdefault(normalize_title(short), {"alias": short, "laws": {}, "sources": set()})
        uid = law_uid(r["법령ID"])
        a["sources"].add(target)
        a["laws"].setdefault(uid, r["법령명한글"])
        job.spellings.add(short)
    table = {}
    if (job.graph / "aliases_global.json").is_file():
        table = json.loads((job.graph / "aliases_global.json").read_text(encoding="utf-8"))
    job.step("dictionary", "Collect the official short names", "공식 약칭 수집",
             {"aliases": len(found), "ambiguous": sum(len(a["laws"]) > 1 for a in found.values())})

    known = {n: set(a["laws"]) for n, a in found.items() if n not in titles}
    hits: dict[str, Counter] = defaultdict(Counter)
    rows, ok = [], 0
    only = job.selected(laws)
    for e, _, n, bare in scan_refs(job, known, {d["title"] for d in laws.values()}, only):
        dst, want = law_of(e.get("dst")), known[n]
        if dst and dst in want:
            ok += 1
            hits[n]["resolved"] += 1
            continue
        cls = ("bare_alias_" if bare else "alias_") + ("unresolved" if not dst else "other_target")
        uid = sorted(want)[0]
        rows.append(_ref_row(job, e, found[n]["alias"], cls, uid, found[n]["laws"][uid]))
        hits[n]["bare" if bare else "unresolved" if not dst else "other"] += 1
    rows.sort(key=lambda r: (r["class"], r["name"], r["uid"]))
    by_class = dict(sorted(Counter(r["class"] for r in rows).items()))

    dictionary = []
    for n, a in sorted(found.items()):
        uid = sorted(a["laws"])[0]
        dictionary.append({
            "alias": a["alias"], "law_uid": uid, "title": a["laws"][uid], "laws": len(a["laws"]),
            "sources": " ".join(sorted(a["sources"])), "in_corpus": uid in laws,
            "collides_with_title": n in titles, "in_graph_table": n in table if table else None,
            "candidates": sum(v for k, v in hits[n].items() if k != "resolved"), "resolved": hits[n]["resolved"]})
    dictionary.sort(key=lambda r: (-r["candidates"], r["alias"]))
    usable = {n: laws[u]["title"] for n, a in sorted(found.items()) for u in a["laws"]
              if len(a["laws"]) == 1 and u in laws and n not in titles}
    write_json(job.dest / "aliases_official.json", usable)
    o_dict = job.table("aliases.jsonl", dictionary, intermediate=True)
    o_map = job.output("aliases_official.json", len(usable))
    job.steps[-1]["outputs"] = [o_dict, o_map]
    o_rows = job.table("rows.jsonl", rows)
    job.step("references", "Match references of the graph against the short names", "그래프의 인용을 약칭과 대조",
             {"candidates": len(rows), "resolved_to_the_official_law": ok, **by_class}, [o_rows])
    counts = {"aliases": len(found), "aliases_usable_by_02": len(usable),
              "aliases_not_in_graph_table": sum(1 for r in dictionary if r["in_graph_table"] is False),
              "candidates": len(rows), "resolved_to_the_official_law": ok, "class": by_class}
    job.finish("official_aliases", "Official short law names against the graph", "공식 법령 약칭과 그래프 대조",
               ALIAS_METHOD, counts,
               [(o_rows, "References to check", "확인할 인용", COLS_REF, rows),
                (o_dict, "Short-name dictionary", "약칭 사전",
                 [view.col("alias", "Short name", "text", "약칭"), view.col("law_uid", "Law", "law_id", "법령"),
                  view.col("title", "Official title", "text", "정식 명칭"),
                  view.col("laws", "Laws with this name", "int", "해당 법령 수"),
                  view.col("sources", "Sources", "text", "출처"),
                  view.col("candidates", "References to check", "int", "확인할 인용"),
                  view.col("resolved", "Resolved", "int", "해결된 인용")], dictionary)])


ALIAS_METHOD = """# Official short names (C1)

Short names come from law.go.kr (`lsAbrv`, and the `법령약칭명` field of the law lists). A reference of the graph is matched
when it was read with such a name, or when the name stands without 「」 right before the reference.

- `alias_unresolved` / `bare_alias_unresolved`: the graph has no target.
- `alias_other_target` / `bare_alias_other_target`: the graph points to a different law (often the citing law itself).

`aliases_official.json` holds the unambiguous names of laws in the corpus that are not also a law title, in the format
`scripts/02_build_graph.py --aliases` reads. It is not applied to any graph by this run.

Caveats: rows are review candidates, not errors. A short name declared by the citing law itself can legitimately mean
something else; a name may be newer than the text that uses the same words."""


# ── C2 ───────────────────────────────────────────────────────────────────────────────────────────────

def title_history(job: Job) -> dict[str, dict]:
    """law uid -> {normalised title: {title, first, last, first_effective, versions}} over every listed version."""
    hist: dict[str, dict] = defaultdict(dict)
    seen = set()
    for _, r in versions(job, ("eflawList", "lawList")):
        key = (r.get("법령일련번호"), r.get("시행일자"), r["법령명한글"])
        if key in seen:
            continue
        seen.add(key)
        title, pro, ef = r["법령명한글"].strip(), str(r.get("공포일자") or ""), str(r.get("시행일자") or "")
        h = hist[law_uid(r["법령ID"])].setdefault(normalize_title(title), {
            "title": title, "first": pro, "last": pro, "first_effective": ef, "versions": 0})
        h["versions"] += 1
        h["first"], h["last"] = min(h["first"], pro), max(h["last"], pro)
        h["first_effective"] = min(h["first_effective"], ef)
    return hist


def renames(job: Job) -> None:
    job.snapshot(("eflawList", "lawList"), required=("eflawList",))
    laws = job.laws()
    titles = {title_norm(d): u for u, d in laws.items()}
    hist = title_history(job)
    ref_date = job.date.replace("-", "")
    old: dict[str, list[tuple[str, dict]]] = defaultdict(list)   # old title -> [(law uid, record)]
    current: dict[str, str] = {}
    future = 0
    for uid, names in hist.items():
        now = title_norm(laws[uid]) if uid in laws else None
        if now is None:
            past = [(h["first_effective"], n) for n, h in names.items() if h["first_effective"] <= ref_date]
            now = max(past)[1] if past else max((h["first_effective"], n) for n, h in names.items())[1]
        current[uid] = laws[uid]["title"] if uid in laws else names[now]["title"]
        for n, h in names.items():
            if n == now:
                continue
            if h["first_effective"] > ref_date:
                future += 1
                continue
            old[n].append((uid, h))
    job.step("history", "Title history per law ID", "법령ID별 제명 이력",
             {"laws": len(hist), "laws_renamed": len({u for v in old.values() for u, _ in v}),
              "old_titles": len(old), "titles_of_later_versions_skipped": future})

    known = {n: {u for u, _ in v} for n, v in old.items()}
    job.spellings = {h["title"] for v in old.values() for _, h in v}
    hits: dict[str, Counter] = defaultdict(Counter)
    rows = []
    only = job.selected(laws)
    for e, text, n, bare in scan_refs(job, known, {d["title"] for d in laws.values()}, only):
        dst, was = law_of(e.get("dst")), known[n]
        if dst in was:
            cls = "resolved_to_the_renamed_law"
        elif RE_OLD_MARK.search(text[:e.get("start", 0)]):
            cls = "historical_reference"
        elif n in titles and dst == titles[n]:
            cls = "title_now_used_by_another_law"
        else:
            cls = ("bare_" if bare else "") + ("old_title_unresolved" if not dst else "old_title_other_target")
        hits[n][cls] += 1
        if cls.endswith(("unresolved", "other_target")):
            uid = sorted(was)[0]
            h = next(h for u, h in old[n] if u == uid)
            rows.append(_ref_row(job, e, h["title"], cls, uid, current[uid]))
    rows.sort(key=lambda r: (r["class"], r["name"], r["uid"]))
    history = []
    for n, v in sorted(old.items()):
        for uid, h in v:
            c = hits[n]
            history.append({
                "law_uid": uid, "old_title": h["title"], "title": current[uid], "in_corpus": uid in laws,
                "first_promulgated": _date(h["first"]), "last_promulgated": _date(h["last"]),
                "versions": h["versions"], "title_reused_by": titles.get(n, ""),
                "citations": sum(c.values()), "candidates": sum(k for x, k in c.items()
                                                                if x.endswith(("unresolved", "other_target")))})
    history.sort(key=lambda r: (-r["candidates"], -r["citations"], r["old_title"]))
    by_class = dict(sorted(Counter(r["class"] for r in rows).items()))
    all_class = dict(sorted(sum((Counter(c) for c in hits.values()), Counter()).items()))
    o_hist = job.table("titles.jsonl", history, intermediate=True)
    job.steps[-1]["outputs"] = [o_hist]
    o_rows = job.table("rows.jsonl", rows)
    job.step("citations", "Citations of old titles", "옛 제명 인용", {"candidates": len(rows), **all_class}, [o_rows])
    counts = {"old_titles": len(old), "renamed_laws": len({r["law_uid"] for r in history}),
              "old_titles_cited": sum(1 for n in old if hits[n]), "candidates": len(rows), "class": all_class}
    job.finish("official_renames", "Citations of old law titles", "옛 법령 제명 인용", RENAME_METHOD, counts,
               [(o_rows, "Citations to check", "확인할 인용", COLS_REF, rows),
                (o_hist, "Title history", "제명 이력",
                 [view.col("law_uid", "Law", "law_id", "법령"), view.col("old_title", "Old title", "text", "옛 제명"),
                  view.col("title", "Current title", "text", "현재 제명"),
                  view.col("first_promulgated", "First promulgated", "date", "최초 공포일"),
                  view.col("last_promulgated", "Last promulgated", "date", "최종 공포일"),
                  view.col("citations", "Citations", "int", "인용 수"),
                  view.col("candidates", "To check", "int", "확인 대상")], history)],
               meta={"candidate_classes": by_class})


def _date(s: str) -> str:
    return f"{s[:4]}-{s[4:6]}-{s[6:]}" if len(s) == 8 else s


RENAME_METHOD = """# Old law titles still cited (C2)

The title history per law ID comes from every version row of `eflawList` (and `lawList`). An old title is a title of an
earlier version that differs from the current one; titles that only exist from a date after the reference date are not
old. References of the graph read with an old title, or with the old title bare before them, are classified:

- `resolved_to_the_renamed_law`: the graph already points to the renamed law (counted, not listed).
- `historical_reference`: written as 구 「...」 (counted, not listed).
- `title_now_used_by_another_law`: the old title is today another law's title (counted, not listed).
- `old_title_unresolved`, `old_title_other_target` (and `bare_` forms): listed as review candidates.

Caveats: rows are review candidates, not errors. A citation of an old title can be intended (transitional provisions)."""
