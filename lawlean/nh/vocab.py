# SPDX-License-Identifier: Apache-2.0
"""FN8: shared vocabulary of the modules of a no-harness run, as a candidate list.

What it reads: the Lean modules of the run (types, constructors, Reading definitions, holder-like types) and the Korean
terms that docstrings quote (`"국민"`), each attached to the declaration the comment documents. What it writes: candidates
that two or more modules share, or that diverge (the same enumeration under two names, the same name with two constructor
sets, one Korean term named differently), each linked to the terms layer (`vocab/terms/terms.tsv`) when a quoted term is
a surface or lemma there. The terms seeds are only read: nothing here changes `vocab/`, the output is a proposal for the
owner's merge (a new-name diff against an earlier candidate list reports what is new since).

Candidate rows: id, kind (type | constructor | reading | holder | term), name, status (shared | divergent | single),
modules, lean (full names), constructors, term_ids (terms layer), ko (quoted terms), note.
"""
from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

from lawlean.nh import leanscan

HOLDER_NAME = re.compile(r"^(Person|Citizen|Role|Holder|Party|Office|Officer|Body|Organ|Institution|Actor|Subject|Class|Status|Standing)$")
QUOTED_KO = re.compile(r"[\"“「]([가-힣][가-힣 ·ㆍ]{0,14}[가-힣]|[가-힣])[\"”」]")
TYPE_KINDS = ("structure", "inductive", "class", "abbrev")
CORE_SKIP = {"Polity", "Model", "Toy", "Reading", "Bridges", "Constitution", "Links", "Whole"}


def tail(name: str) -> str:
    return name.split(".")[-1]


def ctors_by_type(sc: leanscan.Scan) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    code = sc.code
    for d in sc.decls:
        if d.kind != "inductive":
            continue
        end = len(code)
        for lm in re.finditer(r"\n(?=\S)", code[d.start + 9:]):
            end = d.start + 9 + lm.start()
            break
        names = []
        for ln in code[d.start:end].splitlines():
            if ln.lstrip().startswith("|"):
                names += [m.group(1) for m in re.finditer(r"\|[ \t]*([A-Za-z_][\w']*)", ln.split("deriving")[0])]
        out[d.full] = names
    return out


def load_terms(path: Path | None) -> dict[str, list[str]]:
    """surface/lemma -> term ids of the terms layer (read only)."""
    out: dict[str, list[str]] = defaultdict(list)
    if not path or not Path(path).is_file():
        return out
    with Path(path).open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            for s in (r.get("surface") or "").split("|") + [r.get("lemma") or ""]:
                s = s.strip()
                if s and r["term_id"] not in out[s]:
                    out[s].append(r["term_id"])
    return out


def extract(files: list[Path], run: Path) -> list[dict]:
    mods = []
    for f in files:
        label = f.relative_to(run).as_posix()
        sc = leanscan.scan(f.read_text(encoding="utf-8"), label)
        mods.append({"module": label, "scan": sc, "ctors": ctors_by_type(sc)})
    return mods


