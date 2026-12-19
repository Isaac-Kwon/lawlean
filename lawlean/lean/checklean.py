# SPDX-License-Identifier: Apache-2.0
"""Lean export for scripts/17_check.py: per-law fact modules (Lawlean.Check.Facts) and per-group certificates.

facts/<LAW>.lean   `def facts : Facts := …` + `#eval expect facts [(code, n) …]` — the build fails if Lean's
                   `Check.run` and Python's `defects.check_facts` count differently.
certs/<GROUP>.lean the sym run's Lean for that group (lawlean/lean/symir.py) + one theorem per N3/N6/N7 finding, proved
                   with the lemmas of `Lawlean.Check.Sem`. A theorem that fails is reported as "not certified".
"""
from __future__ import annotations

import json
import re
from collections import Counter

from lawlean.lean import propfm
from lawlean.leangen.header import header_lines
from lawlean.lean.symir import SymError, decl_ident, full_id, lean_name, to_lean

CHUNK = 800


def s(x) -> str:
    x = re.sub(r"[\x00-\x1f\x7f]", " ", str(x))
    return json.dumps(x, ensure_ascii=False)


def b(x) -> str:
    return "true" if x else "false"


def strs(xs) -> str:
    return "[" + ", ".join(s(x) for x in xs) + "]"


def _list(name: str, typ: str, items: list[str], out: list[str]) -> str:
    """Emit `items` in chunks (long literals are slow to elaborate) and return the expression joining them."""
    if not items:
        return "[]"
    parts = []
    for i in range(0, len(items), CHUNK):
        nm = f"{name}{i // CHUNK}"
        out.append(f"def {nm} : List {typ} := [\n  " + ",\n  ".join(items[i:i + CHUNK]) + "]")
        parts.append(nm)
    return " ++ ".join(parts)


def facts_module(F: dict, expected: Counter, module_ns: str) -> str:
    laws = [F["law"]] + [m for m in F.get("members") or [] if m != F["law"]]
    out = header_lines(laws) + ["import Lawlean.Check", "", "set_option maxRecDepth 100000", "",
           f"/-! 자동 생성: scripts/17_check.py lean — {F['law']}. 고치지 말 것 (다시 생성). -/", "",
           f"namespace {module_ns}", "open Lawlean Lawlean.Check", ""]
    fields = {}
    fields["units"] = _list("units", "UnitF", [f"⟨{s(u['id'])}, {b(u['deleted'])}⟩" for u in F["units"]], out)
    fields["refs"] = _list("refs", "RefF", [f"⟨{s(r['src'])}, {s(r['dst'])}, {s(r['kind'])}, {s(r['lawName'])}, {b(r['ambiguous'])}⟩"
                                            for r in F["refs"]], out)
    fields["delegs"] = _list("delegs", "DelegF", [f"⟨{s(d['src'])}, {s(d['instrument'])}, {strs(d['subLaws'])}⟩" for d in F["delegs"]], out)
    fields["inbound"] = _list("inbound", "(String × String)", [f"({s(a)}, {s(c)})" for a, c in F["inbound"]], out)
    fields["lawsInForce"] = strs(F["lawsInForce"])
    fields["lawsKnown"] = strs(F["lawsKnown"])
    fields["terms"] = _list("terms", "TermF", [f"⟨{s(t['id'])}, {s(t['term'])}, {s(t['definedIn'])}, {s(t['scope'])}, {s(t['body'])}⟩"
                                               for t in F["terms"]], out)
    fields["termUses"] = strs(F["termUses"])
    fields["norms"] = _list("norms", "NormF", [
        f"⟨{s(n['id'])}, {s(n['src'])}, .{n['kind']}, {strs(n['subjHeads'])}, {strs(n['actHeads'])}, "
        f"{propfm.to_lean(n['skelApplies'])}, {propfm.to_lean(n['skelExemptAll'])}, {propfm.to_lean(n['skelAct'])}, "
        f"{s(n['canon'])}, {strs(n['overrides'])}, {s(n['tgt'])}, {s(n['obj'])}⟩" for n in F["norms"]], out)
    fields["pairs"] = _list("pairs", "PairF", [f"⟨{s(p['a'])}, {s(p['b'])}, {propfm.to_lean(p['joint'])}⟩" for p in F["pairs"]], out)
    fields["sanctions"] = _list("sanctions", "SanctionF", [
        f"⟨{s(x['id'])}, {s(x['sort'])}, {strs(x['breaches'])}, {strs(x['unlicensed'])}, {strs(x['dangling'])}, "
        f"{strs(x['triggers'])}, {strs(x['violates'])}, {x['caps']}, {b(x['selfContained'])}⟩" for x in F["sanctions"]], out)
    fields["vocab"] = _list("vocab", "VocabF", [f"⟨{s(v['name'])}, {s(v['kind'])}, {v['arity']}, {strs(v['deps'])}, {s(v['src'])}⟩"
                                                for v in F["vocab"]], out)
    fields["uses"] = _list("uses", "(String × Nat)", [f"({s(a)}, {n})" for a, n in F["uses"]], out)
    out.append("")
    out.append("def facts : Facts :=")
    out.append(f"  {{ law := {s(F['law'])}")
    for k, v in fields.items():
        out.append(f"    {k} := {v}")
    out[-1] += " }"
    out.append("")
    exp = ", ".join(f"({s(c)}, {n})" for c, n in expected.items())
    out.append(f"#eval expect facts [{exp}]")
    out.append("")
    out.append(f"end {module_ns}")
    return "\n".join(out) + "\n"


