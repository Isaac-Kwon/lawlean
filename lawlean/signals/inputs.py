# SPDX-License-Identifier: Apache-2.0
"""Readers for the outputs of the stages whose signals N8 checks, and the lookup of the run that holds each one.

A run is given as a directory, a run id under the runs directory, or (when nothing is given) taken from
`out/current/<stage>.txt` beside the runs directory. Files are looked for in the run and in its `tool/` subdirectory.
Every reader returns plain dicts keyed by article or law uid; a missing file is reported by the caller, not guessed."""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterator

csv.field_size_limit(1 << 28)

# input name -> stage (or tool) name whose current run is the default
CURRENT = {
    "complexity": "tool_analysis_survey_complexity",
    "delegation_scope": "tool_analysis_survey_delegation_scope",
    "boilerplate": "tool_analysis_survey_boilerplate",
    "verify": "tool_quality_verify_refs",
    "term_conflicts": "official_term_conflicts",
    "interp_index": "official_interp_index",
    "amendment_content": "official_amendment_content",
    "hist_n1": "official_constitutional",
    "hist_n7": "official_history_stats",
}
SIGNAL_INPUTS = ("complexity", "delegation_scope", "boilerplate", "verify", "term_conflicts")
RE_ARTICLE = re.compile(r"제\s*(\d+)\s*조(?:\s*의\s*(\d+))?")


def article_of(uid: str) -> str:
    return ".".join(str(uid).split(".")[:2])


def law_of(uid: str) -> str:
    return str(uid).split(".")[0]


def resolve(value, name: str, runs: Path | None) -> Path | None:
    """The run directory of an input: `value` (directory or run id), else the current run of CURRENT[name], else None."""
    if value:
        p = Path(value)
        if p.exists():
            return p
        if runs and (Path(runs) / str(value)).exists():
            return Path(runs) / str(value)
        raise SystemExit(f"no such run for --{name.replace('_', '-')}: {value}")
    stage = CURRENT.get(name)
    if not stage or runs is None:
        return None
    ref = Path(runs).parent / "current" / f"{stage}.txt"
    if not ref.is_file():
        return None
    run = Path(runs) / ref.read_text(encoding="utf-8").strip()
    return run if run.is_dir() else None


def find(run: Path | None, *names: str) -> Path | None:
    """The first of `names` that exists in the run or its tool/ subdirectory (a file given instead of a run is itself)."""
    if run is None:
        return None
    if run.is_file():
        return run if run.name in names or not names else None
    for n in names:
        for base in (run, run / "tool"):
            if (base / n).is_file():
                return base / n
    return None


def jsonl(path: Path) -> Iterator[dict]:
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def tsv(path: Path) -> Iterator[dict]:
    with Path(path).open(encoding="utf-8", newline="") as fh:
        yield from csv.DictReader(fh, delimiter="\t")


def num(v, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


# ---- signals: article uid -> value (an article missing from the map has no signal row, which the caller reads as 0 only
# for the counting signals below)

def complexity(path: Path) -> dict[str, float]:
    """PA2: composite drafting-complexity score (mean percentile rank, 0..1) of each live article."""
    out = {}
    for r in tsv(path):
        if str(r.get("deleted", "0")) in ("1", "true", "True"):
            continue
        out[r["article"] or r["uid"]] = num(r.get("score"))
    return out


def delegation_scope(path: Path) -> tuple[dict[str, int], dict[str, int]]:
    """PA7: (blanket delegation clauses per article, delegation clauses per article)."""
    blanket: Counter = Counter()
    total: Counter = Counter()
    for r in tsv(path):
        total[r["article"]] += 1
        if r.get("class") == "blanket":
            blanket[r["article"]] += 1
    return dict(blanket), dict(total)


def boilerplate(deviants: Path | None, yangbeol: Path | None) -> dict[str, int]:
    """PA6: deviating boilerplate units in an article, plus 1 for a 양벌규정 article without the due-care proviso."""
    out: Counter = Counter()
    if deviants:
        for r in tsv(deviants):
            out[article_of(r["uid"])] += 1
    if yangbeol:
        for r in tsv(yangbeol):
            out[r["article"]] += 1
    return dict(out)


BROKEN = ("target_missing", "target_deleted")


def broken_refs(path: Path) -> dict[str, int]:
    """verify_refs: references inside a law that point at a missing or deleted target, per article of the citing unit."""
    out: Counter = Counter()
    for r in jsonl(path):
        if str(r.get("flag", "")).startswith(BROKEN):
            out[article_of(r["src"])] += 1
    return dict(out)


def term_conflicts(rows: Path, definitions: Path) -> dict[str, int]:
    """D2: per statute, the number of distinct conflicted terms (in rows.jsonl) that it defines (in definitions.jsonl)."""
    conflicted = {r["term"] for r in jsonl(rows)}
    seen: dict[str, set] = defaultdict(set)
    for r in jsonl(definitions):
        if r.get("law_uid") and r["term"] in conflicted:
            seen[r["law_uid"]].add(r["term"])
    return {k: len(v) for k, v in seen.items()}


# ---- outcomes

def interp_articles(rows: Path) -> dict[str, int]:
    """E1: interpretations that cite an article (or a unit below it)."""
    return {r["uid"]: int(r["count"]) for r in jsonl(rows) if r.get("level") == "article"}


def interp_laws(path: Path) -> dict[str, int]:
    return {r["uid"]: int(r["count"]) for r in jsonl(path)}


def article_uid(law: str, label: str) -> str:
    """'제5조의2' of law L000002 -> L000002.A5_2 ('' when the label names no article)."""
    m = RE_ARTICLE.search(label or "")
    return f"{law}.A{m[1]}" + (f"_{m[2]}" if m[2] else "") if m else ""


def amendment_content(path: Path) -> tuple[set[str], set[str]]:
    """B6: (laws whose latest amendment is compared article by article, articles that amendment changed in substance)."""
    laws: set[str] = set()
    changed: set[str] = set()
    for r in jsonl(path):
        laws.add(r["uid"])
        uid = article_uid(r["uid"], r.get("article", ""))
        if uid and r.get("class") in ("substantive", "deleted", "added"):
            changed.add(uid)
    return laws, changed


def hist_counts(path: Path) -> tuple[dict[str, int], dict[str, int]]:
    """An outcome table of lane NH (N1 constitutional decisions, N7 amendment history): per article and per law counts.

    Contract read from each row: a law uid in `law_uid`, `law` or (lane NH rows) `uid` when that has no dot; an article uid
    in `article` or `uid` when it has one, or built from the law uid and an article key `N` / `N_M` in `article`; an optional
    integer `count` (default 1 per row). Rows of class `later_note` (N1: a decision dated after the amendment) are not
    citations by an amendment and are left out."""
    art: Counter = Counter()
    law: Counter = Counter()
    for r in jsonl(path):
        if r.get("class") == "later_note":
            continue
        k = int(num(r.get("count"), 1)) or 0
        uid = str(r.get("uid") or "")
        a = str(r.get("article") or "")
        if not (a.startswith("L") and "." in a):
            a = uid if uid.startswith("L") and "." in uid else ""
        lw = str(r.get("law_uid") or r.get("law") or (law_of(a) if a else "") or (uid if "." not in uid else ""))
        if not a and lw.startswith("L") and re.fullmatch(r"\d+(_\d+)?", str(r.get("article") or "")):
            a = f"{lw}.A{r['article']}"
        if a:
            art[article_of(a)] += k
        if lw.startswith("L"):
            law[lw] += k
    return dict(art), dict(law)
