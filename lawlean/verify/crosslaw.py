# SPDX-License-Identifier: Apache-2.0
"""Cross-law article citations: every article pair that only law.go.kr or only the graph has, classified by rules.

The pairs are those of lawgo_net.compare_edges (citation / article_pair), so the counts agree with `lawgo
reconcile`. A class names the likely cause of the difference; it is a review candidate, not a verdict.
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from lawlean.graph.refs import RE_ALIAS_DECL
from lawlean.llmops import lawgo, lawgo_net
from lawlean.verify import core

RE_SUPPRESS = re.compile(r"(?:별지|별표\s*\d*(?:의\d+)?|같은\s*표|법률|[가-힣]령|규칙|고시|훈령|조약|협정|협약)\s*$")


def api_network(cache: Path, network_run: Path | None = None):
    """(edges, covered, mst): the API's network, built from the response cache (so answers collected since the
    last run are picked up) or read from a lawgo-network run. mst is {law uid: MST of the cached answer}."""
    cache = Path(cache)
    if network_run:
        edges = list(lawgo.jsonl(Path(network_run) / "edges.jsonl"))
        covered = lawgo_net.read(Path(network_run) / "covered.json")
    else:
        net, covered = lawgo_net.build_network(cache)
        edges = [net.edges[k] for k in sorted(net.edges)]
    mst: dict[str, int] = {}
    for target in ("lsDelegated", "thdCmpCite", "thdCmpDeleg"):
        for uid, files in lawgo_net.law_files(cache, target).items():
            mst[uid] = max(mst.get(uid, 0), int(lawgo_net.RE_FILE.fullmatch(files[0].name)[2]))
    return edges, covered, mst


def pair_rows(edges: list[dict], graph_dir: Path, covered: dict) -> list[tuple]:
    """[(status, (src, article, dst, article))] of citation article pairs, status api_only | graph_only | both."""
    return [(status, key) for kind, level, status, key in lawgo_net.compare_edges(edges, graph_dir, covered)
            if kind == "citation" and level == "article_pair"]


def api_evidence(edges: list[dict]) -> dict[tuple, list]:
    """(src, article, dst, article) -> [(source unit, link text, cached target)]."""
    out: dict[tuple, list] = defaultdict(list)
    for e in edges:
        if e["type"] == "citation" and e["src_article"] and e["dst_article"]:
            out[e["src"], e["src_article"], e["dst"], e["dst_article"]].append(
                (e.get("src_unit", ""), e.get("link", ""), e["source"]))
    return out


def ranges(unit_edges: dict[str, list[dict]]) -> list[tuple[str, tuple, tuple]]:
    """[(target law, first article, last article)] of the ranges the graph recorded by their two ends."""
    out = []
    for edges in unit_edges.values():
        ordered = sorted((e for e in edges if e.get("dst")), key=lambda e: e["start"])
        for prev, e in zip(ordered, ordered[1:]):
            a, b = core.article_of(prev["dst"]), core.article_of(e["dst"])
            if e.get("range_end") and a and b and core.law_of(prev["dst"]) == core.law_of(e["dst"]):
                out.append((core.law_of(e["dst"]), core.art_key(a), core.art_key(b)))
    return out


def source_article(payload: dict, article: str) -> list[tuple[str, str]]:
    return [(uid, text) for uid, text, deleted in payload["units"] if core.article_of(uid) == article and not deleted]


class Law:
    """One source law: its aliases and article texts."""

    def __init__(self, payload: dict, titles: dict[str, str]):
        self.p = payload
        self.titles = titles
        self.aliases: dict[str, str] = {}
        for _, text, _ in payload["units"]:
            for m in RE_ALIAS_DECL.finditer(text):
                self.aliases[m.group("short").strip()] = lawgo.norm_title(m.group("full"))
        self.refs = payload["refs"]

    def alias_before(self, text: str, start: int) -> str | None:
        """The declared short name standing right before position `start`, if any."""
        head = text[:start].rstrip()
        for short in sorted(self.aliases, key=len, reverse=True):
            if head.endswith(short):
                return short
        return None

    def alias_points_to(self, short: str, dst: str) -> bool:
        return self.aliases.get(short) == lawgo.norm_title(self.titles.get(dst, ""))


def classify_api_only(law: Law, key: tuple, evidence: list, exists: dict, mst_bad: set) -> dict:
    src, sa, dst, ta = key
    units = source_article(law.p, sa)
    edges = {uid: law.refs.get(uid, []) for uid, _ in units}
    flat = [e for es in edges.values() for e in es]
    out = {"cls": "", "sub": "", "unit": "", "text": ""}

    def done(cls: str, sub: str = "", unit: str = "", text: str = "") -> dict:
        out.update(cls=cls, sub=sub, unit=unit, text=text)
        return out

    positions = {u for u, _, _ in evidence if u}
    if src in mst_bad or dst in mst_bad:
        return done("version", "mst differs")
    if not units:
        return done("version", "source article not in corpus")
    hits = []                                       # (unit, text, match) of the target's number in the source
    rx = core.art_re(ta)
    for uid, text in units:
        hits += [(uid, text, m) for m in rx.finditer(text)]
    hits.sort(key=lambda h: h[0] not in positions)

    def show(h) -> tuple[str, str]:
        return h[0], core.snippet(h[1], h[2].start(), h[2].end())

    def context() -> tuple[str, str]:
        if hits:
            return show(hits[0])
        uid, text = next(((u, t) for u, t in units if u in positions), units[0])
        return uid, text[:200]

    if f"{dst}.A{ta}" not in exists:
        own = f"{src}.A{ta}" in exists
        return done("target_not_in_corpus", "the source law has that number" if own else "", *context())
    key_ta = core.art_key(ta)
    if any(law_ == dst and a < key_ta < b for law_, a, b in ranges(edges)):
        return done("range_expansion", "graph has both ends", *context())
    if not hits:
        for uid, text in units:
            for m in core.RE_TEXT_RANGE.finditer(text):
                a = int(m.group(1)), int(m.group(2) or 0)
                b = int(m.group(3)), int(m.group(4) or 0)
                if a < key_ta < b:
                    return done("range_expansion", "range in text, ends not linked to this law", uid,
                                core.snippet(text, m.start(), m.end()))
        links = [t for _, t, _ in evidence if t]
        if links and not any(t in text for t in links for _, text in units):
            return done("version", "API link text not in the corpus article", *context())
        return done("api_article_not_named", "number not written in the source article", *context())

    missed, wrong, unresolved = [], [], []
    for uid, text, m in hits:
        cov = core.covering(edges[uid], m.start(), m.end())
        if not cov:
            missed.append((uid, text, m))
            continue
        for e in cov:
            if not e.get("dst"):
                unresolved.append((uid, text, m, e))
            elif core.law_of(e["dst"]) != dst:
                wrong.append((uid, text, m, e))
    if unresolved:
        uid, text, m, e = unresolved[0]
        short = law.alias_before(text, e["start"]) or (e.get("law_name") if e.get("law_name") in law.aliases else None)
        if short:
            return done("defined_short_name", "unresolved", *show((uid, text, m)))
        return done("unresolved_name", e["via"].split("+")[0], *show((uid, text, m)))
    if missed:
        uid, text, m = missed[0]
        short = law.alias_before(text, m.start())
        if short and law.alias_points_to(short, dst):
            return done("defined_short_name", "no edge", *show(missed[0]))
        if RE_SUPPRESS.search(text[max(0, m.start() - 12):m.start()]):
            return done("parser_miss", "suppressed by the preceding word", *show(missed[0]))
        return done("parser_miss", "no edge at the mention", *show(missed[0]))
    if wrong:
        uid, text, m, e = wrong[0]
        short = law.alias_before(text, e["start"])
        if short and law.alias_points_to(short, dst):
            return done("defined_short_name", "resolved to another law", *show((uid, text, m)))
        same_name = lawgo.norm_title(law.titles.get(dst, "")) == lawgo.norm_title(
            law.titles.get(core.law_of(e["dst"]), "?"))
        if same_name:
            return done("same_name_law", e["via"], *show((uid, text, m)))
        return done("law_differs", e["via"], *show((uid, text, m)))
    if any(t for _, t, _ in evidence if t) and not any(t in text for _, t, _ in evidence if t for _, text in units):
        return done("version", "API link text not in the corpus article", *context())
    return done("other", "mention linked to this law at another unit", *context())


def classify_graph_only(law: Law, key: tuple, api_by_src: dict, mst_bad: set) -> dict:
    src, sa, dst, ta = key
    units = dict(source_article(law.p, sa))
    pair = [(uid, e) for uid in units for e in law.refs.get(uid, [])
            if e.get("dst") and core.law_of(e["dst"]) == dst and core.article_of(e["dst"]) == ta]
    out = {"cls": "", "sub": "", "unit": "", "text": ""}
    if not pair:
        out.update(cls="other", sub="no edge found")
        return out
    named = [(u, e) for u, e in pair if e["via"].split("+")[0] in ("ext", "same_law")]
    uid, e = named[0] if named else pair[0]
    text = units[uid]
    out.update(unit=uid, text=core.snippet(text, e["start"], e["start"] + len(e["surface"])))
    title = lawgo.norm_title(law.titles.get(dst, ""))
    via, inherited = e["via"].split("+")[0], "+list" in e["via"]
    other = sorted(api_by_src.get((src, sa), {}).get(ta, set()) - {dst})

    def done(cls: str, sub: str = "") -> dict:
        out.update(cls=cls, sub=sub)
        return out

    if src in mst_bad or dst in mst_bad:
        return done("version", "mst differs")
    if other:
        return done("api_other_law", via + ("+list" if inherited else ""))
    name = lawgo.norm_title(e.get("law_name") or "")
    if via in ("ext", "same_law") and name:
        if name != title:
            return done("name_variant", via)
        return done("api_omission", "list inherits a named law" if inherited else
                    "law named in the text" if via == "ext" else "같은 법")
    if via == "parent":
        if re.search(r"「[^」]+」\s*(?:\([^()]*\)\s*)?\(이하\s*[\"“]법[\"”]", "".join(t for _, t, _ in law.p["units"])):
            return done("api_omission", "법 is a declared short name")
        return done("api_omission", "법/영 of a subordinate statute")
    if inherited:
        return done("api_omission", "list inherits a law")
    return done("api_omission", via)


def classify(payload: dict, titles: dict, items: list, exists: dict, mst_bad: set, api_by_src: dict) -> list[dict]:
    """items: [(status, key, evidence)] of one source law."""
    law = Law(payload, titles)
    rows = []
    for status, key, evidence in items:
        r = (classify_api_only(law, key, evidence, exists, mst_bad) if status == "api_only"
             else classify_graph_only(law, key, api_by_src, mst_bad))
        rows.append({"status": status, "key": list(key), **r})
    return rows
