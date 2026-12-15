# SPDX-License-Identifier: Apache-2.0
"""The inter-law network as law.go.kr alone gives it, and its comparison with the 02 graph (PLAN B3.3).

build() reads nothing but the response cache of lawgo.py. reconcile() is the only step that reads our graph.
  nodes  {id, kind, name, mst, ...}: id "L<법령ID>" for laws, "<kind>:<name>" for everything else
  edges  {src, src_article, dst, dst_article, type, source, rel, src_unit, link}: fields are "" when not given;
         src_unit is the place in the source law as a unit id (L…A…P…I…S…), link the text the API links there
  types  delegation, citation, hierarchy (parent -> child), related:<법령간관계>, table, ordinance_link
One-sided rows of the comparison are review candidates, not errors.
"""
from __future__ import annotations

import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.corpus import ids
from lawlean.llmops import lawgo, runs
from lawlean.platform import progress, runfiles

NET_STAGE = "lawgo-network"
REC_STAGE = "lawgo-reconcile"
RE_FILE = re.compile(r"(L\d+)-(\d+)(?:-p(\d+))?\.json")
RE_LAW = re.compile(r"L\d+")
# When set, only these cache files (paths relative to the cache, as a snapshot lists them) are read: the collector
# may be writing into the cache while a run reads it.
ONLY: set[str] | None = None
# When set (law uid -> MST of the corpus version), a law's answers for that version are read rather than the newest
# cached: the cache holds answers for versions newer than the pinned corpus too.
PREFER: dict[str, int] = {}


def _allowed(cache: Path, f: Path) -> bool:
    return ONLY is None or f.relative_to(cache).as_posix() in ONLY


RE_PLACE = re.compile(r"제(\d+)조(?:의(\d+))?(?:제(\d+)항)?(?:제(\d+)호(?:의(\d+))?)?(?:([가-힣])목(?:의(\d+))?)?")


def unit_id(uid: str, position: str) -> str:
    """"제3조제2항제5호" -> "L….A3.P2.I5". 목 past 하 (거, 너, …) have no unit in the repo: the 호 stands."""
    m = RE_PLACE.fullmatch(re.sub(r"\s", "", position or ""))
    if not m:
        return ""
    article, branch, para, item, item_branch, mok, mok_branch = m.groups()
    parts = [("article", int(article), int(branch or 0))]
    if para:
        parts.append(("paragraph", int(para), 0))
    if item:
        parts.append(("item", int(item), int(item_branch or 0)))
    if mok and mok in ids.MOK_ORDER:
        parts.append(("subitem", ids.MOK_ORDER.index(mok) + 1, int(mok_branch or 0)))
    return ids.make_uid(uid.removeprefix("L"), parts)


def law_id(value) -> str:
    return "L" + str(value).strip().zfill(6)


def rows_of(node):
    if isinstance(node, list):
        for v in node:
            yield from rows_of(v)
    elif node is not None:
        yield node


def values_of(doc, key: str):
    """Every value stored under `key`, lists flattened."""
    for d in lawgo.dicts(doc):
        if key in d:
            yield from rows_of(d[key])


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def law_files(cache: Path, target: str) -> dict[str, list[Path]]:
    """uid -> the cached pages of its highest MST."""
    found: dict[str, dict[int, list]] = defaultdict(lambda: defaultdict(list))
    for f in (cache / target).glob("L*.json"):
        if not _allowed(cache, f):
            continue
        m = RE_FILE.fullmatch(f.name)
        if m:
            found[m[1]][int(m[2])].append((int(m[3] or 1), f))
    return {uid: [f for _, f in sorted(v[PREFER.get(uid) if PREFER.get(uid) in v else max(v)])]
            for uid, v in sorted(found.items())}


def list_docs(cache: Path, target: str):
    """Every object of every cached page of a corpus-wide list."""
    for f in sorted((cache / target).glob("all*.json")):
        if not _allowed(cache, f):
            continue
        yield from lawgo.dicts(read(f))


