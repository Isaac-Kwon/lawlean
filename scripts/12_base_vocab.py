#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Base vocabulary layer: the six foundational codes as shared Lean symbols.

  build  vocab/base_terms.txt + parsed six codes → lean/Lawlean/Base/*.lean, vocab/base_terms.resolved.jsonl
         Resolves each term to a source article, checks the word occurs in that law, checks parents
         (exist, same arity, declared no later), and prints a review list of weak matches.
  link   corpus definitions + 08 term clusters → candidate links from every other law to the base:
           overrides.csv    another law defines the same word ("이 법에서 X란") → Refinement of base X
           genus.csv        a definition's genus is a base term ("…하는 법인을 말한다") → narrows 법인
           subconcepts.csv  a frequent or defined term ends with a base term (법정대리인 → 대리인)
         --lean LAW_UID writes a Lean scaffold of Refinements for one law (to review, then move into lean/).

  python3 scripts/12_base_vocab.py build --out OUT6        # OUT6 = 01+02 output that includes the six codes
  python3 scripts/12_base_vocab.py link  --out OUT [--lean L001872]

[한국어]
기초 어휘층: 헌법·민법·형법·상법·민사소송법·형사소송법의 핵심 개념을 한 번만 정의한 Lean 기호로 만든다.
  build  용어 목록(vocab/base_terms.txt) → 근거 조문 자동 확인, 법령 안 출현 확인, 상위 개념 검사 → Lean 모듈 생성
  link   다른 법령의 정의어·빈출어를 기초 개념에 잇는다: 같은 말 재정의(overrides), 정의의 유개념(genus),
         접미 일치 하위 개념 후보(subconcepts: 법정대리인 → 대리인). 자동 후보이므로 사람이 검토한다.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import log  # noqa: E402

VOCAB = ROOT / "vocab" / "base_terms.txt"
RESOLVED = ROOT / "vocab" / "base_terms.resolved.jsonl"
LEAN_DIR = ROOT / "lean" / "Lawlean" / "Base"
LAW_KO = {"L001444": "대한민국헌법", "L001706": "민법", "L001692": "형법", "L001702": "상법",
          "L001700": "민사소송법", "L001671": "형사소송법"}
SIG = {"P": ("World → Entity → Prop", 1), "R": ("World → Entity → Entity → Prop", 2)}


def norm(s: str) -> str:
    """spacing and middle-dot insensitive form used for matching"""
    return re.sub(r"[\s·ㆍ・]", "", s or "")


def parse_vocab(path: Path):
    sections, terms = [], []
    cur = None
    for i, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or (line.startswith("#") and not line.startswith("## ")):
            continue
        if line.startswith("## "):
            code, uid, module = line[3:].split()
            cur = {"code": code, "uid": None if uid == "-" else uid, "module": module}
            sections.append(cur)
            continue
        f = [x.strip() for x in line.split("|")]
        if len(f) != 6 or cur is None:
            raise SystemExit(f"{path}:{i}: expected 6 fields: {raw}")
        name, _, surface = f[0].partition("=")
        terms.append({"name": name, "surface": surface or name, "sig": f[1], "art": f[2],
                      "parents": [p.strip() for p in f[3].split(",") if p.strip()], "en": f[4], "gloss": f[5],
                      "law_uid": cur["uid"], "module": cur["module"], "line": i})
    return sections, terms


def load_articles(out: Path, uids: set):
    """article uid → (heading, full text incl. paragraphs/items), per law"""
    arts: dict[str, dict] = {}
    for ln in (out / "units.jsonl").open(encoding="utf-8"):
        u = json.loads(ln)
        if u["law_uid"] not in uids or u.get("deleted"):
            continue
        a = u["uid"].split(".")
        art = ".".join(a[:2]) if len(a) > 1 else None
        if not art or not a[1].startswith("A"):
            continue
        d = arts.setdefault(art, {"law": u["law_uid"], "title": "", "text": []})
        if u["kind"] == "article":
            d["title"] = u.get("title") or ""
        d["text"].append(u.get("text") or "")
    for d in arts.values():
        d["text"] = norm(" ".join(d["text"]))
        d["ntitle"] = norm(d["title"])
    return arts


def art_key(uid: str):
    m = re.match(r".*\.A(\d+)(?:_(\d+))?$", uid)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (10**9, 0)


def cmd_build(a):
    sections, terms = parse_vocab(VOCAB)
    law_uids = {s["uid"] for s in sections if s["uid"]} | {t["art"].split(".A")[0] for t in terms
                                                           if t["art"].startswith("L")}
    arts = load_articles(a.out, law_uids)
    if not arts:
        raise SystemExit(f"no articles of {sorted(law_uids)} in {a.out}/units.jsonl (run 01/02 with the six codes)")
    by_law = defaultdict(list)
    for uid, d in arts.items():
        by_law[d["law"]].append(uid)
    for v in by_law.values():
        v.sort(key=art_key)

    order = {s["module"]: i for i, s in enumerate(sections)}
    names = {}
    problems = []
    for t in terms:
        if t["name"] in names:
            problems.append(f"duplicate name {t['name']} (lines {names[t['name']]['line']}, {t['line']})")
        names[t["name"]] = t
        if t["sig"] not in SIG:
            problems.append(f"{t['name']}: unknown sig {t['sig']}")
    review = []
    for t in terms:
        s = norm(t["surface"])
        if t["art"].startswith("L"):                    # full uid, e.g. a Common term anchored in 민법
            t["law_uid"], t["art"] = t["art"].split(".A")[0], t["art"].split(".A")[1]
        law = t["law_uid"]
        t["freq"] = sum(arts[u]["text"].count(s) + arts[u]["ntitle"].count(s) for u in by_law.get(law, [])) if law else None
        t["src"], t["how"] = None, "primitive"
        if law and t["art"] != "-":
            if t["art"]:
                uid = f"{law}.A{t['art']}"
                if uid not in arts:
                    problems.append(f"{t['name']}: article {uid} not found")
                else:
                    t["src"] = uid
                    t["how"] = "pinned" if s in arts[uid]["text"] or s in arts[uid]["ntitle"] else "pinned-no-surface"
            else:
                hit = next((u for u in by_law[law] if s in arts[u]["ntitle"]), None)
                t["how"] = "heading"
                if not hit:
                    hit = next((u for u in by_law[law] if s in arts[u]["text"]), None)
                    t["how"] = "first-use"
                t["src"] = hit
                if not hit:
                    t["how"] = "not-found"
        if t["art"] == "-":
            t["freq"] = None
        if law and t["freq"] == 0:
            review.append(f"{t['name']} ({t['surface']}): surface never occurs in {LAW_KO.get(law, law)}")
        elif t["how"] in ("pinned-no-surface", "first-use", "not-found"):
            review.append(f"{t['name']} ({t['surface']}): {t['how']} → {t['src']}")
        for p in t["parents"]:
            pt = names.get(p)
            if not pt:
                problems.append(f"{t['name']}: unknown parent {p}")
            elif pt["sig"] == "R" and t["sig"] == "P":
                problems.append(f"{t['name']}: one-place term under relation parent {p}")
            elif order[pt["module"]] > order[t["module"]]:
                problems.append(f"{t['name']}: parent {p} is declared in a later module ({pt['module']})")
    # cycles
    def anc(n, seen):
        for p in names[n]["parents"]:
            if p in seen:
                problems.append(f"isa cycle through {p}")
                return
            if p in names:
                anc(p, seen | {p})
    for n in names:
        anc(n, {n})
    if problems:
        print("\n".join("ERROR " + p for p in problems), file=sys.stderr)
        raise SystemExit(1)

    LEAN_DIR.mkdir(parents=True, exist_ok=True)
    modules = []
    for sec in sections:
        ts = [t for t in terms if t["module"] == sec["module"]]
        modules.append(sec["module"])
        (LEAN_DIR / f"{sec['module']}.lean").write_text(emit_module(sec, ts, modules[:-1], names), encoding="utf-8")
    (LEAN_DIR.parent / "Base.lean").write_text(emit_root(modules), encoding="utf-8")
    with RESOLVED.open("w", encoding="utf-8") as f:
        for t in terms:
            f.write(json.dumps({k: t[k] for k in ("name", "surface", "sig", "parents", "en", "gloss", "law_uid",
                                                  "module", "src", "how", "freq")}, ensure_ascii=False) + "\n")
    c = Counter(t["module"] for t in terms)
    print(json.dumps({"terms": len(terms), "per_module": c, "isa": sum(len(t["parents"]) for t in terms),
                      "how": Counter(t["how"] for t in terms), "review": len(review)}, ensure_ascii=False))
    if review:
        (ROOT / "vocab" / "base_review.txt").write_text("\n".join(review) + "\n", encoding="utf-8")
        print(f"review list: vocab/base_review.txt ({len(review)})")


def lean_doc(s: str) -> str:
    return s.replace("-/", "- /")


def emit_module(sec, ts, prev, names):
    law = sec["uid"]
    title = LAW_KO.get(law, "공통 원시 개념 (primitive, no source article)") if law else "공통 원시 개념 (primitive, no source article)"
    imports = ["Lawlean.Core"] + ([f"Lawlean.Base.{prev[-1]}"] if prev else [])
    out = [*(f"import {i}" for i in imports), "",
           "/-! GENERATED by scripts/12_base_vocab.py from vocab/base_terms.txt — edit the vocab file, not this.",
           f"    Base vocabulary: {sec['module']} ({title}{', ' + law if law else ''}).",
           "    Each term is declared once here and reused by every other law (open Lawlean.Base).",
           "    `isa` facts are definitions (Props), not axioms: assume `taxonomy` where a proof needs them. -/",
           "", "namespace Lawlean.Base", ""]
    for t in ts:
        src = t["src"] or "-"
        art = src.split(".A")[-1] if t["src"] else ""
        a1, _, a2 = art.partition("_")
        where = f"{LAW_KO.get(t['law_uid'], '')} 제{a1}조{'의' + a2 if a2 else ''} ({src}, {t['how']})" if t["src"] else "primitive"
        head = t["name"] if t["surface"] == t["name"] else f"{t['name']}** (「{t['surface']}」)"
        out.append(f"/-- **{head}{'' if '「' in head else '**'} — {lean_doc(t['gloss'])}. _{lean_doc(t['en'])}_. {where} -/")
        out.append(f"opaque «{t['name']}» : {SIG[t['sig']][0]}")
    facts = []
    out.append("")
    for t in ts:
        for p in t["parents"]:
            n = f"«{t['name']}».isa" if len(t["parents"]) == 1 else f"«{t['name']}».isa_«{p}»"
            if t["sig"] == "P":
                body = f"∀ w x, «{t['name']}» w x → «{p}» w x"
            elif names[p]["sig"] == "P":        # relation under a one-place parent: its first argument is a p
                body = f"∀ w x y, «{t['name']}» w x y → «{p}» w x"
            else:
                body = f"∀ w x y, «{t['name']}» w x y → «{p}» w x y"
            out.append(f"def {n} : Prop := {body}")
            facts.append(n)
    out.append("")
    out.append(f"/-- all `isa` facts of this module (and the modules it imports) -/")
    conj = " ∧ ".join(facts) if facts else "True"
    prev_tax = f"taxonomy{prev[-1]} ∧ " if prev else ""
    out.append(f"def taxonomy{sec['module']} : Prop := {prev_tax}{conj}")
    out += ["", "end Lawlean.Base", ""]
    return "\n".join(out)


def emit_root(modules):
    return "\n".join(["import Lawlean.Base.Refine", *(f"import Lawlean.Base.{m}" for m in modules), "",
                      "/-! Base vocabulary layer (GENERATED by scripts/12_base_vocab.py).",
                      "    Import order = dependency order: " + " → ".join(modules) + ".",
                      "    `Lawlean.Base.taxonomy` = every isa fact; law-scoped redefinitions use `Refinement` (Base/Refine). -/",
                      "", "namespace Lawlean.Base", "",
                      f"def taxonomy : Prop := taxonomy{modules[-1]}", "", "end Lawlean.Base", ""])


# ---------------------------------------------------------------- link

# homonyms: a compound ending in these is usually the other sense (정기검사 = inspection, 시정명령 = administrative order)
NO_SUFFIX = {"검사", "감사", "명령", "결정", "감정", "상호", "사기", "선의", "청구", "변론", "재판", "영업", "등기", "사원", "지분",
             "주소", "공탁", "면제", "혼동", "해제", "해지", "인도", "취소", "추인", "이행", "승낙", "청약", "교환", "위임", "조건"}
GENUS = re.compile(r"([가-힣A-Za-z0-9ㆍ·]+?)(?:을|를|으로서|로서)?\s*말한다")
SCOPE_HINT = re.compile(r"^(이 법|이 영|이 규칙|이 장|이 절|이 조|제\d+조|제\d+항|이 편)")


def guess_mode(term: str, base: str, text: str) -> str:
    """same word redefined: a first guess only. unknown = no definition text (abbreviation) → review."""
    t = text or ""
    if not t:
        return "unknown"
    if "본다" in t:
        return "deems"
    if "포함한다" in t or "포함된다" in t:
        return "widens"
    return "narrows" if norm(base) in norm(t.split("란", 1)[-1]) else "replaces"


def cmd_link(a):
    base = [json.loads(l) for l in RESOLVED.open(encoding="utf-8")]
    six = {t["law_uid"] for t in base if t["law_uid"]}
    keys = {norm(t["name"]): t["name"] for t in base if len(norm(t["name"])) >= 2}   # names only: surfaces are search strings
    by_len = sorted((k for k in keys if k not in NO_SUFFIX), key=len, reverse=True)

    def suffix_base(word: str):
        w = norm(word)
        for k in by_len:
            if len(w) > len(k) and w.endswith(k):
                return k
        return None

    od = a.out / "base_links"
    od.mkdir(parents=True, exist_ok=True)
    titles = {}
    for ln in (a.out / "laws.jsonl").open(encoding="utf-8"):
        r = json.loads(ln)
        titles[r["uid"]] = r.get("title")
    over, genus, sub = [], [], []
    seen_sub = set()
    for ln in (a.out / "terms.jsonl").open(encoding="utf-8"):
        r = json.loads(ln)
        if r["law_uid"] in six or r.get("form") == "delegation_fill":
            continue
        w, txt = norm(r["term"]), r.get("definition_text") or ""
        row = {"law_uid": r["law_uid"], "law": titles.get(r["law_uid"]), "defined_in": r["defined_in"],
               "scope": r.get("scope"), "term": r["term"]}
        if w in keys:
            over.append({**row, "base": keys[w], "mode": guess_mode(r["term"], keys[w], txt), "definition": txt[:200]})
        m = None
        body = txt.split("란", 1)[-1] if "란" in txt else txt
        for m in GENUS.finditer(body):
            pass
        if m:
            g = m.group(1)
            k = norm(g) if norm(g) in keys else suffix_base(g)
            if k and keys[k] != keys.get(w):
                genus.append({**row, "genus_word": g, "base": keys[k], "mode": "narrows",
                              "definition": txt[:200]})
        k = suffix_base(r["term"])
        if k and w not in keys:
            sub.append({**row, "base": keys[k], "source": "defined", "freq": ""})
            seen_sub.add(w)
    tsv = a.out / "terms" / "terms.tsv"
    if tsv.exists():
        with tsv.open(encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                w = norm(r["term"])
                if w in seen_sub or w in keys:
                    continue
                k = suffix_base(r["term"])
                if k:
                    sub.append({"law_uid": "", "law": "", "defined_in": r.get("defined_in", ""), "scope": "",
                                "term": r["term"], "base": keys[k], "source": "cluster", "freq": r["freq"]})
    else:
        log.warn(f"{tsv} missing — run 08_term_clusters.py first for frequent-term subconcepts")
    for name, rows in (("overrides", over), ("genus", genus), ("subconcepts", sub)):
        if not rows:
            continue
        with (od / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    summary = {"overrides": len(over), "genus": len(genus), "subconcepts": len(sub),
               "override_laws": len({r["law_uid"] for r in over}),
               "top_overridden": Counter(r["base"] for r in over).most_common(25),
               "top_genus": Counter(r["base"] for r in genus).most_common(25),
               "top_subconcept_heads": Counter(r["base"] for r in sub).most_common(25)}
    (od / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False)[:1500])
    if a.lean:
        p = od / f"Refine_{a.lean}.lean"
        p.write_text(emit_refinements(a.lean, titles.get(a.lean, ""), over, genus, {t["name"]: t for t in base}),
                     encoding="utf-8")
        print(f"lean scaffold: {p}")


def emit_refinements(law, title, over, genus, base):
    """same word redefined → Refinement of the base symbol (scoped); new word with a base genus → isa fact"""
    out = ["import Lawlean.Base", "", f"/-! Links of {title} ({law}) to the base vocabulary. GENERATED scaffold by",
           "    scripts/12_base_vocab.py link --lean — review each mode, then replace `opaque` with the definition.",
           "    Refinement = this law redefines a base word (lex specialis, scoped); isa = new term under a base genus. -/",
           "", f"namespace Lawlean.Law.{law}", "open Lawlean Lawlean.Base", ""]
    done = set()
    for r in [x for x in over if x["law_uid"] == law]:
        b = base[r["base"]]
        nm = norm(r["term"])
        if nm in done:
            continue
        done.add(nm)
        scope = r["law_uid"] if (r.get("scope") or "law").startswith("law") else r["defined_in"]
        local = f"«{nm}»"
        qlocal = f"Lawlean.Law.{law}.«{nm}»"
        mode = "replaces" if r["mode"] == "unknown" else r["mode"]
        todo = "  -- TODO mode: no definition text" if r["mode"] == "unknown" else ""
        doc = f"/-- {r['defined_in']}: {lean_doc(r['definition'][:160])} -/"
        if b["sig"] == "P":
            out += [doc, f"opaque {local} : Pred", f"def {local}.refines : RefinementP :=",
                    f"  {{ term := \"{r['term']}\", src := \"{r['defined_in']}\", scope := \"{scope}\",",
                    f"    mode := .{mode}, base := Lawlean.Base.«{b['name']}», here := {qlocal} }}{todo}", ""]
        else:
            out += [doc, f"opaque {local} : Rel", f"def {local}.refines : RefinementR :=",
                    f"  {{ term := \"{r['term']}\", src := \"{r['defined_in']}\", scope := \"{scope}\",",
                    f"    mode := .{mode}, base := uncurryRel Lawlean.Base.«{b['name']}», here := uncurryRel {qlocal} }}{todo}", ""]
    for r in [x for x in genus if x["law_uid"] == law]:
        b = base[r["base"]]
        nm = norm(r["term"])
        if nm in done or not re.fullmatch(r"[가-힣A-Za-z0-9]+", nm):
            continue
        done.add(nm)
        local = f"«{nm}»"
        q = f"Lawlean.Base.«{b['name']}»"
        concl = f"{q} w x" if b["sig"] == "P" else f"∃ y, {q} w x y"
        out += [f"/-- {r['defined_in']}: {lean_doc(r['definition'][:160])} -/", f"opaque {local} : Pred",
                f"def {local}.isa : Prop := ∀ w x, Lawlean.Law.{law}.{local} w x → {concl}", ""]
    out += [f"end Lawlean.Law.{law}", ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build")
    b.add_argument("--out", required=True, type=Path, help="01/02 output dir that contains the six codes")
    l = sp.add_parser("link")
    l.add_argument("--out", required=True, type=Path, help="01/02/08 output dir (whole corpus)")
    l.add_argument("--lean", help="law uid: write a Lean Refinement scaffold for that law")
    for p in (b, l):
        log.add_args(p)
    a = ap.parse_args()
    log.setup(a)
    {"build": cmd_build, "link": cmd_link}[a.cmd](a)


if __name__ == "__main__":
    main()
