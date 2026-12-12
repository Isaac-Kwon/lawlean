"""Write the export tree (export.md) from the input runs."""
from __future__ import annotations

import csv
import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.export import lean, sym
from lawlean.export.serial import (MAX_BYTES, ExportError, json_doc, json_line, tsv_line, uid_key, write_bytes,
                                   write_lines)
from lawlean.export.sources import Run, pins, sym_docs

UNIT_KEYS = ("uid", "parent", "kind", "label_ko", "title", "text", "deleted", "tags", "path")
EDGE_KEYS = ("src", "kind", "surface", "via", "dst", "dst_law", "dst_missing", "law_name", "to", "candidates",
             "ambiguous", "range_end", "negated", "table", "form", "extra")
HEADERS = {
    "laws": "law_uid law_id mst title kind ministries status promulgated effective issued parent_uid n_articles "
            "has_sym has_lean",
    "terms": "term_id term law_uid defined_in form scope n_uses",
    "term_uses": "term_id src",
    "symbols": "group name kind arity src n_articles",
    "symbol_uses": "name article owner",
    "edges_summary": "src_law dst_law kind count",
}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def law_of(uid: str) -> str:
    return uid.partition(".")[0]


def _header(name: str) -> str:
    return tsv_line(HEADERS[name].split())


def _date(value) -> str | None:
    value = str(value or "")
    return value if DATE.match(value) else None


def _jsonl(path: Path):
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def _existing_laws(dest: Path) -> set[str]:
    laws = dest / "laws"
    return {p.name for p in laws.iterdir() if (p / "meta.json").is_file()} if laws.is_dir() else set()


