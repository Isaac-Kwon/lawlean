# SPDX-License-Identifier: Apache-2.0
"""Relations between instruments as law.go.kr gives them (LAWGO_ANALYSES A7, A9, A11).

lsDelegated: delegations per article; lsRlt: the related laws of a law with their role (일반법, 특별법, 기본법, 개별법,
상위법, 하위법) as seen from that law; lawList and admrulList: the responsible ministry (소관부처명).
"""
from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo, lawgo_net
from lawlean.platform import view

from .common import Board, Cache, Result, Scope
from .versions import law_rows

C = view.col


def ministries(value) -> frozenset:
    """"보건복지부,질병관리청" (joint responsibility) -> the set of names."""
    return frozenset(x.strip() for x in str(value or "").split(",") if x.strip())


# ── A7 ───────────────────────────────────────────────────────────────────────────────────────────────

CROSS_CLASSES = {
    "cross": ("no ministry in common between the delegating statute and the instrument",
              "위임한 법령과 위임받은 규정의 소관부처가 겹치지 않음"),
    "joint_overlap": ("the two ministry sets overlap but differ (joint responsibility)",
                      "소관부처가 일부만 겹침(공동 소관)"),
}


def cross_ministry(a, cache: Cache, board: Board, dest: Path) -> None:
    board.step("lawList")
    law_min: dict[str, frozenset] = {}
    by_mst, by_title = {}, {}
    for d in cache.list_docs("lawList", board=board):
        if d.get("법령ID"):
            uid = lawgo_net.law_id(d["법령ID"])
            law_min[uid] = ministries(d.get("소관부처명"))
            by_mst[str(d.get("법령일련번호", ""))] = uid
            by_title[lawgo.norm_title(str(d.get("법령명한글", "")))] = uid
    board.step("admrulList")
    rule_serial: dict[str, tuple[frozenset, bool]] = {}
    rule_name: dict[str, frozenset] = {}
    for d in cache.list_docs("admrulList", board=board):
        if d.get("행정규칙일련번호"):
            m, current = ministries(d.get("소관부처명")), d.get("현행연혁구분") == "현행"
            rule_serial[str(d["행정규칙일련번호"])] = (m, current)
            if current:
                rule_name[lawgo.norm_title(str(d.get("행정규칙명", "")))] = m
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    board.step("lsDelegated")
    seen, links, skipped = set(), [], Counter()
    for uid, docs in cache.law_docs("lsDelegated", board):
        if not scope.ok(uid):
            continue
        for x in (x for d in docs for x in lawgo.delegated_links(d)):
            if "인용" in x["type"]:
                continue
            if x["kind"] not in ("law", "admrule"):
                skipped[f"target_{x['kind']}_has_no_ministry"] += 1
                continue
            key = (uid, x["article"], x["kind"], x["serial"] or lawgo.norm_title(x["title"]))
            if key in seen:
                continue
            seen.add(key)
            links.append((uid, x))
    board.step("join", len(links))
    rows, pairs, count = [], Counter(), Counter()
    for i, (uid, x) in enumerate(links):
        src = law_min.get(uid) or ministries(next(iter(pin.get(uid, {}).get("ministries") or []), ""))
        stale = False
        if x["kind"] == "law":
            target = by_mst.get(x["serial"]) or by_title.get(lawgo.norm_title(x["title"]))
            dst, target_id = law_min.get(target, frozenset()), target or ""
            if target == uid:
                continue
        else:
            hit = rule_serial.get(x["serial"])
            dst, stale = (hit[0], not hit[1]) if hit else (rule_name.get(lawgo.norm_title(x["title"]), frozenset()), False)
            target_id = f"admrule:{x['serial']}" if x["serial"] else ""
        count["delegations"] += 1
        board.tick(i + 1, len(links))
        if not src or not dst:
            count["unknown_ministry"] += 1
            continue
        if src == dst:
            count["same_ministry"] += 1
            continue
        cls = "joint_overlap" if src & dst else "cross"
        from_, to = ", ".join(sorted(src)), ", ".join(sorted(dst))
        pairs[from_, to, x["kind"]] += 1
        rows.append({"uid": f"{uid}.A{x['article']}", "law_title": pin.get(uid, {}).get("title", ""),
                     "target_kind": x["kind"], "target": target_id, "target_title": x["title"],
                     "delegation_type": x["type"], "from_ministry": from_, "to_ministry": to,
                     "target_is_past_version": stale, "class": cls})
        board.peek(rows, dict(count))
    rows.sort(key=lambda r: (r["from_ministry"], r["to_ministry"], r["uid"], r["target_title"]))
    pair_rows = [{"from_ministry": f, "to_ministry": t, "target_kind": k, "delegations": n}
                 for (f, t, k), n in sorted(pairs.items(), key=lambda kv: (-kv[1], kv[0]))]
    res = Result("official_cross_ministry", "Delegation across ministries", "부처를 넘는 위임", CROSS_CLASSES, a, scope)
    res.step("links", "Delegations of lsDelegated to statutes and admin rules", "법령·행정규칙으로 가는 위임",
             [{"law": u, "article": x["article"], "kind": x["kind"], "title": x["title"]} for u, x in links],
             {"delegations": len(links), **skipped})
    res.step("join", "Join with the responsible ministries", "소관부처 결합", rows,
             {k: count[k] for k in ("delegations", "same_ministry", "unknown_ministry")})
    res.step("pairs", "Count per ministry pair", "부처 쌍별 집계", pair_rows)
    res.write(dest, cache, rows,
              [C("uid", "Delegating article", "unit_id", "위임 조문"), C("law_title", "Law", "text", "법령명"),
               C("target_title", "Instrument", "text", "위임받은 규정"), C("target_kind", "Kind", "text", "종류"),
               C("from_ministry", "From", "text", "위임 부처"), C("to_ministry", "To", "text", "수임 부처"),
               C("class", "Class", "text", "분류")],
              {"delegations": count["delegations"], "same_ministry": count["same_ministry"],
               "unknown_ministry": count["unknown_ministry"], "ministry_pairs": len(pair_rows), **skipped},
              ["Delegations of lsDelegated (not 인용법령), one per source article and instrument.",
               "Ministry: lawList for statutes, admrulList (by serial number, else current name) for admin rules.",
               "Ordinances and institution rules have no ministry and are counted apart.",
               "An agency under a ministry (청, 본부, 원) is a ministry name of its own: many cross rows are a ministry",
               "  delegating to its own agency. The lists give no hierarchy of ministries.",
               "A past version of an admin rule may carry a ministry name from before a reorganisation."],
              {}, chart={"title": "Ministry pairs with most delegations", "title_ko": "위임이 많은 부처 쌍",
                         "points": [[f"{r['from_ministry']} > {r['to_ministry']}", r["delegations"]]
                                    for r in pair_rows[:20]]},
              extra={"ministry_pairs": pair_rows})