def candidates(mods: list[dict], terms: dict[str, list[str]]) -> list[dict]:
    rows: list[dict] = []
    types: dict[str, list[dict]] = defaultdict(list)
    readings: dict[str, list[dict]] = defaultdict(list)
    ctor_sets: dict[frozenset, list[dict]] = defaultdict(list)
    kos: dict[str, list[dict]] = defaultdict(list)
    for m in mods:
        sc = m["scan"]
        for d in sc.decls:
            if d.kind in TYPE_KINDS and d.parent is None:
                parts = d.full.split(".")
                if "Reading" in parts[:-1]:
                    readings[tail(d.name)].append({"module": m["module"], "full": d.full, "line": d.line})
                elif d.kind != "abbrev" or len(parts) <= 3:
                    types[tail(d.name)].append({"module": m["module"], "full": d.full, "line": d.line, "kind": d.kind,
                                                "ctors": m["ctors"].get(d.full, [])})
            elif d.kind in ("def",) and "Reading" in d.full.split(".")[:-1]:
                readings[tail(d.name)].append({"module": m["module"], "full": d.full, "line": d.line})
        for full, cs in m["ctors"].items():
            if len(cs) >= 2:
                ctor_sets[frozenset(cs)].append({"module": m["module"], "full": full})
        for c in sc.comments:
            if c.kind not in ("doc", "block") or not c.decl:
                continue
            for q in QUOTED_KO.finditer(c.text):
                kos[q.group(1)].append({"module": m["module"], "decl": c.decl, "line": c.line})
    n = 0

    def add(kind, name, status, mod_list, lean, ctors=(), ko=(), note=""):
        nonlocal n
        n += 1
        ids = []
        for k in ko:
            ids += [t for t in terms.get(k, []) if t not in ids]
        rows.append({"id": f"V{n:04d}", "kind": kind, "name": name, "status": status, "modules": sorted(set(mod_list)),
                     "count": len(set(mod_list)), "lean": sorted(set(lean)), "constructors": sorted(ctors), "term_ids": ids,
                     "ko": list(ko), "note": note})

    for name, occ in sorted(types.items()):
        mods_of = [o["module"] for o in occ]
        holder = bool(HOLDER_NAME.match(name))
        if len(set(mods_of)) >= 2 and name not in CORE_SKIP:
            sets = {tuple(sorted(o["ctors"])) for o in occ if o["ctors"]}
            status = "divergent" if len(sets) > 1 else "shared"
            note = "same type name with different constructor sets" if status == "divergent" else "declared in several modules"
            add("holder" if holder else "type", name, status, mods_of, [o["full"] for o in occ],
                sorted({c for o in occ for c in o["ctors"]}), note=note)
        elif holder and name not in CORE_SKIP:
            add("holder", name, "single", mods_of, [o["full"] for o in occ], sorted({c for o in occ for c in o["ctors"]}))
    for cs, occ in sorted(ctor_sets.items(), key=lambda kv: sorted(kv[0])):
        names = {tail(o["full"]) for o in occ}
        if len(names) >= 2 and len({o["module"] for o in occ}) >= 2:
            add("type", "/".join(sorted(names)), "divergent", [o["module"] for o in occ], [o["full"] for o in occ], cs,
                note="one enumeration under several type names")
    seen_ctor: dict[str, set] = defaultdict(set)
    ctor_types: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for m in mods:
        for full, cs in m["ctors"].items():
            for c in cs:
                seen_ctor[c].add(m["module"])
                ctor_types[c].append((m["module"], full))
    for c, ms in sorted(seen_ctor.items()):
        tys = {tail(f) for _, f in ctor_types[c]}
        if len(ms) >= 2 and len(tys) >= 2:
            add("constructor", c, "divergent", list(ms), [f"{f}.{c}" for _, f in ctor_types[c]],
                note="constructor name used by different types: " + ", ".join(sorted(tys)))
    for name, occ in sorted(readings.items()):
        mods_of = [o["module"] for o in occ]
        if len(set(mods_of)) >= 2:
            add("reading", name, "shared", mods_of, [o["full"] for o in occ], note="same Reading definition name in several modules")
    for ko, occ in sorted(kos.items()):
        mods_of = [o["module"] for o in occ]
        decls = {o["decl"] for o in occ}
        if len(set(mods_of)) == 1 and terms.get(ko):
            add("term", ko, "single", mods_of, decls, ko=[ko], note="quoted term of the terms layer, documented in one module")
        elif len(set(mods_of)) >= 2:
            tails = {tail(d) for d in decls}
            add("term", ko, "divergent" if len(tails) > 1 else "shared", mods_of, decls, ko=[ko],
                note=("quoted term documents differently named declarations" if len(tails) > 1 else "quoted term documents the same declaration name")
                + ("" if terms.get(ko) else "; not a surface or lemma of the terms layer"))
    return rows


def new_names(rows: list[dict], earlier: list[dict]) -> list[dict]:
    seen = {(r["kind"], r["name"]) for r in earlier}
    return [r for r in rows if (r["kind"], r["name"]) not in seen]


def tsv(rows: list[dict]) -> str:
    head = ["id", "kind", "name", "status", "count", "modules", "term_ids", "ko", "note"]
    lines = ["\t".join(head)]
    for r in rows:
        lines.append("\t".join(["|".join(map(str, r[h])) if isinstance(r[h], list) else str(r[h]) for h in head]))
    return "\n".join(lines) + "\n"


def summarise(rows: list[dict], mods: list[dict]) -> dict:
    by: dict[str, int] = defaultdict(int)
    for r in rows:
        by[f"{r['kind']}:{r['status']}"] += 1
    return {"modules": len(mods), "candidates": len(rows), "by_kind_status": dict(sorted(by.items())),
            "with_term_id": sum(1 for r in rows if r["term_ids"]),
            "terms_not_in_layer": sum(1 for r in rows if r["kind"] == "term" and not r["term_ids"])}


def render(rows: list[dict], summ: dict, title: str, new: list[dict] | None = None) -> str:
    out = [f"# {title}", "", "Shared vocabulary candidates of a no-harness run (FN8). A proposal for the owner's merge; "
           "`vocab/terms` is not changed.", "", f"{summ['modules']} modules, {summ['candidates']} candidates "
           f"({summ['with_term_id']} linked to the terms layer).", "", "| kind:status | n |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in summ["by_kind_status"].items()] + [""]
    for kind in ("holder", "type", "constructor", "reading", "term"):
        sub = [r for r in rows if r["kind"] == kind]
        if not sub:
            continue
        out += [f"## {kind} ({len(sub)})", ""]
        for r in sub[:80]:
            ids = f" terms: {', '.join(r['term_ids'])}" if r["term_ids"] else ""
            out.append(f"- `{r['name']}` ({r['status']}, {r['count']} modules: {', '.join(Path(x).stem for x in r['modules'])}){ids}"
                       + (f" - {r['note']}" if r["note"] else ""))
        if len(sub) > 80:
            out.append(f"- ... {len(sub) - 80} more in vocab_candidates.jsonl")
        out.append("")
    if new is not None:
        out += [f"## New since the earlier list ({len(new)})", ""] + [f"- {r['kind']} `{r['name']}`" for r in new[:80]] + [""]
    return "\n".join(out) + "\n"
