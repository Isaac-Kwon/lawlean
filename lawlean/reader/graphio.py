# SPDX-License-Identifier: Apache-2.0
"""Loading of an adopted graph run for the reader stages (RE1, RE3).

Reads laws.jsonl, units.jsonl, edges.jsonl and the two law.go.kr edge files of one graph run. Nothing is parsed
twice: units.jsonl is scanned once for article metadata and byte spans (article texts are read from the file on
demand), edges.jsonl once for the reference, 준용 and delegation edges.
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator
from lawlean.corpus import parents

ART_RE = re.compile(r"^(L\d+\.A\d+(?:_\d+)?)")
UID_AT = re.compile(rb'^\{"uid": "([^"]+)"')
REF_KINDS = ("ref", "mutatis", "delegation")
PIN_DATE = "2026-12-09"                      # reference date of the corpus pins (analysis run param ``today``)

Progress = Callable[[dict], None]


def art_of(uid: str) -> str | None:
    m = ART_RE.match(uid)
    return m.group(1) if m else None


def law_of(uid: str) -> str:
    return uid.split(".", 1)[0]


def jsonl(path: Path) -> Iterator[dict]:
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def hundreds(done: int, every: int = 50000) -> bool:
    return done % every == 0


@dataclass
class Art:
    uid: str
    law: str
    label: str            # "제5조" or "제5조의2"
    title: str
    deleted: bool
    start: int            # byte span of the article and its sub-units in units.jsonl
    end: int = 0
    tags: tuple = ()


@dataclass
class Edge:
    """One resolved dependency, from the unit ``src`` (in article ``src_art``) to the unit ``dst``."""
    src: str
    dst: str
    kind: str             # ref | mutatis | basis
    via: str
    uncertain: bool = False
    surface: str = ""


@dataclass
class Graph:
    run: Path
    run_id: str
    laws: dict[str, dict] = field(default_factory=dict)
    arts: dict[str, Art] = field(default_factory=dict)
    art_order: list[str] = field(default_factory=list)
    unit_kind: dict[str, str] = field(default_factory=dict)       # only for sub-units that are edge targets
    rev: dict[str, list[Edge]] = field(default_factory=lambda: defaultdict(list))        # target article -> edges
    fwd_basis: dict[str, list[Edge]] = field(default_factory=lambda: defaultdict(list))   # source article -> basis edges
    mutatis: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))     # source article -> edge rows
    deleg: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))       # source article -> delegation edges
    attach: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))      # source article -> 별지 서식 edges
    lawgo: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))       # source article -> 행정규칙/조례 edges
    counts: dict[str, int] = field(default_factory=dict)
    units_path: Path | None = None

    def in_force(self, law_uid: str, today: str = PIN_DATE) -> bool:
        return (self.laws.get(law_uid, {}).get("effective") or "") <= today

    def art_no(self, uid: str) -> str:
        a = self.arts.get(uid)
        return a.label if a else uid


def run_id_of(p: Path) -> str:
    return p.resolve().name


def load_laws(run: Path) -> dict[str, dict]:
    return {d["uid"]: d for d in parents.load_laws(run / "laws.jsonl")}


def article_label(law_title: str, label_ko: str) -> str:
    if law_title and label_ko.startswith(law_title + " "):
        return label_ko[len(law_title) + 1:]
    m = re.search(r"제\d+조(?:의\d+)?$", label_ko)
    return m.group(0) if m else label_ko


def scan_units(g: Graph, progress: Progress | None = None) -> None:
    """Article metadata and the byte span of each article's units (units of one article are contiguous)."""
    path = g.run / "units.jsonl"
    g.units_path = path
    cur: Art | None = None
    pos = 0
    n = 0
    total = 0
    with path.open("rb") as fh:
        for raw in fh:
            n += 1
            m = UID_AT.match(raw)
            a_uid = art_of(m.group(1).decode("utf-8")) if m else None
            if a_uid and (cur is None or cur.uid != a_uid):
                if cur is not None:
                    cur.end = pos
                if b'"kind": "article"' in raw[:400]:
                    d = json.loads(raw)
                    law = g.laws.get(d["law_uid"], {})
                    cur = Art(a_uid, d["law_uid"], article_label(law.get("title", ""), d["label_ko"]),
                              d.get("title") or "", bool(d.get("deleted")), pos, tags=tuple(d.get("tags") or ()))
                    g.arts[a_uid] = cur
                    g.art_order.append(a_uid)
                else:
                    cur = None
            pos += len(raw)
            if progress and n % 100000 == 0:
                progress({"phase": "units", "done": n, "total": 0})
    if cur is not None:
        cur.end = pos
    g.counts["units_lines"] = n
    g.counts["articles"] = len(g.arts)


