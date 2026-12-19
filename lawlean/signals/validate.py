# SPDX-License-Identifier: Apache-2.0
"""N8: do our review signals line up with evidence from outside?

Signals are what earlier stages flag (complexity PA2, blanket delegation PA7, boilerplate deviation PA6, broken references,
term conflicts). Outcomes are facts nobody on this project produced by reading the same text: how many official
interpretations ask about a provision (E1), whether the law was amended lately (eflawList), whether the latest amendment
changed the article in substance (oldAndNew), and, when lane NH's tables exist, constitutional decisions (N1) and amendment
history (N7). For every signal x outcome pair the stage reports a Spearman rank correlation and the lift at the top decile
with seeded bootstrap 95% intervals. This is association, not precision."""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.platform import view

from . import inputs, stats
from .job import IJob, jsonl, records, write_jsonl

STAGE = "official_signal_validation"
YEARS = 5
SAMPLE_PER_CLASS = 30
CONTESTED = 10                    # interpretations that make an article "contested" (E1 default)
MIN_PAIRS = 100

# signal id -> (English, Korean)
SIGNALS = {
    "complexity": ("Drafting complexity score (PA2)", "조문 복잡도 점수(PA2)"),
    "blanket": ("Blanket delegation clauses (PA7)", "포괄위임 조항(PA7)"),
    "boilerplate": ("Boilerplate deviations (PA6)", "관용구 이탈(PA6)"),
    "broken_refs": ("References to missing or deleted targets (verify_refs)", "없거나 삭제된 대상을 가리키는 인용(verify_refs)"),
    "term_conflicts": ("Conflicting term definitions the law gives (D2)", "법령이 정의한 용어 중 정의가 충돌하는 것(D2)"),
}
OUTCOMES = {
    "interp_count": ("Interpretations that cite it (E1)", "인용하는 해석례 수(E1)"),
    "own_amendments": ("Own amendments in the last N years (eflawList)", "최근 N년 일부·전부개정 횟수(eflawList)"),
    "changed_latest": ("Changed in substance by the latest amendment (oldAndNew)", "최근 개정에서 실질이 바뀜(신구조문)"),
    "hist_n1": ("Constitutional decisions cited by amendments (N1)", "개정이 인용한 헌법불합치·위헌 결정(N1)"),
    "hist_n7": ("Amendments of the article (N7)", "조문 개정 횟수(N7)"),
}
CLASSES = {
    "associated": ("the 95% interval of the rank correlation lies above 0", "순위상관의 95% 구간이 0보다 큼"),
    "inverse": ("the 95% interval lies below 0", "95% 구간이 0보다 작음"),
    "no_association": ("the interval holds 0", "구간이 0을 포함"),
    "too_few": (f"fewer than {MIN_PAIRS} usable pairs, or one side is constant", f"유효한 쌍이 {MIN_PAIRS}개 미만이거나 한쪽이 상수"),
}
SAMPLE_CLASSES = {
    "top_hit": "in the top decile of the signal and cited by at least one interpretation",
    "top_miss": "in the top decile of the signal and cited by none",
    "blind_spot": f"outside the top decile of the signal and cited by at least {CONTESTED} interpretations",
}
COLS = [view.col("level", "Level", "text", "단위"), view.col("signal", "Signal", "text", "신호"),
        view.col("outcome", "Outcome", "text", "결과"), view.col("n", "Pairs", "int", "쌍 수"),
        view.col("rho", "Spearman rho", "number", "스피어만 상관"), view.col("rho_lo", "rho low", "number", "하한"),
        view.col("rho_hi", "rho high", "number", "상한"), view.col("rho_within_size", "rho within size strata", "number", "크기층 내 상관"),
        view.col("top_n", "Top group", "int", "상위군 크기"), view.col("base_rate", "Outcome > 0, all", "number", "전체 중 결과>0 비율"),
        view.col("top_rate", "Outcome > 0, top", "number", "상위군 중 결과>0 비율"), view.col("lift", "Lift", "number", "리프트"),
        view.col("lift_lo", "Lift low", "number", "리프트 하한"), view.col("lift_hi", "Lift high", "number", "리프트 상한"),
        view.col("class", "Class", "text", "분류")]


def digits(v) -> str:
    return "".join(c for c in str(v or "") if c.isdigit())[:8]


