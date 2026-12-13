# SPDX-License-Identifier: Apache-2.0
"""PA5: penalty proportionality on the X1.1 sanction records (PROVISIONAL, not for export).

Every figure that depends on the conversion table (vocab/penalty_conversion.tsv, marked "owner must confirm before publication") is
provisional and goes only into this run's local files: `*.provisional.tsv`, and the `provisional` block of stats.json. The raw statutory
maxima (months of imprisonment, won of fine) are facts of the text and sit in law_metrics.penalty.tsv.

Per sanction record (one per unit): `prison_months` = the largest term amount, `fine_won` = the largest won amount of a 형벌 or 과태료
record, category from the record. Severity (provisional) = prison_months + fine_won / won_per_month of the `main` row.
Violation type: the legal verb of vocab/legal_verbs.tsv (lemmas ending in 하다, stem form) whose last occurrence is the latest in the
record's condition text; a type needs MIN_ARTICLES articles to be compared. Within a type, an article is an outlier when its severity
(the largest of its units) lies outside the log-scale IQR fence (1.5 x); the reference article is the type's median-severity article.
The ratio check: records with both a term and a fine have an implied ratio (fine_won / prison_months); it is outside the table's band
when below band_low or above band_high. `ratio_sensitivity.provisional.tsv` repeats the count for each table row as the centre of a band
a factor 2 wide, which documents the effect of changing the table.
과태료 caps: distribution of the largest won amount of each 과태료 record, split in force / not yet in force.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import common
from .common import IN_FORCE, LATER, Ctx, article_of, law_of

GRAPH_FILES: tuple = ()
RULE_FILES = ("sanctions.jsonl",)
EXTRA_INPUTS = ("vocab/penalty_conversion.tsv", "vocab/legal_verbs.tsv")
TABLE = Path(__file__).resolve().parents[2] / "vocab" / "penalty_conversion.tsv"
VERBS = Path(__file__).resolve().parents[2] / "vocab" / "legal_verbs.tsv"
MIN_ARTICLES = 20
CAP_BINS = (1_000_000, 3_000_000, 5_000_000, 10_000_000, 30_000_000, 50_000_000, 100_000_000)
SKIP_STEMS = {"정", "말", "같", "하", "되", "있", "없"}


def load_table(path: Path = TABLE) -> list[dict]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    head = lines[0].split("\t")
    return [dict(zip(head, ln.split("\t"))) for ln in lines[1:]]


def load_stems(path: Path = VERBS) -> list[str]:
    out = []
    for r in common.read_tsv(path):
        lem = r["lemma"]
        if lem.endswith("하다") and len(lem) > 3:
            out.append(lem[:-2])
    return sorted(set(out), key=lambda s: (-len(s), s))


def violation_type(condition: str, stems: list[str]) -> str:
    best, pos = "", -1
    for s in stems:
        i = condition.rfind(s)
        if i >= 0 and (i, len(s)) > (pos, len(best)):
            best, pos = s, i
    return best


def amounts(rec: dict) -> tuple[float, int]:
    months = max([a["months"] for a in rec.get("amounts", []) if a.get("kind") == "term" and a.get("months")] or [0])
    won = max([a["won"] for a in rec.get("amounts", []) if a.get("kind") == "won" and a.get("won")] or [0])
    return float(months), int(won)


def severity(months: float, won: int, per_month: float) -> float:
    return months + won / per_month


def quartiles(xs: list[float]) -> tuple[float, float]:
    s = sorted(xs)
    n = len(s)
    q = lambda p: s[min(n - 1, int(p * (n - 1) + 0.5))]
    return q(0.25), q(0.75)


def type_fence(sev: dict[str, float]) -> tuple[float, float, str]:
    """(low fence, high fence, reference article) of {article: severity} on the log scale (IQR x 1.5); the reference is the median article."""
    logs = {a: math.log10(max(v, 0.01)) for a, v in sev.items()}
    q1, q3 = quartiles(list(logs.values()))
    iqr = q3 - q1
    med = sorted(logs.values())[len(logs) // 2]
    ref = min(sorted(logs), key=lambda a: (abs(logs[a] - med), a))
    return 10 ** (q1 - 1.5 * iqr), 10 ** (q3 + 1.5 * iqr), ref


def outside_band(ratio: float, lo: float, hi: float) -> bool:
    return ratio < lo or ratio > hi


def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    table = load_table()
    main = next(float(r["won_per_month"]) for r in table if r["role"] == "main")
    lo = float(next(r["won_per_month"] for r in table if r["role"] == "band_low"))
    hi = float(next(r["won_per_month"] for r in table if r["role"] == "band_high"))
    stems = load_stems()
    recs = []
    drop = Counter()
    for d in common.jsonl(ctx.rules / "sanctions.jsonl"):
        drop["lines"] += 1
        if d.get("type") != "sanction":
            drop["not_a_sanction_record"] += 1
            continue
        if not d.get("amounts"):
            drop["no_amounts"] += 1
            continue
        lw = laws.get(d["law"])
        if not lw:
            drop["law_not_in_graph"] += 1
            continue
        m, w = amounts(d)
        if not m and not w:
            drop["zero_amounts"] += 1
            continue
        recs.append({"key": d["unit"], "unit": d["unit"], "article": d["article"], "law": d["law"], "title": lw["title"],
                     "ministry": lw["ministry"], "force": lw["force"], "category": d.get("category") or "", "prison_months": m, "fine_won": w,
                     "type": violation_type(d.get("condition") or "", stems), "condition": (d.get("condition") or "")[:200],
                     "head_sentence": (d.get("head_sentence") or "")[:200]})
    for r in recs:
        r["ratio"] = round(r["fine_won"] / r["prison_months"]) if r["prison_months"] and r["fine_won"] and r["category"] == "형벌" else ""
        r["severity"] = round(severity(r["prison_months"], r["fine_won"], main), 2) if r["category"] == "형벌" else ""
    scatter = [r for r in recs if r["category"] == "형벌"]
    common.write_tsv(life.out("scatter.provisional.tsv"), ["unit", "article", "law", "force", "category", "prison_months", "fine_won", "ratio", "severity", "type"], scatter)

    both = [r for r in scatter if r["ratio"] != ""]
    outside = [r for r in both if outside_band(r["ratio"], lo, hi)]
    sens = []
    for row in table:
        c = float(row["won_per_month"])
        n_in = sum(1 for r in both if c / 2 <= r["ratio"] <= c * 2)
        sens.append({"table_row": row["id"], "won_per_month": int(c), "band": f"{int(c / 2)}..{int(c * 2)}", "records_with_both": len(both),
                     "inside_band": n_in, "outside_band": len(both) - n_in})
    common.write_tsv(life.out("ratio_sensitivity.provisional.tsv"), ["table_row", "won_per_month", "band", "records_with_both", "inside_band", "outside_band"], sens)

    by_art = defaultdict(list)
    for r in scatter:
        if r["type"]:
            by_art[(r["type"], r["article"])].append(r)
    groups = defaultdict(dict)
    for (t, art), rs in by_art.items():
        top = max(rs, key=lambda r: (r["severity"], r["unit"]))
        groups[t][art] = top
    outliers = []
    per_type = []
    for t in sorted(groups):
        arts = groups[t]
        if len(arts) < MIN_ARTICLES:
            continue
        fl, fh, ref = type_fence({a: r["severity"] for a, r in arts.items()})
        per_type.append({"type": t, "articles": len(arts), "median_severity": arts[ref]["severity"], "fence_low": round(fl, 2),
                         "fence_high": round(fh, 2), "ref_article": ref})
        for a, r in sorted(arts.items()):
            if r["severity"] < fl or r["severity"] > fh:
                rr = arts[ref]
                outliers.append({"key": r["unit"], "type": t, "article": a, "law": r["law"], "title": r["title"], "force": r["force"],
                                 "prison_months": r["prison_months"], "fine_won": r["fine_won"], "severity": r["severity"],
                                 "ref_article": ref, "ref_prison_months": rr["prison_months"], "ref_fine_won": rr["fine_won"],
                                 "ref_severity": rr["severity"], "direction": "heavier" if r["severity"] > fh else "lighter",
                                 "condition": r["condition"]})
    common.write_tsv(life.out("types.provisional.tsv"), ["type", "articles", "median_severity", "fence_low", "fence_high", "ref_article"], per_type)
    ocols = ["type", "article", "law", "title", "force", "direction", "prison_months", "fine_won", "severity", "ref_article", "ref_prison_months",
             "ref_fine_won", "ref_severity", "condition"]
    common.write_tsv(life.out("outliers.provisional.tsv"), ocols, outliers)
    common.write_tsv(life.out("ratio_outside.provisional.tsv"), ["unit", "article", "law", "title", "force", "prison_months", "fine_won", "ratio", "head_sentence"],
                     outside)

    caps = [r for r in recs if r["category"] == "과태료" and r["fine_won"]]

    def binof(w: int) -> str:
        for b in CAP_BINS:
            if w <= b:
                return f"<= {b}"
        return f"> {CAP_BINS[-1]}"
    dist = Counter((binof(r["fine_won"]), r["force"]) for r in caps)
    order = [f"<= {b}" for b in CAP_BINS] + [f"> {CAP_BINS[-1]}"]
    common.write_tsv(life.out("fine_caps.tsv"), ["bin", IN_FORCE, LATER],
                     [{"bin": b, IN_FORCE: dist.get((b, IN_FORCE), 0), LATER: dist.get((b, LATER), 0)} for b in order])

    bylaw = defaultdict(lambda: {"n": 0, "max_prison_months": 0.0, "max_fine_won": 0, "max_gwataeryo_won": 0})
    for r in recs:
        e = bylaw[r["law"]]
        e["n"] += 1
        if r["category"] == "과태료":
            e["max_gwataeryo_won"] = max(e["max_gwataeryo_won"], r["fine_won"])
        else:
            e["max_prison_months"] = max(e["max_prison_months"], r["prison_months"])
            e["max_fine_won"] = max(e["max_fine_won"], r["fine_won"])
    lrows = [{"uid": u, "title": laws[u]["title"], "kind": laws[u]["kind"], "ministry": laws[u]["ministry"], "force": laws[u]["force"],
              "sanction_records": e["n"], "max_prison_months": e["max_prison_months"], "max_fine_won": e["max_fine_won"],
              "max_gwataeryo_won": e["max_gwataeryo_won"]} for u, e in sorted(bylaw.items())]
    common.write_tsv(life.out("law_metrics.penalty.tsv"), ["uid", "title", "kind", "ministry", "force", "sanction_records", "max_prison_months",
                                                           "max_fine_won", "max_gwataeryo_won"], lrows)
    samples = []
    for g, pool in (("outlier", outliers), ("ratio_outside", [{**r, "key": r["unit"]} for r in outside])):
        samples += common.merge_judgements(common.sample_rows(pool, "key", ctx.seed), ctx.judged, g)
    common.write_tsv(life.out("samples.provisional.tsv"), ["group", "key", "type", "article", "law", "title", "force", "direction", "prison_months", "fine_won", "ratio",
                                                          "ref_article", "ref_prison_months", "ref_fine_won", "condition", "head_sentence", "verdict", "reason"], samples)
    stats = {"seed": ctx.seed, "pinned_at": ctx.pinned_at, "sanction_records": len(recs), "filter": dict(drop),
             "by_category": dict(Counter(r["category"] for r in recs)),
             "by_force": {f: sum(1 for r in recs if r["force"] == f) for f in (IN_FORCE, LATER)},
             "raw": {"prison_months": common.describe([r["prison_months"] for r in scatter if r["prison_months"]]),
                     "fine_won_form": common.describe([r["fine_won"] for r in scatter if r["fine_won"]]),
                     "gwataeryo_won": common.describe([r["fine_won"] for r in caps]),
                     "gwataeryo_by_force": common.split_stats(caps, "force", lambda r: r["fine_won"])},
             "provisional": {"notice": "depends on vocab/penalty_conversion.tsv; owner must confirm before publication; not for any exported or public file",
                             "table_main_won_per_month": main, "band": [lo, hi], "records_with_term_and_fine": len(both),
                             "ratio_outside_band": len(outside), "types_compared": len(per_type), "outlier_articles": len(outliers),
                             "outliers_by_direction": dict(Counter(o["direction"] for o in outliers)),
                             "ratio": common.describe([r["ratio"] for r in both])},
             "judged": common.judged_counts(samples)}
    common.write_json(life.out("stats.json"), stats)
    life.descriptions = {"lines": "lines of sanctions.jsonl in the extract_rules run",
                         "not_a_sanction_record": "lines whose type is not sanction (sentence-only records)",
                         "no_amounts": "sanction lines with an empty amounts list", "law_not_in_graph": "sanction lines whose law is not in the graph run",
                         "zero_amounts": "sanction lines whose amounts give neither a term nor a won value",
                         "sanction_records": "lines kept = lines - the four filters above; rows of the records behind scatter and caps"}
    life.counts = {"sanction_records": len(recs), **{k: drop[k] for k in ("lines", "not_a_sanction_record", "no_amounts", "law_not_in_graph", "zero_amounts")}, "records_with_term_and_fine": len(both), "ratio_outside_band": len(outside), "outlier_articles": len(outliers)}
    return stats
