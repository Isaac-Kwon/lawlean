# SPDX-License-Identifier: Apache-2.0
"""Read the data files of the term layer, apply the policy, and read the units a quote must be found in."""
from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .model import Anchor, Relation, Scopes, Term

DEFAULT_DIR = Path(__file__).resolve().parents[2] / "vocab" / "terms"
FILES = ("terms.tsv", "relations.jsonl", "anchors.tsv", "families.tsv", "treaty_units.tsv", "policy.json")
DEFAULT_POLICY = {
    "schema": "lawlean.terms-policy/v1",
    "inferred_outcome": "provisional",      # provisional: an outcome that rests on an inferred relation is provisional; explained: not
    "inferred_review_queue": True,          # a provisional outcome stays in the review queue
    "treaty_status": "inferred",            # status forced on every extended_by_treaty row (None keeps the file's value)
    "status_overrides": {},                 # relation id -> status; empty: every relation keeps its status as seeded
    "sibling_outlier": "hint",              # hint | off
    "default_sense": {},                    # lemma -> term sense used when the survey sees the bare word as a holder
    "derived_lean": "all",                  # all | none: derived relations written as theorems
}
TERM_FIELDS = ("term_id", "surface", "lemma", "sense", "kind", "category", "relative_to", "scope_type", "scope", "scope_law", "force_at_pin",
               "base_term", "restrictor", "defined_in", "definition_form", "survey_lex", "survey_family", "base_symbol", "gloss_en", "note", "origin")


def norm(s: str | None) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


@dataclass
class Data:
    terms: dict[str, Term]
    rels: list[Relation]
    anchors: list[Anchor]
    families: dict[str, str]
    policy: dict
    treaty_units: dict[str, dict] = field(default_factory=dict)   # unit uid (T<serial>.A<article>...) -> row of treaty_units.tsv
    dir: Path | None = None
    policy_notes: list = field(default_factory=list)       # what the policy changed, for the report

    @property
    def scopes(self) -> Scopes:
        return Scopes(self.families)

    def rel(self, rid: str) -> Relation | None:
        return next((r for r in self.rels if r.id == rid), None)


def _tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def read_terms(path: Path) -> dict[str, Term]:
    out: dict[str, Term] = {}
    for row in _tsv(path):
        d = {k: (row.get(k) or "") for k in TERM_FIELDS}
        d["surface"] = tuple(s for s in d["surface"].split("|") if s)
        t = Term(**d)
        if t.term_id in out:
            raise ValueError(f"duplicate term id: {t.term_id}")
        out[t.term_id] = t
    return out


def relation_from(d: dict) -> Relation:
    return Relation(id=d["id"], type=d.get("type"), a=d.get("a"), b=d.get("b"), status=d["status"], mode=d.get("mode"),
                    scope=d.get("scope") or {"type": "all", "uid": "*"}, source=d.get("source") or {}, evidence=d.get("evidence") or "",
                    strict=d.get("strict"), implies=d.get("implies"), modifier=d.get("modifier"), readings=d.get("readings") or [],
                    note=d.get("note") or "", group=d.get("group") or "", raw=d)


def read_relations(path: Path) -> list[Relation]:
    with path.open(encoding="utf-8") as fh:
        return [relation_from(json.loads(l)) for l in fh if l.strip()]


def read_anchors(path: Path) -> list[Anchor]:
    return [Anchor(r["unit_uid"], r["surface"], tuple(t for t in r["term_ids"].split("|") if t), r.get("note") or "") for r in _tsv(path)]


def read_families(path: Path) -> dict[str, str]:
    return {r["law_uid"]: r["root_uid"] for r in _tsv(path)}


def read_policy(path: Path | None) -> dict:
    p = dict(DEFAULT_POLICY)
    if path and path.exists():
        p.update(json.loads(path.read_text(encoding="utf-8")))
    return p


def apply_policy(rels: list[Relation], policy: dict) -> list[str]:
    """Set the status the policy asks for; the status of the file is kept in `status_seeded`. Returns what changed."""
    notes = []
    want = policy.get("treaty_status")
    for r in rels:
        new = (policy.get("status_overrides") or {}).get(r.id)
        if new is None and r.type == "extended_by_treaty" and want:
            new = want
        if new and new != r.status:
            r.status_seeded, r.status = r.status, new
            notes.append(f"{r.id}: {r.status_seeded} -> {new}")
    return notes


def load_data(directory: Path | None = None, apply_pol: bool = True) -> Data:
    d = Path(directory or DEFAULT_DIR)
    policy = read_policy(d / "policy.json")
    rels = read_relations(d / "relations.jsonl")
    data = Data(read_terms(d / "terms.tsv"), rels, read_anchors(d / "anchors.tsv") if (d / "anchors.tsv").exists() else [],
                read_families(d / "families.tsv") if (d / "families.tsv").exists() else {}, policy,
                {r["unit_uid"]: r for r in _tsv(d / "treaty_units.tsv")} if (d / "treaty_units.tsv").exists() else {}, d)
    if apply_pol:
        data.policy_notes = apply_policy(rels, policy)
    return data


def input_files(directory: Path | None = None) -> list[Path]:
    d = Path(directory or DEFAULT_DIR)
    return [d / f for f in FILES if (d / f).exists()]


# ---------------------------------------------------------------- graph: units and laws

def cited_uids(data: Data) -> set[str]:
    """Every unit uid the data cites: definitions, scopes, sources, reading support, hooks, anchors."""
    us: set[str] = set()
    for t in data.terms.values():
        if t.defined_in:
            us.add(t.defined_in)
        if t.scope_type == "unit":
            us.add(t.scope)
    for r in data.rels:
        if r.source.get("uid"):
            us.add(r.source["uid"])
        if r.scope.get("type") == "unit":
            us.add(r.scope["uid"])
        for rd in r.readings:
            us.update(s["uid"] for s in rd.get("support", []))
        us.update(h["uid"] for h in r.raw.get("hook", []))
    us.update(a.unit_uid for a in data.anchors)
    return us


def read_laws(graph: Path) -> dict[str, dict]:
    laws = {}
    with (graph / "laws.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                d = json.loads(line)
                laws[d["uid"]] = d
    return laws


def read_units(graph: Path, uids: set[str]) -> dict[str, dict]:
    """The records of the wanted uids from units.jsonl (a quick prefix test before parsing a line)."""
    units: dict[str, dict] = {}
    with (graph / "units.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            i = line.find('"', 9)
            if i > 0 and line[9:i] in uids:
                d = json.loads(line)
                if d.get("uid") in uids:
                    units[d["uid"]] = d
    return units


def unit_text(u: dict) -> str:
    return norm(u.get("text")) + " " + norm(u.get("title"))


def force_of(uid: str, laws: dict, pinned_at: str) -> str | None:
    l = laws.get(uid.split(".")[0])
    if not l:
        return None
    return "in_force" if (l.get("effective") or "") <= pinned_at else "not_yet_in_force"


def stamp_sources(data: Data, laws: dict, pinned_at: str) -> None:
    """Fill source.law and source.force_at_pin from the graph's laws (the data file may leave them stale)."""
    for r in data.rels:
        lu = (r.source.get("uid") or "").split(".")[0]
        if lu in laws:
            r.source["law"] = laws[lu]["title"]
            r.source["force_at_pin"] = force_of(r.source["uid"], laws, pinned_at)
