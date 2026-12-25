# SPDX-License-Identifier: Apache-2.0
"""The review list of labelled clauses that the constitutive default must not take silently (docs/contracts/readings.md §5).

A clause read as no_power or no_right becomes a constitutive norm, which nothing can breach. Where a breach by a public
body must be expressible, that is too weak. The criterion below is textual and narrow; what it finds are review
candidates, not errors. `vocab/readings_review.tsv` holds the list and the decisions taken on it.
"""
from __future__ import annotations

import re
from pathlib import Path

from lawlean.annot import corpus, record

LIST = Path(__file__).resolve().parents[2] / "vocab" / "readings_review.tsv"
COLUMNS = ("uid", "start", "end", "text_sha256", "law", "reading", "span_text", "sentence", "criterion", "reason",
           "status", "ir_kind", "decided")
STATUSES = ("needs_owner", "decided")
IR_KINDS = ("constitutive", "prohibition")          # what a decision may say
CONSTITUTION = "001444"                             # 법령ID of 대한민국헌법
HELD_READINGS = ("no_power", "no_right")

_PUBLIC = re.compile(r"(?:국가|지방자치단체|정부|행정기관|공공기관|장관|청장|처장|시ㆍ도지사|시장|군수|구청장|교육감|위원회|법원|검사|경찰|"
                     r"공무원|국회|대통령|총리)(?:의\s장)?(?:은|는)\s")
_RIGHTS = re.compile(r"권리|자유|기본권|인권|권익|재산권")
_LIMIT = re.compile(r"침해|제한|박탈")
REASONS = {
    "constitution": "a clause of the Constitution: whether a public body can breach it has to be decided per clause",
    "public_limit": "a public body is told not to infringe, restrict or take away rights, or not to impose duties",
}


def criterion(uid: str, before: str, span: str) -> str:
    """The criterion a clause meets ('' when none). `before` is the sentence up to the labelled words `span`."""
    if uid.split(".", 1)[0] == "L" + CONSTITUTION:
        return "constitution"
    if not _PUBLIC.search(before):
        return ""
    if _LIMIT.match(span) and _RIGHTS.search(before):
        return "public_limit"
    if span.startswith("부과") and before.rstrip().endswith("의무를"):
        return "public_limit"
    return ""


def candidates(records: list[dict], table, texts: dict[str, list[str]], law_names: dict[str, str]) -> list[dict]:
    """One row per span that a first labelling reads as no_power or no_right and that meets the criterion, the
    Constitution first. Every row is `needs_owner`."""
    out: dict[tuple, dict] = {}
    for r in records:
        if r["lineage"]["source"].endswith("-second"):
            continue
        cb = record.codebooks()[r["codebook"]]
        row = table.get(r["codebook"], r["labels"][cb["label_field"]])
        if not row or row["reading"] not in HELD_READINGS:
            continue
        key = record.key_of(r)
        text = corpus.text_of(r, texts)
        if text is None or key in out:
            continue
        a, b = r["sentence_span"]
        hit = criterion(r["uid"], text[a:r["start"]], r["span_text"])
        if not hit:
            continue
        out[key] = {"uid": r["uid"], "start": str(r["start"]), "end": str(r["end"]), "text_sha256": r["text_sha256"],
                    "law": law_names.get(r["uid"].split(".", 1)[0], ""), "reading": row["reading"],
                    "span_text": r["span_text"], "sentence": " ".join(text[a:b].split()), "criterion": hit,
                    "reason": REASONS[hit], "status": "needs_owner", "ir_kind": "", "decided": ""}
    return sorted(out.values(), key=lambda x: (x["criterion"] != "constitution", x["uid"], int(x["start"])))


def key_of(row: dict) -> tuple[str, int, int, str]:
    return row["uid"], int(row["start"]), int(row["end"]), row["text_sha256"]


def keep_decisions(rows: list[dict], old: list[dict]) -> list[dict]:
    """A new list with the decisions of an earlier one; decided rows the criterion no longer finds are kept."""
    before = {key_of(x): x for x in old if x["status"] == "decided"}
    out = [{**x, **{f: before[key_of(x)][f] for f in ("status", "ir_kind", "decided")}} if key_of(x) in before else x
           for x in rows]
    have = {key_of(x) for x in out}
    return out + [x for k, x in sorted(before.items()) if k not in have]


def problems(rows: list[dict]) -> list[str]:
    out = []
    for x in rows:
        name = f"{x['uid']}:{x['start']}"
        if x["status"] not in STATUSES:
            out.append(f"{name}: status {x['status']!r}")
        if x["status"] == "decided" and (x["ir_kind"] not in IR_KINDS or not x["decided"]):
            out.append(f"{name}: a decided row needs ir_kind ({' or '.join(IR_KINDS)}) and the date")
        if x["status"] == "needs_owner" and (x["ir_kind"] or x["decided"]):
            out.append(f"{name}: ir_kind and decided stay empty until the row is decided")
    return out


def dump(rows: list[dict]) -> str:
    head = ("# Labelled clauses kept out of the constitutive default until decided (docs/contracts/readings.md §5).\n"
            "# Review candidates, not errors. To decide one: status decided, ir_kind constitutive or prohibition, date.\n")
    body = ["\t".join(COLUMNS)] + ["\t".join(str(x[c]).replace("\t", " ") for c in COLUMNS) for x in rows]
    return head + "\n".join(body) + "\n"


def read(path: Path = LIST) -> list[dict]:
    """Rows of a review list ([] when there is no file); ValueError when it is malformed."""
    path = Path(path)
    if not path.is_file():
        return []
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    if not lines or tuple(lines[0].split("\t")) != COLUMNS:
        raise ValueError(f"{path}: header must be {' '.join(COLUMNS)}")
    rows = []
    for n, ln in enumerate(lines[1:], 1):
        cells = ln.split("\t")
        if len(cells) != len(COLUMNS):
            raise ValueError(f"{path}: row {n} has {len(cells)} columns, not {len(COLUMNS)}")
        rows.append(dict(zip(COLUMNS, cells)))
    bad = problems(rows)
    if bad:
        raise ValueError(f"{path}: " + "; ".join(bad[:5]))
    return rows
