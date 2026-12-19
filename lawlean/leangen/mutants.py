# SPDX-License-Identifier: Apache-2.0
"""Automatic must-fail generation: mutate a sym document and check that Lean rejects the mutant.

Operators: swap obligation/prohibition (a permission is turned into either), drop a proviso (`exempt`, `alt`,
a condition-level `¬ …`), swap the subject, and drop one conjunct / disjunct. Two measures per mutant:

claims  theorems generated from the *original* document (what each norm and sanction says), proved against the
        mutant's definitions. A mutant is rejected when at least one no longer checks. This tests that the change
        is visible in Lean; it is derived from the same formulas, so it says nothing about their correctness.
suite   the hand-written claims of this law (lean/Lawlean/Validation and the document's `checks`). The mutant is
        caught when a must-pass breaks or a must-fail now proves. This measures how strong those claims are.

  python -m lawlean.leangen.mutants --sym sym/examples/L011357.sym.json [--limit 30] [-j 4] [--out DIR] [--autofix]

--autofix: for documents assembled from LLM answers (scripts/dev/sym_lean_batch.py doc), which 13_sym_run emits
with the emitter's mechanical repairs.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lawlean.lean.symir import CORE_ROLES, Emitter, Parser, part_ident, to_lean, var_ident

from .header import ROOT

SUITE = ROOT / "lean" / "Lawlean" / "Validation"
OPERATORS = ("modality", "proviso", "subject", "operand")
FIELDS = ("subject", "cond", "act", "exempt", "alt", "trigger")


def unparse(n) -> str:
    """AST of symir.Parser → sym formula text."""
    k = n[0]
    if k in ("⊤", "⊥"):
        return k
    if k == "¬":
        return f"¬ {unparse(n[1])}"
    if k in ("∧", "∨"):
        return "(" + f" {k} ".join(unparse(x) for x in n[1] if x[0] != "fix") + ")"
    if k in ("→", "↔"):
        return f"({unparse(n[1])} {k} {unparse(n[2])})"
    if k in ("∀", "∃"):
        return f"({k} {' '.join(n[1])} . {unparse(n[2])})"
    if k == "eq":
        return f"{n[2]} {n[1]} {n[3]}"
    if k == "atom":
        return f"{n[1]}({', '.join(n[2])})"
    if k == "ref":
        return f"@{n[1]}[{n[2]}]({', '.join(n[3])})"
    raise ValueError(f"bad node {n}")


def drops(tree, negated_only: bool):
    """(description, new tree) for every single operand removed from a ∧ / ∨ node; with `negated_only` only the
    `¬ …` operands of a conjunction (condition-level provisos)."""
    k = tree[0]
    if k in ("∧", "∨"):
        xs = [x for x in tree[1] if x[0] != "fix"]     # parser's repair marker, not an operand
        for j, x in enumerate(xs):
            if (negated_only and k == "∧" and x[0] == "¬") or not negated_only:
                rest = xs[:j] + xs[j + 1:]
                yield f"drop {k}-operand {unparse(x)}", rest[0] if len(rest) == 1 else (k, rest)
            for d, new in drops(x, negated_only):
                yield d, (k, xs[:j] + [new] + xs[j + 1:])
    elif k == "¬":
        for d, new in drops(tree[1], negated_only):
            yield d, ("¬", new)
    elif k in ("→", "↔"):
        for i in (1, 2):
            for d, new in drops(tree[i], negated_only):
                yield d, tree[:i] + (new,) + tree[i + 1:]
    elif k in ("∀", "∃"):
        for d, new in drops(tree[2], negated_only):
            yield d, (k, tree[1], new)


def candidates(doc: dict) -> dict[str, list[tuple]]:
    """operator → [(section, index, field, new value, description)] in document order."""
    out = {op: [] for op in OPERATORS}
    unary = [v["name"] for v in doc["vocab"] if v["arity"] == 1 and v["kind"] in ("prim", "def", "delegated", "ext")]
    parties = [p for p in ("공공기관", "개인정보처리자", "보호위원회위원") if p in unary]
    if not parties:        # other laws: the predicates most often used as the whole subject
        whole = Counter(m.group(1) for x in (doc.get("norms") or []) + (doc.get("sanctions") or [])
                        if (m := re.fullmatch(r"\s*([^\s()]+)\(\w+\)\s*", x.get("subject") or "")))
        parties = [p for p, _ in whole.most_common() if p in unary][:2] or unary[:2]
    for section in ("norms", "sanctions"):
        for i, x in enumerate(doc.get(section) or []):
            if section == "norms":
                swaps = {"obligation": ["prohibition"], "prohibition": ["obligation"],
                         "permission": ["obligation", "prohibition"]}.get(x["kind"], [])
                out["modality"] += [(section, i, "kind", k, f"{x['kind']} → {k}") for k in swaps]
                out["proviso"] += [(section, i, f, None, f"drop {f}") for f in ("exempt", "alt") if x.get(f)]
            for f in FIELDS:
                if not x.get(f) or f in ("exempt", "alt"):
                    continue
                tree = Parser(x[f]).parse()
                neg = {d: t for d, t in drops(tree, True)}
                out["proviso"] += [(section, i, f, unparse(t), f"{f}: {d} (proviso)") for d, t in neg.items()]
                if f != "subject":
                    out["operand"] += [(section, i, f, unparse(t), f"{f}: {d}")
                                       for d, t in drops(tree, False) if d not in neg]
            if section == "norms" and not x["vars"]:
                continue
            var = x["vars"][0] if section == "norms" else "x"
            current = x.get("subject", "")
            for p in parties:
                if current != f"{p}({var})":
                    out["subject"].append((section, i, "subject", f"{p}({var})", f"subject {current} → {p}({var})"))
    # one swap per norm before a second one, so the subjects of all norms are covered
    for op in ("modality", "subject"):
        seen: dict = {}
        ranked = []
        for n, c in enumerate(out[op]):
            seen[c[:2]] = seen.get(c[:2], 0) + 1
            ranked.append((seen[c[:2]], n, c))
        out[op] = [c for *_, c in sorted(ranked, key=lambda r: r[:2])]
    return out


def mutants(doc: dict, limit: int = 30) -> list[dict]:
    """Up to `limit` mutants, taken round-robin over the operators (deterministic)."""
    pools = candidates(doc)
    out, k = [], 0
    while len(out) < limit and any(k < len(p) for p in pools.values()):
        for op in OPERATORS:
            if k < len(pools[op]) and len(out) < limit:
                section, i, field, value, desc = pools[op][k]
                m = copy.deepcopy(doc)
                target = m[section][i]
                if value is None:
                    del target[field]
                else:
                    target[field] = value
                out.append({"id": f"M{len(out) + 1:02d}", "operator": op, "target": target["id"],
                            "change": desc, "doc": m})
        k += 1
    return out


# Translation-defect injections (XK17): one document per defect class of lawlean.lean.transdefects, made by the
# operators below. They are NOT part of OPERATORS (those mutate meaning for the Lean suite); these mutate the
# translation, and the detector of that class must find each of them (tests/lean/test_transdefects_mutants.py).
DEFECT_OPERATORS = {
    "TD1": "repeat the first argument of the first two-place atom of cond",
    "TD2": "wrap the act in a quantifier that rebinds the norm's first variable",
    "TD3": "wrap the act in a quantifier over a fresh unused variable",
    "TD4": "replace act by ⊤",
    "TD5": "set exempt to cond",
    "TD6": "negate act (obligation or prohibition only)",
}


def defect_mutants(doc: dict) -> list[dict]:
    """[{id, class, target, change, doc}] for every norm and every class that applies (deterministic order)."""
    out = []
    for i, n in enumerate(doc.get("norms") or []):
        if not n.get("vars"):
            continue
        x = n["vars"][0]
        two = next(((a, b) for m in re.finditer(r"([^\s()∧∨¬∀∃.,]+)\(([^(),]+),\s*([^(),]+)\)", n.get("cond") or "")
                    if m.group(1) not in CORE_ROLES
                    for a, b in [(m.group(0), m.group(2))]), None)
        edits = {"TD1": (("cond", n["cond"].replace(two[0], f"{two[0].split('(')[0]}({two[1]}, {two[1]})", 1)) if two else None),
                 "TD2": ("act", f"∃ {x} . {n['act']}"),
                 "TD3": ("act", f"∃ zz . {n['act']}"),
                 "TD4": ("act", "⊤"),
                 "TD5": (("exempt", n["cond"]) if n.get("cond") and n["cond"] != "⊤" else None),
                 "TD6": (("act", f"¬ ({n['act']})") if n["kind"] in ("obligation", "prohibition") else None)}
        for cls, edit in edits.items():
            if edit is None:
                continue
            m = copy.deepcopy(doc)
            m["norms"][i][edit[0]] = edit[1]
            out.append({"id": f"D{len(out) + 1:03d}", "class": cls, "target": n["id"],
                        "change": DEFECT_OPERATORS[cls], "doc": m})
    return out


def claims(doc: dict, autofix: bool = False) -> list[tuple[str, str]]:
    """(name, Lean theorem) statements of what the original document says, one or two per norm / sanction."""
    em = Emitter(doc, allow_dangling=autofix, autofix=autofix)

    def f(text, variables):
        return em.formula(text, variables) if text else None

    out = []
    for n in doc.get("norms", []):
        name, vs = em.own(n), n["vars"]
        xs, k = " ".join(map(var_ident, vs)), "(" + ", ".join(map(var_ident, vs)) + ")"
        binder = f"({xs} : Entity) " if vs else ""
        parts = [f(n["subject"], vs), f(n.get("cond"), vs) or "True", f"¬ {f(n.get('exempt'), vs) or 'False'}"]
        hyps, args = ["hs", "hc", "he"], "⟨hs, hc, he⟩"
        act = f(n["act"], vs)
        kind = n["kind"]
        if kind == "obligation":
            pred, extra = "violatedBy", [("ha", f"¬ {act}"), ("hl", f"¬ {f(n.get('alt'), vs) or 'False'}")]
            build = f"⟨{args}, fun h => h.elim ha hl⟩"
            split, back = f"⟨{args}, hf⟩", "⟨hs, hc, he, fun h => hf (Or.inl h), fun h => hf (Or.inr h)⟩"
        elif kind == "prohibition":
            pred, extra = "violatedBy", [("ha", act)]
            build, split, back = f"⟨{args}, ha⟩", f"⟨{args}, ha⟩", "⟨hs, hc, he, ha⟩"
        elif kind in ("permission", "power", "right"):
            pred, extra = "licenses", [("ha", act)]
            ctor = {"permission": "Or.inl rfl", "power": "Or.inr (Or.inl rfl)", "right": "Or.inr (Or.inr rfl)"}[kind]
            build, split, back = f"⟨{ctor}, {args}, ha⟩", f"⟨_, {args}, ha⟩", "⟨hs, hc, he, ha⟩"
        else:
            continue
        parts += [p for _, p in extra]
        hyps += [h for h, _ in extra]
        head = f"Sym.NormB.{pred} {name} w {k}"
        tag = re.sub(r"[«»]", "", name).replace(".", "_")
        out.append((f"{tag}_holds", f"theorem {part_ident(f'claim_{tag}_holds')} (w : World) {binder}"
                    + " ".join(f"({h} : {p})" for h, p in zip(hyps, parts)) + f" :\n    {head} :=\n  {build}"))
        out.append((f"{tag}_only", f"theorem {part_ident(f'claim_{tag}_only')} (w : World) {binder}(h : {head}) :\n    "
                    + " ∧ ".join(parts) + f" :=\n  match h with | {split} => {back}"))
    for s in doc.get("sanctions", []):
        name = em.own(s)
        tag = re.sub(r"[«»]", "", name).replace(".", "_")
        for field in ("subject", "trigger"):
            out.append((f"{tag}_{field}", f"theorem {part_ident(f'claim_{tag}_{field}')} (w : World) (x : Entity) :\n    "
                        f"{name}.{field} w x ↔ {f(s[field], ['x'])} :=\n  Iff.rfl"))
    return out


def suite_files(law: str) -> list[tuple[str, str, str]]:
    """(kind, name, body) of the hand-written claims that only need this law's generated module."""
    out = []
    for kind in ("MustPass", "MustFail"):
        for p in sorted((SUITE / kind).glob("*.lean")):
            text = p.read_text(encoding="utf-8")
            imports = re.findall(r"^import (\S+)", text, re.M)
            if f"Lawlean.Sym.{law}" not in text or any("ContraReading" in m for m in imports):
                continue
            out.append((kind, p.stem, re.sub(r"^import \S+\n", "", text, flags=re.M)))
    return out


