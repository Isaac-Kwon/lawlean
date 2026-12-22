# SPDX-License-Identifier: Apache-2.0
"""Owner review list: every item of the term-relation layer that needs a human judgement.

One line per item, grouped by relation, with a stable item id so that answers
can be applied by a later run.  Nothing here changes an outcome: the list only
collects.  Item ids are built from relation ids, term names and policy keys, so
they do not move when rows are re-ranked.
"""
from __future__ import annotations

import re

COLUMNS = ["item_id", "group", "kind", "item", "current", "evidence", "affected", "default_if_unanswered", "answer"]

KINDS = {
    "inferred": "relation read by inference; confirm, mark statutory or doctrinal, or reject",
    "unknown_converse": "converse direction recorded as unknown; give a status or leave open",
    "disputed": "relation whose reading is disputed; pick a reading or keep open",
    "provisional": "survey outcomes that rest on an inferred relation",
    "open": "candidate pair with no usable relation",
    "choice": "conservative choice taken where the design was open",
}

# choices taken where the design left a point open; the value is read from the policy where there is one
CHOICES = [
    ("inferred_outcome", "outcomes resting on inferred relations", "policy.inferred_outcome",
     "provisional: counted as explained, flagged as provisional"),
    ("treaty_status", "status of treaty extension relations", "policy.treaty_status",
     "inferred; the domestic legal effect of a treaty provision stays a separate open hypothesis"),
    ("sibling_outlier", "sibling-outlier column", "policy.sibling_outlier",
     "hint only; it never changes an outcome"),
    ("default_sense", "sense taken for a bare term with several senses", "policy.default_sense",
     "listed senses only; other bare terms stay unresolved"),
    ("derived_lean", "derived theorems written into the Lean module", "policy.derived_lean",
     "all derived subset and disjoint facts"),
    ("no_equal", "equal relations", "-", "never stored; two subset records, equality derived when both hold, weaker status"),
    ("unknown_converse", "unknown converse direction", "-", "explains nothing and does not open an outcome"),
    ("tie_break", "equal-cost closure paths", "-", "first path found; scopes with no common unit block composition"),
    ("definitions", "statutory definitions", "-", "kept as bundle fields; not unfolded with a differentia"),
    ("treaty_units", "treaty provision uids", "-", "own T<serial>.A<article>... scheme; every domestic effect unknown"),
]


def _ids(cell: str) -> list[str]:
    return re.findall(r"TR-[0-9A-Za-z]+", cell or "")


def _ev(r) -> str:
    return " ".join((r.evidence or "").split())[:160]


def collect(data, cand_rows: list[dict], low_rows: list[dict], worklist: list[dict]) -> list[dict]:
    rels = {r.id: r for r in data.rels}
    out: list[dict] = []
    aff: dict[str, list[str]] = {}
    for tag, rows in (("C", cand_rows), ("L", low_rows)):
        for i, row in enumerate(rows):
            if row.get("rel_outcome") == "explained_inferred_provisional":
                key = tag + str(row.get("rank") or i + 1)
                for rid in _ids(row.get("rel_ids", "")):
                    r = rels.get(rid)
                    if r is not None and r.status == "inferred":
                        aff.setdefault(rid, []).append(key)
    for r in sorted(data.rels, key=lambda x: x.id):
        pair = f"{r.a} {r.type or r.implies} {r.b}"
        hit = aff.get(r.id, [])
        affected = f"{len(hit)} rows: " + " ".join(hit[:6]) if hit else "0 rows"
        if r.status == "inferred":
            out.append(dict(item_id=f"OR-{r.id}-INF", group=r.id, kind="inferred", item=pair, current="inferred",
                            evidence=_ev(r), affected=affected, default_if_unanswered="stays inferred (provisional)"))
        elif r.status == "unknown":
            out.append(dict(item_id=f"OR-{r.id}-UNK", group=r.id, kind="unknown_converse", item=pair, current="unknown",
                            evidence=_ev(r) or (r.note or "")[:160], affected=affected, default_if_unanswered="explains nothing"))
        elif r.status == "disputed":
            out.append(dict(item_id=f"OR-{r.id}-DSP", group=r.id, kind="disputed", item=pair, current="disputed",
                            evidence=_ev(r), affected="open candidates", default_if_unanswered="open"))
    for rid, hit in sorted(aff.items()):
        r = rels[rid]
        out.append(dict(item_id=f"OR-{rid}-OUT", group=rid, kind="provisional", item=f"outcomes through {rid}",
                        current="explained_inferred_provisional", evidence=_ev(r),
                        affected=f"{len(hit)} rows: " + " ".join(hit[:6]),
                        default_if_unanswered="stays provisional"))
    for w in worklist:
        k = f"{w['kind']}:{w['term_a']}|{w.get('term_b', '')}"
        out.append(dict(item_id=f"OR-OPEN-{k}", group=f"open:{w['term_a']}", kind="open",
                        item=f"{w['term_a']} / {w.get('term_b', '')}".strip(" /"), current="no usable relation", evidence="",
                        affected=f"{w['candidates']} candidates, e.g. {w['examples']}",
                        default_if_unanswered="stays open"))
    for key, what, src, dflt in CHOICES:
        cur = src
        if src.startswith("policy."):
            cur = str(data.policy.get(src[7:]))
        out.append(dict(item_id=f"OR-CHOICE-{key}", group="choices", kind="choice", item=what, current=cur, evidence="",
                        affected="all outcomes", default_if_unanswered=dflt))
    for o in out:
        o.setdefault("answer", "")
    return out


def markdown(items: list[dict]) -> str:
    lines = ["# Owner review", "",
             "Every item that needs a human judgement, collected in one place. Nothing is asked now: each item has a default that the layer already uses. "
             "Write the answer into the `answer` column of `owner_review.tsv` (the item id is stable) and a later run applies it.", ""]
    for kind, expl in KINDS.items():
        sel = [i for i in items if i["kind"] == kind]
        if not sel:
            continue
        lines += [f"## {kind} ({len(sel)})", "", expl, ""]
        group = None
        for i in sel:
            if i["group"] != group:
                group = i["group"]
                lines.append(f"### {group}")
            ev = f" | evidence: {i['evidence']}" if i["evidence"] else ""
            lines.append(f"- `{i['item_id']}` {i['item']} [{i['current']}] affects {i['affected']}{ev}; default: {i['default_if_unanswered']}")
        lines.append("")
    return "\n".join(lines)
