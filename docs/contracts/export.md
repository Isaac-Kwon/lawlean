# Export format v1 (lawlean-data)

The published form of the analysis results. lawlean-data serves this tree as is; the web viewer reads it over
HTTP and the daemon serves the same layout for local data ([daemon-api.md](daemon-api.md)). Record schemas:
[schemas/export.v1.json](../../schemas/export.v1.json). A small example tree (an excerpt, with illustrative
sym and Lean content) is in `schemas/examples/export/`.

## 1. Tree

```
export.json                      schema, corpus pins, source runs, index file lists
laws/<law_uid>/
  meta.json                      law metadata and the list of this law's files
  units.jsonl                    articles, paragraphs, items, sub-items
  refs_out.jsonl                 edges whose src is in this law
  refs_in.jsonl                  edges whose dst is in this law (from this or another law)
  sym.jsonl                      one line per analysed article
  vocab.jsonl                    symbols used by this law's sym records
  lean/pure.lean                 Lean without explanations
  lean/human.lean                same declarations with statute comments
  lean/conversion.json           <<term>> <-> identifier
  lean/index.json                declaration -> article and line ranges
index/
  laws.tsv
  terms.tsv
  term_uses/<law_uid>.tsv        uses of the terms that <law_uid> defines
  symbols.tsv
  symbol_uses/<group>.tsv
  edges_summary.tsv
```

`<law_uid>` is the unit-id prefix (`L011357`, `R…`, `O…`). A law without sym results has empty lists for
`sym`, `vocab` and `lean_*` in `meta.files` and no such files.

`refs_in.jsonl` and `refs_out.jsonl` carry the same edge records; they exist so that "cites" and "cited by"
need one file each.

## 2. Determinism

Exporting the same input runs with the same exporter commit must give byte-identical files.

- UTF-8, no BOM, LF, trailing newline.
- No export timestamps, host names or absolute paths anywhere in the tree. Provenance is `export.json`
  (`source_runs`, `corpus_pins`, `exporter.commit`); dates of laws come from their frontmatter.
- `.json`: keys sorted by code point, 1-space indent, non-ASCII not escaped (Python
  `json.dumps(o, ensure_ascii=False, sort_keys=True, indent=1) + "\n"`).
- `.jsonl`: one object per line, keys sorted, no spaces (`separators=(",", ":")`).
- No floating-point numbers; ratios are integer pairs.
- Statute strings are copied from the pipeline output without re-normalization.
- Array order inside a record is source order (norms follow slot order).
- A full export removes files under `laws/` and `index/` that it did not write. A partial export (selected
  laws) rewrites only those law directories and regenerates the indexes from all law directories present.

Keys in the absent/`null` distinction follow the pipeline record: a key listed as required is always written.

## 3. Sort order

**Unit uid order** (natural order): compare the document id as a string, then segment by segment:
segment letter in the order `A P I S H Y`, then number, then branch number (0 if none). A unit comes before
its descendants. So `A2 < A2_1 < A3 < A10`.

| file | sorted by |
|---|---|
| `units.jsonl` | uid |
| `refs_*.jsonl` | src uid, kind, dst (or dst_law), surface; remaining ties by the whole line |
| `sym.jsonl` | article uid |
| `vocab.jsonl` | name (code point) |
| `lean/conversion.json` entries | term |
| `lean/index.json` decls | name |
| TSV files | the columns from left to right (uid columns in uid order, numbers numerically) |

## 4. Size limit and shards

No file is larger than 5,000,000 bytes (`export.json.max_file_bytes`). A file that would be larger is split on
line boundaries into `<stem>.001.<ext>`, `<stem>.002.<ext>`, …, and the unsharded name is not written. TSV
shards each repeat the header. Lean shards are split between declarations and each shard must build on its
own imports. Readers never guess names: they take them from `meta.files` and `export.indexes`, in list order,
and concatenate.