def assemble(doc: dict, stated: list, suite: list, autofix: bool = False) -> tuple[str, list[tuple[str, str, int, int]]]:
    """One Lean file: the module generated from `doc`, then every claim. Returns the text and the line range of
    each block as (group, name, first, last)."""
    module, _ = to_lean(doc, allow_dangling=autofix, autofix=autofix)
    lines = module.rstrip("\n").split("\n")
    blocks, law = [], doc["law"]
    for j, line in enumerate(lines):
        if line.startswith("theorem check."):
            end = j
            while end + 1 < len(lines) and lines[end + 1].startswith(" "):
                end += 1
            blocks.append(("check", line.split()[1], j + 1, end + 1))

    def add(group, name, text):
        start = len(lines) + 1
        lines.extend(text.strip("\n").split("\n"))
        blocks.append((group, name, start, len(lines)))

    lines += ["", f"open Lawlean Lawlean.Sym Lawlean.Sym.{law}"]
    for name, text in stated:
        add("claim", name, text)
    for kind, name, body in suite:
        lines.append("section")
        add(kind, name, body)
        lines.append("end")
    return "\n".join(lines) + "\n", blocks


def error_lines(path: Path, timeout: int) -> list[int]:
    r = subprocess.run(["lake", "env", "lean", "--json", str(path)], cwd=ROOT / "lean", capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=timeout)
    errs = []
    for line in r.stdout.splitlines():
        if line.startswith("{"):
            d = json.loads(line)
            if d.get("severity") == "error":
                errs.append(d["pos"]["line"])
    if r.returncode and not errs:
        raise RuntimeError(f"lean failed without a located error: {(r.stdout + r.stderr)[:500]}")
    return errs


