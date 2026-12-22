#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 2: name and reference graph (rule-based, no LLM).

Input: output of 01_enumerate.py (laws.jsonl, parsed/).
Output (same directory):
  edges.jsonl            unit → unit references (ref / delegation / mutatis), with resolution and ambiguity flags;
                         kind "nonref" = reference-like text that cites no unit here (annex row, treaty article,
                         tariff heading, 부칙 article, quoted replacement wording, table layout, amending act), with
                         `cause`; kept for lineage, outside the reference graph. Kind "buchik_ref" = a citation of a
                         부칙 article by act number ("법률 제N호 X법 일부개정법률 부칙 제M조", SP1b); dst is
                         L{id}.B{공포번호}.A{조} (lawlean/corpus/buchik.py), not a unit of the statute. A ref repaired by a drafting
                         convention carries extra.repair (lawlean/graph/repair.py).
  delegation_fills.jsonl delegation wording a subordinate statute repeats from its parent (not a delegation)
  terms.jsonl            defined terms (definition unit, scope, borrowed from another law?)
  term_uses.jsonl        units using a defined term
  law_edges.csv, law_nodes.csv   law → law aggregates (Gephi/Neo4j)
  law_order.json         law-level formalization order (SCC groups, dependencies first)
  article_order/{uid}.json   article order inside each law
  edges_lawgo_admrule.jsonl  with --lawgo-cache: admin-rule delegations law.go.kr lists (own source)
  edges_lawgo_ordinance.jsonl with --lawgo-cache: ordinances law.go.kr lists for a delegating unit (own source)
  lawgo_snapshot.jsonl   with --lawgo-cache: the cached answers read (path, size, sha256); verify_refs reads the same
  unresolved_names.json  unresolved 「법령명」 counts (renamed/repealed laws → alias table)
  graph_report.json
Usage:
  python scripts/02_build_graph.py --out out [--aliases aliases.json]   # {"old name": "law id" or "full title"}
  python scripts/02_build_graph.py --out out --overlay DIR   # DIR/kr/<dir>/<kind>.md replaces the pinned law of the
                                                              # same 법령ID (in-force texts, F7.2); OUT is changed in place
A manifest.json is written to OUT (inputs with hashes, command, overlay files, outputs).
  python scripts/02_build_graph.py --out out --lawgo-cache <data>/collection/lawgo-api --admrule <data>/admrule-kr
         --ordinance <data>/ordinance-kr [--snapshot FILE] [--rule-records <extract_rules run>]
With --lawgo-cache, law.go.kr's own delegation links (read from the cache, never fetched) link renamed decrees to
their act and name the targets the text leaves open; every such value is marked `*_by: "lawgo"`. With
--rule-records, rule-made records of an extract_rules run that belong to the graph are joined to its edges: the
subject a delegation hands over (`what`) and the provisions a 준용 applies (`targets`). Progress shows as bars on a
terminal and as plain lines otherwise (-q, -v, --no-tui).
--workers N runs the per-law relation-map loop and the law.go.kr body reads in N processes (0 = min(8, CPUs), 1 = serial);
the outputs are byte-identical for any N, and -v/-vv lines of that loop are not shown when N > 1.

[한국어]
2단계: 이름·참조 관계도 구축 (규칙 기반, LLM 불필요).

입력: 01_enumerate.py 의 출력 디렉터리 (laws.jsonl, parsed/)
출력 (같은 디렉터리):
  edges.jsonl          단위→단위 참조 (ref / delegation / mutatis), 해소 여부·애매 플래그 포함
  terms.jsonl          정의어 (정의 조문, 적용 범위, 다른 법 차용 여부)
  term_uses.jsonl      단위가 사용하는 정의어 (같은 법령 안, 적용 범위 고려)
  law_edges.csv        법령→법령 집계 (Gephi/Neo4j 가져오기용)
  law_nodes.csv
  law_order.json       법령 단위 형식화 순서 (SCC 묶음, 의존 대상 먼저)
  article_order/{uid}.json  법령 내부 조문 형식화 순서
  unresolved_names.json     해소 못 한 「법령명」 빈도 (개명/폐지 법령 → 별칭표 보강용)
  graph_report.json

사용:
  python scripts/02_build_graph.py --out out
  python scripts/02_build_graph.py --out out --aliases aliases.json   # {"구 법령명": "법령ID" 또는 "정식 법령명"}
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import types
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.llmops import runs  # noqa: E402
from lawlean.platform import log, parallel  # noqa: E402
from lawlean.platform import progress as job_progress  # noqa: E402