Parquet and other derived indexes are never committed; only the Pages build creates them.

## 5. Records

- `meta.json` (`lawlean.law/v1`): identity and dates as in `laws.jsonl`, `divisions` (편/장/절/관 headings in
  order), `source` (corpus, commit, file), `sym_group` (the law whose vocabulary is shared, for a 시행령 its
  parent), `files`, `counts`.
- `units.jsonl`: `uid, parent, kind, label_ko, title, text, deleted, tags, path`. `parent` of an article is the
  law uid. `path` is the division path of an article and `null` below it. The tree is rebuilt from `parent`
  and uid order; `divisions` give the headings.
- `refs_*.jsonl`: the edge record of 02_build_graph (`src, kind, surface, via`, and `dst` or `dst_law`/`to`,
  flags such as `ambiguous`, `dst_missing`).
- `sym.jsonl`: `article, ok, run_id, model, slots, norms, sanctions, deemings, skipped` (and `errors` when
  `ok` is false, with empty norms). One record per article: the accepted answer, else the last failed one.
  `slots[].span` is `[start, end)` in Unicode code points of the slot unit's `text`, or `null` when the exporter
  cannot locate the clause. Norm fields follow [sym/SPEC.md](../../sym/SPEC.md).
- `vocab.jsonl`: `name, kind, arity, src` plus `params`/`def`, `gloss`, `phrase`, `instrument`, `see`. Symbol
  identity is (`sym_group`, `name`): equal names in different groups are not merged.
- `lean/*`: `conversion.json` maps each `<<term>>` to the Lean identifier; `index.json` gives for every
  declaration its article, norm id and line range in both versions (1-based, inclusive).

## 6. TSV indexes

Header row first. Tab, newline and backslash inside a field are written `\t`, `\n`, `\\`. Empty field = no
value. Lists inside a field are joined with `;`. Booleans are `1`/`0`.

| file | columns |
|---|---|
| `laws.tsv` | law_uid, law_id, mst, title, kind, ministries, status, promulgated, effective, parent_uid, n_articles, has_sym, has_lean |
| `terms.tsv` | term_id, term, law_uid, defined_in, form, scope, n_uses |
| `term_uses/<law>.tsv` | term_id, src |
| `symbols.tsv` | group, name, kind, arity, src, n_articles |
| `symbol_uses/<group>.tsv` | name, article, owner (norm, definition, sanction or deeming id) |
| `edges_summary.tsv` | src_law, dst_law, kind, count |

"Findings" are not part of v1. Any later check results must be labelled as review candidates.

## 7. Query tables

Statistics use SQL on the same tables everywhere: DuckDB in the daemon (catalog) and DuckDB-WASM on the web
(Parquet built in the Pages workflow at `parquet/<table>.parquet`, listed in `parquet/tables.json` as
`[{"table", "files", "rows", "bytes"}]`; not in git). Public table names and minimum columns:

| table | columns |
|---|---|
| `laws` | law_uid, law_id, mst, title, kind, status, promulgated (DATE), effective (DATE), parent_uid |
| `units` | uid, parent, law_uid, article, kind, label_ko, title, text, deleted |
| `edges` | src, src_law, dst, dst_law, kind, via, surface, ambiguous |
| `terms` | term_id, term, law_uid, defined_in, form, scope |
| `term_uses` | term_id, src |
| `sym_norms` | article, law_uid, norm_id, slot, kind, subject, cond, act, exempt, alt, tgt, tgt_class, obj, obj_class, run_id |
| `sym_symbols` | grp, name, kind, arity, src |
| `clauses` | uid, clause, start, end, subject, object, target, verb, modality (present once Q1.2 output is exported) |
| `law_dates` | law_uid, mst, promulgated, effective, issued, number, status (present once Q1.1 output exists) |

The daemon may have more columns and tables; queries meant to run on both use only the ones above and SQL
that both DuckDB builds support.
