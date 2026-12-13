# SPDX-License-Identifier: Apache-2.0
"""Delegation edges of the 02 graph: confirmed by law.go.kr or not, those without a target law, the API's
delegations the graph lacks, and delegation wording in the text with no edge. All are review candidates.

The API side is lsDelegated (places are units of the source law) and the three-way table thdCmpDeleg (places are
articles of the act). An edge is confirmed when the API delegates from the same unit, or else the same article,
to the edge's target law (for ordinances and notices: to an instrument of that class)."""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from lawlean.llmops import lawgo
from lawlean.verify import core

# delegation wording, broader than the extractor's own pattern
RE_PHRASE = re.compile(
    r"(?P<who>대통령령|총리령|[가-힣]{1,15}부령|[가-힣]{1,20}규칙|조례|정관|고시)(?:으로|로|이|가|에서|에)\s*"
    r"(?:따로\s*|별도로\s*|각각\s*|미리\s*)?(?:정하|정한|정할|정함|정해|정하여|위임)")
RE_NOTICE = re.compile(r"(?:장|장관|위원회|처장|청장)(?:이|가)\s*(?:정하여|따로)\s*(?:고시|공고)")
CLASSES = {"ordinance": "ordinance", "admrule": "rule", "rule": "rule", "law_unresolved": "law"}


def target_class(dst: str) -> str:
    return "law" if re.fullmatch(r"L\d+", dst) else CLASSES.get(dst.split(":")[0], "other")


def api_evidence(edges: list[dict]) -> dict[str, list]:
    """source law -> [(article, unit, target, target article, link text, source)] of the API's delegations."""
    out: dict[str, set] = defaultdict(set)
    for e in edges:
        if e["type"] == "delegation" and e["src_article"]:
            out[e["src"]].add((e["src_article"], e.get("src_unit", ""), e["dst"], e["dst_article"],
                               e.get("link", ""), e["source"]))
    return {k: sorted(v) for k, v in out.items()}


def locate(edges: list[dict], text: str) -> list[tuple[int, int]]:
    """Positions of the delegation edges of one unit: their `start`, or (older graphs, edges in text order) where
    the surface is found."""
    out, at = [], 0
    for e in edges:
        if "start" in e:
            out.append((e["start"], e["start"] + len(e["surface"])))
            continue
        i = text.find(e["surface"], at)
        if i < 0:
            i = max(text.find(e["surface"]), 0)
        out.append((i, i + len(e["surface"])))
        at = i + len(e["surface"])
    return out


def no_target_cause(who: str, src: str, info: dict) -> str:
    """Why 02 found no subordinate law for a delegation to a law, from the corpus's titles."""
    me = info["laws"].get(src, {})
    title = lawgo.norm_title(me.get("title", ""))
    base = re.sub(r"시행(?:령|규칙)$", "", title)
    suffix = "시행령" if who == "대통령령" else "시행규칙"
    if who not in ("대통령령", "총리령") and not who.endswith("부령"):
        return "a named rule (법원규칙, 위원회규칙 …): no subordinate law of that kind is linked"
    if base + suffix == title:
        return "the source is itself the subordinate statute of that name"
    if base + suffix in info["titles"]:
        return "the corpus has a law of that title but 02 does not link it as subordinate"
    if info["short_titles"].get(base):
        return "the source title is not the usual stem of its subordinate statute"
    return "no law titled '<source> " + suffix + "' in the corpus"


