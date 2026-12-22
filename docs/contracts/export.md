# Export format v2 (lawlean-data)

The published form of the analysis results. lawlean-data serves this tree as is; the web viewer reads it over
HTTP and the daemon serves the same layout for local data ([daemon-api.md](daemon-api.md)). Record schemas:
[schemas/export.v2.json](../../schemas/export.v2.json). A small example tree (an excerpt, with illustrative
sym and Lean content) is in `schemas/examples/export/`.

**Analysis only.** The tree carries no statute text: no unit text, article headings, division headings, amendment
tags or citation words, no `refs_in`, and no names that can be derived from other fields. A unit is referenced by
its law ID and 조·항·호·목 numbers (the uid) plus the law's 공포일자/시행일자, never by a corpus commit hash (the corpus
may be re-parsed and force-pushed); the pin is recorded as provenance only. Law titles and defined words stay, as
do sym and Lean results, including the short statute phrases they quote as part of the analysis.

## 1. Tree

```
export.json                      schema, corpus pins, source runs, index file lists
provenance.json                  activities behind the records and the chain per record kind
laws/<law_uid>/
  meta.json                      law metadata and the list of this law's files
  units.jsonl                    hashes of articles, paragraphs, items, sub-items
  refs_out.jsonl                 edges whose src is in this law
  clauses.jsonl                  rule-based clause split: positions and grammatical role candidates
  notes.jsonl                    legal notes, open texture, candidate definitions, sanctions
  findings.jsonl                 review candidates: conflicts and the analysis tables
  sym.jsonl                      one line per analysed article
  vocab.jsonl                    symbols used by this law's sym records
  lean/pure.lean                 Lean without explanations
  lean/human.lean                same declarations with statute comments
  lean/conversion.json           <<term>> <-> identifier
  lean/index.json                declaration -> article and line ranges
  lean/quantities.json           numbers in symbol names: the value read, or why the name was kept
  lineage.jsonl                  per article: model answer, checks, repairs, API mismatches
  rules.jsonl                    rule-made records, shown next to the model's
index/
  laws.tsv
  terms.tsv
  term_uses/<law_uid>.tsv        uses of the terms that <law_uid> defines
  symbols.tsv
  symbol_uses/<group>.tsv
  edges_summary.tsv
```

**Two trees.** The published data is two sites: lawlean-data (everything but Lean) and lawlean-lean (every file
under `laws/<sym_group>/lean/`, at the same relative path). `python -m lawlean.export … --to <data> --lean-to <lean>`
writes both; without `--lean-to` there is one tree, as above, and readers support both forms. In the split form the
data tree's `export.json` has `"lean": {"url": "../lawlean-lean/"}`, resolved against the data tree's URL, and
`meta.files.lean_*` are relative to that URL. The Lean tree has its own `export.json`: `schema` (`lawlean.lean/v1`),
`source_runs` and `exporter` as in the data tree, `counts` (`groups`, `files`, `decls`) and, if packed,
`encoding`. Each tree may be gzip-packed on its own (`"encoding": "gzip"` in its `export.json`; every other file
but `version.json` is stored as `<path>.gz`) and each may have a `version.json` (`commit`, `time`) written when it
is published. A partial export requires the same split as the existing tree.
`python scripts/split_export.py <tree> --to <data> --lean-to <lean>` splits an existing single tree.

`<law_uid>` is the unit-id prefix (`L011357`, `R…`, `O…`). A law without sym results has empty lists for
`sym`, `vocab` and `lean_*` in `meta.files` and no such files.

**Lean is per symbol group.** The sym stage shares one vocabulary per group (a 시행령 or 시행규칙 uses its
parent law's group, `meta.sym_group`), and the generated Lean of a group is one unit that builds as a whole.
So `lean/*` files exist only in the group law's directory, `laws/<sym_group>/lean/`, and hold the declarations
of every member law. A member law's `meta.files.lean_*` lists those same paths (all paths are relative to the
export root); `lean/index.json` tells which declarations belong to which article. `vocab.jsonl` stays per law.

`clauses`, `notes` and `findings` are written when the export is given those inputs; an empty or absent list in
`meta.files` means there is nothing of that kind.

"Cited by" is assembled by the reader: `index/edges_summary.tsv` names the citing laws of a law, and their
`refs_out.jsonl` files hold the edges. A much-cited law has thousands of citing laws, so readers load them only on
request. Citing laws that are not in the tree appear in the summary with counts only.

