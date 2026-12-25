# SPDX-License-Identifier: Apache-2.0
"""Coverage of the evidence features per original label, their association with the `수 없다` labels, and the seeded
sample of sanction links to read. Labels are single-model silver: these are shares of agreement, not accuracy."""
from __future__ import annotations

import random
from collections import Counter, defaultdict

from lawlean.codes.judge.seeded import wilson

from . import evidence

HS2_LABELS = ("prohibition", "no_power", "no_right", "mixed", "other")
MEASURES = (
    ("sanction", "cited by a penalty or 과태료 provision (any level)"),
    ("sanction_direct", "… the citation is of the form \"…을 위반\""),
    ("sanction_one_sentence", "… the cited provision is one sentence"),
    ("banned_act", "… with banned-act or bare-violation wording"),
    ("failed_duty", "… with failed-duty wording"),
    ("void_sentence", "무효/효력 stated in the same sentence"),
    ("void_cited", "named by a voidness sentence elsewhere in the law"),
    ("english_negative", "English shall/must/may not, cannot, is not …"),
)


def measures(row: dict) -> dict[str, bool]:
    f = row["flags"]
    words = set(f["sanction_wording"])
    en = (row.get("english") or {}).get("counts") or {}
    return {"sanction": f["sanction"], "sanction_direct": f["sanction_direct"],
            "sanction_one_sentence": f["sanction_one_sentence"],
            "banned_act": bool(words & {"banned_act", "bare_violation"}), "failed_duty": "failed_duty" in words,
            "void_sentence": f["void_sentence"], "void_cited": f["void_cited"],
            "english_negative": any(en.get(k) for k in ("shall_not", "must_not", "may_not", "cannot", "is_not"))}


def independent(records) -> list[dict]:
    """First labellings only: no copied label, one record per (source, span)."""
    out = {}
    for r in sorted(records, key=lambda r: r["id"]):
        source = r["lineage"]["source"]
        if source.endswith("-second") or r["lineage"].get("copied_from") is not None:
            continue
        out.setdefault((source, r["uid"], r["start"], r["end"], r["text_sha256"]), r)
    return list(out.values())


def share(k: int, n: int) -> dict:
    return {"k": k, "n": n, "share": round(k / n, 4) if n else None, "interval": wilson(k, n)}


def table(records, rows_by_key: dict, group) -> dict:
    """group(record) -> a class name or None; per class, each measure as a share with a Wilson interval."""
    by: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        name = group(r)
        if name is not None:
            by[name].append(measures(rows_by_key[(r["uid"], r["start"], r["end"], r["text_sha256"])]))
    return {name: {"n": len(ms), **{m: share(sum(x[m] for x in ms), len(ms)) for m, _ in MEASURES}}
            for name, ms in sorted(by.items())}


def build(records, rows: list[dict]) -> dict:
    by_key = {(r["uid"], r["start"], r["end"], r["text_sha256"]): r for r in rows}
    own = independent(records)
    links = [x for r in rows for x in r["sanction"]]
    return {
        "spans": len(rows), "spans_without_text": sum(not r["text_found"] for r in rows),
        "span_coverage": {m: sum(measures(r)[m] for r in rows) for m, _ in MEASURES},
        "span_links": {k: dict(sorted(Counter(str(x[k]) for x in links).items()))
                       for k in ("category", "level", "relation", "basis", "wording", "qualifier_fit")},
        "cannot_labels": table(own, by_key, lambda r: r["labels"]["label"] if r["codebook"] == "hs2-cannot" else None),
        "by_codebook": table(own, by_key, lambda r: r["codebook"]),
        "by_sense": table(own, by_key, lambda r: f"{r['codebook']}:{r['facets']['sense']}"),
        "independent_records": len(own),
    }


def _pct(x: dict) -> str:
    if not x["n"]:
        return "-"
    lo, hi = x["interval"]
    return f"{100 * x['share']:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}] ({x['k']})"


def _markdown(title: str, table_: dict, order, english: bool) -> list[str]:
    names = [n for n in order if n in table_] + sorted(n for n in table_ if n not in order)
    out = [f"## {title}", "", "| feature | " + " | ".join(f"{n} (n={table_[n]['n']:,})" for n in names) + " |",
           "|---|" + "---:|" * len(names)]
    for key, label in MEASURES:
        if key == "english_negative" and not english:
            continue
        out.append(f"| {label} | " + " | ".join(_pct(table_[n][key]) for n in names) + " |")
    return [*out, ""]


def summary_md(s: dict) -> str:
    out = ["# Evidence features", "",
           "Features keyed to the spans of the annotation store. They change no label, tier or reading.",
           "Labels are single-model silver: the shares describe agreement between a feature and a labeller, not accuracy.",
           "Copied labels are left out. Intervals are 95% Wilson and treat spans as independent; spans cluster by article,",
           "so the true intervals are wider.", "",
           f"Sanction records: run {s['inputs']['sanctions_run']} (made before a later fix to money amounts; amounts are "
           "not used here).",
           f"Spans: {s['spans']:,}; unit text not found: {s['spans_without_text']:,}. English text: {s['english']['state']}.", ""]
    english = s["english"]["state"] == "read"
    out += _markdown("`수 없다` spans by first label", s["cannot_labels"], HS2_LABELS, english)
    out += _markdown("All first labellings by codebook", s["by_codebook"], (), english)
    out += ["## Links on spans", ""]
    out += [f"- {k}: " + ", ".join(f"{a} {b:,}" for a, b in v.items()) for k, v in s["span_links"].items()]
    return "\n".join(out) + "\n"


def link_sample(records: list[dict], units, seed: int, n: int) -> list[str]:
    """A seeded sample of distinct (sanction unit, cited provision) links with both texts, to read against each other."""
    pool = {}
    for rec in records:
        if rec.get("type") != "sanction" or rec.get("category") not in evidence.PENAL:
            continue
        for c in evidence.citations(rec):
            pool.setdefault((rec["unit"], c["uid"]), (rec, c))
    keys = sorted(pool)
    out = ["n\tsanction_unit\tcited_uid\tsurface\tbasis\twording\tcondition\tcited_text"]
    for i, key in enumerate(random.Random(seed).sample(keys, min(n, len(keys))), 1):
        rec, c = pool[key]
        cited = " / ".join(f"[{u.removeprefix(c['uid'])}] {t}" for u in units.texts
                           if evidence.within(u, c["uid"]) for t in units.texts[u])
        cells = (i, rec["unit"], c["uid"], c["surface"], c["basis"], c["wording"], rec.get("condition", ""),
                 cited or "(unit not found)")
        out.append("\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in cells))
    return out
