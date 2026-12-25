# SPDX-License-Identifier: Apache-2.0
"""Label shares with the weight of the study's sample, by text state and place, tier counts and agreement."""
from __future__ import annotations

from collections import Counter

from lawlean.annot import record, stats, study

SPLITS = ("all", "in_force", "future", "body", "buchik", "assertion")
FORCE = {"in_force": "in_force", "not_yet_in_force": "future"}
EXTRA_FIELDS = ("clause_function", "script_error", "actor")


def splits_of(line: study.Line) -> list[str]:
    out = ["all", "buchik" if study.RE_BUCHIK.search(line.uid) else "body"]
    if line.fields.get("force") in FORCE:
        out.append(FORCE[line.fields["force"]])
    if line.fields.get("role") == "assertion":
        out.append("assertion")
    return out


def _rows(lines: list[study.Line], frame: study.Frame, value) -> list[dict]:
    """Shares of value(line) (a label, a list of labels or None) over independent lines."""
    weights = frame.weights if frame.status != study.NO_FRAME else {}
    out = []
    values = [(value(x), weights.get(x.key, 1.0)) for x in lines]
    if any(isinstance(v, list) for v, _ in values):
        labels = sorted({i for v, _ in values for i in (v or [])})
        for label in labels:
            out += [r for r in stats.shares([(label if label in (v or []) else None, w) for v, w in values])]
        out.sort(key=lambda r: (-r["weighted_share"], r["label"]))
    else:
        out = stats.shares(values)
    for r in out:
        if frame.status == study.NO_FRAME:
            r["weighted_share"] = None
        if frame.status != study.STRATIFIED:
            ci = stats.wilson(r["sample_share"], len(lines)) if frame.status == study.NO_FRAME else None
            r["low"], r["high"] = ci if ci else (None, None)
    return out


def class_report(st: study.Study, codebook: str, lines: list[study.Line]) -> dict:
    mine = [x for x in lines if x.codebook == codebook]
    own = [x for x in mine if not x.copy]
    frame = st.frame(codebook, lines)
    out = {"codebook": codebook, "n_labelled": len(own), "copied_lines": len(mine) - len(own),
           "frame": {"status": frame.status, "reason": frame.reason, "population": frame.population}, "splits": {}}
    for split in SPLITS:
        rows = [x for x in own if split in splits_of(x)]
        if not rows:
            continue
        entry = {"n": len(rows), "kish_n": round(stats.kish(frame.weights.get(x.key, 1.0) for x in rows), 1),
                 "sense": _rows(rows, frame, lambda x: x.sense)}
        if len(mine) != len(own):     # copies: every hit of the text, counted as an occurrence, never as a label
            occ = Counter(x.sense for x in mine if split in splits_of(x))
            total = sum(occ.values())
            entry["occurrences"] = total
            for r in entry["sense"]:
                r["occurrence_share"] = occ[r["label"]] / total
        for name in EXTRA_FIELDS:
            if any(name in x.labels for x in rows):
                entry[name] = _rows(rows, frame, lambda x, n=name: x.labels.get(n))
        out["splits"][split] = entry
    return out


def build(st: study.Study, lines: list[study.Line] | None = None, progress=None) -> dict:
    lines = st.lines() if lines is None else lines
    books = [b for b in record.codebooks() if any(x.codebook == b for x in lines)]
    classes = []
    for n, book in enumerate(books, 1):
        classes.append(class_report(st, book, lines))
        if progress:
            progress(n, len(books))
    tiers = {t: {"records": sum(r["tier"] == t for r in st.records),
                 "independent_lines": sum(x.tier == t and not x.copy for x in lines)} for t in record.TIERS}
    models = sorted({m["model"] for r in st.records for m in r["lineage"]["labellers"]})
    pairs = st.pairs()
    agreement = {b: stats.kappa(p) for b, p in pairs.items()}
    return {"schema": "lawlean.annot-report/v1", "records": len(st.records), "unlocated_lines": len(st.unmatched),
            "tiers": tiers, "owner_audited": tiers["owner"]["independent_lines"], "labeller_models": models,
            "second_labelling_agreement": agreement, "classes": classes}


def _pct(v) -> str:
    return "" if v is None else f"{100 * v:.1f}%"


