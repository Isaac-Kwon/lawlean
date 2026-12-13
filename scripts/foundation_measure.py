#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""ADR 0004 measurements: how sym answers name their predicates, and how many occurrences could bind to the
hand-written foundation (lean/Lawlean/{Base,Foundation,CivilAct,Constitution}). No LLM calls; read-only on the
input run.

Input : a batch-recover run (default: the 155,828 mapped Haiku answers of 20261212-172223-batch-recover-45d7).
Output: <workspace>/out/runs/<id>-foundation_measure/
          measurements.json   all numbers quoted in docs/adr/0004-foundation-in-pipeline.md
          report.md           the same, readable
          sample.tsv          seeded hand sample (empty `judgment` column) of binding candidates and synonym pairs
          missing.tsv         unbound names ranked by the number of laws that use them

  python scripts/foundation_measure.py [--run RUN_DIR] [--sample-per-tier 40] [--seed 20261212]
  python scripts/foundation_measure.py score --sample docs/adr/0004-hand-sample.tsv   # precision from judgments

Binding tiers (a candidate, never an applied rename):
  exact     the predicate name equals a foundation name
  norm      equal after folding middle dots, spaces and a short list of light suffixes (등, 함, 됨, 하는것, 행위, 여부)
  def_isa   a `def` whose body starts with a foundation predicate applied to its first parameter (→ isa by definition)
  head      the name ends with a foundation name of 2+ characters (→ isa candidate: 외국인근로자 → 근로자)
  none      nothing of the above
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.lean.symir import CORE_ROLES, MIDDLE_DOTS, Parser, SymError  # noqa: E402
from lawlean.quality.runio import ROOT, pins, workspace  # noqa: E402
from lawlean.quality.stagerun import stage_run, write_text  # noqa: E402

DEFAULT_RUN = "20261212-172223-batch-recover-45d7"
SEED = 20261212
LEAN = ROOT / "lean" / "Lawlean"
LIGHT_SUFFIXES = ("하는것", "행위", "여부", "등", "함", "됨")
# Effect constructors of Lawlean.Foundation.Effect and the words that name them in statutes
EFFECT_WORDS = {
    "criminalPenalty": ("징역", "금고", "벌금", "구류", "과료", "몰수", "형벌"),
    "administrativeFine": ("과태료",),
    "sanctionDisposition": ("과징금", "영업정지", "업무정지", "제재처분"),
    "void": ("무효",),
    "voidable": ("취소",),
    "notOpposable": ("대항",),
    "damages": ("손해배상", "배상책임"),
    "dismissal": ("각하",),
    "evidenceExcluded": ("증거능력", "증거로할수없"),
}
PERIOD_WORDS = ("기간", "기한", "이내", "만료", "경과", "초일")
_ATOM = re.compile(r"([0-9A-Za-z_가-힣" + MIDDLE_DOTS + r"]+)\s*\(([^()]*)\)")
_FOLD = str.maketrans({c: "" for c in MIDDLE_DOTS + " _"})


# ---------------------------------------------------------------- foundation inventory

def foundation_inventory() -> dict[str, dict]:
    """name → {arity, gloss, layer, module}. Base vocabulary (generated from vocab/, hand-curated list) plus the
    opaque words the hand-written Foundation / CivilAct / Constitution modules add."""
    inv: dict[str, dict] = {}
    for ln in (ROOT / "vocab" / "base_terms.resolved.jsonl").open(encoding="utf-8"):
        r = json.loads(ln)
        inv[r["name"]] = {"arity": 1 if r["sig"] == "P" else 2, "gloss": r.get("gloss") or "", "layer": "base",
                          "module": r["module"], "surface": (r.get("surface") or r["name"]).replace(" ", "")}
    pat = re.compile(r"^\s*opaque\s+«([^»]+)»\s*:\s*(.+?)\s*(?:--\s*(.*))?$")
    for d in ("Foundation", "CivilAct", "Constitution"):
        for p in sorted((LEAN / d).glob("*.lean")):
            prev = ""
            for line in p.read_text(encoding="utf-8").splitlines():
                m = pat.match(line)
                if m and m.group(1) not in inv:
                    ty = m.group(2)
                    arity = 1 if ty.startswith("Pred") else 2 if ty.startswith("Rel") else ty.count("Entity")
                    gloss = m.group(3) or re.sub(r"^/--\s*|\s*-/$", "", prev)
                    if "Nat" not in ty.split("→")[-1]:
                        inv[m.group(1)] = {"arity": arity, "gloss": gloss, "layer": "foundation",
                                           "module": f"{d}/{p.stem}", "surface": m.group(1)}
                prev = line.strip()
    return inv


