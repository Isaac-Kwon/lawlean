# SPDX-License-Identifier: Apache-2.0
"""FN5: relations between article readings, read from theorem names and statements of a no-harness Lean file.

Kinds (rows of relations.jsonl: kind, theorem, from, to, file, line):
  implies_chosen    `<reading>_implies_chosen`: a rejected reading implies the chosen field
  follows_from      `<x>_follows_from_<y>`: x is redundant given y (a review candidate, not an error)
  implies           other `<x>_implies_<y>`
  equivalent        `<x>_iff_<y>` / `_equiv_`
  naive_collapses   `naive_*_collapses`: the naive reading, with its neighbours, gives an absurd consequence
  naive_fails       `naive_*_fails`: the naive reading fails in the model
  redundancy        a name with `redundant`
  satisfiable       `satisfiable`-like: a model of the formalised articles
  field_implication a theorem whose hypotheses and conclusion mention different article fields (art12_3 ...)
Statements are read only to find article names (hypothesis types versus conclusion); nothing is proved or
judged. A file without a `satisfiable`-like theorem is flagged `no_satisfiable`.
"""
from __future__ import annotations

import re


from lawlean.nh import leanscan
from lawlean.nh.leanscan import Decl, Scan

SAT_NAME = re.compile(r"(^|_)(satisf\w*|consisten\w*|witness|nonvacuous|non_vacuous)($|_)", re.I)
_IDENT = re.compile(r"[A-Za-z_][\w.']*")
KINDS = ("implies_chosen", "follows_from", "implies", "equivalent", "naive_collapses", "naive_fails",
         "redundancy", "satisfiable", "field_implication")


def split_signature(sig: str) -> tuple[list[tuple[str, str]], str]:
    """(binders as (names, type), conclusion) of the text between a theorem name and `:=`."""
    binders: list[tuple[str, str]] = []
    i, n = 0, len(sig)
    while i < n:
        c = sig[i]
        if c.isspace():
            i += 1
        elif c in "({⟨⦃[":
            depth, j = 0, i
            while j < n:
                if sig[j] in leanscan.OPEN:
                    depth += 1
                elif sig[j] in leanscan.CLOSE:
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            inner = sig[i + 1:j]
            if c == "[":
                binders.append(("", inner.strip()))
            else:
                k = _top_colon(inner)
                binders.append((inner[:k].strip(), inner[k + 1:].strip()) if k >= 0 else (inner.strip(), ""))
            i = j + 1
        elif c == ":" and not sig.startswith(":=", i):
            return binders, sig[i + 1:].strip()
        else:
            break
    return binders, ""


def _top_colon(s: str) -> int:
    depth = 0
    for k, c in enumerate(s):
        if c in leanscan.OPEN:
            depth += 1
        elif c in leanscan.CLOSE:
            depth -= 1
        elif c == ":" and depth == 0 and not s.startswith(":=", k):
            return k
    return -1


def article_tokens(text: str) -> list[str]:
    """Identifiers (last component) in the text that carry an article reference: art12_3, Art16Literal ..."""
    out = []
    for m in _IDENT.finditer(text):
        tok = m.group(0).split(".")[-1]
        if leanscan.name_refs(tok) and tok not in out:
            out.append(tok)
    return out


def _arts(*texts: str) -> list[str]:
    out: list[str] = []
    for t in texts:
        for r in leanscan.name_refs(t):
            if r.key() not in out:
                out.append(r.key())
    return out


def is_satisfiable_like(d: Decl) -> bool:
    if d.kind not in ("theorem", "lemma"):
        return False
    if SAT_NAME.search(d.name.split(".")[-1]):
        return True
    _, concl = split_signature(d.signature)
    binders, _ = split_signature(d.signature)
    return concl.startswith("∃") and "∧" in concl and not [b for b in binders if b[0]]


def relations(sc: Scan, file_label: str | None = None) -> list[dict]:
    label = file_label or sc.path
    rows = []
    for d in sc.decls:
        if d.kind not in ("theorem", "lemma"):
            continue
        base = d.name.split(".")[-1]
        binders, concl = split_signature(d.signature)
        hyp_types = [t for nm, t in binders if t and nm]
        hyp_tok = [x for t in hyp_types for x in article_tokens(t)]
        concl_tok = article_tokens(concl)
        first_hyp = next((_IDENT.match(t).group(0) for t in hyp_types if _IDENT.match(t)), "")
        kind = frm = to = None
        if is_satisfiable_like(d):
            kind, frm, to = "satisfiable", "", ""
        elif "_implies_chosen" in base:
            left = base.split("_implies_chosen")[0]
            kind = "implies_chosen"
            frm = next((t for t in hyp_tok), "") or left
            to = (next(iter(leanscan.name_refs(left)), None) and
                  "art" + "_".join(str(x) for x in (leanscan.name_refs(left)[0].article, leanscan.name_refs(left)[0].para) if x)
                  + " (chosen)") or "chosen"
        elif "_follows_from_" in base:
            left, right = base.split("_follows_from_", 1)
            kind, frm, to = "follows_from", right, left
        elif base.startswith("naive_") and base.endswith("_collapses") or "collapses" in base:
            kind, frm, to = "naive_collapses", (", ".join(hyp_tok) or first_hyp), "absurd consequence"
        elif base.startswith("naive_") and ("_fails" in base or base.endswith("_fails")):
            kind, frm, to = "naive_fails", "naive reading", "model"
        elif "redundan" in base:
            kind, frm, to = "redundancy", ", ".join(hyp_tok), ", ".join(concl_tok) or base
        elif re.search(r"_(iff|equiv\w*)_", base):
            left, right = re.split(r"_(?:iff|equiv\w*)_", base, 1)
            kind, frm, to = "equivalent", left, right
        elif "_implies_" in base:
            left, right = base.split("_implies_", 1)
            kind, frm, to = "implies", left, right
        elif hyp_tok and concl_tok and set(hyp_tok) != set(concl_tok):
            kind, frm, to = "field_implication", ", ".join(hyp_tok), ", ".join(concl_tok)
        if not kind:
            continue
        rows.append({"kind": kind, "theorem": d.full, "from": frm, "to": to, "file": label, "line": d.line,
                     "from_units": _arts(frm or "", *hyp_tok), "to_units": _arts(to or "", *concl_tok),
                     "statement": " ".join((d.signature or "").split())[:300]})
    return rows


