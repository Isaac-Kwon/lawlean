# SPDX-License-Identifier: Apache-2.0
"""The operation-pattern table (vocab/tax_ops.tsv) and the matcher that applies it to statute sentences."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

TABLE = Path(__file__).resolve().parents[2] / "vocab" / "tax_ops.tsv"
RULE = "tax_ops/1"
# forms that name an amount but are not an operation: counted, never an operation edge
NOT_OPERATIONS = {"named-amount", "rate-table"}


@dataclass(frozen=True)
class Form:
    id: str
    form: str
    operation: str
    pattern: str
    example_uid: str
    example_source: str
    note: str

    @property
    def rx(self) -> re.Pattern:
        return re.compile(self.pattern, re.S)


def load(path: Path = TABLE) -> list[Form]:
    rows = path.read_text(encoding="utf-8").splitlines()
    head = rows[0].split("\t")
    out = []
    for line in rows[1:]:
        if not line.strip():
            continue
        c = line.split("\t")
        c += [""] * (len(head) - len(c))
        r = dict(zip(head, c))
        out.append(Form(r["id"], r["form"], r["operation"], r["pattern"], r["example_uid"], r["example_source"], r["note"]))
    return out


def table_hash(path: Path = TABLE) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


_SENT = re.compile(r"(?<=[다음임함]\.)\s+|\n+")


def sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENT.split(text) if s.strip()]


def match(text: str, forms: list[Form]) -> dict[str, int]:
    """form id -> number of occurrences in the text."""
    out = {}
    for f in forms:
        n = len(f.rx.findall(text))
        if n:
            out[f.id] = n
    return out


def operations_of(hits: dict[str, int], forms: list[Form]) -> list[str]:
    by = {f.id: f for f in forms}
    return sorted({by[i].operation for i in hits if by[i].operation not in NOT_OPERATIONS})
