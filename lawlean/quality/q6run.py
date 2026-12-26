# SPDX-License-Identifier: Apache-2.0
"""Q6.1 driver: the coverage gate (coverage.py) over the answers of a sym run, one row per answer and per article.

Reads  <sym run>/answers.jsonl (one JSON line per try; rows with "part" were accepted, rows with "recovered" were
       mapped from a batch result) and the stage 01 output (laws.jsonl, parsed/ articles).
Writes (the caller chooses where):
  answers.jsonl   one row per gated answer: status of every check
  articles.jsonl  one row per article: its best answer, the checks, the detail of failed checks, the lineage
  b41_rerun.tsv   article / tier / reasons, the format of the B4.1 rerun list (tier 1: no usable answer;
                  2: an omission check failed; 3: only the anchors check failed)
  summary.json, report.md
A failed article is a review candidate; nothing is dropped.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Callable

from . import coverage
from .coverage import CHECKS, M52_CHECKS
from lawlean.corpus.parents import load_laws

_RANK = {"pass": 0, "deferred": 1, "fail": 2}
_KEY_LAW = re.compile(rb'"law": "([^"]+)"')
STRUCTURAL = ("valid", "slots", "formula")
_STORE: list = [None]
_ANSWERS: list = [None]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


# ---- reading the answers ------------------------------------------------------------------------------------

def index_answers(path: Path, parent_of: dict, laws: set | None, rows: str = "mapped"):
    """One pass over answers.jsonl without parsing it: group -> [(offset, length)] of the rows to gate, and of the
    accepted rows (they declare the delegated symbols the group already has)."""
    gate, accepted = defaultdict(list), defaultdict(list)
    with path.open("rb") as fh:
        pos = 0
        for ln in fh:
            n = len(ln)
            m = _KEY_LAW.search(ln, 0, 300)
            law = m.group(1).decode() if m else json.loads(ln)["law"]
            if not laws or law in laws:
                g = parent_of.get(law) or law
                if b'"part": {' in ln:
                    accepted[g].append((pos, n))
                    if rows == "all":
                        gate[g].append((pos, n))
                elif rows == "all" and b'"answer": {' in ln:
                    gate[g].append((pos, n))
                elif b'"recovered": "' in ln:
                    gate[g].append((pos, n))
            pos += n
    return gate, accepted


def mapping_suspects(path: Path | None) -> set[str]:
    """custom ids whose article came from the batch index alone and disagrees with the answer."""
    out = set()
    if path and path.is_file():
        import csv
        with path.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                if r["mismatch"] and r["how"] == "index":
                    out.add(r["custom_id"])
    return out


def lexicon_of(accepted_rows: list[dict]) -> dict:
    names, srcs = set(), set()
    for r in accepted_rows:
        for v in (r.get("part") or {}).get("vocab") or []:
            if v.get("kind") == "delegated":
                names.add(v["name"])
                srcs.add(".".join(str(v.get("src") or r["key"]).split(".")[:2]))
    return {"delegated": names, "delegated_src": srcs}


# ---- gating -------------------------------------------------------------------------------------------------

def _init(out: str, answers: str) -> None:
    from lawlean.llm.store import Store
    _STORE[0] = Store(Path(out))
    _ANSWERS[0] = open(answers, "rb")


def _read(spans):
    fh = _ANSWERS[0]
    for pos, n in spans:
        fh.seek(pos)
        yield json.loads(fh.read(n))


def _text_hash(article: dict) -> str:
    h = hashlib.sha256()

    def walk(node):
        h.update((node.get("text") or "").encode("utf-8") + b"\n")
        for c in node.get("children") or []:
            walk(c)
    walk(article)
    return h.hexdigest()


def group_job(job):
    """One law group: gate every answer of it, keep the best answer per article."""
    group, spans, accepted_spans = job
    store = _STORE[0]
    lex = lexicon_of(list(_read(accepted_spans)))
    arts: dict[str, dict] = {}
    rows, best = [], {}
    for r in _read(spans):
        key, law, answer = r["key"], r["law"], r.get("answer")
        if law not in arts:
            try:
                arts[law] = dict(store.articles(law))
            except (FileNotFoundError, KeyError):
                arts[law] = {}
        art = arts[law].get(key)
        row = {"key": key, "law": law, "bcid": r.get("bcid"), "recovered": r.get("recovered"),
               "try": r.get("try"), "ok": r.get("ok"), "out_tok": r.get("out_tok"), "model": r.get("model")}
        if art is None or not isinstance(answer, dict):
            rows.append(dict(row, gate="fail", gate_m52="fail", checks={},
                             problem="no article" if art is None else "no answer"))
            continue
        try:
            g = coverage.triage(store.base(law), art, answer, lex)
        except Exception as e:  # noqa: BLE001 - one odd answer never stops the run
            rows.append(dict(row, gate="fail", gate_m52="fail", checks={}, problem=f"{type(e).__name__}: {str(e)[:120]}"))
            continue
        row.update(gate=g["gate"], gate_m52=g["gate_m52"], axes_missing=g["axes_missing"],
                   checks={n: c["status"] for n, c in g["checks"].items()},
                   detail={n: c["detail"][:3] for n, c in g["checks"].items() if c["status"] == "fail"})
        rows.append(row)
        rank = (_RANK[g["gate"]], sum(c["status"] == "fail" for c in g["checks"].values()),
                -int(str(r.get("bcid") or "0:").split(":")[0] or 0))
        if key not in best or rank < best[key][0]:
            best[key] = (rank, row, art)
    counts = Counter(x["key"] for x in rows)
    articles = []
    for key, (_, row, art) in best.items():
        f = coverage.features(store.base(row["law"]), art)
        articles.append(dict(row, group=group, features=f, category=coverage.rule_category(f, art),
                             n_answers=counts[key], text_sha256=_text_hash(art)))
    return group, rows, articles


# ---- outputs ------------------------------------------------------------------------------------------------

def rerun_reasons(a: dict) -> list[str]:
    """Why an article is on the rerun list (empty: it is not). Reasons are `cov_<check>`; `cov_no_answer` when no
    answer could be gated."""
    if a.get("problem"):
        return ["cov_no_answer"]
    return [f"cov_{c}" for c in CHECKS if (a["checks"] or {}).get(c) == "fail"]


def tier(reasons: list[str]) -> int:
    """1: no usable answer (invalid, slots or formula); 2: an omission check failed; 3: only anchors failed."""
    s = set(reasons)
    if s & {"cov_no_answer", "cov_valid", "cov_slots", "cov_formula"}:
        return 1
    return 3 if s == {"cov_anchors"} else 2


def rerun_lines(articles: list[dict]) -> list[str]:
    rows = []
    for a in articles:
        why = rerun_reasons(a)
        if why:
            rows.append((tier(why), a["key"], why))
    rows.sort()
    return ["article\ttier\treasons"] + [f"{k}\t{t}\t{','.join(w)}" for t, k, w in rows]


def summarize(rows: list[dict], articles: list[dict], kinds: dict[str, str]) -> dict:
    def table(items):
        out: dict = {}
        for r in items:
            for bucket in (kinds.get(r["law"], "?"), "ALL"):
                t = out.setdefault(bucket, {"n": 0, "gate": Counter(), "gate_m52": Counter(),
                                            "checks": {c: Counter() for c in CHECKS}})
                t["n"] += 1
                t["gate"][r["gate"]] += 1
                t["gate_m52"][r["gate_m52"]] += 1
                for c in CHECKS:
                    t["checks"][c][r["checks"].get(c, "unchecked")] += 1
        return out
    return {"per_answer": table(rows), "per_article": table(articles)}


def _gate_line(t: dict, key: str) -> str:
    return ", ".join(f"{g} {t[key][g]:,} ({100 * t[key][g] / t['n']:.1f}%)" for g in ("pass", "deferred", "fail"))


def report(summary: dict, extra: dict) -> str:
    out = ["# Source to IR coverage gate (review candidates, not errors)", "",
           f"- answers {extra['answers']:,}; articles {extra['articles']:,}; mapping-suspect answers "
           f"{extra['mapping_suspect']:,}; rerun list {extra['rerun']:,} articles (tier 1: {extra['rerun_tier'].get(1, 0):,}, "
           f"tier 2: {extra['rerun_tier'].get(2, 0):,}, tier 3: {extra['rerun_tier'].get(3, 0):,})",
           f"- gate `gate_m52` = the nine checks of lawlean-ml M5.2; `gate` = those and `anchors`. "
           f"Code {coverage.VERSION}, rows gated: {extra['rows']}.", ""]
    for unit, tab in summary.items():
        for kind, t in sorted(tab.items(), key=lambda kv: (kv[0] == "ALL", kv[0])):
            out += [f"## {unit.replace('_', ' ')} - {kind} (n = {t['n']:,})", "",
                    f"Gate without anchors (M5.2): {_gate_line(t, 'gate_m52')}", "",
                    f"Gate with anchors: {_gate_line(t, 'gate')}", "",
                    "| check | ok | fail | deferred | n/a | fail % of applicable |", "|---|---:|---:|---:|---:|---:|"]
            for c in CHECKS:
                k = t["checks"][c]
                app = k["ok"] + k["fail"] + k["deferred"]
                out.append(f"| {c} | {k['ok']:,} | {k['fail']:,} | {k['deferred']:,} | {k['n/a']:,} | "
                           f"{100 * k['fail'] / app:.1f} |" if app else f"| {c} | 0 | 0 | 0 | {k['n/a']:,} | - |")
            out.append("")
    return "\n".join(out) + "\n"


def lineage(a: dict, ctx: dict, mst: dict) -> dict:
    """Per-item lineage (PROTOCOL: every item carries its lineage). A step the inputs do not record is null."""
    return {
        "source": {"unit": a["key"], "law": a["law"], "mst": mst.get(a["law"]), "text_sha256": a.get("text_sha256"),
                   "corpus_pins": ctx["pins"]},
        "rules": {"gate": coverage.VERSION, "checks": list(CHECKS), "code_commit": ctx["code_commit"]},
        "model": a.get("model") or None,
        "prompt_sha256": ctx["prompt_sha256"],
        "sym_run": ctx["sym_run"],
        "answer": {"bcid": a.get("bcid"), "try": a.get("try"), "out_tok": a.get("out_tok")},
        "repairs": {"mapped": a.get("recovered"), "accepted_by_validator": a.get("ok")},
        "checks": a.get("checks"),
        "code_generation": None,
        "api_confirmation": None,
    }


# ---- the run ------------------------------------------------------------------------------------------------

def run(a: dict, out_dir: Callable[[str], Path], ctx: dict, progress: Callable[[dict], None] | None = None) -> dict:
    """a: {out, run, rows, laws, workers, mismatches}. out_dir(name) -> where to write that output file.
    progress({phase, done, total, answers, ...}) may raise KeyboardInterrupt to stop."""
    t0 = time.time()
    corpus, sym = Path(a["out"]), Path(a["run"])
    laws_rows = load_laws(corpus / "laws.jsonl")
    kinds = {r["uid"]: r.get("kind") or "?" for r in laws_rows}
    parent = {r["uid"]: r.get("parent_uid") for r in laws_rows}
    mst = {r["uid"]: r.get("mst") for r in laws_rows}
    note = progress or (lambda s: None)
    note({"phase": "indexing answers", "done": 0, "total": 0})
    gate, accepted = index_answers(sym / "answers.jsonl", parent, set(a["laws"]) if a.get("laws") else None,
                                   a.get("rows", "mapped"))
    n_rows = sum(len(v) for v in gate.values())
    suspects = mapping_suspects(a.get("mismatches"))
    jobs = sorted(((g, gate[g], accepted.get(g, [])) for g in gate), key=lambda j: -len(j[1]))
    rows, articles = [], []
    stat = {"phase": "gating", "done": 0, "total": len(jobs), "answers": 0, "articles": 0, "rows_total": n_rows,
            "gate": Counter(), "groups": []}
    note(stat)
    ctx = dict(ctx, mst=mst)
    with ProcessPoolExecutor(a.get("workers") or None, initializer=_init,
                             initargs=(str(corpus), str(sym / "answers.jsonl"))) as pool:
        try:
            for group, grows, garts in pool.map(group_job, jobs, chunksize=1):
                rows += grows
                articles += garts
                stat["done"] += 1
                stat["answers"] = len(rows)
                stat["articles"] = len(articles)
                stat["gate"].update(r["gate"] for r in garts)
                stat["last"] = group
                note(stat)
        except KeyboardInterrupt:
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    suspect_cids = suspects
    n_suspect = 0
    for r in rows:
        r["mapping_suspect"] = r["recovered"] == "index" and str(r["bcid"]).split(":", 1)[-1] in suspect_cids
        n_suspect += r["mapping_suspect"]
    by_bcid = {r["bcid"]: r for r in rows if r.get("bcid")}
    rows.sort(key=lambda r: (r["key"], r["bcid"] or ""))
    articles.sort(key=lambda r: r["key"])
    for r in articles:
        r["law_kind"] = kinds.get(r["law"], "?")
        r["mapping_suspect"] = bool(by_bcid.get(r["bcid"], {}).get("mapping_suspect"))
        r["rerun"] = rerun_reasons(r)
        r["lineage"] = lineage(r, ctx, mst)
    note(dict(stat, phase="writing"))
    _write_jsonl(out_dir("answers.jsonl"), rows)
    _write_jsonl(out_dir("articles.jsonl"), articles)
    lines = rerun_lines(articles)
    out_dir("b41_rerun.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    summary = summarize(rows, articles, kinds)
    if a.get("compare"):
        write = out_dir("m52_comparison.md")
        write.write_text("\n".join(compare_m52(rows, Path(a["compare"]))) + "\n", encoding="utf-8", newline="\n")
    tiers = Counter(int(x.split("\t")[1]) for x in lines[1:])
    extra = {"answers": len(rows), "articles": len(articles), "mapping_suspect": n_suspect, "rows": a.get("rows", "mapped"),
             "rerun": len(lines) - 1, "rerun_tier": dict(tiers), "seconds": round(time.time() - t0)}
    out_dir("summary.json").write_text(json.dumps({**extra, **summary}, ensure_ascii=False, indent=1, default=dict),
                                       encoding="utf-8", newline="\n")
    out_dir("report.md").write_text(report(summary, extra), encoding="utf-8", newline="\n")
    note(dict(stat, phase="done"))
    allart = summary["per_article"].get("ALL", {"n": 0, "gate": Counter()})
    return {"counts": {k: v for k, v in extra.items() if isinstance(v, int)}, "extra": extra, "summary": summary,
            "manifest_counts": {"unit": "article", "total": allart["n"], "ok": allart["gate"]["pass"],
                                "failed": allart["gate"]["fail"], "skipped": allart["gate"]["deferred"]}}


def compare_m52(rows: list[dict], ml_answers: Path) -> list[str]:
    """Per check: how many answers have another status in a lawlean-ml gate run (answers.jsonl) than here.
    `anchors` is new and not compared. Differences come from the validator (`valid`): the lawlean code that the
    older run imported."""
    old = {}
    with ml_answers.open(encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            old[(r["key"], r["bcid"])] = r.get("checks") or {}
    diff, n, missing = Counter(), 0, 0
    for r in rows:
        o = old.get((r["key"], r["bcid"]))
        if o is None:
            missing += 1
            continue
        n += 1
        for c in M52_CHECKS:
            if (r["checks"] or {}).get(c) != o.get(c):
                diff[(c, o.get(c), (r["checks"] or {}).get(c))] += 1
    lines = [f"# Comparison with {ml_answers.parent.name}", "",
             f"{n:,} answers in both; {missing:,} answers without a counterpart. Differences (check, before, now):", ""]
    lines += [f"- {c}: {a} -> {b}: {k:,}" for (c, a, b), k in sorted(diff.items(), key=lambda kv: -kv[1])]
    return lines + ([] if diff else ["- none"])


def _write_jsonl(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def say(*x) -> None:
    print(*x, file=sys.stderr, flush=True)
