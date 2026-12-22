# SPDX-License-Identifier: Apache-2.0
"""Lean, REVIEW.md and unit-record emitters. All output is a pure function of the IR, the unit listing and the lineage."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .model import XREF_EN, ArticleIR
from .unitlist import CODES, CodeUnits

STATUS_LINE = "Interpreted, unreviewed: a reading of the statute by a model, not accepted foundation."
LEAN_BODY = {"definition": "definition"}


def lstr(s: str) -> str:
    """Lean string literal."""
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "") + '"'


def doc(s: str) -> str:
    return s.replace("-/", "- /")


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def existing_sources(lean_root: Path) -> dict[str, tuple[str, str, str]]:
    """uid -> (qualified Lean name, module, literal text) of the hand-written `def X.src : Source := ⟨"uid", "text"⟩`."""
    out: dict[str, tuple[str, str, str]] = {}
    for d in ("Constitution", "CivilAct", "Civil"):
        for p in sorted((lean_root / d).glob("*.lean")) if (lean_root / d).is_dir() else []:
            t = p.read_text(encoding="utf-8")
            ns = re.search(r"^namespace\s+(\S+)", t, re.M)
            if not ns:
                continue
            mod = "Lawlean." + p.relative_to(lean_root).with_suffix("").as_posix().replace("/", ".")
            for m in re.finditer(r'^def\s+(\S+)\.src\s*:\s*Source\s*:=\s*⟨"([^"]+)",\s*"((?:[^"\\]|\\.)*)"⟩', t, re.M):
                text = m.group(3).replace('\\"', '"').replace("\\\\", "\\")
                out.setdefault(m.group(2), (f"{ns.group(1)}.{m.group(1)}.src", mod, text))
    return out


def article_lean(a: ArticleIR, row: dict, cu: CodeUnits, code: str, reuse: dict, imports: set[str]) -> tuple[str, list[dict]]:
    """Lean text of one article and the automatic repairs made while writing it."""
    asc = CODES[code][0]
    repairs: list[dict] = []
    L: list[str] = []
    title = (row.get("title") or "").strip()
    head = f"{row['label_ko']}" + (f" {title}" if title else "")
    if a.assumptions:
        L.append(f"namespace {a.name}\n")
        for s in a.assumptions:
            L.append(f"/-- {doc(s['claim'])} -/\nopaque {s['name']}Claim : Prop\n")
            L.append(f"/-- Named assumption of {head}. Basis: {doc(s['basis'])} -/\ndef {s['name']} : Assumption :=\n"
                     f"  {{ name := {lstr(asc + '.' + a.name + '.' + s['name'])}, claim := {s['name']}Claim, basis := {lstr(s['basis'])} }}\n")
        L.append(f"end {a.name}\n")
    # units
    us = []
    for u in sorted(a.units, key=lambda x: cu.by_id[x.uid]["order"]):
        r = cu.by_id[u.uid]
        ex = reuse.get(u.uid)
        if ex and ex[2] == r["text"]:
            src = f"_root_.{ex[0]}"
            imports.add(ex[1])
        else:
            if ex:
                repairs.append({"rule": "source-reuse-skipped", "detail": f"{u.uid}: hand-written literal differs from the corpus text; a new literal was written"})
            src = f"⟨{lstr(u.uid)}, {lstr(r['text'])}⟩"
        fields = [f"source := {src}", f"form := .{u.form}"]
        if u.holder:
            fields.append(f"holder := some .{u.holder}")
        if u.reservation != "none":
            fields.append(f"reservation := .{u.reservation}")
        us.append("    { " + ", ".join(fields) + " }")
    tag = row.get("future_tag")
    status = ".live" if not tag else f".future {lstr(tag.split(':', 1)[1])}"
    rd = ",\n".join(f"    {{ part := {lstr(p)}, text := {lstr(t)} }}" for p, t in a.readings)
    D = [f"/-- {head}. {STATUS_LINE}", ""]
    D += [f"Reading: {doc(t)}" + (f" ({p})" if p else "") for p, t in a.readings]
    D += [f"Question: {doc(q)}" for q in a.questions]
    D += [f"Review candidate ({c['kind']}): {doc(c['text'])}" for c in a.candidates]
    D[-1:] = [D[-1] + " -/"]
    L.append("\n".join(D))
    L.append(f"def {a.name} : ArticleRecord where")
    L.append(f"  uid := {lstr(a.uid)}")
    if title:
        L.append(f"  title := {lstr(title)}")
    if tag:
        L.append(f"  status := {status}")
    L.append("  units := [\n" + ",\n".join(us) + "\n  ]")
    L.append("  readings := [\n" + rd + "\n  ]")
    if a.assumptions:
        L.append("  assumptions := [" + ", ".join(f"{a.name}.{s['name']}" for s in a.assumptions) + "]")
        alts = [s for s in a.assumptions if s["alternative"]]
        if alts:
            L.append("  alternatives := [" + ", ".join(
                f"{{ assumption := {lstr(s['name'])}, text := {lstr(s['alternative'])} }}" for s in alts) + "]")
    if a.questions:
        L.append("  questions := [" + ", ".join(lstr(q) for q in a.questions) + "]")
    if a.xrefs:
        L.append("  xrefs := [\n" + ",\n".join(
            f"    {{ kind := .{x['kind']}, target := {lstr(x['target'])}"
            + (", pending := true" if x.get("pending") else "") + (f", note := {lstr(x['note'])}" if x["note"] else "") + " }"
            for x in a.xrefs) + "\n  ]")
    if a.candidates:
        L.append("  candidates := [\n" + ",\n".join(
            f"    {{ kind := .{c['kind']}, text := {lstr(c['text'])}"
            + (", related := [" + ", ".join(lstr(x) for x in c["related"]) + "]" if c["related"] else "") + " }"
            for c in a.candidates) + "\n  ]")
    if a.hooks:
        L.append("  hooks := [\n" + ",\n".join(
            f"    {{ term := {lstr(h['term'])}, settles := {lstr(h['settles'])} }}" for h in a.hooks) + "\n  ]")
    L.append("")
    if a.formal:
        L.append(f"/-! ### Formal content of {head} (written by the interpreter, checked only by the Lean build) -/\n")
        L.append(a.formal.rstrip() + "\n")
    return "\n".join(L), repairs


def part_file(code: str, law_title: str, chunk: str, ir_rel: str, blocks: list[str], imports: set[str], vocab_codes: list[str],
              pin: str) -> str:
    mod = CODES[code][1]
    imp = ["Lawlean.Codes.Framework"] + sorted(imports)
    if vocab_codes:
        imp += [f"Lawlean.Codes.{CODES[c][1]}.Vocab" for c in vocab_codes]
    opens = " ".join(["Lawlean", "Lawlean.Foundation", "Lawlean.Codes"] + [f"Lawlean.Codes.{CODES[c][1]}" for c in vocab_codes if c != code])
    head = (f"-- SPDX-License-Identifier: Apache-2.0\n"
            f"-- GENERATED by scripts/codes_build.py from {ir_rel} -- edit the IR, not this file.\n"
            f"-- law: {law_title} ({chunk}) -- corpus: legalize-kr @ {pin[:8]}\n"
            + "".join(f"import {m}\n" for m in imp) +
            f"\n/-!\n# Lawlean.Codes.{mod} -- {chunk}\n\n{STATUS_LINE}\n-/\n\n"
            f"set_option linter.unusedVariables false\n\nnamespace Lawlean.Codes.{mod}\n\nopen {opens}\n\n")
    return head + "\n".join(blocks) + f"\nend Lawlean.Codes.{mod}\n"


def vocab_file(code: str, words: list[dict], prior_codes: list[str]) -> str:
    mod = CODES[code][1]
    imp = "".join(f"import Lawlean.Codes.{CODES[c][1]}.Vocab\n" for c in prior_codes)
    body = "".join(f"/-- {doc(w['ko'])}: {doc(w['gloss'])} -/\nopaque {w['en']} : Pred\n\n" for w in words if not w["reuse"])
    return (f"-- SPDX-License-Identifier: Apache-2.0\n-- GENERATED by scripts/codes_build.py from the `word` statements of the IR -- edit the IR.\n"
            f"import Lawlean.Core\n{imp}\n/-!\n# Lawlean.Codes.{mod}.Vocab -- words of the shared vocabulary registry first used in this code\n\n"
            f"One English identifier per Korean term (registry: `vocab.json`). Evaluative words stay opaque predicates.\n-/\n\n"
            f"namespace Lawlean.Codes.{mod}\n\nopen Lawlean\n\n{body}end Lawlean.Codes.{mod}\n")


def code_module(code: str, parts: list[str], names: list[str], vocab: bool, prior_vocab: list[str]) -> str:
    mod = CODES[code][1]
    imp = "import Lawlean.Codes.Framework\n" + (f"import Lawlean.Codes.{mod}.Vocab\n" if vocab else "") + \
        "".join(f"import Lawlean.Codes.{mod}.{p}\n" for p in parts)
    lst = ",\n  ".join(names)
    return (f"-- SPDX-License-Identifier: Apache-2.0\n-- GENERATED by scripts/codes_build.py -- edit the IR, not this file.\n{imp}\n"
            f"/-!\n# Lawlean.Codes.{mod} -- registry of the interpreted articles of {code}\n\n{STATUS_LINE}\n"
            f"Review sheet: `lean/Lawlean/Codes/{mod}/REVIEW.md`.\n-/\n\nnamespace Lawlean.Codes.{mod}\n\n"
            f"/-- Every interpreted article, in statute order. {STATUS_LINE} -/\n"
            f"def articles : List ArticleRecord :=\n  [{lst}]\n\nend Lawlean.Codes.{mod}\n"
            if names else
            f"-- SPDX-License-Identifier: Apache-2.0\n-- GENERATED by scripts/codes_build.py\nimport Lawlean.Codes.Framework\n\n"
            f"namespace Lawlean.Codes.{mod}\n\n/-- No article interpreted yet. -/\ndef articles : List ArticleRecord := []\n\n"
            f"end Lawlean.Codes.{mod}\n")


def review_md(code: str, cu: CodeUnits, arts: list[ArticleIR], cov: dict, lineage: dict) -> str:
    L = [f"# {code} -- review sheet (interpreted, unreviewed)", "",
         "GENERATED by scripts/codes_build.py from the interpretation IR -- edit the IR, not this file.", "",
         "For the owner and legal reviewers. Findings are review candidates, not claims of error: legal discretion and "
         "interpretation may make the text valid as it stands. Nothing here is accepted foundation until it has been "
         "read in Lean (`lean/Lawlean/Codes/%s/`)." % CODES[code][1], "",
         "## Summary", "",
         f"- articles in the listing: {cov['articles_total']} (live {cov['articles_live']}, deleted {cov['articles_deleted']})",
         f"- interpreted: {cov['articles_done']}; missing: {cov['articles_missing']}",
         f"- units with text covered: {cov['units_covered']} of {cov['units_with_text']}",
         f"- readings {sum(len(a.readings) for a in arts)}; named assumptions {sum(len(a.assumptions) for a in arts)}; "
         f"open questions {sum(len(a.questions) for a in arts)}; review candidates {sum(len(a.candidates) for a in arts)}; "
         f"precedent hooks {sum(len(a.hooks) for a in arts)}; cross-references {sum(len(a.xrefs) for a in arts)} "
         f"(pending {sum(1 for a in arts for x in a.xrefs if x.get('pending'))})",
         f"- model: {lineage['model']['name']} ({lineage['model']['version']}); prompt hash: {lineage['prompt_hash']}", ""]
    if cov["missing_ranges"]:
        L += ["Missing articles: " + ", ".join(cov["missing_ranges"]), ""]
    for a in sorted(arts, key=lambda a: cu.by_id[a.uid]["order"]):
        r = cu.by_id[a.uid]
        L += [f"## {r['label_ko']} {r.get('title') or ''}".rstrip() + (f" -- {r['future_tag']}" if r.get("future_tag") else ""), "",
              f"Lean: `{a.name}`. Units: " + ", ".join(f"`{cu.short(u.uid)}` ({u.form})" for u in a.units), ""]
        L += [f"- reading{f' ({p})' if p else ''}: {t}" for p, t in a.readings]
        L += [f"- assumption `{s['name']}`: {s['claim']} (basis: {s['basis']})" + (f"; alternative: {s['alternative']}" if s["alternative"] else "") for s in a.assumptions]
        L += [f"- **open question**: {q}" for q in a.questions]
        L += [f"- cross-reference ({XREF_EN[x['kind']]}): {x['target']}{' (pending)' if x.get('pending') else ''}{' -- ' + x['note'] if x['note'] else ''}" for x in a.xrefs]
        L += [f"- review candidate ({c['kind']}): {c['text']}" for c in a.candidates]
        L += [f"- precedent hook `{h['term']}`: {h['settles']}" for h in a.hooks]
        L.append("")
    return "\n".join(L)
