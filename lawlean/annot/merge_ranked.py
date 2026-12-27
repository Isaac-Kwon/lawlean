# SPDX-License-Identifier: Apache-2.0
"""What ranked answers add to a merge: how close first and second choice are, which labels are close to which, where the
other labeller's label stands, and agreement by the stated probability of the first choice. It counts; it decides nothing
about close cases."""
from __future__ import annotations

import math
from collections import Counter, defaultdict

from lawlean.llm.ranked import margin, weighted

CLOSE = (0.1, 0.2, 0.3)                        # margins under which a case is counted as close
BINS = (0.0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)     # of p1; the last bin holds 1.0
NO_SECOND = "(no second choice)"
NOTE = ("Probabilities are the figures the labeller stated. Stated probabilities of a language model are not calibrated in "
        "themselves. Agreement with another labeller is not accuracy. Close cases are counted here and not resolved: how "
        "to treat them is not decided.")


def quantile(ordered: list[float], q: float) -> float:
    """Linear interpolation between the closest ranks."""
    at = (len(ordered) - 1) * q
    lo, hi = math.floor(at), math.ceil(at)
    return round(ordered[lo] + (ordered[hi] - ordered[lo]) * (at - lo), 6)


def spread(values: list[float]) -> dict:
    v = sorted(values)
    below = {str(t): {"n": sum(x < t for x in v), "share": sum(x < t for x in v) / len(v)} for t in CLOSE}
    return {"n": len(v), "min": v[0], "deciles": [quantile(v, i / 10) for i in range(1, 10)], "max": v[-1], "below": below}


def _pairs(rows: list[dict]) -> list[dict]:
    got: dict[tuple, Counter] = defaultdict(Counter)
    for r in rows:
        m, w = margin(r["candidates"]), weighted(r["candidates"])
        pair = tuple(sorted((w[0]["label"], w[1]["label"]))) if len(w) > 1 else (w[0]["label"], NO_SECOND)
        for t in CLOSE:
            if m < t:
                got[pair][str(t)] += 1
    top = str(CLOSE[-1])
    return [{"pair": list(p), "below": {str(t): c[str(t)] for t in CLOSE}}
            for p, c in sorted(got.items(), key=lambda kv: (-kv[1][top], kv[0]))]


def _position(rows: list[dict]) -> dict:
    out = {"n": len(rows), "first": 0, "second": 0, "third": 0, "none": 0}
    for r in rows:
        labels = [c["label"] for c in weighted(r["candidates"])]
        out[("first", "second", "third")[labels.index(r["other"])] if r["other"] in labels else "none"] += 1
    return out


def _calibration(rows: list[dict]) -> list[dict]:
    out = []
    for lo, hi in zip(BINS, BINS[1:]):
        got = [r for r in rows if lo <= r["candidates"][0]["p"] < hi or (hi == 1.0 and r["candidates"][0]["p"] == 1.0)]
        if got:
            agree = sum(r["candidates"][0]["label"] == r["other"] for r in got)
            out.append({"bin": f"{lo}-{hi}", "n": len(got), "agree": agree, "agreement": agree / len(got),
                        "mean_p1": math.fsum(r["candidates"][0]["p"] for r in got) / len(got)})
    return out


def report(rows: list[dict]) -> dict:
    """`rows` are the sample answers with probabilities: {codebook, model, candidates, other (the other labeller's label)}.
    Keys are "<model> <codebook>", classes "<model> <codebook> <first choice>"."""
    invalid = sum(r["candidates"][0]["p"] is None for r in rows)      # figures not in the form: counted, not scored
    rows = [r for r in rows if r["candidates"][0]["p"] is not None]
    groups, classes, models = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in rows:
        groups[f"{r['model']} {r['codebook']}"].append(r)
        classes[f"{r['model']} {r['codebook']} {r['candidates'][0]['label']}"].append(r)
        models[f"{r['model']} (all codebooks)"].append(r)
    return {
        "note": NOTE, "items": len(rows), "p_invalid": invalid,
        "margin": {k: spread([margin(r["candidates"]) for r in v]) for k, v in sorted(groups.items())},
        "margin_by_class": {k: spread([margin(r["candidates"]) for r in v]) for k, v in sorted(classes.items())},
        "close_pairs": {k: _pairs(v) for k, v in sorted(groups.items())},
        "other_label_position": {k: _position(v) for k, v in sorted(groups.items())},
        "calibration": {k: _calibration(v) for k, v in sorted([*groups.items(), *models.items()])},
    }


def _margins(title: str, table: dict) -> list[str]:
    out = [f"### {title}", "", "| group | n | deciles of p1 - p2 (10% ... 90%) | under 0.1 | under 0.2 | under 0.3 |",
           "|---|---:|---|---:|---:|---:|"]
    for k, v in table.items():
        shares = " | ".join(f"{v['below'][str(t)]['share']:.1%}" for t in CLOSE)
        out.append(f"| {k} | {v['n']} | {' '.join(format(d, '.2f') for d in v['deciles'])} | {shares} |")
    return out + [""]


def markdown(r: dict) -> list[str]:
    out = ["## Ranked answers (random sample lines)", ""]
    if r.get("p_invalid"):
        out += [f"Answers whose probabilities were not in the form (p_invalid, counted only here): {r['p_invalid']}.", ""]
    if not r["items"]:
        return out + ["None: answers with a single label have no probabilities."]
    out += [NOTE, ""]
    out += _margins("Margin between first and second choice, per codebook", r["margin"])
    out += _margins("The same per class (first choice)", r["margin_by_class"])
    out += ["### Labels of the close cases", "", "| group | pair | under 0.1 | under 0.2 | under 0.3 |", "|---|---|---:|---:|---:|"]
    out += [f"| {k} | {' / '.join(p['pair'])} | " + " | ".join(str(p["below"][str(t)]) for t in CLOSE) + " |"
            for k, pairs in r["close_pairs"].items() for p in pairs]
    out += ["", "### Where the other labeller's label stands", "", "| group | n | first | second | third | none |",
            "|---|---:|---:|---:|---:|---:|"]
    out += [f"| {k} | {v['n']} | {v['first']} | {v['second']} | {v['third']} | {v['none']} |"
            for k, v in r["other_label_position"].items()]
    out += ["", "### Agreement with the other labeller by p1", "", "| group | p1 | n | mean p1 | agreement |",
            "|---|---|---:|---:|---:|"]
    out += [f"| {k} | {b['bin']} | {b['n']} | {b['mean_p1']:.2f} | {b['agreement']:.2f} |"
            for k, bins in r["calibration"].items() for b in bins]
    return out
