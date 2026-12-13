# SPDX-License-Identifier: Apache-2.0
"""Pure functions of the lawmap stage: domains, parents, folding, edge aggregation, in-degree bins, findings.

Everything here takes plain data (law dicts, edge dicts) and returns plain data, so it is tested without a run.
Findings are review candidates, not errors.
"""
from __future__ import annotations

import bisect
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Iterator

from . import domains as dm

SCHEMA = "lawlean.lawmap/v1"
SAMPLES = 3
STANDALONE_KINDS = ("헌법", "법률", "대법원규칙", "헌법재판소규칙", "국회규칙", "선거관리위원회규칙", "중앙선거관리위원회규칙",
                    "감사원규칙", "군정법령", "군정법률", "조선총독부법률", "조선총독부법령", "조선총독부제령",
                    "대통령긴급명령")


def is_subordinate(kind: str) -> bool:
    """A decree or ministerial order, which has a statute above it. Court, commission and legacy kinds do not."""
    return kind in ("대통령령", "총리령", "각령") or kind.endswith("부령") or kind.endswith("원령")


# ---------------------------------------------------------------- parents

def lsstmd_parents(doc: dict) -> dict[str, str]:
    """law id -> parent law id from one law.go.kr lsStmd (법령체계도) answer; administrative rules are ignored."""
    out: dict[str, str] = {}

    def law_id(node) -> str | None:
        if isinstance(node, dict) and isinstance(node.get("기본정보"), dict):
            return node["기본정보"].get("법령ID")
        return None

    def walk(node, parent: str | None) -> None:
        if isinstance(node, list):
            for x in node:
                walk(x, parent)
            return
        if not isinstance(node, dict):
            return
        me = law_id(node)
        if me is not None:
            if parent is not None and parent != me:
                out.setdefault(me, parent)
            parent = me
        elif "기본정보" in node:        # an administrative rule: its subtree holds no 법령ID
            return
        for k, v in node.items():
            if k != "기본정보":
                walk(v, parent)

    walk(doc.get("법령체계도", {}).get("상하위법", {}), None)
    return out


