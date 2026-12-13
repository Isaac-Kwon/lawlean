# SPDX-License-Identifier: Apache-2.0
"""Rule-made records of an extract_rules run that belong to graph edges, joined by their place in the unit text.

  delegations.jsonl  the subject a delegation hands over ("what") -> the delegation edge whose wording it read
  mutatis.jsonl      the provisions a 준용 applies ("targets") and its substitution pairs -> the 준용 edge of the
                     sentence
A record joins an edge only where their spans in the unit's text overlap; the rest are counted, never guessed.
The admin-rule edges of that run are not joined: 02 writes its own from law.go.kr (lawgo_links).
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.extract.delegation import WORDING

FILES = ("delegations.jsonl", "mutatis.jsonl")


def load(run: Path) -> dict:
    """{"run": run id, "delegation": {unit: [record]}, "mutatis": {unit: [record]}, "files": [paths]}"""
    out: dict = {"run": Path(run).name, "delegation": defaultdict(list), "mutatis": defaultdict(list), "files": []}
    for name, key in zip(FILES, ("delegation", "mutatis")):
        p = Path(run) / name
        out["files"].append(p)
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                out[key][r["unit"]].append(r)
    return out


def _sentence_spans(text: str, recs: list[dict]) -> list[tuple[int, int]]:
    """Span of each record's sentence in the text, searched in order (records follow the text)."""
    out, at = [], 0
    for r in recs:
        i = text.find(r["sentence"], at)
        if i < 0:
            i = text.find(r["sentence"])
        out.append((i, i + len(r["sentence"])) if i >= 0 else (-1, -1))
        if i >= 0:
            at = i
    return out


def join(text: str, edges: list[dict], recs: dict, unit: str, stats: Counter) -> None:
    """Add the records' fields to the unit's delegation and 준용 edges (edges carry `start`)."""
    run = recs["run"]
    drecs = recs["delegation"].get(unit, [])
    if drecs:
        spans = []
        groups: list[tuple[int, list]] = []
        for r, (a, _) in zip(drecs, _sentence_spans(text, drecs)):
            if groups and groups[-1][1][0]["sentence"] == r["sentence"] and groups[-1][0] == a:
                groups[-1][1].append(r)
            else:
                groups.append((a, [r]))
        for a, group in groups:
            found = list(WORDING.finditer(group[0]["sentence"])) if a >= 0 else []
            if len(found) != len(group):
                stats["delegation_records_unplaced"] += len(group)
                continue
            spans += [(a + m.start(), a + m.end(), r) for m, r in zip(found, group)]
        for e in edges:
            if e["kind"] != "delegation" or "start" not in e:
                continue
            s, t = e["start"], e["start"] + len(e["surface"])
            hit = next((r for a, b, r in spans if a < t and b > s), None)
            if hit:
                e["what"] = hit["what"] if hit["status"] == "decided" else None
                e["record"] = {"rule": hit["rule"], "run": run, "status": hit["status"], "why": hit["why"]}
                stats["delegation_joined" + ("" if hit["status"] == "decided" else "_undecided")] += 1
    mrecs = recs["mutatis"].get(unit, [])
    if mrecs:
        spans = [(a, b, r) for r, (a, b) in zip(mrecs, _sentence_spans(text, mrecs)) if a >= 0]
        used = set()
        for e in edges:
            if e["kind"] != "mutatis" or "start" not in e:
                continue
            hit = next(((i, r) for i, (a, b, r) in enumerate(spans) if a <= e["start"] < b and i not in used), None)
            if not hit:
                continue
            used.add(hit[0])
            r = hit[1]
            if r["status"] == "decided":
                e["targets"] = [t["uid"] for t in r["targets"] if t.get("uid")]
                if r.get("substitutions"):
                    e["substitutions"] = r["substitutions"]
            e["record"] = {"rule": r["rule"], "run": run, "status": r["status"], "why": r["why"]}
            stats["mutatis_joined" + ("" if r["status"] == "decided" else "_undecided")] += 1
        stats["mutatis_records_unjoined"] += len(spans) - len(used)
