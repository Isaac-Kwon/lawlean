#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Numbers in existing sym answers as typed values (N1.1): re-emit every law group with lawlean.lean.quantity, count
what became a value and what kept its name, check the values against the statute text, draw a seeded sample for
hand judgement, and elaborate the Lean of PIPA and a seeded sample of other groups. No LLM, no network; the sym
answers are only read (no model rerun).

  python scripts/quantities.py --sym <run>/sym_run/haiku_laws --out <pipeline out (laws.jsonl, units.jsonl,
      law_nodes.csv)> [--sanctions <extract_rules run>/sanctions.jsonl] [--lean-dir lean] [--compile]
      [--sample-laws 20] [--sample 50] [--seed 20261213] [--labels lawlean/lean/labels/quantities.jsonl]
      [--runs <workspace>/out/runs] [--workers 6] [--no-tui]

The run directory holds report.md, counts.json, uses.jsonl.gz (one row per use of a symbol name with digits),
sanctions.jsonl (rule ceilings against the model's caps), sample.jsonl / sample.md (seeded, for judgement),
lean/<group>.lean and lean/<group>.base.lean (with and without values) and compile.jsonl.
Terminal view: p pause, r resume, + / - workers, q stop; plain lines when not a terminal (or --no-tui).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import pickle
import random
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.lean import quantity as QT  # noqa: E402
from lawlean.lean.symir import Emitter, SymError, to_lean  # noqa: E402
from lawlean.llmops import runs  # noqa: E402
from lawlean.platform import runfiles  # noqa: E402
from lawlean.verify import dash  # noqa: E402

FIELDS = ("vocab", "norms", "sanctions", "deemings")
PIPA = "L011357"
PIPA_LEX = ROOT / "sym" / "examples" / "L011357.sym.json"
_UID = re.compile(r'^\{"uid": "([^"]+)"')

# ── worker state (set once per process) ─────────────────────────────────────────────────────────────────────────
_W: dict = {}


def _init(uids_pickle: str, ceilings: dict, laws_path: str) -> None:
    os.environ["LAWLEAN_LAWS"] = laws_path
    with open(uids_pickle, "rb") as fh:
        _W["uids"] = pickle.load(fh)
    _W["ceilings"] = ceilings
    _W["laws"] = QT.law_resolver(laws_path)


def emit_group(group: str, doc: dict, lean_dir: str | None, texts: dict | None = None) -> dict:
    """Emit one group with values; with `lean_dir`, also write the Lean with and without values. `texts`: statute
    text of the item source units (a reference cited there only for another statute keeps its name)."""
    t0 = time.time()
    try:
        em = Emitter(doc, allow_dangling=True, autofix=True, uids=_W["uids"], laws=_W["laws"],
                     ceilings=_W["ceilings"], texts=texts)
        text = em.emit()
    except (SymError, KeyError, TypeError, ValueError, RecursionError) as e:
        return {"group": group, "error": f"{type(e).__name__}: {e}"[:300]}
    out = {"group": group, "counts": dict(em.qcount), "uses": em.quses, "sanctions": em.qsanctions,
           "sec": round(time.time() - t0, 2)}
    if lean_dir:
        base, _ = to_lean(doc, allow_dangling=True, autofix=True, quantities=False)
        rename = lambda t: t.replace("namespace Lawlean.Sym.", "namespace Lawlean.SymRun.").replace(
            "end Lawlean.Sym.", "end Lawlean.SymRun.")
        Path(lean_dir, f"{group}.lean").write_bytes(rename(text).encode("utf-8"))
        Path(lean_dir, f"{group}.base.lean").write_bytes(rename(base).encode("utf-8"))
    return out


# ── inputs ──────────────────────────────────────────────────────────────────────────────────────────────────────
def load_state(sym_dir: Path, out: Path) -> dict[str, dict]:
    """Accepted answers per law group, as scripts/dev/sym_lean_batch.py replays them (PIPA with its gold lexicon)."""
    with (out / "law_nodes.csv").open(encoding="utf-8-sig") as fh:
        nodes = {r["id"]: r for r in csv.DictReader(fh)}
    state: dict[str, dict] = defaultdict(lambda: {f: [] for f in FIELDS})
    if PIPA_LEX.exists():
        state[PIPA]["vocab"] = json.loads(PIPA_LEX.read_text(encoding="utf-8"))["vocab"]
    with (sym_dir / "answers.jsonl").open(encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            if r.get("ok"):
                st = state[nodes.get(r["law"], {}).get("parent") or r["law"]]
                for f in FIELDS:
                    st[f] += r["part"][f]
    return {g: {"law": g, "name": "sym run", **st} for g, st in state.items() if st["norms"] or st["sanctions"]}


def scan_uids(units: Path, wanted: set[str] = frozenset()) -> tuple[set[str], dict[str, str]]:
    """All unit uids, and the statute text of the units in `wanted`."""
    out, texts = set(), {}
    with units.open(encoding="utf-8") as fh:
        for ln in fh:
            m = _UID.match(ln)
            if m:
                out.add(m.group(1))
                if m.group(1) in wanted:
                    texts[m.group(1)] = json.loads(ln).get("text") or ""
    return out, texts


def item_srcs(doc: dict) -> set[str]:
    """The source units of a document's items and their ancestors."""
    out = set()
    for k in ("norms", "sanctions", "deemings"):
        for x in doc.get(k) or []:
            s = x.get("src") or ""
            while s:
                out.add(s)
                s = s.rpartition(".")[0]
    return out


def article(uid: str) -> str:
    return ".".join(uid.split(".")[:2])


def article_texts(units: Path, wanted: set[str]) -> dict[str, str]:
    """article uid → the text of all its units (title included), for the articles in `wanted`."""
    parts: dict[str, list[str]] = defaultdict(list)
    with units.open(encoding="utf-8") as fh:
        for ln in fh:
            m = _UID.match(ln)
            if m and article(m.group(1)) in wanted:
                r = json.loads(ln)
                parts[article(r["uid"])].append((r.get("title") or "") + " " + (r.get("text") or ""))
    return {a: "\n".join(t) for a, t in parts.items()}


# ── checks against the text ─────────────────────────────────────────────────────────────────────────────────────
def grounded(use: dict, texts: dict[str, str], cache: dict) -> str:
    """'text' when every non-reference value of the use occurs in the article it is used in, 'refs' when all values
    are references (checked to exist when they were made), else 'not_in_text' / 'no_text'."""
    vals = [v for v in use.get("values") or [] if v["t"] != "ref"]
    if not vals:
        return "refs"
    art = article(use.get("src") or "")
    if art not in texts:
        return "no_text"
    if art not in cache:
        cache[art] = QT.values_in(texts[art])
    have = cache[art]
    return "text" if all(QT.canon(v) in have or QT.canon(QT.strip_bound(v)) in have for v in vals) else "not_in_text"


def excerpt(text: str, use: dict) -> str:
    """The sentence of the article that states the use's first value (parsed the same way), else the first sentence
    holding its number."""
    sents = [s.strip() for s in re.split(r"(?<=[.다])\s+|\n", text) if s.strip()]
    for v in use.get("values") or []:
        if v["t"] == "ref":
            continue
        want = {QT.canon(v), QT.canon(QT.strip_bound(v))}
        for s in sents:
            if want & QT.values_in(s):
                return s[:300]
    for v in use.get("values") or []:
        b = QT.strip_bound(v)
        num = next((str(b[k]) for k in ("days", "months", "years", "weeks", "hours", "won", "n", "num", "month")
                    if isinstance(b.get(k), int)), None)
        if num is None:
            continue
        for s in re.split(r"(?<=[.다])\s+|\n", text):
            digits = re.sub(r"[,\s]", "", s)
            if num in digits or (b.get("won") and str(b["won"])[:2] in digits):
                return s.strip()[:300]
    return ""


# ── compile ─────────────────────────────────────────────────────────────────────────────────────────────────────
def lean_env(lean_dir: Path) -> tuple[str, dict]:
    env = dict(os.environ, LEAN_PATH=str((lean_dir / ".lake" / "build" / "lib" / "lean").resolve()))
    r = subprocess.run(["lean", "--print-prefix"], cwd=lean_dir, capture_output=True, text=True)
    exe = Path(r.stdout.strip()) / "bin" / ("lean.exe" if os.name == "nt" else "lean")
    return str(exe), env


def compile_one(lean: str, env: dict, path: str, timeout: int) -> dict:
    t0, errs, status = time.time(), [], "ok"
    try:
        r = subprocess.run([lean, "--json", "-j1", path], env=env, capture_output=True, timeout=timeout)
        for ln in r.stdout.decode("utf-8", "replace").splitlines():
            try:
                m = json.loads(ln)
            except ValueError:
                continue
            if m.get("severity") == "error":
                errs.append({"line": m["pos"]["line"], "msg": m["data"][:300]})
        if r.returncode != 0:
            status = "fail"
    except subprocess.TimeoutExpired:
        status = "timeout"
    lines = Path(path).read_text(encoding="utf-8").split("\n")
    qerr = [e for e in errs if 0 < e["line"] <= len(lines) and ("Quantity" in lines[e["line"] - 1]
                                                                or "□" in lines[e["line"] - 1])]
    return {"file": Path(path).name, "status": status, "errors": len(errs), "quantity_line_errors": len(qerr),
            "first_errors": errs[:3], "sec": round(time.time() - t0, 1)}


# ── report ──────────────────────────────────────────────────────────────────────────────────────────────────────
STATUS_TEXT = {
    "typed": "became typed values", "ordinal": "kept: ordinal term (제3자, 제1심, 5급)",
    "index": "kept and flagged: trailing number without unit (사유2, 형법298)",
    "unparsed": "kept and flagged: digits not understood", "ref_unresolved": "kept and flagged: reference does not resolve to an existing unit",
    "ref_other_law": "kept and flagged: the statute text cites the article only for another statute",
    "ref_unchecked": "kept: reference not checked (no unit list)",
    "kept_kind": "kept: def / delegated / measure symbol"}


def write_report(rd: Path, a, counts: Counter, names: dict, ground: Counter, sanc: Counter, comp: list,
                 sample: list, labels: dict, errors: dict) -> str:
    uses = sum(counts[k] for k in STATUS_TEXT)
    out = ["# Quantities in existing sym answers (N1.1)", "",
           f"Input: `{a.sym}` (answers only read). Groups emitted: {a.n_groups - len(errors)} of {a.n_groups}.", "",
           "## Uses of symbol names with digits", "", "| status | uses | share | distinct names |", "|---|---:|---:|---:|"]
    for k, text in STATUS_TEXT.items():
        out.append(f"| {text} | {counts[k]:,} | {100 * counts[k] / max(1, uses):.1f}% | {len(names.get(k, ())):,} |")
    out += ["", "Typed uses by meaning: " + ", ".join(f"{k[6:]} {counts[k]:,}" for k in sorted(counts)
                                                      if k.startswith("typed_")), "",
            "## Values against the statute text", "",
            "A use is grounded when each of its non-reference values (number and unit, with or without the comparison "
            "word) occurs in the article the norm comes from. References are checked to exist when they are made.", "",
            "| check | uses |", "|---|---:|"] + [f"| {k} | {v:,} |" for k, v in ground.most_common()]
    out += ["", "## Sanction ceilings (rule records) against the model's won caps", "", "| status | sanctions |",
            "|---|---:|"] + [f"| {k} | {v:,} |" for k, v in sanc.most_common()]
    if sample:
        judged = [labels[s["key"]] for s in sample if s["key"] in labels]
        ok = sum(1 for j in judged if j["verdict"] == "correct")
        out += ["", f"## Seeded sample (seed {a.seed}, {len(sample)} typed uses)", "",
                f"Judged {len(judged)}; correct {ok}; precision {100 * ok / max(1, len(judged)):.1f}%"
                + (f" (labels: `{a.labels}`)" if judged else " (no labels yet: see sample.md)")]
        if judged:
            misread = sum(1 for j in judged if j["verdict"] == "wrong")
            out += ["", f"Verdicts: {dict(Counter(j['verdict'] for j in judged))}. `wrong` = the value differs from "
                    f"what the name says (a parser error: {misread}); `not_in_source` / `unclear` = read as the name "
                    "says, but the statute unit does not state it (a model error the value now makes visible)."]
        bad = [(s, labels[s["key"]]) for s in sample if s["key"] in labels and labels[s["key"]]["verdict"] != "correct"]
        for s, j in bad:
            out.append(f"- {s['name']} @ {s['src']}: {j['verdict']} — {j.get('note', '')}")
    if comp:
        out += ["", "## Lean elaboration (lean --json against lean/.lake/build)", "",
                "| group | with values | errors | on value lines | without values (baseline) | errors |", "|---|---|---:|---:|---|---:|"]
        by = defaultdict(dict)
        for c in comp:
            by[c["file"].split(".")[0]]["base" if ".base." in c["file"] else "q"] = c
        for g, d in sorted(by.items()):
            q, b = d.get("q", {}), d.get("base", {})
            out.append(f"| {g} | {q.get('status')} | {q.get('errors')} | {q.get('quantity_line_errors')} | "
                       f"{b.get('status')} | {b.get('errors')} |")
    if errors:
        out += ["", f"## Groups the emitter rejected ({len(errors)})", ""] + [f"- {g}: {e}" for g, e in sorted(errors.items())[:30]]
    text = "\n".join(out) + "\n"
    (rd / "report.md").write_text(text, encoding="utf-8")
    return text


def main(argv: list[str] | None = None) -> int:
    ws = runs.workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sym", required=True, type=Path, help="sym run directory with answers.jsonl")
    ap.add_argument("--out", type=Path, default=ws / "lawlean" / "out", help="pipeline out the answers were made from")
    ap.add_argument("--sanctions", type=Path, help="sanctions.jsonl of an extract_rules run (rule ceilings)")
    ap.add_argument("--lean-dir", type=Path, default=ROOT / "lean", help="built Lake project (lake build Lawlean.Sym)")
    ap.add_argument("--compile", action="store_true", help="elaborate PIPA and --sample-laws other groups")
    ap.add_argument("--sample-laws", type=int, default=20)
    ap.add_argument("--max-lean-kb", type=int, default=400, help="skip larger groups in the compile sample")
    ap.add_argument("--sample", type=int, default=50)
    ap.add_argument("--seed", type=int, default=20261213)
    ap.add_argument("--labels", type=Path, default=ROOT / "lawlean" / "lean" / "labels" / "quantities.jsonl")
    ap.add_argument("--runs", type=Path, default=ws / "out" / "runs")
    ap.add_argument("--to", type=Path, help="write into this directory instead of a new run directory")
    ap.add_argument("--workers", type=int, default=min(6, os.cpu_count() or 1))
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--no-tui", action="store_true")
    a = ap.parse_args(argv)
    if a.sanctions and a.sanctions.is_dir():                   # an extract_rules run
        a.sanctions = runfiles.find_file(a.sanctions, "sanctions.jsonl")
    rd = a.to or runs.new_run_dir(a.runs, "quantities")
    rd.mkdir(parents=True, exist_ok=True)
    laws_path, units_path = a.out / "laws.jsonl", a.out / "units.jsonl"
    os.environ["LAWLEAN_LAWS"] = str(laws_path)
    with dash.Dash("quantities", tui=not a.no_tui, workers=a.workers) as view:
        try:
            view.phase("read sym answers")
            docs = load_state(a.sym, a.out)
            a.n_groups = len(docs)
            view.log(f"{len(docs):,} law groups")
            view.phase("unit ids")
            srcs = {g: item_srcs(d) for g, d in docs.items()}
            uids, unit_text = scan_uids(units_path, set().union(*srcs.values()) if srcs else set())
            gtexts = {g: {s: unit_text[s] for s in ss if unit_text.get(s)} for g, ss in srcs.items()}
            pk = rd / "uids.pickle"
            pk.write_bytes(pickle.dumps(uids))
            view.log(f"{len(uids):,} units")
            ceilings = QT.load_ceilings(a.sanctions) if a.sanctions else {}
            view.log(f"rule ceilings for {len(ceilings):,} units")
            rng = random.Random(a.seed)
            lean_dir = rd / "lean"
            lean_dir.mkdir(exist_ok=True)
            view.phase("emit with values", len(docs))
            tasks = [(g, (g, docs[g], None, gtexts[g])) for g in sorted(docs, key=lambda g: -len(docs[g]["norms"]))]
            res = view.map(emit_group, tasks, initializer=_init, initargs=(str(pk), ceilings, str(laws_path)))
            counts, names, errors, all_uses, sanctions = Counter(), defaultdict(set), {}, [], []
            for r in res:
                if r.get("error"):
                    errors[r["group"]] = r["error"]
                    continue
                counts.update(r["counts"])
                for u in r["uses"]:
                    u["group"] = r["group"]
                    names[u["status"]].add(u["name"])
                all_uses += r["uses"]
                sanctions += [{**s, "group": r["group"]} for s in r["sanctions"]]
            view.log(f"uses with digits {len(all_uses):,}; typed {counts['typed']:,}; errors {len(errors)}")
            view.phase("statute text of the articles")
            typed = [u for u in all_uses if u["status"] == "typed"]
            texts = article_texts(units_path, {article(u["src"] or "") for u in typed})
            cache, ground = {}, Counter()
            for u in typed:
                u["grounded"] = grounded(u, texts, cache)
                ground[u["grounded"]] += 1
            sanc = Counter(s["status"] for s in sanctions)
            view.phase("sample")
            pool = sorted({(u["name"], u["src"] or ""): u for u in typed}.items())
            sample = []
            for (nm, src), u in rng.sample(pool, min(a.sample, len(pool))):
                sample.append({"key": f"{nm}@{src}", "name": nm, "src": src, "group": u["group"], "stem": u["stem"],
                               "values": u["values"], "shown": [QT.show(v) for v in u["values"]], "how": u["how"],
                               "grounded": u["grounded"], "excerpt": excerpt(texts.get(article(src), ""), u)})
            labels = {}
            if a.labels and a.labels.exists():
                labels = {j["key"]: j for j in map(json.loads, a.labels.read_text(encoding="utf-8").splitlines()) if j}
            comp = []
            if a.compile:
                has = sorted({u["group"] for u in typed} - set(errors) - {PIPA})
                pick = [PIPA] + rng.sample(has, min(a.sample_laws * 3, len(has)))
                view.phase("write Lean of the compile sample", len(pick))
                view.map(emit_group, [(g, (g, docs[g], str(lean_dir), gtexts[g])) for g in pick], initializer=_init,
                         initargs=(str(pk), ceilings, str(laws_path)))
                chosen = [PIPA] + [g for g in pick[1:] if (lean_dir / f"{g}.lean").exists()
                                   and (lean_dir / f"{g}.lean").stat().st_size <= a.max_lean_kb * 1024][:a.sample_laws]
                for g in set(pick) - set(chosen):
                    for suffix in (".lean", ".base.lean"):
                        (lean_dir / f"{g}{suffix}").unlink(missing_ok=True)
                lean, env = lean_env(a.lean_dir)
                files = [str(lean_dir / f"{g}{s}") for g in chosen for s in (".lean", ".base.lean")]
                view.phase("elaborate Lean", len(files))
                comp = view.map(compile_one, [(Path(f).name, (lean, env, f, a.timeout)) for f in files])
            view.phase("write")
            outputs = []
            with gzip.open(rd / "uses.jsonl.gz", "wt", encoding="utf-8") as fh:
                for u in all_uses:
                    fh.write(json.dumps(u, ensure_ascii=False) + "\n")
            outputs.append(rd / "uses.jsonl.gz")
            for name, rows in (("sanctions.jsonl", sanctions), ("sample.jsonl", sample), ("compile.jsonl", comp)):
                if rows:
                    (rd / name).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
                    outputs.append(rd / name)
            md = [f"# Sample for judgement (seed {a.seed})", "",
                  "Judge each value against the statute sentence: correct when the value (number, unit, comparison) "
                  "is what the name says and the statute states it.", ""]
            for i, s in enumerate(sample, 1):
                md.append(f"{i}. `{s['name']}` @ {s['src']} → {s['stem']} with {'; '.join(s['shown'])} ({s['how']}, "
                          f"{s['grounded']})  \n   {s['excerpt']}")
            (rd / "sample.md").write_text("\n".join(md) + "\n", encoding="utf-8")
            outputs.append(rd / "sample.md")
            unparsed = Counter(u["name"] for u in all_uses if u["status"] in ("unparsed", "index", "ref_unresolved"))
            cj = {"groups": a.n_groups, "group_errors": len(errors), "uses": dict(counts),
                  "distinct_names": {k: len(v) for k, v in names.items()}, "grounding": dict(ground),
                  "ceilings": dict(sanc), "top_flagged": unparsed.most_common(60)}
            (rd / "counts.json").write_text(json.dumps(cj, ensure_ascii=False, indent=1), encoding="utf-8")
            outputs.append(rd / "counts.json")
            outputs += sorted(lean_dir.glob("*.lean"))
            text = write_report(rd, a, counts, names, ground, sanc, comp, sample, labels, errors)
            outputs.append(rd / "report.md")
            pk.unlink(missing_ok=True)
            inputs = [{"file": str(p).replace(str(ws), "<W>"), "sha256": runs.sha256(p)}
                      for p in [a.sym / "answers.jsonl", laws_path, units_path, a.out / "law_nodes.csv", PIPA_LEX]
                      + ([a.sanctions] if a.sanctions else []) + ([a.labels] if a.labels and a.labels.exists() else [])]
            runs.write_manifest(rd, "quantities", params={
                "argv": [x.replace(str(ws), "<W>") for x in (argv if argv is not None else sys.argv[1:])],
                "seed": a.seed, "workers": a.workers, "profile": "local", "lean_toolchain":
                (a.lean_dir / "lean-toolchain").read_text().strip() if (a.lean_dir / "lean-toolchain").exists() else None,
                "note": "no model call; sym answers re-emitted by lawlean.lean.symir with lawlean.lean.quantity"},
                inputs=inputs, outputs=outputs)
            view.log("done")
        except (dash.Stopped, KeyboardInterrupt):
            view.log("stopped; the run directory is incomplete (no manifest)")
            return 130
    print(text)
    print(rd)
    return 0


if __name__ == "__main__":
    sys.exit(main())
