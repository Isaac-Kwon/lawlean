# SPDX-License-Identifier: Apache-2.0
"""Hand labels of broken references (lawlean/verify/labels/broken.jsonl) against a run (G7.1, G7.3).

The 208 labels are the rows judged blind in the audit of 2026-12-13 (a stratified random sample of the 7,526 rows
published before G7). Each label has `expect`:
  flagged    the reference is a genuine defect of the cited text: the row must still be in broken_refs
  cleared    the extractor was wrong (wrong target, or a drafting convention that resolves): the row must be gone or
             resolve to a unit; a row that is still flagged is listed as residue with its cause
  withdrawn  the pinned text is the reason (repeal stub, items in an image, deliberate pre-amendment citation): the
             row may stay, with grade withdrawn
Rows are matched by source unit and surface text, since a fixed reading changes the target.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.graph import broken as brk

LABELS = Path(__file__).resolve().parent / "labels" / "broken.jsonl"


def read_labels(path: Path = LABELS) -> list[dict]:
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def flagged_from_graph(graph) -> dict[tuple, list[dict]]:
    """{(src, surface): [row]} of the references that point at a deleted or missing unit in a graph run."""
    deleted = {u for u, d in graph.exists.items() if d}
    out: dict[tuple, list[dict]] = defaultdict(list)
    for law_refs in graph.refs.values():
        for src, edges in law_refs.items():
            for e in edges:
                reason = brk.is_broken(e, deleted)
                if reason:
                    out[src, e["surface"]].append({"target": e.get("dst_missing") or e["dst"], "reason": reason, "grade": ""})
    return out


def flagged_from_csv(path: Path) -> dict[tuple, list[dict]]:
    out: dict[tuple, list[dict]] = defaultdict(list)
    for r in csv.DictReader(Path(path).open(encoding="utf-8")):
        out[r["src"], r["surface"]].append(r)
    return out


def outcome(label: dict, flagged: dict) -> str:
    src, surface, _ = label["key"].split("|")
    rows = flagged.get((src, surface), [])
    grades = {r.get("grade", "") for r in rows}
    if label["expect"] == "flagged":
        return "kept" if rows else "lost"
    if label["expect"] == "cleared":
        return "residue" if rows else "cleared"
    return "gone" if not rows else ("graded_withdrawn" if grades == {"withdrawn"} else ("withdrawn_unknown" if grades == {""} else "not_withdrawn"))


def check(labels: list[dict], flagged: dict, with_grades: bool) -> dict:
    """Counts of outcomes, the lists of lost and residue labels, and the share of genuine rows per grade."""
    res = {"outcome": Counter(), "lost": [], "residue": [], "by_grade": defaultdict(lambda: [0, 0])}
    for lab in labels:
        o = outcome(lab, flagged)
        res["outcome"][lab["expect"], o] += 1
        if o == "lost":
            res["lost"].append(lab["key"])
        if o == "residue":
            res["residue"].append((lab["key"], lab.get("residue", "")))
        if with_grades and o in ("kept", "residue", "graded_withdrawn", "not_withdrawn"):
            src, surface, _ = lab["key"].split("|")
            for g in {r["grade"] for r in flagged[src, surface]}:
                res["by_grade"][g][0] += 1
                res["by_grade"][g][1] += lab["verdict"].startswith("GENUINE")
    return res


def section(res: dict, with_grades: bool) -> list[str]:
    o = res["outcome"]
    out = ["", "## Broken references against hand labels", "",
           "208 rows of the audit of 2026-12-13, judged blind from the source text (labels/broken.jsonl). A row is a review",
           "candidate, not an error. Rows are matched by source unit and surface text.", "",
           "| label says | rows | result |", "|---|---|---|"]
    for expect, names in (("flagged", ("kept", "lost")), ("cleared", ("cleared", "residue")),
                          ("withdrawn", ("graded_withdrawn", "not_withdrawn", "withdrawn_unknown", "gone"))):
        n = sum(v for (e, _), v in o.items() if e == expect)
        out.append(f"| {expect} ({n}) | " + ", ".join(f"{k} {o[expect, k]}" for k in names if o[expect, k]) + " |")
    if with_grades:
        out += ["", "Genuine share of the labelled rows still flagged, by grade:", "", "| grade | labelled | genuine |", "|---|---|---|"]
        for g in brk.GRADES:
            lab, gen = res["by_grade"].get(g, [0, 0])
            out.append(f"| {g} | {lab} | {gen}" + (f" ({gen / lab:.0%})" if lab else "") + " |")
    if res["lost"]:
        out += ["", "Genuine rows no longer flagged: " + ", ".join(res["lost"])]
    if res["residue"]:
        causes = Counter(c for _, c in res["residue"])
        out += ["", "Residue (wrong readings still flagged), by cause:", ""] + [f"- {c}: {n}" for c, n in causes.most_common()]
    return out
