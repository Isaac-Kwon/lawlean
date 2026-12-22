# SPDX-License-Identifier: Apache-2.0
"""lawlean-cli terms: the term-relations layer as six commands, each a run with a manifest.

  python -m lawlean.terms.cli build  --graph <graph run> [--data vocab/terms]     data files -> terms run: normalised copies, closure.jsonl, check.json
  python -m lawlean.terms.cli check  --run <terms run> [--graph <graph run>]       consistency checks C0-C8, exit code 1 on a conflict
  python -m lawlean.terms.cli apply  --run <terms run> --holders <holders run>     candidates with rel_* columns, worklist.tsv, effect_counts.json
  python -m lawlean.terms.cli lean   --run <terms run> [--install] [--build]       generated Lean modules (Lawlean.Terms), optionally installed and built
  python -m lawlean.terms.cli treaty-lean --run <treaty_ext run> [--install] [--build]   generated Lean modules (Lawlean.Treaty): treaty units, holdsByTreaty
  python -m lawlean.terms.cli status [--run <terms run>]                           counts by type and status, open relations, worklist head

A run is an id under out/runs or a directory (the files of a tool run are read from its tool/ directory). Every command prints
one status line per phase on stderr; `--plain` leaves the status lines out and prints only the result. With `--out` the files go
there (the platform tool wrapper) and `terms_manifest.json` lists inputs and outputs with sha256; otherwise a run directory
with manifest.json (lawlean.run/v1) is made under out/runs. Relations are review candidates, not errors.

[한국어] 용어 관계 층의 명령 다섯 개: build(데이터 -> 폐포와 점검), check(일관성 점검), apply(조사 후보에 관계 열 추가), lean(Lean 모듈 생성), status(현황).
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from lawlean.platform import atomicio
from lawlean.platform import pins as pins_mod
from lawlean.platform import runfiles
from lawlean.quality import runio

from . import apply as apply_mod
from . import check as check_mod
from . import leangen, load, review, treatylean
from .closure import Closure
from .model import KNOWN, OPEN

ROOT = Path(__file__).resolve().parents[2]
RUN_FILES = ("terms.tsv", "relations.jsonl", "anchors.tsv", "families.tsv", "treaty_units.tsv", "policy.json")


class Say:
    """One status line per phase on stderr (`--plain` silences it)."""

    def __init__(self, tag: str, plain: bool) -> None:
        self.tag, self.plain, self.t0 = tag, plain, time.monotonic()

    def __call__(self, msg: str) -> None:
        if not self.plain:
            print(f"[{int(time.monotonic() - self.t0):4d}s] terms {self.tag}: {msg}", file=sys.stderr, flush=True)


def write_json(path: Path, doc) -> None:
    atomicio.write_text(path, json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n")


def find_file(run: Path, name: str) -> Path:
    for p in (run / name, run / "tool" / name):
        if p.exists():
            return p
    raise FileNotFoundError(f"{name} not found in run {run}")


def read_manifest_params(run: Path) -> dict:
    for p in (run / "manifest.json", run / "tool" / "terms_manifest.json", run / "terms_manifest.json"):
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8")).get("params") or {}
    return {}


def run_dir(arg: str, ws: Path) -> Path:
    return runfiles.resolve_run(arg, ws)


def data_from_run(run: Path) -> load.Data:
    """The data of a terms run: its normalised copies (the policy is applied once already; applying it again changes nothing)."""
    d = run if (run / "terms.tsv").exists() else run / "tool"
    return load.load_data(d)


# ---------------------------------------------------------------- build
def cmd_build(a, say) -> int:
    ws = runio.workspace()
    graph = runfiles.resolve_run(a.graph, ws)
    data_dir = Path(a.data) if a.data else load.DEFAULT_DIR
    inputs = load.input_files(data_dir) + [graph / "laws.jsonl", graph / "units.jsonl"]
    params = {"graph_run": runfiles.run_id_of(graph), "data": _rel(data_dir)}
    with life("terms_build", params, inputs, a.out) as lf:
        say("reading the data files")
        data = load.load_data(data_dir)
        laws = load.read_laws(graph)
        say(f"reading the units of {len(load.cited_uids(data))} cited uids from the graph")
        units = load.read_units(graph, load.cited_uids(data))
        load.stamp_sources(data, laws, pins_mod.pinned_at())
        say("closure")
        cl = Closure(data)
        say("consistency checks C0-C8")
        rep = check_mod.run_checks(data, units, laws, cl)
        pairs = cl.pairs()
        _write_terms_files(lf, data, pairs, rep)
        lf.counts = {"terms": len(data.terms), "relations": len(data.rels), "closure_pairs": len(pairs),
                     "conflicts": len(rep.conflicts), "findings": len(rep.findings) - len(rep.conflicts)}
        lf.notes = {"policy_changes": data.policy_notes}
    _print_result(lf, a, rep)
    return 1 if rep.conflicts else 0


def _rel(p: Path) -> str:
    p = p.resolve()
    return p.relative_to(ROOT).as_posix() if ROOT in p.parents or p == ROOT else p.name


def _write_terms_files(lf, data: load.Data, pairs: list[dict], rep) -> None:
    cols = list(load.TERM_FIELDS)
    with atomicio.open_text(lf.out("terms.tsv")) as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for t in data.terms.values():
            w.writerow(["|".join(t.surface) if c == "surface" else getattr(t, c) for c in cols])
    atomicio.write_jsonl(lf.out("relations.jsonl"), [r.to_json() for r in data.rels])
    atomicio.write_jsonl(lf.out("closure.jsonl"), pairs)
    with atomicio.open_text(lf.out("anchors.tsv")) as fh:
        fh.write("unit_uid\tsurface\tterm_ids\tnote\n")
        for x in data.anchors:
            fh.write(f"{x.unit_uid}\t{x.surface}\t{'|'.join(x.term_ids)}\t{x.note}\n")
    with atomicio.open_text(lf.out("families.tsv")) as fh:
        fh.write("law_uid\troot_uid\tnote\n")
        for k, v in data.families.items():
            fh.write(f"{k}\t{v}\t\n")
    with atomicio.open_text(lf.out("treaty_units.tsv")) as fh:
        fh.write("unit_uid\ttreaty\tserial\tarticle\tdomestic_effect\tnote\n")
        for u in data.treaty_units.values():
            fh.write("\t".join(u.get(c, "") for c in ("unit_uid", "treaty", "serial", "article", "domestic_effect", "note")) + "\n")
    write_json(lf.out("policy.json"), data.policy)
    write_json(lf.out("check.json", "check"), rep.to_json())


def life(stage: str, params: dict, inputs: list[Path], out):
    from .runlife import lifecycle
    return lifecycle(stage, params, inputs, Path(out) if out else None)


def _print_result(lf, a, rep=None) -> None:
    print(lf.dir)
    print(json.dumps(lf.counts, ensure_ascii=False, sort_keys=True))
    if rep is not None:
        for f in rep.conflicts[:20]:
            print(f"conflict {f.check}: {f.message}")


# ---------------------------------------------------------------- check
def cmd_check(a, say) -> int:
    ws = runio.workspace()
    run = run_dir(a.run, ws)
    data = data_from_run(run)
    gid = a.graph or read_manifest_params(run).get("graph_run")
    units = laws = None
    inputs = [find_file(run, f) for f in RUN_FILES if _has(run, f)]
    if gid:
        try:
            graph = runfiles.resolve_run(gid, ws)
            inputs += [graph / "laws.jsonl", graph / "units.jsonl"]
        except FileNotFoundError:
            say(f"graph run {gid} not found: C6 is checked without the units")
            graph = None
    else:
        graph = None
    with life("terms_check", {"terms_run": runfiles.run_id_of(run), "graph_run": gid if graph else None}, inputs, a.out) as lf:
        if graph:
            say("reading the cited units")
            laws = load.read_laws(graph)
            units = load.read_units(graph, load.cited_uids(data))
        say("consistency checks C0-C8")
        rep = check_mod.run_checks(data, units, laws)
        write_json(lf.out("check.json", "check"), rep.to_json())
        lf.counts = {"relations": len(data.rels), "conflicts": len(rep.conflicts), "findings": len(rep.findings) - len(rep.conflicts)}
    _print_result(lf, a, rep)
    return 1 if rep.conflicts else 0


def _has(run: Path, name: str) -> bool:
    return (run / name).exists() or (run / "tool" / name).exists()


# ---------------------------------------------------------------- apply
def read_tsv(p: Path) -> tuple[list[str], list[dict]]:
    with p.open(encoding="utf-8", newline="") as fh:
        r = csv.DictReader(fh, delimiter="\t")
        rows = list(r)
        return list(r.fieldnames or []), rows


def write_tsv(p: Path, cols: list[str], rows: list[dict]) -> None:
    def cell(v):
        return "" if v is None else str(v).replace("\t", " ").replace("\r", " ").replace("\n", " ")
    with atomicio.open_text(p) as fh:
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(cell(r.get(c)) for c in cols) + "\n")


README = """# Terms applied to the holders survey

