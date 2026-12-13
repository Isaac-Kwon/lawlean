# SPDX-License-Identifier: Apache-2.0
"""PA7: scope classes of delegation clauses, on the records of lawlean.extract.delegation (extract_rules run).

Classes (rules in data/delegation_scope_rules.tsv, first match wins, each with a reason; `context` is a regex over
"<unit uid> <sentence>"):
  stated      the delegated matters are listed or an attribute is named (기준, 요건, 금액, 기간 ... or "다음 각 호")
  partial     a topic, set or category is named but left open ("~에 필요한 사항", "~으로 정하는 경우/시설/사유")
  blanket     only a generic remainder ("그 밖에 필요한 사항", "정하는 사항") is named
  procedure   "~으로 정하는 바에 따라": how the sentence's own act is done; reported apart
  unclassified  the extractor found no object (status undecided)
Review candidate: a blanket clause in a 법률 whose sentence or whose article title speaks of penalties or duties
(PENAL, DUTY words below): the delegation-specificity requirement of 헌법 제75조 may not be met. The candidate flag is a
reading aid; the legal judgement is for the reader (a "시행에 필요한 사항" clause is also common and often harmless).
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

from . import common
from .common import IN_FORCE, LATER, Ctx

GRAPH_FILES = ("units.jsonl",)
RULE_FILES = ("delegations.jsonl",)
CLASSES = ("stated", "partial", "blanket", "procedure", "unclassified")
RULES_FILE = Path(__file__).resolve().parents[2] / "vocab" / "delegation_scope_rules.tsv"
EXTRA_INPUTS = ("vocab/delegation_scope_rules.tsv",)
# words that mark a penalty or a duty (reason: 벌칙 = 형벌/과태료/과징금 vocabulary; a duty is named by 준수사항,
# 의무 or 금지 in the sentence or in the article title; plain 하여야 한다 is too common to tell)
PENAL = re.compile(r"벌칙|벌금|징역|과태료|과징금|처벌|형벌|이행강제금|벌점")
DUTY = re.compile(r"준수|지켜야|의무|금지")


def load_rules() -> list[dict]:
    rules = []
    for r in common.read_tsv(RULES_FILE):
        r["re"] = re.compile(r["pattern"])
        r["ctx"] = re.compile(r["context"]) if r["context"] else None
        rules.append(r)
    return rules


def classify(what: str | None, status: str, rules: list[dict], why: str | None = None, context: str = "") -> tuple[str, str, str]:
    """-> (class, rule id, subtype). An undecided record keeps the extractor's reason as subtype."""
    if status != "decided" or not what:
        return "unclassified", "NONE", why or "no_object"
    w = re.sub(r"\s+", " ", what).strip()
    for r in rules:
        if r["re"].search(w) and (r["ctx"] is None or r["ctx"].search(context)):
            return r["class"], r["id"], r["subtype"]
    return "unclassified", "NONE", "no_rule"


def instrument_group(i: str) -> str:
    if i == "대통령령":
        return "대통령령"
    if i == "조례":
        return "조례"
    if i.endswith("부령") or i == "총리령":
        return "부령"
    return "기타"


