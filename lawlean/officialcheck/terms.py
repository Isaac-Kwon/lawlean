# SPDX-License-Identifier: Apache-2.0
"""D2 term conflicts and D4 homonyms from law.go.kr's statute-definition dictionary (lstrm, code 011402).

An answer lists one entry per dictionary hit of one name; `출처` is given, in order, for the 법령정의사전 entries only, so it
is aligned with those. An answer where the two counts differ is counted and its sources are left unknown."""
from __future__ import annotations

import html
import re
from collections import Counter, defaultdict

from lawlean.corpus.ids import normalize_title
from lawlean.platform import view

from .job import Job, title_norm

STATUTE_DICT = "011402"             # 법령정의사전: definitions taken from statutes
SIMILAR = 0.35                      # character-bigram Jaccard at or above this: the same sense in other words
RE_TAG = re.compile(r"<[^<>]*>")
RE_CUT_TAG = re.compile(r"<\s*(?:개정|신설|본조)[^<>]*$")
RE_PLACEHOLDER = re.compile(r"^(?:대통령령|총리령|[가-힣]*부령|[가-힣]*규칙|조례)\s*(?:으로|로)\s*정하는")
RE_CITES = re.compile(r"(?:」|법|영|규칙)\s*제\d+조")


def as_list(v) -> list:
    return [] if v is None else v if isinstance(v, list) else [v]


def clean(text: str) -> str:
    t = html.unescape(html.unescape(str(text or "")))
    t = RE_CUT_TAG.sub("", RE_TAG.sub(" ", t))
    return " ".join(t.split())


def key_of(text: str) -> str:
    return re.sub(r"[\W_]+", "", text)


def source_title(src: str) -> str:
    """`title[법률 제N호, date, type]` -> title."""
    return src.rsplit("[", 1)[0].strip() if "[" in src else src.strip()


def borrowed(term: str, definition: str) -> bool:
    """"「X법」 제2조제1호에 따른 <term>을 말한다": the definition only points at another one."""
    k = key_of(definition)
    return bool(RE_CITES.search(definition)) and re.search(f"에따른{re.escape(key_of(term))}(?:을|를)?말한다", k) is not None


def definitions(job: Job, laws: dict[str, dict], more: dict[str, str] | None = None) -> tuple[list[dict], Counter]:
    """Every statute-dictionary entry with a source. `more` maps a normalised title to a uid of another corpus (rules)."""
    by_title = {**(more or {}), **{title_norm(d): u for u, d in laws.items()}}

    def root(uid: str) -> str:
        seen = set()
        while laws[uid].get("parent_uid") in laws and uid not in seen:
            seen.add(uid)
            uid = laws[uid]["parent_uid"]
        return uid

    out, c = [], Counter()
    for doc in job.cached("lstrm", "read definitions"):
        s = doc.get("LsTrmService")
        if not isinstance(s, dict):
            c["answers_without_a_term"] += 1
            continue
        codes = as_list(s.get("법령용어코드"))
        names, texts = as_list(s.get("법령용어명_한글")), as_list(s.get("법령용어정의"))
        picks = [i for i, code in enumerate(codes) if code == STATUTE_DICT and i < len(names) and i < len(texts)]
        c["entries_of_other_dictionaries"] += len(codes) - len(picks)
        sources = as_list(s.get("출처"))
        if picks and len(sources) != len(picks):
            c["answers_with_unaligned_sources"] += 1
            sources = []
        for n, i in enumerate(picks):
            term, text = clean(names[i]), clean(texts[i])
            if not term or not text or text.endswith("(으)로 이동"):
                c["empty_or_redirect"] += 1
                continue
            title = source_title(str(sources[n])) if sources and sources[n] else ""
            uid = by_title.get(normalize_title(title)) if title else None
            if not title:
                c["entries_without_source"] += 1
                continue
            family = root(uid) if uid in laws else uid or re.sub(r"(?:시행령|시행규칙)$", "", normalize_title(title))
            out.append({"term": term, "law_uid": uid or "", "law": title, "family": family, "definition": text,
                        "key": key_of(text), "borrowed": borrowed(term, text)})
    c["definitions"] = len(out)
    return out, c


def group(defs: list[dict], only: set[str] | None) -> dict[str, list[dict]]:
    """term (spaces ignored) -> its distinct (law, definition) entries."""
    by: dict[str, dict] = defaultdict(dict)
    for d in defs:
        by[re.sub(r"\s+", "", d["term"])].setdefault((normalize_title(d["law"]), d["key"]), d)
    groups = {t: sorted(v.values(), key=lambda d: (d["law"], d["key"])) for t, v in by.items()}
    if only is not None:
        groups = {t: v for t, v in groups.items() if any(d["law_uid"] in only for d in v)}
    return groups


