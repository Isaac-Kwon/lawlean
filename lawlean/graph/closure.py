# SPDX-License-Identifier: Apache-2.0
"""Concept closure: everything linked to one item, transitively (scripts/18_closure.py).

A typed graph over the reference graph (02), the base vocabulary (vocab/) and a sym run (13):

  node                     example
  law                      L011357
  unit (조·항·호·목)        L011357.A15.P1
  term:LAW#TERM            term:L011357#개인정보           (02 terms.jsonl)
  sym:GROUP:NAME           sym:L011357:개인정보처리자        (vocabulary of a sym run, per law group)
  base:NAME                base:사람                        (vocab/base_terms.resolved.jsonl)
  norm:UID / sanction:UID / deem:UID                         (sym run)

  relation      from → to
  in            unit → enclosing unit → law (followed forward only)
  refs          unit → unit / law                 delegates   unit → subordinate law
  defines       unit → term                       uses_term   unit → term
  declared_at   sym → unit                        def_uses    sym → sym (body of a def)
  isa           sym/base → base (genus)           same_as     sym → base / term with the same name
  at            norm/sanction/deem → unit
  subject cond act exempt alt   norm → sym        punishes    sanction → norm (@breach/@unlicensed)
  trigger       sanction → sym / sanction         deems       deem → sym ("as") ; who: deem → sym

Every relation is followed in both directions by default except `in` (forward only), so the closure of a term
reaches the units that use it, the norms whose condition mentions it, the sanctions for those norms, and so on.
`Lawlean.Check.closure` (lean/Lawlean/Check.lean) is the same breadth-first search in Lean.

한 항목(용어·조문·행위자·행위)에서 이어지는 모든 개념을 관계 종류를 따라 너비 우선으로 모은다.
"""
from __future__ import annotations

import json
from collections import defaultdict, deque
from pathlib import Path

from lawlean.lean import defects

FORWARD_ONLY = {"in"}


class Graph:
    def __init__(self) -> None:
        self.fwd: dict[str, list] = defaultdict(list)
        self.back: dict[str, list] = defaultdict(list)
        self.labels: dict[str, str] = {}
        self.law_titles: dict[str, str] = {}

    def add(self, a: str, rel: str, b: str) -> None:
        if not a or not b or a == b:
            return
        self.fwd[a].append((rel, b))
        if rel not in FORWARD_ONLY:
            self.back[b].append((rel, a))

    def neighbours(self, x: str, rels=None, back=True):
        for rel, y in self.fwd.get(x, ()):
            if not rels or rel in rels:
                yield rel, y, "→"
        if "." in x and not x.startswith(("term:", "sym:", "base:", "norm:", "sanction:", "deem:")) and (not rels or "in" in rels):
            yield "in", x.rsplit(".", 1)[0], "→"           # virtual: unit → enclosing unit / law
        if back:
            for rel, y in self.back.get(x, ()):
                if not rels or rel in rels:
                    yield rel, y, "←"

    def label(self, x: str) -> str:
        if x in self.labels:
            return self.labels[x]
        core = x.split(":", 1)[1] if ":" in x and not x[0] == "L" else x
        law = core.split(":")[0].split("#")[0].split(".")[0]
        t = self.law_titles.get(law, "")
        return t


def is_law(x: str) -> bool:
    return x[:1] == "L" and "." not in x and ":" not in x


def bfs(g: Graph, starts: list[str], depth: int = 3, rels=None, back: bool = True, limit: int = 5000,
        through_laws: bool = False):
    """[(node, depth, (parent, rel, dir) | None)] in breadth-first order. A whole law is a hub (every unit citing
    it); it is reported but not expanded unless it is a start node or `through_laws`."""
    seen = {s: (0, None) for s in starts}
    order = [(s, 0, None) for s in starts]
    q = deque((s, 0) for s in starts)
    while q and len(order) < limit:
        x, d = q.popleft()
        if d >= depth or (d > 0 and is_law(x) and not through_laws):
            continue
        for rel, y, dr in g.neighbours(x, rels, back):
            if y in seen:
                continue
            seen[y] = (d + 1, (x, rel, dr))
            order.append((y, d + 1, (x, rel, dr)))
            q.append((y, d + 1))
            if len(order) >= limit:
                break
    return order


