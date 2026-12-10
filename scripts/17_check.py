#!/usr/bin/env python3
"""Defect checks over the reference graph and a sym run, in Python and in Lean (lean/Lawlean/Check.lean).

Run it after 13_sym_run (e.g. the Haiku batch run). Inputs:
  --run   a sym run: out/sym_run/<name> (uses lean/*.json, else answers.jsonl), one answers.jsonl, or one sym doc
  --out   pipeline output of 01/02 (laws.jsonl, units.jsonl, edges.jsonl, terms.jsonl, term_uses.jsonl; optional
          legal/cc_decisions.jsonl from 03d and temporal/drift.csv from 03e). Without it only the sym checks run.
At least one of the two is needed.

Subcommands
  check    Python checks → DEST/defects.jsonl, DEST/summary.md, DEST/by_code/<code>.csv
  lean     check + Lean export → DEST/lean/Facts/<group>.lean (facts + expected counts), DEST/lean/Certs/<group>.lean
  verify   run Lean on DEST/lean (needs `lake` on PATH, Lean v4.36.0 from lean/lean-toolchain) → DEST/lean_verify.json,
           and adds the Lean result to DEST/summary.md
  all      check + lean + verify

  python3 scripts/17_check.py all --run out/sym_run/haiku_laws --out out
  python3 scripts/17_check.py check --out out                      # graph checks only, whole corpus
  python3 scripts/17_check.py lean --run out/sym_run/haiku_laws --out out --laws L011357,L001242
  python3 scripts/17_check.py verify --dest out/sym_run/haiku_laws/check -j 8

DEST defaults to RUN/check (or OUT/check). The catalogue of defect classes is in lawlean/defects.py and
Lawlean.Check.catalogue; docs: website/docs/docs/lean/checks.*.md.

[한국어]
관계도와 기호 IR 실행 결과(13_sym_run)에서 결함을 찾는다. 같은 정의를 Python 과 Lean 양쪽에 두고, Lean 쪽은 생성된
사실 모듈마다 두 구현의 결과 수가 같은지 확인한다 (다르면 빌드 실패). N3·N6·N7 은 해당 규범에 대한 정리(theorem)도
만들어 Lean 이 직접 증명하게 한다.
  check   Python 검사 → DEST/defects.jsonl, summary.md, by_code/*.csv
  lean    check + Lean 내보내기 (DEST/lean/Facts/*.lean, Certs/*.lean)
  verify  Lean 실행 (lake 필요) → lean_verify.json, summary.md 에 Lean 결과 추가
  all     전부
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean import checklean, defects  # noqa: E402
from lawlean.defects import CATALOGUE, LEAN_CODES  # noqa: E402


def say(*a):
    print(*a, file=sys.stderr, flush=True)


def lean_name(group: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", group)


def collect(a) -> dict:
    graph = defects.load_graph(a.out, say) if a.out else None
    parent_of = (lambda law: graph.laws.get(law, {}).get("parent_uid")) if graph else None
    docs = defects.load_sym(a.run, parent_of, say) if a.run else {}
    want = set(a.laws.split(",")) if a.laws else None
    syms = {g: defects.sym_facts(d, graph) for g, d in docs.items() if not want or g in want}
    # groups: every sym group; with a graph and no run, every law group of the corpus (or --laws)
    groups: dict[str, list[str]] = {}
    for g in syms:
        groups[g] = sorted({g} | {defects.law_of(n["id"]) for n in syms[g]["norms"]}
                           | ({l for l, m in graph.laws.items() if m.get("parent_uid") == g} if graph else set()))
    if graph:
        for law, m in graph.laws.items():
            g = m.get("parent_uid") or law
            if g in graph.laws and (not want or g in want):
                ms = groups.setdefault(g, [g])
                if law not in ms:
                    ms.append(law)
    facts = {g: defects.law_facts(g, ms, graph, syms.get(g), a.today) for g, ms in sorted(groups.items())}
    return {"graph": graph, "docs": docs, "syms": syms, "facts": facts, "want": want}


def label(graph, uid: str) -> str:
    if not graph:
        return ""
    law = graph.laws.get(defects.law_of(uid), {})
    return law.get("title", "")


def write_report(a, st: dict, findings: list[dict], lean: dict | None = None) -> None:
    dest: Path = a.dest
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "defects.jsonl").open("w", encoding="utf-8") as fh:
        for f in findings:
            fh.write(json.dumps(f, ensure_ascii=False) + "\n")
    bd = dest / "by_code"
    if bd.exists():
        shutil.rmtree(bd)
    bd.mkdir()
    by = defaultdict(list)
    for f in findings:
        by[f["code"]].append(f)
    for code, fs in by.items():
        with (bd / f"{code}.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["code", "group", "at", "info", "law_title"])
            for f in fs:
                w.writerow([code, f["law"], f["at"], f["info"], label(st["graph"], f["at"] if f["at"].startswith("L") else f["law"])])
    n_norms = sum(len(s["norms"]) for s in st["syms"].values())
    n_sanc = sum(len(s["sanctions"]) for s in st["syms"].values())
    perr = sum(len(s["parse_errors"]) for s in st["syms"].values())
    L = [f"# Defect report / 결함 보고서", "",
         f"- generated {dt.datetime.now().isoformat(timespec='seconds')} by scripts/17_check.py",
         f"- sym run: {a.run or '-'}; graph: {a.out or '-'}; today = {a.today}",
         f"- law groups {len(st['facts']):,}; sym groups {len(st['syms']):,}, norms {n_norms:,}, sanctions {n_sanc:,}"
         + (f"; formulas that did not parse: {perr}" if perr else ""), ""]
    if lean:
        L += [f"- Lean: {lean['ok']}/{lean['files']} fact modules agree with Python"
              + (f", {lean['mismatch']} disagree" if lean.get("mismatch") else "")
              + (f", {lean['error']} failed to build" if lean.get("error") else "")
              + f"; certificates proved {lean['cert_ok']}/{lean['cert_total']}", ""]
    L += ["| code | layer | sev | defect | 결함 | count | Lean |", "|---|---|---|---|---|---:|---|"]
    for code, (layer, sev, in_lean, en, ko) in CATALOGUE.items():
        L.append(f"| {code} | {layer} | {sev} | {en} | {ko} | {len(by.get(code, [])):,} | {'✓' if in_lean else '–'} |")
    L += ["", "Severity: 3 = the legal effect breaks, 2 = needs review, 1 = informational. "
          "Lean ✓ = same definition in lean/Lawlean/Check.lean, cross-checked per law group.",
          "심각도: 3 = 법적 효과가 깨짐, 2 = 검토 필요, 1 = 참고.", ""]
    for code in CATALOGUE:
        fs = by.get(code)
        if not fs:
            continue
        L += [f"## {code} — {CATALOGUE[code][3]} / {CATALOGUE[code][4]} ({len(fs):,})", ""]
        for f in fs[: a.examples]:
            t = label(st["graph"], f["at"] if f["at"].startswith("L") else f["law"])
            L.append(f"- `{f['at']}` {f['info']}" + (f" — {t}" if t else ""))
        if len(fs) > a.examples:
            L.append(f"- … {len(fs) - a.examples:,} more in by_code/{code}.csv")
        L.append("")
    (dest / "summary.md").write_text("\n".join(L), encoding="utf-8")
    say(f"→ {dest / 'summary.md'}")


def cmd_check(a) -> tuple[dict, list[dict]]:
    t0 = time.time()
    st = collect(a)
    findings = []
    for F in st["facts"].values():
        findings += defects.check_facts(F)
    findings += defects.corpus_checks(st["graph"], st["syms"], a.today, st["want"])
    write_report(a, st, findings)
    c = Counter(f["code"] for f in findings)
    say("  " + ", ".join(f"{k} {c[k]:,}" for k in CATALOGUE if c[k]) + f"  ({time.time() - t0:.0f}s)")
    return st, findings


def cmd_lean(a, st=None, findings=None) -> None:
    if st is None:
        st, findings = cmd_check(a)
    ld = a.dest / "lean"
    for sub in ("Facts", "Certs"):
        if (ld / sub).exists():
            shutil.rmtree(ld / sub)
        (ld / sub).mkdir(parents=True)
    by_group = defaultdict(list)
    for f in findings:
        by_group[f["law"]].append(f)
    manifest = {"facts": [], "certs": []}
    for g, F in st["facts"].items():
        exp = Counter()
        for f in by_group.get(g, []):
            if f["code"] in LEAN_CODES:
                exp[f["code"]] += 1
        exp = Counter({c: exp[c] for c in LEAN_CODES if exp[c]})
        nm = lean_name(g)
        p = ld / "Facts" / f"{nm}.lean"
        p.write_text(checklean.facts_module(F, exp, f"LawleanFacts.{nm}"), encoding="utf-8")
        manifest["facts"].append({"group": g, "file": str(p.relative_to(a.dest)), "expected": dict(exp)})
        if g in st["docs"]:
            text, thms, note = checklean.cert_module(st["docs"][g], [f for f in by_group.get(g, [])
                                                                     if f["code"] in ("N3", "N6", "N7")], st["syms"][g])
            if text and thms:
                q = ld / "Certs" / f"{nm}.lean"
                q.write_text(text, encoding="utf-8")
                manifest["certs"].append({"group": g, "file": str(q.relative_to(a.dest)), "theorems": thms})
            elif note:
                manifest["certs"].append({"group": g, "file": None, "note": note,
                                          "theorems": [{"code": f["code"], "at": f["at"]} for f in by_group.get(g, [])
                                                       if f["code"] in ("N3", "N6", "N7")]})
    (ld / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    say(f"→ {ld}: {len(manifest['facts'])} fact modules, {sum(1 for c in manifest['certs'] if c.get('file'))} certificate files")
    say(f"  verify: python3 scripts/17_check.py verify --dest {a.dest}")


def _lean_one(path: Path, timeout: int) -> tuple[int, str]:
    try:
        r = subprocess.run(["lake", "env", "lean", str(path.resolve())], cwd=ROOT / "lean", capture_output=True,
                           text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        return -1, f"timeout after {timeout}s"


def cmd_verify(a) -> dict:
    ld = a.dest / "lean"
    man = json.loads((ld / "manifest.json").read_text(encoding="utf-8"))
    if not shutil.which("lake"):
        say("lake not on PATH — install elan (https://github.com/leanprover/elan) and run again; the toolchain is in lean/lean-toolchain")
        sys.exit(2)
    say("lake build Lawlean.Check …")
    r = subprocess.run(["lake", "build", "Lawlean.Check"], cwd=ROOT / "lean")
    if r.returncode:
        sys.exit(r.returncode)
    jobs = [("facts", m) for m in man["facts"]] + [("cert", m) for m in man["certs"] if m.get("file")]
    res = {"files": len(man["facts"]), "ok": 0, "mismatch": 0, "error": 0, "cert_ok": 0, "cert_total": 0,
           "details": []}
    for c in man["certs"]:
        if not c.get("file"):
            res["cert_total"] += len(c["theorems"])

    def run(job):
        kind, m = job
        code, outp = _lean_one(a.dest / m["file"], a.timeout)
        return kind, m, code, outp
    done = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for kind, m, code, outp in ex.map(run, jobs):
            done += 1
            if kind == "facts":
                if code == 0:
                    res["ok"] += 1
                elif "≠ Python" in outp:
                    res["mismatch"] += 1
                    res["details"].append({"group": m["group"], "kind": "mismatch", "msg": outp[-1500:]})
                else:
                    res["error"] += 1
                    res["details"].append({"group": m["group"], "kind": "error", "msg": outp[-1500:]})
            else:
                bad = set(re.findall(r"(cert\d+_N\d+)", " ".join(ln for ln in outp.splitlines() if "error" in ln)))
                # an error line names the declaration it is in only through its position; map lines → theorems
                lines = (a.dest / m["file"]).read_text(encoding="utf-8").splitlines()
                for ln in outp.splitlines():
                    mm = re.search(r":(\d+):\d+: error", ln)
                    if mm:
                        i = int(mm.group(1)) - 1
                        while i >= 0 and not lines[i].startswith("theorem "):
                            i -= 1
                        if i >= 0:
                            bad.add(lines[i].split()[1])
                        else:
                            bad.add("*")       # error in the sym part itself: nothing certified
                for t in m["theorems"]:
                    res["cert_total"] += 1
                    ok = code == 0 or ("*" not in bad and t["name"] not in bad)
                    res["cert_ok"] += ok
                    if not ok:
                        res["details"].append({"group": m["group"], "kind": "cert", "theorem": t, "msg": outp[-800:]})
            if done % 50 == 0 or done == len(jobs):
                say(f"  {done}/{len(jobs)}  agree {res['ok']}, mismatch {res['mismatch']}, error {res['error']}, "
                    f"certs {res['cert_ok']}")
    (a.dest / "lean_verify.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    sm = a.dest / "summary.md"
    if sm.exists():
        txt = sm.read_text(encoding="utf-8")
        txt = re.sub(r"\n- Lean: [^\n]*\n", "\n", txt)
        line = (f"- Lean: {res['ok']}/{res['files']} fact modules agree with Python"
                + (f", {res['mismatch']} disagree" if res["mismatch"] else "")
                + (f", {res['error']} failed to build" if res["error"] else "")
                + f"; certificates proved {res['cert_ok']}/{res['cert_total']} (details: lean_verify.json)")
        txt = txt.replace("\n| code |", "\n" + line + "\n\n| code |", 1)
        sm.write_text(txt, encoding="utf-8")
    say(f"→ {a.dest / 'lean_verify.json'}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "lean", "verify", "all"])
    ap.add_argument("--run", type=Path, help="sym run dir (out/sym_run/<name>), answers.jsonl or a sym doc")
    ap.add_argument("--out", type=Path, help="pipeline output dir (laws.jsonl, units.jsonl, edges.jsonl …)")
    ap.add_argument("--dest", type=Path, help="report dir (default RUN/check or OUT/check)")
    ap.add_argument("--laws", help="only these law groups (comma-separated law uids)")
    ap.add_argument("--today", default=dt.date.today().isoformat())
    ap.add_argument("--examples", type=int, default=8, help="examples per defect class in summary.md")
    ap.add_argument("-j", "--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2), help="parallel Lean processes")
    ap.add_argument("--timeout", type=int, default=600, help="seconds per Lean file")
    a = ap.parse_args()
    if not a.dest:
        base = a.run if a.run and a.run.is_dir() else (a.run.parent if a.run else a.out)
        if not base:
            ap.error("--run or --out (or --dest for verify)")
        a.dest = base / "check"
    if a.cmd != "verify" and not (a.run or a.out):
        ap.error("--run and/or --out")
    if a.cmd == "check":
        cmd_check(a)
    elif a.cmd == "lean":
        cmd_lean(a)
    elif a.cmd == "verify":
        cmd_verify(a)
    else:
        st, fs = cmd_check(a)
        cmd_lean(a, st, fs)
        if shutil.which("lake"):
            cmd_verify(a)
        else:
            say("lake not on PATH: skipped verify (run `python3 scripts/17_check.py verify --dest …` where Lean is installed)")


if __name__ == "__main__":
    main()