def classify(entries: list[dict]) -> str:
    if RE_PLACEHOLDER.match(entries[0]["term"]):
        return "placeholder_term"
    if len({d["key"] for d in entries}) == 1:
        return "same_definition"
    own = [d for d in entries if not d["borrowed"]]
    if len({d["key"] for d in own}) <= 1:
        return "other_definitions_only_borrow"
    if len({normalize_title(d["law"]) for d in own}) == 1:
        return "differs_within_one_law"
    return "differs_within_family" if len({d["family"] for d in own}) == 1 else "differs_across_families"


def bigrams(text: str) -> set[str]:
    k = re.sub(r"(?:을|를)?말한다.*$", "", key_of(text)) or key_of(text)
    return {k[i:i + 2] for i in range(max(1, len(k) - 1))}


def senses(entries: list[dict]) -> list[list[dict]]:
    """Single-linkage clusters of the own definitions by wording similarity, largest first."""
    by_key: dict[str, list[dict]] = defaultdict(list)
    for d in entries:
        if not d["borrowed"]:
            by_key[d["key"]].append(d)
    clusters: list[tuple[list[set], list[dict]]] = []
    for k in sorted(by_key):
        grams = bigrams(by_key[k][0]["definition"])
        near = [c for c in clusters if any(len(grams & g) / len(grams | g) >= SIMILAR for g in c[0])]
        merged = ([grams], list(by_key[k]))
        for c in near:
            merged[0].extend(c[0])
            merged[1].extend(c[1])
            clusters.remove(c)
        clusters.append(merged)
    return sorted((c[1] for c in clusters), key=lambda c: (-len(c), c[0]["law"]))


def _sources(entries: list[dict], n: int = 6) -> str:
    names = list(dict.fromkeys(d["law"] for d in entries))
    return "; ".join(names[:n]) + (f"; +{len(names) - n}" if len(names) > n else "")


def _first_uid(entries: list[dict]) -> str:
    return next((d["law_uid"] for d in entries if d["law_uid"]), "")


def _read(job: Job) -> dict[str, list[dict]]:
    job.snapshot(("lstrm",), required=("lstrm",))
    laws = job.laws()
    defs, c = definitions(job, laws)
    o = job.table("definitions.jsonl", [{k: d[k] for k in ("term", "law_uid", "law", "definition", "borrowed")}
                                        for d in defs], intermediate=True)
    job.step("definitions", "Statute definitions and their sources", "법령 정의와 출처", dict(sorted(c.items())), [o])
    groups = group(defs, job.selected(laws))
    job.defs_counts = c
    return groups


TERM_COLS = [view.col("term", "Term", "text", "용어"), view.col("class", "Class", "text", "분류"),
             view.col("n_sources", "Laws", "int", "법령 수"), view.col("n_definitions", "Definitions", "int", "정의 수"),
             view.col("among_statutes", "Class among corpus statutes", "text", "말뭉치 법령만 볼 때의 분류"),
             view.col("n_statutes", "Corpus statutes", "int", "말뭉치 법령 수"),
             view.col("law_uid", "A defining law", "law_id", "정의한 법령"), view.col("sources", "Sources", "text", "출처"),
             view.col("definition_a", "Definition", "text", "정의"), view.col("definition_b", "Another definition", "text", "다른 정의")]


def _term_row(entries: list[dict], cls: str) -> dict:
    distinct = list({d["key"]: d for d in entries if not d["borrowed"]}.values()) or entries
    statutes = [d for d in entries if d["law_uid"]]                    # the rest come from administrative rules
    return {"term": entries[0]["term"], "class": cls,
            "among_statutes": classify(statutes) if len(statutes) > 1 else "", "n_statutes": len({d["law_uid"] for d in statutes}), "n_sources": len({normalize_title(d["law"]) for d in entries}),
            "n_definitions": len({d["key"] for d in entries}), "law_uid": _first_uid(entries),
            "sources": _sources(entries), "definition_a": distinct[0]["definition"][:200],
            "definition_b": distinct[1]["definition"][:200] if len(distinct) > 1 else ""}


# ── D2 ───────────────────────────────────────────────────────────────────────────────────────────────

def conflicts(job: Job) -> None:
    groups = _read(job)
    many = [_term_row(v, classify(v)) for v in groups.values() if len(v) > 1]
    many.sort(key=lambda r: (not r["among_statutes"].startswith("differs_"), r["class"], -r["n_definitions"], r["term"]))
    rows = [r for r in many if r["class"].startswith("differs_")]
    by_class = dict(sorted(Counter(r["class"] for r in many).items()))
    o_terms = job.table("term_checks.jsonl", many, intermediate=True)
    o_rows = job.table("rows.jsonl", rows)
    job.step("classify", "Terms defined more than once", "두 번 넘게 정의된 용어",
             {"terms": len(groups), "defined_more_than_once": len(many), **by_class}, [o_terms, o_rows])
    among = dict(sorted(Counter(r["among_statutes"] for r in many if r["among_statutes"]).items()))
    counts = {"terms": len(groups), "defined_more_than_once": len(many), "candidates": len(rows),
              "candidates_among_corpus_statutes": sum(v for k, v in among.items() if k.startswith("differs_")),
              "class": by_class, "among_corpus_statutes": among}
    job.finish("official_term_conflicts", "Terms with differing official definitions", "정의가 서로 다른 법령 용어",
               CONFLICT_METHOD, counts,
               [(o_rows, "Differing definitions", "서로 다른 정의", TERM_COLS, rows),
                (o_terms, "Every term defined more than once", "여러 번 정의된 용어 전체", TERM_COLS, many)])