class Network:
    def __init__(self):
        self.nodes: dict[str, dict] = {}
        self.edges: dict[tuple, dict] = {}
        self.by_title: dict[str, str] = {}
        self.by_mst: dict[str, str] = {}
        self.mst_of: dict[str, int] = {}                 # the newest MST seen of a law
        self.titled: dict[str, set] = defaultdict(set)   # title -> every law id of that title

    def version(self, uid: str, mst) -> None:
        if str(mst).isdigit():
            self.by_mst[str(mst)] = uid
            self.mst_of[uid] = max(int(mst), self.mst_of.get(uid, 0))

    def node(self, nid: str, kind: str, name: str = "", **more) -> str:
        n = self.nodes.setdefault(nid, {"id": nid, "kind": kind, "name": "", "in_list": False})
        n["name"] = n["name"] or name
        for k, v in more.items():
            if v:
                n[k] = v
        return nid

    def named(self, kind: str, name: str) -> str:
        return self.node(f"{kind}:{lawgo.norm_title(name)}", kind, name)

    def law_by_name(self, name: str, serial: str = "") -> str:
        """By the serial number (MST) the answer gives, else by title; of laws sharing a title, the newest."""
        uid = self.by_mst.get(serial)
        if not uid:
            title = lawgo.norm_title(name)
            same = self.titled.get(title)
            uid = max(sorted(same), key=lambda u: self.mst_of.get(u, 0)) if same else self.by_title.get(title)
        return uid or self.named("law_unresolved", name)

    def edge(self, src: str, dst: str, kind: str, source: str, src_article: str = "", dst_article: str = "",
             rel: str = "", src_unit: str = "", link: str = "") -> None:
        if src == dst:
            return  # the network is between instruments
        key = (src, src_article, dst, dst_article, kind, source, src_unit, link)
        self.edges.setdefault(key, {"src": src, "src_article": src_article, "dst": dst, "dst_article": dst_article,
                                    "type": kind, "source": source, "rel": rel, "src_unit": src_unit,
                                    "link": link})


def law_list(net: Network, cache: Path) -> None:
    for d in list_docs(cache, "lawList"):
        if d.get("법령ID") and d.get("법령명한글"):
            uid = net.node(law_id(d["법령ID"]), str(d.get("법령구분명", "")), str(d["법령명한글"]),
                           mst=str(d.get("법령일련번호", "")), effective=str(d.get("시행일자", "")),
                           promulgated=str(d.get("공포일자", "")), short=str(d.get("법령약칭명", "") or ""))
            net.nodes[uid]["in_list"] = True
    # short names first, so that a full name wins over another law's short name
    for field in ("short", "name"):
        for uid, n in net.nodes.items():
            if n.get(field):
                net.by_title[lawgo.norm_title(n[field])] = uid
    for uid, n in net.nodes.items():
        net.version(uid, n.get("mst", ""))


def response_names(net: Network, cache: Path) -> None:
    """Names found in the per-law responses, so that laws outside the list still resolve."""
    for target in ("lsDelegated", "lsStmd", "lsRlt"):
        for uid, files in law_files(cache, target).items():
            net.node(uid, "law")
            net.version(uid, RE_FILE.fullmatch(files[0].name)[2])
            for d in (d for f in files for d in lawgo.dicts(read(f))):
                for idk, namek in (("법령ID", "법령명"), ("관련법령ID", "관련법령명"), ("기준법령ID", "기준법령명")):
                    if d.get(idk) and d.get(namek):
                        nid = net.node(law_id(d[idk]), "law", str(d[namek]))
                        net.by_title.setdefault(lawgo.norm_title(str(d[namek])), nid)
                        net.titled[lawgo.norm_title(str(d[namek]))].add(nid)


def from_delegated(net: Network, uid: str, doc: dict) -> None:
    for x in lawgo.delegated_links(doc):
        cites = x["kind"] == "law" and "인용" in x["type"]
        dst = net.law_by_name(x["title"], x["serial"]) if x["kind"] == "law" else net.named(x["kind"], x["title"])
        unit = unit_id(uid, x["position"])
        net.edge(uid, dst, "citation" if cites else "delegation", "lsDelegated", x["article"], x["target_article"],
                 x["type"], unit if article_of(unit) == x["article"] else "", x["link"])