def export(dest: Path, roles: dict[str, Run], selected: list[str] | None, commit: str,
           max_bytes: int = MAX_BYTES, log=lambda msg: None) -> dict:
    enum, graph, symrun = roles["enumerate"], roles["graph"], roles.get("sym")
    all_laws = {}
    for row in _jsonl(enum.path / "laws.jsonl"):
        all_laws[row["uid"]] = row

    previous = json.loads((dest / "export.json").read_text(encoding="utf-8")) if (dest / "export.json").is_file() \
        else None
    existing = _existing_laws(dest)
    partial = bool(selected) and previous is not None
    if selected:
        unknown = sorted(set(selected) - set(all_laws))
        if unknown:
            raise ExportError(f"unknown law uid: {', '.join(unknown)}")
    if partial:
        have = {r["run_id"] for r in previous["source_runs"]}
        missing = sorted({enum.run_id, graph.run_id} - have)
        if missing:
            raise ExportError("partial export needs the same enumerate and graph runs as the existing tree "
                              f"(new: {', '.join(missing)}); run a full export (no --law)")
    write = sorted(set(selected)) if selected else sorted(all_laws)
    present = sorted((existing if partial else set()) | set(write))
    other = sorted({u[0] for u in present} - {"L"})
    if other:
        raise ExportError(f"corpora {', '.join(other)} need per-corpus indexes, which are not implemented yet")
    present_set, write_set = set(present), set(write)

    with (graph.path / "law_nodes.csv").open(encoding="utf-8") as fh:
        parents = {r["id"]: r.get("parent") or "" for r in csv.DictReader(fh)}

    def group_of(law: str) -> str:
        return parents.get(law) or law

    # ---- sym rows (a group's vocabulary spans its member laws) ----
    rows: dict[str, dict[str, dict]] = {}
    gvocab: dict[str, dict] = {}
    lean_docs: dict[str, dict] = {}
    by_group: dict[str, list] = defaultdict(list)
    from_docs = False
    if symrun:
        from_docs = not (symrun.path / "answers.jsonl").is_file()
        if from_docs:
            rows, lean_docs = sym.read_docs(sym_docs(symrun.path), set(all_laws))
        else:
            rows = sym.read_answers(symrun.path / "answers.jsonl", set(all_laws))
        for law, arts in rows.items():
            by_group[group_of(law)] += [r for r in arts.values() if r.get("ok")]
        gvocab = {g: sym.group_vocab(rs) for g, rs in by_group.items()}
        if not from_docs:
            for g, rs in by_group.items():
                parts = [r.get("part") or {} for r in sorted(rs, key=lambda r: uid_key(r["key"]))]
                lean_docs[g] = {"law": g, "vocab": list(gvocab[g].values()),
                                **{k: [x for p in parts for x in p.get(k) or []]
                                   for k in ("norms", "sanctions", "deemings")}}
    # Lean files live in the group law's directory, so only groups whose law is in the tree count
    wanted = {g: d for g, d in lean_docs.items() if by_group.get(g) and g in present_set}
    if wanted:
        log("generating Lean")
    lean_results = lean.generate(wanted, {law for law in rows if group_of(law) in wanted} | set(wanted),
                                 enum.path, not from_docs, log)

    # ---- edges ----
    log("reading edges")
    refs_out: dict[str, list] = defaultdict(list)
    refs_in: dict[str, list] = defaultdict(list)
    summary: Counter = Counter()
    for e in _jsonl(graph.path / "edges.jsonl"):
        src_law = law_of(e["src"])
        dst_law = e.get("dst_law") or (law_of(e["dst"]) if e.get("dst") else None)
        out, inn = src_law in write_set, dst_law in write_set
        if dst_law and (src_law in present_set or dst_law in present_set):
            summary[src_law, dst_law, e["kind"]] += 1
        if not (out or inn):
            continue
        # a citation of a law outside the corpus has "dst": null; the schema wants the key absent then
        rec = {k: e[k] for k in EDGE_KEYS if k in e and not (k == "dst" and e[k] is None)}
        key = (uid_key(e["src"]), e["kind"], e.get("dst") or e.get("dst_law") or "", e.get("surface", ""))
        item = (key, json_line(rec))
        if out:
            refs_out[src_law].append(item)
        if inn:
            refs_in[dst_law].append(item)

    # ---- terms ----
    log("reading terms")
    terms = {t["id"]: t for t in _jsonl(graph.path / "terms.jsonl") if t["law_uid"] in present_set}
    term_uses: dict[str, set] = defaultdict(set)
    n_uses: Counter = Counter()
    seen = set()
    for u in _jsonl(graph.path / "term_uses.jsonl"):
        t = terms.get(u["term_id"])
        if t and (u["term_id"], u["src"]) not in seen:
            seen.add((u["term_id"], u["src"]))
            term_uses[t["law_uid"]].add((u["term_id"], u["src"]))
            n_uses[u["term_id"]] += 1

    # ---- source run list ----
    used = [enum, graph] + ([symrun] if symrun and rows else [])
    law_runs = {(r.stage, r.run_id) for r in used}
    refs = lambda pairs: [{"run_id": i, "stage": s} for s, i in sorted(pairs)]  # noqa: E731

    pin = pins()

    # ---- per-law files (units.jsonl is grouped by law) ----
    log("writing law directories")
    units_count: dict[str, int] = {}
    written_laws: set[str] = set()

    def flush(law: str, units: list[dict]) -> None:
        if law in written_laws:
            raise ExportError(f"units of {law} are not contiguous in units.jsonl")
        written_laws.add(law)
        row = all_laws[law]
        units.sort(key=lambda u: uid_key(u["uid"]))
        arts = rows.get(law, {})
        parsed = json.loads((enum.path / "parsed" / f"{law}.json").read_text(encoding="utf-8"))
        records = []
        if arts:
            by_uid = {f"{law}.A{a['num']}" + (f"_{a['branch']}" if a.get("branch") else ""): a
                      for a in parsed["articles"]}
            for key in sorted(arts, key=uid_key):
                records.append(sym.record(arts[key], symrun.run_id,
                                          sym.spans(by_uid[key], law) if key in by_uid else []))
        vocab = sym.vocab_for_law(records, gvocab.get(group_of(law), {})) if records else []

        base = f"laws/{law}"
        group = group_of(law)
        # a partial export that leaves the group law alone can only point at Lean that is already there
        has_lean = group in lean_results and (group in write_set
                                              or (dest / f"laws/{group}/lean/pure.lean").is_file())
        has_lean = has_lean and (law == group or bool(records))
        shutil.rmtree(dest / base, ignore_errors=True)
        lines = lambda name, items: write_lines(dest, f"{base}/{name}.jsonl", items, max_bytes=max_bytes)  # noqa: E731
        files = {
            "units": lines("units", [json_line({k: u.get(k) for k in UNIT_KEYS}) for u in units]),
            "refs_out": lines("refs_out", [s for _, s in sorted(refs_out.get(law, []))]),
            "refs_in": lines("refs_in", [s for _, s in sorted(refs_in.get(law, []))]),
            "sym": lines("sym", [json_line(r) for r in records]) if records else [],
            "vocab": lines("vocab", [json_line(v) for v in vocab]) if records else [],
        }
        files.update({k: [] for k in lean.NAMES})
        if has_lean:
            files.update(lean.write(dest, lean_results[group], max_bytes) if law == group else lean.paths(group))
        n_art = sum(u["kind"] == "article" for u in units)
        units_count[law] = len(units)
        runs = set(law_runs if records or has_lean else {(r.stage, r.run_id) for r in (enum, graph)})
        if records:
            runs |= {("13_sym_run", r["run_id"]) for r in records if r["run_id"] != symrun.run_id}
        source = row["file"].replace("\\", "/")
        write_bytes(dest, f"{base}/meta.json", json_doc({
            "schema": "lawlean.law/v1", "law_uid": law, "law_id": str(row["law_id"]),
            "mst": int(row["mst"]) if row.get("mst") is not None else None,
            "title": row["title"], "kind": row.get("kind") or "",
            "ministries": list(row.get("ministries") or []), "status": row.get("status"),
            "promulgated": _date(row.get("promulgated")), "effective": _date(row.get("effective")),
            "issued": None, "parent_uid": row.get("parent_uid"),
            "sym_group": group if records or has_lean else None,
            "source": {"corpus": "legalize-kr", "commit": pin["legalize-kr"], "file": source},
            "source_runs": refs(runs), "divisions": parsed.get("divisions") or [], "files": files,
            "counts": {"articles": n_art, "units": len(units), "sym_articles": len(records),
                       "refs_out": len(refs_out.get(law, [])), "refs_in": len(refs_in.get(law, []))},
        }))

    law, units = None, []
    for u in _jsonl(enum.path / "units.jsonl"):
        owner = u["law_uid"]
        if owner not in write_set:
            continue
        if owner != law:
            if law:
                flush(law, units)
            law, units = owner, []
        units.append(u)
    if law:
        flush(law, units)
    for law in write:
        if law not in written_laws:
            flush(law, [])

    for gone in sorted(existing - present_set):
        shutil.rmtree(dest / "laws" / gone)

    # ---- indexes, from the source runs plus the law directories on disk ----
    log("writing indexes")
    shutil.rmtree(dest / "index", ignore_errors=True)
    metas = {u: json.loads((dest / "laws" / u / "meta.json").read_text(encoding="utf-8")) for u in present}
    indexes: dict[str, list[str]] = {}

    def index(name: str, rel: str, items: list[list]) -> list[str]:
        return write_lines(dest, rel, [tsv_line(i) for i in items], header=_header(name), max_bytes=max_bytes)

    indexes["laws"] = index("laws", "index/laws.tsv", [
        [u, m["law_id"], m["mst"], m["title"], m["kind"], m["ministries"], m["status"], m["promulgated"],
         m["effective"], m["issued"], m["parent_uid"], m["counts"]["articles"], bool(m["files"]["sym"]),
         bool(m["files"]["lean_pure"])] for u, m in sorted(metas.items())])
    indexes["terms"] = index("terms", "index/terms.tsv", [
        [i, t["term"], t["law_uid"], t.get("defined_in"), t.get("form"), t.get("scope"), n_uses[i]]
        for i, t in sorted(terms.items())])
    indexes["term_uses"] = []
    for owner in sorted(term_uses):
        indexes["term_uses"] += index("term_uses", f"index/term_uses/{owner}.tsv",
                                      [list(x) for x in sorted(term_uses[owner], key=lambda x: (x[0], uid_key(x[1])))])

    symbols: dict[tuple, dict] = {}
    symbol_uses: dict[str, set] = defaultdict(set)
    arts_of: dict[tuple, set] = defaultdict(set)
    for u, m in sorted(metas.items()):
        group = m["sym_group"]
        if not group:
            continue
        names = set()
        for rel in m["files"]["vocab"]:
            for v in _jsonl(dest / rel):
                symbols.setdefault((group, v["name"]), v)
                names.add(v["name"])
        for rel in m["files"]["sym"]:
            for r in _jsonl(dest / rel):
                for name, owners in sym.uses(r).items():
                    if name in names:
                        symbol_uses[group] |= {(name, r["article"], o) for o in owners}
                        arts_of[group, name].add(r["article"])
    indexes["symbols"] = index("symbols", "index/symbols.tsv", [
        [g, n, v["kind"], v["arity"], v["src"], len(arts_of[g, n])] for (g, n), v in sorted(symbols.items())])
    indexes["symbol_uses"] = []
    for group in sorted(symbol_uses):
        indexes["symbol_uses"] += index("symbol_uses", f"index/symbol_uses/{group}.tsv",
                                        [list(x) for x in sorted(symbol_uses[group])])
    indexes["edges_summary"] = index("edges_summary", "index/edges_summary.tsv",
                                     [[s, d, k, n] for (s, d, k), n in sorted(summary.items())])

    source_runs = {(r["stage"], r["run_id"]) for m in metas.values() for r in m["source_runs"]}
    source_runs |= {(r.stage, r.run_id) for r in (enum, graph)}
    counts = {"laws": len(metas), "units": sum(m["counts"]["units"] for m in metas.values()),
              "sym_articles": sum(m["counts"]["sym_articles"] for m in metas.values()), "terms": len(terms)}
    doc = {"schema": "lawlean.export/v1",
           "corpus_pins": [{"name": "legalize-kr", "commit": pin["legalize-kr"]}],
           "source_runs": refs(source_runs), "exporter": {"commit": commit},
           "max_file_bytes": max_bytes, "indexes": indexes, "counts": counts}
    write_bytes(dest, "export.json", json_doc(doc))
    return doc
