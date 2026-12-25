# SPDX-License-Identifier: Apache-2.0
"""The reading table `vocab/readings.tsv`: label of a label study -> reading, expected IR form (docs/contracts/readings.md).

A row is a draft until its status says `decided` (with the date). Nothing may treat a draft value as decided without
saying so: a caller that did not pass `drafts=True` uses decided rows only (`Table.usable`), and `load` refuses a table
that has no decided row at all. Clauses on the review list (`readings_review`) are held out of their row's default.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Iterable

from lawlean.annot import readings_review, record

TABLE = Path(__file__).resolve().parents[2] / "vocab" / "readings.tsv"
COLUMNS = ("codebook", "label", "reading", "ir_kinds", "act_polarity", "lean_form", "violated_by", "cue", "source", "status",
           "depends_on", "today", "proposed", "reason", "decided")
READINGS = ("duty", "prohibition", "permission", "claim", "power", "no_power", "no_right", "constitutive", "bound", "factual")
NONE = "none"
STATUSES = ("draft", "decided")
# open decisions a draft row can hang on; none is open now
DECISIONS: tuple[str, ...] = ()
KINDS = ("obligation", "prohibition", "permission", "power", "right", "deeming", "presumption", "constitutive", "declaration")
SKIPS = ("delegation", "sanction", "deeming", "definition", "mutatis")
ATOM = "atom"                     # no norm of its own: an atom in another norm's condition
POLARITY = ("text", "any")        # text: the act is negated exactly when the wording negates beyond the modal ending
DEONTIC = ("duty", "prohibition", "permission", "claim", "power", "no_power", "no_right")


class TableError(ValueError):
    """The table itself is malformed."""


class DraftError(TableError):
    """The table has draft rows and the caller did not opt in to drafts."""


def read_rows(path: Path = TABLE) -> list[dict]:
    """Rows as written (no status gate, no checks beyond the header); for the check command."""
    lines = [ln for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    if not lines or tuple(lines[0].split("\t")) != COLUMNS:
        raise TableError(f"{path}: header must be {' '.join(COLUMNS)}")
    rows = []
    for n, ln in enumerate(lines[1:], 1):
        cells = ln.split("\t")
        if len(cells) != len(COLUMNS):
            raise TableError(f"{path}: row {n} has {len(cells)} columns, not {len(COLUMNS)}")
        rows.append(dict(zip(COLUMNS, cells)))
    return rows


def row_problems(rows: list[dict]) -> list[str]:
    """Problems of the rows (values only; duplicates and coverage are `check`)."""
    out = []
    books = record.codebooks()
    for r in rows:
        key = f"{r['codebook']}/{r['label']}"

        def bad(msg):
            out.append(f"{key}: {msg}")
        cb = books.get(r["codebook"])
        if cb is None or r["label"] not in cb["values"]:
            bad("not a label of a codebook")
        if r["status"] not in STATUSES:
            bad(f"status {r['status']!r}")
        if not r["source"]:
            bad("source is empty")
        deps = [d for d in r["depends_on"].split("|") if d]
        if any(d not in DECISIONS for d in deps):
            bad(f"depends_on {r['depends_on']!r}")
        if r["status"] == "decided" and (deps or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["decided"])):
            bad("a decided row has a date and hangs on nothing")
        if r["status"] == "draft" and r["decided"]:
            bad("a draft row has no decision date")
        if bool(deps) != bool(r["today"] and r["proposed"]):
            bad("today and proposed must both be given exactly when depends_on is set")
        if r["reading"] == NONE:
            if not r["reason"]:
                bad("reading none needs a reason")
            continue
        if r["reading"] not in READINGS:
            bad(f"reading {r['reading']!r}")
        kinds = r["ir_kinds"].split("|")
        if not r["ir_kinds"] or any(k not in KINDS and k != ATOM and k.removeprefix("skip:") not in SKIPS for k in kinds):
            bad(f"ir_kinds {r['ir_kinds']!r}")
        if r["act_polarity"] not in POLARITY:
            bad(f"act_polarity {r['act_polarity']!r}")
        if r["violated_by"] not in ("yes", "no", "-"):
            bad(f"violated_by {r['violated_by']!r}")
        for f in ("lean_form", "cue"):
            if not r[f]:
                bad(f"{f} is empty")
    return out


class Table:
    """The rows. `drafts_allowed`: whether the caller asked for draft rows. `review`: the review list."""

    def __init__(self, rows: list[dict], drafts_allowed: bool = True, review: list[dict] | None = None) -> None:
        self.rows = rows
        self.drafts_allowed = drafts_allowed
        self._by = {(r["codebook"], r["label"]): r for r in rows}
        listed = readings_review.read() if review is None else review
        self.review = {readings_review.key_of(x): x for x in listed}

    def get(self, codebook: str, label: str) -> dict | None:
        return self._by.get((codebook, label))

    def usable(self, rows: list[dict]) -> bool:
        """Whether this caller may use these rows."""
        return self.drafts_allowed or all(r["status"] == "decided" for r in rows)

    def __len__(self) -> int:
        return len(self.rows)

    @property
    def drafts(self) -> int:
        return sum(r["status"] == "draft" for r in self.rows)


def load(path: Path = TABLE, *, drafts: bool = False, review: Path | None = None) -> Table:
    """The checked table. Without `drafts`, only decided rows are usable; DraftError when there is none."""
    rows = read_rows(path)
    problems = row_problems(rows)
    dup = [f"{c}/{v}" for (c, v), n in Counter((r["codebook"], r["label"]) for r in rows).items() if n > 1]
    problems += [f"{k}: more than one row" for k in dup]
    if problems:
        raise TableError("; ".join(problems[:10]))
    try:
        listed = readings_review.read(review or readings_review.LIST)
    except ValueError as e:
        raise TableError(str(e)) from e
    table = Table(rows, drafts, listed)
    if not drafts and table.drafts == len(table):
        raise DraftError(f"{table.drafts} of {len(table)} rows of {Path(path).name} are drafts (not decided); "
                         "pass drafts=True (--drafts) to use them")
    return table


def label_of(rec: dict) -> tuple[str, str]:
    """(codebook, label) of one annotation record."""
    cb = record.codebooks()[rec["codebook"]]
    return rec["codebook"], rec["labels"][cb["label_field"]]


def check(rows: list[dict], records: Iterable[dict]) -> dict:
    """Coverage of the store by the table. `ok` is false when a store label has no row or several, or a row is malformed."""
    seen: Counter = Counter()
    sources: dict[str, Counter] = {}
    for r in records:
        key = label_of(r)
        seen[key] += 1
        sources.setdefault(r["lineage"]["source"], Counter())[key] += 1
    n_rows = Counter((r["codebook"], r["label"]) for r in rows)
    name = "{0[0]}/{0[1]}".format
    missing = [name(k) for k in sorted(seen) if not n_rows[k]]
    repeated = [name(k) for k in sorted(n_rows) if n_rows[k] > 1]
    malformed = row_problems(rows)
    by = {(r["codebook"], r["label"]): r for r in rows}
    per_source = {s: {"records": sum(c.values()), "labels": len(c),
                      "records_none": sum(n for k, n in c.items() if by.get(k, {}).get("reading") == NONE)}
                  for s, c in sorted(sources.items())}
    return {"ok": not (missing or repeated or malformed), "missing": missing, "repeated": repeated, "malformed": malformed,
            "unused_rows": [name(k) for k in sorted(n_rows) if not seen[k]], "rows": len(rows),
            "draft_rows": sum(r["status"] == "draft" for r in rows), "store_labels": len(seen), "sources": per_source,
            "none_rows": {name((r["codebook"], r["label"])): r["reason"] for r in rows if r["reading"] == NONE},
            "depends": {d: [name((r["codebook"], r["label"])) for r in rows if d in r["depends_on"].split("|")] for d in DECISIONS}}
