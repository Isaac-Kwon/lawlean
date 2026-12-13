# SPDX-License-Identifier: Apache-2.0
"""PA3: plain-language and style review candidates by a pinned rule table (`vocab/style_rules.tsv`).

Rules are regexes with a stated source or reason (column `basis`: practice (unverified) = drafting practice following the 법제처 plain-statute guidance, title and edition not verified,
reason = a stated reason only). `match` rules count occurrences in the text of a unit; `mixed` rules fire once per article that
holds both patterns. Citation wording ("제5조제1항에 의하여", "「법」 제3조") is scrubbed to § before matching: it belongs to q7.
Results are review candidates: older laws use the old wording legitimately. Per rule: counts split by in force at the pin, per
ministry, per law, and per promulgation year (law-level date), so that the share of laws revised after a given guidance date can be
read off the year table; no guidance date is assumed here.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

from . import common
from .common import IN_FORCE, LATER, Ctx, article_of, law_of

GRAPH_FILES = ("units.jsonl",)
RULE_FILES: tuple = ()
RULES_FILE = Path(__file__).resolve().parents[2] / "vocab" / "style_rules.tsv"
EXTRA_INPUTS = ("vocab/style_rules.tsv",)
RE_CITE = re.compile(r"(?:「[^」]*」\s*)?(?:(?:이\s*)?(?:법|영|규칙|조례)\s*)?"
                     r"(?:(?:제\d+조(?:의\d+)?|전\d*조|같은\s*조|이\s*조)(?:제\d+항|제\d+호|전항|같은\s*항|이\s*항)*(?:제\d+호)?(?:[가-힣]목)?"
                     r"|(?:제\d+항|전항|같은\s*항|이\s*항|제\d+호|전호|같은\s*호)(?:제\d+호)?(?:[가-힣]목)?)"
                     r"(?:\s*(?:및|또는|,|ㆍ|부터|까지)\s*제\d+(?:조|항|호)(?:의\d+)?(?:제\d+항)?(?:제\d+호)?)*(?:의\s*규정)?\s*")
RE_QUOTE = re.compile(r"「[^」]*」")


def load_rules(path: Path = RULES_FILE) -> list[dict]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    head = lines[0].split("\t")
    rules = []
    for ln in lines[1:]:
        r = dict(zip(head, ln.split("\t")))
        r["re"] = re.compile(r["pattern"])
        r["re_b"] = re.compile(r["pattern_b"]) if r.get("pattern_b") else None
        rules.append(r)
    return rules


def scrub(text: str) -> str:
    """Citation wording and 「law names」 are replaced by § (q7's field)."""
    return RE_CITE.sub("§", RE_QUOTE.sub("§", text))


def match_rules(text: str, rules: list[dict]) -> dict[str, int]:
    s = scrub(text)
    return {r["id"]: n for r in rules if r["kind"] == "match" for n in [len(r["re"].findall(s))] if n}


def mixed_hits(a: str, b: str, text_by_unit: list[tuple[str, str]], rule: dict) -> tuple[str, str] | None:
    """(uid with pattern A, uid with pattern B) when one article holds both, else None."""
    ua = ub = ""
    for uid, t in text_by_unit:
        s = scrub(t)
        if not ua and rule["re"].search(s):
            ua = uid
        if not ub and rule["re_b"].search(s):
            ub = uid
    return (ua, ub) if ua and ub else None


def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    rules = load_rules()
    mixed = [r for r in rules if r["kind"] == "mixed"]
    count = defaultdict(Counter)           # law uid -> rule id -> occurrences
    units_hit = defaultdict(Counter)       # law uid -> rule id -> units with a hit
    first = {}                             # (rule id, law uid) -> first (uid, snippet)
    items: list[dict] = []
    per_rule_units = defaultdict(list)     # rule -> [(uid, snippet)] for the samples
    art_units: list[tuple[str, str]] = []
    cur_art = None
    n = 0

    def flush():
        if not art_units:
            return
        lu = law_of(art_units[0][0])
        for r in mixed:
            hit = mixed_hits(r["pattern"], r["pattern_b"], art_units, r)
            if hit:
                count[lu][r["id"]] += 1
                units_hit[lu][r["id"]] += 1
                per_rule_units[r["id"]].append((art_units[0][0].rsplit(".", 0)[0] and article_of(art_units[0][0]),
                                                f"A:{hit[0]} B:{hit[1]}", lu))

    for u in common.jsonl(ctx.graph / "units.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("units", n, 1187468, item=u["uid"])
        if u.get("deleted") or (u["kind"] == "article" and u.get("n_children")):
            continue
        t = u.get("text") or ""
        if not t:
            continue
        lu = law_of(u["uid"])
        if lu not in laws:
            continue
        art = article_of(u["uid"])
        if art != cur_art:
            flush()
            art_units, cur_art = [], art
        if mixed:
            art_units.append((u["uid"], t))
        s = scrub(t)
        for r in rules:
            if r["kind"] != "match":
                continue
            ms = list(r["re"].finditer(s))
            if ms:
                count[lu][r["id"]] += len(ms)
                units_hit[lu][r["id"]] += 1
                m = ms[0]
                per_rule_units[r["id"]].append((u["uid"], s[max(0, m.start() - 25):m.end() + 25].replace("\n", " "), lu))
    flush()

    rid = [r["id"] for r in rules]
    lrows = []
    for u, l in sorted(laws.items()):
        c = count.get(u, Counter())
        lrows.append({"uid": u, "title": l["title"], "kind": l["kind"], "ministry": l["ministry"], "force": l["force"],
                      "promulgated": l.get("promulgated") or "", **{f"n_{i}": c.get(i, 0) for i in rid},
                      "rules_hit": sum(1 for i in rid if c.get(i)), "total": sum(c.values())})
    common.write_tsv(life.out("law_metrics.style.tsv"),
                     ["uid", "title", "kind", "ministry", "force", "promulgated", *[f"n_{i}" for i in rid], "rules_hit", "total"], lrows)

    rtab = []
    for r in rules:
        occ = {f: sum(count[u].get(r["id"], 0) for u in laws if laws[u]["force"] == f) for f in (IN_FORCE, LATER)}
        nl = {f: sum(1 for u in laws if laws[u]["force"] == f and count[u].get(r["id"])) for f in (IN_FORCE, LATER)}
        rtab.append({"id": r["id"], "label": r["label"], "kind": r["kind"], "basis": r["basis"],
                     "occurrences": occ[IN_FORCE] + occ[LATER], "occurrences_in_force": occ[IN_FORCE],
                     "occurrences_not_yet": occ[LATER], "laws": nl[IN_FORCE] + nl[LATER], "laws_in_force": nl[IN_FORCE],
                     "laws_not_yet": nl[LATER],
                     "share_of_in_force_laws": round(nl[IN_FORCE] / max(1, sum(1 for l in laws.values() if l["force"] == IN_FORCE)), 4),
                     "suggestion": r["suggestion"], "source": r["source"]})
    common.write_tsv(life.out("rule_counts.tsv"), list(rtab[0]), rtab)

    bymin = defaultdict(Counter)
    for u, l in laws.items():
        for i, k in count.get(u, {}).items():
            bymin[(l["ministry"] or "(none)", l["force"])][i] += k
    common.write_tsv(life.out("by_ministry.tsv"), ["ministry", "force", *rid],
                     ({"ministry": m, "force": f, **c} for (m, f), c in sorted(bymin.items())))
    byyear = defaultdict(Counter)
    for u, l in laws.items():
        y = (l.get("promulgated") or "")[:4] or "(none)"
        byyear[(y, l["force"])]["laws"] += 1
        for i in rid:
            if count.get(u, {}).get(i):
                byyear[(y, l["force"])][i] += 1
    common.write_tsv(life.out("by_promulgation_year.tsv"), ["year", "force", "laws", *rid],
                     ({"year": y, "force": f, **c} for (y, f), c in sorted(byyear.items())))

    samples = []
    for r in rules:
        rows = [{"key": f"{uid}|{snip[:30]}", "uid": uid, "snippet": snip, "law": laws[lu]["title"], "force": laws[lu]["force"]}
                for uid, snip, lu in per_rule_units[r["id"]]]
        samples += common.merge_judgements(common.sample_rows(rows, "key", ctx.seed), ctx.judged, r["id"])
    common.write_tsv(life.out("samples.tsv"), ["group", "key", "law", "uid", "force", "snippet", "verdict", "reason"], samples)
    stats = {"seed": ctx.seed, "pinned_at": ctx.pinned_at, "rules": len(rules), "laws": len(laws),
             "laws_with_any_hit": sum(1 for r in lrows if r["total"]), "occurrences": sum(r["total"] for r in lrows),
             "per_rule": {r["id"]: {"occurrences": r["occurrences"], "laws": r["laws"]} for r in rtab},
             "judged": common.judged_counts(samples),
             "note": "citation wording is scrubbed (q7); the year table is by law-level promulgation date, no guidance date is assumed"}
    common.write_json(life.out("stats.json"), stats)
    life.counts = {"rules": len(rules), "occurrences": stats["occurrences"], "laws_with_any_hit": stats["laws_with_any_hit"]}
    return stats
