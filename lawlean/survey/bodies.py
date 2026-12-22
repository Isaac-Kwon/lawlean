# SPDX-License-Identifier: Apache-2.0
"""PA9: registry of bodies created by statute, who refers to them, near-duplicate names.

Creation patterns (one sentence of one unit, no model): the token directly before 을/를 ends with a body noun (SUFFIXES: 위원회,
협의회, 심의회, 공단, 공사, 센터, 연구원 ...) and the verb is 둔다 / 설치한다 / 설립한다 (also "~ 수 있다" and "설치ㆍ운영한다").
A sub-body (소위원회, 분과위원회, 실무위원회) is kept with `sub_body=1`; a name that does not identify one body (`generic=1`: 분과위원회, 사무기구,
the bare noun, four characters or fewer, a bare function-word committee such as 조정위원회, 운영위원회, 자문위원회) stays in the registry and is keyed by (name, creator law): only its own law and its 시행령/시행규칙 get reference edges to it, never another law. So does a name created by three or more laws (MANY_CREATORS). A body is (name, creating law); several laws may create the
same name. References: any later token of the same law family or another law that is exactly a registry name.
A reference resolves to the creator when the name has one creator; with several creators it resolves to the referrer's own law,
its 시행령/시행규칙 parent or child, else it is ambiguous (edges to every creator, `ambiguous=1`).
No staleness flag. The earlier law-level `creator_newer` (creating law promulgated after the referring law) was dropped: a law-level date
says nothing about whether the referring article was amended after the creating article, and the corpus pin holds only the current text of
each law, with no per-article amendment history to compare. Article-level staleness would need per-article amendment dates; not computed.
A qualified body ("읍ㆍ면ㆍ동 단위 지역사회보장협의체") is a name of its own (QUALIFIER) and never resolves to the unqualified parent body.
Near-duplicate names: two registry names within one edit that share their first three characters (a deletion neighbourhood; names of six
characters or more), or equal after dropping spaces and middle dots.
Edge file `body_edges.tsv`: body_id, body, creator_law, creator_uid, src_uid, src_article, src_law, edge (creates|refers), ambiguous,
force, generic (1 = keyed by name and creator law only). Lane RE reads it by `src_uid` / `src_article` to list the bodies of an article.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from . import common
from .common import IN_FORCE, LATER, Ctx, article_of, law_of

GRAPH_FILES = ("units.jsonl",)
RULE_FILES: tuple = ()
SUFFIXES = ("위원회", "협의회", "협의체", "심의회", "심사회", "조정회", "추진단", "지원단", "센터", "연구원", "공단", "공사",
            "재단", "협회", "연합회", "기구", "본부")
GENERIC = ("사무기구", "자문기구", "자문위원회", "자문협의회", "추진단", "지원단", "위원회", "협의회", "협의체", "심의회", "센터", "본부", "재단", "협회")
MANY_CREATORS = 3
FUNC_WORDS = ("운영", "조정", "자문", "심사", "심의", "평가", "관리", "추진", "협의", "지원", "징계", "자체", "특별", "실무", "전문", "분과", "공동",
              "합동", "중앙", "지역", "정책", "전문가", "조사", "인사", "교섭", "사정", "선정", "감사", "윤리", "기획", "연구")
RE_BARE = re.compile(rf"^(?:{'|'.join(FUNC_WORDS)})(?:위원회|협의회|심의회|협의체|추진단|지원단)$")
SUB = ("소위원회", "분과위원회", "실무위원회", "전문위원회")
VERB = r"(?:둔다|둘 수 있다|설치한다|설치할 수 있다|설치ㆍ운영한다|설립한다|설립할 수 있다|설치하여야 한다|설치해야 한다)"
_SUF = "|".join(SUFFIXES)
RE_CREATE = re.compile(rf"(?P<name>[가-힣A-Za-z0-9ㆍ·]{{2,40}}?(?:{_SUF}))(?:를|을) (?P<verb>{VERB})")
RE_TOKEN = re.compile(rf"[가-힣A-Za-z0-9ㆍ·]{{2,40}}?(?:{_SUF})(?![가-힣])")
RE_QUALIFIER = re.compile(r"(?:[가-힣A-Za-z0-9ㆍ·]+ )?[가-힣ㆍ·]*(?: ?단위|급) $")      # 읍ㆍ면ㆍ동 단위, 사단급: level of the body
VERB_KIND = {"둔": "둔다", "설": None}


RE_CORNER = re.compile(r"「[^」]*」")


def mask_titles(text: str) -> str:
    """Law titles in 「」 blanked to spaces of the same length (offsets stay): a body name inside a law title ("「한국도로공사 직원 복무규정」") is part of that title, neither a creation nor a reference to the body."""
    return RE_CORNER.sub(lambda m: " " * len(m.group(0)), text)


def title_names(titles: list[str]) -> dict[str, str]:
    """body-like name that opens a law title -> that title ("한국도로공사법" holds 한국도로공사): the registry marks such a body as named by a law."""
    out = {}
    for t in titles:
        for m in RE_TOKEN.finditer(t):
            if m.start() == 0 or t[m.start() - 1] == " ":
                out.setdefault(t[m.start():m.end()], t)
        m = re.match(rf"([가-힣A-Za-z0-9ㆍ·]{{2,40}}?(?:{_SUF}))(?:법|에 관한 법률|법 시행령|법 시행규칙)", t)
        if m:
            out.setdefault(m.group(1), t)
    return out


def qualified_start(text: str, i: int) -> int:
    """Start of a body name that begins at i, widened over a level qualifier ("읍ㆍ면ㆍ동 단위 "): a sub-level body is not its parent."""
    m = RE_QUALIFIER.search(text[max(0, i - 30):i])
    return i - len(m.group(0)) if m else i


def verb_kind(v: str) -> str:
    return "설립" if v.startswith("설립") else ("설치" if v.startswith("설치") else "둔다")


def creations(text: str) -> list[tuple[str, str]]:
    """[(name, verb kind)] for one unit text."""
    out = []
    text = mask_titles(text)
    for m in RE_CREATE.finditer(text):
        name = m.group("name")
        # the pattern is lazy from the left: take the whole Hangul token that ends in the suffix
        i = m.start("name")
        while i > 0 and re.match(r"[가-힣A-Za-z0-9ㆍ·]", text[i - 1]):
            i -= 1
        name = text[qualified_start(text, i):m.end("name")]
        out.append((name, verb_kind(m.group("verb"))))
    return out


def is_generic(name: str) -> bool:
    """A name that does not identify one body: the bare noun, a sub-body kind or an advisory body, each created by many laws."""
    return name.endswith(SUB) and len(name) <= 7 or name in GENERIC or len(name) <= 4 or bool(RE_BARE.match(name))


def norm(name: str) -> str:
    return re.sub(r"[\s·ㆍ]", "", name)


def one_edit_keys(name: str) -> set[str]:
    return {name} | {name[:i] + name[i + 1:] for i in range(len(name))}


def near_pairs(names: list[str]) -> list[tuple[str, str, str]]:
    """(a, b, why) for registry names within one edit, or equal after dropping spaces and middle dots."""
    buckets = defaultdict(set)
    for n in names:
        if len(n) >= 5:
            for k in one_edit_keys(n):
                buckets[k].add(n)
    out = set()
    for k, grp in buckets.items():
        if len(grp) > 1:
            g = sorted(grp)
            for i in range(len(g)):
                for j in range(i + 1, len(g)):
                    a, b = g[i], g[j]
                    if norm(a) == norm(b):
                        out.add((a, b, "same_after_spacing"))
                    elif abs(len(a) - len(b)) <= 1 and len(a) >= 6 and a[:3] == b[:3]:
                        out.add((a, b, "one_edit"))      # a changed first word is a different body (감사위원회 / 심사위원회)
    return sorted(out)


def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    ctx.progress("creations")
    created = {}                       # (name, law) -> first creating record
    n = 0
    for u in common.jsonl(ctx.graph / "units.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("units", n, 1187468, item=u["uid"])
        if u["kind"] == "article" and u.get("n_children"):
            continue
        if u.get("deleted"):
            continue
        t = u.get("text") or ""
        if "둔다" not in t and "설치" not in t and "설립" not in t and "둘 수" not in t:
            continue
        lw = laws.get(law_of(u["uid"]))
        if not lw:
            continue
        for name, kind in creations(t):
            created.setdefault((name, lw["uid"]), {"uid": u["uid"], "kind": kind, "sentence": t[:200]})
    reg = []
    creators = defaultdict(list)
    for (name, luid), c in sorted(created.items()):
        lw = laws[luid]
        bid = f"B{len(reg) + 1:05d}"
        reg.append({"body_id": bid, "body": name, "creator_law_uid": luid, "creator_law": lw["title"], "kind": lw["kind"],
                    "creator_uid": c["uid"], "article": article_of(c["uid"]), "how": c["kind"],
                    "sub_body": int(name.endswith(SUB)), "generic": int(is_generic(name)), "ministry": lw["ministry"], "force": lw["force"],
                    "creator_promulgated": lw.get("promulgated") or "", "sentence": c["sentence"]})
        if not reg[-1]["generic"]:
            creators[name].append(reg[-1])
    multi = {nm: list(cs) for nm, cs in creators.items() if len(cs) > 1}
    for nm in [n for n, cs in creators.items() if len(cs) >= MANY_CREATORS]:
        for c in creators.pop(nm):
            c["generic"] = 1          # created by three or more laws: the name does not identify one body
    names = sorted(creators)
    local = defaultdict(list)
    for r in reg:
        if r["generic"]:
            local[r["body"]].append(r)
    family = {}
    for l in laws.values():
        if l.get("parent_uid"):
            family.setdefault(l["uid"], set()).add(l["parent_uid"])
            family.setdefault(l["parent_uid"], set()).add(l["uid"])

    tn = title_names([l["title"] for l in laws.values()])
    for r in reg:
        r["named_in_law_title"] = tn.get(r["body"], "")
    ctx.progress("references")
    edges = [{"body_id": r["body_id"], "body": r["body"], "creator_law": r["creator_law_uid"], "creator_uid": r["creator_uid"],
              "src_uid": r["creator_uid"], "src_article": r["article"], "src_law": r["creator_law_uid"], "edge": "creates",
              "ambiguous": 0, "force": r["force"], "generic": r["generic"]} for r in reg]
    seen = set()
    n = 0
    for u in common.jsonl(ctx.graph / "units.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("units2", n, 1187468, item=u["uid"])
        if u.get("deleted") or (u["kind"] == "article" and u.get("n_children")):
            continue
        t = u.get("text") or ""
        if not any(s in t for s in SUFFIXES):
            continue
        lw = laws.get(law_of(u["uid"]))
        if not lw:
            continue
        t = mask_titles(t)
        for m in RE_TOKEN.finditer(t):
            i = m.start()
            while i > 0 and re.match(r"[가-힣A-Za-z0-9ㆍ·]", t[i - 1]):
                i -= 1
            tok = t[qualified_start(t, i):m.end()]
            cs = creators.get(tok)
            if not cs:
                ls = local.get(tok)          # a generic name is keyed by (name, creator law): only its own law and its 시행령/시행규칙 refer to it
                if not ls:
                    continue
                pick = [c for c in ls if c["creator_law_uid"] == lw["uid"] or c["creator_law_uid"] in family.get(lw["uid"], ())]
                if not pick:
                    continue
                amb = int(len(pick) > 1)
            else:
                own = [c for c in cs if c["creator_law_uid"] == lw["uid"]]
                fam = [c for c in cs if c["creator_law_uid"] in family.get(lw["uid"], ())]
                pick = cs if len(cs) == 1 else (own or fam or cs)
                amb = int(len(pick) > 1)
            for c in pick:
                key = (c["body_id"], u["uid"])
                if key in seen or u["uid"] == c["creator_uid"]:
                    continue
                seen.add(key)
                edges.append({"body_id": c["body_id"], "body": c["body"], "creator_law": c["creator_law_uid"],
                              "creator_uid": c["creator_uid"], "src_uid": u["uid"], "src_article": article_of(u["uid"]),
                              "src_law": lw["uid"], "edge": "refers", "ambiguous": amb,
                              "force": lw["force"], "generic": c["generic"]})
    edges.sort(key=lambda e: (e["body_id"], e["edge"], e["src_uid"]))
    common.write_tsv(life.out("bodies.tsv"), ["body_id", "body", "creator_law_uid", "creator_law", "kind", "creator_uid", "article",
                                               "how", "sub_body", "generic", "ministry", "force", "creator_promulgated", "named_in_law_title", "sentence"], reg)
    ecols = ["body_id", "body", "creator_law", "creator_uid", "src_uid", "src_article", "src_law", "edge", "ambiguous",
             "force", "generic"]
    common.write_tsv(life.out("body_edges.tsv"), ecols, edges)

    ctx.progress("duplicates")
    dup_same = [{"body": nm, "n_creators": len(cs), "laws": " | ".join(c["creator_law"] for c in cs),
                 "articles": " | ".join(c["creator_uid"] for c in cs)} for nm, cs in sorted(multi.items())]
    common.write_tsv(life.out("duplicate_names.tsv"), ["body", "n_creators", "laws", "articles"], dup_same)
    near = []
    for a, b, why in near_pairs(names):
        near.append({"a": a, "b": b, "why": why, "a_laws": " | ".join(c["creator_law"] for c in creators[a])[:120],
                     "b_laws": " | ".join(c["creator_law"] for c in creators[b])[:120],
                     "a_uid": creators[a][0]["creator_uid"], "b_uid": creators[b][0]["creator_uid"]})
    common.write_tsv(life.out("near_duplicate_names.tsv"), ["a", "b", "why", "a_laws", "b_laws", "a_uid", "b_uid"], near)

    refs = [e for e in edges if e["edge"] == "refers"]
    bylaw = defaultdict(Counter)
    for r in reg:
        bylaw[r["creator_law_uid"]]["bodies_created"] += 1
    for e in refs:
        bylaw[e["src_law"]]["refs_out"] += 1
        if e["src_law"] != e["creator_law"]:
            bylaw[e["creator_law"]]["refs_in_other_laws"] += 1
    lrows = [{"uid": u, "title": laws[u]["title"], "kind": laws[u]["kind"], "ministry": laws[u]["ministry"],
              "force": laws[u]["force"], **{k: c.get(k, 0) for k in ("bodies_created", "refs_out", "refs_in_other_laws")}}
             for u, c in sorted(bylaw.items())]
    common.write_tsv(life.out("law_metrics.bodies.tsv"), ["uid", "title", "kind", "ministry", "force", "bodies_created", "refs_out",
                                                          "refs_in_other_laws"], lrows)
    samples = []
    for g, pool, kf in (("registry", reg, lambda r: r["body_id"]),
                        ("near_duplicate", near, lambda r: r["a"] + "|" + r["b"])):
        rows = [{**r, "key": kf(r)} for r in pool]
        samples += common.merge_judgements(common.sample_rows(rows, "key", ctx.seed), ctx.judged, g)
    scols = ["group", "key", "body", "creator_law_uid", "creator_law", "creator_uid", "how", "generic", "sentence", "a", "b", "why", "a_laws", "b_laws", "src_uid",
             "src_law", "verdict", "reason"]
    common.write_tsv(life.out("samples.tsv"), scols, samples)
    stats = {"seed": ctx.seed, "pinned_at": ctx.pinned_at, "bodies": len(reg), "distinct_names": len(names),
             "sub_bodies": sum(r["sub_body"] for r in reg),
             "by_force": {f: sum(1 for r in reg if r["force"] == f) for f in (IN_FORCE, LATER)},
             "by_how": dict(Counter(r["how"] for r in reg)),
             "names_with_several_creators": len(dup_same), "near_duplicate_pairs": len(near),
             "reference_edges": len(refs), "edges_refers": len(refs), "edges_creates": len(edges) - len(refs), "edges_total": len(edges), "references_from_other_laws": sum(1 for e in refs if e["src_law"] != e["creator_law"]),
             "ambiguous_edges": sum(e["ambiguous"] for e in refs),
             "refs_by_force": {f: sum(1 for e in refs if e["force"] == f) for f in (IN_FORCE, LATER)},
             "generic_names": sum(r["generic"] for r in reg),
             "judged": common.judged_counts(samples)}
    common.write_json(life.out("stats.json"), stats)
    creates = [e for e in edges if e["edge"] == "creates"]
    life.counts = {"bodies": len(reg), "edges_total": len(edges), "edges_refers": len(refs), "edges_creates": len(creates),
                   "near_duplicate_pairs": len(near)}
    life.descriptions = {"edges_total": "rows of body_edges.tsv (edges_refers + edges_creates)",
                         "edges_refers": "rows with edge == refers: a later unit that names a registry body",
                         "edges_creates": "rows with edge == creates: the creating unit of each body (one per body)"}
    return stats