def subject_class_words() -> set[str]:
    txt = (LEAN / "Foundation" / "Subject.lean").read_text(encoding="utf-8")
    body = txt.split("def holds", 1)[1].split("def SoundFor", 1)[0]
    return set(re.findall(r"«([^»]+)»", body))


def law_defined_terms(terms: Path) -> set[tuple[str, str]]:
    """(law uid, folded term) for every term a law defines itself (stage 02 terms.jsonl). A predicate named after
    such a term means the law's definition, which may narrow, widen or replace the foundation word."""
    out = set()
    if terms and terms.exists():
        with terms.open(encoding="utf-8") as fh:
            for ln in fh:
                r = json.loads(ln)
                if not r.get("borrows"):
                    out.add((r["law_uid"], fold(r["term"])))
    return out


def fold(name: str) -> str:
    return name.translate(_FOLD)


def norm(name: str) -> str:
    n = fold(name)
    for s in LIGHT_SUFFIXES:
        if n.endswith(s) and len(n) > len(s) + 1:
            return n[: -len(s)]
    return n


# ---------------------------------------------------------------- answers

def formulas(ans: dict):
    for n in ans.get("norms") or []:
        if isinstance(n, dict):
            for k in ("subject", "cond", "act", "exempt", "alt"):
                if isinstance(n.get(k), str):
                    yield n[k]
    for s in ans.get("sanctions") or []:
        if isinstance(s, dict):
            for k in ("subject", "trigger"):
                if isinstance(s.get(k), str):
                    yield s[k]
            for c in s.get("cap") or []:
                if isinstance(c, dict) and isinstance(c.get("when"), str):
                    yield c["when"]
    for d in ans.get("deemings") or []:
        if isinstance(d, dict) and isinstance(d.get("who"), str):
            yield d["who"]
    for v in ans.get("vocab") or []:
        if isinstance(v, dict) and v.get("kind") == "def" and isinstance(v.get("def"), str):
            yield v["def"]


def atoms_of(text: str, bad: Counter) -> list[tuple[str, int]]:
    try:
        tree = Parser(text).parse()
    except (SymError, RecursionError, IndexError):
        bad["unparsed_formulas"] += 1
        return [(m.group(1), len([a for a in m.group(2).split(",") if a.strip()])) for m in _ATOM.finditer(text)]
    out = []

    def walk(t):
        if isinstance(t, tuple):
            if t[:1] == ("atom",):
                out.append((t[1], len(t[2])))
                return
            for x in t[1:]:
                walk(x)
        elif isinstance(t, list):
            for x in t:
                walk(x)
    walk(tree)
    return out


def mapped_answers(run: Path):
    """The mapped (recovered) answers of every config of a batch-recover run."""
    for p in sorted((run / "sym_run").glob("*/answers.jsonl")):
        with p.open(encoding="utf-8") as fh:
            for ln in fh:
                r = json.loads(ln)
                if r.get("recovered") and isinstance(r.get("answer"), dict):
                    yield r


# ---------------------------------------------------------------- binding

