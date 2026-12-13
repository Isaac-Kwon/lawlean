#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Accepted sym answers of a run → Lean per law group → compile, with a pass-rate report. No LLM.

  python scripts/dev/sym_lean_batch.py gen     --sym <sym_run/name> --out <pipeline out> --run <new run dir>
  python scripts/dev/sym_lean_batch.py compile --run <run dir> --lean-dir <scratch copy of lean/> [-j 10]
  python scripts/dev/sym_lean_batch.py report  --run <run dir> --out <pipeline out>
  python scripts/dev/sym_lean_batch.py doc     --law <UID> --sym <sym_run/name> --out <pipeline out> --run <dir>

The input run is only read. `gen` replays the accepted rows of answers.jsonl into one document per law group
(as 13_sym_run does) and emits it with lawlean.lean.symir. `compile` checks each file with `lean` against a
built scratch copy of lean/, never the repository tree; finished files are skipped on a second call.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.lean.symir import SymError, to_lean  # noqa: E402

FIELDS = ("vocab", "norms", "sanctions", "deemings")
PIPA_LEX = ROOT / "sym" / "examples" / "L011357.sym.json"


def law_nodes(out: Path) -> dict[str, dict]:
    with (out / "law_nodes.csv").open(encoding="utf-8-sig") as fh:
        return {r["id"]: r for r in csv.DictReader(fh)}