def check(payload: dict, api: list, info: dict) -> dict:
    """info: {"laws": {uid: law}, "titles": set, "short_titles": {}, "covered": set}"""
    law = payload["law"]
    units = {uid: (text, deleted) for uid, text, deleted in payload["units"]}
    res = {"rows": [], "api_only": [], "phrases": Counter(), "missed": [], "fills": []}
    for uid, found in payload.get("fills", {}).items():
        text = units.get(uid, ("", False))[0]
        for n, (e, (start, end)) in enumerate(zip(found, locate(found, text))):
            res["fills"].append({"src": uid, "start": start, "to": e["to"], "text": core.snippet(text, start, end, 90)})
    by_unit, by_article = defaultdict(set), defaultdict(set)
    for article, unit, dst, *_ in api:
        by_article[article].add(dst)
        if unit:
            by_unit[unit].add(dst)
    covered = law in info["covered"]
    mine: dict[str, list[tuple]] = defaultdict(list)          # article -> [(class, targets)]
    for uid, edges in payload.get("deleg", {}).items():
        text = units.get(uid, ("", False))[0]
        article = core.article_of(uid)
        for n, (e, (start, end)) in enumerate(zip(edges, locate(edges, text))):
            who = e["to"]
            cls = "rule" if who == "정관" else lawgo.delegation_class(who)
            targets = [e["dst_law"]] if e.get("dst_law") else e.get("candidates") or []
            mine[article].append((cls, set(targets)))

            def hits(found: set) -> bool:
                return bool(found & set(targets)) if cls == "law" and targets else \
                    any(target_class(x) == cls for x in found)

            if who == "정관":
                status, sub = "not_comparable", "정관"
            elif cls == "law" and e.get("target_by") == "lawgo":
                # 02 took the target from law.go.kr itself: comparing with the API again would prove nothing
                status, sub = "target_from_api", f"law.go.kr links the {e.get('target_level')}"
            elif cls == "law" and not targets:
                status = "no_target"
                sub = no_target_cause(who, law, info)
            elif not covered:
                status, sub = "not_covered", cls
            elif hits(by_unit.get(uid, set())):
                status, sub = "confirmed", "same unit"
            elif hits(by_article.get(article, set())):
                status, sub = "confirmed", "same article"
            else:
                status = "unconfirmed"
                there = {x for x in by_article.get(article, set()) if target_class(x) == cls}
                sub = ("the API names another law" if there else
                       "the API has other delegations in the article" if by_article.get(article) else
                       "the API has no delegation in the article")
            res["rows"].append({"src": uid, "n": n, "to": who, "cls": "articles" if who == "정관" else cls, "status": status, "sub": sub,
                                "targets": targets, "start": start, "via": e.get("via", ""),
                                "api_has_law": any(target_class(x) == "law" for x in by_article.get(article, ())),
                                "text": core.snippet(text, start, end, 90)})

    seen = set()
    for article, unit, dst, _, link, source in api:
        cls = target_class(dst)
        key = (article, dst if cls == "law" else cls)
        here = mine.get(article, [])
        if key in seen or any(c == cls and (cls != "law" or dst in t) for c, t in here):
            continue
        seen.add(key)
        texts = [(u, t) for u, (t, deleted) in units.items() if core.article_of(u) == article and not deleted]
        place = next((x for x in texts if x[0] == unit), None)
        ordered = ([place] if place else []) + texts
        phrase = next(((u, t, m) for u, t in ordered for m in RE_PHRASE.finditer(t)), None)
        same = [t for c, t in here if c == cls]
        if same and not any(same):
            sub = "edge of this class, but no target law"
        elif same:
            sub = "edge of this class, resolved to another law"
        elif here:
            sub = "edges of other classes only"
        elif not texts:
            sub = "article not in the corpus"
        elif link and not any(link in t for _, t in texts):
            sub = "API link text not in the corpus article"
        elif phrase and not any(f["to"] == phrase[2].group("who") for f in payload.get("fills", {}).get(phrase[0], [])):
            sub = "parser miss: delegation wording with no edge"
        elif phrase:
            sub = "only quoted wording of a parent's delegation"
        else:
            sub = "no delegation wording in the article"
        if phrase:
            where, shown = phrase[0], core.snippet(phrase[1], phrase[2].start(), phrase[2].end(), 90)
        else:
            where, shown = (ordered[0][0], ordered[0][1][:200]) if ordered else (f"{law}.A{article}", "")
        res["api_only"].append({"src": law, "article": article, "dst": dst, "sub": sub, "unit": where,
                                "link": link, "source": source, "text": shown})

    for uid, (text, deleted) in units.items():
        if deleted or not core.article_of(uid):
            continue
        # fills and edges share the unit's text; locate them together, in text order
        edges = payload.get("deleg", {}).get(uid, [])
        fills = payload.get("fills", {}).get(uid, [])
        spans = locate(edges, text)
        taken = [(r["start"], r["start"] + len(f["surface"])) for f, r in
                 zip(fills, [x for x in res["fills"] if x["src"] == uid])]
        for kind, rx in (("instrument", RE_PHRASE), ("notice", RE_NOTICE)):
            for m in rx.finditer(text):
                who = m.groupdict().get("who", "")
                if who.endswith("규칙") and re.search(r"(?:이|같은)\s*(?:시행)?$", text[:m.start("who")]):
                    continue                                    # "이 규칙에서 정하는" delegates nothing
                if any(a < m.end() and b > m.start() for a, b in taken) and \
                        not any(a < m.end() and b > m.start() for a, b in spans):
                    res["phrases"]["quoted"] += 1
                    continue
                res["phrases"][kind] += 1
                if any(a < m.end() and b > m.start() for a, b in spans):
                    res["phrases"][kind + "_covered"] += 1
                    continue
                res["missed"].append({"src": uid, "start": m.start(), "kind": kind, "surface": m.group(0),
                                      "text": core.snippet(text, m.start(), m.end(), 90)})
    return res