from lawlean.extract import gosi  # noqa: E402
from lawlean.extract.units import TREATIES_HELP, load_treaties  # noqa: E402
from lawlean.graph import lawgo_links, overlay, records  # noqa: E402
from lawlean.graph.order import dependency_order  # noqa: E402
from lawlean.llmops.lawgo import delegation_class  # noqa: E402
from lawlean.corpus import buchik  # noqa: E402
from lawlean.corpus.ids import law_uid, make_uid, normalize_title  # noqa: E402
from lawlean.graph.refs import RE_AMENDING_TITLE, add_aliases, Ctx, declared_scopes, iter_definitions, iter_refs  # noqa: E402
from lawlean.graph.repair import repair  # noqa: E402
from lawlean.quality import dates  # noqa: E402

DELEG_TO_SUFFIX = {"대통령령": "시행령"}
RE_MINISTRY = re.compile(r"[가-힣]{1,15}부령|총리령")
RE_DELEG_TERM = re.compile(r"^(?:대통령령|총리령|[가-힣]{1,15}부령|[가-힣]{1,20}규칙|조례)(?:으로|로)\s*정")


def load_laws(out: Path) -> list[dict]:
    return [json.loads(l) for l in (out / "laws.jsonl").open(encoding="utf-8")]


def walk(law_id: str, article: dict):
    """(node, parts, ctx_fields) 를 깊이우선으로."""
    a = (article["num"], article["branch"])

    def rec(node, parts, para, item):
        p = parts + [(node["kind"], node["num"], node["branch"])]
        if node["kind"] == "paragraph":
            para = node["num"]
        if node["kind"] == "item":
            item = (node["num"], node["branch"])
        yield node, p, para, item
        for c in node["children"]:
            yield from rec(c, p, para, item)

    yield from rec(article, [], None, None)


def scope_of_definition(defn: dict, article: dict, text: str) -> tuple[str, bool]:
    """정의어 적용 범위 추정. 반환 (scope, 추정여부)."""
    if defn["form"] == "abbr":
        return (defn["scope_hint"] or "law_after"), defn["scope_hint"] is None
    t = article.get("title", "")
    head = text[:40]
    for key, sc in (("이 조에서", "article"), ("이 장에서", "division"), ("이 절에서", "division"),
                    ("이 항에서", "paragraph"), ("이 호에서", "item")):
        if key in head or key in article.get("text", "")[:60]:
            return sc, False
    if "정의" in t or "이 법에서" in article.get("text", "")[:40] or "이 영에서" in article.get("text", "")[:40] \
            or "이 규칙에서" in article.get("text", "")[:40]:
        return "law", False
    return "law", True


# ── per-law work (wave 13) ──────────────────────────────────────────────────────────────────────────────
# The loop over laws runs in worker processes: each holds the shared read-only state once (init_state) and returns,
# per law, the text of the rows and its counts; the parent writes and merges them in law order, so the output is the
# same for any --workers. With --workers > 1 the -v/-vv lines of the loop are not shown (workers do not print them).
G = types.SimpleNamespace()


def init_state(state: dict) -> None:
    G.__dict__.update(state)


def quiet(name: str) -> str | None:
    """A name's law id without counting a miss (names written without 「」 are tried, most are no law)."""
    return G.name_index.get(normalize_title(name))


def buchik_blocks(law_id: str) -> dict:
    """promulgation number → the articles of that 부칙 block, of a law (cached per worker)."""
    cache = G.__dict__.setdefault("buchik_cache", {})
    if law_id not in cache:
        p = G.out / "parsed" / f"{law_uid(law_id)}.json"
        cache[law_id] = buchik.blocks_of(json.loads(p.read_text(encoding="utf-8"))) if p.exists() else {}
    return cache[law_id]


def resolve(name: str) -> str | None:
    lid = G.name_index.get(normalize_title(name))
    if lid is None:
        G.unresolved[name] += 1
    return lid


def newest(cands: list[dict]) -> list[dict]:
    """Of statutes sharing a title but for spacing ("교육세법시행령" of 1961, "교육세법 시행령"), the newest."""
    ld = G.ld
    best: dict[str, dict] = {}
    for s in cands:
        k = s["title_norm"]
        if k not in best or (ld.promulgated(s["uid"]), s["n_articles"]) > \
                (ld.promulgated(best[k]["uid"]), best[k]["n_articles"]):
            best[k] = s
    return [s for s in cands if best[s["title_norm"]] is s]


