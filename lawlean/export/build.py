# SPDX-License-Identifier: Apache-2.0
"""Write the export tree (export.md) from the input runs."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from lawlean.export import align, lean, leantree, provenance, sym, textref
from lawlean.export.extras import Extras
from lawlean.export.serial import (MAX_BYTES, ExportError, json_doc, json_line, tsv_line, uid_key, write_bytes,
                                   write_lines)
from lawlean.export.sources import ROOT, Run, corpus_dir, corpus_lock, pins, sym_docs
from lawlean.corpus.parents import load_laws

SCHEMA = "lawlean.export/v2"
# No statute text and nothing derivable: `surface` becomes `span`, `law_name` is kept only for unresolved laws.
EDGE_KEYS = ("src", "kind", "via", "dst", "dst_law", "dst_missing", "law_name", "to", "candidates",
             "ambiguous", "range_end", "negated", "table", "form", "extra")
FORKS = "Isaac-Kwon"  # public forks of the corpora, tagged lawlean-pin-YYYYMMDD
HEADERS = {
    "laws": "law_uid law_id mst title kind ministries status promulgated effective issued parent_uid n_articles "
            "has_sym has_lean",
    "terms": "term law_uid defined_in form scope n_uses",
    "term_uses": "term src",
    "symbols": "group name kind arity src n_articles",
    "symbol_uses": "name article owner",
    "edges_summary": "src_law dst_law kind count",
}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@lru_cache(maxsize=1)
def _code_hash() -> str:
    """The exporter's sources and the corpus lock as first read by this process (uncommitted edits included)."""
    h = hashlib.sha256()
    for p in [*sorted((ROOT / "lawlean").rglob("*.py")), ROOT / "corpus.lock.json"]:
        h.update(p.relative_to(ROOT).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def tree_key(run_ids: list[str], commit: str, corpus: Path | None) -> str:
    """Name of a cached tree: everything that changes what export() writes."""
    parts = [SCHEMA, str(MAX_BYTES), commit, _code_hash(), str(corpus or ""), *run_ids]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]


def law_of(uid: str) -> str:
    return uid.partition(".")[0]


def _unit_record(u: dict) -> dict:
    rec = {"uid": u["uid"], "hash": textref.unit_hash(u["kind"], u.get("title") or "", u.get("text") or "")}
    if u.get("deleted"):
        rec["deleted"] = True
    if u.get("in_force") is False and u.get("effective"):     # XK1: optional, only for units not yet in force
        rec["in_force"] = False
        rec["effective"] = u["effective"]
    return rec


def _edge_record(e: dict, span: list[int] | None, api: str | None = None) -> dict:
    # a citation of a law outside the corpus has "dst": null; the schema wants the key absent then
    rec = {k: e[k] for k in EDGE_KEYS if k in e and not (k == "dst" and e[k] is None)}
    if rec.get("dst") or rec.get("dst_law") or not rec.get("law_name"):
        rec.pop("law_name", None)
    if span:
        rec["span"] = span
    if api:
        rec["api"] = api
    return rec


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


def _article_digests(path: Path, laws: set[str]) -> dict[str, set]:
    """article uid -> (uid, text hash) of the article and every unit under it, for the laws given."""
    out: dict[str, set] = defaultdict(set)
    for u in _jsonl(path):
        if u["law_uid"] in laws:
            rec = _unit_record(u)
            out[".".join(u["uid"].split(".")[:2])].add((rec["uid"], rec["hash"]))
    return out


def _planned(run: Run) -> Counter:
    """law -> articles the sym run was asked to analyse (plan.tsv of 13_sym_run, when there is one)."""
    path = run.path / "plan.tsv"
    if not path.is_file():
        return Counter()
    with path.open(encoding="utf-8", newline="") as fh:
        return Counter(r["law"] for r in csv.DictReader(fh, delimiter="\t"))


def _existing_laws(dest: Path) -> set[str]:
    laws = dest / "laws"
    return {p.name for p in laws.iterdir() if (p / "meta.json").is_file()} if laws.is_dir() else set()


def compile_status(metas: dict, run_id: str) -> dict:
    """XK5: per law `elaborates` (True: the group's Lean compiled; False: it failed; None: timeout or unknown),
    with the compile run id. Laws without a Lean check are left out."""
    laws = {}
    for uid, m in sorted(metas.items()):
        lc = m.get("lean_check")
        if lc:
            laws[uid] = {"group": m["sym_group"], "elaborates": {"ok": True, "fail": False}.get(lc["status"]),
                         "status": lc["status"], "errors": lc["errors"], "run_id": run_id}
    return {"schema": "lawlean.compile_status/v1", "run_id": run_id, "laws": laws}


