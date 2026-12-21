# SPDX-License-Identifier: Apache-2.0
"""TX0: inventory of the arithmetic phrase forms in the pilot law and its companions.

Counts, per form of vocab/tax_ops.tsv and per statute file, the units (paragraph, item, subitem) in which the
form occurs and the occurrences. Writes a seeded sample of sentences for an independent judge: the sample lists
what the rules found; the judge columns stay empty here (the implementing lane does not judge its own rules).
"""
from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

from . import ops, units

PILOT = [("소득세법", k) for k in units.KINDS]
COMPANIONS = [(law, k) for law in ("조세특례제한법", "국세기본법", "지방세법") for k in units.KINDS]


def run(cfg: dict, path_of, params: dict, progress) -> dict:
    root: Path = cfg["data"]
    forms = ops.load(cfg.get("table", ops.TABLE))
    thash = ops.table_hash(cfg.get("table", ops.TABLE))
    files = PILOT + (COMPANIONS if cfg.get("companions", True) else [])
    cov: dict[tuple, dict] = defaultdict(lambda: {"units": 0, "occurrences": 0})
    totals: dict[tuple, int] = {}
    hits_rows, sample_pool, control_pool = [], [], []
    progress({"phase": "reading", "done": 0, "total": len(files)})
    src_files = []
    for i, (law, kind) in enumerate(files):
        lf = units.load(root, law, kind)
        if lf is None:
            continue
        key = f"{law}/{kind}"
        totals[key] = len(lf.units)
        src_files.append({"law": law, "kind": kind, "law_id": lf.law_id, "mst": lf.mst, "effective": lf.effective, "status": lf.status})
        for u in lf.units:
            h = ops.match(u.text, forms)
            if u.level != "article" and "┌" in u.raw:
                h.update({k: v for k, v in ops.match(u.raw, [f for f in forms if f.id == "rate_table"]).items()})
            if h:
                for fid, n in h.items():
                    c = cov[(key, fid)]
                    c["units"] += 1
                    c["occurrences"] += n
                hits_rows.append({"uid": u.uid, "file": key, "label": u.label, "forms": h,
                                  "operations": ops.operations_of(h, forms), "status": u.status,
                                  "lineage": {"rule": ops.RULE, "rule_table_sha256": thash, "effective": u.effective}})
            for s in ops.sentences(u.text):
                sh = ops.match(s, forms)
                opn = ops.operations_of(sh, forms)
                if opn and law == "소득세법":
                    sample_pool.append((u.uid, key, s, sh, opn))
                elif not opn and law == "소득세법" and "금액" in s and len(s) > 25:
                    control_pool.append((u.uid, key, s, sh, opn))
        progress({"phase": "reading", "done": i + 1, "total": len(files)})
    rng = random.Random(cfg.get("seed", 20261219))
    # stratified: one sentence per operation first, then fill up; a few sentences the rules did not match
    by_op: dict[str, list] = defaultdict(list)
    for row in sample_pool:
        for o in row[4]:
            by_op[o].append(row)
    pick, seen = [], set()
    for o in sorted(by_op):
        cand = [r for r in by_op[o] if (r[0], r[2]) not in seen]
        if cand and len(pick) < cfg.get("sample_n", 20) - 4:
            r = rng.choice(cand)
            pick.append(r)
            seen.add((r[0], r[2]))
    rest = [r for r in sample_pool if (r[0], r[2]) not in seen]
    rng.shuffle(rest)
    while len(pick) < cfg.get("sample_n", 20) - 4 and rest:
        r = rest.pop()
        pick.append(r)
        seen.add((r[0], r[2]))
    rng.shuffle(control_pool)
    pick += control_pool[:cfg.get("sample_n", 20) - len(pick)]
    rng.shuffle(pick)
    with path_of("sample_for_judge.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.write("n\tuid\tfile\tsentence\tfound_operations\tjudge_operations\tjudge_note\n")
        for n, (uid, key, s, sh, opn) in enumerate(pick, 1):
            f.write(f"{n}\t{uid}\t{key}\t{s.replace(chr(9), ' ').replace(chr(10), ' ')}\t{','.join(opn) or '(none found)'}\t\t\n")
    with path_of("hits.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for r in hits_rows:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    keys = [f"{l}/{k}" for l, k in files if f"{l}/{k}" in totals]
    with path_of("coverage.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.write("form\toperation\tfile\tunits\toccurrences\tunits_in_file\n")
        for fm in forms:
            for key in keys:
                c = cov.get((key, fm.id), {"units": 0, "occurrences": 0})
                f.write(f"{fm.id}\t{fm.operation}\t{key}\t{c['units']}\t{c['occurrences']}\t{totals[key]}\n")
    pilot_keys = [f"{l}/{k}" for l, k in PILOT]
    summary = {"forms": len(forms), "files": keys, "units_total": sum(totals.values()), "hit_units": len(hits_rows),
               "sample": len(pick), "rule_table_sha256": thash,
               "pilot_by_form": {fm.id: {k: cov.get((k, fm.id), {"units": 0})["units"] for k in pilot_keys} for fm in forms}}
    (path_of("coverage.json")).write_text(json.dumps({"counts": summary, "sources": src_files, "rule": ops.RULE}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = ["# Tax operation-pattern inventory (TX0)", "", "Review candidates only; patterns are a rule table, not a judgement.", "",
             f"Rule table sha256 `{thash[:12]}`; files read: {', '.join(keys)}.", "",
             "Units that contain the form (pilot law 소득세법; occurrences in coverage.tsv):", "",
             "| form | operation | 법률 | 시행령 | 시행규칙 |", "|---|---|---:|---:|---:|"]
    for fm in forms:
        r = summary["pilot_by_form"][fm.id]
        lines.append(f"| {fm.id} | {fm.operation} | " + " | ".join(str(r.get(k, 0)) for k in pilot_keys) + " |")
    lines += ["", f"Sample for the independent judge: `sample_for_judge.tsv` ({len(pick)} sentences, seed {cfg.get('seed', 20261219)}); "
              "the judge columns are empty."]
    path_of("summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"counts": summary, "run_counts": {"unit": "row", "total": len(hits_rows)},
            "outputs": ["coverage.tsv", "coverage.json", "hits.jsonl", "sample_for_judge.tsv", "summary.md"],
            "artifacts": {}}


def fill_examples(root: Path, table: Path = ops.TABLE) -> int:
    """Write example_uid/example_source into the rule table: the first unit of the pilot law (법률, then 시행령, then
    시행규칙) in which the form occurs. Deterministic; used when the patterns change."""
    forms = ops.load(table)
    found: dict[str, tuple[str, str]] = {}
    for law, kind in PILOT:
        lf = units.load(root, law, kind)
        for u in lf.units:
            for f in forms:
                if f.id in found:
                    continue
                txt = u.raw if f.id == "rate_table" else u.text
                if f.rx.search(txt):
                    found[f.id] = (u.uid, kind)
    lines = table.read_text(encoding="utf-8").splitlines()
    head = lines[0].split("\t")
    out = [lines[0]]
    for line in lines[1:]:
        c = line.split("\t")
        c += [""] * (len(head) - len(c))
        r = dict(zip(head, c))
        r["example_uid"], r["example_source"] = found.get(r["id"], ("", ""))
        out.append("\t".join(r[h] for h in head))
    table.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    return len(found)