def delegation_targets(uid: str, who: str) -> tuple[list[dict], bool]:
    """(candidate subordinate laws, whether a single one can be taken as the target)."""
    implementers, subordinates, rules, ministries = G.implementers, G.subordinates, G.rules, G.ministries
    filling = [s for s in implementers.get(uid, []) if s["kind"] == who]
    if who in DELEG_TO_SUFFIX:
        named = newest([s for s in subordinates.get(uid, []) if s["title"].endswith(DELEG_TO_SUFFIX[who])])
        return named or filling, True
    own = newest(list(rules.get(uid, {}).values()))
    same_kind = [s for s in own if s["kind"] == who]
    if same_kind:
        return same_kind, True
    if filling:
        # a ministry has several rules besides a 시행규칙, so one naming the law need not be the target
        return filling, not who.endswith(("부령", "총리령"))
    if not who.endswith(("부령", "총리령")):
        return [], True  # 조례/정관/고시 and other 규칙 are not filled by the 시행규칙
    # ministries are renamed, so the kind need not match; a law that names both ministries means two
    return own, not any(s["kind"] in ministries[uid] for s in own)


def api_targets(e: dict, law: dict, uid: str, who: str) -> None:
    """Targets law.go.kr gives for a delegation edge the text leaves open (marked target_by: lawgo)."""
    links, by_uid, stats = G.links, G.by_uid, G.stats
    cls = delegation_class(who) if who != "정관" else None
    if cls == "law":
        if e["dst_law"]:
            return
        rows, level = links.at(law["uid"], uid, "law")
        pool = {r["law"] for r in rows if r.get("law") in by_uid
                and lawgo_links.kind_fits(who, by_uid[r["law"]]["kind"] or "")}
        if not pool and who == "대통령령":   # the law's one decree, wherever law.go.kr links it
            pool, level = {x for x in links.law_targets(law["uid"]) if by_uid.get(x, {}).get("kind") == "대통령령"}, "law"
        if e["candidates"]:
            pool &= set(e["candidates"])
        if len(pool) == 1:
            e.update(dst_law=pool.pop(), candidates=None, target_by="lawgo", target_level=level)
            stats["delegation_target_by_lawgo"] += 1
    elif cls == "rule":
        rows, level = links.at(law["uid"], uid, "admrule")
        found = sorted({gosi.resolve(r, G.admrules)["dst_law"] or "" for r in rows} - {""})
        if rows:
            e.update(dst_rules=found, n_rules_api=len({r["serial"] or r["title"] for r in rows}),
                     target_by="lawgo", target_level=level)
            stats["delegation_rules_by_lawgo"] += 1
    elif cls == "ordinance":
        rows, level = links.at(law["uid"], uid, "ordinance")
        if rows:
            e.update(n_ordinances_api=len({r["serial"] or r["title"] for r in rows}), target_by="lawgo",
                     target_level=level)
            stats["delegation_ordinances_by_lawgo"] += 1