def export(dest: Path, roles: dict[str, Run], selected: list[str] | None, commit: str,
           max_bytes: int = MAX_BYTES, log=lambda msg: None, publish: bool = False,
           corpus: Path | None = None, sym_units: Path | None = None, lean_dest: Path | None = None,
           reading_ko: bool = False) -> dict:
    """Write the tree. `sym_units` is the units.jsonl the sym run was made from: an article whose units differ from
    the enumerate run's (by text hash) loses its sym record. `publish=True` (the command line) writes analysis only. Otherwise the tree is for this
    machine (the daemon's dataset): the source files of its laws are copied under source/ from the local pinned
    corpus, so the desktop app shows text without the network. Such a tree is never published.
    With `reading_ko` every norm record gets the optional string `reading_ko` (lawlean.leangen.korean); off, the output is unchanged.
    With `lean_dest` the Lean files go there, under the same relative paths, and each tree has its export.json."""
    if lean_dest:
        leantree.check_apart(dest, lean_dest)
    lean_root = lean_dest or dest
    if not publish and (dest / ".git").exists():
        raise ExportError(f"{dest} is a repository; a tree with local statute text must not be written there")
    enum, graph, symrun = roles["enumerate"], roles["graph"], roles.get("sym")
    all_laws = {}
    for row in load_laws(enum.path / "laws.jsonl"):
        all_laws[row["uid"]] = row

    previous = json.loads((dest / "export.json").read_text(encoding="utf-8")) if (dest / "export.json").is_file() \
        else None
    existing = _existing_laws(dest)
    partial = bool(selected) and previous is not None
    if partial and previous.get("schema") != SCHEMA:
        raise ExportError(f"the existing tree is {previous.get('schema')}; run a full export (no --law)")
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
    if partial and bool(previous.get("lean")) != bool(lean_dest):
        raise ExportError("the existing tree is split differently (--lean-to); run a full export (no --law)")
    if partial and lean_dest and not (lean_dest / "export.json").is_file():
        raise ExportError(f"{lean_dest} is not the Lean tree of this export; run a full export (no --law)")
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
    stale = Counter()
    planned = _planned(symrun) if symrun else Counter()
    if symrun:
        from_docs = not (symrun.path / "answers.jsonl").is_file()
        if from_docs:
            rows, lean_docs = sym.read_docs(sym_docs(symrun.path), set(all_laws))
        else:
            rows = sym.read_answers(symrun.path / "answers.jsonl", present_set)
        if sym_units:
            log("checking sym articles against the corpus")
            made = _article_digests(sym_units, set(rows))
            now = _article_digests(enum.path / "units.jsonl", set(rows))
            for law, arts in rows.items():
                for key in [k for k in arts if made.get(k) != now.get(k) or not now.get(k)]:
                    del arts[key]
                    stale[law] += 1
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
    ruled_caps = roles["rules"].path / "sanctions.jsonl" if "rules" in roles else None
    lean_results = lean.generate(wanted, {law for law in rows if group_of(law) in wanted} | set(wanted),
                                 enum.path, not from_docs, log, max_bytes,
                                 ruled_caps if ruled_caps and ruled_caps.is_file() else None)

    # ---- where the records came from, and the checks and rule-made records about them ----
    lineage = None
    if symrun and rows and not from_docs:
        lineage = provenance.SymLineage(symrun.path, set(rows), roles["gate"].path if "gate" in roles else None, log)
    api = provenance.Api(roles["verify"].path if "verify" in roles else None,
                         roles["network"].path if "network" in roles else None, write_set, log)
    checks = provenance.Checks(roles, set(rows), log)
    rules = provenance.Rules(roles["rules"].path if "rules" in roles else None, write_set, log)
    hand = provenance.hand_names(ROOT)
    base_words = provenance.base_vocab(ROOT)
    omitted: dict[str, list] = defaultdict(list)
    readings: dict[str, dict] = {}
    for result in lean_results.values():
        for item in result.get("omitted") or []:
            omitted[".".join(str(item.get("src")).split(".")[:2])].append(item.get("id"))

    # ---- edges ----
    log("reading edges")
    refs_out: dict[str, list] = defaultdict(list)
    n_edges: Counter = Counter()
    summary: Counter = Counter()
    for e in _jsonl(graph.path / "edges.jsonl"):
        src_law = law_of(e["src"])
        dst_law = e.get("dst_law") or (law_of(e["dst"]) if e.get("dst") else None)
        if dst_law and (src_law in present_set or dst_law in present_set):
            summary[src_law, dst_law, e["kind"]] += 1
        if src_law in write_set:
            refs_out[src_law].append(e)
            n_edges[src_law] += 1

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

    # ---- clauses, notes and findings ----
    clause_run, analysis_run = roles.get("clauses"), roles.get("analysis")
    log("reading clauses and analyses")
    extras = Extras(clause_run.path if clause_run else None, analysis_run.path if analysis_run else None, write_set)

    # ---- source run list ----
    base_runs = [enum, graph] + [r for r in (clause_run, analysis_run) if r]
    base_runs += [roles[r] for r in ("verify", "network", "rules") if r in roles]
    sym_checks = [roles[r] for r in ("gate", "compile", "grounding", "citations") if r in roles]
    used = base_runs + ([symrun, *sym_checks] if symrun and rows else [])
    law_runs = {(r.stage, r.run_id) for r in used}
    refs = lambda pairs: [{"run_id": i, "stage": s} for s, i in sorted(pairs)]  # noqa: E731

    pin = pins()
    if publish or not partial:
        shutil.rmtree(dest / "source", ignore_errors=True)
    corpus = None if publish else corpus or corpus_dir("legalize-kr")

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
                                          sym.spans(by_uid[key], law, arts[key]) if key in by_uid else [],
                                          model=(lineage.art.get(key) or {}).get("model", "") if lineage else ""))
        if reading_ko and records and group_of(law) in lean_results:
            from lawlean.leangen.korean import reading as _reading
            said = readings.setdefault(group_of(law), _reading.norm_readings(lean_results[group_of(law)]))
            for r in records:
                for n in r["norms"]:
                    if said.get(n.get("id")):
                        n["reading_ko"] = said[n["id"]]
        vocab = sym.vocab_for_law(records, gvocab.get(group_of(law), {})) if records else []
        if vocab:
            declared = {v.get("name") for key in arts for v in (arts[key].get("part") or {}).get("vocab") or []}
            for i, v in enumerate(vocab):
                origin = provenance.vocab_origin(v, base_words, v["name"] in declared)
                if from_docs:
                    origin = "hand_lexicon"
                elif not origin and group_of(law) == "L011357" and v["name"] in hand:
                    origin = "hand_lexicon"
                vocab[i] = {**v, "origin": origin} if origin else v
        if records:
            # where the words of each symbol are, among the units of its article
            by_art: dict[str, dict] = defaultdict(dict)
            for u in units:
                by_art[".".join(u["uid"].split(".")[:2])][u["uid"]] = u.get("text") or ""
            known = {v["name"]: v for v in vocab}
            for r in records:
                if r["ok"]:
                    r["align"] = align.align(r, by_art.get(r["article"], {}), known)

        base = f"laws/{law}"
        by_src: dict[str, list] = defaultdict(list)
        for e in refs_out.pop(law, []):
            by_src[e["src"]].append(e)
        texts = {u["uid"]: u.get("text") or "" for u in units}
        cites = []
        # in graph order: the API check numbers the delegation edges of a unit in that order
        checked = {id(e): api.edge(e, None) for edges in by_src.values() for e in edges}
        for src, edges in by_src.items():
            for e, span in zip(edges, textref.spans(texts.get(src, ""), edges)):
                key = (uid_key(src), e["kind"], e.get("dst") or e.get("dst_law") or "", span or [-1, -1])
                cites.append((key, json_line(_edge_record(e, span, checked[id(e)]))))
        group = group_of(law)
        # a partial export that leaves the group law alone can only point at Lean that is already there
        has_lean = group in lean_results and (group in write_set
                                              or (lean_root / f"laws/{group}/lean/pure.lean").is_file())
        has_lean = has_lean and (law == group or bool(records))
        shutil.rmtree(dest / base, ignore_errors=True)
        if lean_dest:
            shutil.rmtree(lean_dest / base, ignore_errors=True)
        lines = lambda name, items: write_lines(dest, f"{base}/{name}.jsonl", items, max_bytes=max_bytes)  # noqa: E731
        files = {
            "units": lines("units", [json_line(_unit_record(u)) for u in units]),
            "refs_out": lines("refs_out", [line for _, line in sorted(cites)]),
            "sym": lines("sym", [json_line(r) for r in records]) if records else [],
            "vocab": lines("vocab", [json_line(v) for v in vocab]) if records else [],
        }
        extra = extras.records(law, texts)
        files.update({k: lines(k, v) if v else [] for k, v in extra.items()})
        ruled = rules.records(law, texts)
        files["rules"] = lines("rules", ruled) if ruled else []
        traced = []
        keys = {r["article"] for r in records} | {k for k in api.only if k.startswith(law + ".")}
        for key in sorted(keys, key=uid_key):
            rec = {"article": key}
            if lineage and key in lineage.art:
                rec.update(lineage.art[key])
            if symrun and key in {r["article"] for r in records}:
                rec.update(checks.article(key))
            if api.only.get(key):
                rec["api_only"] = sorted(api.only[key], key=json.dumps)
            if omitted.get(key):
                rec["lean_omitted"] = sorted(str(x) for x in omitted[key])
            traced.append(json_line(rec))
        files["lineage"] = lines("lineage", traced) if traced else []
        files.update({k: [] for k in lean.NAMES})
        if has_lean:
            files.update(lean.write(lean_root, lean_results[group]) if law == group else lean.paths(group))
        n_art = sum(u["kind"] == "article" for u in units)
        units_count[law] = len(units)
        runs = set(law_runs if records or has_lean else {(r.stage, r.run_id) for r in base_runs})
        if records:
            runs |= {("13_sym_run", r["run_id"]) for r in records if r["run_id"] != symrun.run_id}
        source = row["file"].replace("\\", "/")
        if corpus and (corpus / source).is_file():
            write_bytes(dest, f"source/legalize-kr/{source}", (corpus / source).read_bytes())
        counts = {"articles": n_art, "units": len(units), "sym_articles": len(records), "refs_out": n_edges[law],
                  **{k: len(v) for k, v in extra.items()}, **({"rules": len(ruled)} if ruled else {})}
        if planned[law] or records or stale[law]:
            # progress of the model and Lean stages for this law
            ok = sum(r["ok"] for r in records)
            decls = 0
            if has_lean and group in lean_results:
                prefix = law + "."
                decls = sum(d["article"].startswith(prefix) for d in lean_results[group]["index"]["decls"])
            counts.update(sym_planned=planned[law], sym_ok=ok, sym_failed=len(records) - ok, sym_stale=stale[law],
                          lean_decls=decls)
        compiled = {"lean_check": checks.compile[group]} if has_lean and group in checks.compile else {}
        write_bytes(dest, f"{base}/meta.json", json_doc({
            **compiled,
            "schema": "lawlean.law/v2", "law_uid": law, "law_id": str(row["law_id"]),
            "mst": int(row["mst"]) if row.get("mst") is not None else None,
            "title": row["title"], "kind": row.get("kind") or "",
            "ministries": list(row.get("ministries") or []), "status": row.get("status"),
            "promulgated": _date(row.get("promulgated")), "effective": _date(row.get("effective")),
            "issued": None, "parent_uid": row.get("parent_uid"),
            "sym_group": group if records or has_lean else None,
            "source": {"corpus": "legalize-kr", "file": source},
            "source_runs": refs(runs), "files": files,
            "counts": counts,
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
    if lean_dest and (lean_dest / "laws").is_dir():
        for p in sorted((lean_dest / "laws").iterdir()):
            if p.name not in present_set:
                shutil.rmtree(p)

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
        [t["term"], t["law_uid"], t.get("defined_in"), t.get("form"), t.get("scope"), n_uses[i]]
        for i, t in sorted(terms.items())])
    indexes["term_uses"] = []
    for owner in sorted(term_uses):
        indexes["term_uses"] += index("term_uses", f"index/term_uses/{owner}.tsv",
                                      [[terms[i]["term"], src] for i, src in
                                       sorted(term_uses[owner], key=lambda x: (x[0], uid_key(x[1])))])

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
    source_runs |= {(r.stage, r.run_id) for r in base_runs}
    counts = {"laws": len(metas), "units": sum(m["counts"]["units"] for m in metas.values()),
              "sym_articles": sum(m["counts"]["sym_articles"] for m in metas.values()), "terms": len(terms)}
    tag = next(c["tag"] for c in corpus_lock()["corpora"] if c["name"] == "legalize-kr")
    corpus_pin = {"name": "legalize-kr", "commit": pin["legalize-kr"], "repo": f"{FORKS}/legalize-kr", "tag": tag}
    if partial and previous.get("provenance"):
        # a partial export keeps the shared part of the laws it did not rewrite
        kept = json.loads((dest / previous["provenance"]).read_text(encoding="utf-8"))
    else:
        kept = {"activities": {}, "chains": {}}
    prov = provenance.document(roles, lineage, bool(rows), commit, corpus_pin, bool(lean_results), ROOT)
    prov["activities"] = {**kept["activities"], **prov["activities"]}
    prov["chains"] = {**kept["chains"], **prov["chains"]}
    write_bytes(dest, "provenance.json", json_doc(prov))
    if "compile" in roles:
        # XK5: compile status per law as a regression field (the sym run's Lean of the group, not the exported files)
        write_bytes(dest, "compile_status.json", json_doc(compile_status(metas, roles["compile"].run_id)))
    doc = {"schema": SCHEMA,
           "provenance": "provenance.json",
           "corpus_pins": [corpus_pin],
           "source_runs": refs(source_runs), "exporter": {"commit": commit},
           "max_file_bytes": max_bytes, "indexes": indexes, "counts": counts}
    if "compile" in roles:
        doc["compile_status"] = "compile_status.json"
    if lean_dest:
        doc["lean"] = {"url": leantree.URL}
        leantree.write_lean_export(lean_dest, doc)
    write_bytes(dest, "export.json", json_doc(doc))
    return doc
