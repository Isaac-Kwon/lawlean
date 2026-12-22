# SPDX-License-Identifier: Apache-2.0
"""FN2: post-pass checklist over the output of a no-harness run (design: F6_APPLY_NOHARNESS section 3, items A-F).

Static, no compile (the compile result is `check.json` of FN5, read with --check-json when wanted). One module is a
Lean file; its notes are `NOTES.md` (a single file) or `NOTES_<Stem>.md`. Rows are review candidates, never errors
(a redundant paragraph may be deliberate emphasis, a missing relation may be a choice).

Module-level checks (`item`):
  no_reading_namespace    A: no definitions in a `Reading` namespace
  reading_unrelated       A: a Reading definition that no theorem relates to the chosen field
  no_satisfiable          B: no satisfiable-like theorem
  no_redundancy_report    C: no `follows_from`/redundant theorem and no "none found" in the notes
  sorry, axiom            E: `sorry` token or `axiom` declaration in the Lean file
  no_consequence          E: no theorem that is neither a model lemma nor a reading relation
  naive_without_collapse  F: a `naive` definition with no collapse/fails theorem
  no_notes                the module has no notes file
  notes_count_differs     the notes state a number (theorems, lines, alternative readings) the Lean file does not have
  notes_claims_no_sorry   the notes say there is no sorry, the file has one
  notes_name_unresolved   a Lean name in backticks that no module of the run declares (stale)
  notes_name_elsewhere    a Lean name that exists only in another module (cross-module reference, informational)
Article-level checks:
  coverage_gap            unit of the listing not covered (--units; FN3 rows)
  lean_article_no_notes   the module has fields or theorems for an article that its notes never mention
  notes_article_not_in_module   notes describe (in Reading/Assumptions/Alternatives/Questions) an article the module
                          does not contain (stale cross-reference, e.g. after chapters moved to another file)
  alternative_unproved    an alternative in the notes names a Reading definition and no theorem relating it
  alternative_prose_only  an alternative in the notes names no Lean definition
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from lawlean.nh import check, coverage as cov, leanscan, notes_free, notes_schema as ns
from lawlean.nh.notes_schema import article_key

SEVERITIES = ("info", "review")
THEOREMS = ("theorem", "lemma")
NONE_FOUND = re.compile(r"(no|none)\b[^.\n]{0,40}\b(redundan|follows[_ ]from)|redundan\w*[^.\n]{0,40}\b(none|nothing)\b|"
                        r"nothing is redundant|none found", re.I)
NO_SORRY = re.compile(r"\bno\s+`?sorry|without\s+`?sorry|`?sorry`?\s*(count|:)\s*0|\b0\s+`?sorry|no\s+`?sorryAx", re.I)
COUNT_CLAIMS = (("theorems", re.compile(r"(\d[\d,]*)\s+(?:consequence\s+)?theorems\b")),
                ("lines", re.compile(r"(\d[\d,]*)\s+lines\b")),
                ("alternative_readings", re.compile(r"(\d[\d,]*)\s+alternative\s+readings?\b")))
ALT_CATS = ("alternatives",)
ARTICLE_CATS = ("reading", "assumptions", "alternatives", "open_questions")


@dataclass
class Module:
    label: str                     # path relative to the run
    stem: str
    scan: leanscan.Scan
    notes: Path | None = None
    articles: set = field(default_factory=set)       # article keys (A12, A37_2) the Lean names mention
    ctors: set = field(default_factory=set)          # constructors of inductive types (`Ground.other` -> other, Ground.other)


def _akey(r: leanscan.Ref) -> str:
    return f"A{r.article}" + (f"_{r.gaji}" if r.gaji else "")


def modules_of(run: Path, files: list[Path], notes: list[Path]) -> list[Module]:
    by_stem = {}
    for n in notes:
        stem = n.stem[len("NOTES_"):] if n.stem.startswith("NOTES_") else ""
        by_stem[stem] = n
    out = []
    for f in files:
        label = f.relative_to(run).as_posix()
        sc = leanscan.scan(f.read_text(encoding="utf-8"), label)
        m = Module(label, f.stem, sc, by_stem.get(f.stem))
        if m.notes is None and "" in by_stem and len(files) == 1:
            m.notes = by_stem[""]
        for d in sc.decls:
            for r in leanscan.name_refs(d.name):
                m.articles.add(_akey(r))
        m.ctors = constructors(sc)
        out.append(m)
    return out


CORE_NAMES = {"sorryAx", "propext", "Classical.choice", "Quot.sound", "Classical.em", "funext", "trivial", "rfl", "omega", "decide",
              "simp", "native_decide", "Nat", "Int", "Prop", "Type", "List", "Option", "Bool", "String", "Iff", "Eq", "True", "False"}
_IND = re.compile(r"^inductive[ \t]+([A-Za-z_][\w.']*)[^\n]*?(?:where)?[ \t]*$", re.M)
_CTOR = re.compile(r"\|[ \t]*([A-Za-z_][\w']*)")


def constructors(sc: leanscan.Scan) -> set[str]:
    """`Type.ctor` and `ctor` of every inductive type of a scan (the scanner has no constructor records)."""
    out: set[str] = set()
    code = sc.code
    for d in sc.decls:
        if d.kind != "inductive":
            continue
        end = len(code)
        for lm in re.finditer(r"\n(?=\S)", code[d.start + 9:]):
            end = d.start + 9 + lm.start()
            break
        for ln in code[d.start:end].splitlines():
            if not ln.lstrip().startswith("|"):
                continue
            for c in _CTOR.finditer(ln.split("deriving")[0]):
                out.add(c.group(1))
                out.add(f"{d.name.split('.')[-1]}.{c.group(1)}")
                out.add(f"{d.full}.{c.group(1)}")
    return out


def namespaces(mods: list[Module]) -> set[str]:
    """Namespace and module names of the run, with every dotted prefix (`KRConst.Assembly`, `Assembly`, `KRConst`)."""
    out: set[str] = set()
    for m in mods:
        parts = [m.stem]
        out.add(m.stem)
        out.add(m.label.removesuffix(".lean").replace("/", "."))
        for mm in re.finditer(r"^namespace[ \t]+([\w.]+)", m.scan.code, re.M):
            ps = mm.group(1).split(".")
            for i in range(len(ps)):
                for j in range(i, len(ps)):
                    out.add(".".join(ps[i:j + 1]))
    return out


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def reading_defs(sc: leanscan.Scan) -> list:
    return [d for d in sc.decls if d.kind in ("def", "abbrev", "structure", "inductive")
            and "Reading" in d.full.split(".")[:-1]]


def _row(level: str, module: str, item: str, detail: str, severity: str = "review", file: str = "", line: int = 0,
         key: str = "", **extra) -> dict:
    r = {"level": level, "module": module, "item": item, "severity": severity, "key": key, "file": file or module,
         "line": line, "detail": detail}
    r.update(extra)
    return r


def _claims(text: str) -> dict:
    """Largest number the first 40 lines of the notes state for each count (a line may also state sub-counts)."""
    out = {}
    for name, pat in COUNT_CLAIMS:
        for ln in text.splitlines()[:40]:
            for m in pat.finditer(ln):
                n = int(m.group(1).replace(",", ""))
                if name not in out or n > out[name][0]:
                    out[name] = (n, ln.strip()[:160])
    return out


def module_checks(m: Module, all_names: dict[str, set], notes_text: str | None) -> list[dict]:
    sc, lab, rows = m.scan, m.label, []
    rels = check.relations(sc, lab)
    cnt = check.counts(sc)
    ths = [d for d in sc.decls if d.kind in THEOREMS]
    related_text = " ".join(_norm(r["theorem"] + " " + r["statement"]) for r in rels)
    rdefs = reading_defs(sc)
    if not rdefs and len(ths) > 0:
        rows.append(_row("module", lab, "no_reading_namespace", "no definitions in a `Reading` namespace (item A)", "info"))
    for d in rdefs:
        if d.kind not in ("def", "abbrev"):
            continue
        tail = _norm(d.name.split(".")[-1])
        if tail and not any(tail in _norm(t.full + " " + t.signature) for t in ths):
            rows.append(_row("module", lab, "reading_unrelated", f"`{d.full}` is not mentioned by any theorem: relation to the chosen reading unproved (item A)",
                             file=lab, line=d.line, name=d.full))
    if len([d for d in sc.decls if d.kind != "field"]) and not any(check.is_satisfiable_like(d) for d in sc.decls):
        rows.append(_row("module", lab, "no_satisfiable", "no satisfiable-like theorem (item B)"))
    kinds = {r["kind"] for r in rels}
    none_found = bool(notes_text and NONE_FOUND.search(notes_text))
    if ths and not ({"follows_from", "redundancy"} & kinds) and not none_found:
        rows.append(_row("module", lab, "no_redundancy_report", "no redundancy theorem and the notes do not say none was found (item C)"))
    if sc.sorries:
        rows.append(_row("module", lab, "sorry", f"sorry at lines {sc.sorries[:10]} (item E)", line=sc.sorries[0]))
    for d in sc.decls:
        if d.kind == "axiom":
            rows.append(_row("module", lab, "axiom", f"axiom `{d.full}`: needs grounds in the notes (item E)", file=lab, line=d.line, name=d.full))
    if ths and len(ths) == len(rels):
        rows.append(_row("module", lab, "no_consequence", "every theorem is a reading relation or a satisfiable witness; no consequence theorem (item E)", "info"))
    for d in sc.decls:
        if d.kind in ("def", "abbrev", "structure", "inductive") and re.search(r"naive", d.name, re.I):
            tail = _norm(d.name.split(".")[-1]).replace("naive", "")
            if not any(r["kind"] in ("naive_collapses", "naive_fails") and tail and tail[:6] in _norm(r["theorem"] + r["statement"])
                       for r in rels) and not any(r["kind"] in ("naive_collapses", "naive_fails") for r in rels):
                rows.append(_row("module", lab, "naive_without_collapse", f"`{d.full}` has no collapse/fails theorem (item F)", file=lab, line=d.line, name=d.full))
    if m.notes is None:
        rows.append(_row("module", lab, "no_notes", "no NOTES file for this module"))
        return rows
    claims = _claims(notes_text or "")
    actual = {"theorems": cnt["theorems"], "lines": cnt["lines"], "alternative_readings": len([d for d in rdefs if d.kind in ("def", "abbrev", "structure")])}
    for k, (n, ln) in claims.items():
        a = actual[k]
        tol = {"lines": max(10, a // 20), "theorems": 0, "alternative_readings": 0}[k]
        if abs(a - n) > tol:
            rows.append(_row("module", lab, "notes_count_differs", f"notes state {n} {k.replace('_', ' ')}, the file has {a}",
                             file=m.notes.name, claimed=n, actual=a, what=k, quote=ln))
    if sc.sorries and notes_text and NO_SORRY.search(notes_text):
        rows.append(_row("module", lab, "notes_claims_no_sorry", f"the notes say there is no sorry; the file has sorry at lines {sc.sorries[:5]}", file=m.notes.name))
    return rows


def notes_checks(m: Module, text: str, index: ns.LeanIndex, per_module_names: dict[str, set], known: set | None,
                 all_ctors: set | None = None, all_ns: set | None = None) -> list[dict]:
    rows, lab = [], m.label
    own = per_module_names[lab]
    seen = set()
    all_ns = all_ns or set()
    for no, ln in enumerate(text.splitlines(), 1):
        for n in notes_free.backticked(ln):
            base = re.split(r"[\s(]", n, 1)[0].rstrip(".,;:")
            if not re.fullmatch(r"[A-Za-z_][\w.']*", base) or "." not in base + "." or base in seen:
                continue
            if not re.search(r"[a-z_][A-Z]|_|^[A-Z][a-z]+[A-Z]", base) and "." not in base:
                continue                           # plain words and `Prop`-like core names are not cited names
            seen.add(base)
            if base in (all_ctors or ()) or base.split(".")[-1] in {c.split(".")[-1] for c in (all_ctors or ())} and "." in base:
                continue
            if base in CORE_NAMES or base in all_ns or re.match(r"[A-Za-z]{1,2}\.", base) or base.endswith((".lean", ".md", ".json")) or base in m.ctors \
                    or any(base in o.ctors for o in [m]) or base.split(".")[-1] in {c.split(".")[-1] for c in m.ctors} and "." in base:
                continue
            if base in own or any(base.endswith("." + x) or x.endswith("." + base) for x in own):
                continue
            hit = index.find(base) or (index.find(base.split(".")[-1]) if "." in base else [])
            if hit:
                rows.append(_row("module", lab, "notes_name_elsewhere", f"`{base}` is declared in another module of the run", "info",
                                 file=m.notes.name, line=no, name=base))
            elif _looks_lean_name(base):
                rows.append(_row("module", lab, "notes_name_unresolved", f"`{base}` is cited in the notes and declared in no module of the run (stale name?)",
                                 file=m.notes.name, line=no, name=base))
    return rows


def _looks_lean_name(s: str) -> bool:
    return bool(re.search(r"_", s)) or bool(re.search(r"[a-z][A-Z]", s)) or "." in s and s.split(".")[0][:1].isupper()


def article_checks(m: Module, text: str | None, known: set | None, index: ns.LeanIndex) -> list[dict]:
    rows, lab = [], m.label
    items = notes_free.parse(text, m.notes.name, index, known) if text and m.notes else []
    notes_keys: dict[str, list] = {}
    for it in items:
        if it.category in ARTICLE_CATS:
            for k in it.keys:
                notes_keys.setdefault(k, []).append(it)
    note_arts = {re.match(r"(A\d+(?:_\d+)?)", k).group(1): k for k in notes_keys if re.match(r"A\d+", k)}
    if m.notes:
        for a in sorted(m.articles - set(note_arts), key=lambda s: int(re.match(r"A(\d+)", s).group(1))):
            rows.append(_row("article", lab, "lean_article_no_notes", f"the module names {a} in its declarations; the notes do not discuss it",
                             "info", key=a))
        if m.articles:
            for a, k in sorted(note_arts.items(), key=lambda kv: int(re.match(r"A(\d+)", kv[0]).group(1))):
                if a not in m.articles and not _covered_by_comments(m, a):
                    it = notes_keys[k][0]
                    sev = "review" if any(x.category == "reading" for x in notes_keys[k]) else "info"
                    rows.append(_row("article", lab, "notes_article_not_in_module",
                                     f"the notes describe {a} ({it.category}), but the module has no declaration or comment for it",
                                     sev, file=m.notes.name, line=it.line, key=a, quote=it.text[:120]))
    for it in items:
        if it.category not in ALT_CATS or it.role != "alternative" and not it.keys:
            continue
        key = it.keys[0] if it.keys else ""
        cited_reading = [n for n in it.lean if "Reading" in n or n.split(".")[-1][:3] == "Art"]
        if cited_reading and not it.theorems and not _has_relation(m, cited_reading):
            rows.append(_row("article", lab, "alternative_unproved",
                             f"alternative names {', '.join('`' + n + '`' for n in cited_reading[:3])} and no theorem relating it",
                             file=m.notes.name, line=it.line, key=key, quote=it.text[:120]))
        elif not it.lean and not it.theorems:
            rows.append(_row("article", lab, "alternative_prose_only", "alternative stated in prose only, no Lean definition named", "info",
                             file=m.notes.name, line=it.line, key=key, quote=it.text[:120]))
    return rows


def _has_relation(m: Module, names: list[str]) -> bool:
    """A theorem of the module whose name or statement mentions the (normalised) tail of one of the Reading names."""
    ths = [_norm(d.full + " " + d.signature) for d in m.scan.decls if d.kind in THEOREMS]
    return any(_norm(n.split(".")[-1]) in t for n in names for t in ths)


def _covered_by_comments(m: Module, akey: str) -> bool:
    n = int(re.match(r"A(\d+)", akey).group(1))
    for c in m.scan.comments:
        if c.kind in ("doc", "mod") and any(r.article == n for r, _ in leanscan.comment_refs(c.text)):
            return True
    return False


def coverage_rows(cov_rows: list[dict], modules: list[Module]) -> list[dict]:
    out = []
    for c in cov_rows:
        if c["status"] == "covered":
            continue
        k = cov.parse_uid(c["unit_id"])
        out.append(_row("article", "", "coverage_gap", f"{c['unit_id']} is {c['status']}", key=article_key(k[0], k[1]) if k else "",
                        unit_id=c["unit_id"], status=c["status"]))
    return out


def run_postpass(files: list[Path], notes: list[Path], run: Path, index: ns.LeanIndex, known: set | None = None,
                 cov_rows: list[dict] | None = None, log=lambda s: None) -> dict:
    mods = modules_of(run, files, notes)
    names = {m.label: {d.full for d in m.scan.decls} | {d.name for d in m.scan.decls} for m in mods}
    all_ns = namespaces(mods)
    all_ctors = set().union(*[m.ctors for m in mods]) if mods else set()
    rows: list[dict] = []
    for m in mods:
        text = m.notes.read_text(encoding="utf-8") if m.notes else None
        log(f"postpass {m.label} ({len(m.scan.decls)} decls, notes {m.notes.name if m.notes else 'none'})")
        rows += module_checks(m, names, text)
        if text:
            rows += notes_checks(m, text, index, names, known, all_ctors, all_ns)
        rows += article_checks(m, text, known, index)
    if cov_rows is not None:
        rows += coverage_rows(cov_rows, mods)
    summary = summarise(rows, mods)
    return {"rows": rows, "summary": summary, "modules": [{"module": m.label, "notes": m.notes.name if m.notes else None,
                                                           "articles": len(m.articles)} for m in mods]}


def summarise(rows: list[dict], mods: list[Module]) -> dict:
    by_item: dict[str, int] = {}
    per_module: dict[str, dict] = {}
    for r in rows:
        by_item[r["item"]] = by_item.get(r["item"], 0) + 1
        if r["module"]:
            d = per_module.setdefault(r["module"], {})
            d[r["item"]] = d.get(r["item"], 0) + 1
    return {"modules": len(mods), "rows": len(rows), "review": sum(1 for r in rows if r["severity"] == "review"),
            "info": sum(1 for r in rows if r["severity"] == "info"), "by_item": dict(sorted(by_item.items())),
            "per_module": per_module}


def render(res: dict, title: str) -> str:
    out = [f"# {title}", "", "Post-pass checklist of a no-harness run (FN2). Rows are review candidates, not errors.", ""]
    s = res["summary"]
    out.append(f"{s['modules']} modules, {s['rows']} rows ({s['review']} review, {s['info']} info).\n")
    out += ["| item | rows |", "|---|---|"] + [f"| {k} | {v} |" for k, v in s["by_item"].items()] + [""]
    for m in res["modules"]:
        mine = [r for r in res["rows"] if r["module"] == m["module"]]
        out.append(f"## {m['module']} (notes: {m['notes'] or 'none'})")
        if not mine:
            out += ["", "No findings.", ""]
            continue
        out.append("")
        for r in mine:
            ref = f" `{r['file']}:{r['line']}`" if r.get("line") else ""
            key = f" [{r['key']}]" if r.get("key") else ""
            out.append(f"- **{r['item']}** ({r['severity']}){key}{ref}: {r['detail']}")
        out.append("")
    rest = [r for r in res["rows"] if not r["module"]]
    if rest:
        out += ["## Coverage gaps", ""] + [f"- {r['detail']}" for r in rest] + [""]
    return "\n".join(out) + "\n"
