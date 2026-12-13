# SPDX-License-Identifier: Apache-2.0
"""Q2.2: links between articles in the 02 network (citations, defined terms) against links in sym / Lean."""
from __future__ import annotations

import importlib.util
import re
from collections import Counter, defaultdict

from .grounding import norm
from .q2data import Answers, Corpus, Lean, art, formulas, item_refs, symbols
from .runio import ROOT
from .stagerun import write_jsonl, write_text

RE_PENAL = re.compile(r"처한다|과태료를\s*부과|과징금을\s*부과")


def _overridden():
    spec = importlib.util.spec_from_file_location("conflicts06", ROOT / "scripts" / "06_conflicts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.overridden


def sym_links(a: str, lean: Lean) -> tuple[dict[str, set[str]], set[str]]:
    """article → {target article: symbols or item ids that lead there}, and the names of the symbols used."""
    law = a.split(".")[0]
    vocab = lean.vocab.get(lean.group_of_law.get(law, law), {})
    links: dict[str, set[str]] = defaultdict(set)
    used: set[str] = set()
    for kind, it in lean.items.get(a, ()):
        texts = formulas(kind, it)
        used |= symbols(texts)
        for t in texts:
            if "@" not in t:
                continue
            for full in item_refs(law, t):
                tgt = lean.item_article.get(full) or art(full)
                if tgt:
                    links[tgt].add("@" + full)
        for u in (it.get("violates") or []) + list((it.get("scope") or {}).get("uids") or []
                                                   if isinstance(it.get("scope"), dict) else []):
            if art(u):
                links[art(u)].add("violates" if kind == "sanctions" else "scope")
    frontier = set(used)
    for _ in range(2):   # symbols behind a definition count as used
        more: set[str] = set()
        for n in frontier:
            v = vocab.get(n)
            if v and v.get("def"):
                more |= symbols([str(v["def"])]) - used
        used |= more
        frontier = more
    for n in used:
        src = art((vocab.get(n) or {}).get("src"))
        if src:
            links[src].add(n)
    links.pop(a, None)
    return links, used


def category(a: str, b: str, kinds: set[str], corpus: Corpus, lean: Lean, override: set[str],
             formalized: set[str]) -> str:
    if b not in formalized:
        return "target_not_formalized"
    text = corpus.text(a)
    if RE_PENAL.search(text):
        return "sanction_article"
    if any(e["kind"] == "mutatis" for e in corpus.edges.get(a, ())):
        return "mutatis"
    if b in override:
        return "override_불구하고"
    if a.split(".")[0] != b.split(".")[0]:
        la, lb = a.split(".")[0], b.split(".")[0]
        same_group = lean.group_of_law.get(la, la) == lean.group_of_law.get(lb, lb)
        return "cross_law_same_group" if same_group else "cross_law_other_group"
    return "definition_term_only" if kinds == {"term"} else "same_law_citation"


def run(sr, ans: Answers, corpus: Corpus, lean: Lean) -> dict:
    overridden = _overridden()
    formalized = set(ans.accepted)
    missing, sym_only, st = [], [], Counter()
    outgoing: dict[str, set[str]] = defaultdict(set)
    for a in formalized:
        for e in corpus.edges.get(a, ()):
            if e["kind"] == "ref":
                outgoing[a].add(art(e.get("dst_missing") or e.get("dst")))
    for a in sorted(formalized):
        refs: dict[str, int] = Counter()
        override: set[str] = set()
        by_uid: dict[str, list[dict]] = defaultdict(list)
        for e in corpus.edges.get(a, ()):
            if e["kind"] != "ref":
                continue
            by_uid[e["src"]].append(e)
            b = art(e.get("dst"))
            if b and b != a and not e.get("dst_missing") and b in corpus.article:
                refs[b] += 1
        texts = dict(corpus.units.get(a, ()))
        for uid, es in by_uid.items():
            if "불구하고" in texts.get(uid, ""):
                override |= {art(e.get("dst")) for e in overridden(texts[uid], es)}
        term_targets: dict[str, set[str]] = defaultdict(set)
        for i in corpus.used_terms.get(a, ()):
            t = corpus.terms.get(i)
            if t and t.get("form") != "delegation_fill":
                b = art(t.get("defined_in"))
                if b and b != a:
                    term_targets[b].add(t["term"])
        links, used = sym_links(a, lean)
        used_norm = {norm(n) for n in used}
        net = {b: {"ref"} for b in refs}
        for b, terms in term_targets.items():
            # the term counts as carried over when a symbol of that name is used
            if b in net or not any(norm(t) in used_norm for t in terms):
                net.setdefault(b, set()).add("term")
        st["network_links"] += len(net)
        st["sym_links"] += len(links)
        st["both"] += len(set(net) & set(links))
        for b, kinds in net.items():
            if b in links:
                continue
            cat = category(a, b, kinds, corpus, lean, override, formalized)
            st["missing_in_sym"] += 1
            missing.append({"a": a, "b": b, "kinds": sorted(kinds), "citations": refs.get(b, 0), "category": cat,
                            "terms": sorted(term_targets.get(b, ()))[:5]})
        flat = norm(corpus.text(a))
        for b, via in links.items():
            if b in net or b in term_targets or a in outgoing.get(b, ()):
                continue
            syms = sorted(v for v in via if not v.startswith("@") and v not in ("violates", "scope"))
            cat = ("item_reference_without_citation" if len(syms) < len(via)
                   else "word_in_text_declared_elsewhere" if all(norm(s) in flat for s in syms)
                   else "word_not_in_text")
            st["only_in_sym"] += 1
            sym_only.append({"a": a, "b": b, "via": sorted(via)[:5], "category": cat})
    cats = Counter(r["category"] for r in missing)
    scats = Counter(r["category"] for r in sym_only)
    # rank: formalized targets first, then by citations
    ranked = sorted((r for r in missing if r["category"] != "target_not_formalized"),
                    key=lambda r: (-r["citations"], -len(r["terms"]), r["a"], r["b"]))
    per_article = Counter(r["a"] for r in ranked)
    ranked_sym = sorted((r for r in sym_only if r["category"] != "word_in_text_declared_elsewhere"),
                        key=lambda r: (-len(r["via"]), r["a"], r["b"]))
    write_jsonl(sr.output("missing_in_sym.jsonl", "analysis"), missing)
    write_jsonl(sr.output("only_in_sym.jsonl", "analysis"), sym_only)
    md = ["# Citation network vs sym / Lean (review candidates)", "",
          "Article-to-article links of accepted articles. Network = 02 reference edges and defined-term uses; "
          "sym = @breach/@unlicensed/violates/scope ids and the declaring article of each symbol used.", "",
          ", ".join(f"{k} {v:,}" for k, v in st.items()), "",
          "## In the network, not in sym", "", "| category | links |", "|---|---|"]
    md += [f"| {k} | {v:,} |" for k, v in cats.most_common()]
    md += ["", "### Top 100 (most cited, target formalized)", "", "| article | cites | times | category |", "|---|---|---|---|"]
    md += [f"| {r['a']} | {r['b']} | {r['citations']} | {r['category']} |" for r in ranked[:100]]
    md += ["", "### Articles with the most missing targets", "", "| article | missing |", "|---|---|"]
    md += [f"| {a} | {n} |" for a, n in per_article.most_common(20)]
    md += ["", "## In sym, not in the network", "", "| category | links |", "|---|---|"]
    md += [f"| {k} | {v:,} |" for k, v in scats.most_common()]
    md += ["", "### Top 100 (excluding ordinary reuse of a word)", "", "| article | linked | via | category |", "|---|---|---|---|"]
    md += [f"| {r['a']} | {r['b']} | {', '.join(r['via'])} | {r['category']} |" for r in ranked_sym[:100]]
    write_text(sr.output("mismatch_report.md", "analysis"), md)
    return {"counts": {**st, **{f"missing_{k}": v for k, v in cats.items()},
                       **{f"symonly_{k}": v for k, v in scats.items()}}}