def lsstmd_fallback(cache: Path, parentless: list[dict]) -> tuple[dict[str, str], list[dict]]:
    """uid -> parent uid for parentless subordinate laws, and the cache files used (name, sha256)."""
    from .inputs import sha256_file
    found: dict[str, str] = {}
    used: list[dict] = []
    for law in parentless:
        files = sorted(cache.glob(f"L{law['law_id']}-*.json"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
        mine = [p for p in files if p.stem.endswith(f"-{law['mst']}")] or files[-1:]
        for p in mine:
            try:
                par = lsstmd_parents(json.loads(p.read_text(encoding="utf-8"))).get(law["law_id"])
            except (OSError, ValueError):
                continue
            used.append({"file": p.name, "sha256": sha256_file(p)})
            if par:
                found[law["uid"]] = "L" + par
                break
    return found, used


def resolve_parents(laws: list[dict], fallback: dict[str, str]) -> dict[str, tuple[str | None, str]]:
    """uid -> (parent uid or None, how). 'graph' keeps the graph's parent; 'lsStmd' is the cache fallback.
    A parent that is not in the corpus or that would close a cycle is dropped."""
    by = {x["uid"]: x for x in laws}
    parent: dict[str, tuple[str | None, str]] = {}
    for x in laws:
        p, how = x.get("parent_uid"), "graph"
        if not p and x["uid"] in fallback and is_subordinate(x["kind"]):
            p, how = fallback[x["uid"]], "lsStmd"
        if p and (p not in by or p == x["uid"]):
            p = None
        parent[x["uid"]] = (p, how if p else "none")
    for uid in list(parent):                  # cycle guard
        seen, cur = {uid}, parent[uid][0]
        while cur:
            if cur in seen:
                parent[uid] = (None, "none")
                break
            seen.add(cur)
            cur = parent[cur][0]
    return parent


def fold(parent: dict[str, str | None]) -> tuple[dict[str, list[str]], dict[str, str]]:
    """(uid -> direct children sorted, uid -> top ancestor). The top ancestor of a parentless law is itself."""
    kids: dict[str, list[str]] = defaultdict(list)
    for u, p in parent.items():
        if p:
            kids[p].append(u)
    top: dict[str, str] = {}

    def root(u: str) -> str:
        path = []
        while parent.get(u) and u not in top:
            path.append(u)
            u = parent[u]                    # cycles were removed by resolve_parents
        r = top.get(u, u)
        for q in path:
            top[q] = r
        top[u] = r
        return r

    for u in parent:
        root(u)
    return {u: sorted(v) for u, v in kids.items()}, top


# ---------------------------------------------------------------- domains

def assign_domains(laws: list[dict], parent: dict[str, str | None], table: dict[str, dm.Row]) -> dict[str, dict]:
    """uid -> {domain, group, source, rule}. Order: own ministry, parent, family, kind rule, kind stem, unassigned.
    A ministry missing from the table raises UnmappedMinistry."""
    out: dict[str, dict] = {}
    for x in laws:
        mins = x.get("ministries") or []
        if mins:
            m = mins[0]
            if m not in table:
                raise dm.UnmappedMinistry(f"ministry {m!r} of {x['uid']} is not in the domain table")
            r = table[m]
            out[x["uid"]] = {"domain": r.domain, "group": r.current, "source": "ministry", "rule": r.rule}
    kids: dict[str, list[str]] = defaultdict(list)
    for u, p in parent.items():
        if p:
            kids[p].append(u)
    for _ in range(4):                        # parent chains are short; iterate until stable
        for x in laws:
            u = x["uid"]
            if u in out:
                continue
            p = parent.get(u)
            if p and p in out:
                out[u] = {**out[p], "source": "parent", "rule": f"parent:{p}"}
    for x in laws:
        u = x["uid"]
        if u in out:
            continue
        fam = [out[k] for k in kids.get(u, ()) if k in out and out[k]["source"] == "ministry"]
        if fam:
            top = Counter((f["domain"], f["group"]) for f in fam).most_common()
            best = sorted(c for c in top if c[1] == top[0][1])[0][0]
            out[u] = {"domain": best[0], "group": best[1], "source": "family", "rule": "family:majority of subordinates"}
    for x in laws:
        u = x["uid"]
        if u in out:
            continue
        kind = x["kind"]
        for key, domain, why in dm.KIND_RULES:
            if kind.startswith(key):
                out[u] = {"domain": domain, "group": kind, "source": "kind", "rule": f"kind:{key} ({why})"}
                break
        else:
            stem = kind[:-1] if kind.endswith("령") else kind
            try:
                r = dm.map_ministry(stem)
                out[u] = {"domain": r.domain, "group": r.current, "source": "kind", "rule": f"kind-stem:{stem}"}
            except dm.UnmappedMinistry:
                out[u] = {"domain": "unassigned", "group": kind, "source": "unassigned", "rule": "no evidence"}
    return out


# ---------------------------------------------------------------- edges

def aggregate_edges(records: Iterable[dict]) -> tuple[dict[tuple[str, str, str], dict], Counter]:
    """Cross-law ref and deleg records -> {(src law, dst law, kind): {weight, samples}} and what was left out.
    `ref` uses the record's dst unit; `deleg` has only the destination law (the unit pair is [src unit, null])."""
    agg: dict[tuple[str, str, str], dict] = {}
    skipped: Counter = Counter()
    for e in records:
        k = e["kind"]
        src_law = e["src"].split(".", 1)[0]
        if k == "ref":
            dst = e.get("dst")
            if not dst:
                skipped["ref_unresolved"] += 1
                continue
            dst_law, dst_unit, kind = dst.split(".", 1)[0], dst, "ref"
        elif k == "delegation":
            dst_law, dst_unit, kind = e.get("dst_law"), None, "deleg"
            if not dst_law:
                skipped["deleg_no_law"] += 1
                continue
        elif k == "mutatis":
            skipped["mutatis_not_mapped"] += 1
            continue
        else:
            skipped[f"{k}_not_mapped"] += 1
            continue
        if dst_law == src_law:
            skipped[f"{kind}_same_law"] += 1
            continue
        a = agg.setdefault((src_law, dst_law, kind), {"weight": 0, "samples": []})
        a["weight"] += 1
        pair = [e["src"], dst_unit]
        if len(a["samples"]) < SAMPLES and pair not in a["samples"]:
            a["samples"].append(pair)
    return agg, skipped


def basis_edges(parent: dict[str, tuple[str | None, str]]) -> dict[tuple[str, str, str], dict]:
    return {(u, p, "basis"): {"weight": 1, "samples": [[u, p]]} for u, (p, _) in parent.items() if p}


# ---------------------------------------------------------------- bins

def bin_edges(values: Iterable[int], nbins: int = 5) -> list[int]:
    """Lower bounds of the bins: bin 0 holds value 0, the other nbins-1 bins split the positive values into
    equal-count groups; equal values never straddle a bound. Returns strictly increasing bounds starting at 0."""
    pos = sorted(v for v in values if v > 0)
    bounds = [0]
    if not pos:
        return bounds
    k = nbins - 1
    for i in range(k):
        b = pos[(len(pos) * i) // k]
        if b > bounds[-1]:
            bounds.append(b)
    return bounds


def bin_of(v: int, bounds: list[int]) -> int:
    return bisect.bisect_right(bounds, v) - 1


def in_degrees(agg: dict[tuple[str, str, str], dict], kind: str = "ref") -> tuple[Counter, Counter]:
    """(distinct citing laws, summed weight) per destination law for one edge kind."""
    n, w = Counter(), Counter()
    for (s, d, k), a in agg.items():
        if k == kind:
            n[d] += 1
            w[d] += a["weight"]
    return n, w


# ---------------------------------------------------------------- findings

def law_of(unit: str) -> str:
    return unit.split(".", 1)[0]


def count_findings(rows: Iterable[tuple[str, str]]) -> dict[str, dict]:
    """(law uid, class) pairs -> law -> {"total": n, "by": {class: n}}."""
    by: dict[str, Counter] = defaultdict(Counter)
    for law, cls in rows:
        by[law][cls or "none"] += 1
    return {k: {"total": sum(c.values()), "by": dict(sorted(c.items()))} for k, c in by.items()}


def iter_jsonl(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)