def shift_years(ymd: str, years: int) -> str:
    return f"{int(ymd[:4]) - years:04d}{ymd[4:]}"


def own_amendments(job: IJob, date: str, years: int) -> tuple[dict[str, int], set[str]]:
    """({law uid: 일부개정 + 전부개정 promulgated in (date - years, date]}, laws that existed before the window opened).
    Laws enacted inside the window are left out of the second set: they could not have been amended earlier, and a count
    over a shorter exposure is not comparable."""
    start = shift_years(date, years)
    own: Counter = Counter()
    first: dict[str, str] = {}
    for doc in job.cached("eflawList", "read eflawList"):
        for r in records(doc, "법령ID"):
            if not r.get("법령ID"):
                continue
            uid = "L" + str(r["법령ID"]).zfill(6)
            prom = digits(r.get("공포일자"))
            if not prom:
                continue
            first[uid] = min(first.get(uid, prom), prom)
            if str(r.get("제개정구분명", "")) in ("일부개정", "전부개정") and start < prom <= date:
                own[uid] += 1
    return dict(own), {u for u, d in first.items() if d <= start}


def articles_of(job: IJob, laws: dict[str, dict]) -> dict[str, str]:
    """Live articles of the laws in scope: uid -> law uid. A deleted article (삭제 stub) is left out."""
    out: dict[str, str] = {}
    for i, u in enumerate(jsonl(job.graph / "units.jsonl"), 1):
        if i % 20000 == 0:
            job.tick("read units", i)
        if u.get("kind") != "article" or u.get("deleted"):
            continue
        law = u["uid"].split(".")[0]
        if law not in laws:
            continue
        text = (u.get("text") or "").strip()
        if text.startswith("삭제") and len(text) <= 40:
            continue
        out[u["uid"]] = law
    return out


def pair(level: str, signal: str, outcome: str, x: list[float], y: list[float], size: list[float] | None, a) -> dict:
    n = len(x)
    row = {"level": level, "signal": signal, "outcome": outcome, "n": n, "rho": stats.spearman(x, y) if n > 1 else None}
    row.update({k: v for k, v in stats.lift(x, y).items() if k != "n"})
    row.update(stats.bootstrap(x, y, a.reps, a.seed) if n >= MIN_PAIRS else
               {"ci_reps": 0, "ci_n": n, "rho_lo": None, "rho_hi": None, "lift_lo": None, "lift_hi": None,
                "lift_mean_lo": None, "lift_mean_hi": None})
    row["rho_within_size"] = stats.within_strata(x, y, stats.terciles(size)) if size and n >= MIN_PAIRS else None
    row["class"] = stats.verdict(row["rho"], row["rho_lo"], row["rho_hi"], n, MIN_PAIRS)
    row["signal_title"], row["outcome_title"] = SIGNALS[signal][0], OUTCOMES[outcome][0].replace("N", str(a.years)) \
        if outcome == "own_amendments" else OUTCOMES[outcome][0]
    return row


