# SPDX-License-Identifier: Apache-2.0
"""Derived relations between terms, each with its provenance.

Rules (DESIGN section 4.4, with the owner rule that no relation is recorded as `equal`): `subset` is closed transitively;
`defined_as` and `includes_by_reference` contribute the subset they imply; `equal` exists only as a derived fact, when the
subset holds in both directions (it takes the weaker of the two statuses); `disjoint` is inherited by subsets of both sides; `overlap` is used
as recorded. RULE-TOP: a person-category term is within 누구든지. PHRASE: a phrase is within its base, unless an explicit
relation between the two exists. ALIAS: an alias is within its base and the base within the alias (two rule edges).

Scope (check C7): every edge has the scope of its relation (a phrase edge: the term's scope); a path holds where all its
edges hold, so its scope is the meet of theirs; an edge whose scope shares no unit with the path so far is not used.
The status of a derived relation is the weakest status on its path. Among several paths the best is chosen by
(weakest status, number of rule-made steps, length); a tie keeps the path found first (edges in file order).

[한국어] 파생 관계(폐포)와 그 근거 경로. 경로의 적용 범위는 각 간선 범위의 교집합이다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import ALL, KNOWN, PERSON_CATS, RANK, TOP, Scopes
from .load import Data


@dataclass(frozen=True)
class Edge:
    a: str
    b: str
    id: str
    status: str
    kind: str                 # sub | dis | ovl
    scope: tuple              # (type, uid)
    mode: str = ""
    rule: bool = False        # made by a rule (ALIAS, PHRASE, RULE-TOP), not a relation row
    strict: bool = False


@dataclass(frozen=True)
class Step:
    src: str
    dst: str
    edge: Edge
    flip: bool = False


@dataclass(frozen=True)
class Path:
    steps: tuple = ()
    scope: tuple = ("all", "*")

    @property
    def ids(self) -> list[str]:
        return [s.edge.id for s in self.steps]

    @property
    def status(self) -> str:
        return max((s.edge.status for s in self.steps), key=lambda s: RANK[s], default="statutory")


def sc(d: dict) -> tuple:
    return (d["type"], d["uid"])


def sd(t: tuple) -> dict:
    return {"type": t[0], "uid": t[1]}


@dataclass
class Derived:
    type: str                 # equal | subset | superset | disjoint | overlap
    path: Path
    mode: str = ""
    edge: Edge | None = None  # the disjoint / overlap edge used


class Closure:
    def __init__(self, data: Data, extra: list[Edge] | None = None) -> None:
        self.data, self.sc = data, data.scopes
        self.terms = data.terms
        self.sub_edges: list[Edge] = []
        self.dis_edges: list[Edge] = []
        self.ovl_edges: list[Edge] = []
        self.blocked = 0                      # edges not used because their scope shared no unit with the path
        self._collect(extra or [])
        self.sub_adj: dict[str, list[Step]] = {t: [] for t in self.terms}
        for e in self.sub_edges:
            self.sub_adj.setdefault(e.a, []).append(Step(e.a, e.b, e))
        self.anc = {t: self._best(t, lambda c: self.sub_adj.get(c, [])) for t in self.terms}
        self.eqp: dict[str, dict[str, Path]] = {t: {t: Path()} for t in self.terms}      # equal = subset both ways
        for a in self.terms:
            for b, p in self.anc[a].items():
                q = self.anc.get(b, {}).get(a)
                if b != a and q is not None:
                    m = self.sc.meet(sd(p.scope), sd(q.scope))
                    if m is not None:
                        self.eqp[a][b] = Path(p.steps + q.steps, sc(m))

    # ---------------------------------------------------------------- edges
    def _collect(self, extra: list[Edge]) -> None:
        rels = self.data.rels
        for t in self.terms.values():
            scope = sc(t.scope_dict)
            if t.kind == "alias" and t.base_term:
                self.sub_edges.append(Edge(t.term_id, t.base_term, "ALIAS:" + t.term_id, "inferred", "sub", scope, rule=True))
                self.sub_edges.append(Edge(t.base_term, t.term_id, "ALIAS:" + t.term_id, "inferred", "sub", scope, rule=True))
            elif t.kind == "phrase" and t.base_term and not any(
                    r.a == t.term_id and r.b == t.base_term and r.status in KNOWN and r.set_type == "subset" for r in rels):
                self.sub_edges.append(Edge(t.term_id, t.base_term, "PHRASE:" + t.term_id, "inferred", "sub", scope, rule=True))
            if t.category in PERSON_CATS and t.term_id != TOP and TOP in self.terms:
                self.sub_edges.append(Edge(t.term_id, TOP, "RULE-TOP", "inferred", "sub", scope, rule=True))
        for r in rels:
            if r.status not in KNOWN or r.a is None or r.b is None:
                continue
            ty = r.set_type
            if ty is None:
                continue
            if ty == "equal":
                continue                                           # refused by check C0; never an edge
            e = Edge(r.a, r.b, r.id, r.status, {"subset": "sub", "disjoint": "dis", "overlap": "ovl"}[ty], sc(r.scope),
                     r.eff_mode if ty in ("disjoint", "overlap") else "", strict=bool(r.strict) and ty == "subset")
            getattr(self, {"sub": "sub_edges", "dis": "dis_edges", "ovl": "ovl_edges"}[e.kind]).append(e)
        for e in extra:
            getattr(self, {"sub": "sub_edges", "dis": "dis_edges", "ovl": "ovl_edges"}[e.kind]).append(e)

    # ---------------------------------------------------------------- paths
    @staticmethod
    def _rank(p: Path, sc_: Scopes) -> tuple:
        return (max((RANK[s.edge.status] for s in p.steps), default=0), sum(1 for s in p.steps if s.edge.rule), len(p.steps))

    def _best(self, x: str, adj) -> dict[str, Path]:
        out: dict[str, Path] = {x: Path()}
        todo = [x]
        while todo:
            cur = todo.pop(0)
            for st in adj(cur):
                m = self.sc.meet(sd(out[cur].scope), sd(st.edge.scope))
                if m is None:
                    self.blocked += 1
                    continue
                p = Path(out[cur].steps + (st,), sc(m))
                if st.dst not in out or self._rank(p, self.sc) < self._rank(out[st.dst], self.sc):
                    out[st.dst] = p
                    todo.append(st.dst)
        return out

    # ---------------------------------------------------------------- relations between two terms
    def is_equal(self, a: str, b: str) -> bool:
        return b in self.eqp.get(a, {})

    def eq_path(self, a: str, b: str) -> Path:
        return self.eqp[a].get(b, Path())

    def related(self, x: str, y: str) -> bool:
        """x equals y, or one contains the other."""
        return self.is_equal(x, y) or y in self.anc[x] or x in self.anc[y]

    def derive(self, a: str, b: str) -> Derived | None:
        """The known relation between a and b, seen from a. Order: equal, subset, superset, disjoint, overlap."""
        if self.is_equal(a, b):
            return Derived("equal", self.eq_path(a, b))
        if b in self.anc[a]:
            return Derived("subset", self.anc[a][b])
        if a in self.anc[b]:
            return Derived("superset", self.anc[b][a])
        for kind, edges, lift in (("disjoint", self.dis_edges, True), ("overlap", self.ovl_edges, False)):
            found = []
            for e in edges:
                for p, q in ((e.a, e.b), (e.b, e.a)):
                    if lift:
                        if p in self.anc[a] and q in self.anc[b]:
                            found.append((self._join([self.anc[a][p], self.anc[b][q]], e), e))
                    elif self.is_equal(a, p) and self.is_equal(b, q):
                        found.append((self._join([self.eq_path(a, p), self.eq_path(b, q)], e), e))
            found = [f for f in found if f[0] is not None]
            if found:
                path, e = min(found, key=lambda f: self._rank(f[0], self.sc))
                return Derived(kind, path, e.mode, e)
        return None

    def _join(self, parts: list[Path], e: Edge) -> Path | None:
        scope = sd(e.scope)
        steps: tuple = ()
        for p in parts:
            scope = self.sc.meet(scope, sd(p.scope))
            if scope is None:
                return None
            steps += p.steps
        return Path(steps + (Step(e.a, e.b, e),), sc(scope))

    # ---------------------------------------------------------------- export
    def pairs(self) -> list[dict]:
        """Every derived pairwise relation, once per unordered pair (subset: from the smaller side)."""
        rows = []
        names = list(self.terms)
        for i, a in enumerate(names):
            for b in names:
                if a == b:
                    continue
                d = self.derive(a, b)
                if d is None or d.type == "superset":
                    continue
                if d.type in ("equal", "disjoint", "overlap") and a > b:
                    continue
                rows.append({"a": a, "b": b, "type": d.type, "mode": d.mode or "at_each_time", "status": d.path.status,
                             "via": d.path.ids, "scope": sd(d.path.scope), "direct": len(d.path.steps) <= 1})
        return rows