def _ci(r: dict) -> str:
    return "" if r["low"] is None else f"{100 * r['low']:.1f}-{100 * r['high']:.1f}"


def markdown(rep: dict) -> str:
    out = ["# Label shares", "",
           "Labels are readings for review. A line copied to identical sentences is one label: it is not counted in n,",
           "intervals or agreement. The labels were given on lines that an extraction script selected; the shares describe",
           "that selection, not every predicate of the corpus.", "",
           f"Owner-audited labels: n = {rep['owner_audited']}. Labeller models: {', '.join(rep['labeller_models'])}.", "",
           "| tier | records | independent lines |", "|---|---:|---:|"]
    out += [f"| {t} | {v['records']} | {v['independent_lines']} |" for t, v in rep["tiers"].items()]
    out += ["", "## Agreement of the existing second labellings", "",
            "Both labellings of a line come from the same model: this is same-model consistency, not accuracy.", "",
            "| codebook | n | agree | kappa |", "|---|---:|---:|---:|"]
    out += [f"| {b} | {k['n']} | {_pct(k['observed'])} | {'' if k['kappa'] is None else format(k['kappa'], '.3f')} |"
            for b, k in rep["second_labelling_agreement"].items()]
    out += ["", "## Shares per codebook", "",
            "`sample` is the unweighted share of labelled lines; `weighted` uses the study's sampling frame; the 95% Wilson",
            "interval uses the Kish effective n (stratification inside a pool is not modelled). `occurrences` counts every",
            "hit, copies included."]
    for c in rep["classes"]:
        fr = c["frame"]
        out += ["", f"### {c['codebook']}", "",
                f"Independent labels: {c['n_labelled']}; copied lines: {c['copied_lines']}. Frame: {fr['status']} ({fr['reason']}"
                + (f"; population {fr['population']}" if fr["population"] else "") + ")."]
        a = c["splits"]["all"]
        occ = "occurrences" in a
        out += ["", f"Kish effective n: {a['kish_n']}.", "",
                "| sense | n | sample | weighted | 95% interval |" + (" occurrences |" if occ else ""),
                "|---|---:|---:|---:|---|" + ("---:|" if occ else "")]
        for r in a["sense"]:
            out.append(f"| {r['label']} | {r['n']} | {_pct(r['sample_share'])} | {_pct(r['weighted_share'])} | {_ci(r)} |"
                       + (f" {_pct(r.get('occurrence_share'))} |" if occ else ""))
        others = [s for s in SPLITS[1:] if s in c["splits"]]
        out += ["", "Weighted share (sample share where there is no frame) by split:", "",
                "| sense | " + " | ".join(f"{s} (n={c['splits'][s]['n']})" for s in others) + " |",
                "|---|" + "---:|" * len(others)]
        for r in a["sense"]:
            cells = []
            for s in others:
                m = next((x for x in c["splits"][s]["sense"] if x["label"] == r["label"]), None)
                cells.append("0.0%" if m is None else _pct(m["weighted_share"] if m["weighted_share"] is not None else m["sample_share"]))
            out.append(f"| {r['label']} | " + " | ".join(cells) + " |")
        for name in EXTRA_FIELDS[:2]:
            if name in a:
                out += ["", f"{name}: " + ", ".join(f"{r['label']} {_pct(r['weighted_share'])} (sample {_pct(r['sample_share'])})"
                                                    for r in a[name][:8])]
    return "\n".join(out) + "\n"


def table(rep: dict) -> list[str]:
    """Every share as tab-separated rows."""
    head = ["codebook", "split", "field", "label", "n", "split_n", "kish_n", "sample_share", "weighted_share", "low", "high",
            "occurrence_share"]
    out = ["\t".join(head)]
    for c in rep["classes"]:
        for split, e in c["splits"].items():
            for name in ("sense", *EXTRA_FIELDS):
                for r in e.get(name, []):
                    row = {**r, "codebook": c["codebook"], "split": split, "field": name, "split_n": e["n"], "kish_n": e["kish_n"]}
                    out.append("\t".join("" if row.get(h) is None else (f"{row[h]:.6f}" if isinstance(row[h], float) and h != "kish_n" else str(row[h]))
                                         for h in head))
    return out