**Local trees.** A tree built for this machine (the daemon's dataset) also has `source/<corpus>/<file>`: copies of
the corpus files named in `meta.source`, from the local pinned corpus. The command line never writes them and
removes them when it publishes over such a tree; `lawlean.export.build.export` writes them unless called with
`publish=True`, and refuses to do so in a git checkout.

## 2. Determinism

Exporting the same input runs with the same exporter commit must give byte-identical files, on Windows and
elsewhere.

- UTF-8, no BOM, LF, trailing newline. Write bytes (or text with `newline="\n"`), never platform text mode.
- No export timestamps, host names or absolute paths anywhere in the tree. Provenance is `export.json`
  (`source_runs`, `corpus_pins`, `exporter.commit`) and `meta.source_runs`; dates of laws come from their
  frontmatter.
- `source_runs` (in `export.json` and `meta.json`) lists every run whose data appears in the tree or law
  directory, including the runs named in the `run_id` field of carried-over sym records ([run.md](run.md) §3.4),
  sorted by stage then run_id. `corpus_pins` is sorted by name.
- The exporter never iterates a directory listing or a `set`/`dict` of unknown order to decide output order;
  every list is sorted by §3 or kept in source order.
- `.json`: keys sorted by code point, 1-space indent, non-ASCII not escaped (Python
  `json.dumps(o, ensure_ascii=False, sort_keys=True, indent=1) + "\n"`).
- `.jsonl`: one object per line, keys sorted, no spaces (`separators=(",", ":")`).
- No floating-point numbers; ratios are integer pairs.
- Array order inside a record is source order (norms follow slot order).
- A full export removes files under `laws/` and `index/` that it did not write. A tree of another schema
  version needs a full export. A partial export (selected
  laws) rewrites only those law directories and regenerates all indexes. It is allowed only when the
  rule-based source runs (01 enumerate, 02 graph) are the ones already in `export.json`: otherwise the
  indexes of the laws not rewritten would go stale, and a full export is required. Indexes are built
  from those source runs plus the sym records of the law directories present.

Keys in the absent/`null` distinction follow the pipeline record: a key listed as required is always written.

## 3. Sort order

**Unit uid order** (natural order): compare the document id as a string, then segment by segment:
segment letter in the order `A P I S H Y`, then number, then branch number (0 if none). A unit comes before
its descendants. So `A2 < A2_1 < A3 < A10`.

| file | sorted by |
|---|---|
| `units.jsonl` | uid |
| `refs_out.jsonl` | src uid, kind, dst (else dst_law, else empty) as a string, span (absent first); remaining ties by the whole serialized line |
| `sym.jsonl` | article uid |
| `vocab.jsonl` | name (code point) |
| `clauses.jsonl` | uid, `n` |
| `notes.jsonl`, `findings.jsonl` | unit uid, kind, then the whole serialized line |
| `lean/conversion.json` entries | term |
| `lean/index.json` decls | name |
| TSV files | the columns from left to right as code-point strings, except `term_uses.src` and `symbol_uses.article` in uid order and numeric columns numerically (the first column is unique in `laws`, `terms`; the first two in `symbols`) |

## 4. Size limit and shards

No file is larger than 5,000,000 bytes (`export.json.max_file_bytes`). A file that would be larger is split on
line boundaries into `<stem>.001.<ext>`, `<stem>.002.<ext>`, …, and the unsharded name is not written. TSV
shards each repeat the header. Lean shards are split between declarations; the concatenation of the shards is
the file that builds (the shards are for reading, not separate modules). Readers never guess names: they take them from `meta.files` and `export.indexes`, in list order,
and concatenate. Shards are filled greedily in sort order, so the cut points are deterministic. `.json` files are
never sharded; the exporter fails if one would exceed the limit.

Parquet and other derived indexes are never committed; only the Pages build creates them.

## 5. Records

- `export.json`: `schema` (`lawlean.export/v2`), `corpus_pins` (`name`, `commit` for provenance, `repo` and `tag`:
  the public fork where the text of that version is read, `Isaac-Kwon/<name>` at `lawlean-pin-YYYYMMDD`; a new tag
  is added when a pin moves), `source_runs`, `exporter`, `max_file_bytes`, `indexes`, `counts`; optional `compile_status` (relative path of
  `compile_status.json`, set only when that file was written).
- `meta.json` (`lawlean.law/v2`): identity and dates as in `laws.jsonl` (`law_uid` is its `uid`; `mst` is an
  integer, at most 2^53 so JavaScript reads it exactly), `issued` (발령일자, used by administrative rules; null
  for statutes), `status` (null when the source has none, as for ordinances), `source` (corpus and file path),
  `sym_group` (the law whose vocabulary is shared, for a 시행령 its parent; null without sym results),
  `source_runs`, `files`, `counts`.
- `units.jsonl`: `uid, hash`, and `deleted: true` for units marked deleted. Optional (XK1, additive, the tree stays `lawlean.export/v2`): `in_force: false` with `effective` (date) for a unit that takes effect after the corpus reference date, taken from the article's 조문시행일자 (`lawlean/corpus/unitdates.py`); absent means in force or no date known. 항/호-level dates are not derived. Kind and parent follow from the uid;
  부칙 blocks are not units. `hash` is the first 16 hex digits of the SHA-256 of the unit's normalized text in
  UTF-8; an article's covers `<heading>\n<text>`. Normalized text is what `lawlean/corpus/parse.py` produces:
  amendment tags (`<개정 …>`) removed, `\.` unescaped, whitespace runs collapsed to one space, ends trimmed.
- `refs_out.jsonl`: `src, kind, via`, `dst` or `dst_law`/`to`, plus `span`, `law_name` (only for a cited law that
  is not in the corpus), `ambiguous`, `range_end`, `negated`, `candidates`, `table`, `form`, `extra` where present.
  `span` is `[start, end)` in Unicode code points of the src unit's normalized text and replaces the citation
  words; it is absent when they are not found. `dst_missing` is a string: the cited uid that does not exist; `dst`
  then holds its nearest existing ancestor, often the law uid.

- `meta.counts` also holds the number of `clauses`, `notes` and `findings`, and for a law that the sym run planned
  or answered, `sym_planned`, `sym_ok`, `sym_failed`, `sym_stale` (dropped because the article differs from the
  pinned corpus) and `lean_decls`. Lean is not compiled by the exporter, so no compile results are published.
- `clauses.jsonl`: `uid, n, span, kind, modality, proviso`, and `conj`, `predicate` (a span), `roles`
  (`role, span, head`; `head` is where the head noun starts) where present. All positions are code points of the
  unit's text. A clause whose words do not match the unit's text is left out.
- `notes.jsonl` (`kind, unit` and): `mutatis` (`refs`, `partial`, `mutatis_mutandis`, `substitutions` as pairs of
  spans), `deeming`/`presumption` (`span`), `period` (`span, amount, period_unit, open_texture`), `transitional`
  (`unit` is the law; `buchik_index`, `article` number, `applies_old`, `date`), `cc_decision` (`decision, decided,
  case_no, action_date`), `open_texture` (`category, span, precedents`), `candidate_definition` (`span`, `targets`
  of `target, kind, conf_pct`), `sanction` (`refs` are the violated units, `span`).
- `findings.jsonl` (`kind, unit` and): `conflict` (`refs, conflict, bucket, rule_resolution, resolution, winner,
  llm_verdict`), `term_conflict` (`refs, term, relation`), `broken_ref`, `drift` (`verdict, removed_by_date,
  last_version_with_target, ambiguous_pre1970`), `ultra_vires`, `delegation_gap` (`refs` are subordinate laws),
  `unanchored_subordinate` (`refs` are example citing units, `n_citing`), `unsanctioned_duty`. A conflict between
  two laws is listed in both. Findings are review candidates, not statements that a statute is wrong.
  None of these files carries phrases, sentences, headings, lemmas or free-text reasons.

### Reading the text

A reader takes `meta.source.file` from the pinned corpus (web: `https://raw.githubusercontent.com/<repo>/<tag>/…`;
desktop: `source/` of the local tree), parses it as `parse.py` does and finds units by their numbers. It shows a
unit's text only if the file's 공포일자 (administrative rules: 발령일자) and 시행일자 equal the law's and a unit with
those numbers has the same hash. Otherwise it says that the version differs and links to law.go.kr
(`https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=<mst>` for a statute). The viewer's port of the parser
(lawlean-viewer `src/data/lawtext.ts`) is checked against these hashes with `test/corpus.test.ts`; any change to
`parse.py`'s text normalization must be made there too.

- `sym.jsonl`: `article, ok, run_id, model, slots, norms, sanctions, deemings, skipped` (and `errors` when
  `ok` is false, with empty norms). One record per article: the accepted answer, else the last failed one.
  `run_id` is the run that produced this record, which differs from the adopted run for records carried over
  by a partial rerun. `slots[].span` is `[start, end)` in Unicode code points of the slot unit's normalized text, or
  `null` when the exporter cannot locate the clause. Norm fields follow [sym/SPEC.md](../../sym/SPEC.md);
  `tgt`, `tgt_class`, `obj`, `obj_class` are written at the top level of the norm (filled from `axes` when only
  there, as 13_sym_run already does), and `axes` keeps the rest.
  `reading_ko` (string, optional) is a Korean reading of the norm's Lean made by rule (`lawlean.leangen.korean`,
  `python -m lawlean.export … --reading-ko`, command `lean to-korean` for files). It repeats what the Lean says, also where
  the Lean is wrong, and may contain `⟦읽을 수 없음: …⟧` markers. Without the option the field is absent and the output is
  byte-identical.
