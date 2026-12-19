# SPDX-License-Identifier: Apache-2.0
"""D1 recall of our definition extraction and D3 terms used in a law that only other laws define.

Both compare law.go.kr's statute-definition dictionary (`lstrm`, code 011402, source = a law or rule title) with the
defined-term table of the graph run (`terms*.jsonl`)."""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from lawlean.corpus.ids import normalize_title
from lawlean.platform import view

from . import terms as T
from .job import Job, jsonl

GENERIC = 20            # a term defined by this many families or more is probably an everyday word


def norm(term: str) -> str:
    """A term as a comparison key: no spaces, quotes or brackets."""
    return re.sub(r"[\s\"'“”‘’「」『』()]+", "", term)


def other_titles(job: Job) -> dict[str, str]:
    """Normalised titles of the rules and ordinances of the graph -> uid (the dictionary also takes rule definitions)."""
    out: dict[str, str] = {}
    for name in ("docs_admrule.jsonl", "docs_ordinance.jsonl"):
        if (job.graph / name).is_file():
            out.update({d.get("title_norm") or normalize_title(d.get("title", "")): d["uid"] for d in jsonl(job.graph / name)})
    return out


def our_terms(job: Job) -> dict[str, dict[str, dict]]:
    """law uid -> term key -> our row, over terms.jsonl and the rule and ordinance term tables."""
    by: dict[str, dict[str, dict]] = defaultdict(dict)
    for name in ("terms.jsonl", "terms_admrule.jsonl", "terms_ordinance.jsonl"):
        if (job.graph / name).is_file():
            for r in jsonl(job.graph / name):
                by[r["law_uid"]].setdefault(norm(r["term"]), r)
    return by


# ── D1 ───────────────────────────────────────────────────────────────────────────────────────────────

def recall(job: Job) -> None:
    job.snapshot(("lstrm",), required=("lstrm",))
    laws = job.laws()
    defs, c = T.definitions(job, laws, other_titles(job))
    only = job.selected(laws)
    ours = our_terms(job)
    anywhere: dict[str, set[str]] = defaultdict(set)
    for uid, rows in ours.items():
        for k in rows:
            anywhere[k].add(uid)
    official: dict[str, set[str]] = defaultdict(set)
    stats: Counter = Counter()
    rows: list[dict] = []
    for i, d in enumerate(defs, 1):
        if i % 2000 == 0:
            job.tick("compare", i, len(defs), d["term"])
        uid = d["law_uid"]
        if not uid:
            stats["source_not_in_the_graph"] += 1
            continue
        if only is not None and uid not in only:
            continue
        key = norm(d["term"])
        official[uid].add(key)
        stats["compared"] += 1
        if key in ours.get(uid, {}):
            stats["matched"] += 1
            continue
        elsewhere = sorted(anywhere.get(key, ()))
        cls = "defined_elsewhere_in_ours" if elsewhere else "missed"
        stats[cls] += 1
        rows.append({"term": d["term"], "class": cls, "law_uid": uid, "law": d["law"], "definition": d["definition"][:200],
                     "ours_in": ", ".join(elsewhere[:5]) + (f", +{len(elsewhere) - 5}" if len(elsewhere) > 5 else "")})
    rows.sort(key=lambda r: (r["class"], r["law_uid"], r["term"]))
    extra = [{"term": r["term"], "class": "ours_only", "law_uid": uid, "definition": (r.get("definition_text") or "")[:200]}
             for uid in sorted(official) for k, r in sorted(ours.get(uid, {}).items()) if k not in official[uid]]
    stats["ours_only"] = len(extra)
    o_rows = job.table("rows.jsonl", rows)
    o_extra = job.table("extra.jsonl", extra, intermediate=True)
    job.step("compare", "Compare official definitions with our defined terms", "공식 정의와 우리 정의어 대조",
             {**dict(sorted(c.items())), **dict(sorted(stats.items()))}, [o_rows, o_extra])
    done = stats["compared"]
    counts = {"official_definitions": len(defs), "compared": done, "matched": stats["matched"],
              "candidates": len(rows), "missed": stats["missed"],
              "defined_elsewhere_in_ours": stats["defined_elsewhere_in_ours"], "ours_only": len(extra),
              "source_not_in_the_graph": stats["source_not_in_the_graph"],
              "recall": round(stats["matched"] / done, 4) if done else None, "laws_compared": len(official)}
    cols = [view.col("term", "Term", "text", "용어"), view.col("class", "Class", "text", "분류"),
            view.col("law_uid", "Law", "law_id", "법령"), view.col("law", "Source title", "text", "출처 제명"),
            view.col("definition", "Official definition", "text", "공식 정의"),
            view.col("ours_in", "Our definition in", "text", "우리가 정의한 곳")]
    job.finish("official_definitions", "Recall of our definition extraction", "정의어 추출의 재현율", RECALL_METHOD, counts,
               [(o_rows, "Official definitions we lack", "우리에게 없는 공식 정의", cols, rows),
                (o_extra, "Our terms the dictionary lacks", "사전에 없는 우리 정의어", cols[:3] + cols[4:5], extra)])