def process_law(law_key: str) -> dict:
    """The relation map of one law: the text of its rows (the parent writes them in law order) and its counts."""
    name_index = G.name_index
    by_uid = G.by_uid
    all_units = G.all_units
    deleted_units = G.deleted_units
    links = G.links
    recs = G.recs
    ld = G.ld
    out = G.out
    stats = G.stats = Counter()
    G.unresolved = Counter()
    edges: list[str] = []
    terms_out: list[str] = []
    uses_out: list[str] = []
    fills_out: list[str] = []
    law_edge_count: Counter = Counter()
    law_deps: dict[str, set] = defaultdict(set)
    l = G.by_uid[law_key]
    log.say(2, f"[관계도] {l['uid']} {l['title']}")
    doc = json.loads((out / "parsed" / f"{l['uid']}.json").read_text(encoding="utf-8"))
    parent = by_uid.get(l.get("parent_uid") or "")
    root = by_uid.get(l.get("law_uid_root") or "")
    is_rule = l["title"].endswith("시행규칙")
    law_id = l["law_id"]
    terms: list[dict] = []
    art_deps: dict[str, set] = defaultdict(set)
    art_uids: list[str] = []
    unit_texts: list[tuple[str, str, str]] = []  # (uid, article_uid, text)

    live_articles = [(a["num"], a["branch"]) for a in doc["articles"]]
    aliases: dict[str, str] = {}   # short names declared so far in this law

    # a short name that stands for different laws in one regulation (행정권한의 위임 및 위탁에 관한 규정: "법" is
    # the law of each item) holds only inside the unit that declares it and below; so does a name declared
    # "이 항에서" / "이 호에서" / "이 목에서"
    meant: dict[str, set] = defaultdict(set)
    for art in doc["articles"]:
        if not art["deleted"]:
            for node, _, _, _ in walk(law_id, art):
                if "이하" in node["text"]:
                    for short, full, unit in declared_scopes(node["text"]):
                        if not unit and name_index.get(normalize_title(full)):
                            meant[short].add(name_index[normalize_title(full)])
    multi = {k for k, v in meant.items() if len(v) > 1}
    scoped_decl: dict[str, dict] = {}

    def declare(text: str, table: dict, article_table: dict, own: dict) -> None:
        for short, full, unit in declared_scopes(text):
            known = name_index.get(normalize_title(full))
            if not known:
                continue
            if unit == "조":
                tab = article_table
            elif unit or short in multi:
                tab = own
            else:
                tab = table
            put = tab.__setitem__ if tab is own else tab.setdefault
            put(short, known)
            if len(short) > 1:  # "약칭 시행령 제N조"
                for suffix in ("시행령", "시행규칙"):
                    sub_id = name_index.get(normalize_title(f"{full} {suffix}"))
                    if sub_id:
                        put(f"{short} {suffix}", sub_id)

    for art in doc["articles"]:
        if art["deleted"]:
            continue
        art_uid = make_uid(law_id, [("article", art["num"], art["branch"])])
        art_uids.append(art_uid)
        article_aliases: dict[str, str] = {}
        for node, parts, para, item in walk(law_id, art):
            uid = make_uid(law_id, parts)
            text = node["text"]
            if node.get("amendment_text"):
                # an amending act quotes the amended law's wording: neither its references nor its terms
                stats["amendment_units"] += 1
                if node["kind"] == "article":
                    name = art.get("amends") or ""
                    dst = name_index.get(normalize_title(name)) if name else None
                    edges.append(json.dumps({"src": uid, "kind": "amends", "via": "amendment", "surface": name,
                                              "dst_law": law_uid(dst) if dst else None},
                                             ensure_ascii=False) + "\n")
                    stats["amends"] += 1
                continue
            if node["kind"] == "article" and node.get("title"):
                unit_texts.append((uid, art_uid, text))
            else:
                unit_texts.append((uid, art_uid, text))
            if "이하" in text:
                declare(text, aliases, article_aliases, scoped_decl.setdefault(uid, {}))
            nested = {}
            for k in range(1, len(parts) + 1):
                nested.update(scoped_decl.get(make_uid(law_id, parts[:k]), {})) if scoped_decl else None
            ctx = Ctx(aliases={**aliases, **article_aliases, **nested}, articles=live_articles, law_id=law_id,
                      amending=bool(RE_AMENDING_TITLE.search(l["title"])), lookup=quiet,
                      parent_law_id=parent["law_id"] if parent else None,
                      root_law_id=root["law_id"] if root else (parent["law_id"] if parent and not parent["title"].endswith("시행령") else None),
                      article=(art["num"], art["branch"]), paragraph=para, item=item, is_rule=is_rule, treaties=getattr(G, "treaties", None))
            unit_edges: list[dict] = []
            for r in iter_refs(text, ctx, resolve):
                e = {"src": uid, "kind": r.kind, "via": r.via, "surface": r.surface}
                if r.kind == "nonref" and r.extra["cause"] == "buchik_article" and (
                        t := buchik.resolve_ref(text, r.start, r.surface, quiet,
                                                [law_id, parent["law_id"] if parent else None], buchik_blocks,
                                                lambda lid: (by_uid.get(law_uid(lid)) or {}).get("title"))):
                    # "법률 제N호 X법 일부개정법률 부칙 제M조": an edge into that 부칙 article (SP1b), outside the unit graph
                    # a "법 제N호" cite names no law: the law of the block found is the one
                    e.update(kind="buchik_ref", via="buchik", start=r.start, dst=t["dst"], law_name=t["law_name"],
                             promulgation=t["promulgation"])
                    stats["buchik_ref"] += 1
                    edges.append(json.dumps(e, ensure_ascii=False) + "\n")
                    continue
                if r.kind == "nonref":
                    # reference-like text that cites no unit here (annex row, treaty article, quoted
                    # replacement wording …); kept for lineage, outside the reference graph
                    e.update(start=r.start, cause=r.extra["cause"])
                    stats["nonref_" + r.extra["cause"]] += 1
                    edges.append(json.dumps(e, ensure_ascii=False) + "\n")
                    continue
                if r.kind == "ref":
                    if r.law_id and r.parts:
                        r.law_id, r.parts, how, alt_name = repair(r.law_id, r.parts, r.alts, all_units.__contains__,
                                                                   deleted_units.__contains__)
                        if how:
                            r.extra["repair"] = how
                            r.law_name = alt_name or r.law_name
                            stats["ref_repaired_" + how] += 1
                    tgt = r.target_uid()
                    e.update(start=r.start, dst=tgt, law_name=r.law_name, ambiguous=r.ambiguous, range_end=r.range_end)
                    if tgt and tgt not in all_units:
                        # 존재하지 않는 단위 → 가장 가까운 존재하는 상위로 내리고 표시
                        e["dst_missing"] = tgt
                        parts_ = list(r.parts)
                        while parts_ and make_uid(r.law_id, parts_) not in all_units:
                            parts_.pop()
                        e["dst"] = make_uid(r.law_id, parts_) if parts_ else law_uid(r.law_id)
                        stats["ref_missing_target"] += 1
                    if r.extra:
                        e["extra"] = r.extra
                    stats["ref_" + ("resolved" if tgt else "unresolved")] += 1
                    if tgt:
                        dst_law = "L" + r.law_id
                        if dst_law != l["uid"]:
                            law_edge_count[(l["uid"], dst_law, "ref")] += 1
                            law_deps[l["uid"]].add(dst_law)
                        elif r.parts:
                            dst_art = make_uid(r.law_id, r.parts[:1])
                            if dst_art != art_uid:
                                art_deps[art_uid].add(dst_art)
                elif r.kind == "delegation":
                    who = r.extra["to"]
                    # a decree quoting "대통령령으로 정하는" fills that delegation; it delegates nothing. A rule
                    # issued by several ministries carries one of their kinds, so any 부령 counts for any other
                    ordinance = ("부령", "총리령")
                    own = who == l["kind"] or (who.endswith(ordinance) and l["kind"].endswith(ordinance))
                    if r.extra["mentions"] or (r.extra["restates"] and own):
                        fills_out.append(json.dumps({"src": uid, "surface": r.surface, "to": who},
                                                 ensure_ascii=False) + "\n")
                        stats["delegation_quoted"] += 1
                        continue
                    cand, sure = delegation_targets(l["uid"], who)
                    one = len(cand) == 1 and sure
                    e.update(to=who, start=r.start, dst_law=cand[0]["uid"] if one else None,
                             candidates=None if one or not cand else [c["uid"] for c in cand])
                    if r.via == "delegation_notice":
                        e["issuer"] = r.extra["issuer"]
                        stats["delegation_notice"] += 1
                    if links:
                        api_targets(e, l, uid, who)
                    stats["delegation"] += 1
                elif r.kind == "attachment":
                    e.update(dst_law=l["uid"], **r.extra)
                    stats["attachment"] += 1
                else:
                    e.update(start=r.start, negated=r.extra.get("negated"))
                    stats["mutatis"] += 1
                log.say(3, f"  {e['src']} \"{e['surface']}\" → {e.get('dst') or e.get('dst_law') or '?'} ({e['kind']}/{e['via']})")
                unit_edges.append(e)
            if recs:
                records.join(text, unit_edges, recs, uid, stats)
            for e in unit_edges:
                edges.append(json.dumps(e, ensure_ascii=False) + "\n")

            for d in iter_definitions(text):
                scope, guessed = scope_of_definition(d, art, text)
                form = d["form"]
                if RE_DELEG_TERM.match(d["term"]):
                    form = "delegation_fill"  # 시행령의 '"대통령령으로 정하는 기간"이란' = 위임 사항 채움
                t = {"id": f"{l['uid']}#{d['term']}", "term": d["term"], "law_uid": l["uid"],
                     "defined_in": uid, "article": art_uid, "form": form, "scope": scope,
                     "scope_guessed": guessed, "path": art.get("path", {}),
                     "borrows": bool(re.search(r"「[^」]+」[^.]{0,60}?에\s*따른", text)) and d["form"] == "main",
                     "definition_text": text if d["form"] == "main" else None}
                terms.append(t)
                stats["terms_" + form] += 1

    # 정의어 → 사용처 (같은 법령, 법령 전체 범위 정의어만. 조/항 한정 정의어는 해당 조 안에서만)
    seen_ids: set[str] = set()
    uniq_terms = []
    for t in terms:
        if t["id"] in seen_ids:
            t["duplicate"] = True  # 같은 법 안 동일 용어 재정의 (범위가 다를 수 있음)
        seen_ids.add(t["id"])
        uniq_terms.append(t)
        terms_out.append(json.dumps(t, ensure_ascii=False) + "\n")
    law_terms = {t["term"]: t for t in uniq_terms
                 if t["scope"] in ("law", "law_after") and len(t["term"]) >= 2 and t["form"] != "delegation_fill"}
    if law_terms:
        pat = re.compile("|".join(re.escape(x) for x in sorted(law_terms, key=len, reverse=True)))
        n = 0
        order = {u: i for i, (u, _, _) in enumerate(unit_texts)}
        for uid, art_uid, text in unit_texts:
            found = dict.fromkeys(m.group(0) for m in pat.finditer(text))  # text order, not set order
            for term in found:
                t = law_terms[term]
                if t["defined_in"] == uid:
                    continue
                if t["scope"] == "law_after" and order.get(uid, 0) < order.get(t["defined_in"], 0):
                    continue
                uses_out.append(json.dumps({"src": uid, "term_id": t["id"]}, ensure_ascii=False) + "\n")
                # 정의어 의존은 '어휘층'(Vocabulary)에서 먼저 처리하므로 조문 순서 그래프에는 넣지 않는다.
                n += 1
                if n >= G.max_term_uses:
                    break
        stats["term_uses"] += n

    if l.get("parent_uid"):
        law_deps[l["uid"]].add(l["parent_uid"])
        law_edge_count[(l["uid"], l["parent_uid"], "subordinate_of")] += 1

    live = set(art_uids)  # references may point at deleted or nonexistent articles
    order = dependency_order(art_uids, {k: sorted(v & live) for k, v in art_deps.items()})  # sets: hash order
    order_text = json.dumps(
        {"law": l["uid"], "title": l["title"], "order": order,
         "cycles": [c for c in order if len(c) > 1]}, ensure_ascii=False)
    stats["laws"] += 1

    return {"edges": "".join(edges), "terms": "".join(terms_out), "uses": "".join(uses_out), "fills": "".join(fills_out),
            "uid": l["uid"], "order": order_text, "stats": stats, "unresolved": G.unresolved, "law_edges": law_edge_count,
            "law_deps": law_deps}