def run(job: IJob) -> None:
    a = job.args
    a.reps = int(getattr(a, "reps", None) or stats.REPS)
    a.seed = int(getattr(a, "seed", None) if getattr(a, "seed", None) is not None else stats.SEED)
    a.years = int(getattr(a, "years", None) or YEARS)
    per_class = SAMPLE_PER_CLASS if getattr(a, "sample", None) is None else int(a.sample)
    date = digits(job.date)
    skipped: list[dict] = []

    def skip(name: str, why: str) -> None:
        skipped.append({"input": name, "why": why})
        print(f"skipped {name}: {why}", flush=True)

    runs = getattr(a, "runs", None)
    runs_of = {n: inputs.resolve(getattr(a, n, None), n, runs) for n in (*inputs.CURRENT, "hist_n1", "hist_n7")
               if n in inputs.CURRENT or getattr(a, n, None)}
    job.snapshot(("eflawList",), required=())
    laws_all = job.laws()
    only = job.selected(laws_all)
    scope = getattr(a, "scope", None) or "in_force"
    laws = {u: d for u, d in laws_all.items()
            if (only is None or u in only) and (scope == "all" or not digits(d.get("effective")) or digits(d.get("effective")) <= date)}
    arts = articles_of(job, laws)
    n_art = Counter(arts.values())
    job.step("scope", "Laws and live articles in scope", "대상 법령과 현행 조문",
             {"laws_in_graph": len(laws_all), "laws_in_scope": len(laws), "articles": len(arts), "scope": scope,
              "laws_not_yet_in_force_left_out": 0 if scope == "all" else sum(1 for u, d in laws_all.items() if u not in laws and (only is None or u in only))})

    # ---- signals
    art_sig: dict[str, dict[str, float]] = {}
    law_sig: dict[str, dict[str, float]] = {}
    present = {}

    def need(name: str, *files: str) -> Path | None:
        run_dir = runs_of.get(name)
        if run_dir is None:
            skip(name, "no run given and no current run found")
            return None
        found = [inputs.find(run_dir, f) for f in files]
        if not found[0]:
            skip(name, f"{files[0]} not found in {run_dir.name}")
            return None
        return run_dir

    run_dir = need("complexity", "article_metrics.complexity.tsv")
    if run_dir:
        sc = inputs.complexity(inputs.find(run_dir, "article_metrics.complexity.tsv"))
        art_sig["complexity"] = {u: sc[u] for u in arts if u in sc}
        by_law: dict[str, list[float]] = defaultdict(list)
        for u, v in art_sig["complexity"].items():
            by_law[arts[u]].append(v)
        law_sig["complexity"] = {k: sum(v) / len(v) for k, v in by_law.items()}
        present["complexity"] = run_dir.name
    run_dir = need("delegation_scope", "delegations.scope.tsv")
    if run_dir:
        blanket, total = inputs.delegation_scope(inputs.find(run_dir, "delegations.scope.tsv"))
        art_sig["blanket"] = {u: float(blanket.get(u, 0)) for u in arts}
        t_law: Counter = Counter()
        b_law: Counter = Counter()
        for u, k in total.items():
            if u.split(".")[0] in laws:
                t_law[u.split(".")[0]] += k
                b_law[u.split(".")[0]] += blanket.get(u, 0)
        law_sig["blanket"] = {k: b_law[k] / t_law[k] for k in t_law if t_law[k]}
        present["delegation_scope"] = run_dir.name
    run_dir = need("boilerplate", "deviants.tsv")
    if run_dir:
        dev = inputs.boilerplate(inputs.find(run_dir, "deviants.tsv"), inputs.find(run_dir, "yangbeol_deviants.tsv"))
        art_sig["boilerplate"] = {u: float(dev.get(u, 0)) for u in arts}
        s_law: Counter = Counter()
        for u, k in dev.items():
            s_law[u.split(".")[0]] += k
        law_sig["boilerplate"] = {k: s_law.get(k, 0) / n_art[k] for k in n_art}
        present["boilerplate"] = run_dir.name
    run_dir = need("verify", "same_flagged.jsonl")
    if run_dir:
        br = inputs.broken_refs(inputs.find(run_dir, "same_flagged.jsonl"))
        art_sig["broken_refs"] = {u: float(br.get(u, 0)) for u in arts}
        s_law = Counter()
        for u, k in br.items():
            s_law[u.split(".")[0]] += k
        law_sig["broken_refs"] = {k: s_law.get(k, 0) / n_art[k] for k in n_art}
        present["verify"] = run_dir.name
    run_dir = need("term_conflicts", "rows.jsonl", "definitions.jsonl")
    if run_dir and inputs.find(run_dir, "definitions.jsonl"):
        tc = inputs.term_conflicts(inputs.find(run_dir, "rows.jsonl"), inputs.find(run_dir, "definitions.jsonl"))
        law_sig["term_conflicts"] = {k: float(tc.get(k, 0)) for k in laws}
        present["term_conflicts"] = run_dir.name
    elif run_dir:
        skip("term_conflicts", f"definitions.jsonl not found in {run_dir.name}")
    job.step("signals", "Read the signals of the earlier stages", "앞선 단계의 신호 읽기",
             {"signals": len(set(art_sig) | set(law_sig)), "skipped": len(skipped), **{f"run.{k}": v for k, v in present.items()}})

    # ---- outcomes
    art_out: dict[str, dict[str, float | None]] = {}
    law_out: dict[str, dict[str, float | None]] = {}
    run_dir = runs_of.get("interp_index")
    if run_dir and inputs.find(run_dir, "rows.jsonl") and inputs.find(run_dir, "laws.jsonl"):
        ia = inputs.interp_articles(inputs.find(run_dir, "rows.jsonl"))
        il = inputs.interp_laws(inputs.find(run_dir, "laws.jsonl"))
        art_out["interp_count"] = {u: float(ia.get(u, 0)) for u in arts}
        law_out["interp_count"] = {u: float(il.get(u, 0)) for u in laws}
        present["interp_index"] = run_dir.name
    else:
        skip("interp_index", "no interpretation-index run (E1) given or current")
    if job.snapshot_paths:
        own, exposed = own_amendments(job, date, a.years)
        law_out["own_amendments"] = {u: float(own.get(u, 0)) for u in laws if u in exposed}
        present["eflawList_files"] = str(len(job.snapshot_paths))
    else:
        skip("eflawList", "no cached eflawList answers (amendment outcome)")
    run_dir = runs_of.get("amendment_content")
    f = inputs.find(run_dir, "rows.jsonl") if run_dir else None
    if f:
        compared, changed = inputs.amendment_content(f)
        art_out["changed_latest"] = {u: float(u in changed) for u in arts if arts[u] in compared}
        present["amendment_content"] = run_dir.name
    else:
        skip("amendment_content", "no old/new article run (B6) given or current")
    for name, key in (("hist_n1", "hist_n1"), ("hist_n7", "hist_n7")):
        run_dir = runs_of.get(name)
        f = inputs.find(run_dir, "rows.jsonl") if run_dir else None
        if not f:
            skip(name, "no table of lane NH given (the stage may not have run yet)")
            continue
        art_c, law_c = inputs.hist_counts(f)
        if art_c:
            art_out[key] = {u: float(art_c.get(u, 0)) for u in arts}
        law_out[key] = {u: float(law_c.get(u, 0)) for u in laws}
        present[name] = run_dir.name
    job.step("outcomes", "Read the outside evidence", "외부 증거 읽기",
             {"outcomes": len(set(art_out) | set(law_out)), "skipped": len(skipped)})

    # ---- pairs
    rows: list[dict] = []
    for level, sigs, outs, size in (("article", art_sig, art_out, None),
                                    ("law", law_sig, law_out, {u: float(n_art[u]) for u in laws})):
        for s, sv in sigs.items():
            for o, ov in outs.items():
                keys = [k for k in sv if ov.get(k) is not None]
                x, y = [sv[k] for k in keys], [ov[k] for k in keys]
                if len(keys) < 2:
                    continue
                job.tick("signal x outcome", len(rows), len(sigs) * len(outs) * 2, f"{level} {s} {o}")
                rows.append(pair(level, s, o, x, y, [size[k] for k in keys] if size else None, a))
    rows.sort(key=lambda r: (r["level"], r["signal"], r["outcome"]))
    o_rows = job.table("rows.jsonl", rows)
    job.step("pairs", "Rank correlation and lift per signal and outcome", "신호·결과별 순위상관과 리프트",
             {"pairs": len(rows), **dict(Counter(r["class"] for r in rows))}, [o_rows])

    # ---- sample of provisions for hand judgement (article level, the interpretation outcome)
    sample: list[dict] = []
    if per_class and "interp_count" in art_out:
        rnd = random.Random(a.seed)
        for s, sv in art_sig.items():
            keys = sorted(sv)
            member, _ = stats.top_group([sv[k] for k in keys])
            pools: dict[str, list[dict]] = {c: [] for c in SAMPLE_CLASSES}
            for k, m in zip(keys, member):
                c = art_out["interp_count"].get(k)
                if c is None:
                    continue
                cls = ("top_hit" if c > 0 else "top_miss") if m else ("blind_spot" if c >= CONTESTED else "")
                if cls:
                    pools[cls].append({"signal": s, "class": cls, "uid": k, "law_uid": arts[k],
                                       "law_title": laws[arts[k]].get("title", ""), "signal_value": sv[k], "interpretations": c})
            for cls, pool in pools.items():
                sample += sorted(rnd.sample(pool, min(per_class, len(pool))), key=lambda r: r["uid"])
    o_sample = job.table("sample.jsonl", sample) if sample else None
    counts = {"pairs": len(rows), "laws": len(laws), "articles": len(arts), "skipped_inputs": len(skipped),
              "class": dict(Counter(r["class"] for r in rows)), "sample_rows": len(sample),
              "sample_classes": dict(Counter(r["class"] for r in sample)), "bootstrap_reps": a.reps, "seed": a.seed,
              "numpy": stats._np is not None}
    top = [r for r in rows if r["level"] == "article" and r["rho"] is not None][:20]
    job.finish(STAGE, "Do our review signals line up with outside evidence?", "검토 신호가 외부 증거와 맞는가", METHOD.format(
        years=a.years, reps=a.reps, seed=a.seed, scope=scope, date=job.date, minimum=MIN_PAIRS, contested=CONTESTED,
        skipped="\n".join(f"- `{s['input']}`: {s['why']}" for s in skipped) or "- none"), counts,
               [(o_rows, "Signal x outcome", "신호 x 결과", COLS, rows)],
               meta={"inputs": present, "skipped": skipped, "scope": scope, "years": a.years},
               chart=("Rank correlation, article level", "순위상관(조문 단위)",
                      [(f"{r['signal']} -> {r['outcome']}", round(r["rho"], 4)) for r in top]) if top else None)