CONFLICT_METHOD = """# Term conflicts (D2)

Source: law.go.kr `lstrm` answers, the 법령정의사전 entries with a source law. Definitions are compared after removing
markup, amendment tags, spaces and punctuation. Terms are compared with spaces removed.

- `differs_across_families`: laws of different families (act with its decrees and rules) define the term differently.
- `differs_within_family`, `differs_within_one_law`: inside one family or one law.
- `other_definitions_only_borrow`, `same_definition`, `placeholder_term` (대통령령으로 정하는 ...): counted, not listed.

The dictionary also takes definitions from administrative rules. `among_statutes` classifies a term over the sources that
are statutes of the corpus alone (matched by title); `candidates_among_corpus_statutes` counts those that differ there.

The count covers the dictionary as collected, so it is not the count of conflicts in the pinned corpus: the dictionary may
miss definitions and may be newer than the pin. Different wording need not mean a different meaning. Rows are review
candidates, not errors."""


# ── D4 ───────────────────────────────────────────────────────────────────────────────────────────────

def homonyms(job: Job) -> None:
    groups = _read(job)
    rows, sense_rows = [], []
    todo = sorted((t, v) for t, v in groups.items() if len(v) > 1 and classify(v) == "differs_across_families")
    for i, (_, v) in enumerate(todo, 1):
        job.tick("cluster senses", i, len(todo), v[0]["term"])
        cl = senses(v)
        rows.append({**_term_row(v, "dissimilar_senses" if len(cl) > 1 else "similar_wording"), "senses": len(cl)})
        for n, c in enumerate(cl, 1):
            sense_rows.append({"term": v[0]["term"], "sense": n, "law_uid": _first_uid(c), "n_laws":
                               len({normalize_title(d["law"]) for d in c}), "sources": _sources(c),
                               "definition": c[0]["definition"][:300]})
    rows.sort(key=lambda r: (not r["among_statutes"].startswith("differs_"), -r["senses"], -r["n_definitions"], r["term"]))
    order = {r["term"]: i for i, r in enumerate(rows)}
    sense_rows.sort(key=lambda r: (order[r["term"]], r["sense"]))
    by_class = dict(sorted(Counter(r["class"] for r in rows).items()))
    o_senses = job.table("senses.jsonl", sense_rows, intermediate=True)
    o_rows = job.table("rows.jsonl", rows)
    job.step("senses", "Group the definitions of each term by wording", "용어별 정의를 문구 유사도로 묶음",
             {"terms": len(rows), **by_class}, [o_senses, o_rows])
    statutes = sum(r["among_statutes"] == "differs_across_families" for r in rows)
    counts = {"terms": len(groups), "candidates": len(rows), "candidates_among_corpus_statutes": statutes,
              "senses": len(sense_rows), "class": by_class}
    cols = [*TERM_COLS[:2], view.col("senses", "Wording groups", "int", "문구 묶음 수"), *TERM_COLS[2:]]
    job.finish("official_homonyms", "Homonyms among official definitions", "공식 정의의 동음이의 용어",
               HOMONYM_METHOD, counts,
               [(o_rows, "Terms with differing meanings", "뜻이 다를 수 있는 용어", cols, rows),
                (o_senses, "Definitions by wording group", "문구 묶음별 정의",
                 [view.col("term", "Term", "text", "용어"), view.col("sense", "Group", "int", "묶음"),
                  view.col("law_uid", "A defining law", "law_id", "정의한 법령"),
                  view.col("n_laws", "Laws", "int", "법령 수"), view.col("sources", "Sources", "text", "출처"),
                  view.col("definition", "Definition", "text", "정의")], sense_rows)])


HOMONYM_METHOD = f"""# Homonyms (D4)

Evidence that the same string need not be the same symbol (ADR 0004). Listed are the terms whose own definitions differ
between law families (source and comparison as in D2). `lstrm`'s own homonym flag is not used: it is N in every row.

Definitions of a term are grouped by the Jaccard similarity of their character bigrams (single linkage, threshold
{SIMILAR}). `among_statutes` is the class over the corpus statutes alone (as in D2); those terms are listed first.
`dissimilar_senses`: two or more groups remain. `similar_wording`: one group.

Caveats: the grouping measures wording, not meaning: two groups can mean the same and one group can hide a difference.
Rows are review candidates, not errors."""