RECALL_METHOD = """# Recall of the definition extraction (D1)

Official side: law.go.kr `lstrm` entries of the statute dictionary (011402) whose source title is a law, rule or ordinance of
the graph. Our side: `terms.jsonl` (and the rule and ordinance term tables when the graph has them). A pair (law, term) is
matched when we define the term in that same law; terms are compared without spaces, quotes and brackets.

- `missed`: we define the term in no law at all.
- `defined_elsewhere_in_ours`: we define it, but not in the source law the dictionary names.
- `ours_only` (extra.jsonl): we define a term in a law that the dictionary covers, but the dictionary lacks it.
- `recall` = matched / compared. Sources not in the graph are counted, not compared.

Caveats: the dictionary is not complete and may be newer than the pin; it may list a definition under the rule or the
act that quotes it. Rows are review candidates, not errors."""


# ── D3 ───────────────────────────────────────────────────────────────────────────────────────────────

RE_RUN = re.compile(r"[가-힣ㆍ·A-Za-z0-9]{2,}")


def used_terms(text: str, vocab) -> set[str]:
    """Vocabulary terms a text uses: a run of letters, or the run without up to three trailing characters (particles)."""
    found = set()
    for m in RE_RUN.finditer(text):
        run = m.group()
        for k in range(len(run), max(1, len(run) - 4), -1):
            if run[:k] in vocab:
                found.add(run[:k])
                break
    return found