def from_three_way(net: Network, uid: str, doc: dict, target: str) -> None:
    """Act articles beside the decree, rule and notice articles. In the citation table the lower article cites
    the act's; in the delegation table the act's article delegates to the lower one."""
    lower: dict[str, str] = {}
    for d in lawgo.dicts(doc):
        for label in ("시행령", "시행규칙"):
            if d.get(label + "ID") and label not in lower:
                lower[label] = net.node(law_id(d[label + "ID"]), "law", str(d.get(label + "명", "")))

    def add(act_article: str, other: str, article: str) -> None:
        if target == "thdCmpCite":
            net.edge(other, uid, "citation", target, article, act_article)
        else:
            net.edge(uid, other, "delegation", target, act_article, article)

    for row in values_of(doc, "법률조문"):
        if not isinstance(row, dict) or not lawgo.number(row.get("조번호")):
            continue
        act = lawgo.article_no(row["조번호"], row.get("조가지번호"))
        for label in ("시행령", "시행규칙"):
            for x in values_of(row, label + "조문"):
                if isinstance(x, dict) and lawgo.number(x.get("조번호")):
                    other = law_id(x["법령ID"]) if x.get("법령ID") else lower.get(label)
                    if not other and x.get("법령명"):  # the delegation table names the law only
                        other = net.law_by_name(str(x["법령명"]))
                    if other:
                        add(act, other, lawgo.article_no(x["조번호"], x.get("조가지번호")))
        for x in lawgo.dicts(row):
            if x.get("위임행정규칙명"):
                no = x.get("위임행정규칙조번호")
                article = lawgo.article_no(no, x.get("위임행정규칙조가지번호")) if lawgo.number(no) else ""
                add(act, net.named("admrule", str(x["위임행정규칙명"])), article)


def from_hierarchy(net: Network, uid: str, doc: dict) -> None:
    def ident(d: dict) -> str | None:
        info = d["기본정보"] if isinstance(d.get("기본정보"), dict) else d
        if info.get("법령ID"):
            return net.node(law_id(info["법령ID"]), "law", str(info.get("법령명", "")))
        for kind, field in (("admrule", "행정규칙명"), ("ordinance", "자치법규명")):
            if info.get(field):
                return net.named(kind, str(info[field]))
        return None

    def walk(node, parent):
        if isinstance(node, list):
            for v in node:
                walk(v, parent)
        elif isinstance(node, dict):
            me = ident(node)
            if me and parent:
                net.edge(parent, me, "hierarchy", "lsStmd")
            for k, v in node.items():
                if k != "기본정보":
                    walk(v, me or parent)

    for tree in values_of(doc, "상하위법"):
        walk(tree, None)
    for beside in values_of(doc, "관련법령"):
        for label in beside if isinstance(beside, dict) else ():  # "conlaw": statutes listed beside the tree
            for d in rows_of(beside[label]):
                if isinstance(d, dict) and d.get("법령ID"):
                    other = net.node(law_id(d["법령ID"]), "law", str(d.get("법령명", "")))
                    net.edge(uid, other, f"related:{label}", "lsStmd")


def relation(text: str) -> str:
    """"6유형(하위법)" -> "하위법"."""
    m = re.search(r"\(([^()]*)\)\s*$", text)
    return m[1] if m else text


