# SPDX-License-Identifier: Apache-2.0
"""RE1: the article reading bundle.

One bundle per article, five parts, each statement pointing to its source unit:

  mutatis     the articles it applies with 준용, with their text, and the "A는 B로 본다/읽는다" substitutions that the
              pinned rule (extract_rules ``mutatis/1``) found; substitutions are rule-based and marked so
  terms       the defined terms and abbreviations that occur in it (graph terms and term uses), and those it defines
  delegation  the chain down: the lower statute articles that cite it as their basis (시행령, then 시행규칙), the
              행정규칙 and 조례 it delegates to; and the upper articles it cites as its own basis
  effective   the law's promulgation and effective dates, whether its text is later than the pin date (the
              "later text" laws), and the 부칙 provisions that mention the article
  decisions   Constitutional Court annotations in the law text (and decisions of an optional ccourt.jsonl)

Bundles are written per law (``bundles/<law uid>.jsonl``) with a size budget: when a bundle is over the budget its
long texts are cut first, then lists, and ``truncated`` names what was cut. Statistics are split by in-force status.
"""
from __future__ import annotations

import csv
import json
import random
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from lawlean.graph import legal

from . import graphio, impact
from .graphio import Graph, art_of

RULES = {"mutatis": "mutatis/1 (extract_rules) over the graph's 준용 edges", "terms": "graph terms and term uses (stage 02)",
         "delegation": "graph delegation, law.go.kr links and parent-law references (stage 02)",
         "effective": "laws.jsonl dates and parsed 부칙 (stage 01)",
         "decisions": "legal.cc_annotations (03d rule) over the corpus text"}
PARTS = tuple(RULES)
LIMITS = {"target_chars": 1200, "targets": 12, "mutatis": 10, "terms": 24, "term_chars": 240, "lower": 30, "ordinance": 10,
          "admrule": 20, "mentions": 8, "mention_chars": 300, "clause_chars": 300}


# ---------------------------------------------------------------- inputs

class Ctx:
    def __init__(self, g: Graph, er_run: Path, today: str, pending: set[str], ccourt: list[dict], cc_text: dict[str, list[dict]]):
        self.g, self.today, self.pending = g, today, pending
        self.er_run = er_run.name
        self.subs: dict[str, list[dict]] = defaultdict(list)     # unit -> extract_rules mutatis records
        self.terms: dict[str, dict] = {}
        self.uses: dict[str, dict[str, list]] = defaultdict(dict)   # article -> term id -> [units]
        self.defined: dict[str, list[str]] = defaultdict(list)      # article -> ids of the terms it defines
        self.cc: dict[str, list[dict]] = defaultdict(list)
        for k, v in cc_text.items():
            self.cc[k].extend(v)
        for r in ccourt:
            if r.get("target"):
                self.cc[r["target"]].append(dict(r, source=r.get("source") or "ccourt.jsonl"))
        self._law = None
        self._law_buchik: dict | None = None

    def load_mutatis(self, path: Path) -> None:
        for r in graphio.jsonl(path):
            self.subs[r["unit"]].append(r)

    def load_terms(self, run: Path, progress=None) -> None:
        n = 0
        for t in graphio.jsonl(run / "terms.jsonl"):
            self.terms[t["id"]] = {"term": t["term"], "law": t["law_uid"], "defined_in": t["defined_in"], "article": t["article"],
                                   "form": t["form"], "scope": t["scope"], "scope_guessed": bool(t.get("scope_guessed")),
                                   "borrows": bool(t.get("borrows")), "definition": (t.get("definition_text") or "")[:400]}
            self.defined[t["article"]].append(t["id"])
        for u in graphio.jsonl(run / "term_uses.jsonl"):
            n += 1
            a = art_of(u["src"])
            if a:
                self.uses[a].setdefault(u["term_id"], []).append(u["src"])
            if progress and n % 100000 == 0:
                progress({"phase": "term uses", "done": n, "total": 0})

    # ---- text of units
    @lru_cache(maxsize=4096)
    def span(self, art: str) -> tuple:
        a = self.g.arts[art]
        return tuple(graphio.read_span(self.g, a))

    def unit_text(self, uid: str, limit: int) -> tuple[str, bool, bool]:
        """(text, truncated, deleted) of a unit and its sub-units, one line each."""
        art = art_of(uid)
        if art not in self.g.arts:
            return "", False, False
        a = self.g.arts[art]
        title = self.g.laws.get(a.law, {}).get("title", "")
        lines = []
        for u in self.span(art):
            if u["uid"] == uid or u["uid"].startswith(uid + "."):
                label = graphio.article_label(title, u["label_ko"])
                if u["kind"] == "article":
                    lines.append(f"{label}({u.get('title') or ''}) {u.get('text') or ''}".rstrip())
                else:
                    lines.append(f"{label} {u.get('text') or ''}".rstrip())
        text = "\n".join(lines)
        deleted = a.deleted if uid == art else False
        return (text[:limit], len(text) > limit, deleted)

    # ---- law level
    def buchik(self, law: str) -> dict:
        if self._law != law:
            self._law = law
            p = self.g.run / "parsed" / f"{law}.json"
            d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
            self._law_buchik = d
        return self._law_buchik