def counts(sc: Scan) -> dict:
    def n(*kinds): return sum(1 for d in sc.decls if d.kind in kinds)
    return {"lines": sc.text.count("\n") + 1, "theorems": n("theorem", "lemma"), "defs": n("def", "abbrev", "instance"),
            "structures": n("structure", "class"), "inductives": n("inductive"), "opaque": n("opaque"),
            "axioms": n("axiom"), "sorry": len(sc.sorries), "fields": n("field"),
            "satisfiable_theorems": [d.full for d in sc.decls if is_satisfiable_like(d)]}


def flags(sc: Scan, file_label: str | None = None) -> list[dict]:
    label = file_label or sc.path
    out = []
    if not [d for d in sc.decls if d.kind != "field"]:
        return out                      # an import-only module (the root of a Lake library)
    if not any(is_satisfiable_like(d) for d in sc.decls):
        out.append({"flag": "no_satisfiable", "file": label,
                    "detail": "no theorem named satisfiable/consistent/witness and no closed existential model"})
    if sc.sorries:
        out.append({"flag": "sorry", "file": label, "detail": f"sorry at lines {sc.sorries[:10]}"})
    if any(d.kind == "axiom" for d in sc.decls):
        out.append({"flag": "axiom", "file": label, "detail": "axiom declarations need grounds in NOTES"})
    return out


# ---------------------------------------------------------------- driver

def discover(run) -> tuple[str, list]:
    """('project', dir) for a Lake project, else ('files', the .lean files directly in the directory)."""
    from pathlib import Path
    from lawlean.nh import leanrun
    run = Path(run)
    if leanrun.is_project(run):
        return "project", [run]
    return "files", sorted(run.glob("*.lean"))


def check_files(files, lake_dir, base=None, log=lambda s: None) -> dict:
    """Compile each file (`lake env lean <file>` from lake_dir) and scan it. Returns
    {"files": [...], "relations": [...], "flags": [...]}."""
    from pathlib import Path
    from lawlean.nh import leanrun
    out = {"files": [], "relations": [], "flags": []}
    for f in map(Path, files):
        label = f.relative_to(base).as_posix() if base else f.name
        log(f"compile {label}")
        res = leanrun.run_lean(f, lake_dir)
        out["files"].append(_scanned(f, label, leanrun.summarise_output(res)))
        _collect(out)
    return out


def check_project(proj, log=lambda s: None) -> dict:
    from pathlib import Path
    from lawlean.nh import leanrun
    proj = Path(proj)
    out = {"files": [], "relations": [], "flags": []}
    with leanrun.ProjectWork(proj) as w:
        for mod in leanrun.module_order(w.modules):
            src = proj / w.modules[mod].relative_to(w.dir)
            label = src.relative_to(proj).as_posix()
            log(f"compile {mod}")
            res = w.compile(mod)
            e = _scanned(src, label, leanrun.summarise_output(res))
            e["module"] = mod
            out["files"].append(e)
    _collect(out)
    return out


def _scanned(f, label, compile_summary) -> dict:
    sc = leanscan.scan(f.read_text(encoding="utf-8"), label)
    rel = relations(sc, label)
    return {"file": label, "compile": compile_summary, "counts": counts(sc),
            "has_satisfiable": any(is_satisfiable_like(d) for d in sc.decls),
            "flags": flags(sc, label), "_relations": rel}


def _collect(out: dict) -> None:
    out["relations"] = [r for e in out["files"] for r in e.get("_relations", [])]
    out["flags"] = [x for e in out["files"] for x in e["flags"]]


def finish(out: dict) -> dict:
    """Drop the working keys; add the summary."""
    for e in out["files"]:
        e.pop("_relations", None)
    by_kind: dict[str, int] = {}
    for r in out["relations"]:
        by_kind[r["kind"]] = by_kind.get(r["kind"], 0) + 1
    out["summary"] = {"files": len(out["files"]), "compiled_ok": sum(1 for e in out["files"] if e["compile"]["ok"]),
                      "relations": len(out["relations"]), "relations_by_kind": by_kind,
                      "flags": [f"{x['flag']}:{x['file']}" for x in out["flags"]]}
    return out
