# SPDX-License-Identifier: Apache-2.0
"""Concept closure over the catalog, kept in memory once loaded (the daemon reuses one instance).

Traversal is lawlean.graph.closure.bfs. Phrase filters are applied to the result by a join on the unit text:
a term node is judged by the unit that defines it, a norm/sanction/deeming node by its unit, an article by all
its sub-units. Nodes without a unit (law, sym, base) are dropped when a phrase or unit filter is given.
"""
from __future__ import annotations

from lawlean.graph import closure


class ClosureIndex:
    def __init__(self, con) -> None:
        self.con = con
        self.g = closure.Graph()
        for src, rel, dst in con.execute("SELECT src, rel, dst FROM closure_edges").fetchall():
            self.g.add(src, rel, dst)

    def resolve(self, query: str, group: str | None = None) -> list[str]:
        """A node id as typed, else every node of that name (name_index, no scan of all nodes)."""
        if query in self.g.fwd or query in self.g.back:
            return [query]
        hits = [r[0] for r in self.con.execute("SELECT node FROM name_index WHERE name = ? ORDER BY node",
                                               [query]).fetchall()]
        if group:
            hits = [h for h in hits if group in h or h.startswith("base:")]
        return hits

    def _units(self, nodes: list[str]) -> list[tuple[str, str]]:
        """(node, unit uid) for the nodes that stand for a unit."""
        terms = [n for n in nodes if n.startswith("term:")]
        defined = dict(self.con.execute(
            "SELECT 'term:' || term_id, defined_in FROM terms WHERE 'term:' || term_id IN (SELECT unnest(?))",
            [terms]).fetchall()) if terms else {}
        out = []
        for n in nodes:
            head, sep, rest = n.partition(":")
            if sep and head in ("norm", "sanction", "deem"):
                out.append((n, rest.split("#")[0].split(":")[0]))
            elif n in defined:
                out.append((n, defined[n]))
            elif not sep and "." in n:
                out.append((n, n))
        return out

    def filter_nodes(self, nodes: list[str], include: list[str], exclude: list[str]) -> set[str]:
        pairs = self._units(nodes)
        if not pairs:
            return set()
        having, params = ["true"], [[p[0] for p in pairs], [p[1] for p in pairs]]
        for phrase in include:
            having.append("bool_or(contains(u.text, ?))")
            params.append(phrase)
        for phrase in exclude:
            having.append("NOT bool_or(contains(u.text, ?))")
            params.append(phrase)
        sql = ("WITH n AS (SELECT unnest(?) AS node, unnest(?) AS unit), "
               "j AS (SELECT n.node, u.text FROM n JOIN units u ON u.article = n.unit "
               "      UNION ALL SELECT n.node, u.text FROM n JOIN units u ON u.uid = n.unit "
               "      WHERE u.article IS DISTINCT FROM n.unit) "
               f"SELECT node FROM j u GROUP BY node HAVING {' AND '.join(having)}")
        return {r[0] for r in self.con.execute(sql, params).fetchall()}

    def query(self, item: str, depth: int = 3, rels: list[str] | None = None, include: list[str] | None = None,
              exclude: list[str] | None = None, forward: bool = False, through_laws: bool = False,
              limit: int = 5000, group: str | None = None) -> list[tuple]:
        """[(node, depth, (parent, rel, direction) | None)] in breadth-first order."""
        starts = self.resolve(item, group)
        if not starts:
            return []
        found = closure.bfs(self.g, starts, depth, set(rels) if rels else None, not forward, limit, through_laws)
        if include or exclude:
            keep = self.filter_nodes([n for n, _, _ in found], include or [], exclude or [])
            found = [row for row in found if row[0] in keep]
        return found