# ---------------------------------------------------------------- parts

def target_info(ctx: Ctx, uid: str, limit: int) -> dict:
    g = ctx.g
    ta = art_of(uid)
    a = g.arts.get(ta)
    if a is None:
        return {"uid": uid, "missing": True}
    text, cut, _ = ctx.unit_text(uid, limit)
    law = g.laws.get(a.law, {})
    label = a.label
    if uid != ta:
        for u in ctx.span(ta):
            if u["uid"] == uid:
                label = graphio.article_label(law.get("title", ""), u["label_ko"])
                break
    d = {"uid": uid, "article": ta, "law": a.law, "law_title": law.get("title"), "label": label, "title": a.title,
         "text": text}
    if cut:
        d["text_truncated"] = True
    if a.deleted:
        d["deleted"] = True
    if not g.in_force(a.law, ctx.today):
        d["later_text"] = True
    return d


def part_mutatis(ctx: Ctx, uid: str) -> list[dict]:
    g = ctx.g
    out = []
    for e in g.mutatis.get(uid, ()):
        rec = e.get("record") or {}
        item = {"unit": e["src"], "surface": e.get("surface"), "negated": bool(e.get("negated")),
                "status": rec.get("status"), "rule": rec.get("rule"), "targets": []}
        tg = e.get("targets") or []
        for t in tg[:LIMITS["targets"]]:
            item["targets"].append(target_info(ctx, t, LIMITS["target_chars"]))
        if len(tg) > LIMITS["targets"]:
            item["targets_omitted"] = len(tg) - LIMITS["targets"]
        recs = [r for r in ctx.subs.get(e["src"], ()) if _same_application(r, tg)]
        subs = []
        for r in recs:
            for s in r.get("substitutions") or ():
                subs.append({"from": s[0], "to": s[1], "rule_based": True})
        if recs:
            item["scope"] = recs[0].get("scope") or None
            item["sentence"] = recs[0].get("sentence")
            item["partial"] = any(r.get("partial") for r in recs)
        if subs:
            item["substitutions"] = subs
            item["substitutions_rule_based"] = True
        sent = item.get("sentence") or ""
        if sent.count("관하여는") > 1 or "각각 준용" in sent:
            item["uncertain"] = True
            item["why"] = "several 준용 clauses in one sentence; the rule may have kept only some targets"
        elif _range_gap(sent, tg):
            item["uncertain"] = True
            item["why"] = "a range 제N조부터 제M조까지 gave only its end points"
        if not tg and not item["negated"]:
            item["uncertain"] = True
            item["why"] = "no target article found by the rule"
        elif rec.get("status") not in (None, "decided") or item["targets"] and any(t.get("missing") for t in item["targets"]):
            item["uncertain"] = True
        out.append(item)
    return out


RE_RANGE = re.compile(r"제(\d+)조(?:의\d+)?(?:제\d+항)?부터\s*제(\d+)조")