Term run: {terms_run}. Holders run: {holders_run}. Policy: {policy}.

Every candidate of the survey is kept; the columns `terms_a`, `terms_b`, `rel_outcome`, `rel_status`, `rel_effect`, `rel_ids`,
`rel_why`, `rel_queue` and `sibling_outlier` are added. `owner_review.md` and `owner_review.tsv` list every item that needs a human judgement (stable item ids; defaults apply until answered). `candidates.tsv` and `low_priority.tsv` have the same columns.

What the outcome says:

- `explained_by_relation`: the term relation the mismatch turns on is recorded and known, as written (status statutory or
  doctrinal). It does not say that the narrower holder is intended, and it does not validate the holder extraction: a row judged
  to be noise gets the tag too.
- `explained_inferred_provisional`: the same, but a relation used is `inferred` (a reading of the text, not law). The row stays in
  the review queue (`rel_queue` = yes) until each inferred relation behind it is confirmed once.
- `open_relation`: a relation the row turns on is `disputed` or `unknown`. The row says what it waits for (`rel_ids`).
- `no_relation`: a term pair of the row has no known relation. The missing pairs are in `worklist.tsv`, most requested first.

`sibling_outlier` = candidate: a statutory narrower or wider holder inside one article; the article may use the wider term in its
sibling paragraphs, so the row stays a finding for review. Default view order: open_relation, no_relation,
explained_inferred_provisional, explained_by_relation. Counts are in `effect_counts.json`.
"""


def cmd_apply(a, say) -> int:
    ws = runio.workspace()
    trun = run_dir(a.run, ws)
    hrun = run_dir(a.holders, ws)
    chk = find_file(trun, "check.json")
    if json.loads(chk.read_text(encoding="utf-8")).get("conflicts") and not a.allow_conflicts:
        print("the terms run has consistency conflicts (check.json); fix the data or pass --allow-conflicts", file=sys.stderr)
        return 2
    cand, low = find_file(hrun, "candidates.tsv"), find_file(hrun, "low_priority.tsv")
    inputs = [find_file(trun, f) for f in RUN_FILES if _has(trun, f)] + [chk, cand, low]
    params = {"terms_run": runfiles.run_id_of(trun), "holders_run": runfiles.run_id_of(hrun)}
    with life("terms_apply", params, inputs, a.out) as lf:
        say("closure and resolver")
        data = data_from_run(trun)
        judge = apply_mod.Judge(data, Closure(data))
        say("candidates")
        cols, rows = read_tsv(cand)
        out_rows, work = apply_mod.apply_rows(judge, rows)
        say("low-priority rows")
        lcols, lrows = read_tsv(low)
        low_rows, work2 = apply_mod.apply_rows(judge, lrows)
        allcols = cols + apply_mod.COLUMNS
        write_tsv(lf.out("candidates.tsv", "survey"), allcols, out_rows)
        write_tsv(lf.out("low_priority.tsv", "survey"), lcols + apply_mod.COLUMNS, low_rows)
        merged: dict = {}
        for w in work + work2:
            k = (w["kind"], w["term_a"], w["term_b"])
            e = merged.setdefault(k, {**w, "candidates": 0, "examples": ""})
            e["candidates"] += w["candidates"]
            e["examples"] = " ".join((e["examples"] + " " + w["examples"]).split()[:3])
        wl = sorted(merged.values(), key=lambda w: (-w["candidates"], w["term_a"], w["term_b"]))
        write_tsv(lf.out("worklist.tsv"), ["kind", "term_a", "term_b", "candidates", "examples"], wl)
        items = review.collect(data, out_rows, low_rows, wl)
        write_tsv(lf.out("owner_review.tsv", "survey"), review.COLUMNS, items)
        atomicio.write_text(lf.out("owner_review.md", "doc"), review.markdown(items))
        summ = apply_mod.summarize(out_rows, low_rows)
        summ.update(policy={k: data.policy.get(k) for k in ("inferred_outcome", "inferred_review_queue", "treaty_status", "status_overrides", "sibling_outlier")},
                    candidates_total=len(out_rows), low_priority_total=len(low_rows), worklist_pairs=len(wl),
                    dropped=0, outcomes=list(apply_mod.OUTCOMES))
        write_json(lf.out("effect_counts.json"), summ)
        atomicio.write_text(lf.out("README.md", "doc"), README.format(terms_run=params["terms_run"], holders_run=params["holders_run"],
                                                                   policy=json.dumps(summ["policy"], ensure_ascii=False, sort_keys=True)))
        lf.counts = {"candidates": len(out_rows), "low_priority": len(low_rows), "worklist_pairs": len(wl), "review_queue": summ["review_queue"], "owner_review_items": len(items)}
        lf.notes = {"outcomes": summ["candidates"]}
    _print_result(lf, a)
    return 0


# ---------------------------------------------------------------- lean
def cmd_lean(a, say) -> int:
    ws = runio.workspace()
    trun = run_dir(a.run, ws)
    inputs = [find_file(trun, f) for f in ("terms.tsv", "relations.jsonl", "treaty_units.tsv", "policy.json") if _has(trun, f)]
    with life("terms_lean", {"terms_run": runfiles.run_id_of(trun), "install": bool(a.install), "build": bool(a.build)}, inputs, a.out) as lf:
        say("generating the Lean modules")
        data = data_from_run(trun)
        gen = leangen.Gen(data, Closure(data))
        files = gen.generate()
        written = leangen.write(files, lf.dir / "lean" / "Lawlean" / "Terms")
        for p in written:
            if lf.sr:
                lf.sr.artifacts.append((p.relative_to(lf.dir).as_posix(), "lean"))
        lf.counts = {"modules": len(files), "terms": len(data.terms), "derived_theorems": gen.n_derived}
        dest = Path(a.lean_dir) if a.lean_dir else ROOT / "lean"
        if a.install:
            say(f"installing into {_rel(dest)}")
            leangen.write(files, dest / "Lawlean" / "Terms")
        result = {"installed": bool(a.install), "lean_dir": _rel(dest)}
        if a.build:
            say("lake build Lawlean.Terms")
            r = subprocess.run(["lake", "build", "Lawlean.Terms"], cwd=dest, capture_output=True, text=True, encoding="utf-8")
            result.update(returncode=r.returncode, tail=(r.stdout + r.stderr).strip().splitlines()[-15:])
        write_json(lf.out("lean_result.json"), result)
    _print_result(lf, a)
    return result.get("returncode", 0)


# ---------------------------------------------------------------- treaty-lean
def cmd_treaty_lean(a, say) -> int:
    ws = runio.workspace()
    trun = run_dir(a.run, ws)
    inputs = [trun / n for n in treatylean.INPUTS if (trun / n).exists()]
    with life("terms_treaty_lean", {"treaty_ext_run": runfiles.run_id_of(trun) or trun.name, "install": bool(a.install), "build": bool(a.build)}, inputs, a.out) as lf:
        say("reading extension.jsonl, treaties.tsv, rights.tsv")
        data = treatylean.load(trun)
        say("generating the Lean modules")
        files = treatylean.generate(data)
        written = treatylean.write(files, lf.dir / "lean" / "Lawlean" / "Treaty")
        for p in written:
            if lf.sr:
                lf.sr.artifacts.append((p.relative_to(lf.dir).as_posix(), "lean"))
        lf.counts = treatylean.counts(data, files)
        lf.notes = data.notes
        dest = Path(a.lean_dir) if a.lean_dir else ROOT / "lean"
        if a.install:
            say(f"installing into {_rel(dest)}")
            treatylean.write(files, dest / "Lawlean" / "Treaty")
        result = {"installed": bool(a.install), "lean_dir": _rel(dest)}
        if a.build:
            say("lake build Lawlean.Treaty")
            r = subprocess.run(["lake", "build", "Lawlean.Treaty"], cwd=dest, capture_output=True, text=True, encoding="utf-8")
            result.update(returncode=r.returncode, tail=(r.stdout + r.stderr).strip().splitlines()[-15:])
        write_json(lf.out("lean_result.json"), result)
    _print_result(lf, a)
    return result.get("returncode", 0)


# ---------------------------------------------------------------- status
def cmd_status(a, say) -> int:
    ws = runio.workspace()
    if a.run:
        run = run_dir(a.run, ws)
        data = data_from_run(run)
        label = runfiles.run_id_of(run) or run.name
    else:
        data, label = load.load_data(Path(a.data) if a.data else None), "vocab/terms"
    cl = Closure(data)
    by_type = Counter(f"{r.type}/{r.status}" for r in data.rels)
    openr = [r for r in data.rels if r.status in OPEN]
    doc = {"source": label, "terms": len(data.terms), "relations": len(data.rels), "by_type_status": dict(sorted(by_type.items())),
           "closure_pairs": len(cl.pairs()), "open": [{"id": r.id, "status": r.status, "type": r.type, "a": r.a, "b": r.b} for r in openr],
           "policy": {k: data.policy.get(k) for k in ("inferred_outcome", "treaty_status", "sibling_outlier")}}
    if a.run:
        try:
            wl = find_file(run, "worklist.tsv")
            doc["worklist_head"] = read_tsv(wl)[1][:5]
        except FileNotFoundError:
            doc["worklist_head"] = None
        try:
            doc["check"] = {k: v for k, v in json.loads(find_file(run, "check.json").read_text(encoding="utf-8")).items() if k in ("ok", "conflicts", "findings")}
        except FileNotFoundError:
            pass
    if a.json:
        print(json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True))
    else:
        print(f"terms {doc['terms']}, relations {doc['relations']}, closure pairs {doc['closure_pairs']} ({label})")
        for k, v in doc["by_type_status"].items():
            print(f"  {k:36s} {v}")
        print(f"open relations ({len(openr)}): " + ", ".join(f"{r['id']}({r['status']})" for r in doc["open"]))
        if doc.get("check"):
            print("check:", doc["check"])
        if doc.get("worklist_head"):
            print("worklist head:", "; ".join(f"{w['term_a']} ? {w['term_b']} x{w['candidates']}" for w in doc["worklist_head"]))
    return 0


# ---------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="terms", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, out=True):
        if out:
            p.add_argument("--out", type=Path, help="write the outputs here instead of a new run (the platform tool wrapper does this)")
        p.add_argument("--plain", "--no-tui", action="store_true", help="Print plain lines instead of the dashboard.")

    p = sub.add_parser("build", help="data files -> terms run: normalised copies, closure.jsonl, check.json", description="Read vocab/terms, check it against the pinned graph (C0-C8), derive the closure and write a terms run.")
    p.add_argument("--graph", required=True, help="graph run (id under out/runs or directory) with laws.jsonl and units.jsonl")
    p.add_argument("--data", type=Path, help="directory with terms.tsv, relations.jsonl, anchors.tsv, families.tsv, policy.json (default vocab/terms)")
    common(p)
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("check", help="consistency checks C0-C8 of a terms run; exit code 1 on a conflict", description="Re-run the consistency checks on the data of a terms run.")
    p.add_argument("--run", required=True, help="terms run (id under out/runs or directory)")
    p.add_argument("--graph", help="graph run for check C6 (default: the graph run the terms run was built from)")
    common(p)
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("apply", help="candidates of a holders run with rel_* columns, worklist.tsv, effect_counts.json", description="Join the term layer with the holders survey; no candidate is dropped.")
    p.add_argument("--run", required=True, help="terms run (id under out/runs or directory)")
    p.add_argument("--holders", required=True, help="holders survey run with candidates.tsv and low_priority.tsv")
    p.add_argument("--allow-conflicts", action="store_true", help="apply even when the terms run has consistency conflicts")
    common(p)
    p.set_defaults(fn=cmd_apply)
    p = sub.add_parser("lean", help="generate the Lean modules Lawlean.Terms from a terms run", description="Write the generated Lean files into the run; with --install also into the lean project, with --build run lake build.")
    p.add_argument("--run", required=True, help="terms run (id under out/runs or directory)")
    p.add_argument("--install", action="store_true", help="also write the files into the lean project (lean/Lawlean/Terms)")
    p.add_argument("--lean-dir", type=Path, help="the lean project directory (default: lean/ of this repository)")
    p.add_argument("--build", action="store_true", help="run `lake build Lawlean.Terms` in the lean project and record the result")
    common(p)
    p.set_defaults(fn=cmd_lean)
    p = sub.add_parser("treaty-lean", help="generate the Lean modules Lawlean.Treaty (holdsByTreaty) from a treaty_ext run", description="Write the generated Lean files into the run; with --install also into the lean project, with --build run lake build. The domestic effect of a treaty is an open hypothesis, never assumed.")
    p.add_argument("--run", required=True, help="treaty_ext run (id under out/runs or directory) with extension.jsonl, treaties.tsv, rights.tsv")
    p.add_argument("--install", action="store_true", help="also write the files into the lean project (lean/Lawlean/Treaty/Gen)")
    p.add_argument("--lean-dir", type=Path, help="the lean project directory (default: lean/ of this repository)")
    p.add_argument("--build", action="store_true", help="run `lake build Lawlean.Treaty` in the lean project and record the result")
    common(p)
    p.set_defaults(fn=cmd_treaty_lean)
    p = sub.add_parser("status", help="counts by type and status, open relations, worklist head", description="Summary of the data files, or of a terms run.")
    p.add_argument("--run", help="terms run (default: the data files of vocab/terms)")
    p.add_argument("--data", type=Path, help="data directory when no run is given")
    p.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    common(p, out=False)
    p.set_defaults(fn=cmd_status)
    return ap


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    try:
        return a.fn(a, Say(a.cmd, a.plain))
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    except (FileNotFoundError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
