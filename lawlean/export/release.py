# SPDX-License-Identifier: Apache-2.0
"""Analysis dataset release: Parquet tables (and CSV for the small ones) from the DuckDB catalog.

    python -m lawlean.export.release --db out/index/lawlean.duckdb --data-repo ../lawlean-data --to out/releases/r0

Writes `<to>/` (tables/, csv/, DATA_DICTIONARY.md, NOTICE.md, LICENSE, CITATION.cff, manifest.json) and
`<to>.zip`, the file to attach to a release. Nothing is published and the same catalog gives the same bytes.
Tables without rows are left out. LICENSE and CITATION.cff come from the lawlean-data checkout."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

import duckdb

from lawlean.export.cli import code_commit
from lawlean.export.serial import ExportError
from lawlean.export.sources import corpus_lock

SCHEMA = "lawlean.dataset_release/v1"
CORPORA = {"L": "legalize-kr", "R": "admrule-kr", "O": "ordinance-kr"}
CSV_MAX_ROWS = 100_000
KINDS = ("act", "decree", "rule", "other")
_LAW_UID = "a law uid (L statute, R administrative rule, O ordinance)"
_UNIT_UID = "a unit uid such as L011357.A15.P1.I2"

# table -> column -> description. Types are read from the catalog.
TABLES: dict[str, tuple[str, dict[str, str]]] = {
    "laws": ("One row per statute of the snapshot.", {
        "law_uid": f"Key: {_LAW_UID}.", "law_id": "법령ID of the source, stable across amendments.",
        "mst": "법령MST, the serial number of this version.", "title": "Name of the statute.",
        "kind": "법령 kind as written in the source (법률, 대통령령, …).", "status": "Status in the source.",
        "promulgated": "공포일자.", "effective": "시행일자.", "issued": "발령일자 (administrative rules).",
        "parent_uid": "Parent statute of a 시행령 or 시행규칙."}),
    "units": ("Articles, paragraphs, items and sub-items. The text is statute text (see NOTICE.md).", {
        "uid": f"Key: {_UNIT_UID}.", "parent": "uid of the enclosing unit, or the law uid for an article.",
        "law_uid": "Statute of the unit.", "article": "uid of the enclosing article.",
        "kind": "article, paragraph, item or subitem.", "label_ko": "Korean label (제15조, 제1항, …).",
        "title": "Heading of an article.", "text": "Own text of the unit, children not included.",
        "deleted": "True for a unit marked as deleted."}),
    "edges": ("Citation and reference edges found by rules. Candidates for review, not verified links.", {
        "src": f"Citing unit: {_UNIT_UID}.", "src_law": "Statute of src.",
        "dst": "Cited unit or statute; NULL when the cited statute is not in the corpus.",
        "dst_law": "Statute of dst.", "kind": "Edge kind of the reference graph.",
        "via": "How the reference was resolved.", "surface": "The words of the citation as written.",
        "ambiguous": "True when more than one target was possible."}),
    "terms": ("Terms defined by a statute.", {
        "term_id": "Key: <law_uid>#<term>.", "term": "The defined word.", "law_uid": "Defining statute.",
        "defined_in": "uid of the defining unit; its text is the definition.", "form": "Form of the definition.",
        "scope": "Scope of the definition."}),
    "term_uses": ("Units that use a defined term.", {
        "term_id": "terms.term_id.", "src": "uid of the using unit."}),
    "law_dates": ("Dates of every document of the three corpora, read from frontmatter.", {
        "law_uid": f"{_LAW_UID}.", "mst": "Version serial number.", "promulgated": "공포일자.",
        "effective": "시행일자.", "issued": "발령일자.", "number": "공포번호 or 발령번호.",
        "status": "Status in the source."}),
    "clauses": ("Rule-based clause split with grammatical role candidates. Partial: only the units of the "
                "source run.", {
        "uid": "Unit that was split.", "clause": "Number of the clause in the unit.",
        "start": "Start offset in units.text, in code points.", "end": "End offset (exclusive).",
        "subject": "Subject candidates, '; ' separated.", "object": "Object candidates.",
        "target": "Target candidates.", "verb": "Lemma of the predicate.", "modality": "Modality of the clause."}),
    "sym_norms": ("Symbolic norms. Partial: only analysed articles; written by hand or by a language model.", {
        "article": "uid of the article.", "law_uid": "Statute.", "norm_id": "Id of the norm in the article.",
        "slot": "Slot of the rule-based norm segmentation.", "kind": "obligation, permission, …",
        "subject": "Formula: who.", "cond": "Formula: condition.", "act": "Formula: conduct.",
        "exempt": "Formula: exemption.", "alt": "Formula: alternative performance.", "tgt": "Target term.",
        "tgt_class": "Class of the target.", "obj": "Object term.", "obj_class": "Class of the object.",
        "run_id": "Run that produced the row."}),
    "sym_symbols": ("Symbols used by sym_norms.", {
        "grp": "Symbol group: the parent statute whose vocabulary is shared.", "name": "Symbol.",
        "kind": "prim, def, delegated, ot, timely, measure or ext.", "arity": "Number of arguments.",
        "src": "uid the symbol comes from."}),
}
# table -> SQL expression for the statute of a row, and whether it is also split by law kind
PARTITION = {"laws": ("t.law_uid", True), "units": ("t.law_uid", True), "edges": ("t.src_law", True),
             "terms": ("t.law_uid", True), "term_uses": ("split_part(t.src, '.', 1)", True),
             "law_dates": ("t.law_uid", False), "clauses": ("split_part(t.uid, '.', 1)", False),
             "sym_norms": ("t.law_uid", False), "sym_symbols": ("t.grp", False)}

NOTICE = """# License and sources