def _range_gap(sentence: str, targets: list[str]) -> bool:
    """True when the sentence names a range of articles but the targets lack the articles between its ends."""
    nums = {int(m.group(1)) for t in targets for m in [re.search(r"\.A(\d+)", t)] if m}
    for m in RE_RANGE.finditer(sentence):
        a, b = int(m.group(1)), int(m.group(2))
        if b - a > 1 and not any(a < n < b for n in nums) and (a in nums or b in nums):
            return True
    return False


def _same_application(r: dict, targets: list[str]) -> bool:
    """A mutatis record belongs to an edge when they share a target uid (or when the edge has none)."""
    if not targets:
        return True
    rt = {t["uid"] for t in r.get("targets") or ()}
    return bool(rt & set(targets)) or not rt


def part_terms(ctx: Ctx, uid: str) -> dict:
    used, defines = [], []
    uses = dict(ctx.uses.get(uid, {}))
    for tid in ctx.defined.get(uid, ()):
        uses.setdefault(tid, [])                    # a defining unit is not listed among the uses of its own term
    for tid, units in uses.items():
        t = ctx.terms.get(tid)
        if t is None:
            continue
        row = {"term": t["term"], "form": t["form"], "scope": t["scope"], "defined_in": t["defined_in"],
               "defined_law": t["law"], "definition": t["definition"][:LIMITS["term_chars"]], "units": sorted(set(units))[:4],
               "n_uses": len(units)}
        if not row["definition"]:
            row["defined_at"] = ctx.unit_text(t["defined_in"], LIMITS["term_chars"])[0]
        if t["form"] not in ("main", "abbr"):
            row["uncertain"] = True
            row["why"] = "term filled in from a delegation (" + t["form"] + ")"
        elif t["scope_guessed"]:
            row["uncertain"] = True
            row["why"] = "scope guessed by rule"
        if t["borrows"]:
            row["borrows"] = True
        (defines if t["article"] == uid else used).append(row)
    key = lambda r: (r["form"] != "main", r["term"], r["defined_in"])
    used.sort(key=key)
    defines.sort(key=key)
    return {"used": used[:LIMITS["terms"]], "n_used": len(used), "defines": defines[:LIMITS["terms"]]}


def _lower_articles(ctx: Ctx, uid: str, depth_max: int = 2) -> list[dict]:
    """Lower statute articles citing ``uid`` as their basis; then the ones citing those (시행규칙 under 시행령)."""
    g = ctx.g
    out, seen, frontier = [], {uid}, [uid]
    for depth in range(1, depth_max + 1):
        nxt = []
        for node in frontier:
            groups: dict[str, list] = defaultdict(list)
            for e in g.rev.get(node, ()):
                if e.kind == "basis":
                    groups[art_of(e.src)].append(e)
            for sa in sorted(groups):
                if sa in seen:
                    continue
                seen.add(sa)
                a = g.arts.get(sa)
                if a is None:
                    continue
                law = g.laws.get(a.law, {})
                out.append({"depth": depth, "article": sa, "law": a.law, "law_title": law.get("title"), "law_kind": law.get("kind"),
                            "label": a.label, "title": a.title, "units": sorted({e.src for e in groups[sa]})[:4],
                            "cites": node, "surface": groups[sa][0].surface,
                            **({"deleted": True} if a.deleted else {}),
                            **({"later_text": True} if not g.in_force(a.law, ctx.today) else {})})
                nxt.append(sa)
        frontier = nxt
    return out