METHOD = """# Do our review signals line up with outside evidence? (N8)

**This table is association, not precision.** A signal that correlates with an outcome is flagged where outside evidence is
dense; that is not the share of its flags that are right, and a flag with no outside evidence is not wrong. The outcomes
partly depend on what a provision is about (size, subject, how often it is applied), so a correlation can come from that
and not from the property the signal measures. Rows are review candidates, not errors.

Reference date {date}; scope: {scope} laws of the pinned corpus (laws whose text is not yet in force are left out unless
`--scope all`).

## Signals (what our stages flag)
- **complexity** PA2 composite score of an article (mean percentile rank of five metrics), live articles; per law the mean.
- **blanket** PA7 blanket delegation clauses in an article (per law: share of its delegation clauses that are blanket).
- **boilerplate** PA6 units that deviate from the majority form of a boilerplate cluster, plus 1 for a 양벌규정 article without
  the due-care proviso (per law: per live article).
- **broken_refs** verify_refs flags `target_missing:*` and `target_deleted` on a reference inside a law, counted on the citing
  article (per law: per live article). Anaphor flags are not counted.
- **term_conflicts** (law level only) distinct conflicted terms (D2) that the law defines.

## Outcomes (outside evidence)
- **interp_count** official interpretations (법제처 and ministries) that cite the article or a unit below it (E1); law level:
  citing the law.
- **own_amendments** 일부개정 and 전부개정 versions promulgated in the last {years} years before the reference date
  (eflawList). Law level only, and only for laws that already existed when the window opened. 타법개정 is not counted: the
  law's own text did not change by its own amendment.
- **changed_latest** the article is in the old/new table of the law's latest amendment and is classed substantive, deleted or
  added (B6). Only laws with such a table are in the pair; an article not in the table counts as not changed.
- **hist_n1**, **hist_n7** tables of lane NH (constitutional decisions cited by amendments; amendment history) when they are
  given. Each row is read for an article or law uid and an optional `count` (default 1).

## Statistics
- Spearman rank correlation `rho` (ties share average ranks). Pairs with a missing value on either side are dropped.
- Lift at the top decile: the top group is the rows at or above the 90th percentile of the signal; when most signal values are
  0 the group is the rows with signal > 0 (`top_rule` = positive). `lift` = share of rows with outcome > 0 in the top group /
  that share overall; `lift_mean` compares means.
- 95% intervals are percentile intervals of {reps} bootstrap resamples of the pairs, seeded ({seed}); the same inputs and
  seed give the same intervals. Without numpy, or when a pair has more rows than the cap, the resampling uses at most 20,000
  seeded rows (`ci_n`).
- `rho_within_size` (law level): mean of the rank correlations inside three strata of the law's article count, weighted by
  stratum size. A large `rho` that disappears here is mostly size.
- Class: `associated` (interval above 0), `inverse` (below 0), `no_association` (holds 0), `too_few` (fewer than {minimum}
  pairs or a constant side).

`sample.jsonl`: up to 30 articles per signal and class for hand judgement against the interpretation outcome: `top_hit`,
`top_miss` (top decile of the signal, with or without an interpretation) and `blind_spot` (outside the top decile but cited
by at least {contested} interpretations).

## Inputs left out
{skipped}
"""
