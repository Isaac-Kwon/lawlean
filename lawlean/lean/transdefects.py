# SPDX-License-Identifier: Apache-2.0
"""Translation-defect layer over a sym run (XK17, XK10): findings about the *translation* of a provision into
the symbolic IR, kept apart from statute findings.

The N-codes of `defects.py` report on the statute as translated; this layer reports where the translation itself is
suspect (the IR does not say what the generator meant). Its own code namespace (TD*, TV*) and its own output keep the
two from being mixed: a TD/TV finding is never a statement about the statute (PROTOCOL: findings are review candidates).

Classes
  TD1 repeated variable in one atom        `«공공복리적합» w e e`: arity padding or a wrong relation
  TD2 quantifier shadows a norm variable   `∃ x. …` inside a norm whose variable is `x`: cuts the cond–act link
  TD3 unused binder                        `∃ y. P(x)`: the bound variable occurs nowhere in its scope
  TD4 trivial act                          `act` is ⊤ or ⊥
  TD5 cond ⊆ exempt                        the exemption holds whenever the condition does (extends N7: also an
                                           exemption textually equal to the condition)
  TD6 polarity (REPORT ONLY, never gates)  negated `act` under an obligation or prohibition
Vacuity (XK10, kernel-checked by `checklean.vacuity_certs`; a skeleton verdict is sound, see propfm)
  TV1 condition unsatisfiable              the norm can never apply
  TV2 never violable                       prohibition: applies ∧ act unsatisfiable; obligation: applies → act ∨ alt valid
  TV3 exemption covers the norm            applies is refuted by the exemption (N7's reading, with a certificate)

With labels (`--labels`, lawlean.lean.symgate.norm_readings) TD6 takes its polarity from the reading of the clause a
norm translates: a negated act is a defect only when the reading is `prohibition`; under any other reading it is not
flagged. A norm without a reading (no label, no join, or a draft row without `--drafts`) is judged as without labels.

TODO(owner): TD6 must not gate until the owner decides how SPEC reads "할 수 없다": a prohibition (`prohibition` with
the positive act) or a statement that a power is absent (`¬ power`, no violation). Until then a negated act under a
prohibition is ambiguous by SPEC, so the class is only counted and listed; `POLARITY_GATES` stays False and `--gate` rejects
TD6. Do not decide the reading in code or in prompts.

Precision of each class is judged on a sample of real data (`sample`), not here. Nothing gates by default (`DEFAULT_GATE`
is empty); a class is added to the gate with `--gate` only after its sample was read.

Per-norm status table (`status.jsonl`): class counts, vacuity flags, the counts of mechanical repairs the autofix emitter
made for this norm (lawlean.lean.symir `fixes`, run on the norm alone), `gate`, and the repair route of each class
(`rule` = a mechanical rewrite could fix it, `rerun` = needs another model run). Routes are classification only; this
module reruns nothing and edits no sym file (fix generator and prompt, then rerun; never hand-edit outputs).

  python -m lawlean.lean.transdefects check  --run <sym run | answers.jsonl | doc.sym.json> [--dest DIR] [--gate TD1,TV2]
         [--labels <annot_import run | records.jsonl> [--drafts]]   (--labels needs a sym run or answers.jsonl)
  python -m lawlean.lean.transdefects sample --dest <check run dir> [--n 50] [--seed 0]

Plain text output (no terminal UI; it prints one progress line per 200 norms). Every run directory has a manifest.

[한국어] 번역 결함 층: 조문이 기호 IR 로 옮겨진 방식의 의심 지점. 법령 자체의 결함(defects.py N-코드)과 섞지 않는다.
극성(TD6)은 보고만 하고 게이트하지 않는다 ("할 수 없다" 읽기가 미정, TODO(owner)). 정밀도는 실제 데이터 표본에서 따로 본다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from lawlean.lean import propfm
from lawlean.lean.symir import CORE_ROLES, SymError, full_id, to_lean

DUTY = ("obligation", "prohibition")
FIELDS = ("subject", "cond", "act", "exempt", "alt")
POLARITY_GATES = False          # TODO(owner): see the module docstring; must stay False until SPEC decides
REPORT_ONLY = frozenset({"TD6"})
DEFAULT_GATE: frozenset = frozenset()

CLASSES = {
    "TD1": "repeated variable in one atom",
    "TD2": "quantifier shadows a norm variable",
    "TD3": "unused binder",
    "TD4": "trivial act (⊤ or ⊥)",
    "TD5": "cond equal to or contained in exempt",
    "TD6": "negated act under an obligation or prohibition (report only)",
    "TV1": "condition unsatisfiable (norm never applies)",
    "TV2": "norm can never be violated",
    "TV3": "exemption covers every case in which the norm applies",
}
# what could repair it: "rule" = a mechanical rewrite, "rerun" = another model run after a generator/prompt fix.
# Classification only; TD2/TD3 rewrites exist in principle (rename, drop the binder) but nothing here applies them.
ROUTE = {"TD1": "rerun", "TD2": "rule", "TD3": "rule", "TD4": "rerun", "TD5": "rerun", "TD6": "rerun",
         "TV1": "rerun", "TV2": "rerun", "TV3": "rerun"}


# ---------------------------------------------------------------- tree helpers (nodes of lawlean.lean.symir.Parser)

def _children(node):
    for x in node[1:]:
        if isinstance(x, tuple):
            yield x
        elif isinstance(x, list):
            for y in x:
                if isinstance(y, tuple):
                    yield y


def _is_var(a) -> bool:
    return isinstance(a, str) and not a.startswith("{")


def _free(node) -> set:
    """Variable names occurring anywhere in `node` (used only to ask whether a binder's name is used in its scope)."""
    k = node[0]
    if k == "atom":
        return {a for a in node[2] if _is_var(a)}
    if k == "ref":
        return {a for a in node[3] if _is_var(a)}
    if k == "eq":
        return {node[2], node[3]}
    out: set = set()
    for c in _children(node):
        out |= _free(c)
    return out


def _unparse_atom(a: tuple) -> str:
    return f"{a[1]}({', '.join(a[2])})"


def _strip_quant(node):
    while node is not None and node[0] in ("∀", "∃"):
        node = node[2]
    return node


def _parse(text):
    try:
        return propfm.parse(text)
    except SymError:
        return None


# ---------------------------------------------------------------- the detectors (pure functions of one norm)

def repeated_variables(field: str, tree) -> list[dict]:
    out = []

    def walk(n):
        if n[0] == "atom":
            args = [a for a in n[2] if _is_var(a)]
            dup = sorted({a for a in args if args.count(a) > 1})
            if dup and n[1] not in CORE_ROLES:
                out.append({"class": "TD1", "field": field, "detail": f"{_unparse_atom(n)} repeats {', '.join(dup)}"})
        for c in _children(n):
            walk(c)
    walk(tree)
    return out


def shadowing(field: str, tree, norm_vars: list[str]) -> list[dict]:
    out = []

    def walk(n):
        if n[0] in ("∀", "∃"):
            hit = [v for v in n[1] if v in norm_vars]
            if hit:
                out.append({"class": "TD2", "field": field, "detail": f"{n[0]} {' '.join(n[1])} rebinds {', '.join(hit)}"})
        for c in _children(n):
            walk(c)
    walk(tree)
    return out


def unused_binders(field: str, tree) -> list[dict]:
    out = []

    def walk(n):
        if n[0] in ("∀", "∃"):
            used = _free(n[2])
            dead = [v for v in n[1] if v not in used]
            if dead:
                out.append({"class": "TD3", "field": field, "detail": f"{n[0]} {' '.join(n[1])}: {', '.join(dead)} unused"})
        for c in _children(n):
            walk(c)
    walk(tree)
    return out


def trivial_act(tree) -> list[dict]:
    core = _strip_quant(tree)
    if core is not None and core[0] in ("⊤", "⊥"):
        return [{"class": "TD4", "field": "act", "detail": f"act is {core[0]}"}]
    return []


def cond_in_exempt(f: dict, vs: list[str]) -> list[dict]:
    """TD5: exempt equal to cond, or cond → exempt valid on the propositional skeleton (cond itself satisfiable: an
    unsatisfiable cond is TV1)."""
    if not f.get("exempt") or f.get("cond") is None:
        return []
    ren = {v: f"v{i}" for i, v in enumerate(vs)}
    if propfm.canon(f["cond"], ren) == propfm.canon(f["exempt"], ren):
        return [{"class": "TD5", "field": "exempt", "detail": "exempt equals cond"}]
    A = propfm.Atoms()
    c, e = propfm.skel(f["cond"], A), propfm.skel(f["exempt"], A)
    cc, ee = propfm.compact(c, e)
    if propfm.sat(cc) and propfm.valid(("imp", cc, ee)):
        return [{"class": "TD5", "field": "exempt", "detail": "cond implies exempt"}]
    return []


def negated_act(kind: str, tree, reading: str | None = None) -> list[dict]:
    """TD6, report only. Negated: the act (below its quantifiers) is `¬ …`, or a conjunction whose first non-role
    conjunct is `¬ …`. How "할 수 없다" reads is undecided (TODO(owner)), so without a reading none is attached beyond
    the kind. `reading` (of the labelled clause) narrows the flag: a negated act is a defect only under `prohibition`."""
    if kind not in DUTY or tree is None or (reading and reading != "prohibition"):
        return []
    core = _strip_quant(tree)
    neg = core is not None and core[0] == "¬"
    if core is not None and core[0] == "∧":
        first = next((x for x in core[1] if x[0] != "fix" and not (x[0] == "atom" and x[1] in CORE_ROLES)), None)
        neg = first is not None and first[0] == "¬"
    if not neg:
        return []
    detail = f"negated act under {kind}" + (f" (reading {reading})" if reading else "")
    return [{"class": "TD6", "field": "act", "detail": detail}]


def vacuity(kind: str, f: dict) -> list[dict]:
    """XK10: verdicts of the propositional skeleton (sound when unsatisfiable or valid; undecided above Fm width)."""
    if f.get("subject") is None or f.get("cond") is None or f.get("act") is None:
        return []
    A = propfm.Atoms()
    subj, cond, act = (propfm.skel(f[k], A) for k in ("subject", "cond", "act"))
    ex = propfm.skel(f["exempt"], A) if f.get("exempt") else propfm.FF
    alt = propfm.skel(f["alt"], A) if f.get("alt") else propfm.FF
    base = ("and", ("and", subj, cond), ("neg", ex))             # NormB.applies
    plain = ("and", subj, cond)
    out = []
    (b,) = propfm.compact(base)
    (p,) = propfm.compact(plain)
    if not propfm.sat(p):
        out.append({"class": "TV1", "field": "cond", "detail": "subject ∧ cond unsatisfiable"})
        return out                                                # nothing else is informative once it never applies
    if not propfm.sat(b):
        out.append({"class": "TV3", "field": "exempt", "detail": "applies refuted by exempt"})
        return out
    if kind == "prohibition":
        (g,) = propfm.compact(("and", base, act))
        if not propfm.sat(g):
            out.append({"class": "TV2", "field": "act", "detail": "applies ∧ act unsatisfiable"})
    elif kind == "obligation":
        (g,) = propfm.compact(("imp", base, ("or", act, alt)))
        if propfm.valid(g):
            out.append({"class": "TV2", "field": "act", "detail": "applies → act ∨ alt valid"})
    return out


def norm_findings(norm: dict, reading: str | None = None) -> list[dict]:
    f = {k: _parse(norm.get(k)) for k in FIELDS}
    vs = norm.get("vars") or []
    out: list[dict] = []
    for k in FIELDS:
        if f[k] is not None:
            out += repeated_variables(k, f[k]) + shadowing(k, f[k], vs) + unused_binders(k, f[k])
    if f["act"] is not None:
        out += trivial_act(f["act"])
        out += negated_act(norm.get("kind", ""), f["act"], reading)
    out += cond_in_exempt(f, vs)
    out += vacuity(norm.get("kind", ""), f)
    return out


# ---------------------------------------------------------------- autofix counts (per norm)

def autofix_counts(doc: dict, norm: dict) -> dict:
    """Mechanical repairs the autofix emitter makes for this norm: the emitter run on a document holding only this
    norm (quantity reading off, so no corpus data is needed). {} when nothing was repaired; {"emit_error": 1} when
    the emitter rejects it even with autofix. Repairs that need another norm (duplicate id) are not seen here."""
    one = {"law": doc.get("law", "L000000"), "vocab": doc.get("vocab") or [], "norms": [norm], "sanctions": [],
           "deemings": []}
    try:
        _, st = to_lean(one, allow_dangling=True, autofix=True, quantities=False)
    except (SymError, KeyError, TypeError, ValueError, IndexError):
        return {"emit_error": 1}
    return {k: v for k, v in st["autofix"].items() if v}


# ---------------------------------------------------------------- run over documents

def status_rows(docs: dict[str, dict], gate: frozenset = DEFAULT_GATE, say=lambda m: None,
                readings: dict[str, str] | None = None) -> tuple[list, list]:
    """(per-norm status rows, findings). One finding per detected defect, one row per norm. `readings`: full norm id ->
    reading of its labelled clause (TD6 only)."""
    bad = gate & REPORT_ONLY
    if bad:
        raise ValueError(f"{', '.join(sorted(bad))} is report-only and cannot gate (TODO(owner): reading of 할 수 없다)")
    unknown = gate - set(CLASSES)
    if unknown:
        raise ValueError(f"unknown class {', '.join(sorted(unknown))}")
    rows, findings, n = [], [], 0
    for group, doc in sorted(docs.items()):
        for norm in doc.get("norms") or []:
            n += 1
            if n % 200 == 0:
                say(f"  {n} norms")
            nid = full_id(norm, group)
            fs = norm_findings(norm, (readings or {}).get(nid))
            counts = Counter(x["class"] for x in fs)
            gated = sorted(c for c in counts if c in gate)
            rows.append({"norm": nid, "group": group, "src": norm.get("src"), "kind": norm.get("kind"),
                         "classes": dict(sorted(counts.items())), "autofix": autofix_counts(doc, norm),
                         "vacuity": sorted(c for c in counts if c.startswith("TV")),
                         "gate": "fail" if gated else "pass", "gated_by": gated,
                         "repair": {c: ROUTE[c] for c in sorted(counts)},
                         "rule_repairable": sorted(c for c in counts if ROUTE[c] == "rule"),
                         "rerun": sorted(c for c in counts if ROUTE[c] == "rerun")})
            for x in fs:
                findings.append({**x, "norm": nid, "group": group, "src": norm.get("src"), "kind": norm.get("kind"),
                                 "reports_only": x["class"] in REPORT_ONLY})
    return rows, findings


def rerun_lists(rows: list) -> dict:
    """Slot for the two lists; classification only. `rule_repairable`: norms whose every defect has a rule route;
    `rerun`: norms with at least one defect that needs a model run."""
    return {"rule_repairable": sorted(r["norm"] for r in rows if r["classes"] and not r["rerun"]),
            "rerun": sorted(r["norm"] for r in rows if r["rerun"]),
            "note": "classification only; nothing is rerun or rewritten here"}


def summary_md(rows: list, findings: list, gate: frozenset) -> str:
    by = Counter(f["class"] for f in findings)
    nrm = Counter(c for r in rows for c in r["classes"])
    fix = Counter()
    for r in rows:
        fix.update(r["autofix"])
    lines = ["# Translation defects (XK17/XK10)", "",
             f"{len(rows)} norms; gate: {', '.join(sorted(gate)) or 'none (report only)'}. "
             "These are review candidates about the translation, not findings about the statute; precision is not claimed.",
             "", "| class | meaning | findings | norms | route |", "|---|---|---|---|---|"]
    for c, text in CLASSES.items():
        lines.append(f"| {c}{' (report only)' if c in REPORT_ONLY else ''} | {text} | {by[c]} | {nrm[c]} | {ROUTE[c]} |")
    lines += ["", "Autofix repairs counted per norm: " + (", ".join(f"{k} {v}" for k, v in sorted(fix.items())) or "none"), ""]
    return "\n".join(lines)


def _jsonl(path: Path, rows) -> Path:
    path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    return path


def cmd_check(a) -> int:
    from lawlean.llmops import runs
    from lawlean.lean.defects import load_sym
    gate = frozenset(x for x in a.gate.split(",") if x)
    docs = load_sym(Path(a.run), say=print)
    labels = None
    if a.labels:
        from lawlean.lean import symgate      # reads the corpus and the label store: only when asked for
        labels = symgate.norm_readings(Path(a.run), Path(a.labels), drafts=a.drafts,
                                       table_path=Path(a.table) if a.table else None, say=print)
        print(f"readings for {len(labels)} norms")
    rows, findings = status_rows(docs, gate, say=print, readings=labels)
    rd = Path(a.dest) if a.dest else runs.new_run_dir(runs.workspace() / "out" / "runs", "transdefects")
    rd.mkdir(parents=True, exist_ok=True)
    outs = [_jsonl(rd / "status.jsonl", rows), _jsonl(rd / "findings.jsonl", findings)]
    (rd / "rerun_lists.json").write_text(json.dumps(rerun_lists(rows), ensure_ascii=False, indent=1), encoding="utf-8")
    (rd / "summary.md").write_text(summary_md(rows, findings, gate), encoding="utf-8")
    outs += [rd / "rerun_lists.json", rd / "summary.md"]
    params = {"run": str(a.run), "gate": sorted(gate), "polarity_gates": POLARITY_GATES, "classes": sorted(CLASSES)}
    inputs = [{"path": str(a.run)}]
    if a.labels:      # only with labels: the manifest of a plain run stays as it was
        params.update(labels=str(a.labels), drafts=a.drafts, table=str(a.table or ""), norms_with_reading=len(labels))
        inputs += symgate.label_inputs(Path(a.labels), Path(a.table) if a.table else None)
    runs.write_manifest(rd, "transdefects", params=params, inputs=inputs, outputs=outs)
    print((rd / "summary.md").read_text(encoding="utf-8"))
    print(f"written: {rd}")
    return 1 if any(r["gate"] == "fail" for r in rows) else 0


def pick(findings: list, n: int, seed: int) -> dict[str, list]:
    """n findings per class, chosen by a hash of (seed, class, norm, detail): the same input gives the same sample."""
    by: dict[str, list] = {}
    for f in findings:
        by.setdefault(f["class"], []).append(f)
    key = lambda f: hashlib.sha256(f"{seed}|{f['class']}|{f['norm']}|{f['detail']}".encode()).hexdigest()  # noqa: E731
    return {c: sorted(fs, key=key)[:n] for c, fs in sorted(by.items())}


def cmd_sample(a) -> int:
    from lawlean.llmops import runs
    dest = Path(a.dest)
    findings = [json.loads(ln) for ln in (dest / "findings.jsonl").open(encoding="utf-8")]
    sample = pick(findings, a.n, a.seed)
    out = dest / "sample"
    out.mkdir(exist_ok=True)
    files = []
    for c, fs in sample.items():
        files.append(_jsonl(out / f"{c}.jsonl", [{**f, "verdict": None, "note": ""} for f in fs]))   # verdict: filled by a reader
    runs.write_manifest(dest, "transdefects", params={"sample_n": a.n, "seed": a.seed}, inputs=[{"path": str(dest / "findings.jsonl")}],
                        outputs=files)
    for c, fs in sample.items():
        print(f"{c}: {len(fs)} of {sum(f['class'] == c for f in findings)}")
    return 0


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--run", required=True)
    c.add_argument("--dest")
    c.add_argument("--gate", default="", help="comma list of classes that fail the gate (none by default; never TD6)")
    c.add_argument("--labels", help="annotation store (annot_import run or records.jsonl): TD6 takes polarity from the "
                                    "reading of the labelled clause")
    c.add_argument("--drafts", action="store_true", help="with --labels: use readings of draft rows of the reading table")
    c.add_argument("--table", help="with --labels: reading table (default vocab/readings.tsv)")
    c.set_defaults(fn=cmd_check)
    s = sub.add_parser("sample")
    s.add_argument("--dest", required=True)
    s.add_argument("--n", type=int, default=50)
    s.add_argument("--seed", type=int, default=0)
    s.set_defaults(fn=cmd_sample)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except ValueError as e:
        print(f"error: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