# ── A9 ───────────────────────────────────────────────────────────────────────────────────────────────

RELATION_CLASSES = {
    "linked": ("the citation graph links the two laws", "인용 그래프에 두 법령의 연결이 있음"),
    "not_linked": ("both laws are in the corpus and the graph has no link either way",
                   "두 법령이 말뭉치에 있으나 어느 방향의 연결도 없음"),
    "not_in_corpus": ("one of the laws is not in the pinned corpus", "한쪽 법령이 고정 말뭉치에 없음"),
}


def relations_of(cache: Cache, board: Board) -> list[dict]:
    """[{base, related, related_name, relation, base_name}] of lsRlt, one per direction listed."""
    out = {}
    for uid, docs in cache.law_docs("lsRlt", board):
        for d in (x for doc in docs for x in lawgo.dicts(doc)):
            if d.get("관련법령ID") and d.get("법령간관계"):
                other = lawgo_net.law_id(d["관련법령ID"])
                rel = lawgo_net.relation(str(d["법령간관계"]))
                if other != uid:
                    out[uid, other, rel] = {"base": uid, "related": other,
                                            "related_name": str(d.get("관련법령명", "")), "relation": rel}
    return [out[k] for k in sorted(out)]


def graph_links(graph: Path) -> dict[tuple, set]:
    links: dict[tuple, set] = defaultdict(set)
    with (graph / "law_edges.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            links[r["source"], r["target"]].add(r["type"])
    return links


def relation_types(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    board.step("lsRlt")
    rels = [r for r in relations_of(cache, board) if scope.any(r["base"], r["related"])]
    board.step("law_edges")
    links = graph_links(a.graph)
    board.step("compare", len(rels))
    rows, count = [], Counter()
    for i, r in enumerate(rels):
        b, o = r["base"], r["related"]
        forward, back = links.get((b, o), set()), links.get((o, b), set())
        if b not in pin or o not in pin:
            cls = "not_in_corpus"
        else:
            cls = "linked" if forward or back else "not_linked"
        direction = "both" if forward and back else "base_cites" if forward else "related_cites" if back else ""
        rows.append({"law": b, "law_title": pin.get(b, {}).get("title", ""), "related": o,
                     "related_title": pin[o]["title"] if o in pin else r["related_name"], "relation": r["relation"],
                     "graph_direction": direction, "graph_types": ",".join(sorted(forward | back)), "class": cls})
        count[r["relation"], cls] += 1
        board.tick(i + 1, len(rels))
        board.peek(rows, {k: n for k, n in Counter(x["class"] for x in rows[-500:]).items()})
    shares = []
    for rel in sorted({k for k, _ in count}):
        linked, not_linked, outside = (count[rel, c] for c in ("linked", "not_linked", "not_in_corpus"))
        shares.append({"relation": rel, "linked": linked, "not_linked": not_linked, "not_in_corpus": outside,
                       "share_linked": round(linked / (linked + not_linked), 4) if linked + not_linked else None})
    res = Result("official_relation_types", "Relation types between laws and the citation graph",
                 "법령 간 관계 유형과 인용 그래프", RELATION_CLASSES, a, scope)
    res.step("relations", "Related-law rows of lsRlt", "lsRlt의 관련 법령", rels)
    res.step("compare", "Is the pair linked in the graph", "그래프에 연결이 있는지", rows)
    res.step("shares", "Share linked per relation type", "관계 유형별 연결 비율", shares)
    res.write(dest, cache, rows,
              [C("law", "Law", "law_id", "법령"), C("law_title", "Name", "text", "법령명"),
               C("relation", "Related law is", "text", "관련 법령의 관계"), C("related", "Related", "law_id", "관련 법령"),
               C("related_title", "Related name", "text", "관련 법령명"),
               C("graph_direction", "Graph direction", "text", "그래프 방향"), C("class", "Class", "text", "분류")],
              {f"{s['relation']}.{k}": s[k] for s in shares for k in ("linked", "not_linked", "not_in_corpus")},
              ["lsRlt of the newest cached version of each law; the role is that of the related law.",
               "Linked: any edge of law_edges.csv between the two laws, either direction.",
               "A missing link may be a relation that no sentence cites, not an extraction miss."],
              {"shares": shares}, chart={"title": "Share of pairs linked in the graph", "title_ko": "그래프에 연결된 비율",
                                         "points": [[s["relation"], s["share_linked"]] for s in shares
                                                    if s["share_linked"] is not None]},
              extra={"relation_shares": shares})


# ── A11 ──────────────────────────────────────────────────────────────────────────────────────────────

LEX_CLASSES = {
    "text_supports": ("an override clause in the special law, or a yield clause in the general law",
                      "특별법의 우선 문구나 일반법의 양보 문구가 있음"),
    "listed_only": ("listed by law.go.kr; no such clause found", "법제처 목록에만 있고 문구는 못 찾음"),
    "basic_act": ("basic act and individual act; which prevails is not inferred", "기본법과 개별법, 우선 관계를 추정하지 않음"),
    "not_in_corpus": ("one of the laws is not in the pinned corpus", "한쪽 법령이 고정 말뭉치에 없음"),
}
RE_OVERRIDE = re.compile(r"불구하고|우선하여|우선 ?적용|특별한 ?(규정|정함)|특례")
RE_YIELD = re.compile(r"(다른 법률|다른 법령|다른 법)[^.]{0,20}특별(한|히)? ?(규정|정)")
RE_DUTY = re.compile(r"(하여야|해야) ?(한다|하며|하고)|(해서는|하여서는) ?아니 ?(된다|되며)|하여서는 안")
RE_NAMES = re.compile(r"「[^」]*」|\s+")


def pairs_of(rels: list[dict]) -> dict[tuple, set]:
    """{(family, special or individual, general or basic): the laws whose lsRlt list says so}."""
    out: dict[tuple, set] = defaultdict(set)
    for r in rels:
        b, o, rel = r["base"], r["related"], r["relation"]
        key = {"일반법": ("special_general", b, o), "특별법": ("special_general", o, b),
               "기본법": ("individual_basic", b, o), "개별법": ("individual_basic", o, b)}.get(rel)
        if key:
            out[key].add(b)
    return out


def lex_specialis(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    board.step("lsRlt")
    pairs = {k: v for k, v in pairs_of(relations_of(cache, board)).items() if scope.any(k[1], k[2])}
    members = {u for _, x, y in pairs for u in (x, y) if u in pin}
    board.step("units")
    texts: dict[str, str] = {}
    duties: dict[str, dict[str, str]] = defaultdict(dict)          # law -> normalised duty sentence -> unit
    yields: dict[str, str] = {}
    for u in lawgo.jsonl(a.units / "units.jsonl"):
        law = u.get("law_uid")
        if law not in members or u.get("deleted"):
            continue
        text = u.get("text") or ""
        texts[u["uid"]] = text
        if law not in yields and RE_YIELD.search(text):
            yields[law] = u["uid"]
        key = RE_NAMES.sub("", text)
        if len(key) >= 40 and RE_DUTY.search(text):
            duties[law].setdefault(key, u["uid"])
    board.step("terms")
    terms: dict[str, dict[str, str]] = defaultdict(dict)
    for t in lawgo.jsonl(a.graph / "terms.jsonl"):
        if t.get("law_uid") in members and t.get("form") == "main" and t.get("definition_text"):
            d = RE_NAMES.sub("", t["definition_text"])
            terms[t["law_uid"]][t["term"]] = d.split("란", 1)[-1] if "란" in d else d
    board.step("edges")
    wanted = {(x, y) for _, x, y in pairs}
    refs: Counter = Counter()
    override: dict[tuple, list] = defaultdict(list)
    for e in lawgo.jsonl(a.graph / "edges.jsonl"):
        if e.get("kind") == "ref" and e.get("dst"):
            key = (e["src"].split(".")[0], e["dst"].split(".")[0])
            if key in wanted:
                refs[key] += 1
                if RE_OVERRIDE.search(texts.get(e["src"], "")) and e["src"] not in override[key]:
                    override[key].append(e["src"])
    board.step("pairs", len(pairs))
    rows, facts = [], []
    for i, ((family, x, y), listed) in enumerate(sorted(pairs.items())):
        present = x in pin and y in pin
        over, clause = override.get((x, y), []), yields.get(y, "")
        conflicts = sorted(t for t in set(terms.get(x, {})) & set(terms.get(y, {})) if terms[x][t] != terms[y][t])
        same = sorted(set(duties.get(x, {})) & set(duties.get(y, {})))
        if not present:
            cls = "not_in_corpus"
        elif family == "individual_basic":
            cls = "basic_act"
        else:
            cls = "text_supports" if over or clause else "listed_only"
        rows.append({"family": family, "law": x, "law_title": pin.get(x, {}).get("title", ""), "other": y,
                     "other_title": pin.get(y, {}).get("title", ""), "listed_by": len(listed),
                     "refs": refs[x, y], "override_units": len(over), "override_uid": over[0] if over else "",
                     "yield_clause_uid": clause, "term_conflicts": len(conflicts), "duplicate_duties": len(same),
                     "conflicting_terms": ", ".join(conflicts[:10]), "class": cls})
        if present:
            facts.append({"prevails": x if family == "special_general" else None,
                          "yields": y if family == "special_general" else None, "pair": [x, y], "family": family,
                          "ground": "lsRlt", "listed_by": sorted(listed), "override_units": over,
                          "yield_clause": clause or None, "duplicate_duty_units":
                              [[duties[x][k], duties[y][k]] for k in same], "status": "candidate"})
        board.tick(i + 1, len(pairs))
        board.peek(rows, dict(Counter(r["class"] for r in rows)))
    res = Result("official_lex_specialis", "Special and general law pairs", "특별법과 일반법의 쌍", LEX_CLASSES, a, scope)
    res.step("pairs", "Pairs listed by lsRlt", "lsRlt에 있는 쌍",
             [{"family": f, "law": x, "other": y, "listed_by": sorted(v)} for (f, x, y), v in sorted(pairs.items())])
    res.step("evidence", "Clauses, references, term conflicts and identical duties", "문구, 인용, 용어 충돌, 같은 의무", rows)
    res.step("facts", "Conflict-resolution facts", "충돌 해결 사실", facts)
    res.write(dest, cache, rows,
              [C("law", "Special / individual", "law_id", "특별·개별법"), C("law_title", "Name", "text", "법령명"),
               C("other", "General / basic", "law_id", "일반·기본법"), C("other_title", "Other name", "text", "상대 법령명"),
               C("refs", "References", "int", "인용 수"), C("override_uid", "Override clause", "unit_id", "우선 문구"),
               C("yield_clause_uid", "Yield clause", "unit_id", "양보 문구"),
               C("term_conflicts", "Term conflicts", "int", "용어 충돌"),
               C("duplicate_duties", "Same duties", "int", "같은 의무"), C("class", "Class", "text", "분류")],
              {"pairs": len(rows), "special_general": sum(r["family"] == "special_general" for r in rows),
               "individual_basic": sum(r["family"] == "individual_basic" for r in rows),
               "pairs_with_term_conflicts": sum(bool(r["term_conflicts"]) for r in rows),
               "pairs_with_same_duties": sum(bool(r["duplicate_duties"]) for r in rows)},
              ["Pairs from lsRlt roles 특별법, 일반법, 기본법, 개별법 (the two directions of a pair are one row).",
               "facts.jsonl: for special and general pairs, the special law prevails (candidate, 특별법 우선);",
               "  for basic acts no order is stated.",
               "Override: a unit of the special law citing the general law with 불구하고, 우선 적용, 특별한 규정 or 특례.",
               "Yield: a unit of the general law saying other acts with special provisions apply instead.",
               "Term conflicts: the same defined term with different definition text. Same duties: identical duty",
               "  sentences (law names and spaces removed, at least 40 characters)."],
              {}, extra={"facts": facts})