def part_delegation(ctx: Ctx, uid: str, rule_titles: dict) -> dict:
    g = ctx.g
    lower, lcounts = impact.lower_rules(g, uid, rule_titles, LIMITS["ordinance"])
    delegates = []
    for r in lower:
        if r["level"] in ("law", "unresolved"):
            if r["level"] == "law":
                r = dict(r, dst_title=g.laws.get(r["dst"], {}).get("title"))
            delegates.append(r)
    admrule = [r for r in lower if r["level"] == "admrule"][:LIMITS["admrule"]]
    ordinance = [r for r in lower if r["level"] == "ordinance"]
    arts = _lower_articles(ctx, uid)
    upper = []
    seen = set()
    for e in g.fwd_basis.get(uid, ()):
        ua = art_of(e.dst)
        if ua in seen or ua not in g.arts:
            continue
        seen.add(ua)
        a = g.arts[ua]
        upper.append({"article": ua, "law": a.law, "law_title": g.laws.get(a.law, {}).get("title"), "label": a.label,
                      "title": a.title, "unit": e.src, "target_unit": e.dst, "surface": e.surface})
    return {"delegates": delegates, "lower_articles": arts[:LIMITS["lower"]], "n_lower_articles": len(arts),
            "admrule": admrule, "n_admrule": lcounts.get("admrule", 0) + lcounts.get("admrule_notice", 0),
            "ordinance": ordinance, "n_ordinance": lcounts.get("ordinance", 0), "upper": upper[:6]}


RE_MASK = re.compile(r"「[^」]+」(?:\s*제\d+조(?:의\d+)?(?:제\d+항)?(?:제\d+호)?(?:(?:,|ㆍ|및|또는)\s*제\d+조(?:의\d+)?)*)?")


RE_OMITTED = re.compile(r"제\d+조(?:의\d+)?(?:\s*(?:및|,|ㆍ|부터|내지)\s*제\d+조(?:의\d+)?)*\s*(?:까지)?\s*생략")
RE_OWN = re.compile(r"부칙\s*제\d+조(?:의\d+)?(?:제\d+항)?")


def mask_buchik(text: str) -> str:
    """Remove what looks like an article of the main text but is not: other laws' articles (「…」 제N조), the 부칙's own
    articles (부칙 제N조) and omitted-article notes (제2조 및 제3조 생략)."""
    return RE_OWN.sub(" ", RE_OMITTED.sub(" ", RE_MASK.sub(" ", text)))


def law_buchik_index(ctx: Ctx, law: str) -> dict:
    """Per law, computed once: the 부칙 blocks as (promulgation, 시행일 clause, [(label, title, masked text, text)])."""
    d = ctx.buchik(law)
    blocks = []
    for b in d.get("buchik") or []:
        arts = b.get("articles") or [{"label": "", "title": "", "text": b.get("text", "")}]
        clause = (next((a for a in arts if "시행일" in (a.get("title") or "")), None)
                  or next((a for a in arts if "시행한다" in (a.get("text") or "")), None))
        items = []
        for a in arts:
            title = a.get("title") or ""
            if "다른 법령" in title or "다른 법률" in title:
                continue            # these amend other laws: their article numbers are not ours
            text = a.get("text") or ""
            items.append((a.get("label"), title, mask_buchik(text), text, bool(a.get("label"))))
        blocks.append({"promulgation": b.get("promulgation"), "clause": clause, "items": items})
    return {"blocks": blocks, "meta": d.get("meta") or {}}


def part_effective(ctx: Ctx, uid: str, idx: dict) -> dict:
    g = ctx.g
    a = g.arts[uid]
    law = g.laws.get(a.law, {})
    later = not g.in_force(a.law, ctx.today)
    out = {"law": a.law, "promulgated": law.get("promulgated"), "effective": law.get("effective"), "status": law.get("status"),
           "later_text": later, "pending_change_listed": a.law in ctx.pending, "reference_date": ctx.today,
           "amended": [t for t in a.tags][:3]}
    out["law_decisions"] = [dict(r) for r in ctx.cc.get(a.law + ".부칙", ())]
    out["n_buchik_blocks"] = len(idx["blocks"])
    if idx["blocks"]:
        last = next((b for b in reversed(idx["blocks"]) if b["clause"]), idx["blocks"][-1])
        c = last["clause"]
        out["latest_buchik"] = {"promulgation": last["promulgation"],
                                "effective_clause": ({"label": c.get("label"), "text": (c.get("text") or "")[:LIMITS["clause_chars"]]}
                                                     if c else None)}
    pat = re.compile(r"제%s조(?!의\d)" % re.escape(a.label[1:-1]) if "의" not in a.label else
                     r"제%s조의%s(?!\d)" % tuple(re.findall(r"\d+", a.label)))
    mentions = []
    for bi, b in enumerate(idx["blocks"]):
        for label, title, masked, text, labelled in b["items"]:
            # old 부칙 are one block of text: its own article numbers look like ours, so require the 개정규정/종전 wording
            ok = pat.search(masked) if labelled else re.search(pat.pattern + r"[^.]{0,20}(?:개정규정|종전)", masked)
            if ok:
                tr = legal.transitional(text)
                m = {"block": bi, "promulgation": b["promulgation"], "label": label or "(부칙 text)", "title": title,
                     "text": text[:LIMITS["mention_chars"]], "match": "keyword (제N조 in the 부칙 text)", "uncertain": True}
                if tr:
                    m["transitional"] = {"applies_old": tr["applies_old"], "phrase": tr["phrase"]}
                mentions.append(m)
    out["n_mentions"] = len(mentions)
    out["mentions"] = mentions[-LIMITS["mentions"]:]
    return out


