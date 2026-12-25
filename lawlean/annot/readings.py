# SPDX-License-Identifier: Apache-2.0
"""The reading table `vocab/readings.tsv`: label of a label study -> reading, expected IR form (docs/contracts/readings.md).

A row is a draft until its status says `decided`. `load` refuses a table with draft rows unless the caller passes
`drafts=True`: nothing may treat a draft value as decided without saying so.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Iterable

from lawlean.annot import record

TABLE = Path(__file__).resolve().parents[2] / "vocab" / "readings.tsv"
COLUMNS = ("codebook", "label", "reading", "ir_kinds", "act_polarity", "lean_form", "violated_by", "cue", "source", "status",
           "depends_on", "today", "proposed", "reason")
READINGS = ("duty", "prohibition", "permission", "claim", "power", "no_power", "no_right", "constitutive", "bound", "factual")
NONE = "none"
STATUSES = ("draft", "decided")
# owner decisions a draft row can hang on
DECISIONS = ("cannot_reading", "new_forms")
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
    def __init__(self, rows: list[dict]) -> None:
        self.rows = rows
        self._by = {(r["codebook"], r["label"]): r for r in rows}

    def get(self, codebook: str, label: str) -> dict | None:
        return self._by.get((codebook, label))

    def __len__(self) -> int:
        return len(self.rows)

    @property
    def drafts(self) -> int:
        return sum(r["status"] == "draft" for r in self.rows)


def load(path: Path = TABLE, *, drafts: bool = False) -> Table:
    """The checked table. DraftError when any row is a draft and `drafts` is false."""
    rows = read_rows(path)
    problems = row_problems(rows)
    dup = [f"{c}/{v}" for (c, v), n in Counter((r["codebook"], r["label"]) for r in rows).items() if n > 1]
    problems += [f"{k}: more than one row" for k in dup]
    if problems:
        raise TableError("; ".join(problems[:10]))
    table = Table(rows)
    if table.drafts and not drafts:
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