def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    rules = load_rules()
    titles = {}
    n = 0
    for u in common.jsonl(ctx.graph / "units.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("units", n, 1187468, item=u["uid"])
        if u["kind"] == "article":
            titles[u["uid"]] = u.get("title") or ""
    items = []
    for d in common.jsonl(ctx.rules / "delegations.jsonl"):
        lw = laws.get(d["law"])
        if lw is None:
            continue
        cls, rid, sub = classify(d["what"], d["status"], rules, d.get("why"), d["unit"] + " " + d["sentence"])
        atitle = titles.get(d["article"], "")
        sent = d["sentence"]
        penal = bool(PENAL.search(sent) or PENAL.search(atitle))
        duty = bool(DUTY.search(sent) or DUTY.search(atitle))
        cand = int(cls == "blanket" and lw["kind"] == "법률" and (penal or duty))
        items.append({
            "uid": d["unit"], "article": d["article"], "article_title": atitle, "law_uid": lw["uid"], "law": lw["title"],
            "law_kind": lw["kind"], "ministry": lw["ministry"], "force": lw["force"], "instrument": d["instrument"],
            "instrument_group": instrument_group(d["instrument"]), "class": cls, "rule": rid, "subtype": sub,
            "what": d["what"], "penal": int(penal), "duty": int(duty), "candidate": cand,
            "sentence": sent[:300]})
    items.sort(key=lambda r: (r["uid"], r["instrument"], r["sentence"]))
    cols = ["uid", "article", "article_title", "law_uid", "law", "law_kind", "ministry", "force", "instrument",
            "instrument_group", "class", "rule", "subtype", "what", "penal", "duty", "candidate", "sentence"]
    common.write_tsv(life.out("delegations.scope.tsv"), cols, items)

    bylaw: dict = defaultdict(Counter)
    for r in items:
        bylaw[r["law_uid"]][r["class"]] += 1
        bylaw[r["law_uid"]]["candidate"] += r["candidate"]
        bylaw[r["law_uid"]]["total"] += 1
    lrows = []
    for u, c in sorted(bylaw.items()):
        l = laws[u]
        lrows.append({"uid": u, "title": l["title"], "kind": l["kind"], "ministry": l["ministry"], "force": l["force"],
                      "n_delegations": c["total"], **{f"n_{k}": c.get(k, 0) for k in CLASSES},
                      "blanket_share": round(c.get("blanket", 0) / c["total"], 4), "candidates": c["candidate"]})
    common.write_tsv(life.out("law_metrics.delegation_scope.tsv"),
                     ["uid", "title", "kind", "ministry", "force", "n_delegations", *[f"n_{k}" for k in CLASSES],
                      "blanket_share", "candidates"], lrows)

    by_min: dict = defaultdict(Counter)
    for r in items:
        by_min[(r["ministry"] or "(none)", r["force"])][r["class"]] += 1
        by_min[(r["ministry"] or "(none)", r["force"])]["candidate"] += r["candidate"]
    common.write_tsv(life.out("by_ministry.tsv"), ["ministry", "force", *CLASSES, "candidate"],
                     ({"ministry": m, "force": f, **c} for (m, f), c in sorted(by_min.items())))

    samples = []
    for k in CLASSES:
        rows = [{**r, "key": f"{r['uid']}|{r['instrument']}|{r['sentence'][:40]}"} for r in items if r["class"] == k]
        samples += common.merge_judgements(common.sample_rows(rows, "key", ctx.seed), ctx.judged, k)
    cand_rows = [{**r, "key": f"{r['uid']}|{r['instrument']}|{r['sentence'][:40]}"} for r in items if r["candidate"]]
    samples += common.merge_judgements(common.sample_rows(cand_rows, "key", ctx.seed), ctx.judged, "candidate")
    common.write_tsv(life.out("samples.tsv"), ["group", "key", "law", "uid", "article", "article_title", "class", "rule", "what",
                                                "force", "instrument", "sentence", "verdict", "reason"], samples)

    stats = {"seed": ctx.seed, "pinned_at": ctx.pinned_at, "records": len(items),
             "classes": dict(Counter(r["class"] for r in items)),
             "classes_by_force": {f: dict(Counter(r["class"] for r in items if r["force"] == f)) for f in (IN_FORCE, LATER)},
             "by_instrument_group": {g: dict(Counter(r["class"] for r in items if r["instrument_group"] == g))
                                     for g in ("대통령령", "부령", "조례", "기타")},
             "rules": dict(Counter(r["rule"] for r in items)),
             "unclassified_reasons": dict(Counter(r["subtype"] for r in items if r["class"] == "unclassified")),
             "candidates": sum(r["candidate"] for r in items),
             "candidates_by_force": {f: sum(r["candidate"] for r in items if r["force"] == f) for f in (IN_FORCE, LATER)},
             "laws_with_candidates": sum(1 for r in lrows if r["candidates"]),
             "judged": common.judged_counts(samples)}
    common.write_json(life.out("stats.json"), stats)
    life.counts = {"records": len(items), **stats["classes"], "candidates": stats["candidates"]}
    return stats
