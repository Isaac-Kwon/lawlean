# SPDX-License-Identifier: Apache-2.0
"""Agreement of the modality detector with the labels of the annotation store (NM3; docs/contracts/annot.md).

The store is read through `lawlean.annot.store`. A record is matched to the unit text whose hash is its `text_sha256`, and
the detected class is the one `nlp.clauses` gives the clause that holds the last character of the span.

The store sets no `reading`, and none is derived here. A verbatim label speaks about a detector class only in the sense
label studies (codebooks `hs5-<class>`), which asked about lines of one class:

  confirmed  the label keeps the line in the codebook's class: a `sense` other than `not_this_modality` / `unclear`, and
             no `wrong_modality` in `script_error`
  rejected   `not_this_modality`, or `wrong_modality` in `script_error` (the true class is not coded)

Everything else is not scorable and is only counted: the labels of the "할 수 없다" codebooks (they are readings), and
`unclear` lines. Lines whose function is stated and is not `rule` are left out.

recall(X) is the share of lines confirmed as X that the detector calls X. precision(X) is, among lines the detector calls X
that are confirmed (as any class) or rejected as X, the share confirmed as X. It is not given for a class that no codebook
asks about (`cannot`). The detector's `may+not` counts as `may`. Tiers, label sources, and copied labels
(`lineage.copied_from`) are reported apart. The lines were selected by the extraction of the label study, so the figures
are agreement on that selection, not precision or recall over the corpus.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from lawlean.annot import corpus, record, store
from lawlean.nlp import clauses

NOTE = ("The labelled lines were selected by the extraction of the label study (an older rule set), so these figures are "
        "agreement on that selection, not precision or recall over the corpus.")
COMPARE_AS = {"may+not": "may"}
STUDIED_PREFIX = "hs5-"
COLUMNS = ("tier", "source", "lines", "measure", "name", "agree", "n", "value")


def records(path: Path) -> list[dict]:
    """The records of an `annot_import` run directory or of a records file."""
    return list(store.read_records(path))


def verdict(rec: dict) -> tuple[str | None, str]:
    """("confirmed" | "rejected", class) of a record's verbatim label, or (None, why it says nothing about a class)."""
    if not rec["codebook"].startswith(STUDIED_PREFIX):
        return None, f"reading_labels:{rec['codebook']}"
    labels = rec["labels"]
    cls = record.codebooks()[rec["codebook"]]["modality"]
    if labels.get("sense") == "not_this_modality" or "wrong_modality" in (labels.get("script_error") or []):
        return "rejected", cls
    if labels.get("sense") in (None, "unclear"):
        return None, "unclear_label"
    return "confirmed", cls


def detect(cls: list[dict], end: int) -> str | None:
    """The class of the clause (from `clauses.analyze`) that holds the character before `end`."""
    for c in cls:
        if c["start"] <= end - 1 < c["end"]:
            return c["modality"]
    return None


def score(recs: list[dict], texts: dict[str, list[str]], progress=None) -> dict:
    """{'rows', 'scored', 'not_scorable': {own|copied: {reason: n}}}; `progress(done, total)` is called per record."""
    studied = {cb["modality"] for name, cb in record.codebooks().items() if name.startswith(STUDIED_PREFIX)}
    pairs: list[tuple[tuple, str, str, str]] = []          # ((tier, source, lines), verdict, labelled class, detected class)
    left: dict[str, Counter] = {"own": Counter(), "copied": Counter()}
    cache: dict[str, list[dict]] = {}
    for i, r in enumerate(recs, 1):
        if progress:
            progress(i, len(recs))
        lines = "copied" if r["lineage"].get("copied_from") else "own"
        said, what = verdict(r)
        if said is None:
            left[lines][what] += 1
            continue
        if r["facets"].get("function") not in (None, "rule"):
            left[lines]["function_not_rule"] += 1
            continue
        text = corpus.text_of(r, texts)
        if text is None:
            left[lines]["text_not_found"] += 1
            continue
        key = r["text_sha256"]
        if key not in cache:
            cache[key] = clauses.analyze(text)
        got = detect(cache[key], r["end"])
        if got is None:
            left[lines]["no_clause_at_span"] += 1
            continue
        pairs.append(((r["tier"], r["lineage"]["source"], lines), said, what, COMPARE_AS.get(got, got)))
    rows = []
    for group in sorted({p[0] for p in pairs}):
        mine = [p for p in pairs if p[0] == group]
        total, ok = Counter(), Counter()
        for _, said, what, got in mine:
            if said == "confirmed":
                total["recall", what] += 1
                ok["recall", what] += got == what
            if got in studied and (said == "confirmed" or got == what):
                total["precision", got] += 1
                ok["precision", got] += said == "confirmed" and got == what
        rows += [dict(zip(COLUMNS, (*group, m, k, ok[m, k], total[m, k], f"{ok[m, k] / total[m, k]:.3f}")))
                 for m, k in sorted(total)]
    return {"rows": rows, "scored": len(pairs), "not_scorable": {k: dict(sorted(v.items())) for k, v in left.items()}}