def judge(errs: list[int], blocks: list) -> dict:
    inside = lambda b: any(b[2] <= e <= b[3] for e in errs)
    return {"claims_failed": sorted(n for g, n, *r in blocks if g == "claim" and inside((g, n, *r))),
            "suite_caught": sorted(n for g, n, a, b in blocks
                                   if (g in ("MustPass", "check") and inside((g, n, a, b)))
                                   or (g == "MustFail" and not inside((g, n, a, b)))),
            "ill_formed": any(not any(b[2] <= e <= b[3] for b in blocks) for e in errs)}


def run_mutants(doc: dict, limit: int = 30, jobs: int = 4, timeout: int = 600, keep: Path | None = None,
                autofix: bool = False):
    """(baseline verdict on the original, one result per mutant)."""
    subprocess.run(["lake", "build", "Lawlean.Sym"], cwd=ROOT / "lean", check=True, capture_output=True)
    stated, suite = claims(doc, autofix), suite_files(doc["law"])
    ms = mutants(doc, limit)
    with tempfile.TemporaryDirectory() as td:
        base = keep or Path(td)
        base.mkdir(parents=True, exist_ok=True)

        def one(item):
            tag, d = item
            text, blocks = assemble(d, stated, suite, autofix)
            p = base / f"{tag}.lean"
            p.write_bytes(text.encode("utf-8"))
            return judge(error_lines(p, timeout), blocks)

        with ThreadPoolExecutor(jobs) as pool:
            verdicts = list(pool.map(one, [("original", doc)] + [(m["id"], m["doc"]) for m in ms]))
    results = [{**{k: m[k] for k in ("id", "operator", "target", "change")}, **v} for m, v in zip(ms, verdicts[1:])]
    return {**verdicts[0], "claims": len(stated), "suite": len(suite) + len(doc.get("checks", []))}, results