def build(out: Path | None = None, run: Path | None = None, base: Path | None = None, say=print) -> Graph:
    g = Graph()
    graph = defects.load_graph(out, say) if out else None
    if graph:
        for law, m in graph.laws.items():
            g.law_titles[law] = m.get("title", "")
        for law, es in graph.edges_by_law.items():
            for e in es:
                if e["kind"] == "ref" and e.get("dst"):
                    g.add(e["src"], "refs", e.get("dst_missing") or e["dst"])
                elif e["kind"] == "delegation" and e.get("dst_law"):
                    g.add(e["src"], "delegates", e["dst_law"])
        for law, ts in graph.terms_by_law.items():
            for t in ts:
                g.add(t["defined_in"], "defines", "term:" + t["id"])
        up = out / "term_uses.jsonl"
        if up.exists():
            for ln in up.open(encoding="utf-8"):
                u = json.loads(ln)
                g.add(u["src"], "uses_term", "term:" + u["term_id"])
    base = base or Path(__file__).resolve().parents[2] / "vocab" / "base_terms.resolved.jsonl"
    base_names = set()
    if base.exists():
        for ln in base.open(encoding="utf-8"):
            b = json.loads(ln)
            base_names.add(b["name"])
            for p in b.get("parents") or []:
                g.add("base:" + b["name"], "isa", "base:" + p)
            if b.get("src"):
                g.add("base:" + b["name"], "declared_at", b["src"])
            if b.get("gloss"):
                g.labels["base:" + b["name"]] = b["gloss"]
    if run:
        parent_of = (lambda law: graph.laws.get(law, {}).get("parent_uid")) if graph else None
        docs = defects.load_sym(run, parent_of, say)
        term_names = defaultdict(set)
        if graph:
            for law, ts in graph.terms_by_law.items():
                for t in ts:
                    term_names[(law, t["term"])].add("term:" + t["id"])
        for grp, doc in docs.items():
            S = lambda n: f"sym:{grp}:{n}"  # noqa: E731
            for v in doc.get("vocab") or []:
                nm = v["name"]
                if v.get("src"):
                    g.add(S(nm), "declared_at", v["src"])
                if v.get("gloss") or v.get("phrase") or v.get("def"):
                    g.labels[S(nm)] = v.get("gloss") or v.get("phrase") or v.get("def")
                if nm in base_names:
                    g.add(S(nm), "same_as", "base:" + nm)
                for p in v.get("parents") or []:
                    g.add(S(nm), "isa", "base:" + p)
                for law in {grp, defects.law_of(v.get("src") or grp)}:
                    for t in term_names.get((law, nm), ()):
                        g.add(S(nm), "same_as", t)
                if v.get("kind") == "def" and v.get("def"):
                    try:
                        for a in defects._atoms(defects.propfm.parse(v["def"])):
                            if a[1] not in defects.CORE_ROLES:
                                g.add(S(nm), "def_uses", S(a[1]))
                    except Exception:   # noqa: BLE001 — a bad def only loses its edges
                        pass
            for n in doc.get("norms") or []:
                law = defects.law_of(n.get("src") or grp)
                nid = "norm:" + defects._full_uid(n["id"], law)
                g.labels[nid] = f"{n.get('kind')} · {n.get('subject', '')} ⇒ {n.get('act', '')}"[:160]
                g.add(nid, "at", n.get("src"))
                for fld in ("subject", "cond", "act", "exempt", "alt"):
                    try:
                        tree = defects.propfm.parse(n.get(fld))
                    except Exception:   # noqa: BLE001
                        continue
                    for a in defects._atoms(tree) if tree else []:
                        if a[1] not in defects.CORE_ROLES:
                            g.add(nid, fld, S(a[1]))
            for s in doc.get("sanctions") or []:
                law = defects.law_of(s.get("src") or grp)
                sid = "sanction:" + defects._full_uid(s["id"], law)
                g.labels[sid] = f"{s.get('sort')} · {s.get('trigger', '')}"[:160]
                g.add(sid, "at", s.get("src"))
                for u in s.get("violates") or []:
                    g.add(sid, "refs", u)
                try:
                    tree = defects.propfm.parse(s.get("trigger"))
                except Exception:   # noqa: BLE001
                    tree = None
                for a in defects._atoms(tree) if tree else []:
                    if a[1] not in defects.CORE_ROLES:
                        g.add(sid, "trigger", S(a[1]))
                for _, kind, ref, _ in defects._refs(tree) if tree else []:
                    tgt = defects._full_uid(ref, law)
                    g.add(sid, "trigger" if kind == "trigger" else "punishes", ("sanction:" if kind == "trigger" else "norm:") + tgt)
            for d in doc.get("deemings") or []:
                law = defects.law_of(d.get("src") or grp)
                did = "deem:" + defects._full_uid(d.get("id", "?"), law)
                g.add(did, "at", d.get("src"))
                if d.get("as"):
                    g.add(did, "deems", S(d["as"]))
                try:
                    tree = defects.propfm.parse(d.get("who"))
                except Exception:   # noqa: BLE001
                    tree = None
                for a in defects._atoms(tree) if tree else []:
                    g.add(did, "who", S(a[1]))
    return g


def resolve(g: Graph, query: str, group: str | None = None) -> list[str]:
    """A node id as typed, or every node whose name part equals `query` (term, sym, base)."""
    if query in g.fwd or query in g.back:
        return [query]
    hits = []
    for x in set(g.fwd) | set(g.back):
        if x.startswith("term:") and x.split("#", 1)[-1] == query:
            hits.append(x)
        elif x.startswith("sym:") and x.rsplit(":", 1)[-1] == query:
            hits.append(x)
        elif x == "base:" + query:
            hits.append(x)
    if group:
        hits = [h for h in hits if group in h or h.startswith("base:")]
    return sorted(hits)