- `sym.align` (accepted records; rules only, `lawlean/export/align.py`): rows `[unit, start, end, name, via,
  uses]`, sorted, saying which words of a unit a symbol comes from. `[start, end)` is in code points of the unit's
  text; `uses` are `<item id>.<field>` of the norms, sanctions and deemings that took the symbol from there (empty:
  only the symbol's own unit). A row with an empty `name` places the text of a `tgt` or `obj` field. A norm field
  comes from the rows of the symbols its formula names. `via` is the rule, strongest first: `phrase` (the
  vocabulary quotes the words), `name`, `compound`, `inflected`, `parts`, `gloss` (the explanation's words). A symbol or field without a row
  was not located; readers must not fill the gap without saying that they guessed. A record with `align` (even
  empty) was looked at; one without it comes from an older exporter.
- `vocab.jsonl`: `name, kind, arity, src` plus `params`/`def`, `gloss`, `phrase`, `instrument`, `see`. Symbol
  identity is (`sym_group`, `name`): equal names in different groups are not merged.
- `lean/quantities.json` (`lawlean.quantities/v1`, sym/SPEC.md §5, listed as `meta.files.lean_quantities`):
  `counts`; `uses` (`owner`, `src`, `name`, `status`, and for a typed one `stem`, `values`, `how`); `sanctions`
  (rule-read ceilings against the model's won caps). `omitted: true` means the lists did not fit the file limit.
  In the Lean code a typed name is not spelled, so `index.json.symbols` gives the lines where its value is written.
  A reference in a name becomes a unit uid only if that unit exists and the unit's text does not cite the number
  only for another statute.
- `lean/*`: `human.lean` comments name the law, the source uid and the analysis and do not quote the statute.
  `conversion.json` maps each `<<term>>` to the Lean identifier; `index.json` gives for every
  declaration its article, norm id and line range in both versions (1-based, inclusive). Its `symbols` (absent
  when it would not fit the file limit) gives per term `decl: "<pure line> <human line>"` and `uses: ["<item id> <field>
  <pure line> <human line>", …]`; the field is `-` when the line is not the start of a field. These lines are found
  by a rule on the generated text with the conversion table (`lawlean/export/leansymbols.py`).

## 6. TSV indexes

Header row first. Tab, newline and backslash inside a field are written `\t`, `\n`, `\\`. Empty field = no
value. Lists inside a field are joined with `;`. Booleans are `1`/`0`.

| file | columns |
|---|---|
| `laws.tsv` | law_uid, law_id, mst, title, kind, ministries, status, promulgated, effective, issued, parent_uid, n_articles, has_sym, has_lean |
| `terms.tsv` | term, law_uid, defined_in, form, scope, n_uses |
| `term_uses/<law>.tsv` | term, src |
| `symbols.tsv` | group, name, kind, arity, src, n_articles |
| `symbol_uses/<group>.tsv` | name, article, owner (norm, definition, sanction or deeming id) |
| `edges_summary.tsv` | src_law, dst_law, kind, count |

A term's id (`terms.term_id` of the query tables) is `<law_uid>#<term>`; the law part names the `term_uses/` file.
A term's definition is the text of its `defined_in` unit.

Entries of `findings.jsonl` and any later check results must be labelled as review candidates.

## 7. Query tables

Statistics use SQL on the same tables everywhere: DuckDB in the daemon (catalog) and DuckDB-WASM on the web
(Parquet built in the Pages workflow at `parquet/<table>.parquet`, listed in `parquet/tables.json` as
`[{"table", "files", "rows", "bytes"}]`; not in git). Public table names and minimum columns:

| table | columns |
|---|---|
| `laws` | law_uid, law_id, mst, title, kind, status, promulgated (DATE), effective (DATE), issued (DATE), parent_uid |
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

On the web the tables are built from the export, so `units.label_ko`, `units.title`, `units.text` and
`edges.surface` are NULL; queries over statute text (phrase filters) work only in the daemon.

## 8. Provenance and lineage

Everything here is optional: a tree without it is still `lawlean.export/v2`, and a reader then says "not recorded"
(a sym record with an empty `model` is "unknown model", never a default). Nothing about human review is exported.

`method` of an activity is `source` (the pinned corpus), `rule` (code of this project), `model` (a language model),
`api` (the official law.go.kr API) or `unknown` (a file whose author is not recorded). A sym record's own `method` is
`model` or `file` (read from a `*.sym.json` document). The activities `base_vocab` and `hand_lexicon` (word lists
written in the repository, not by a pipeline run) also carry `file`, `commits`, `model` and `model_source`: the models
named by git co-author trailers, which show who took part in the commit, not which words are whose; chains
`vocab:base_vocab` and `vocab:hand_lexicon`. A value of `null` means the input runs do not record
it. Exception: an activity that did not come from a run (`export`, `slots`, `lean`) has `run_id` null and the
exporter commit.

**Shared part, stored once.** `provenance.json` has `activities` (id -> `method, name, run_id, code_commit` and,
for the model request, `model`, `prompt_files`, `prompt_hash`, `params`) and `chains` (record kind -> ordered
activity ids; an id without an entry in `activities` is a step the data does not record). Kinds: `unit`, `ref`, `delegation`, `term`, `clause`, `sym`, `lean`, `rule` and
`analysis:<kind>` for the kinds of notes and findings.

**Per record**, the chain is completed by:

| record | where |
|---|---|
| any unit | its uid; `meta.mst`, `meta.source` and the corpus pin |
| reference, delegation | `via` (the rule of the parser); `api` (law.go.kr result; absent = not checked) |
| defined term | `terms.tsv` `form`, `scope` |
| norm, sanction, deeming | the lineage line of its article (`src` up to the article) |
| symbol | `vocab.origin` |
| Lean declaration | `lean/index.json` `fixes`; `meta.lean_check`; the lineage line of its article (`lean_omitted`) |

`lineage.jsonl` (one line per article, sorted by article uid): `article`; for a model answer `model, round,
custom_id, batch, message, submitted, in_tok, out_tok, stop, mapped` (how the answer was assigned to the article:
`confirmed`, `index`, `evidence`), `tries, answers, request_errors`; `accepted_by` (`validator` as answered, or
`recheck` with the autofix parser; absent = not accepted), `first_ok`, `vocab_dropped` (declarations of the answer
the code removed), `code_skipped` (slots the code turned into skips); `gate` (`result, checks, detail,
mapping_suspect`); `grounding` (`[slot, field, term, where]` of terms not found in the text; `[]` = checked, none);
`citations` (`missing_in_sym`, `only_in_sym`); `rule_fill` (a rule fill of the answer exists in the extract run; the
shown record does not include it); `api_only` (`[law, article, class]` cited according to law.go.kr and not in the
graph); `lean_omitted`.

`rules.jsonl`: `type` (`sanction`, `mutatis`, `deeming_official`, `delegation`, `admrule_delegation`,
`sanction_difference`), `rule` (name/version), `unit`, the values the rule decided (`status`, `why`, `amounts`,
`targets`, `breach`, …) and for a difference `rule_value` / `model_value`. Statute text is not carried: sentences and
phrases are `[start, end)` in the unit text (`span`, `who_span`, …).

**Inputs.** Besides the enumerate, graph, clauses, analysis and sym runs, `--run` takes (all optional) a gate run
(lawlean-ml), a `verify-refs` run, a `lawgo-network` run, an `extract_rules` run, a `sym_lean_compile` run,
`q2_grounding` and `q2_citations` runs. The gate run must have been made from the same `answers.jsonl`.

**Not recorded by the current runs** (shown as such): the prompt text or hash and the request parameters
(max_tokens, temperature, effort, thinking) of the message batches, and the commit that sent them; which validator
repair applied to an accepted answer at recheck (only run totals); which batch an answer came from when two share
`custom_id` and size; a compile result of the exported Lean files; the run id of analyses made outside a
`lawlean.run/v1` directory.

## 9. Analyses tree (`analyses/`, MP2, PD1, RD1)

Written by `scripts/export_analyses.py` (`lawlean-cli export analyses`) into the data tree, next to `laws/` and `index/`,
and checked by `check_export` (`schemas/validate.py`, `check_analyses`). It is not part of `export.json`.
All files are plain text, UTF-8, LF; `.json` and `.jsonl` are compact with sorted keys; TSV follows §6 rules; a file
over the limit is sharded as in §4. Statute text is not exported (§ intro): text columns and article headings are
removed, readers take text from the pinned corpus by uid.

```
analyses/manifest.json                      lawlean.analyses/v1 (schemas/analyses.v1.json), indent-1 canonical JSON
analyses/map/lawmap.light.json              first paint: domains, groups, nodes, edges [src,dst,kind,n] without samples
analyses/map/lawmap.samples.json            lazy: {"samples": {"src|dst|kind": [[unit, …], …]}}
analyses/map/delegation_levels.by_domain.tsv  delegations of a domain by target level (below)
analyses/map/delegation_levels.by_law.tsv     the same per law (law_uid)
analyses/map/lawmap.lineage.json            lazy: {"lineage": {node uid: {domain, parent, source}}}, read when a node is opened
analyses/pa/<family>/<table>.tsv            PA tables, law_metrics.* included; counts.json (with precision), stats.json
analyses/re/bundles/<nnn>.jsonl             shards of consecutive laws; per law a header line {"kind":"law","law","effective"}, then one line per article
analyses/re/impact/<nnn>.jsonl              amendment impact per article (compact keys, below)
analyses/re/impact_units/<nnn>.jsonl        … per unit
analyses/re/obligations/<nnn>.jsonl         one line per law
analyses/re/status/<nnn>.jsonl              court status rows and clause-level in-force flags per law (RV5b, below)
analyses/re/<kind>/index.tsv                law_uid, file: which shard(s) hold a law (a law over the file limit has several rows)
analyses/re/titles.tsv                      id, title: one lookup for every id the re/ files name (laws L…, administrative rules R…, ordinances O…)

```

**Manifest.** `inputs` (run id, stage, sha256 of the run manifest and of every exported source file; a directory of
files by one digest), `judge_inputs` (independent judge files with sha256), `exporter` (`commit`, `dirty` always
false), `budgets`, `holds`, `labels`, `families` (per PA family: `stage`, `run_id`, `kind`, `label`, `precision`) and
`files` (`path`, `bytes`, `gz_bytes`, `sha256`, `family`), and `superseded_inputs`. Each entry of `inputs` also records the
run's code (`code_commit`, `code_dirty`) and the graph run it read (`graph_run`); when that graph run has since been
superseded the input has `graph_superseded_by`, and `superseded_inputs` = `{note, runs: [{run_id, graph_run, superseded_by}]}`
lists those inputs so a reader knows which tables wait for a rerun. `check_export` fails an input that reads a superseded
graph run and is not listed. No host names or absolute paths.

**Precision of held outputs.** The judge details of a held output are never published: no file name, item rows, selection or
seed. A family whose independent sample judged only held outputs carries totals only (`held_outputs: true`, counts, round,
`note`); a family whose own sample covered only held outputs has `lane` null and the reason in `precision.lane_note` and the
label. `check_export` fails a judge block, a `counts.json` or a manifest family that names a held file or shows item rows of it.

**Precision.** `counts.json` of a PA family carries `precision` = `{lane, independent, note}`. `lane` is the stage's
own self-judged block; `independent` is the seeded sample of the independent judge (`judged_by: independent`, with the
items' uid, verdict and reason); either is null with a `note` when none exists. Findings are review candidates; the
style rules S01-S13 are drafting practice and carry the basis `practice (unverified)`.

**Holds.** `schemas/analyses.rules.json` is the single list, read by the exporter and by `check_export`: held families
or files (with reasons), held columns, forbidden name patterns (`*.provisional.*`, `*ratio*`, `*scatter*`: PA5
penalty-ratio outputs, not published until the owner confirms the ratio) and forbidden columns (statute text). Lifting a
hold means editing that file in a commit that gives the reason. `check_export` fails on any such file, column or
JSON key, on an input run of a held stage, and on a manifest whose `holds` differ from the file.

**Budgets.** `budgets.total_gz_bytes` (gzip level 9, as served by Pages), per-file raw (5,000,000) and gzip bytes, listed
exceptions, and a cap per family. `check_export` recomputes sizes, compares them with the manifest and fails over a budget.

**Reader bundles (RD1).** Statute text, article headings, sentences and citation words are removed from the RE1 bundles, so what is
published is the structure the viewer needs (준용 targets by uid, terms, delegation chains, effective-date facts);
law-level `effective` fields, equal on every article, are stored once in the first line. Articles without any part
(no 준용, term, delegation or date content) are omitted; a reader treats an absent article as empty.

**Compaction (raw-in-git budget).** `budgets.total_raw_bytes` (250,000,000) and `family_raw_bytes` limit what the git
history carries; `check_export` enforces and reports them per family. In `re/` files a key whose value is null, false, an
empty list or object or "" is absent: a reader treats absence as empty. Dropped because derivable: counts of listed items,
`parts`, `law`, `article` and `law_kind` where the uid or a list item gives them, `cites` equal to the article itself.
Impact files keep depth-1 entries only (deeper levels follow from them; `c` holds the counts per depth). Impact keys:
`u` uid, `a` entries `[article, kind, via, src_units, target_units]`, `c` counts per depth, `d` deleted, `l` later text,
`t` entries truncated, `lw` lower rules `[kind, level, unit, instrument, dst, via, what, link, target_kind, uncertain,
issuer]`; unit files: `u`, `e` entries `[src, kind, via]`, `t`. In `pa/` files a column equal to another
(`article` = `uid`) and columns derivable by joining `law_uid` with `law_metrics.*` (law, law_kind, ministry of the
delegation table) are not repeated.

**Relative ids and codes in `re/` files.** Inside a record, an id that is the record's own uid or begins with it and a dot is
written `~` plus the rest (`~.P1`); the same for the law's uid with `^` (`^.A2.I3`). The keys `u`, `uid` and `law` are
never shortened. A `why` text of the rule table is written as its code (`manifest.json` `codes.why`). `defined_law` is
dropped (it is the law part of `defined_in`).

`in_force` and `later_text` of a bundle article are given in the law's header line when they are the same for every article of
the law (absent = false); otherwise each article carries them. Impact lower rules `lw` are rows
`[kind, level, unit, instrument, dst, via, link, target_kind, uncertain, issuer]` without trailing empty values; the `what`
label of a delegation is in the bundle of the same article. `pa/abbrev/items.tsv` has a `label` column: the
`before_definition_article` rows are `informational` (citing an article by its number before the definition is normal
drafting, not a defect; a view must say so), the others `review_candidate`.

**Status (`re/status/`, RV5b).** `re/status/<nnn>.jsonl` holds, per law, the court status rows of the Constitutional Court
notes (stage `cc_status`, `cc_status.jsonl`) and the unit in-force flags (stage `01_enumerate`, `units.jsonl` keys `in_force`,
`effective`, `flag_basis`); `re/status/index.tsv` (`law_uid`, `file`, sorted, shards of consecutive laws like the other `re/`
kinds) names the shard of a law. A line is one of

- `{"row":"cc","target","kind",...}`: one court note. Keys of a `cc_status.jsonl` row: `target` (the article or unit uid), `kind`
  (`unconstitutional`, `nonconforming`, `limited_unconstitutional`, `limited_constitutional`, `other`), and when known `decided`,
  `case_no`, `deadline`, `legislative_action` (개정, 삭제, 전문개정, 신설), `action_date`, `part`, `raw` (the note, up to 300 characters),
  `source`, `result` (the Korean word of the decision). `law_uid`, `article` and `effective` are derivable and left out; null and
  empty values are absent.
- `{"row":"flag","uid","in_force","basis","effective"}`: `in_force` boolean, `basis` one of `clause` (a 부칙 clause names the
  paragraph or item), `article` (the article's own date) or `law` (every version of the law takes effect later),
  `effective` an ISO date. Only flags that say something are written: not in force, or dated by a clause or the law. A unit with no
  row is "not recorded", never "in force" or "no ruling". The clause text (`clause` of `unitdates.flag_units`) is statute text and
  is not exported.

The exporter writes `re/status/` only when an adopted `cc_status` run exists (family `re_status`, both runs listed in `inputs`);
the enumerate run adds the flags. `check_export` reads every line: only the keys above, the kinds above, boolean `in_force`,
and every uid belongs to a law that the index maps to that shard. Findings are review candidates: the reading view says what the
data set records, not what the text means now.

**Titles (`re/titles.tsv`).** The `re/` files carry no titles (title, law_title, dst_title, label are dropped from every
row). `re/titles.tsv` (`id`, `title`, sorted by id, TSV rules of §6) maps every law, administrative rule and ordinance id
that a bundle or an impact lower list names to its title once (law titles from the bundles and the law map; titles of
administrative rules and ordinances from the lawgo edges of the newest adopted graph run, which is listed in the manifest
inputs); a viewer joins it on load. A title is a law title, never an article heading. An id
without a row has no title in the source run; the viewer shows the id. Article labels are derived: `제<n>조` with `의<m>`
for a uid `….A<n>_<m>`.

**Lower-article ids in bundles.** A `delegation.lower_articles` entry names the lower law (`law`) and the units (`units`)
of it that carry the rule. The article of a unit is the unit uid cut after its `A<n>` or `A<n>_<m>` segment
(`L004656.A7.P1.I2` is in article `L004656.A7`); a reader takes the set of those prefixes. Ids are not repeated in
the file because they follow from `units`.

**Bodies (`b`) of impact rows.** Impact rows have no `b` key (it was always empty). Bodies named by 설치/둔다 patterns are the
`pa/bodies/` registry (`bodies.tsv`, `law_metrics.bodies.tsv`), joined on `law_uid`.

**Law key of the law_metrics tables.** Every `pa/<family>/law_metrics.<family>.tsv` has the law uid in its first
column named `law_uid` (the other columns follow the run). Other PA tables keep their own key names (`uid` may be an
article or a unit uid there).

**Law map files.** `lawmap.light.json` (first paint) holds the nodes without their `lineage`; its `node_lineage_file` names
`lawmap.lineage.json`, which maps a node uid to the lineage object that was in the node. The file has two top-level keys:
`key` (the text `node uid`, naming what the keys of `lineage` are) and `lineage` (`{node uid: {domain, parent, source}}`).

**Compression.** In the git tree of the data repository every file under `analyses/` is plain text (names as listed
above, `manifest.json` included). The published Pages site stores every one of them gzip-compressed as `<path>.gz` only
(level 9, `manifest.json.gz` included; `gz_bytes` of the manifest is that size); there is no plain copy beside it. A
client therefore requests `<path>.gz` first and `<path>` when that is absent (a checkout, a local server on the tree).
**Node level.** Every node of `lawmap.light.json` has `level`, one of the ids in the file's `levels` list (`law` 법률 and
older instruments such as 헌법, 군정법령; `presidential_decree` 대통령령; `pm_decree` 총리령 and 각령; `ministry_decree`
…부령; `rule` …규칙 of the courts, assemblies and commissions). `kind` stays the corpus string. `admrule` and `ordinance`
are in the list for the delegation tables; they are not map nodes.

**Delegations by target level.** `map/delegation_levels.by_domain.tsv` (`domain`) and `.by_law.tsv` (`law_uid`, laws with
at least one delegation) count the delegation rows of the impact `lower` lists (§9 impact files) of the law(s) by the level
of the target: `law`, `decree` (대통령령, 총리령, 각령), `ministry_decree` (부령, 공동부령), `institution_rule` (court,
assembly and commission 규칙), `admrule` (행정규칙: 고시, 훈령, 예규 …), `ordinance` (조례, 교육규칙), `unresolved`, and
`total`. A target with an id is classified by it (a law id by the `level` of its node, `R` ids as `admrule`, `O` ids as
`ordinance`); a row without a resolved target is classified by its instrument word, or counted as `unresolved`. The domain
is the domain of the delegating law's node.

**Bodies and titles.** `pa/bodies/bodies.tsv` has no sentence excerpt (statute text is not exported); `creator_uid` is the
unit that creates the body and `src_uid` of `body_edges.tsv` the unit that names it, so a reader takes the sentence from the
pinned corpus. Law ids of both tables (`creator_law_uid`, `src_law`) are resolved by `re/titles.tsv`, which holds every law
node of the map as well as the ids named by the bundles.

**Precision text.** Each family in `manifest.json` has `precision_label` = `{lane, independent, text}`, ready to show: the
self-judged and the independent result in one line each (counts, date, round, the judged file) and both joined in `text`
(the family `note` when there is neither). When the independent sample was judged on a held output (the penalty outliers),
the text says that it does not describe the published tables. The structured numbers stay in `precision`.

## 10. Interpretation tree (`interp/`)

Optional. Per-law and per-study stage indexes with content-addressed blobs of the interpretation outputs (four producer tracks,
`studies/`). Layout and redaction: `docs/interp-export.md`; the viewer reads it through `InterpReader` (`datasource.ts`). `.lean`
blobs are in the Lean tree at the same path; raw message batches are not on the Pages site. A packed tree stores each file as
`<name>.gz`. A data set without it gives empty results.