def cert_module(doc: dict, findings: list[dict], sym: dict) -> tuple[str | None, list[dict], str]:
    """Sym run Lean for one group + theorems for its N3/N6/N7 findings. Returns (text, theorems, note)."""
    group = doc["law"]
    ids = [full_id(n, group) for n in doc.get("norms") or []]
    dup = [i for i, c in Counter(ids).items() if c > 1]
    if dup:
        return None, [], f"norm ids repeated in the group ({', '.join(dup[:3])}) — symir would not compile it"
    try:
        text, _ = to_lean(doc, allow_dangling=True, autofix=True)
    except (SymError, KeyError, TypeError, ValueError) as e:
        return None, [], f"symir: {str(e)[:160]}"
    ns = f"Lawlean.SymRun.L{group.lstrip('L')}"
    text = text.replace("namespace Lawlean.Sym.", "namespace Lawlean.SymRun.").replace("end Lawlean.Sym.", "end Lawlean.SymRun.")
    text = text.replace("import Lawlean.Sym\n", "import Lawlean.Check\n", 1)
    short = {i: decl_ident(lean_name(i, group)) for i in ids}        # full id (as in findings) → Lean name
    thms, lines = [], ["", "/-! ## certificates (scripts/17_check.py) — one theorem per finding, from Lawlean.Check.Sem -/", "",
                      f"namespace {ns}", "open Lawlean Lawlean.Sym Lawlean.Check", ""]
    for i, f in enumerate(findings):
        if f["code"] == "N3":
            nid = short.get(f["info"])
            if not nid:
                continue
            name = f"cert{i}_N3"
            lines += [f"/-- N3 {f['at']} punishes the breach of {f['info']}, which is not a duty: it can never fire -/",
                      f"theorem {name} : ∀ w k, ¬ Sym.NormB.violatedBy {nid} w k :=",
                      f"  Lawlean.Check.Sem.breach_of_nonduty_never _ (by decide) (by decide)", ""]
        elif f["code"] in ("N6", "N7"):
            nid = short.get(f["at"])
            if not nid:
                continue
            name = f"cert{i}_{f['code']}"
            what = "applies" if f["code"] == "N6" else "applies"
            lines += [f"/-- {f['code']} {f['at']}: {'condition can never hold' if f['code'] == 'N6' else 'exemption always holds'} -/",
                      f"theorem {name} : ∀ w k, ¬ Sym.NormB.{what} {nid} w k := by",
                      f"  intro w k h",
                      f"  simp only [Sym.NormB.{what}, {nid}] at h",
                      f"  grind", ""]
        else:
            continue
        thms.append({"name": name, "code": f["code"], "at": f["at"], "info": f.get("info", "")})
    lines.append(f"end {ns}")
    return text + "\n".join(lines) + "\n", thms, ""


# XK10: kernel-checked vacuity of the translation-defect layer (lawlean.lean.transdefects, codes TV1-TV3). Same
# proof method as the N6/N7 certificates; a theorem that does not check means the skeleton verdict is not certified.
VACUITY_CODES = ("TV1", "TV2", "TV3")


def vacuity_certs(doc: dict, findings: list[dict]) -> tuple[str | None, list[dict], str]:
    """Sym run Lean for one group + one theorem per TV finding (finding: {"code", "norm": full id}).
    TV1/TV3: the norm never applies. TV2: it can never be violated."""
    group = doc["law"]
    ids = [full_id(n, group) for n in doc.get("norms") or []]
    dup = [i for i, c in Counter(ids).items() if c > 1]
    if dup:
        return None, [], f"norm ids repeated in the group ({', '.join(dup[:3])}) — symir would not compile it"
    try:
        text, _ = to_lean(doc, allow_dangling=True, autofix=True)
    except (SymError, KeyError, TypeError, ValueError) as e:
        return None, [], f"symir: {str(e)[:160]}"
    ns = f"Lawlean.SymRun.L{group.lstrip('L')}"
    text = text.replace("namespace Lawlean.Sym.", "namespace Lawlean.SymRun.").replace("end Lawlean.Sym.", "end Lawlean.SymRun.")
    text = text.replace("import Lawlean.Sym\n", "import Lawlean.Check\n", 1)
    short = {i: decl_ident(lean_name(i, group)) for i in ids}
    kinds = {full_id(n, group): n.get("kind") for n in doc.get("norms") or []}
    thms, lines = [], ["", "/-! ## vacuity certificates (lawlean.lean.transdefects, XK10) -/", "",
                      f"namespace {ns}", "open Lawlean Lawlean.Sym Lawlean.Check", ""]
    for i, f in enumerate(findings):
        if f["code"] not in VACUITY_CODES or f["norm"] not in short:
            continue
        nid, name = short[f["norm"]], f"vac{i}_{f['code']}"
        if f["code"] == "TV2":
            ful = ", Sym.NormB.fulfilled" if kinds.get(f["norm"]) == "obligation" else ""
            lines += [f"/-- TV2 {f['norm']}: can never be violated -/",
                      f"theorem {name} : ∀ w k, ¬ Sym.NormB.violatedBy {nid} w k := by",
                      "  intro w k h",
                      f"  simp only [Sym.NormB.violatedBy, Sym.NormB.applies{ful}, {nid}] at h",
                      "  grind", ""]
        else:
            lines += [f"/-- {f['code']} {f['norm']}: never applies -/",
                      f"theorem {name} : ∀ w k, ¬ Sym.NormB.applies {nid} w k := by",
                      "  intro w k h",
                      f"  simp only [Sym.NormB.applies, {nid}] at h",
                      "  grind", ""]
        thms.append({"name": name, "code": f["code"], "norm": f["norm"]})
    lines.append(f"end {ns}")
    return text + "\n".join(lines) + "\n", thms, ""