def build_network(cache: Path) -> tuple[Network, dict]:
    cache = Path(cache)
    net = Network()
    law_list(net, cache)
    response_names(net, cache)
    covered = {}
    for target in (*lawgo.TARGETS, *lawgo.ACT_TARGETS):
        files = law_files(cache, target)
        covered[target] = sorted(files)
        for uid, pages in files.items():
            net.node(uid, "law")
            docs = [read(f) for f in pages]
            if target == "lsDelegated":
                from_delegated(net, uid, docs[0])
            elif target in lawgo.ACT_TARGETS:
                from_three_way(net, uid, docs[0], target)
            elif target == "lsStmd":
                from_hierarchy(net, uid, docs[0])
            elif target == "lsRlt":
                for d in lawgo.dicts(docs[0]):
                    if d.get("관련법령ID"):
                        other = net.node(law_id(d["관련법령ID"]), "law", str(d.get("관련법령명", "")))
                        rel = str(d.get("법령간관계", "") or "")
                        net.edge(uid, other, f"related:{relation(rel)}" if rel else "related", target, rel=rel)
            else:
                for n in sorted(lawgo.table_links(docs, {"law_id": uid[1:]})):
                    net.edge(uid, net.node(f"table:{uid}#{n}", "table", f"별표 {n}"), "table", target)
    annexes = False                              # the corpus-wide annex list: asked about every law of the law list
    for d in list_docs(cache, "licbyl"):
        no = str(d.get("별표번호", ""))
        if d.get("별표종류") == "별표" and d.get("관련법령ID") and no.isdigit():
            uid, n = law_id(d["관련법령ID"]), int(no[:4] if len(no) == 6 else no)  # "000403": 별표 4, branch 3
            annexes = True
            net.node(uid, "law")
            net.edge(uid, net.node(f"table:{uid}#{n}", "table", f"별표 {n}"), "table", "licbyl")
    if annexes:
        covered["licbyl"] = sorted(set(covered["licbyl"]) | {u for u, x in net.nodes.items() if x["in_list"]})
    for d in list_docs(cache, "lnkLsOrdJo"):
        if d.get("자치법규명") and d.get("법령ID"):
            src_art, dst_art = (lawgo.article_no(d[k]) if lawgo.number(d.get(k)) else ""
                                for k in ("자치법규조번호", "법령조번호"))
            dst = net.node(law_id(d["법령ID"]), "law", str(d.get("법령명한글", "")))
            net.edge(net.named("ordinance", str(d["자치법규명"])), dst, "ordinance_link", "lnkLsOrdJo",
                     src_art, dst_art)
    return net, covered


def level(e: dict) -> str:
    return "article_pair" if e["src_article"] and e["dst_article"] else "article" if e["src_article"] else "law"


def write_jsonl(path: Path, rows) -> Path:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    return path


def write_json(path: Path, doc) -> Path:
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return path


def _run_dir(run_root: Path, stage: str, to: Path | None) -> Path:
    if to is None:
        return runs.new_run_dir(run_root, stage)
    to.mkdir(parents=True, exist_ok=True)
    return to


def build(cache: Path, run_root: Path, to: Path | None = None) -> Path:
    progress.phase("building the network")
    net, covered = build_network(cache)
    if not net.nodes:
        sys.exit(f"no cached responses in {cache}: run collect first")
    rd = _run_dir(run_root, NET_STAGE, to)
    edges = [net.edges[k] for k in sorted(net.edges)]
    stats = {"nodes": dict(Counter(n["kind"] for n in net.nodes.values())),
             "edges": dict(Counter(f"{e['type']}/{e['source']}/{level(e)}" for e in edges)),
             "laws_covered": {t: len(v) for t, v in covered.items()},
             "law_list": sum(n["in_list"] for n in net.nodes.values())}
    outputs = [write_jsonl(rd / "nodes.jsonl", [net.nodes[k] for k in sorted(net.nodes)]),
               write_jsonl(rd / "edges.jsonl", edges), write_json(rd / "stats.json", stats),
               write_json(rd / "covered.json", covered)]
    from lawlean.graph import lawgo_links                       # imports this module
    read_from, _ = lawgo_links.take_snapshot(Path(cache), ("lawList", *lawgo.TARGETS, *lawgo.ACT_TARGETS,
                                                           "lnkLsOrdJo"), settle=0)
    outputs.append(lawgo_links.write_snapshot(rd / "snapshot.jsonl", read_from))
    manifest = Path(cache) / "manifest.json"
    runs.write_manifest(rd, NET_STAGE, params={"cache": str(cache)}, outputs=outputs,
                        inputs=[{"file": manifest.as_posix(), "sha256": runs.sha256(manifest)}]
                        if manifest.exists() else [])
    print(json.dumps({"run": str(rd), "nodes": len(net.nodes), "edges": len(edges)}, ensure_ascii=False))
    return rd


# ── reconciliation ───────────────────────────────────────────────────────────────────────────────────