def rate(results: list, key: str) -> str:
    n = sum(1 for r in results if r[key] or r["ill_formed"])
    return f"{n}/{len(results)} ({100 * n / len(results):.0f}%)" if results else "0/0"


def report(laws: list) -> str:
    out = ["# Must-fail mutants", "",
           "claims = theorems generated from the original document (visibility of the change in Lean);",
           "suite = hand-written claims of the law (their strength). Neither says the original is correct.", ""]
    for law, base, results in laws:
        out += [f"## {law}", "", f"{len(results)} mutants; {base['claims']} generated claims, {base['suite']} "
                "hand-written claims.", "", f"- rejected by generated claims: {rate(results, 'claims_failed')}",
                f"- caught by hand-written claims: {rate(results, 'suite_caught')}", "",
                "| operator | mutants | claims | suite |", "|---|---|---|---|"]
        for op in OPERATORS:
            rs = [r for r in results if r["operator"] == op]
            if rs:
                out.append(f"| {op} | {len(rs)} | {rate(rs, 'claims_failed')} | {rate(rs, 'suite_caught')} |")
        out += ["", "Mutants no hand-written claim catches (review candidates for new claims):", ""]
        out += [f"- {r['id']} {r['target']}: {r['change']}" for r in results
                if not r["suite_caught"] and not r["ill_formed"]] + [""]
    return "\n".join(out)