class Binder:
    def __init__(self, inv: dict[str, dict]):
        self.inv = inv
        self.by_norm: dict[str, str] = {}
        for name, e in inv.items():
            for k in {norm(name), norm(e["surface"])}:
                self.by_norm.setdefault(k, name)
        # heads: foundation names of 2+ characters; single-character words (형, 소, 범죄 is 2) are too ambiguous
        self.heads = sorted((n for n in inv if len(fold(n)) >= 2), key=len, reverse=True)

    def bind(self, name: str, decl: dict | None) -> tuple[str, str]:
        if name in self.inv:
            return "exact", name
        k = norm(name)
        if k in self.by_norm:
            return "norm", self.by_norm[k]
        if decl and decl.get("kind") == "def" and isinstance(decl.get("def"), str) and decl.get("params"):
            m = _ATOM.match(decl["def"].strip().lstrip("(").strip())
            if m and m.group(1) in self.inv and m.group(2).split(",")[0].strip() == decl["params"][0]:
                return "def_isa", m.group(1)
        f = fold(name)
        for h in self.heads:
            if f.endswith(fold(h)) and len(f) > len(fold(h)):
                return "head", h
        return "none", ""


# ---------------------------------------------------------------- main measurement

def measure(run: Path, per_tier: int, seed: int, terms: Path | None = None) -> tuple[dict, list[dict], list[list]]:
    inv = foundation_inventory()
    defined = law_defined_terms(terms)
    law_defined_occ = Counter()           # tier → occurrences whose name the answer's law defines itself
    law_defined_names = Counter()         # foundation name → laws redefining it (exact/norm tier)
    law_defined_seen = set()
    subj = subject_class_words()
    binder = Binder(inv)
    bad = Counter()
    n_ans = 0
    occ = Counter()                       # (name) → occurrences (non-core)
    occ_arity = Counter()                 # (name, arity)
    laws_of = defaultdict(set)            # name → laws that use it
    decl_laws = defaultdict(set)          # name → laws that declare it
    decls = {}                            # (law, name) → a declaration (first seen)
    gloss_names = defaultdict(set)        # normalised gloss → names (cross-law)
    core = 0
    declared_kinds = Counter()
    redeclared_base = Counter()           # base names declared anyway in vocab (despite the lexicon)
    pairs_law_name = set()
    pairs_law_name_arity = set()
    tier_occ = Counter()
    tier_names = defaultdict(set)
    tier_arity_mismatch = Counter()
    subj_occ = Counter()
    effect_occ = Counter()
    effect_names = defaultdict(set)
    period_occ = 0
    samples = defaultdict(list)           # tier → reservoir of (law, key, name, arity, target, formula)
    seen_by_tier = Counter()
    rng = random.Random(seed)
    for r in mapped_answers(run):
        n_ans += 1
        ans, law = r["answer"], r["law"]
        vmap = {}
        for v in ans.get("vocab") or []:
            if isinstance(v, dict) and isinstance(v.get("name"), str):
                vmap.setdefault(v["name"], v)
                declared_kinds[v.get("kind")] += 1
                decl_laws[v["name"]].add(law)
                decls.setdefault((law, v["name"]), v)
                if v["name"] in inv and inv[v["name"]]["layer"] == "base":
                    redeclared_base[v["name"]] += 1
                g = v.get("gloss") or v.get("phrase") or v.get("def") or ""
                g = re.sub(r"\b[a-z][0-9']?\b", "", g)
                g = re.sub(r"[\s,.()·ㆍ'\"「」]", "", g)
                if len(g) >= 6:
                    gloss_names[g].add(v["name"])
        for text in formulas(ans):
            for name, ar in atoms_of(text, bad):
                if name in CORE_ROLES:
                    core += 1
                    continue
                occ[name] += 1
                occ_arity[(name, ar)] += 1
                laws_of[name].add(law)
                pairs_law_name.add((law, name))
                pairs_law_name_arity.add((law, name, ar))
                d = vmap.get(name) or decls.get((law, name))
                tier, tgt = binder.bind(name, d)
                tier_occ[tier] += 1
                tier_names[tier].add(name)
                if tier in ("exact", "norm") and inv[tgt]["arity"] != ar:
                    tier_arity_mismatch[tier] += 1
                if (law, fold(name)) in defined:
                    law_defined_occ[tier] += 1
                    if tier in ("exact", "norm") and (law, tgt) not in law_defined_seen:
                        law_defined_seen.add((law, tgt))
                        law_defined_names[tgt] += 1
                if tier in ("exact", "norm") and tgt in subj:
                    subj_occ[tgt] += 1
                f = fold(name)
                for eff, words in EFFECT_WORDS.items():
                    if any(w in f for w in words):
                        effect_occ[eff] += 1
                        effect_names[eff].add(name)
                        break
                if any(w in f for w in PERIOD_WORDS):
                    period_occ += 1
                if tier != "none":
                    seen_by_tier[tier] += 1
                    item = (law, r["key"], name, ar, tgt, text[:220], json.dumps(
                        {k: (d or {}).get(k) for k in ("kind", "gloss", "def", "phrase") if (d or {}).get(k)},
                        ensure_ascii=False)[:220])
                    res = samples[tier]
                    if len(res) < per_tier:
                        res.append(item)
                    elif (j := rng.randrange(seen_by_tier[tier])) < per_tier:
                        res[j] = item
    total = sum(occ.values())

    # same name in several laws: each law gets its own Lean constant today
    multi_law = {n for n, ls in laws_of.items() if len(ls) >= 2}
    occ_multi_law = sum(occ[n] for n in multi_law)
    # one name, several arities (each arity becomes another opaque «name/k» by autofix)
    arities = defaultdict(set)
    for (n, a) in occ_arity:
        arities[n].add(a)
    # different names, same meaning: (1) normalised-name clusters, (2) identical glosses
    by_norm = defaultdict(set)
    for n in occ:
        by_norm[norm(n)].add(n)
    norm_clusters = {k: v for k, v in by_norm.items() if len(v) >= 2}
    gloss_clusters = {g: v for g, v in gloss_names.items() if len(v) >= 2}
    occ_in_norm_clusters = sum(occ[n] for v in norm_clusters.values() for n in v)
    names_in_gloss_clusters = set().union(*gloss_clusters.values()) if gloss_clusters else set()

    # synonym-pair sample: half from name clusters, half from gloss clusters
    syn_rng = random.Random(seed + 1)
    nc = sorted(norm_clusters.items())
    gc = sorted(gloss_clusters.items())
    syn = []
    for src, pool in (("name", nc), ("gloss", gc)):
        for k, names in syn_rng.sample(pool, min(per_tier // 2, len(pool))):
            a, b = syn_rng.sample(sorted(names), 2)
            ga = next((decls[(l, a)].get("gloss", "") for l in sorted(decl_laws[a]) if (l, a) in decls), "")
            gb = next((decls[(l, b)].get("gloss", "") for l in sorted(decl_laws[b]) if (l, b) in decls), "")
            syn.append({"tier": f"synonym_{src}", "law": "", "key": "", "name": a, "arity": "", "target": b,
                        "context": (ga or "")[:200], "decl": (gb or "")[:200], "judgment": ""})

    # missing foundation concepts: unbound names ranked by number of laws, and unbound compound heads
    unbound = [n for n in occ if binder.bind(n, None)[0] == "none" and n not in tier_names["def_isa"]]
    missing = sorted(unbound, key=lambda n: (-len(laws_of[n]), -occ[n], n))
    head_count = Counter()
    head_laws = defaultdict(set)
    frequent = {n for n in unbound if len(laws_of[n]) >= 30 and len(fold(n)) >= 2}
    frequent_sorted = sorted(frequent, key=lambda n: (-len(n), n))
    for n in unbound:
        f = fold(n)
        h = next((x for x in frequent_sorted if f.endswith(fold(x))), None)
        if h:
            head_count[h] += occ[n]
            head_laws[h] |= laws_of[n]
    missing_rows = [[n, len(laws_of[n]), occ[n], head_count.get(n, 0), len(head_laws.get(n, ())),
                     "/".join(map(str, sorted(arities[n])))] for n in missing[:300]]

    tiers = ["exact", "norm", "def_isa", "head", "none"]
    m = {
        "run": run.name,
        "answers": n_ans,
        "laws": len({l for (l, _) in pairs_law_name}),
        "atoms": {"core_role_occurrences": core, "predicate_occurrences": total,
                  "unparsed_formulas_regex_fallback": bad["unparsed_formulas"]},
        "distinct": {"names": len(occ), "law_name_pairs": len(pairs_law_name),
                     "law_name_arity_triples": len(pairs_law_name_arity),
                     "names_used_once": sum(1 for n in occ if occ[n] == 1),
                     "names_in_one_law_only": sum(1 for n in occ if len(laws_of[n]) == 1)},
        "declared_vocab_entries_by_kind": dict(declared_kinds.most_common()),
        "base_names_redeclared_in_vocab": {"entries": sum(redeclared_base.values()),
                                           "top": redeclared_base.most_common(15)},
        "same_name_several_laws": {"names": len(multi_law), "occurrences": occ_multi_law,
                                   "share_of_occurrences": round(occ_multi_law / total, 4),
                                   "lean_constants_today": len(pairs_law_name),
                                   "lean_constants_if_shared": len(occ),
                                   "top": sorted(((n, len(laws_of[n]), occ[n]) for n in multi_law),
                                                 key=lambda x: (-x[1], x[0]))[:25]},
        "same_name_several_arities": {"names": sum(1 for v in arities.values() if len(v) >= 2),
                                      "occurrences": sum(occ[n] for n, v in arities.items() if len(v) >= 2)},
        "different_names_same_meaning_candidates": {
            "name_variant_clusters": len(norm_clusters),
            "names_in_name_variant_clusters": sum(len(v) for v in norm_clusters.values()),
            "occurrences_in_name_variant_clusters": occ_in_norm_clusters,
            "identical_gloss_clusters": len(gloss_clusters),
            "names_in_identical_gloss_clusters": len(names_in_gloss_clusters),
            "largest_gloss_clusters": [[g[:60], sorted(v)[:8], len(v)] for g, v in
                                       sorted(gloss_clusters.items(), key=lambda kv: -len(kv[1]))[:10]]},
        "binding": {
            "inventory": {"names": len(inv), "base": sum(e["layer"] == "base" for e in inv.values()),
                          "foundation_modules": sum(e["layer"] == "foundation" for e in inv.values()),
                          "subject_class_words": len(subj)},
            "occurrences_by_tier": {t: tier_occ[t] for t in tiers},
            "share_by_tier": {t: round(tier_occ[t] / total, 4) for t in tiers},
            "names_by_tier": {t: len(tier_names[t]) for t in tiers},
            "arity_mismatch_occurrences": dict(tier_arity_mismatch),
            "law_defines_the_word_itself_occurrences": {t: law_defined_occ[t] for t in tiers},
            "law_defined_terms_loaded": len(defined),
            "foundation_words_redefined_by_most_laws": law_defined_names.most_common(20),
            "foundation_names_used": len(tier_names["exact"]),
            "top_exact": Counter({n: occ[n] for n in sorted(tier_names["exact"])}).most_common(25),
            "subject_class_occurrences": dict(subj_occ.most_common()),
        },
        "effect_word_occurrences": {k: effect_occ[k] for k in EFFECT_WORDS},
        "effect_word_names": {k: len(effect_names[k]) for k in EFFECT_WORDS},
        "period_word_occurrences": period_occ,
        "missing_top": missing_rows[:40],
    }
    rows = []
    for t in ("exact", "norm", "def_isa", "head"):
        for (law, key, name, ar, tgt, text, d) in samples[t]:
            rows.append({"tier": t, "law": law, "key": key, "name": name, "arity": ar,
                         "target": f"{tgt}/{inv[tgt]['arity']}: {inv[tgt]['gloss'][:80]}", "context": text,
                         "decl": d, "judgment": ""})
    rows += syn
    return m, rows, missing_rows


def report(m: dict) -> list[str]:
    b = m["binding"]
    L = [f"# Foundation binding measurements ({m['run']})", "",
         f"answers {m['answers']:,} · laws {m['laws']:,} · predicate occurrences {m['atoms']['predicate_occurrences']:,}"
         f" (+ core roles {m['atoms']['core_role_occurrences']:,})", "",
         "## Distinct predicates", ""]
    for k, v in m["distinct"].items():
        L.append(f"- {k}: {v:,}")
    s = m["same_name_several_laws"]
    L += ["", "## Same name in several laws (one Lean constant per law today)", "",
          f"- names {s['names']:,}, occurrences {s['occurrences']:,} ({s['share_of_occurrences']:.1%})",
          f"- Lean constants today {s['lean_constants_today']:,} vs shared {s['lean_constants_if_shared']:,}", "",
          "## Different names, same meaning (candidates)", ""]
    for k, v in m["different_names_same_meaning_candidates"].items():
        if not isinstance(v, list):
            L.append(f"- {k}: {v:,}")
    L += ["", "## Binding tiers (occurrences)", "", "| tier | occurrences | share | names |", "|---|---:|---:|---:|"]
    for t, v in b["occurrences_by_tier"].items():
        L.append(f"| {t} | {v:,} | {b['share_by_tier'][t]:.1%} | {b['names_by_tier'][t]:,} |")
    L += ["", f"arity mismatch: {b['arity_mismatch_occurrences']}",
          f"law defines the word itself: {b['law_defines_the_word_itself_occurrences']}", "",
          "top exact: " + ", ".join(f"{n} {c:,}" for n, c in b["top_exact"]), "",
          "## Effect words / period words", "", json.dumps(m["effect_word_occurrences"], ensure_ascii=False),
          f"period words: {m['period_word_occurrences']:,}", "",
          "## Missing foundation concepts (unbound, by laws)", "", "| name | laws | occurrences | as head: occ | as head: laws | arities |",
          "|---|---:|---:|---:|---:|---|"]
    for row in m["missing_top"]:
        L.append("| " + " | ".join(map(str, row)) + " |")
    return L


def score(sample: Path) -> None:
    """Precision per tier from a judged sample: judgment y (correct), n (wrong), i (isa only / partial)."""
    by = defaultdict(Counter)
    with sample.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            j = (r.get("judgment") or "").strip()[:1].lower()
            if j:
                by[r["tier"]][j] += 1
    for t, c in by.items():
        n = sum(c.values())
        print(f"{t:16s} n={n:3d}  correct={c['y']:3d} ({c['y'] / n:.0%})  partial={c['i']:3d}  wrong={c['n']:3d} ({c['n'] / n:.0%})")


def main() -> None:
    ws = workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="measure", choices=("measure", "score"))
    ap.add_argument("--run", type=Path, default=ws / "out" / "runs" / DEFAULT_RUN)
    ap.add_argument("--sample-per-tier", type=int, default=40)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--terms", type=Path, default=ws / "lawlean" / "out" / "terms.jsonl",
                    help="stage 02 terms.jsonl of the full corpus (law-defined terms)")
    ap.add_argument("--sample", type=Path)
    a = ap.parse_args()
    if a.cmd == "score":
        score(a.sample)
        return
    inputs = sorted(a.run.glob("sym_run/*/answers.jsonl")) + [ROOT / "vocab" / "base_terms.resolved.jsonl"]
    inputs += [a.terms] if a.terms.exists() else []
    params = {"run": a.run.name, "sample_per_tier": a.sample_per_tier, "seed": a.seed,
              "light_suffixes": list(LIGHT_SUFFIXES)}
    with stage_run(ws, "foundation_measure", params, inputs, pins(ws / "data", ("legalize-kr",))) as sr:
        m, rows, missing = measure(a.run, a.sample_per_tier, a.seed, a.terms)
        sr.output("measurements.json", "json").write_text(json.dumps(m, ensure_ascii=False, indent=1),
                                                          encoding="utf-8")
        write_text(sr.output("report.md", "markdown"), report(m))
        with sr.output("sample.tsv", "tsv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t")
            w.writeheader()
            w.writerows(rows)
        with sr.output("missing.tsv", "tsv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t")
            w.writerow(["name", "laws", "occurrences", "head_occurrences", "head_laws", "arities"])
            w.writerows(missing)
        sr.counts = {"unit": "row", "total": m["answers"], "ok": m["answers"]}
        print(sr.dir)


if __name__ == "__main__":
    main()