- Statute texts come from legalize-kr, admrule-kr and ordinance-kr (https://github.com/legalize-kr) at the commits
  in `manifest.json`. The statutes are works of the Korean government that are not protected by copyright
  (Copyright Act, art. 7). legalize-kr publishes its repository structure and metadata under the MIT license.
- The analysis results and other material added by the Lawlean project are licensed under CC BY-NC-SA 4.0 (see
  `LICENSE`): credit the source, no commercial use, and share adaptations under the same license. The license does
  not apply to the statute texts themselves (for example `units.text`) or to third-party material. Ask for separate
  permission for commercial use.
- The data is generated by programs and, for sym results, partly by hand or by language models. It is not legal
  advice and may be wrong or incomplete. Anything flagged by an analysis is a candidate for review, not a statement
  that the statute is wrong.
"""


def _lit(value) -> str:
    return "'" + str(value).replace("\\", "/").replace("'", "''") + "'"


def _kind_sql() -> str:
    return ("CASE WHEN l.kind IN ('헌법', '법률') THEN 'act' WHEN l.kind = '대통령령' THEN 'decree' "
            "WHEN l.kind LIKE '%부령' OR l.kind = '총리령' THEN 'rule' ELSE 'other' END")


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _columns(con, table: str) -> list[tuple[str, str]]:
    cols = [(r[0], r[1]) for r in con.execute(f'DESCRIBE "{table}"').fetchall()]
    documented = TABLES[table][1]
    if {c for c, _ in cols} != set(documented):
        raise ExportError(f"{table}: catalog columns {[c for c, _ in cols]} differ from the data dictionary")
    return cols


def _dictionary(name: str, tables: dict, pins: list[dict], sources: list[dict]) -> str:
    out = [f"# Lawlean analysis dataset {name}", "", f"Schema `{SCHEMA}`. See `NOTICE.md` for the license.", "",
           "## Layout", "",
           "`tables/<table>/corpus=<corpus>[/law_kind=<kind>]/part-0.parquet` (hive partitioning); "
           "`csv/<table>.csv` for small tables.",
           f"`corpus` is one of {', '.join(CORPORA.values())}. `law_kind` is act (헌법, 법률), decree (대통령령), "
           "rule (총리령 and 부령) or other.", "",
           "```sql", "SELECT * FROM read_parquet('tables/units/**/*.parquet', hive_partitioning=true);", "```",
           "```python", "pandas.read_parquet('tables/units')   # needs pyarrow", "```", "",
           "## Identifiers", "",
           "`L<법령ID>` statute, `R…` administrative rule, `O…` ordinance. Units add `.A<조>[_<가지>]`, `.P<항>`, "
           "`.I<호>[_<가지>]`, `.S<목>` (가 = 1).", "", "## Tables", ""]
    for table, info in tables.items():
        about, docs = TABLES[table]
        out += [f"### {table}", "", f"{about} Rows: {info['rows']}.", "", "| column | type | meaning |",
                "|---|---|---|"]
        out += [f"| `{c}` | {t} | {docs[c]} |" for c, t in info["columns"]]
        keys = ["corpus"] + (["law_kind"] if PARTITION[table][1] else [])
        out += [f"| `{k}` | VARCHAR | Partition key, taken from the directory name. |" for k in keys]
        out.append("")
    absent = [t for t in TABLES if t not in tables]
    out += ["## Provenance", ""]
    if absent:
        out += [f"No rows in this release, so not included: {', '.join(absent)}.", ""]
    out += ["Check findings are not part of this release.", "", "Corpus pins:", ""]
    out += [f"- {p['name']} `{p['commit']}`" for p in pins]
    out += ["", "Input runs (file hashes in `manifest.json`):", ""]
    out += [f"- {s['artifact']}: `{s['run_id']}`" for s in sources]
    return "\n".join(out) + "\n"


def _zip(root: Path, target: Path) -> None:
    with zipfile.ZipFile(target, "w") as z:
        for p in sorted(root.rglob("*")):
            if p.is_file():
                info = zipfile.ZipInfo(f"{root.name}/{p.relative_to(root).as_posix()}", (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_STORED if p.suffix == ".parquet" else zipfile.ZIP_DEFLATED
                with z.open(info, "w", force_zip64=True) as out, p.open("rb") as src:
                    shutil.copyfileobj(src, out)


def build(db: Path, dest: Path, name: str, data_repo: Path, commit: str, log=lambda msg: None) -> dict:
    if not db.is_file():
        raise ExportError(f"no catalog at {db}; run `lawlean-cli index build`")
    if dest.exists() and any(dest.iterdir()):
        raise ExportError(f"{dest} is not empty; a release is built into a new directory")
    extra = [data_repo / "LICENSE", data_repo / "CITATION.cff"]
    for p in extra:
        if not p.is_file():
            raise ExportError(f"missing {p}")
    dest.mkdir(parents=True, exist_ok=True)

    lock = corpus_lock()
    pins = [{"name": c["name"], "commit": c["commit"]} for c in lock["corpora"]]
    meta = {"lawlean.schema": SCHEMA, "lawlean.release": name, "lawlean.exporter_commit": commit,
            "lawlean.license": "CC-BY-NC-SA-4.0 (statute texts excluded)",
            **{f"lawlean.pin.{p['name']}": p["commit"] for p in pins}}
    kv = "{" + ", ".join(f'"{k}": {_lit(v)}' for k, v in meta.items()) + "}"

    tables: dict[str, dict] = {}
    files: list[dict] = []
    con = duckdb.connect(str(db), read_only=True)
    try:
        con.execute("SET threads = 1")  # one writer thread: the same rows give the same bytes
        sources = [{"artifact": a, "run_id": r, "sha256": s} for a, r, s in
                   con.execute("SELECT artifact, run_id, sha256 FROM catalog_sources ORDER BY artifact").fetchall()]
        for table, (law, by_kind) in PARTITION.items():
            cols = _columns(con, table)
            rows = con.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
            if not rows:
                continue
            log(f"{table}: {rows} rows")
            tables[table] = {"rows": rows, "columns": cols}
            select = ", ".join(f't."{c}"' for c, _ in cols)
            order = ", ".join(str(i + 1) for i in range(len(cols)))
            join = f" LEFT JOIN laws l ON l.law_uid = {law}" if by_kind else ""
            keys = f"left({law}, 1)" + (f", {_kind_sql()}" if by_kind else "")
            written = 0
            for key in con.execute(f'SELECT DISTINCT {keys} FROM "{table}" t{join} ORDER BY ALL').fetchall():
                rel = f"tables/{table}/corpus={CORPORA[key[0]]}" + (f"/law_kind={key[1]}" if by_kind else "")
                where = f"left({law}, 1) = {_lit(key[0])}" + (f" AND {_kind_sql()} = {_lit(key[1])}"
                                                              if by_kind else "")
                path = dest / rel / "part-0.parquet"
                path.parent.mkdir(parents=True, exist_ok=True)
                query = f'SELECT {select} FROM "{table}" t{join} WHERE {where} ORDER BY {order}'
                n = con.execute(f"COPY ({query}) TO {_lit(path)} "
                                f"(FORMAT parquet, COMPRESSION zstd, KV_METADATA {kv})").fetchone()[0]
                written += n
                files.append({"path": f"{rel}/part-0.parquet", "rows": n})
            if written != rows:
                raise ExportError(f"{table}: wrote {written} of {rows} rows")
            if rows <= CSV_MAX_ROWS and table not in ("units", "edges"):
                path = dest / "csv" / f"{table}.csv"
                path.parent.mkdir(exist_ok=True)
                query = f'SELECT {select} FROM "{table}" t ORDER BY {order}'
                con.execute(f"COPY ({query}) TO {_lit(path)} (FORMAT csv, HEADER)")
                files.append({"path": f"csv/{table}.csv", "rows": rows})
    finally:
        con.close()
    if not tables:
        raise ExportError("the catalog has no rows")

    for p in extra:
        (dest / p.name).write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))
    (dest / "NOTICE.md").write_bytes(NOTICE.encode("utf-8"))
    (dest / "DATA_DICTIONARY.md").write_bytes(_dictionary(name, tables, pins, sources).encode("utf-8"))
    files += [{"path": p} for p in ("LICENSE", "CITATION.cff", "NOTICE.md", "DATA_DICTIONARY.md")]
    for f in files:
        f.update(bytes=(dest / f["path"]).stat().st_size, sha256=_sha(dest / f["path"]))
    manifest = {"schema": SCHEMA, "release": name, "corpus_pins": pins, "exporter": {"commit": commit},
                "source_runs": sources, "license": "CC-BY-NC-SA-4.0; statute texts excluded",
                "tables": {t: {"rows": i["rows"], "columns": dict(i["columns"])} for t, i in tables.items()},
                "files": sorted(files, key=lambda f: f["path"])}
    (dest / "manifest.json").write_bytes(
        (json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8"))
    _zip(dest, dest.with_name(dest.name + ".zip"))
    return manifest


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="python -m lawlean.export.release", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True, type=Path, help="catalog (out/index/lawlean.duckdb)")
    ap.add_argument("--to", required=True, type=Path, help="new bundle directory")
    ap.add_argument("--data-repo", required=True, type=Path, help="lawlean-data checkout (LICENSE, CITATION.cff)")
    ap.add_argument("--name", help="release name (default: the directory name)")
    a = ap.parse_args(argv)
    try:
        commit, dirty = code_commit()
        if dirty:
            print("warning: uncommitted changes under lawlean/; the manifest records the HEAD commit",
                  file=sys.stderr)
        m = build(a.db, a.to, a.name or a.to.name, a.data_repo, commit,
                  log=lambda msg: print(msg, file=sys.stderr, flush=True))
    except ExportError as e:
        print(f"release failed: {e}", file=sys.stderr)
        return 1
    print(f"built {m['release']}: {len(m['tables'])} tables, {len(m['files'])} files in {a.to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