def main(argv=None) -> int:
    from .runmeta import Run, write_text
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sym", required=True, nargs="+")
    ap.add_argument("--limit", type=int, default=30, help="mutants per law")
    ap.add_argument("-j", "--jobs", type=int, default=4)
    ap.add_argument("--out", help="run directory (default: out/runs/<run_id>)")
    ap.add_argument("--autofix", action="store_true", help="batch documents: emit with the mechanical repairs")
    a = ap.parse_args(argv)
    run = Run("lean_mutants", a.out)
    laws, rows, bad = [], [], False
    for path in a.sym:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        base, results = run_mutants(doc, a.limit, a.jobs, keep=run.dir / "work" / doc["law"], autofix=a.autofix)
        if base["claims_failed"] or base["suite_caught"] or base["ill_formed"]:
            print(f"{doc['law']}: the original does not pass its own claims: {base}", file=sys.stderr)
            bad = True
        laws.append((doc["law"], base, results))
        rows += [{"law": doc["law"], **r} for r in results]
    outputs = [(write_text(run.dir / "mutants.jsonl",
                           "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)), "mutants"),
               (write_text(run.dir / "report.md", report(laws)), "report")]
    run.finish([Path(p) for p in a.sym], outputs, {"limit": a.limit, "autofix": a.autofix},
               {"unit": "row", "total": len(rows), "ok": len(rows)})
    for law, _, results in laws:
        print(f"{law}: claims {rate(results, 'claims_failed')}, suite {rate(results, 'suite_caught')}")
    print(run.dir)
    return 1 if bad else 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