def load_state(sym_dir: Path, out: Path) -> dict[str, dict]:
    nodes = law_nodes(out)
    state: dict[str, dict] = defaultdict(lambda: {f: [] for f in FIELDS})
    if PIPA_LEX.exists():
        state["L011357"]["vocab"] = json.loads(PIPA_LEX.read_text(encoding="utf-8"))["vocab"]
    with (sym_dir / "answers.jsonl").open(encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            if r.get("ok"):
                st = state[nodes.get(r["law"], {}).get("parent") or r["law"]]
                for f in FIELDS:
                    st[f] += r["part"][f]
    return dict(state)


def _emit(job):
    gk, st, dest = job
    doc = {"law": gk, "name": "sym run", **st}
    try:
        text, lst = to_lean(doc, allow_dangling=True, autofix=True)
    except (SymError, KeyError, TypeError, ValueError, RecursionError) as e:
        return gk, f"{type(e).__name__}: {e}", {}
    text = text.replace("namespace Lawlean.Sym.", "namespace Lawlean.SymRun.").replace("end Lawlean.Sym.", "end Lawlean.SymRun.")
    Path(dest).write_bytes(text.encode("utf-8"))
    return gk, None, lst.get("autofix") or {}


def cmd_gen(a) -> None:
    t0 = time.time()
    ld = a.run / "lean"
    ld.mkdir(parents=True, exist_ok=True)
    os.environ["LAWLEAN_LAWS"] = str(a.out / "laws.jsonl")
    state = load_state(a.sym, a.out)
    jobs = [(gk, st, str(ld / f"{gk}.lean")) for gk, st in sorted(state.items()) if st["norms"] or st["sanctions"]]
    errs, fixes = {}, Counter()
    with ProcessPoolExecutor(a.jobs) as pool:
        for gk, err, fx in pool.map(_emit, sorted(jobs, key=lambda j: -len(j[1]["norms"])), chunksize=1):
            fixes.update(fx)
            if err:
                errs[gk] = err
    info = {"groups": len(jobs), "written": len(jobs) - len(errs), "errors": errs, "autofix": dict(fixes),
            "norms": sum(len(j[1]["norms"]) for j in jobs), "sec": round(time.time() - t0, 1)}
    (a.run / "gen.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in info.items() if k != "errors"}, ensure_ascii=False), f"errors={len(errs)}")


def law_doc(state: dict, law: str, parent: str = "") -> dict:
    """One law's own norms, sanctions and deemings with its group's vocabulary."""
    st = state[parent or law]
    own = {f: [x for x in st[f] if (x.get("src") or "").split(".")[0] == law] for f in FIELDS[1:]}
    return {"law": law, "name": "sym run", "vocab": st["vocab"], **own}


def cmd_doc(a) -> None:
    doc = law_doc(load_state(a.sym, a.out), a.law, law_nodes(a.out).get(a.law, {}).get("parent") or "")
    p = a.run / f"{a.law}.sym.json"
    a.run.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(p, {f: len(doc[f]) for f in FIELDS})


def lean_env(lean_dir: Path) -> tuple[str, dict]:
    env = dict(os.environ, LEAN_PATH=str((lean_dir / ".lake" / "build" / "lib" / "lean").resolve()))
    r = subprocess.run(["lean", "--print-prefix"], cwd=lean_dir, capture_output=True, text=True)
    exe = Path(r.stdout.strip()) / "bin" / ("lean.exe" if os.name == "nt" else "lean")
    return str(exe), env


def compile_one(lean: str, env: dict, f: Path, timeout: int) -> dict:
    t0 = time.time()
    errs, status = [], "ok"
    try:
        r = subprocess.run([lean, "--json", "-j1", "-DmaxErrors=1000000", str(f.resolve())], env=env,
                           capture_output=True, timeout=timeout)
        for ln in r.stdout.decode("utf-8", "replace").splitlines():
            try:
                m = json.loads(ln)
            except ValueError:
                continue
            if m.get("severity") == "error":
                errs.append({"line": m["pos"]["line"], "col": m["pos"]["column"], "msg": m["data"][:400]})
        if r.returncode != 0:
            status = "fail"
            if not errs:
                errs.append({"line": 0, "col": 0, "msg": f"exit {r.returncode}: " + r.stderr.decode("utf-8", "replace")[:300]})
    except subprocess.TimeoutExpired:
        status = "timeout"
    return {"group": f.stem, "status": status, "sec": round(time.time() - t0, 1), "bytes": f.stat().st_size,
            "errors": errs}


def cmd_compile(a) -> None:
    lean, env = lean_env(a.lean_dir)
    res_p = a.run / "results.jsonl"
    done = set()
    if res_p.exists():
        done = {json.loads(ln)["group"] for ln in res_p.open(encoding="utf-8")}
    files = sorted((a.run / "lean").glob("*.lean"), key=lambda f: -f.stat().st_size)
    if a.sample:
        files = random.Random(a.seed).sample(files, min(a.sample, len(files)))
    files = [f for f in files if f.stem not in done]
    t0 = time.time()
    with ThreadPoolExecutor(a.jobs) as pool, res_p.open("a", encoding="utf-8") as fh:
        futs = [pool.submit(compile_one, lean, env, f, a.timeout) for f in files]
        for i, fu in enumerate(as_completed(futs), 1):
            fh.write(json.dumps(fu.result(), ensure_ascii=False) + "\n")
            fh.flush()
            if i % 200 == 0:
                print(f"{i}/{len(files)} {time.time() - t0:.0f}s", flush=True)
    print(f"compiled {len(files)} files in {time.time() - t0:.0f}s with {a.jobs} processes")


_DECL = re.compile(r"^(?:def|opaque|theorem|abbrev) +(«[^»]*»|\S+)")
_SRC = re.compile(r'src := "([^"]+)"')


def decl_spans(text: str) -> list[dict]:
    """Declarations with their first line (docstring included) and source unit."""
    lines = text.split("\n")
    out, start = [], None
    for i, ln in enumerate(lines, 1):
        if ln.startswith("/-") and start is None:
            start = i
        m = _DECL.match(ln)
        if m:
            out.append({"line": start or i, "name": m.group(1), "kind": ln.split()[0], "src": None,
                        "type": ln.split(":", 1)[1].strip() if ":" in ln else ""})
            start = None
        elif out and out[-1]["src"] is None:
            s = _SRC.search(ln)
            if s:
                out[-1]["src"] = s.group(1)
        if not ln:
            start = None
    return out


def classify(msg: str) -> str:
    first = msg.strip().split("\n")[0]
    for pat, name in (
            (r"already been declared|already declared", "duplicate declaration"),
            (r"[Uu]nknown (identifier|constant)", "unknown identifier"),
            (r"[Aa]pplication type mismatch|[Tt]ype mismatch", "type mismatch"),
            (r"Function expected", "function expected"),
            (r"unexpected (token|identifier|end of input)|expected ", "syntax error"),
            (r"ambiguous", "ambiguous name"),
            (r"maximum recursion|heartbeats|timeout", "resource limit"),
            (r"failed to synthesize", "instance synthesis"),
            (r"Fields? missing|is not a field|field", "structure field"),
            (r"Invalid universe|universe", "universe"),
    ):
        if re.search(pat, first):
            return name
    return "other: " + re.sub(r"[`'].*?[`']|«.*?»|\d+", "_", first)[:60]


def cmd_report(a) -> None:
    nodes = law_nodes(a.out)
    gen = json.loads((a.run / "gen.json").read_text(encoding="utf-8"))
    rows = [json.loads(ln) for ln in (a.run / "results.jsonl").open(encoding="utf-8")]
    tab: dict[str, Counter] = defaultdict(Counter)
    classes: Counter = Counter()
    files_by_class: dict[str, set] = defaultdict(set)
    example: dict[str, str] = {}
    for r in rows:
        gk = r["group"]
        kind = nodes.get(gk, {}).get("kind") or "?"
        bucket = "PIPA (gold)" if gk == "L011357" else kind
        text = (a.run / "lean" / f"{gk}.lean").read_text(encoding="utf-8")
        spans = decl_spans(text)
        norms = [d for d in spans if d["type"].startswith(("NormB", "SanctionB", "Deeming"))]
        bad = set()
        for e in r["errors"]:
            c = classify(e["msg"])
            classes[c] += 1
            files_by_class[c].add(gk)
            hit = None
            for d in spans:
                if d["line"] > e["line"]:
                    break
                hit = d
            if hit and hit["type"].startswith(("NormB", "SanctionB", "Deeming")):
                bad.add(hit["name"])
            src_line = text.split("\n")[e["line"] - 1].strip()[:160] if e["line"] else ""
            example.setdefault(c, f"{gk}.lean:{e['line']} {e['msg'].splitlines()[0][:160]} | {src_line}")
        for b in (bucket, "ALL"):
            t = tab[b]
            t["groups"] += 1
            t["pass"] += r["status"] == "ok"
            t["timeout"] += r["status"] == "timeout"
            t["decls"] += len(norms)
            t["bad"] += len(bad) if r["status"] != "timeout" else len(norms)
    out = [f"# Compile report", "",
           f"- groups generated {gen['written']}/{gen['groups']}; compiled {len(rows)}; norms {gen['norms']}", "",
           "| group kind | law groups | pass | pass % | norm/sanction/deeming defs | with errors | ok % |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for b, t in sorted(tab.items(), key=lambda kv: (kv[0] == "ALL", -kv[1]["groups"])):
        out.append(f"| {b} | {t['groups']} | {t['pass']} | {100 * t['pass'] / t['groups']:.1f} | {t['decls']} | {t['bad']} "
                   f"| {100 * (1 - t['bad'] / max(1, t['decls'])):.2f} |")
    out += ["", "| error class | errors | files | example |", "|---|---:|---:|---|"]
    for c, n in classes.most_common():
        out.append(f"| {c} | {n} | {len(files_by_class[c])} | `{example[c].replace('|', chr(92) + '|')}` |")
    out += ["", f"- summed lean time {sum(r['sec'] for r in rows):.0f}s; slowest "
            + ", ".join(f"{r['group']} {r['sec']}s" for r in sorted(rows, key=lambda r: -r["sec"])[:5])]
    (a.run / "report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("gen", "compile", "report", "doc"))
    ap.add_argument("--law")
    ap.add_argument("--run", required=True, type=Path)
    ap.add_argument("--sym", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--lean-dir", type=Path)
    ap.add_argument("-j", "--jobs", type=int, default=10)
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    {"gen": cmd_gen, "compile": cmd_compile, "report": cmd_report, "doc": cmd_doc}[a.cmd](a)


if __name__ == "__main__":
    main()