def compare_nodes(nodes: list[dict], laws: dict[str, dict]) -> tuple[list[dict], Counter]:
    """Laws by law id: presence, name, version (MST). With no cached law list every referenced law counts.
    Returns the rows that differ and the counts."""
    listed = any(n["in_list"] for n in nodes)
    api = {n["id"]: n for n in nodes if RE_LAW.fullmatch(n["id"]) and (n["in_list"] or not listed)}
    rows, count = [], Counter()
    for uid in sorted(set(api) | set(laws)):
        a, g = api.get(uid), laws.get(uid)
        status = "both" if a and g else "api_only" if a else "graph_only"
        count[status] += 1
        row = {"id": uid, "status": status, "api_name": a["name"] if a else None,
               "graph_name": g["title"] if g else None}
        differs = status != "both"
        if a and g:
            if a["name"] and lawgo.norm_title(a["name"]) != lawgo.norm_title(g["title"]):
                row["name_differs"] = differs = True
                count["name_differs"] += 1
            if a.get("mst") and str(a["mst"]) != str(g["mst"]):
                row.update(version_differs=True, api_mst=str(a["mst"]), graph_mst=str(g["mst"]),
                           api_effective=a.get("effective"), graph_effective=g.get("effective"))
                differs = True
                count["version_differs"] += 1
        if differs:
            rows.append(row)
    return rows, count


def article_of(unit: str) -> str:
    parts = unit.split(".")
    return parts[1][1:] if len(parts) > 1 and parts[1].startswith("A") else ""