def outside(job: Job) -> None:
    job.snapshot(("lstrm",), required=("lstrm",))
    laws = job.laws()
    defs, c = T.definitions(job, laws)
    only = job.selected(laws)

    def root(uid: str) -> str:
        seen = set()
        while laws[uid].get("parent_uid") in laws and uid not in seen:
            seen.add(uid)
            uid = laws[uid]["parent_uid"]
        return uid

    families: dict[str, set[str]] = defaultdict(set)       # term key -> families that define it
    sources: dict[str, list[str]] = defaultdict(list)
    sample_def: dict[str, str] = {}
    for d in defs:
        k = norm(d["term"])
        if len(k) >= 2:
            families[k].add(d["family"])
            sources[k].append(d["law"])
            sample_def.setdefault(k, d["definition"][:200])
    n_official = len(families)
    for r in jsonl(job.graph / "terms.jsonl"):
        k = norm(r["term"])
        if len(k) >= 2 and r["law_uid"] in laws:
            families[k].add(root(r["law_uid"]))
            sources[k].append(laws[r["law_uid"]]["title"])
            sample_def.setdefault(k, (r.get("definition_text") or "")[:200])
    job.step("vocabulary", "Defined terms of the dictionary and of our table", "사전과 우리 표의 정의어",
             {"official_terms": n_official, "terms": len(families), **dict(sorted(c.items()))})

    used: dict[str, set[str]] = defaultdict(set)
    for i, u in enumerate(jsonl(job.graph / "units.jsonl"), 1):
        own = u["uid"].split(".")[0]
        if only is not None and own not in only:
            continue
        if i % 5000 == 0:
            job.tick("scan units", i)
        if own in laws:
            used[own] |= used_terms(u.get("text", ""), families)
    per_term: dict[str, Counter] = defaultdict(Counter)
    per_law = []
    for uid in sorted(used):
        fam, own_n = root(uid), 0
        for k in used[uid]:
            has = fam in families[k]
            per_term[k]["own" if has else "outside"] += 1
            own_n += has
        per_law.append({"law_uid": uid, "title": laws[uid]["title"], "terms_used": len(used[uid]), "own": own_n,
                        "outside_only": len(used[uid]) - own_n})
    rows = []
    for k, n in per_term.items():
        if not n["outside"]:
            continue
        nf = len(families[k])
        names = list(dict.fromkeys(sources[k]))
        rows.append({"term": k, "class": "many_definers" if nf >= GENERIC else "defined_elsewhere",
                     "laws_using": n["own"] + n["outside"], "laws_with_own_definition": n["own"],
                     "laws_without": n["outside"], "n_families": nf,
                     "sources": "; ".join(names[:5]) + (f"; +{len(names) - 5}" if len(names) > 5 else ""),
                     "definition": sample_def.get(k, "")})
    rows.sort(key=lambda r: (r["class"] != "defined_elsewhere", -r["laws_without"], r["term"]))
    pairs = sum(sum(n.values()) for n in per_term.values())
    out = sum(n["outside"] for n in per_term.values())
    o_rows = job.table("rows.jsonl", rows)
    o_laws = job.table("definition_laws.jsonl", per_law, intermediate=True)
    job.step("scan", "Terms each law uses and whether the law's family defines them", "법령이 쓰는 용어와 소속 계열의 정의 여부",
             {"laws": len(per_law), "pairs": pairs, "pairs_outside_only": out}, [o_laws, o_rows])
    by_class = dict(sorted(Counter(r["class"] for r in rows).items()))
    counts = {"laws": len(per_law), "pairs": pairs, "pairs_defined_in_own_family": pairs - out, "pairs_outside_only": out,
              "share_outside_only": round(out / pairs, 4) if pairs else None, "terms_used_outside_only": len(rows),
              "candidates": len(rows), "class": by_class}
    cols = [view.col("term", "Term", "text", "용어"), view.col("class", "Class", "text", "분류"),
            view.col("laws_using", "Laws using it", "int", "쓰는 법령 수"),
            view.col("laws_with_own_definition", "With own definition", "int", "자체 정의가 있는 법령"),
            view.col("laws_without", "Without", "int", "자체 정의가 없는 법령"),
            view.col("n_families", "Defining families", "int", "정의한 계열 수"),
            view.col("sources", "Defined in", "text", "정의한 곳"), view.col("definition", "Definition", "text", "정의")]
    job.finish("official_outside_definitions", "Terms defined only outside the law that uses them",
               "쓰는 법령 밖에서만 정의된 용어", OUTSIDE_METHOD, counts,
               [(o_rows, "Terms to check", "확인할 용어", cols, rows),
                (o_laws, "Per law", "법령별",
                 [view.col("law_uid", "Law", "law_id", "법령"), view.col("title", "Title", "text", "제명"),
                  view.col("terms_used", "Defined terms used", "int", "쓴 정의어"), view.col("own", "Own family defines", "int", "계열이 정의"),
                  view.col("outside_only", "Only others define", "int", "다른 곳만 정의")], per_law)])


OUTSIDE_METHOD = """# Terms used but defined only elsewhere (D3)

Measurement for ADR 1 (do terms that a law leaves undefined need outside definitions).

Vocabulary: every term that the statute dictionary (`lstrm` 011402) or our table defines. Use: a term of the vocabulary
appears in the text of a unit as a run of letters, or as the run minus up to three trailing characters (particles); the
longest such prefix counts. Terms written with spaces are matched without them. A law's family is the act with its decrees
and rules. A term is `own` for a law when the law's family defines it, otherwise `outside only`.

- `defined_elsewhere`: some families define the term, the using laws do not. `many_definers`: 20 families or more define
  it, so it is probably an everyday word (weak).

Caveats: this matches words, not meanings; a common word defined once in some law shows up in many others. Compounds that
are not in the vocabulary are not split. Rows are review candidates, not errors."""