def part_decisions(ctx: Ctx, uid: str) -> list[dict]:
    return [dict(r) for r in ctx.cc.get(uid, ())]


# ---------------------------------------------------------------- bundle, budget

def size_of(b: dict) -> int:
    return len(json.dumps(b, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def fit(b: dict, budget: int) -> dict:
    """Reduce a bundle to the budget in steps; ``truncated`` lists what was cut (counted in the size)."""
    b.setdefault("bytes", 0)
    if size_of(b) <= budget:
        return b
    cut: list[str] = []
    b["truncated"] = cut

    def shorten_targets(n):
        for m in b["mutatis"]:
            for t in m["targets"]:
                if len(t.get("text", "")) > n:
                    t["text"] = t["text"][:n]
                    t["text_truncated"] = True
    steps = [
        ("target text 400", lambda: shorten_targets(400)),
        ("definitions 120", lambda: [r.__setitem__("definition", r["definition"][:120]) for r in b["terms"]["used"] + b["terms"]["defines"]]),
        ("target text 150", lambda: shorten_targets(150)),
        ("ordinance 3", lambda: b["delegation"].__setitem__("ordinance", b["delegation"]["ordinance"][:3])),
        ("mentions 3", lambda: b["effective"].__setitem__("mentions", b["effective"]["mentions"][-3:])),
        ("terms 8", lambda: b["terms"].__setitem__("used", b["terms"]["used"][:8])),
        ("lower articles 10", lambda: b["delegation"].__setitem__("lower_articles", b["delegation"]["lower_articles"][:10])),
        ("admrule 5", lambda: b["delegation"].__setitem__("admrule", b["delegation"]["admrule"][:5])),
        ("mutatis 4", lambda: b.__setitem__("mutatis", b["mutatis"][:4])),
        ("target text 0", lambda: shorten_targets(0)),
        ("delegates 5", lambda: b["delegation"].__setitem__("delegates", b["delegation"]["delegates"][:5])),
        ("terms defined 8", lambda: b["terms"].__setitem__("defines", b["terms"]["defines"][:8])),
        ("upper 2", lambda: b["delegation"].__setitem__("upper", b["delegation"]["upper"][:2])),
        ("lower articles 3", lambda: b["delegation"].__setitem__("lower_articles", b["delegation"]["lower_articles"][:3])),
        ("mutatis 1", lambda: b.__setitem__("mutatis", b["mutatis"][:1])),
        ("terms 0", lambda: b["terms"].__setitem__("used", [])),
        ("mentions 0", lambda: b["effective"].__setitem__("mentions", [])),
    ]
    for name, fn in steps:
        fn()
        cut.append(name)
        if size_of(b) <= budget:
            break
    return b


def build_bundle(ctx: Ctx, uid: str, rule_titles: dict, idx: dict, budget: int) -> dict:
    g = ctx.g
    a = g.arts[uid]
    law = g.laws.get(a.law, {})
    b = {"uid": uid, "law": a.law, "law_title": law.get("title"), "label": a.label, "title": a.title,
         "in_force": g.in_force(a.law, ctx.today), "later_text": not g.in_force(a.law, ctx.today),
         "mutatis": part_mutatis(ctx, uid), "terms": part_terms(ctx, uid),
         "delegation": part_delegation(ctx, uid, rule_titles), "effective": part_effective(ctx, uid, idx),
         "decisions": part_decisions(ctx, uid)}
    b["parts"] = [p for p in PARTS if _present(b, p)]
    b["lineage"] = {"graph_run": g.run_id, "extract_rules_run": ctx.er_run, "reference_date": ctx.today, "rules": RULES,
                    "rule_based_marks": "substitutions are rule-based; uncertain links carry uncertain:true"}
    b["bytes"] = 0
    b = fit(b, budget - 8)                          # room for the final byte count
    b["bytes"] = size_of(b)
    return b


def _present(b: dict, part: str) -> bool:
    v = b[part if part != "effective" else "effective"]
    if part == "mutatis":
        return bool(v)
    if part == "terms":
        return bool(v["used"] or v["defines"])
    if part == "delegation":
        return bool(v["delegates"] or v["lower_articles"] or v["admrule"] or v["ordinance"] or v["upper"])
    if part == "effective":
        return bool(v["n_mentions"]) or v["later_text"]
    return bool(v)


# ---------------------------------------------------------------- corpus annotations

def scan_cc(laws: dict[str, dict], repo: Path, progress=None) -> dict[str, list[dict]]:
    """Constitutional Court annotations in the law text ([… 헌법재판소에서 위헌 결정된 …]), by article; same rule as 03d."""
    head = re.compile(r"^#{2,6}\s*제(\d+)조(?:의(\d+))?")
    out: dict[str, list[dict]] = defaultdict(list)
    n = 0
    for uid, l in laws.items():
        n += 1
        if progress and n % 500 == 0:
            progress({"phase": "decisions", "done": n, "total": len(laws)})
        f = repo / l["file"]
        if not f.exists():
            continue
        text = f.read_text(encoding="utf-8")
        if "헌법재판소" not in text:
            continue
        cur = uid
        for ln in text.splitlines():
            m = head.match(ln)
            if m:
                cur = f"{uid}.A{m.group(1)}" + (f"_{m.group(2)}" if m.group(2) else "")
            elif ln.startswith("## 부칙"):
                cur = f"{uid}.부칙"
            if "헌법" in ln and "[" in ln:
                for c in legal.cc_annotations(ln):
                    out[cur].append({"source": "law_text_annotation", **c})
    return out


def run(cfg: dict, path_of, ctx_info: dict, progress) -> dict:
    g = graphio.load_graph(cfg["graph"], progress)
    ws_data = Path(cfg["graph"]).resolve()
    for q in ws_data.parents:
        if (q / "data" / "legalize-kr").is_dir():
            ws_data = q / "data"
            break
    repo = ws_data / "legalize-kr"
    pending: set[str] = set()
    if cfg.get("analyses"):
        p = cfg["analyses"] / "analysis" / "pending_changes.csv"
        if p.exists():
            with p.open(encoding="utf-8", newline="") as fh:
                pending = {r["law"] for r in csv.DictReader(fh)}
    ccourt = list(graphio.jsonl(cfg["ccourt"])) if cfg.get("ccourt") else []
    cc_text = scan_cc(g.laws, repo, progress)
    ctx = Ctx(g, cfg["extract_rules"], cfg["today"], pending, ccourt, cc_text)
    progress({"phase": "records", "done": 0, "total": 0})
    ctx.load_mutatis(cfg["extract_rules"] / "mutatis.jsonl")
    ctx.load_terms(cfg["graph"], progress)
    rule_titles = {e["dst_law"]: e.get("title") for rows in g.lawgo.values() for e in rows
                   if e["type"] == "admrule_delegation" and e.get("dst_law")}
    laws = cfg.get("laws")
    by_law: dict[str, list[str]] = defaultdict(list)
    for uid in g.art_order:
        a = g.arts[uid]
        if laws and a.law not in laws:
            continue
        by_law[a.law].append(uid)
    todo = sum(len(v) for v in by_law.values())
    out_dir = path_of("bundles")
    out_dir.mkdir(parents=True, exist_ok=True)
    index = path_of("bundle_index.jsonl").open("w", encoding="utf-8", newline="\n")
    stat = {"in_force": defaultdict(Counter), "later_text": defaultdict(Counter)}
    sizes = {"in_force": [], "later_text": []}
    over = Counter()
    n = 0
    pools: dict[str, list[str]] = defaultdict(list)
    total_bytes = 0
    for law, uids in by_law.items():
        idx = law_buchik_index(ctx, law)
        with (out_dir / f"{law}.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
            for uid in uids:
                n += 1
                if n % 1000 == 0:
                    progress({"phase": "bundles", "done": n, "total": todo})
                if g.arts[uid].deleted:
                    stat["in_force" if g.in_force(law, ctx.today) else "later_text"]["deleted_skipped"][0] += 1
                    continue
                b = build_bundle(ctx, uid, rule_titles, idx, cfg["budget"])
                line = json.dumps(b, ensure_ascii=False, separators=(",", ":"))
                fh.write(line + "\n")
                grp = "later_text" if b["later_text"] else "in_force"
                s = stat[grp]
                s["bundles"][0] += 1
                for p in b["parts"]:
                    s["part_" + p][0] += 1
                if "truncated" in b:
                    s["truncated"][0] += 1
                    over[grp] += 1
                if b["bytes"] > cfg["budget"]:
                    s["over_budget_after_fit"][0] += 1
                sizes[grp].append(b["bytes"])
                total_bytes += b["bytes"]
                index.write(json.dumps({"uid": uid, "law": law, "bytes": b["bytes"], "parts": b["parts"],
                                        "truncated": b.get("truncated")}, ensure_ascii=False, separators=(",", ":")) + "\n")
                if cfg["sample"]:
                    for feat in features(b):
                        pools[feat].append(uid)
    index.close()
    st = {grp: {k: v[0] for k, v in c.items()} for grp, c in stat.items()}
    size_stats = {grp: size_dist(v) for grp, v in sizes.items()}
    outputs = ["bundle_index.jsonl", "bundles/", "bundle_stats.json", "bundle_report.md"]
    sample = []
    if cfg.get("articles"):
        sample = [{"uid": u, "feature": "given"} for u in cfg["articles"]]
        write_sample(ctx, path_of, sample)
        outputs += ["sample.jsonl", "sample.md"]
    elif cfg["sample"]:
        sample = stratified(pools, cfg["sample"], cfg["seed"])
        write_sample(ctx, path_of, sample)
        outputs += ["sample.jsonl", "sample.md"]
    judged = cfg.get("judgements")
    out_stats = {"budget": cfg["budget"], "bundles_by_status": st, "sizes": size_stats, "total_bytes": total_bytes,
                 "laws_later_text": sum(1 for l in g.laws.values() if l["effective"] > cfg["today"]),
                 "cc_annotation_targets": sum(len(v) for v in cc_text.values()), "ccourt_rows": len(ccourt),
                 "edge_counts": g.counts, "sample": [s["uid"] for s in sample], "judged": judged and judged.get("summary")}
    path_of("bundle_stats.json").write_text(json.dumps(out_stats, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    path_of("bundle_report.md").write_text(report_md(out_stats), encoding="utf-8", newline="\n")
    if judged:
        path_of("judgements.json").write_text(json.dumps(judged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        outputs.append("judgements.json")
    progress({"phase": "done", "done": 1, "total": 1})
    return {"counts": {"bundles": n, "bytes": total_bytes, **{f"{k}_bundles": v.get("bundles", 0) for k, v in st.items()}},
            "stats": out_stats, "outputs": outputs}


def features(b: dict) -> list[str]:
    f = []
    if any(m.get("substitutions") for m in b["mutatis"]):
        f.append("substitutions")
    elif b["mutatis"]:
        f.append("mutatis")
    if b["decisions"]:
        f.append("decisions")
    if b["effective"]["n_mentions"]:
        f.append("buchik_mentions")
    if b["later_text"]:
        f.append("later_text")
    d = b["delegation"]
    if d["admrule"] or d["ordinance"]:
        f.append("admrule_ordinance")
    if d["lower_articles"]:
        f.append("lower_articles")
    if b["terms"]["defines"]:
        f.append("defines_terms")
    if b["terms"]["used"]:
        f.append("terms")
    return f or ["plain"]


def stratified(pools: dict[str, list[str]], n: int, seed: int) -> list[dict]:
    """n distinct articles, taken in turn from the feature pools (rarest first) so that every part is judged."""
    rnd = random.Random(seed)
    order = sorted(pools, key=lambda k: (len(pools[k]), k))
    picked: list[dict] = []
    seen: set[str] = set()
    i = 0
    while len(picked) < n and any(pools.values()):
        k = order[i % len(order)]
        i += 1
        pool = pools[k]
        while pool:
            u = pool.pop(rnd.randrange(len(pool)))
            if u not in seen:
                seen.add(u)
                picked.append({"uid": u, "feature": k})
                break
        if i > 100 * n:
            break
    return picked


def size_dist(xs: list[int]) -> dict:
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    n = len(s)
    q = lambda p: s[min(n - 1, int(p * n))]
    return {"n": n, "total": sum(s), "mean": round(sum(s) / n), "p50": q(0.5), "p90": q(0.9), "p99": q(0.99), "max": s[-1]}


def report_md(st: dict) -> str:
    L = ["# Article reading bundles (RE1)", "",
         "Review aid, not legal advice. Each statement points to its source unit; substitutions and keyword matches are "
         "rule-based and marked. `later_text` laws are not yet in force at the reference date.", "",
         f"Budget per bundle: {st['budget']:,} bytes. Total: {st['total_bytes']:,} bytes.", "",
         "## Sizes (bytes per bundle)", "", "| status | n | total | mean | p50 | p90 | p99 | max |", "|---|---|---|---|---|---|---|---|"]
    for grp, d in st["sizes"].items():
        if d["n"]:
            L.append(f"| {grp} | {d['n']:,} | {d['total']:,} | {d['mean']:,} | {d['p50']:,} | {d['p90']:,} | {d['p99']:,} | {d['max']:,} |")
    L += ["", "## Parts present", "", "| status | bundles | " + " | ".join(PARTS) + " | cut to budget |", "|---|---|" + "---|" * (len(PARTS) + 1)]
    for grp, c in st["bundles_by_status"].items():
        L.append(f"| {grp} | {c.get('bundles', 0):,} | " + " | ".join(f"{c.get('part_' + p, 0):,}" for p in PARTS) +
                 f" | {c.get('truncated', 0):,} |")
    L += ["", f"Laws with later text: {st['laws_later_text']}. Constitutional Court annotations found in the text: "
          f"{st['cc_annotation_targets']} (decision file rows: {st['ccourt_rows']})."]
    return "\n".join(L) + "\n"


def write_sample(ctx: Ctx, path_of, sample: list[dict]) -> None:
    """sample.jsonl (the bundles) and sample.md (each bundle beside the source text) for hand judgement."""
    g = ctx.g
    bundles = []
    md = ["# Bundle sample for judgement", ""]
    rule_titles = {e["dst_law"]: e.get("title") for rows in g.lawgo.values() for e in rows
                   if e["type"] == "admrule_delegation" and e.get("dst_law")}
    for s in sample:
        uid = s["uid"]
        idx = law_buchik_index(ctx, g.arts[uid].law)
        b = build_bundle(ctx, uid, rule_titles, idx, 10**9)
        bundles.append(b)
        text, _, _ = ctx.unit_text(uid, 6000)
        md += [f"## {uid} {b['law_title']} {b['label']} {b['title']} [{s.get('feature')}]", "", "```", text, "```", "", "```json",
               json.dumps({k: b[k] for k in ("mutatis", "terms", "delegation", "effective", "decisions")}, ensure_ascii=False, indent=1)[:9000],
               "```", ""]
    with path_of("sample.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for b in bundles:
            fh.write(json.dumps(b, ensure_ascii=False, separators=(",", ":")) + "\n")
    path_of("sample.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
