# SPDX-License-Identifier: Apache-2.0
"""lawlean-cli lean to-korean: a Korean reading of Lean files (norms, definitions, sanctions, deemings), model-free.

  --lean FILE [FILE …] | --law UID     Lean files, or the files of lean/Lawlean that cite the law UID (e.g. L011357)
  --conversion conversion.json         for a pure.lean input (ASCII identifiers back to the Korean terms)
  --lexicon FILE                       JSON object {predicate name: Korean word} used for the readings (default: the names as they are)
  --mode norms | declarations          norms: one reading per norm with the recall figures against the statute
                                       declarations: every declaration with source text, Lean name and Korean reading
  --format md | jsonl | tsv   --out DIR   (default: out/runs/<run_id>, with manifest.json)
Findings are review candidates: the reading repeats what the Lean says, also where the Lean is wrong.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from lawlean.leangen import backtranslate as B
from lawlean.leangen.emit import table, to_korean
from lawlean.leangen.header import ROOT

from . import reading as R

TSV = ("file", "name", "kind", "src", "source_text", "reading_ko", "unreadable")


def find_law(uid: str) -> list[Path]:
    key = f'"{uid}.'
    return sorted(p for p in (ROOT / "lean" / "Lawlean").rglob("*.lean") if key in p.read_text(encoding="utf-8", errors="replace")
                  or f'"{uid}"' in p.read_text(encoding="utf-8", errors="replace"))


def load_text(path: Path, conversion: dict | None) -> str:
    text = path.read_text(encoding="utf-8")
    return to_korean(text, table(conversion)) if conversion else text


def render(rows: list[dict], fmt: str) -> str:
    if fmt == "jsonl":
        return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    if fmt == "tsv":
        cell = lambda v: " ".join(str(v if not isinstance(v, list) else "; ".join(v)).split())
        return "\n".join("\t".join(TSV) if i < 0 else "\t".join(cell(r.get(k, "")) for k in TSV)
                         for i, r in enumerate([{}] + rows, -1)) + "\n"
    out, cur = ["# Lean to Korean reading", "", "Review candidates, not verdicts: the reading repeats what the Lean says.", ""], None
    for r in rows:
        if r["file"] != cur:
            cur = r["file"]
            out += [f"## {cur}", ""]
        out += [f"### {r['name']} ({r['kind']})", ""]
        if r.get("src"):
            out.append(f"- source: {r['src']}")
        if r.get("source_text"):
            out.append(f"- source text: {r['source_text']}")
        out.append(f"- Lean: `{r['name']}`")
        out.append(f"- Korean: {r['reading_ko'] or '(unreadable)'}")
        if r["unreadable"]:
            out.append(f"- unreadable: {'; '.join(r['unreadable'])}")
        out.append("")
    return "\n".join(out)


def main(argv=None) -> int:
    from lawlean.leangen.runmeta import Run, write_text
    from lawlean.leangen.source import load_units, units_path
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lean", nargs="+", default=[])
    ap.add_argument("--law")
    ap.add_argument("--conversion")
    ap.add_argument("--lexicon")
    ap.add_argument("--mode", choices=("norms", "declarations"), default="declarations")
    ap.add_argument("--format", choices=("md", "jsonl", "tsv"), default="md")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    files = [Path(p) for p in a.lean] + (find_law(a.law) if a.law else [])
    if not files:
        print("give --lean FILE… or --law UID (no Lean file found)", file=sys.stderr)
        return 2
    conversion = json.loads(Path(a.conversion).read_text(encoding="utf-8")) if a.conversion else None
    lexicon = json.loads(Path(a.lexicon).read_text(encoding="utf-8")) if a.lexicon else None
    if lexicon is not None and not (isinstance(lexicon, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in lexicon.items())):
        print("--lexicon must be a JSON object of name -> Korean word", file=sys.stderr)
        return 2
    have_units = bool(units_path())
    run = Run("lean_to_korean", a.out)
    rows: list[dict] = []
    for n, p in enumerate(files, 1):
        print(f"[{n}/{len(files)}] {p.name}", file=sys.stderr, flush=True)
        text = load_text(p, conversion)
        if a.mode == "norms":
            if not have_units:
                print("no units.jsonl (set LAWLEAN_UNITS); norms mode needs it", file=sys.stderr)
                return 2
            units = load_units(sorted({m["src"].split(".")[0] for m in B.parse_lean(text)}))
            norms = {n["name"]: n for n in B.parse_lean(text)}
            for c in B.compare_file(p, conversion, units):
                if lexicon:     # recall stays against the plain names; the reading text uses the lexicon
                    bt = B.back_translate(norms[c["norm"]], lexicon)
                    c = {**c, "back": bt["text"], "unreadable": bt["unreadable"]}
                rows.append({"file": p.name, "name": c["norm"], "kind": "norm", "src": c["src"], "source_text": "",
                             "reading_ko": c["back"], "unreadable": c["unreadable"], "recall": c["recall"],
                             "missing_objects": c["missing_objects"]})
        else:
            units = load_units(sorted({u.split(".")[0] for u in __import__("re").findall(r'"(L\d+\.[^"]*)"', text)})) if have_units else None
            rows += [{"file": p.name, **r} for r in R.read_declarations(text, units, lexicon)]
    ext = {"md": "md", "jsonl": "jsonl", "tsv": "tsv"}[a.format]
    outputs = [(write_text(run.dir / f"reading.{ext}", render(rows, a.format)), "reading")]
    run.finish(files + ([Path(a.lexicon)] if a.lexicon else []) + ([units_path()] if have_units else []), outputs,
               {"mode": a.mode, "format": a.format, "conversion": a.conversion, "lexicon": a.lexicon, "law": a.law},
               {"unit": "declaration", "total": len(rows), "ok": sum(r["kind"] != "unreadable" for r in rows)})
    print(run.dir)
    return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
