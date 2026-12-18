# SPDX-License-Identifier: Apache-2.0
"""D5 triage of the "word not in the law" findings and D6 the everyday-term index.

D5 reads the grounding findings of an earlier run (`grounding.jsonl`, rows with `where == not_in_law`) and says, for each
word, whether law.go.kr knows it as an official legal term (`lstrm`), as an everyday term (`dlytrmList`), as both or as
neither. D6 reads the everyday terms (`dlytrmList`) and their links to legal terms (`dlytrmRlt`) and writes a synonym
index for search."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.platform import view

from . import terms as T
from .job import Job, jsonl, records

FINDING_FILES = ("grounding.jsonl",)


def key(term: str) -> str:
    return re.sub(r"[\s\"'“”‘’「」『』()]+", "", str(term or ""))


def locate(ref: str, runs: Path | None = None) -> Path:
    """The grounding file of a run id, a run directory or a file."""
    p = Path(ref)
    if not p.exists() and runs and (Path(runs) / ref).exists():
        p = Path(runs) / ref
    if p.is_file():
        return p
    for d in (p, p / "tool", p / "analysis"):
        for n in FINDING_FILES:
            if (d / n).is_file():
                return d / n
    found = sorted(p.rglob(FINDING_FILES[0])) if p.is_dir() else []
    if not found:
        raise SystemExit(f"no {FINDING_FILES[0]} in {ref}")
    return found[0]


def everyday_names(job: Job) -> dict[str, str]:
    """key -> name of the everyday terms of dlytrmList."""
    out: dict[str, str] = {}
    for doc in job.cached("dlytrmList", "read everyday terms"):
        for r in records(doc, "일상용어명"):
            name = str(r["일상용어명"]).strip()
            if name:
                out.setdefault(key(name), name)
    return out


def root_of(laws: dict[str, dict], uid: str) -> str:
    seen = set()
    while uid in laws and laws[uid].get("parent_uid") in laws and uid not in seen:
        seen.add(uid)
        uid = laws[uid]["parent_uid"]
    return uid


# ── D5 ───────────────────────────────────────────────────────────────────────────────────────────────

CLASSES = ("official_term", "official_and_everyday", "everyday_term", "neither")


def unknown_words(job: Job) -> None:
    ref = getattr(job, "findings", None)
    if not ref:
        raise SystemExit("--findings is required: a run or file with grounding.jsonl")
    path = locate(str(ref), getattr(job, "runs", None))
    job.snapshot(("lstrm", "dlytrmList"), required=("lstrm", "dlytrmList"))
    laws = job.laws()
    only = job.selected(laws)
    findings = [f for f in jsonl(path) if f.get("where", "not_in_law") == "not_in_law"
                and f.get("status", "accepted") == "accepted" and f.get("term")]
    for f in findings:
        f["_law"] = f.get("law") or str(f.get("key", "")).split(".")[0]
    if only is not None:
        findings = [f for f in findings if f["_law"] in only]
    job.step("findings", "Read the findings of the grounding check", "근거 검사 결과 읽기",
             {"findings": len(findings), "file": path.name})
    defs, c = T.definitions(job, laws)
    by_term: dict[str, list[dict]] = defaultdict(list)
    for d in defs:
        by_term[key(d["term"])].append(d)
    everyday = everyday_names(job)
    o_defs = job.table("definitions.jsonl", [{k: d[k] for k in ("term", "law_uid", "law", "family")} for d in defs],
                       intermediate=True)
    job.step("dictionaries", "Official terms and everyday terms", "공식 법령용어와 일상용어",
             {"official_terms": len(by_term), "everyday_terms": len(everyday), **dict(sorted(c.items()))}, [o_defs])

    agg: dict[str, dict] = {}
    for f in findings:
        k = key(f["term"])
        a = agg.setdefault(k, {"term": f["term"], "findings": 0, "articles": set(), "laws": set(), "own_family": 0})
        a["findings"] += 1
        a["articles"].add(f.get("key", ""))
        a["laws"].add(f["_law"])
        fam = root_of(laws, f["_law"])
        if any(d["family"] == fam for d in by_term.get(k, ())):
            a["own_family"] += 1
    rows = []
    for k, a in agg.items():
        official, day = by_term.get(k, []), k in everyday
        cls = ("official_and_everyday" if official and day else "official_term" if official
               else "everyday_term" if day else "neither")
        first = official[0] if official else None
        rows.append({"term": a["term"], "class": cls, "findings": a["findings"], "n_articles": len(a["articles"]),
                     "n_laws": len(a["laws"]), "findings_in_defining_family": a["own_family"],
                     "n_defining_laws": len({d["law"] for d in official}),
                     "law_uid": next((d["law_uid"] for d in official if d["law_uid"]), ""),
                     "defined_in": first["law"] if first else "",
                     "definition": first["definition"][:200] if first else ""})
    rows.sort(key=lambda r: (CLASSES.index(r["class"]), -r["findings"], r["term"]))
    by_class = {k: sum(r["findings"] for r in rows if r["class"] == k) for k in CLASSES}
    terms_by_class = {k: sum(r["class"] == k for r in rows) for k in CLASSES}
    o_rows = job.table("rows.jsonl", rows)
    job.step("triage", "Classify each word", "단어별 분류",
             {"words": len(rows), **{f"words_{k}": v for k, v in terms_by_class.items()}}, [o_rows])
    counts = {"findings": len(findings), "words": len(rows), "candidates": len(rows),
              "findings_by_class": by_class, "words_by_class": terms_by_class,
              "findings_in_defining_family": sum(r["findings_in_defining_family"] for r in rows)}
    cols = [view.col("term", "Word", "text", "단어"), view.col("class", "Class", "text", "분류"),
            view.col("findings", "Findings", "int", "후보 수"), view.col("n_articles", "Articles", "int", "조문 수"),
            view.col("n_laws", "Laws", "int", "법령 수"),
            view.col("findings_in_defining_family", "Findings in a law family that defines it", "int", "정의한 법령 계열 안의 후보 수"),
            view.col("n_defining_laws", "Defining laws", "int", "정의한 법령 수"),
            view.col("law_uid", "A defining law", "law_id", "정의한 법령"), view.col("defined_in", "Defined in", "text", "정의 출처"),
            view.col("definition", "Definition", "text", "정의")]
    job.finish("official_unknown_words", "Triage of words not found in their law", "법령에 없는 단어의 분류", UNKNOWN_METHOD,
               counts, [(o_rows, "Words by class", "분류별 단어", cols, rows)], meta={"findings_file": path.name})


UNKNOWN_METHOD = """# Words not in the law (D5)