def read_span(g: Graph, art: Art) -> list[dict]:
    """The article unit and its sub-units, in file order."""
    with g.units_path.open("rb") as fh:
        fh.seek(art.start)
        blob = fh.read(art.end - art.start)
    return [json.loads(x) for x in blob.split(b"\n") if x.strip()]


def scan_edges(g: Graph, progress: Progress | None = None, want: tuple[str, ...] = ("ref", "mutatis", "delegation")) -> None:
    """edges.jsonl and the law.go.kr edge files into the reverse and forward indexes."""
    c = defaultdict(int)
    n = 0
    for e in jsonl(g.run / "edges.jsonl"):
        n += 1
        if progress and n % 100000 == 0:
            progress({"phase": "edges", "done": n, "total": 0})
        k = e["kind"]
        src = e["src"]
        sa = art_of(src)
        if sa is None:
            continue
        if k == "ref" and "ref" in want:
            dst = e.get("dst")
            if not dst:
                c["ref_unresolved"] += 1
                continue
            da = art_of(dst)
            if da is None:
                c["ref_law_level"] += 1
                continue
            if da == sa:
                c["ref_same_article"] += 1
                continue
            via = e.get("via", "")
            kind = "basis" if via.startswith("parent") else "ref"
            ed = Edge(src, dst, kind, via, bool(e.get("ambiguous")), e.get("surface", ""))
            g.rev[da].append(ed)
            if kind == "basis":
                g.fwd_basis[sa].append(ed)
            c["ref_" + kind] += 1
        elif k == "mutatis" and "mutatis" in want:
            g.mutatis[sa].append(e)
            c["mutatis_rows"] += 1
            tg = e.get("targets") or []
            if not tg:
                c["mutatis_no_target"] += 1
            for t in tg:
                ta = art_of(t)
                if ta is None or ta == sa:
                    continue
                g.rev[ta].append(Edge(src, t, "mutatis", "mutatis", (e.get("record") or {}).get("status") != "decided",
                                      e.get("surface", "")))
                c["mutatis_targets"] += 1
        elif k == "attachment" and "attachment" in want:
            g.attach[sa].append(e)
            c["attachment_rows"] += 1
        elif k == "delegation" and "delegation" in want:
            g.deleg[sa].append(e)
            c["delegation_rows"] += 1
    for name in ("edges_lawgo_admrule.jsonl", "edges_lawgo_ordinance.jsonl"):
        p = g.run / name
        if not p.exists():
            continue
        for e in jsonl(p):
            sa = art_of(e["src"])
            if sa:
                g.lawgo[sa].append(e)
                c[e["type"]] += 1
    g.counts.update(c)


def load_graph(run: Path, progress: Progress | None = None, edges: bool = True,
               want: tuple[str, ...] = ("ref", "mutatis", "delegation")) -> Graph:
    run = Path(run).resolve()
    g = Graph(run, run_id_of(run))
    g.laws = load_laws(run)
    if progress:
        progress({"phase": "laws", "done": len(g.laws), "total": len(g.laws)})
    scan_units(g, progress)
    if edges:
        scan_edges(g, progress, want)
    return g


def hub_laws(run_analyses: Path) -> list[dict]:
    p = run_analyses / "analysis" / "hub_laws.csv"
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))