def write_manifest(out: Path, args, stats: Counter) -> None:
    """manifest.json of the run directory: inputs with hashes, command, overlay files, outputs with hashes."""
    names = ["edges.jsonl", "law_edges.csv", "delegation_fills.jsonl", "terms.jsonl", "term_uses.jsonl", "graph_report.json",
             "law_order.json", "law_nodes.csv", "unresolved_names.json"]
    inputs = [{"file": n, "sha256": runs.sha256(out / n)} for n in ("laws.jsonl", "units.jsonl")]
    params = {"command": " ".join(sys.argv), "note": args.note, "overlay": str(args.overlay) if args.overlay else None,
              "stats": dict(stats)}
    if args.overlay:
        report = json.loads((out / "overlay.json").read_text(encoding="utf-8"))
        params["overlay_laws"] = {"replaced": len(report["replaced"]), "added": len(report["added"])}
        names.append("overlay.json")
        inputs += [{"file": e["file"], "sha256": e["sha256"], "type": "overlay"} for e in report["replaced"] + report["added"]]
    if getattr(args, "treaty_input", None):
        inputs.append(args.treaty_input)                 # LG8d: the treaty records the quoted treaty names were resolved against
        params["treaties"] = args.treaty_input["file"]
    runs.write_manifest(out, "graph", params=params, inputs=inputs, outputs=[out / n for n in names if (out / n).exists()])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--aliases", type=Path, help="구 법령명→법령ID JSON (개명 법령 보정)")
    ap.add_argument("--overlay", type=Path, help="directory with the layout of the pinned corpus (kr/<dir>/<kind>.md): "
                    "a law in it replaces the pinned law of the same 법령ID in OUT's enumeration before the graph is built "
                    "(OUT must be a copy of the 01 output, it is changed in place)")
    ap.add_argument("--note", default="", help="free text for the manifest")
    ap.add_argument("--max-term-uses", type=int, default=200000, help="법령당 term_uses 상한 (안전장치)")
    ap.add_argument("--lawgo-cache", type=Path, help="cached law.go.kr answers: also write " + gosi.EDGES_FILE)
    ap.add_argument("--admrule", type=Path, help="admrule-kr checkout (with --lawgo-cache)")
    ap.add_argument("--ordinance", type=Path, help="ordinance-kr checkout (with --lawgo-cache)")
    ap.add_argument("--treaties", type=Path, help=TREATIES_HELP)
    ap.add_argument("--snapshot", type=Path, help="read the cached files this snapshot lists instead of taking one")
    ap.add_argument("--settle", type=float, default=120.0,
                    help="snapshot: skip cache files written less than this many seconds ago (collector running)")
    ap.add_argument("--rule-records", type=Path, help="extract_rules run whose delegation and 준용 records to join")
    parallel.add_args(ap)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    out = args.out
    if args.overlay:
        overlay.apply(out, args.overlay, lambda m: log.say(1, m))

    laws = load_laws(out)
    by_uid = {l["uid"]: l for l in laws}
    ld = dates.LawDates.for_run(out, laws)
    # 같은 정규화 이름을 여러 법령이 공유하면 (예: 1973년 폐지법률 vs 현행 법률) 최신 공포 + 조문 많은 쪽
    name_index: dict[str, str] = {"헌법": "", "대한민국헌법": ""}
    rank: dict[str, tuple] = {}
    collisions: dict[str, list[str]] = defaultdict(list)
    for l in sorted(laws, key=lambda x: (x["status"] == "시행", ld.promulgated(x["uid"]), x["n_articles"])):
        for nm in dict.fromkeys((l["title_norm"], normalize_title(l.get("original_title") or l["title"]))):
            if nm in rank:
                collisions[nm].append(l["uid"])
            name_index[nm] = l["law_id"]
            rank[nm] = (ld.promulgated(l["uid"]),)
    for l in laws:
        if l["kind"] == "헌법":
            name_index["헌법"] = name_index["대한민국헌법"] = l["law_id"]
    name_index = {k: v for k, v in name_index.items() if v}
    if args.aliases:
        add_aliases(name_index, json.loads(args.aliases.read_text(encoding="utf-8")),
                    {l["law_id"] for l in laws})
    # 01 links a subordinate statute to whichever law of the parent's title it saw last, which may be a
    # superseded one; take the one the name index takes
    for l in laws:
        for key in ("parent_uid", "law_uid_root"):
            old = by_uid.get(l.get(key) or "")
            best = old and name_index.get(old["title_norm"])
            if best and by_uid.get(law_uid(best), {}).get("title_norm") == old["title_norm"]:
                l[key] = law_uid(best)
    treaty_idx, args.treaty_input = load_treaties(args.treaties)
    stats = Counter()
    links = instruments = snapshot_files = None
    track = lambda xs, d: log.track(xs, desc=d)  # noqa: E731
    if args.lawgo_cache:
        if args.snapshot:
            snapshot_files = lawgo_links.read_snapshot(args.snapshot)
            (out / lawgo_links.SNAPSHOT_FILE).write_text(args.snapshot.read_text(encoding="utf-8"), encoding="utf-8",
                                                         newline="\n")
        else:
            rows, counts = lawgo_links.take_snapshot(args.lawgo_cache, settle=args.settle, track=track)
            lawgo_links.write_snapshot(out / lawgo_links.SNAPSHOT_FILE, rows)
            snapshot_files = {r["path"] for r in rows}
            stats.update({f"snapshot_{k}": v for k, v in counts.items()})
        links = lawgo_links.Links(args.lawgo_cache, snapshot_files, laws, name_index, workers=args.workers)
        instruments = lawgo_links.load_instruments(args.lawgo_cache, snapshot_files, args.admrule, args.ordinance,
                                                   track=track, workers=args.workers)
        stats.update({f"commit_{k}": v for k, v in instruments.commits.items()})
        stats.update({f"lawgo_{k}": v for k, v in links.stats.items()})
        # a decree renamed with its act (or before it) keeps no title 01 can match: law.go.kr points at it
        for sub, up in links.parents(laws).items():
            s, p = by_uid[sub], by_uid[up]
            s["parent_uid"], s["parent_by"] = up, "lawgo"
            if s["title"].endswith("시행규칙"):
                s["law_uid_root"] = p.get("parent_uid") if p["kind"] == "대통령령" else up
            stats["parent_by_lawgo"] += 1
    unresolved = Counter()

    subordinates: dict[str, list[dict]] = defaultdict(list)
    rules: dict[str, dict] = defaultdict(dict)  # 시행규칙 by every law whose "부령으로 정하는" it can fill
    for l in laws:
        if l.get("parent_uid"):
            subordinates[l["parent_uid"]].append(l)
        if l["title"].endswith("시행규칙"):
            # a rule's parent is the decree; the statute above reaches it through law_uid_root
            for up in (l.get("parent_uid"), l.get("law_uid_root")):
                if up:
                    rules[up][l["uid"]] = l

    # 모든 단위 uid (참조 대상 존재 확인)
    all_units: set[str] = set(by_uid)
    deleted_units: set[str] = set()
    purpose: dict[str, str] = defaultdict(str)          # text of 제1조
    ministries: dict[str, set] = defaultdict(set)       # ministry ordinances a law names
    for line in log.lines(out / "units.jsonl", "단위 읽기"):
        u = json.loads(line)
        all_units.add(u["uid"])
        if u.get("deleted"):
            deleted_units.add(u["uid"])
        parts = u["uid"].split(".")
        if len(parts) > 1 and parts[1] == "A1":
            purpose[parts[0]] += " " + (u.get("text") or "")
        ministries[parts[0]].update(RE_MINISTRY.findall(u.get("text") or ""))

    # a statute not titled 시행령/시행규칙 (court and assembly rules, 직제 …) says in 제1조 whose delegation it fills
    implementers: dict[str, list[dict]] = defaultdict(list)
    for uid, text in purpose.items():
        if "위임" not in text or uid not in by_uid or by_uid[uid]["title"].endswith(("시행령", "시행규칙")):
            continue
        for name in dict.fromkeys(re.findall(r"「([^」]+)」", text)):
            up = name_index.get(normalize_title(name))
            if up and law_uid(up) != uid:
                implementers[law_uid(up)].append(by_uid[uid])

    edges_f = (out / "edges.jsonl").open("w", encoding="utf-8")
    terms_f = (out / "terms.jsonl").open("w", encoding="utf-8")
    uses_f = (out / "term_uses.jsonl").open("w", encoding="utf-8")
    (out / "article_order").mkdir(exist_ok=True)
    fills_f = (out / "delegation_fills.jsonl").open("w", encoding="utf-8")
    recs = records.load(args.rule_records) if args.rule_records else None

    law_edge_count: Counter = Counter()
    law_deps: dict[str, set] = defaultdict(set)
    state = dict(name_index=name_index, by_uid=by_uid, all_units=all_units, deleted_units=deleted_units, links=links,
                 admrules=instruments.rules if instruments else None, recs=recs, ld=ld, out=out,
                 subordinates=subordinates, rules=rules, implementers=implementers, ministries=ministries,
                 max_term_uses=args.max_term_uses, treaties=treaty_idx)
    n_laws = n_edges = n_terms = 0
    for res in parallel.pmap(process_law, [l["uid"] for l in laws], args.workers, initializer=init_state,
                             initargs=(state,), desc="법령 관계도"):
        edges_f.write(res["edges"])
        terms_f.write(res["terms"])
        uses_f.write(res["uses"])
        fills_f.write(res["fills"])
        (out / "article_order" / f"{res['uid']}.json").write_text(res["order"], encoding="utf-8")
        stats.update(res["stats"])
        unresolved.update(res["unresolved"])
        law_edge_count.update(res["law_edges"])
        for k, v in res["law_deps"].items():
            law_deps[k] |= v
        n_laws += 1                                    # the stage region and the Live I/O tab of the job screen
        n_edges += res["edges"].count("\n")
        n_terms += res["terms"].count("\n")
        title = by_uid.get(res["uid"], {}).get("title", "")
        job_progress.sample(res["uid"], title, res["edges"][:1500], note=f"{res['edges'].count(chr(10))} edges")
        job_progress.panel("graph build", {"laws": n_laws, "edges": n_edges, "defined terms": n_terms,
                                           "unresolved names": len(unresolved)}, [f"last: {res['uid']} {title}"],
                           ["unresolved name", "count"], [[k, v] for k, v in unresolved.most_common(5)][::-1])

    edges_f.close(); terms_f.close(); uses_f.close(); fills_f.close()

    with (out / "law_nodes.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "label", "kind", "status", "n_articles", "parent", "parent_by"])
        for l in laws:
            w.writerow([l["uid"], l["title"], l["kind"], l["status"], l["n_articles"], l.get("parent_uid") or "",
                        l.get("parent_by") or ("title" if l.get("parent_uid") else "")])
    with (out / "law_edges.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source", "target", "type", "weight"])
        for (a, b, t), c in sorted(law_edge_count.items()):
            w.writerow([a, b, t, c])

    order = dependency_order([l["uid"] for l in laws], {k: sorted(v) for k, v in law_deps.items()})
    (out / "law_order.json").write_text(json.dumps({
        "order": [[(u, by_uid[u]["title"]) for u in comp] for comp in order],
        "cycles": [[by_uid[u]["title"] for u in comp] for comp in order if len(comp) > 1],
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "unresolved_names.json").write_text(
        json.dumps(unresolved.most_common(), ensure_ascii=False, indent=1), encoding="utf-8")
    stats["unresolved_name_kinds"] = len(unresolved)
    stats["title_collisions"] = len(collisions)
    stats["law_cycles"] = sum(1 for c in order if len(c) > 1)
    stats["largest_law_cycle"] = max(len(c) for c in order)
    if links:   # second delegation sources, in files of their own
        arts = gosi.article_texts(out / "units.jsonl")
        rule_edges, ord_edges = lawgo_links.instrument_edges(links, instruments, arts, workers=args.workers)
        for name, rows in ((gosi.EDGES_FILE, rule_edges), (lawgo_links.ORDINANCE_FILE, ord_edges)):
            with (out / name).open("w", encoding="utf-8", newline="\n") as fh:
                fh.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in rows)
        stats["admrule_delegation_lawgo"] = len(rule_edges)
        stats["ordinance_delegation_lawgo"] = len(ord_edges)
        for kind, rows in (("admrule", rule_edges), ("ordinance", ord_edges)):
            for x in rows:
                stats[f"{kind}_lawgo_{x['status']}"] += 1
                stats[f"{kind}_lawgo_body_{x.get('body') or 'none'}"] += 1
    (out / "graph_report.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    write_manifest(out, args, stats)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
