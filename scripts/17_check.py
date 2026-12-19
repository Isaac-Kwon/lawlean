#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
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

--today (effective-date checks) defaults to the corpus pin date in corpus.lock.json, not the wall clock, so a rerun
gives the same findings; the value is recorded in DEST/lean/manifest.json and summary.md.

--transdefects (off by default; needs --run) adds the translation-defect layer of lawlean.lean.transdefects: DEST/transdefects/
(status.jsonl, findings.jsonl, rerun_lists.json, summary.md), and with lean/all the TV1-TV3 vacuity theorems
(DEST/lean/Vacuity/, checked by verify into vacuity_verify.json). The outputs listed above stay byte-identical without
the option. Nothing gates unless --td-gate names classes; TD6 is report-only and refused.

DEST defaults to RUN/check (or OUT/check). The catalogue of defect classes is in lawlean/lean/defects.py and
Lawlean.Check.catalogue; docs: website/docs/docs/lean/checks.*.md.

[한국어]
관계도와 기호 IR 실행 결과(13_sym_run)에서 결함을 찾는다. 같은 정의를 Python 과 Lean 양쪽에 두고, Lean 쪽은 생성된
사실 모듈마다 두 구현의 결과 수가 같은지 확인한다 (다르면 빌드 실패). N3·N6·N7 은 해당 규범에 대한 정리(theorem)도
만들어 Lean 이 직접 증명하게 한다.
  check   Python 검사 → DEST/defects.jsonl, summary.md, by_code/*.csv
  lean    check + Lean 내보내기 (DEST/lean/Facts/*.lean, Certs/*.lean)
  verify  Lean 실행 (lake 필요) → lean_verify.json, summary.md 에 Lean 결과 추가
  all     전부
  --transdefects  번역 결함 층(TD1-TD6, TV1-TV3)을 DEST/transdefects/ 에 따로 낸다 (기본 꺼짐, 다른 출력은 그대로)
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
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.lean import checklean, defects, propfm, transdefects  # noqa: E402
from lawlean.lean.defects import CATALOGUE, LEAN_CODES  # noqa: E402
from lawlean.leangen.header import lock  # noqa: E402

CERT_CODES = ("N3", "N6", "N7")          # finding codes that get a certificate theorem
CERT_HEAD = "## Certificates not proved / 증명하지 못한 항목"


def say(*a):
    print(*a, file=sys.stderr, flush=True)


def lean_name(group: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", group)


def collect(a) -> dict:
    graph = defects.load_graph(a.out, say, a.aux) if a.out else None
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


def finding_label(graph, f: dict) -> str:
    """Law title of a finding: from its `at` uid when that names a law of the graph, else from its group."""
    if not graph:
        return ""
    return label(graph, f["at"] if defects.law_of(f["at"]) in graph.laws else f["law"])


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
            w.writerow(["id", "code", "kind", "severity", "group", "at", "info", "law_title"])
            for f in fs:
                w.writerow([f["id"], code, f.get("kind", ""), defects.severity(f), f["law"], f["at"], f["info"], finding_label(st["graph"], f)])
    skipped = [r for F in st["facts"].values() for r in defects.skipped_by_width(F)]
    with (dest / "skipped_wide.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["law", "norm", "checks", "atoms", "law_title"])
        for r in skipped:
            w.writerow([r["law"], r["norm"], " ".join(r["checks"]), r["width"], label(st["graph"], r["law"])])
    removed = [r for F in st["facts"].values() for r in defects.role_removed_pairs(F)]
    cols = ["code", "law", "a", "b", "a_tgt", "a_obj", "b_tgt", "b_obj"]
    with (dest / "n4n5_role_removed.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(removed)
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
    for code in CATALOGUE:
        kinds = Counter(f["kind"] for f in by.get(code, []) if f.get("kind"))
        if kinds:
            L += ["", f"{code} by cause / 원인별: " + ", ".join(
                f"{k} {n:,} (severity {defects.X3_KINDS.get(k, '-')})" for k, n in sorted(kinds.items()))]
    cc = (st["graph"].aux or st["graph"].out) / "legal" / "cc_decisions.jsonl" if st.get("graph") else None
    if cc and cc.exists():
        ann = defects.cc_annotation_kinds(cc, st["graph"].deleted)
        L += ["", "X3 annotations in the law text by cause / 법령 본문 위헌 표시, 원인별: "
              + ", ".join(f"{k} {len(v):,} (severity {defects.X3_KINDS[k]})" for k, v in ann.items())]
    L += ["", "Severity: 3 = the legal effect breaks, 2 = needs review, 1 = informational. "
          "Lean ✓ = same definition in lean/Lawlean/Check.lean, cross-checked per law group.",
          "심각도: 3 = 법적 효과가 깨짐, 2 = 검토 필요, 1 = 참고.", ""]
    for code in CATALOGUE:
        fs = by.get(code)
        if not fs:
            continue
        L += [f"## {code} — {CATALOGUE[code][3]} / {CATALOGUE[code][4]} ({len(fs):,})", ""]
        for f in fs[: a.examples]:
            t = finding_label(st["graph"], f)
            L.append(f"- `{f['id']}` `{f['at']}` {f['info']}" + (f" — {t}" if t else ""))
        if len(fs) > a.examples:
            L.append(f"- … {len(fs) - a.examples:,} more in by_code/{code}.csv")
        L.append("")
    rc = Counter(r["code"] for r in removed)
    L += ["## N4/N5 candidates removed by the role comparison / 인자 역할 비교로 빠진 후보", "",
          f"A pair is a candidate only if the heads meet and the `tgt` / `obj` slots are equal or one is unknown. "
          f"After: N4 {len(by.get('N4', [])):,}, N5 {len(by.get('N5', [])):,}. Removed by the slots: N4 {rc['N4']:,}, "
          f"N5 {rc['N5']:,} (so the head-only counts would have been N4 {len(by.get('N4', [])) + rc['N4']:,}, "
          f"N5 {len(by.get('N5', [])) + rc['N5']:,}). Rows: n4n5_role_removed.csv.", ""]
    by_law = Counter(r["law"] for r in skipped)
    L += [f"## Norms the {propfm.MAX_WIDTH}-atom limit skipped / 원자 {propfm.MAX_WIDTH}개 한도로 검사하지 못한 규범 "
          f"({len(skipped):,} of {n_norms:,}, {len(by_law):,} law groups)", "",
          f"`Fm.sat` does not decide a skeleton wider than {propfm.MAX_WIDTH} atoms and answers \"not shown unsatisfiable\", "
          "so N6, N7, N8 and the N4/N5 joint test passed these norms unexamined: their absence from the findings "
          "above says nothing. Rows in skipped_wide.csv. / 원자 수가 한도를 넘는 규범은 N6·N7·N8·N4/N5 검사를 "
          "통과한 것으로 처리되므로, 위 결과에 없다고 문제가 없다는 뜻이 아닙니다.", ""]
    for law, n in by_law.most_common(a.examples * 2):
        L.append(f"- `{law}` {n:,} norms" + (f" — {label(st['graph'], law)}" if label(st['graph'], law) else ""))
    if len(by_law) > a.examples * 2:
        L.append(f"- … {len(by_law) - a.examples * 2:,} more law groups in skipped_wide.csv")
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
    defects.stamp_ids(findings)
    write_report(a, st, findings)
    c = Counter(f["code"] for f in findings)
    say("  " + ", ".join(f"{k} {c[k]:,}" for k in CATALOGUE if c[k]) + f"  ({time.time() - t0:.0f}s)")
    if getattr(a, "transdefects", False):
        st["td"] = cmd_transdefects(a, st)
    return st, findings


def td_gate(a) -> frozenset:
    return frozenset(x for x in (getattr(a, "td_gate", "") or "").split(",") if x)


def cmd_transdefects(a, st) -> list[dict]:
    """XW3: the translation-defect layer (TD1-TD6, TV1-TV3) over the sym docs, written beside the report in
    `transdefects/`. Own codes and files; defects.jsonl and summary.md are not touched. Nothing gates unless --td-gate
    names classes; TD6 is report-only (open owner decision on the reading of 할 수 없다) and is refused by the gate."""
    gate = td_gate(a)
    docs = {g: d for g, d in st["docs"].items() if not st["want"] or g in st["want"]}
    rows, fs = transdefects.status_rows(docs, gate, say=say)
    td = a.dest / "transdefects"
    td.mkdir(parents=True, exist_ok=True)
    transdefects._jsonl(td / "status.jsonl", rows)
    transdefects._jsonl(td / "findings.jsonl", fs)
    (td / "rerun_lists.json").write_text(json.dumps(transdefects.rerun_lists(rows), ensure_ascii=False, indent=1), encoding="utf-8")
    (td / "summary.md").write_text(transdefects.summary_md(rows, fs, gate), encoding="utf-8")
    c = Counter(f["class"] for f in fs)
    say(f"→ {td}: {len(rows)} norms, " + (", ".join(f"{k} {c[k]}" for k in sorted(c)) or "no translation-defect candidates"))
    st["td_failed"] = any(r["gate"] == "fail" for r in rows)
    return fs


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
    lk = lock()
    manifest = {"today": a.today, "corpus_pinned_at": lk["pinned_at"],
                "corpus_pins": {c["name"]: c["commit"] for c in lk["corpora"]}, "facts": [], "certs": []}
    for g, F in st["facts"].items():
        exp = Counter()
        for f in by_group.get(g, []):
            if f["code"] in LEAN_CODES:
                exp[f["code"]] += 1
        exp = Counter({c: exp[c] for c in LEAN_CODES if exp[c]})
        nm = lean_name(g)
        p = ld / "Facts" / f"{nm}.lean"
        p.write_text(checklean.facts_module(F, exp, f"LawleanFacts.{nm}"), encoding="utf-8")
        manifest["facts"].append({"group": g, "file": p.relative_to(a.dest).as_posix(), "expected": dict(exp)})
        wanted = [f for f in by_group.get(g, []) if f["code"] in CERT_CODES]
        if not wanted:
            continue
        text, thms, note = None, [], "no sym doc for this group"
        if g in st["docs"]:
            text, thms, note = checklean.cert_module(st["docs"][g], wanted, st["syms"][g])
        entry = {"group": g, "file": None, "theorems": [], "missing": []}
        if text and thms:
            q = ld / "Certs" / f"{nm}.lean"
            q.write_text(text, encoding="utf-8")
            entry.update(file=q.relative_to(a.dest).as_posix(), theorems=thms)
        have = Counter((t["code"], t["at"]) for t in entry["theorems"])
        for f in wanted:
            if have[(f["code"], f["at"])]:
                have[(f["code"], f["at"])] -= 1
            else:
                entry["missing"].append({"code": f["code"], "at": f["at"],
                                         "reason": note or "the norm named by the finding is not in the sym doc"})
        manifest["certs"].append(entry)
    if getattr(a, "transdefects", False):
        vacuity_modules(a, st, manifest)
    (ld / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    write_missing(a.dest, [m for c in manifest["certs"] for m in c["missing"]])
    say(f"→ {ld}: {len(manifest['facts'])} fact modules, {sum(1 for c in manifest['certs'] if c.get('file'))} certificate files")
    say(f"  verify: python3 scripts/17_check.py verify --dest {a.dest}")


def vacuity_modules(a, st, manifest: dict) -> None:
    """XW3: one Lean file per sym group with TV1-TV3 findings (checklean.vacuity_certs); `manifest["vacuity"]`.
    They are checked by `verify` and reported in vacuity_verify.json; the N-code certificate counts are unchanged."""
    ld = a.dest / "lean"
    if "td" not in st:
        st["td"] = cmd_transdefects(a, st)
    by_group = defaultdict(list)
    for f in st["td"]:
        if f["class"] in checklean.VACUITY_CODES:
            by_group[f["group"]].append({"code": f["class"], "norm": f["norm"]})
    if (ld / "Vacuity").exists():
        shutil.rmtree(ld / "Vacuity")
    manifest["vacuity"] = []
    for g, fs in sorted(by_group.items()):
        text, thms, note = checklean.vacuity_certs(st["docs"][g], fs)
        entry = {"group": g, "file": None, "theorems": [], "note": note}
        if text and thms:
            (ld / "Vacuity").mkdir(parents=True, exist_ok=True)
            q = ld / "Vacuity" / f"{lean_name(g)}.lean"
            q.write_text(text, encoding="utf-8")
            entry.update(file=q.relative_to(a.dest).as_posix(), theorems=thms)
        manifest["vacuity"].append(entry)
    say(f"  vacuity: {sum(1 for e in manifest['vacuity'] if e['file'])} files, "
        f"{sum(len(e['theorems']) for e in manifest['vacuity'])} theorems")


def write_missing(dest: Path, missing: list[dict]) -> None:
    """(Re)write the last section of summary.md: every N3/N6/N7 finding without a proved certificate, and why."""
    sm = dest / "summary.md"
    if not sm.exists():
        return
    txt = sm.read_text(encoding="utf-8").split("\n" + CERT_HEAD)[0].rstrip("\n") + "\n"
    if missing:
        by = defaultdict(list)
        for m in missing:
            by[m["reason"]].append(f"`{m['code']} {m['at']}`")
        txt += f"\n{CERT_HEAD} ({len(missing):,})\n\n"
        txt += "".join(f"- {reason}: {', '.join(v[:20])}" + (f" … {len(v) - 20:,} more" if len(v) > 20 else "") + "\n"
                       for reason, v in by.items())
    sm.write_text(txt, encoding="utf-8")


def _first_error(outp: str) -> str:
    m = re.search(r"error[^\n]*(\n[^\n]*)?", outp)
    return " ".join((m.group(0) if m else outp[:200]).split())[:200]


# a declaration start: optional attributes and modifiers, any indentation; `namespace` / `end` close the previous one
RE_DECL = re.compile(r"^\s*(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|noncomputable|partial|unsafe|nonrec)\s+)*"
                     r"(theorem|lemma|def|abbrev|opaque|instance|structure|inductive|example|namespace|end)\b\s*([^\s:({\[]*)")


def owning_theorem(lines: list[str], line: int) -> str | None:
    """Name of the theorem / lemma that contains 1-based `line`; None when it is in something else."""
    i = min(line, len(lines)) - 1
    # an attribute or doc comment line belongs to the declaration that follows it
    j, in_doc = i, False
    while j < len(lines) and not RE_DECL.match(lines[j]):
        s = lines[j].strip()
        if in_doc or s.startswith("/-"):
            in_doc = "-/" not in s
        elif not re.fullmatch(r"@\[[^\]]*\]", s):
            break
        j += 1
    if j > i and j < len(lines) and RE_DECL.match(lines[j]):
        i = j
    while i >= 0:
        m = RE_DECL.match(lines[i])
        if m:
            return m.group(2) if m.group(1) in ("theorem", "lemma") else None
        i -= 1
    return None


def diagnostics(outp: str) -> list[tuple[int, str]]:
    """(line, message) of every error in `lean --json` output."""
    out = []
    for ln in outp.splitlines():
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("severity") == "error" and d.get("pos"):
            out.append((int(d["pos"]["line"]), " ".join(str(d.get("data", "")).split())[:200]))
    return out


def cert_outcome(code: int, outp: str, lines: list[str], theorems: list[dict]) -> dict[str, str]:
    """theorem name → why it is not certified (names not listed are proved). `outp` is `lean --json` output."""
    if code == 0:
        return {}
    if code == -1:             # timeout: no theorem can be taken as checked
        return {t["name"]: f"timeout ({outp})" for t in theorems}
    bad: dict[str, str] = {}
    errors = diagnostics(outp)
    for line, msg in errors:
        name = owning_theorem(lines, line)
        if name:
            bad.setdefault(name, "Lean error: " + msg)
        else:                  # error in the sym part itself: nothing certified
            bad.setdefault("*", "error in the sym definitions: " + msg)
    if not errors:             # crash or lake failure
        bad["*"] = "Lean did not finish: " + " ".join(outp.split())[:200]
    return {t["name"]: bad.get("*") or bad[t["name"]] for t in theorems if "*" in bad or t["name"] in bad}


def _lean_env_problem(timeout: int) -> str | None:
    """None when `lake env lean` can elaborate a trivial file importing Lawlean.Check, else its output."""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "Probe.lean"
        p.write_text("import Lawlean.Check\n", encoding="utf-8")
        code, outp = _lean_one(p, timeout)
    return None if code == 0 else outp or f"exit {code}"


def _lean_one(path: Path, timeout: int, flags: tuple = ()) -> tuple[int, str]:
    try:
        r = subprocess.run(["lake", "env", "lean", *flags, str(path.resolve())], cwd=ROOT / "lean", capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout)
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
    problem = _lean_env_problem(a.timeout)
    if problem:     # otherwise every module would be recorded as failed
        say("Lean cannot run here; nothing verified:\n" + problem[-1500:])
        sys.exit(2)
    for m in man["facts"] + man["certs"]:
        if m.get("file"):           # manifests written on Windows use backslashes
            m["file"] = m["file"].replace("\\", "/")
    jobs = [("facts", m) for m in man["facts"]] + [("cert", m) for m in man["certs"] if m.get("file")]
    vac = {"theorems": 0, "proved": 0, "not_certified": []}
    for m in man.get("vacuity", []):
        if m.get("file"):
            m["file"] = m["file"].replace("\\", "/")
            jobs.append(("vac", m))
    res = {"files": len(man["facts"]), "ok": 0, "mismatch": 0, "error": 0, "cert_ok": 0, "cert_total": 0,
           "today": man.get("today"), "timeout": 0, "details": []}
    missing = [x for c in man["certs"] for x in c.get("missing", [])]
    res["cert_total"] = res["cert_not_generated"] = len(missing)
    res["groups_without_certs"] = sum(1 for c in man["certs"] if not c.get("file"))

    def run(job):
        kind, m = job
        code, outp = _lean_one(a.dest / m["file"], a.timeout, ("--json",) if kind in ("cert", "vac") else ())
        return kind, m, code, outp
    done = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for kind, m, code, outp in ex.map(run, jobs):
            done += 1
            res["timeout"] += code == -1
            if kind == "facts":
                if code == 0:
                    res["ok"] += 1
                elif "≠ Python" in outp:
                    res["mismatch"] += 1
                    res["details"].append({"group": m["group"], "kind": "mismatch", "msg": outp[-1500:]})
                else:
                    res["error"] += 1
                    res["details"].append({"group": m["group"], "kind": "error", "msg": outp[-1500:]})
            elif kind == "vac":     # TV certificates: reported apart, never mixed into the N-code counts
                lines = (a.dest / m["file"]).read_text(encoding="utf-8").splitlines()
                bad = cert_outcome(code, outp, lines, m["theorems"])
                for th in m["theorems"]:
                    vac["theorems"] += 1
                    if th["name"] in bad:
                        vac["not_certified"].append({"code": th["code"], "norm": th["norm"], "reason": bad[th["name"]]})
                    else:
                        vac["proved"] += 1
            else:
                lines = (a.dest / m["file"]).read_text(encoding="utf-8").splitlines()
                bad = cert_outcome(code, outp, lines, m["theorems"])
                for th in m["theorems"]:
                    res["cert_total"] += 1
                    if th["name"] not in bad:
                        res["cert_ok"] += 1
                    else:
                        missing.append({"code": th["code"], "at": th["at"], "reason": bad[th["name"]]})
                        res["details"].append({"group": m["group"], "kind": "cert", "theorem": th, "msg": outp[-800:]})
            if done % 50 == 0 or done == len(jobs):
                say(f"  {done}/{len(jobs)}  agree {res['ok']}, mismatch {res['mismatch']}, error {res['error']}, "
                    f"certs {res['cert_ok']}")
    (a.dest / "lean_verify.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    if "vacuity" in man:
        (a.dest / "vacuity_verify.json").write_text(json.dumps(vac, ensure_ascii=False, indent=1), encoding="utf-8")
        say(f"  vacuity certificates proved {vac['proved']}/{vac['theorems']}")
    sm = a.dest / "summary.md"
    if sm.exists():
        txt = sm.read_text(encoding="utf-8")
        txt = re.sub(r"\n- Lean: [^\n]*\n", "\n", txt)
        line = (f"- Lean: {res['ok']}/{res['files']} fact modules agree with Python"
                + (f", {res['mismatch']} disagree" if res["mismatch"] else "")
                + (f", {res['error']} failed to build" if res["error"] else "")
                + f"; certificates proved {res['cert_ok']}/{res['cert_total']}"
                + f" ({res['cert_not_generated']} not generated, {res['groups_without_certs']} groups without a "
                + f"certificate file; {res['timeout']} Lean runs timed out; details: lean_verify.json)")
        txt = txt.replace("\n| code |", "\n" + line + "\n\n| code |", 1)
        sm.write_text(txt, encoding="utf-8")
    write_missing(a.dest, missing)
    say(f"→ {a.dest / 'lean_verify.json'}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "lean", "verify", "all"])
    ap.add_argument("--run", type=Path, help="sym run dir (out/sym_run/<name>), answers.jsonl or a sym doc")
    ap.add_argument("--out", type=Path, help="pipeline output dir (laws.jsonl, units.jsonl, edges.jsonl …)")
    ap.add_argument("--aux", type=Path, help="dir holding legal/cc_decisions.jsonl and temporal/drift.csv when --out has none")
    ap.add_argument("--dest", type=Path, help="report dir (default RUN/check or OUT/check)")
    ap.add_argument("--laws", help="only these law groups (comma-separated law uids)")
    ap.add_argument("--today", default=lock()["pinned_at"],
                    help="reference date for effective-date checks (default: the corpus pin date)")
    ap.add_argument("--examples", type=int, default=8, help="examples per defect class in summary.md")
    ap.add_argument("-j", "--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2), help="parallel Lean processes")
    ap.add_argument("--timeout", type=int, default=600, help="seconds per Lean file")
    ap.add_argument("--transdefects", action="store_true",
                    help="also run the translation-defect layer (TD1-TD6, TV1-TV3) over the sym docs into DEST/transdefects/, "
                         "and with lean/all the TV certificates; off by default, other outputs are unchanged")
    ap.add_argument("--td-gate", default="", help="comma list of translation-defect classes that make the run fail "
                    "(none by default; TD6 is report-only and refused)")
    ap.add_argument("--new-run", action="store_true",
                    help="write into a new run under <workspace>/out/runs/ with a manifest (inputs are only read)")
    ap.add_argument("--note", default="", help="free text recorded in the manifest of a --new-run")
    a = ap.parse_args()
    if a.new_run:
        if a.dest or a.cmd == "verify":
            ap.error("--new-run takes neither --dest nor verify")
        if not (a.run or a.out):
            ap.error("--run and/or --out")
        return run_in_new_run(a)
    if not a.dest:
        base = a.run if a.run and a.run.is_dir() else (a.run.parent if a.run else a.out)
        if not base:
            ap.error("--run or --out (or --dest for verify)")
        a.dest = base / "check"
    if a.cmd != "verify" and not (a.run or a.out):
        ap.error("--run and/or --out")
    if (a.transdefects or a.td_gate) and not a.run:
        ap.error("--transdefects reads sym docs: give --run")
    try:
        dispatch(a)
    except ValueError as e:     # a refused gate class
        ap.error(str(e))


def dispatch(a) -> None:
    if a.cmd == "check":
        st, _ = cmd_check(a)
        if st.get("td_failed"):
            sys.exit(1)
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
        if st.get("td_failed"):
            sys.exit(1)


def run_in_new_run(a) -> None:
    """A lawlean.run/v1 run: inputs by hash, pins, code commit, parameters; the report is the `check/` directory."""
    from lawlean.platform import runs
    from lawlean.quality import runio
    from lawlean.quality.stagerun import stage_run
    ws = runio.workspace()
    pins = runio.pins(ws / "data", ("legalize-kr",))
    files: list[Path] = []
    for d in (a.out, a.aux):
        if d:
            files += [p for p in (d / "laws.jsonl", d / "units.jsonl", d / "edges.jsonl", d / "terms.jsonl",
                                  d / "term_uses.jsonl", d / "legal" / "cc_decisions.jsonl", d / "temporal" / "drift.csv")
                      if p.is_file()]
    sym = a.run
    sym_docs = sorted((sym / "lean").glob("*.json")) if sym and sym.is_dir() and (sym / "lean").is_dir() else []
    if sym and not sym_docs:
        files.append(sym / "answers.jsonl" if sym.is_dir() else sym)
    params = {"cmd": a.cmd, "today": a.today, "laws": a.laws, "examples": a.examples, "note": a.note,
              "graph_dir": a.out.resolve().relative_to(ws).as_posix() if a.out else None,
              "aux_dir": a.aux.resolve().relative_to(ws).as_posix() if a.aux else None,
              "sym_dir": sym.resolve().relative_to(ws).as_posix() if sym else None,
              "sym_docs": len(sym_docs),
              "sym_docs_sha256": runs.sha256_bytes("".join(f"{runs.sha256_file(p)}  {p.name}\n" for p in sym_docs).encode("utf-8"))
              if sym_docs else None}
    if a.transdefects:      # only when switched on: the parameters of a plain run stay as they were
        params["transdefects"] = True
        params["td_gate"] = sorted(td_gate(a))
    with stage_run(ws, "17_check", params, files, pins) as sr:
        a.dest = sr.dir / "check"
        sr.output("check/", "check_report")
        dispatch(a)
        sr.counts = {"unit": "row", "total": sum(1 for _ in (a.dest / "defects.jsonl").open(encoding="utf-8"))}   # findings
    say(f"run {sr.run.id}")
    print(sr.dir)


if __name__ == "__main__":
    main()
