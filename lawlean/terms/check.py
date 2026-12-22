# SPDX-License-Identifier: Apache-2.0
"""Consistency checks C0-C8 of the term layer (DESIGN section 7). A conflict fails the build; a finding is reported.

  C0  structure: no equal record (one subset per direction instead), ids, types, statuses, term references, readings of a disputed row, citations of a doctrinal row
  C1  cycle through a strict subset
  C2  disjoint with subset or equal between the same terms, after inheritance
  C3  disjoint with overlap in the same time mode
  C4  proper overlap with subset or equal
  C5  equal between terms of different category, or between two senses of one homonym
  C6  statutory with source kind reading; evidence not found in the source unit; unit not in the pinned graph
  C7  scope: a derived relation wider than a relation it uses (conflict); a relation whose scope does not include its source unit (finding)
  C8  each reading of a disputed relation is added to the known set and checked alone (a finding, never a build failure)

The checks that compare two relations only count them when their scopes share a unit.

[한국어] 용어 관계의 일관성 점검 C0-C8. 충돌은 빌드를 실패시키고, C8은 보고만 한다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .closure import Closure, Edge, sc, sd
from .load import Data, norm, unit_text, cited_uids
from .model import KINDS, KNOWN, MODES, OPEN, RANK, SET_TYPES, SOURCE_KINDS, STATUSES, TYPES, Finding

NAMES = {
    "C0": "structure", "C1": "strict-subset cycle", "C2": "disjoint vs subset or equal", "C3": "disjoint vs overlap",
    "C4": "overlap vs subset or equal", "C5": "equal across categories or senses", "C6": "source and evidence",
    "C7": "scope", "C8": "readings of disputed relations",
}


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    graph_checked: bool = False
    notes: dict = field(default_factory=dict)

    @property
    def conflicts(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "conflict"]

    def to_json(self) -> dict:
        checks = {}
        for c, name in NAMES.items():
            items = [f.to_json() for f in self.findings if f.check == c]
            checks[c] = {"name": name, "conflicts": sum(1 for i in items if i["severity"] == "conflict"),
                         "findings": sum(1 for i in items if i["severity"] == "finding"), "items": items}
        return {"schema": "lawlean.terms-check/v1", "ok": not self.conflicts, "conflicts": len(self.conflicts),
                "findings": len(self.findings) - len(self.conflicts), "graph_checked": self.graph_checked, "notes": self.notes,
                "checks": checks}


def _meets(cl: Closure, *scopes: tuple) -> bool:
    cur = {"type": "all", "uid": "*"}
    for s in scopes:
        cur = cl.sc.meet(cur, sd(s))
        if cur is None:
            return False
    return True


# ---------------------------------------------------------------- C0
def check_structure(data: Data) -> list[Finding]:
    out, ids = [], set()
    for t in data.terms.values():
        if t.kind not in KINDS:
            out.append(Finding("C0", "conflict", f"term {t.term_id}: unknown kind {t.kind!r}", [t.term_id]))
        if t.base_term and t.base_term not in data.terms:
            out.append(Finding("C0", "conflict", f"term {t.term_id}: unknown base term {t.base_term}", [t.term_id]))
        if t.kind in ("alias", "phrase") and not t.base_term:
            out.append(Finding("C0", "conflict", f"term {t.term_id}: {t.kind} without a base term", [t.term_id]))
    for a in data.anchors:
        for tid in a.term_ids:
            if tid not in data.terms:
                out.append(Finding("C0", "conflict", f"anchor {a.unit_uid}/{a.surface}: unknown term {tid}", [tid]))
    for r in data.rels:
        w = [r.id]
        if r.id in ids:
            out.append(Finding("C0", "conflict", f"duplicate relation id {r.id}", w))
        ids.add(r.id)
        if r.status not in STATUSES:
            out.append(Finding("C0", "conflict", f"{r.id}: unknown status {r.status!r}", w))
        if r.type is not None and r.type not in TYPES:
            out.append(Finding("C0", "conflict", f"{r.id}: unknown type {r.type!r}", w))
        if r.mode is not None and r.mode not in MODES:
            out.append(Finding("C0", "conflict", f"{r.id}: unknown mode {r.mode!r}", w))
        if r.type is None and r.status != "unknown":
            out.append(Finding("C0", "conflict", f"{r.id}: a relation without a type must have status unknown", w))
        for end in (r.a, r.b):
            if end is not None and end not in data.terms:
                out.append(Finding("C0", "conflict", f"{r.id}: unknown term {end}", w))
        if r.type == "equal" or r.implies == "equal" or any(rd.get("type") == "equal" for rd in r.readings):
            out.append(Finding("C0", "conflict", f"{r.id}: no relation is recorded as equal; write one subset record per direction (equal is derived when both hold)", w))
        if r.type in SET_TYPES + ("extended_by_treaty",) and (r.a is None or r.b is None):
            out.append(Finding("C0", "conflict", f"{r.id}: type {r.type} needs both terms", w))
        if r.source.get("kind") not in SOURCE_KINDS:
            out.append(Finding("C0", "conflict", f"{r.id}: unknown source kind {r.source.get('kind')!r}", w))
        if r.status == "doctrinal" and not (r.raw.get("citation") or r.raw.get("citations")):
            out.append(Finding("C0", "conflict", f"{r.id}: doctrinal status needs a checkable citation", w))
        if r.status == "disputed" and len(r.readings) < 2:
            out.append(Finding("C0", "conflict", f"{r.id}: a disputed relation needs two or more readings", w))
        for rd in r.readings:
            for rep in rd.get("reported", []):
                if "unverified" not in rep.lower():
                    out.append(Finding("C0", "conflict", f"{r.id}/{rd.get('id')}: a recalled decision must be marked unverified: {rep[:60]}", w))
        if r.type == "extended_by_treaty":
            floor = data.policy.get("treaty_status")
            if floor in STATUSES and r.status in KNOWN and (floor not in KNOWN or RANK[r.status] < RANK[floor]):
                out.append(Finding("C0", "conflict", f"{r.id}: a treaty extension cannot be stronger than {floor} under the policy", w))
            units = (r.raw.get("treaty") or {}).get("units") or []
            if r.status in KNOWN and not units:
                out.append(Finding("C0", "conflict", f"{r.id}: a treaty extension must point at treaty units (treaty.units)", w))
            for u in units:
                if u not in data.treaty_units:
                    out.append(Finding("C0", "conflict", f"{r.id}: unknown treaty unit {u}", w))
    return out


# ---------------------------------------------------------------- C1-C5 on a closure
def check_closure(cl: Closure) -> list[Finding]:
    out: list[Finding] = []
    names = list(cl.terms)
    # C1: a strict subset a < b whose reverse b <= ... <= a also holds
    for e in cl.sub_edges:
        if e.strict and e.a in cl.anc[e.b] and _meets(cl, e.scope, cl.anc[e.b][e.a].scope):
            out.append(Finding("C1", "conflict", f"strict subset cycle: {e.id} says {e.a} < {e.b}, but {e.b} is within {e.a} via {cl.anc[e.b][e.a].ids}",
                               [e.id] + cl.anc[e.b][e.a].ids))
    # C2: disjoint x|y, but terms below x and y are the same, one in the other, or equal
    for e in cl.dis_edges:
        below_x = [t for t in names if e.a in cl.anc[t]]
        below_y = [t for t in names if e.b in cl.anc[t]]
        done = False
        for a in below_x:
            for b in below_y:
                if done:
                    break
                if cl.related(a, b):
                    pa, pb = cl.anc[a][e.a], cl.anc[b][e.b]
                    rel = cl.eq_path(a, b) if cl.is_equal(a, b) else (cl.anc[a].get(b) or cl.anc[b].get(a))
                    if _meets(cl, e.scope, pa.scope, pb.scope, rel.scope):
                        how = "" if (a, b) == (e.a, e.b) else f" (inherited by {a} and {b})"
                        out.append(Finding("C2", "conflict", f"disjoint vs subset/equal: {e.id} ({e.a} | {e.b}){how}",
                                           [e.id] + pa.ids + pb.ids + rel.ids))
                        done = True
    # C3: disjoint x|y and overlap p~q in the same mode, with p below x and q below y
    for e in cl.dis_edges:
        for o in cl.ovl_edges:
            if e.mode != o.mode:
                continue
            for u, v in ((o.a, o.b), (o.b, o.a)):
                if e.a in cl.anc[u] and e.b in cl.anc[v] and _meets(cl, e.scope, o.scope, cl.anc[u][e.a].scope, cl.anc[v][e.b].scope):
                    out.append(Finding("C3", "conflict", f"disjoint vs overlap: {e.id} ({e.a} | {e.b}, mode {e.mode}) and {o.id} ({o.a} ~ {o.b}, mode {o.mode})",
                                       [e.id, o.id]))
    # C4: a proper overlap between terms one of which contains the other
    for o in cl.ovl_edges:
        if o.mode == "at_each_time" and cl.related(o.a, o.b):
            rel = cl.eq_path(o.a, o.b) if cl.is_equal(o.a, o.b) else (cl.anc[o.a].get(o.b) or cl.anc[o.b].get(o.a))
            if _meets(cl, o.scope, rel.scope):
                out.append(Finding("C4", "conflict", f"overlap vs subset/equal: {o.id} ({o.a} ~ {o.b})", [o.id] + rel.ids))
    return out


def check_equal(cl: Closure) -> list[Finding]:
    """C5 over the equal classes of the closure (rows, definitions, aliases)."""
    out = []
    names = list(cl.terms)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if not cl.is_equal(a, b):
                continue
            ta, tb = cl.terms[a], cl.terms[b]
            ids = cl.eq_path(a, b).ids
            if ta.category != tb.category:
                out.append(Finding("C5", "conflict", f"equal across categories: {a} ({ta.category}) = {b} ({tb.category})", ids))
            if ta.lemma == tb.lemma and ta.sense and tb.sense and ta.sense != tb.sense:
                out.append(Finding("C5", "conflict", f"equal between two senses of one homonym: {a} = {b}", ids))
    return out


# ---------------------------------------------------------------- C6
def check_sources(data: Data, units: dict | None, laws: dict | None) -> list[Finding]:
    out: list[Finding] = []
    for r in data.rels:
        if r.status == "statutory" and r.source.get("kind") == "reading":
            out.append(Finding("C6", "conflict", f"{r.id}: statutory status with source kind reading", [r.id]))
    if units is None:
        return out
    for u in sorted(cited_uids(data)):
        if u not in units:
            out.append(Finding("C6", "conflict", f"unit not in the pinned graph: {u}", [u]))

    def quote(where: str, uid: str, q: str) -> None:
        un = units.get(uid)
        if un and norm(q) not in unit_text(un):
            out.append(Finding("C6", "conflict", f"{where}: quote not in {uid}: {q[:50]}", [where]))
    for r in data.rels:
        quote(r.id, r.source.get("uid", ""), r.evidence)
        for rd in r.readings:
            for s in rd.get("support", []):
                quote(f"{r.id}/{rd.get('id')}", s["uid"], s["quote"])
        for h in r.raw.get("hook", []):
            quote(f"{r.id}/hook", h["uid"], h["quote"])
    for t in data.terms.values():
        un = units.get(t.defined_in)
        if un and t.definition_form in ("main", "abbr", "main_ref", "list_item") and t.surface and t.surface[0] not in norm(un.get("text")):
            out.append(Finding("C6", "conflict", f"term {t.term_id}: surface {t.surface[0]} not in {t.defined_in}", [t.term_id]))
        for lu in (t.scope.split(".")[0],) if t.scope_type in ("law", "family", "unit") else ():
            if laws is not None and lu not in laws:
                out.append(Finding("C6", "conflict", f"term {t.term_id}: unknown law {lu}", [t.term_id]))
    if laws is not None:
        for r in data.rels:
            if r.scope.get("type") in ("law", "family") and r.scope["uid"] not in laws:
                out.append(Finding("C6", "conflict", f"{r.id}: unknown scope law {r.scope['uid']}", [r.id]))
    return out


# ---------------------------------------------------------------- C7
def check_scopes(data: Data, cl: Closure) -> list[Finding]:
    out: list[Finding] = []
    for r in data.rels:
        uid = r.source.get("uid")
        if uid and r.type is not None and not data.scopes.within(uid, r.scope):
            # evidence may come from another law than the one the relation is about, so this is reported, not a conflict
            out.append(Finding("C7", "finding", f"{r.id}: scope {r.scope['type']}:{r.scope['uid']} does not include its source unit {uid} (evidence from another law)", [r.id]))
    for p in cl.pairs():
        # a derived relation is never wider than the relations it uses
        d = cl.derive(p["a"], p["b"])
        for st in (d.path.steps if d else ()):
            if not cl.sc.contains(sd(st.edge.scope), p["scope"]):
                out.append(Finding("C7", "conflict", f"derived {p['a']} {p['type']} {p['b']} is wider than the scope of {st.edge.id}", [st.edge.id]))
    return out


# ---------------------------------------------------------------- C8
def reading_edge(r, rd: dict) -> Edge | None:
    ty = rd.get("type")
    if ty not in SET_TYPES or r.a is None or r.b is None:
        return None
    a, b = (r.b, r.a) if rd.get("direction") == "b_in_a" else (r.a, r.b)
    if ty == "equal":
        return None                                  # an equal reading is refused by C0
    kind = {"subset": "sub", "disjoint": "dis", "overlap": "ovl"}[ty]
    return Edge(a, b, f"{r.id}/{rd['id']}", "inferred", kind, sc(r.scope), (rd.get("mode") or "at_each_time") if ty in ("disjoint", "overlap") else "")


def check_readings(data: Data) -> list[Finding]:
    out: list[Finding] = []
    for r in data.rels:
        if r.status != "disputed":
            continue
        for rd in r.readings:
            e = reading_edge(r, rd)
            if e is None:
                continue
            cl = Closure(data, [e])
            bad = [f for f in check_closure(cl) + check_equal(cl) if e.id in f.ids or e.id in f.message]
            for f in bad:
                out.append(Finding("C8", "finding", f"reading {e.id} conflicts with the known relations: {f.message}", f.ids))
    return out


def run_checks(data: Data, units: dict | None = None, laws: dict | None = None, closure: Closure | None = None) -> Report:
    cl = closure or Closure(data)
    rep = Report(graph_checked=units is not None)
    rep.findings += check_structure(data)
    rep.findings += check_closure(cl)
    rep.findings += check_equal(cl)
    rep.findings += check_sources(data, units, laws)
    rep.findings += check_scopes(data, cl)
    rep.findings += check_readings(data)
    rep.notes = {"relations": len(data.rels), "terms": len(data.terms), "edges_not_used_for_scope": cl.blocked}
    return rep