def graph_sets(graph: Path) -> tuple[dict, list]:
    """({(type, level): keys}, groups). A group is a law-level delegation whose target the graph leaves open
    among several subordinate laws."""
    sets: dict[tuple, set] = defaultdict(set)
    groups: set[tuple] = set()
    for e in lawgo.jsonl(graph / "edges.jsonl"):
        src, art = e["src"].split(".")[0], article_of(e["src"])
        if e["kind"] == "ref" and e.get("dst"):
            dst, to = e["dst"].split(".")[0], article_of(e["dst"])
            if dst != src:
                sets["citation", "law"].add((src, dst))
                if art:
                    sets["citation", "article"].add((src, art, dst))
                    if to:
                        sets["citation", "article_pair"].add((src, art, dst, to))
        elif e["kind"] == "delegation" and e.get("to") != "정관":  # not an instrument the API links
            cls = lawgo.delegation_class(e.get("to", ""))
            if art:
                sets["delegation", "article"].add((src, art, cls))
            if cls == "law" and e.get("dst_law"):
                sets["delegation", "law"].add((src, e["dst_law"]))
            elif cls == "law" and e.get("candidates"):
                groups.add((src, tuple(sorted(e["candidates"]))))
        elif e["kind"] == "attachment" and str(e.get("surface", "")).startswith("별표"):
            sets["table", "law"].add((src, str(lawgo.number(e.get("table")))))
    with (graph / "law_edges.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["source"] != r["target"]:
                sets["related", "law"].add(tuple(sorted((r["source"], r["target"]))))
                if r["type"] == "subordinate_of":
                    sets["hierarchy", "law"].add((r["source"], r["target"]))  # (child, parent)
    return sets, sorted(groups)


def api_sets(edges) -> dict:
    sets: dict[tuple, set] = defaultdict(set)
    classes = {"law_unresolved": "law", "ordinance": "ordinance", "admrule": "rule", "rule": "rule"}
    for e in edges:
        src, dst, art, to, kind = e["src"], e["dst"], e["src_article"], e["dst_article"], e["type"]
        kind = kind.split(":")[0]
        to_law = bool(RE_LAW.fullmatch(dst))
        laws = to_law and bool(RE_LAW.fullmatch(src))
        if kind == "delegation":
            cls = "law" if to_law else classes.get(dst.split(":")[0])
            if cls and art:
                sets[kind, "article"].add((src, art, cls))
        if kind in ("delegation", "citation") and laws:
            sets[kind, "law"].add((src, dst))
            if kind == "citation" and art:
                sets[kind, "article"].add((src, art, dst))
            if art and to:
                sets[kind, "article_pair"].add((src, art, dst, to))
        elif kind == "related" and laws:
            sets[kind, "law"].add(tuple(sorted((src, dst))))
        elif kind == "hierarchy" and laws:
            sets[kind, "law"].add((dst, src))
        elif kind == "table":
            sets["table", "law"].add((src, dst.rsplit("#", 1)[1]))
    return sets


# the cached target a law must have before a graph-only row about it means anything
NEEDS = {"delegation": "lsDelegated", "citation": "lsDelegated", "table": "licbyl", "hierarchy": "lsStmd",
         "related": "lsRlt"}


def compare_edges(edges, graph: Path, covered: dict) -> list[tuple]:
    """[(type, level, status, key)]."""
    mine, groups = graph_sets(graph)
    api = api_sets(edges)
    have = {t: set(covered.get(t, ())) for t in NEEDS.values()}

    def asked(kind: str, key: tuple) -> bool:
        return any(x in have[NEEDS[kind]] for x in (key if kind == "related" else key[:1]))

    for src, cands in groups:
        found = api.get(("delegation", "law"), set())
        hit = [c for c in cands if (src, c) in found]
        if hit:
            mine["delegation", "law"].update((src, c) for c in hit)
        elif not any((src, c) in mine["delegation", "law"] for c in cands):
            mine["delegation", "law"].add((src, "|".join(cands)))
    # article-to-article: the API gives target articles for few pairs of laws, so graph-only rows stay in those
    paired = {(k, v[0], v[2]) for (k, lv), s in api.items() if lv == "article_pair" for v in s}
    out = []
    for kind, lv in sorted(set(mine) | set(api)):
        a, g = api.get((kind, lv), set()), mine.get((kind, lv), set())
        for key in sorted(a | g):
            if key in a:
                out.append((kind, lv, "both" if key in g else "api_only", key))
            elif asked(kind, key) and (lv != "article_pair" or (kind, key[0], key[2]) in paired):
                out.append((kind, lv, "graph_only", key))
    return out


def relations(edges, graph: Path) -> Counter:
    """(relation, "both" | "api_only") over the related-law edges: does the graph link the pair either way?"""
    linked = graph_sets(graph)[0].get(("related", "law"), set())
    return Counter((e["type"], "both" if tuple(sorted((e["src"], e["dst"]))) in linked else "api_only")
                   for e in edges if e["type"].startswith("related"))


def positions(edges: list[dict]) -> dict:
    """(type, level, key) -> [[src_unit, link]] for the keys the API positions."""
    out: dict[tuple, set] = defaultdict(set)
    for e in edges:
        if e.get("src_unit"):
            for (kind, lv), keys in api_sets([e]).items():
                for key in keys:
                    out[kind, lv, key].add((e["src_unit"], e["link"]))
    return {k: [list(x) for x in sorted(v)] for k, v in out.items()}


# every delegation edge is in exactly one of these
TARGET_ROWS = ("same_unit", "same_article", "no_target_article", "no_target_law", "not_compared_no_api_answer",
               "not_compared_ordinance", "not_compared_rule", "not_compared_articles_of_association")


def graph_targets(edges: list[dict], graph: Path, covered: dict) -> tuple[list[dict], Counter]:
    """The graph's delegation edges, each counted in exactly one of TARGET_ROWS. Those to a law (they name no
    target article) are compared with the articles the API gives: at the same unit, else from elsewhere in the
    same source article; only for source laws with a cached lsDelegated or delegation table."""
    by_unit, by_article = defaultdict(set), defaultdict(set)
    for e in edges:
        if e["type"] == "delegation" and e["dst_article"] and RE_LAW.fullmatch(e["dst"]):
            if e.get("src_unit"):
                by_unit[e["src_unit"], e["dst"]].add(e["dst_article"])
            by_article[e["src"], e["src_article"], e["dst"]].add(e["dst_article"])
    have = set(covered.get("lsDelegated", ())) | set(covered.get("thdCmpDeleg", ()))
    rows, count = [], Counter()
    for e in lawgo.jsonl(graph / "edges.jsonl"):
        if e["kind"] != "delegation":
            continue
        count["graph_delegations"] += 1
        cls = lawgo.delegation_class(e.get("to", ""))
        if e.get("to") == "정관" or cls != "law":
            count["not_compared_articles_of_association" if e.get("to") == "정관" else
                  f"not_compared_{cls}"] += 1
            continue
        src = e["src"].split(".")[0]
        if src not in have:
            count["not_compared_no_api_answer"] += 1
            continue
        targets = [e["dst_law"]] if e.get("dst_law") else e.get("candidates") or []
        if not targets:
            count["no_target_law"] += 1
            continue
        found = {t: by_unit[e["src"], t] for t in targets if (e["src"], t) in by_unit}
        match = "unit"
        if not found:
            art = article_of(e["src"])
            found = {t: by_article[src, art, t] for t in targets if (src, art, t) in by_article}
            match = "article"
        if not found:
            count["no_target_article"] += 1
            continue
        count[f"same_{match}"] += 1
        if not e.get("dst_law"):
            count["of_which_candidates_narrowed"] += 1
        if len(found) == 1 and len(next(iter(found.values()))) == 1:
            count[f"of_which_same_{match}_single_article"] += 1
        rows.append({"src": e["src"], "match": match, "targets": {t: sorted(v) for t, v in sorted(found.items())}})
    return rows, count


def source_level(uid: str, laws: dict) -> str:
    kind = laws[uid].get("kind") if uid in laws else None
    if uid not in laws:
        return "not in graph"
    return "act" if kind in ("법률", "헌법") else "decree" if kind == "대통령령" else "rule"


def show(key: tuple, laws: dict) -> str:
    def one(x: str) -> str:
        return " / ".join(laws[u]["title"] if u in laws else u for u in x.split("|"))
    return " · ".join(one(str(x)) for x in key)


def reconcile(network: Path, graph: Path, units: Path, run_root: Path, sample: int = 5,
              to: Path | None = None, view_path: Path | None = None, board=None) -> Path:
    from lawlean.official_net import reconcile_view            # both import this module
    from lawlean.official_net.common import Board
    board = board or Board("law.go.kr network against the reference graph", plain=True)
    board.step("laws")
    laws = lawgo.laws_of(units)
    nodes = list(lawgo.jsonl(network / "nodes.jsonl"))
    covered = read(network / "covered.json")
    node_rows, node_count = compare_nodes(nodes, laws)
    board.step("links")
    edges = list(lawgo.jsonl(network / "edges.jsonl"))
    rows = compare_edges(edges, graph, covered)
    board.peek([{"type": k, "level": lv, "status": st, "key": " ".join(map(str, key))} for k, lv, st, key in rows[-10:]],
               dict(Counter(st for _, _, st, _ in rows)), force=True)
    board.step("targets")
    where = positions(edges)
    target_rows, targets = graph_targets(edges, graph, covered)
    count = Counter((k, lv, source_level(key[0], laws), st) for k, lv, st, key in rows)
    ordinance = sum(e["type"] == "ordinance_link" for e in edges)

    out = ["# law.go.kr network vs the reference graph", "",
           "One-sided rows are review candidates, not errors.",
           "Graph-only rows are counted only for laws whose API answer is cached; article_pair graph-only rows only",
           "between laws for which the API gives some target article. 02 delegation edges name no target article, so",
           "delegation / article_pair rows are api_only by construction: each is an article link the API adds.", "",
           "## Laws", "", " ".join(f"{k}: {v}." for k, v in sorted(node_count.items()))]
    if not any(n["in_list"] for n in nodes):
        out.append("The law list is not cached: API nodes are the referenced laws only.")
    out += ["", "## Links", "", "| type | level | source law | both | api only | graph only |",
            "|---|---|---|---|---|---|"]
    for k, lv, group in sorted({c[:3] for c in count}):
        out.append(f"| {k} | {lv} | {group} | {count[k, lv, group, 'both']} | {count[k, lv, group, 'api_only']} | "
                   f"{count[k, lv, group, 'graph_only']} |")
    by_relation = relations(edges, graph)
    if by_relation:
        out += ["", "| related-law relation (as directed by the API) | both | api only |", "|---|---|---|"]
        out += [f"| {r} | {by_relation[r, 'both']} | {by_relation[r, 'api_only']} |"
                for r in sorted({r for r, _ in by_relation})]
    out += ["", "## Target articles for the graph's delegations", "",
            "02 delegation edges name no target article. Every edge is in exactly one row. same_unit: the API links",
            "that very unit to articles of the edge's law; same_article: only elsewhere in the source article;",
            "no_target_article: the API gives none; no_target_law: the graph has no law to match. Rows",
            "not_compared_* were never compared: the source law has no cached answer, or the edge is to an ordinance,",
            "to notices or other rules, or to articles of association. So the figures say nothing about those, and a",
            "confirmed row confirms the law, not that the delegation wording was read rightly.", "",
            "| row | edges |", "|---|---|"]
    out += [f"| {k} | {targets[k]} |" for k in TARGET_ROWS]
    out += [f"| total | {targets['graph_delegations']} |", ""]
    out += [f"{k}: {targets[k]}." for k in ("of_which_same_unit_single_article",
                                            "of_which_same_article_single_article",
                                            "of_which_candidates_narrowed")]
    if ordinance:
        out += ["", f"ordinance_link edges (not compared, 02 has no ordinance side): {ordinance}"]
    out += ["", "Covered laws: " + ", ".join(f"{t} {len(v)}" for t, v in covered.items()), "", "## Sample", ""]
    pools: dict[tuple, list] = defaultdict(list)
    for k, lv, st, key in rows:
        if st != "both":
            pools[k, lv, st].append(key)
    rng = random.Random(0)
    for (k, lv, st), keys in sorted(pools.items()):
        out += [f"### {k} / {lv} / {st}", ""]
        out += [f"- {show(key, laws)}" for key in sorted(rng.sample(keys, min(sample, len(keys))))]
        out.append("")

    rd = _run_dir(run_root, REC_STAGE, to)
    diff = [{"type": k, "level": lv, "status": st, "key": list(key),
             **({"api_positions": where[k, lv, key]} if (k, lv, key) in where else {})}
            for k, lv, st, key in rows if st != "both"]
    counts = {"laws": node_count, "target_articles": targets,
              "links": [dict(zip(("type", "level", "source", "status"), c), n=n) for c, n in sorted(count.items())]}
    (rd / "report.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    outputs = [write_jsonl(rd / "nodes_diff.jsonl", node_rows), write_jsonl(rd / "edges_diff.jsonl", diff),
               write_jsonl(rd / "target_articles.jsonl", target_rows),
               write_json(rd / "counts.json", counts), rd / "report.md"]
    board.step("view")
    graph_name = graph_run(graph)
    reconcile_view.write(rd, view_path or rd / "view.json", diff,
                         Counter((k, lv, st) for k, lv, st, _ in rows), sum(st == "both" for _, _, st, _ in rows),
                         node_count, targets, graph_name)
    outputs.append(rd / "rows.jsonl")
    inputs = [network / "nodes.jsonl", network / "edges.jsonl", graph / "edges.jsonl", graph / "law_edges.csv",
              units / "laws.jsonl"]
    runs.write_manifest(rd, REC_STAGE, params={"network": str(network), "graph": str(runfiles.real(graph))}, outputs=outputs,
                        inputs=[{"file": p.as_posix(), "sha256": runs.sha256(p)} for p in map(runfiles.real, inputs)])
    print(json.dumps({"run": str(rd), "laws": dict(node_count), "link_differences": len(diff)}, ensure_ascii=False))
    return rd


def graph_run(graph: Path) -> str:
    """The run id of the graph's edges, else the name of the directory."""
    real = runfiles.real(graph / "edges.jsonl").parent
    return real.name


def run(a) -> int:
    if a.command == "build":
        build(a.cache, a.runs, a.to)
        return 0
    if not a.graph:
        sys.exit("reconcile needs --graph")
    network = a.network or runs.latest_run_dir(a.runs, NET_STAGE)
    if not network:
        sys.exit("no network run: run build first (or pass --network)")
    from lawlean.official_net.common import Board
    with Board("law.go.kr network against the reference graph") as board:
        reconcile(Path(network), Path(a.graph), Path(a.units or a.graph), a.runs, a.sample, a.to, a.view, board)
    return 0