Input: `grounding.jsonl` of a grounding-check run (`--findings`); the rows whose accepted answer used a word that the
law's own text does not contain (`where = not_in_law`). Other rows are ignored.

Each word is looked up, spaces and brackets ignored, in two law.go.kr dictionaries:

- `official_term`: the statute-definition dictionary (`lstrm`, code 011402) defines it in some law.
- `everyday_term`: it is an everyday term of `dlytrmList`.
- `official_and_everyday`: both. `neither`: neither dictionary knows it.

`findings_in_defining_family` counts findings in a law that belongs to the family (act, decree, rule) of a law that
defines the word; those point at a definition our extraction may have missed or at a word the law borrows.

The dictionaries are law.go.kr's as collected, so a word absent from them may still be a defined term, and a word present
may be used in another sense (see the homonym analysis). Rows are review candidates, not errors."""


# ── D6 ───────────────────────────────────────────────────────────────────────────────────────────────

def links(job: Job) -> tuple[dict[str, dict], dict[str, list[dict]]]:
    """everyday key -> {id, name}; everyday key -> its links (legal term, relation) from dlytrmRlt."""
    names: dict[str, dict] = {}
    for doc in job.cached("dlytrmList", "read everyday terms"):
        for r in records(doc, "일상용어명"):
            name = str(r["일상용어명"]).strip()
            if name:
                names.setdefault(key(name), {"id": str(r.get("id", "")), "name": name})
    out: dict[str, list[dict]] = {}
    for doc in job.cached("dlytrmRlt", "read links"):
        for r in records(doc, "일상용어명"):
            name = str(r["일상용어명"]).strip()
            names.setdefault(key(name), {"id": str(r.get("id", "")), "name": name})
            got = out.setdefault(key(name), [])
            for link in T.as_list(r.get("연계용어")):
                if isinstance(link, dict) and str(link.get("법령용어명", "")).strip():
                    got.append({"legal_term": str(link["법령용어명"]).strip(), "relation": str(link.get("용어관계", "")).strip()})
    return names, out


def everyday_terms(job: Job) -> None:
    job.snapshot(("dlytrmList", "dlytrmRlt", "lstrm"), required=("dlytrmList",))
    has_lstrm = any(p.startswith("lstrm/") for p in job.snapshot_paths)
    has_rlt = any(p.startswith("dlytrmRlt/") for p in job.snapshot_paths)
    laws = job.laws()
    only = job.selected(laws)
    if only is not None and not has_lstrm:
        raise SystemExit("--laws needs lstrm answers: which law defines a legal term")
    defined: dict[str, list[dict]] = defaultdict(list)
    if has_lstrm:
        defs, c = T.definitions(job, laws)
        for d in defs:
            defined[key(d["term"])].append(d)
        job.step("definitions", "Official definitions of the legal terms", "법령용어의 공식 정의", dict(sorted(c.items())))
    names, rlt = links(job)
    job.step("read", "Read the everyday terms and their links", "일상용어와 연계용어 읽기",
             {"everyday_terms": len(names), "terms_with_a_collected_link_answer": len(rlt),
              "links": sum(len(v) for v in rlt.values())})
    rows, pairs = [], []
    for k, info in sorted(names.items(), key=lambda kv: kv[1]["name"]):
        got = [dict(x, defs=defined.get(key(x["legal_term"]), [])) for x in rlt.get(k, [])]
        if only is not None:
            got = [x for x in got if any(d["law_uid"] in only or d["family"] in only for d in x["defs"])]
            if not got:
                continue
        cls = "mapped" if got else "no_link" if k in rlt else "not_collected"
        for x in got:
            pairs.append({"everyday_term": info["name"], "legal_term": x["legal_term"], "relation": x["relation"],
                          "n_defining_laws": len({d["law"] for d in x["defs"]}),
                          "law_uid": next((d["law_uid"] for d in x["defs"] if d["law_uid"]), "")})
        rows.append({"term": info["name"], "id": info["id"], "class": cls, "n_links": len(got),
                     "legal_terms": "; ".join(dict.fromkeys(x["legal_term"] for x in got)),
                     "relations": "; ".join(dict.fromkeys(x["relation"] for x in got if x["relation"])),
                     "undefined_links": sum(not x["defs"] for x in got) if has_lstrm else None,
                     "law_uid": next((d["law_uid"] for x in got for d in x["defs"] if d["law_uid"]), "")})
    by_class = {k: sum(r["class"] == k for r in rows) for k in ("mapped", "no_link", "not_collected")}
    o_rows = job.table("rows.jsonl", rows)
    o_pairs = job.table("pairs.jsonl", pairs, intermediate=True)
    job.step("index", "Synonym index", "동의어 색인", {"terms": len(rows), "pairs": len(pairs), **by_class}, [o_rows, o_pairs])
    counts = {"everyday_terms": len(rows), "candidates": len(rows), "pairs": len(pairs), "class": by_class,
              "relations": dict(sorted(Counter(p["relation"] for p in pairs).items())),
              "with_official_definitions": has_lstrm, "link_answers_collected": has_rlt}
    cols = [view.col("term", "Everyday term", "text", "일상용어"), view.col("class", "Class", "text", "분류"),
            view.col("n_links", "Links", "int", "연계용어 수"), view.col("legal_terms", "Legal terms", "text", "법령용어"),
            view.col("relations", "Relations", "text", "관계"), view.col("undefined_links", "Links without a definition", "int", "정의가 없는 연계용어"),
            view.col("law_uid", "A defining law", "law_id", "정의한 법령")]
    pcols = [view.col("everyday_term", "Everyday term", "text", "일상용어"), view.col("legal_term", "Legal term", "text", "법령용어"),
             view.col("relation", "Relation", "text", "관계"), view.col("n_defining_laws", "Defining laws", "int", "정의한 법령 수"),
             view.col("law_uid", "A defining law", "law_id", "정의한 법령")]
    job.finish("official_everyday_terms", "Everyday terms and their legal terms", "일상용어와 법령용어의 연결", EVERYDAY_METHOD,
               counts, [(o_rows, "Everyday terms", "일상용어", cols, rows), (o_pairs, "Term pairs", "용어 쌍", pcols, pairs)])


EVERYDAY_METHOD = """# Everyday terms (D6)

Source: `dlytrmList` (the everyday terms) and `dlytrmRlt` (one answer per everyday term with its linked legal terms and
the relation, such as 동의어 or 연관어). The result is a synonym index for the viewer and the GUI search: `rows.jsonl`
has one row per everyday term, `pairs.jsonl` one row per link.

- `mapped`: at least one linked legal term. `no_link`: the answer was collected and holds no link.
  `not_collected`: no `dlytrmRlt` answer was collected for the term (the collection is partial).
- With `lstrm` answers, `law_uid` and `undefined_links` tell which law defines the linked legal term. With `--laws`, only
  links whose legal term one of the selected laws (or its family) defines are kept.

The links are law.go.kr's; a relation word like 연관어 is weaker than a synonym. Rows are review candidates, not errors."""
