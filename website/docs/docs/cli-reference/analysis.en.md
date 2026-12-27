# `lawlean-cli analysis`

Rule-based analyses over the corpus and the graph.

| Commands | Summary |
|---|---|
| [`adr-measure`](#analysis-adr-measure) | Measurements quoted in the architecture decision records (Q3.2) |
| [`analyses`](#analysis-analyses) | Rule-based analyses on the graph |
| [`annex-calc`](#analysis-annex-calc) | Lookups and calculations on the annex tables |
| [`annex-ceilings`](#analysis-annex-ceilings) | Statutory maxima named by the annexes |
| [`annex-check`](#analysis-annex-check) | Sampled annex cells for checking |
| [`annex-fetch`](#analysis-annex-fetch) | Fetch the pinned annex files the collection does not hold |
| [`annex-ordinance-fines`](#analysis-annex-ordinance-fines) | Ordinance fines above the 1,000만원 ceiling, in the text and the annexes |
| [`annex-refs`](#analysis-annex-refs) | References to annex numbers that are not listed (F1) |
| [`annex-rules`](#analysis-annex-rules) | Rules of the annexes' general rules and remarks |
| [`annex-sanction-tables`](#analysis-annex-sanction-tables) | Sanction-standard annex tables: amounts against the statute's ceiling, cited articles |
| [`annex-tables`](#analysis-annex-tables) | Typed tables of the annexes |
| [`annex-text`](#analysis-annex-text) | Text and tables of every pinned annex |
| [`annot-evidence`](#analysis-annot-evidence) | Evidence features for the annotation store: penalty provisions that cite a span, stated invalidity, official English wording when cached; coverage and association with the labels |
| [`annot-import`](#analysis-annot-import) | Import the modality label studies into the span-keyed annotation store: each label on its predicate span of the pinned text, unmatched lines with a reason (NM1) |
| [`annot-irscore`](#analysis-annot-irscore) | Score the norms of an existing sym run against the annotation store: `kind`, `polarity`, `bearer` and numbers per labelled clause, with a rerun list (no model call) |
| [`annot-merge`](#analysis-annot-merge) | Merge labels written for annotation packets: same-model and cross-model `kappa`, `tiers`, `control` drift alarm, minimal pairs; calls no model |
| [`annot-packets`](#analysis-annot-packets) | Blind labelling packets from the annotation store: random agreement sample, known-answer controls, a variant without script hints, minimal pairs, adjudication; calls no model |
| [`annot-readings`](#analysis-annot-readings) | Check the reading table against the annotation store: every label of the store has exactly one row; --review lists clauses to decide |
| [`annot-report`](#analysis-annot-report) | Label shares of the annotation store, sample and weighted, with intervals, by text state and supplementary provisions, tier counts and agreement |
| [`annot-rules`](#analysis-annot-rules) | Decision list learned from the annotation store: rules accepted on held-out lines, test precision with intervals, coverage and the residual that still needs a labeller |
| [`base-vocab`](#analysis-base-vocab) | Links from the corpus to the base vocabulary |
| [`base-vocab-build`](#analysis-base-vocab-build) | Build the base vocabulary files |
| [`cannot-study`](#analysis-cannot-study) | Every '<verb> 수 없다' form of the pinned corpus by the verb it attaches to, with labelling packets (HS1; the cannot modality of modal-study) |
| [`cc-status`](#analysis-cc-status) | Constitutional Court notes on articles (XK3) |
| [`clauses`](#analysis-clauses) | Clause split and particle role candidates (Q1.2) |
| [`codes-build`](#analysis-codes-build) | Build one chunk IR of a basic code into Lean and unit records; optionally accept it and run lake (F6.3) |
| [`codes-build-brief`](#analysis-codes-build-brief) | Run directory and brief (system and task `prompts`, `vocabulary`, `lineage`) for one chunk of a basic code (F6.4) |
| [`codes-build-check`](#analysis-codes-build-check) | Check one chunk IR of a basic code: parse, coverage, cross-references, vocabulary (F6.3) |
| [`codes-build-coverage`](#analysis-codes-build-coverage) | Code-level coverage of the accepted IR of a basic code (F6.3) |
| [`codes-build-init`](#analysis-codes-build-init) | Write the empty Lean module of a basic code (registry, review sheet) from the accepted IR (F6.3) |
| [`codes-chunks`](#analysis-codes-chunks) | Ordered chunks of about 20 live articles per code, cut at part/chapter/section boundaries, with a resumable state.json (F6.5) |
| [`codes-free-all`](#analysis-codes-free-all) | Coverage, lineage and check of a no-harness run in one run directory (FN3 + FN4 + FN5) |
| [`codes-free-check`](#analysis-codes-free-check) | Compile a no-harness run (file or Lake project), extract relations between readings, flag files without a satisfiable theorem (FN5) |
| [`codes-free-coverage`](#analysis-codes-free-coverage) | Which 조/항/호 units of a units listing a no-harness Lean file covers: `covered`, `likely`, `missing`, `with` the evidence (FN3) |
| [`codes-free-join`](#analysis-codes-free-join) | Join no-harness findings (relations, NOTES candidates) with harness findings (IR candidates, judge verdicts) per unit: agree, free-only, harness-only, conflict; findings.jsonl for the findings flow (FN6) |
| [`codes-free-notes-check`](#analysis-codes-free-notes-check) | Validate a no-harness run's NOTES files against the NOTES schema and the Lean sources (FR2) |
| [`codes-free-postpass`](#analysis-codes-free-postpass) | Post-pass checklist of a no-harness run per module and article: unproved readings, sorry/axiom, count and name claims of the notes that the Lean file contradicts, stale cross-references, coverage gaps (FN2) |
| [`codes-free-record`](#analysis-codes-free-record) | Lineage block (model, prompt and file `hashes`, `toolchain`, `axioms` per theorem, counts) for a no-harness run manifest (FN4) |
| [`codes-free-review`](#analysis-codes-free-review) | Review record of a no-harness run: review.jsonl per article and review_sheet.md (FR3) |
| [`codes-free-vocab`](#analysis-codes-free-vocab) | Shared vocabulary candidates across the modules of a no-harness run (`types`, `constructors`, `Reading` `names`, `holders`, `quoted` terms) linked to the terms layer (FN8) |
| [`codes-judge-packets`](#analysis-codes-judge-packets) | Seeded stratified sample of basic-code units and blind judge packets with rubric and seeded mutants (F6.6) |
| [`codes-judge-read`](#analysis-codes-judge-read) | Read the judge verdict files and print the summary (F6.6) |
| [`codes-record-check`](#analysis-codes-record-check) | Validate interpretation records (units.jsonl) of the basic codes against schemas/codes_unit.v1.json (F6.2) |
| [`codes-units`](#analysis-codes-units) | Exact unit list of the six basic codes at the corpus pin: ids, normalized text hashes, deleted flags, addenda future tags (F6.1) |
| [`conflicts`](#analysis-conflicts) | Conflict candidates and report |
| [`decompose`](#analysis-decompose) | Split sentences into clauses |
| [`ext-analyses`](#analysis-ext-analyses) | Analyses across rules, ordinances and precedents |
| [`extract-rules`](#analysis-extract-rules) | Extract by rule what needs no model: `sanctions`, `delegations`, `comparisons` |
| [`foundation-measure`](#analysis-foundation-measure) | Measure how sym answers name their predicates (ADR 0004) |
| [`gosi-link`](#analysis-gosi-link) | Link administrative rules to the statute provisions that delegate to them (Q3.1) |
| [`implicit-terms`](#analysis-implicit-terms) | Implicit cross-law term links |
| [`interp-bai`](#analysis-interp-bai) | Audit-office pre-consulting opinions against the provisions they cite (E8) |
| [`interp-bodies`](#analysis-interp-bodies) | Interpreting bodies against the ministries of the cited laws (E6) |
| [`interp-cases`](#analysis-interp-cases) | Official interpretations as candidate test cases for the pilot laws (E4) |
| [`interp-index`](#analysis-interp-index) | Article-level index of interpretations (E1) |
| [`interp-stale`](#analysis-interp-stale) | Interpretations that the law has outrun (E5) |
| [`interp-vs-findings`](#analysis-interp-vs-findings) | Review candidates on interpreted provisions (E2) |
| [`interp-vs-questions`](#analysis-interp-vs-questions) | Interpretations that bear on the open questions of the review sheet (E3) |
| [`ir-prompt-trial`](#analysis-ir-prompt-trial) | Trial of sym prompt versions on a labelled sample: targets, seeded DEV/TEST/EFFECT lists, self-contained request packets, scoring of the answer files with intervals and McNemar counts; calls no model |
| [`law-dates`](#analysis-law-dates) | Date table of the pinned snapshot and date-based queries (Q1.1) |
| [`legal-checks`](#analysis-legal-checks) | Statute-specific structures and checks |
| [`modal-study`](#analysis-modal-study) | Clause-final predicates of every modality of the harness (`prohibition`, `cannot`, `obligation`, `may`, `negation`, `deeming`, `presumption`, `declarative`) by verb, a seeded stratified sample, labelling packets and an open-coding sample per modality (HS3) |
| [`modality-diff`](#analysis-modality-diff) | Changed modality classes between two snapshots, with counts, examples and a seeded sample (NM3) |
| [`modality-score`](#analysis-modality-score) | Precision and recall of the modality detector per class against a span-keyed label store, per tier (NM3) |
| [`modality-snapshot`](#analysis-modality-snapshot) | Record the class the modality detector gives every clause of the pinned legalize-kr text (NM3) |
| [`numeric-ranges`](#analysis-numeric-ranges) | Decree values against the statutory range on delegation edges, and per-concept distributions split by in-force status (XK11+XK13) |
| [`numeric-ranges-sample`](#analysis-numeric-ranges-sample) | Seeded sample of 30 items per class from a numeric-ranges run, for an independent judge (XK11+XK13) |
| [`official-aliases`](#analysis-official-aliases) | Official short law names against the graph (C1) |
| [`official-amend-stats`](#analysis-official-amend-stats) | Amendment statistics |
| [`official-amendment-content`](#analysis-official-amendment-content) | What the latest amendment of each law changed |
| [`official-annex-sanctions`](#analysis-official-annex-sanctions) | Duties sanctioned through an annex |
| [`official-annex-stats`](#analysis-official-annex-stats) | Annex counts per instrument |
| [`official-article-dates`](#analysis-official-article-dates) | Article-level effective dates |
| [`official-batch-corpus`](#analysis-official-batch-corpus) | Corpus version of the submitted batches |
| [`official-citation-marks`](#analysis-official-citation-marks) | Citations marked in the delegation answers |
| [`official-constitutional`](#analysis-official-constitutional) | Constitutional decisions cited by amendments |
| [`official-cross-ministry`](#analysis-official-cross-ministry) | Delegation across ministries |
| [`official-definitions`](#analysis-official-definitions) | Recall of our definition extraction against the official dictionary (D1) |
| [`official-delegation-agreement`](#analysis-official-delegation-agreement) | Delegation agreement per class |
| [`official-delegation-depth`](#analysis-official-delegation-depth) | Delegation chain depth and fan-out |
| [`official-delegation-lag`](#analysis-official-delegation-lag) | Delegated legislation lag |
| [`official-deleted-refs`](#analysis-official-deleted-refs) | References to repealed or deleted instruments |
| [`official-english-lag`](#analysis-official-english-lag) | Lag of the English versions |
| [`official-everyday-terms`](#analysis-official-everyday-terms) | Everyday terms and their legal terms (D6) |
| [`official-hierarchy`](#analysis-official-hierarchy) | Law hierarchy against law.go.kr lsStmd |
| [`official-history-stats`](#analysis-official-history-stats) | Amendment history statistics from every version |
| [`official-homonyms`](#analysis-official-homonyms) | Homonyms among official definitions (D4) |
| [`official-lex-specialis`](#analysis-official-lex-specialis) | Special and general law pairs |
| [`official-list-topics`](#analysis-official-list-topics) | Topics of list-only interpretations |
| [`official-local-coverage`](#analysis-official-local-coverage) | Local implementation coverage of delegating statute articles |
| [`official-notice-delegation`](#analysis-official-notice-delegation) | Delegations to admin rules (고시) and their resolution |
| [`official-oldnew-agreement`](#analysis-official-oldnew-agreement) | Our history diff against the official old/new tables |
| [`official-ordinance-basis`](#analysis-official-ordinance-basis) | Ordinance articles without a statutory basis |
| [`official-ordinance-delegation`](#analysis-official-ordinance-delegation) | Statute articles and the ordinance articles law.go.kr links to them |
| [`official-ordinance-deviation`](#analysis-official-ordinance-deviation) | Deviation from the standard ordinance |
| [`official-ordinance-reasons`](#analysis-official-ordinance-reasons) | Amendment reasons of ordinances |
| [`official-outside-definitions`](#analysis-official-outside-definitions) | Terms used in a law that only other laws define (D3) |
| [`official-parallel-articles`](#analysis-official-parallel-articles) | Korean-English parallel articles and glossary candidates |
| [`official-redelegation`](#analysis-official-redelegation) | Re-delegation candidates |
| [`official-relation-types`](#analysis-official-relation-types) | Relation types between laws and the citation graph |
| [`official-renames`](#analysis-official-renames) | Citations of old law titles (C2) |
| [`official-renumbering`](#analysis-official-renumbering) | Article renumbering |
| [`official-repealed`](#analysis-official-repealed) | Pinned laws missing from the current law list |
| [`official-review-deadline`](#analysis-official-review-deadline) | Review deadlines of administrative rules |
| [`official-rule-amendments`](#analysis-official-rule-amendments) | What the latest amendment of each rule changed |
| [`official-rule-owners`](#analysis-official-rule-owners) | Ownership and contacts of administrative rules |
| [`official-rule-pins`](#analysis-official-rule-pins) | Pin freshness of rules and ordinances |
| [`official-term-conflicts`](#analysis-official-term-conflicts) | Terms with differing official definitions (D2) |
| [`official-term-scope`](#analysis-official-term-scope) | Defined terms used outside the scope of their definition |
| [`official-term-translations`](#analysis-official-term-translations) | English renderings of the same legal term |
| [`official-unknown-words`](#analysis-official-unknown-words) | Triage of words not found in their law (D5) |
| [`open-texture`](#analysis-open-texture) | Open-texture registry |
| [`predicates`](#analysis-predicates) | Clause-final predicates and action families |
| [`prefilter`](#analysis-prefilter) | Rule routes over the pinned corpora (T0 prefilter) |
| [`q5-compare`](#analysis-q5-compare) | Compare sym answers across the corpus (Q5) |
| [`q5-corpus`](#analysis-q5-corpus) | Corpus measurements for Q5 |
| [`quantities`](#analysis-quantities) | Numbers in sym answers as typed values (N1.1) |
| [`quantity-anchor`](#analysis-quantity-anchor) | Numbers of the statute text against the numbers of the IR/Lean, per unit and law (XK6 step 1) |
| [`reader-bundle`](#analysis-reader-bundle) | Article reading bundles: 준용 `targets`, `terms`, `delegation` chain, 부칙, decisions (RE1) |
| [`reader-impact`](#analysis-reader-impact) | Amendment impact index: what depends on each article, to what depth (RE3) |
| [`reader-lint`](#analysis-reader-lint) | Draft lint: `complexity`, `style`, `abbreviations`, `delegation` scope and citations of pasted draft text (RE5) |
| [`reader-obligations`](#analysis-reader-obligations) | Per-actor obligation sheets: `filings`, `deadlines`, `forms`, `sanctions` (RE2) |
| [`reader-similar`](#analysis-reader-similar) | Similar-provision finder: nearest boilerplate cluster members and the majority form (RE4) |
| [`signal-validation`](#analysis-signal-validation) | Do our review signals line up with outside evidence? (N8) |
| [`structure-baseline`](#analysis-structure-baseline) | Deterministic structure baseline (`condition`, `exception`, `effect`, `ending` class from the Kiwi clause split) against the IR norm fields per 본문/항, with a disagreement list for selective reruns (XK8) |
| [`survey-abbrev`](#analysis-survey-abbrev) | Defined-term and abbreviation consistency review candidates (PA4) |
| [`survey-bodies`](#analysis-survey-bodies) | Registry of bodies created by statute, who refers to them, near-duplicate names (PA9) |
| [`survey-boilerplate`](#analysis-survey-boilerplate) | Boilerplate clusters (shingles + MinHash), deviants and 양벌규정 without the due-care proviso (PA6) |
| [`survey-complexity`](#analysis-survey-complexity) | Article complexity metrics and composite score by law, ministry and year (PA2) |
| [`survey-delegation-scope`](#analysis-survey-delegation-scope) | Scope classes of the delegations: `stated`, `partial`, `blanket`, `procedure` (PA7) |
| [`survey-holders`](#analysis-survey-holders) | Holder changes between neighbouring paragraphs (국민 vs 누구든지, 형사피고인 vs 형사피의자) as review candidates (FN7) |
| [`survey-legal-checks`](#analysis-survey-legal-checks) | Stage 03d on the graph run: periods, deeming, 준용, transitional rules, court annotations (input of PA8) |
| [`survey-network`](#analysis-survey-network) | Law and article network: degree, PageRank, k-core, `betweenness`, `communities`, `reading` burden (PA1) |
| [`survey-penalty`](#analysis-survey-penalty) | Penalty proportionality on sanction records; provisional, owner must confirm the ratio table (PA5) |
| [`survey-procedure-periods`](#analysis-survey-procedure-periods) | The same procedure with different periods, by procedure noun, with the outliers (PA8) |
| [`survey-style`](#analysis-survey-style) | Plain-statute wording rule hits per law and ministry, from a sourced rule table (PA3) |
| [`sym-analyze`](#analysis-sym-analyze) | `Word`, `citation`, `closure` and grounding analyses of a recovered sym run (Q2) |
| [`tax-chain`](#analysis-tax-chain) | Tax computation chain of the pilot law: quantity `nodes`, `operation`, `delegation`, `reference` and overlay edges, exact rate tables, review-candidate checks (TX1, TX2) |
| [`tax-lean-spec`](#analysis-tax-lean-spec) | Generate (or check) the Lean constants of the 소득세법 제55조 rate table from the corpus text (TX3) |
| [`tax-ops`](#analysis-tax-ops) | Arithmetic phrase forms of the pilot tax law and its companions, with coverage counts and a sample for a judge (TX0) |
| [`temporal`](#analysis-temporal) | Time axis over the version chain (needs full history) |
| [`term-clusters`](#analysis-term-clusters) | Frequent terms and clusters |
| [`term-types`](#analysis-term-types) | Rule-based term types |
| [`terms-apply`](#analysis-terms-apply) | Term relations: add outcome columns (`explained`, `provisional`, `open`, `no` relation) to the candidates of a holders survey run; no candidate is dropped |
| [`terms-build`](#analysis-terms-build) | Term relations: check the data files (vocab/terms) against the pinned graph, derive the closure with provenance and write a terms run |
| [`terms-check`](#analysis-terms-check) | Term relations: consistency checks C0-C8 of a terms run (strict-subset cycles, disjoint vs `subset`, `scope`, `sources`, `readings`); exit code 1 on a conflict |
| [`terms-lean`](#analysis-terms-lean) | Term relations: generate the Lean modules Lawlean.Terms (relations as hypothesis bundles by status, disputed readings as alternative Props) and optionally build them |
| [`terms-status`](#analysis-terms-status) | Term relations: counts by type and status, open relations and the head of the worklist of a terms run |
| [`terms-treaty-lean`](#analysis-terms-treaty-lean) | Treaty extension: generate the Lean modules Lawlean.Treaty from a treaty_ext run (treaty provisions as units, holdsByTreaty per record with its verdict, domestic effect as an open hypothesis) and optionally build them |
| [`translation-status`](#analysis-translation-status) | Translation status per unit (typed, structural-only, `opaque`, `unsplit`, `skipped`) with numeric anchor coverage (XK9) |
| [`treaty-implementation`](#analysis-treaty-implementation) | Statutes that implement treaties (G2) |
| [`treaty-refs`](#analysis-treaty-refs) | Treaty names in statutes against the law.go.kr treaty records (G1) |
| [`unit-cycles`](#analysis-unit-cycles) | Cycles at article and unit level |
| [`verbs`](#analysis-verbs) | Legal verb lexicon candidates (Q1.3) |

### `analysis adr-measure` { #analysis-adr-measure }

Measurements quoted in the architecture decision records (Q3.2)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.adr-measure">Command flow</a>

**Examples**

```bash
lawlean-cli analysis adr-measure
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--statutes` | `path` |  |  | free path | Directory or run with the statute texts. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis analyses` { #analysis-analyses }

Rule-based analyses on the graph

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.analyses">Command flow</a>

Rule-based analyses on the graph. Reads the outputs of earlier runs: `edges`, `law_graph`, `laws`, `term_uses`, `terms`, `units` (the current run of the producing stage unless --input-run names another). Writes: `analysis`.

**Examples**

```bash
lawlean-cli analysis analyses
lawlean-cli analysis analyses --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--today` | `string` |  |  | free date | YYYY-MM-DD; default: the corpus pin date |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--note` | `string` |  |  | free text | Free text recorded in the run manifest. |
| `--supersedes` | `string` |  |  | free text | Id of the run this run replaces, recorded in the manifest. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-calc` { #analysis-annex-calc }

Lookups and calculations on the annex tables

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.annex-calc">Command flow</a>

Lookups and calculations on the annex tables. Reads the outputs of earlier runs: `annex_tables` (the current run of the producing stage unless --input-run names another). Writes: `annex_calc`.

**Examples**

```bash
lawlean-cli analysis annex-calc
lawlean-cli analysis annex-calc --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--queries` | `string` |  |  | free text | Queries file (JSON lines) to answer from the annex tables; without it the cells are counted. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Rows per class written to sample.jsonl for hand judgement (default 30). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-ceilings` { #analysis-annex-ceilings }

Statutory maxima named by the annexes

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.annex-ceilings">Command flow</a>

Statutory maxima named by the annexes. Reads the outputs of earlier runs: `annex_rules`, `annex_tables`, `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `annex_ceilings`.

**Examples**

```bash
lawlean-cli analysis annex-ceilings
lawlean-cli analysis annex-ceilings --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Rows per class written to sample.jsonl for hand judgement (default 30). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-check` { #analysis-annex-check }

Sampled annex cells for checking

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.annex-check">Command flow</a>

Sampled annex cells for checking. Reads the outputs of earlier runs: `annex_tables` (the current run of the producing stage unless --input-run names another). Writes: `annex_check`.

**Examples**

```bash
lawlean-cli analysis annex-check
lawlean-cli analysis annex-check --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--files` | `string` |  |  | free text | Directory of the collected annex files; default: <law.go.kr cache>/files. |
| `--annexes` | `integer` |  |  | free number | Annexes to sample (default 60). |
| `--cells` | `integer` |  |  | free number | Typed value cells per sampled annex (default 5). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-fetch` { #analysis-annex-fetch }

Fetch the pinned annex files the collection does not hold

Kind: stage (writes a run with a manifest); Resource class: `io`

<a href="../command-flow/#analysis.annex-fetch">Command flow</a>

Fetch the pinned annex files the collection does not hold. Writes: `annex_fetch`.

**Examples**

```bash
lawlean-cli analysis annex-fetch
lawlean-cli analysis annex-fetch --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--dry-run` | `boolean` |  |  | switch | Count the missing files only; no request. |
| `--include-deleted` | `boolean` |  |  | switch | Also fetch annexes the pinned title says are deleted. |
| `--retry-failed` | `boolean` |  |  | switch | Ask again for items that failed for a permanent cause. |
| `--workers` | `integer` |  |  | free number | Download workers, 1 or 2. |
| `--gap` | `number` |  |  | free number | Pause of each worker between downloads, 0.5 s or more. |
| `--limit` | `integer` |  |  | free number | Stop after this many requests (0: all). |
| `--retries` | `integer` |  |  | free number | How many times a failed request is tried again. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-ordinance-fines` { #analysis-annex-ordinance-fines }

Ordinance fines above the 1,000만원 ceiling, in the text and the annexes

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.annex-ordinance-fines">Command flow</a>

Ordinance fines above the 1,000만원 ceiling, in the text and the annexes. Reads the outputs of earlier runs: `docs_ordinance`, `laws`, `units_ordinance` (the current run of the producing stage unless --input-run names another). Writes: `annex_ordinance_fines`.

**Examples**

```bash
lawlean-cli analysis annex-ordinance-fines
lawlean-cli analysis annex-ordinance-fines --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--files` | `string` |  |  | free text | Directory of the collected annex files; default: <law.go.kr cache>/files. |
| `--cap` | `integer` |  |  | free number | Ceiling in won; default 10,000,000 (Local Autonomy Act, article 34). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Rows per class written to sample.jsonl for hand judgement (default 30). |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-refs` { #analysis-annex-refs }

References to annex numbers that are not listed (F1)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.annex-refs">Command flow</a>

References to annex numbers that are not listed (F1). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis annex-refs
lawlean-cli analysis annex-refs --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-rules` { #analysis-annex-rules }

Rules of the annexes' general rules and remarks

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.annex-rules">Command flow</a>

Rules of the annexes' general rules and remarks. Reads the outputs of earlier runs: `annex_tables`, `annex_text` (the current run of the producing stage unless --input-run names another). Writes: `annex_rules`.

**Examples**

```bash
lawlean-cli analysis annex-rules
lawlean-cli analysis annex-rules --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Rows per class written to sample.jsonl for hand judgement (default 30). |
| `--reading` (repeatable) | `string` |  |  | free text; accepts `@file` | Run ids of model readings of unread annex sentences whose records are added. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-sanction-tables` { #analysis-annex-sanction-tables }

Sanction-standard annex tables: amounts against the statute's ceiling, cited articles

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.annex-sanction-tables">Command flow</a>

Sanction-standard annex tables: amounts against the statute's ceiling, cited articles. Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `annex_sanction_tables`.

**Examples**

```bash
lawlean-cli analysis annex-sanction-tables
lawlean-cli analysis annex-sanction-tables --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--files` | `string` |  |  | free text | Directory of the collected annex files; default: <law.go.kr cache>/files. |
| `--sanctions` | `string` |  |  | free path | Run id of an extract_rules run, or a sanctions.jsonl path: adds the ceiling check. |
| `--census` | `integer` |  |  | free number | Also try this many seeded annex files of every list (`laws`, `rules`, `ordinances`) and count the readable ones per format. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Rows per class written to sample.jsonl for hand judgement (default 30). |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-tables` { #analysis-annex-tables }

Typed tables of the annexes

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.annex-tables">Command flow</a>

Typed tables of the annexes. Reads the outputs of earlier runs: `annex_text` (the current run of the producing stage unless --input-run names another). Writes: `annex_tables`.

**Examples**

```bash
lawlean-cli analysis annex-tables
lawlean-cli analysis annex-tables --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Rows per class written to sample.jsonl for hand judgement (default 30). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annex-text` { #analysis-annex-text }

Text and tables of every pinned annex

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.annex-text">Command flow</a>

Text and tables of every pinned annex. Reads the outputs of earlier runs: `edges`, `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `annex_text`.

**Examples**

```bash
lawlean-cli analysis annex-text
lawlean-cli analysis annex-text --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--files` | `string` |  |  | free text | Directory of the collected annex files; default: <law.go.kr cache>/files. |
| `--workers` | `integer` |  |  | free number | Reader processes (default: up to 8). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Rows per class written to sample.jsonl for hand judgement (default 30). |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annot-evidence` { #analysis-annot-evidence }

Evidence features for the annotation store: penalty provisions that cite a span, stated invalidity, official English wording when cached; coverage and association with the labels

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.annot-evidence">Command flow</a>

**Examples**

```bash
lawlean-cli analysis annot-evidence
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--annot` | `string` |  |  | free text | annotation store: an annot_import run directory or a records.jsonl file, inside the workspace |
| `--sanctions` | `string` |  |  | free path | rule extraction run that holds sanctions.jsonl |
| `--english-cache` | `path` |  |  | free path | cached law.go.kr answers with the English law texts |
| `--drafting-candidates` | `boolean` | `false` |  | switch | also mark punished cannot-form predicates as drafting review candidates |
| `--sample` | `integer` | `40` |  | free number | number of sanction links written to read by hand |
| `--seed` | `integer` | `20261225` |  | free number | seed of that sample |
| `--workers` | `integer` | `8` |  | free number | corpus parsing processes (1 = in this process) |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annot-import` { #analysis-annot-import }

Import the modality label studies into the span-keyed annotation store: each label on its predicate span of the pinned text, unmatched lines with a reason (NM1)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.annot-import">Command flow</a>

**Examples**

```bash
lawlean-cli analysis annot-import
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--study` | `string` |  |  | free text | the cannot-form study run (`hits`, `packets`, `labels`) |
| `--agree` | `string` |  |  | free text | the second labelling run of that study |
| `--other` | `string` |  |  | free text | the run that sub-classified the label 'other' |
| `--modal-labels` | `string` |  |  | free text | the sense labelling run of the modal study |
| `--workers` | `integer` | `8` |  | free number | corpus parsing processes (1 = in this process) |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annot-irscore` { #analysis-annot-irscore }

Score the norms of an existing sym run against the annotation store: `kind`, `polarity`, `bearer` and numbers per labelled clause, with a rerun list (no model call)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.annot-irscore">Command flow</a>

**Examples**

```bash
lawlean-cli analysis annot-irscore --sym <SYM>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--sym` | `string` |  | yes | from `sym_runs` | sym run directory with answers.jsonl |
| `--store` | `string` |  |  | free text | annotation store: an annot_import run directory or a records.jsonl file |
| `--table` | `path` |  |  | free path | reading table (default vocab/readings.tsv) |
| `--drafts` | `boolean` | `false` |  | switch | also use the draft rows of the reading table (decided rows need no flag) |
| `--actors` | `path` |  |  | free path | actor table for the bearer comparison |
| `--workers` | `integer` | `8` |  | free number | corpus parsing processes (1 = in this process) |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annot-merge` { #analysis-annot-merge }

Merge labels written for annotation packets: same-model and cross-model `kappa`, `tiers`, `control` drift alarm, minimal pairs; calls no model

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.annot-merge">Command flow</a>

**Examples**

```bash
lawlean-cli analysis annot-merge
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--store` | `path` |  |  | free path | annotation store: an annot_import run directory or a records.jsonl file, inside the workspace |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--packets` (repeatable) | `string` |  |  | free text; accepts `@file` | an annot_packets run (repeatable) |
| `--labels` (repeatable) | `string` |  |  | free path; accepts `@file` | a directory of label files (repeatable) |
| `--model` | `string` |  |  | from `models` | model of label files that have no meta file |
| `--control-min` | `number` | `0.9` |  | free number | control accuracy below which the drift alarm is raised |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annot-packets` { #analysis-annot-packets }

Blind labelling packets from the annotation store: random agreement sample, known-answer controls, a variant without script hints, minimal pairs, adjudication; calls no model

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.annot-packets">Command flow</a>

**Examples**

```bash
lawlean-cli analysis annot-packets
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--store` | `path` |  |  | free path | annotation store: an annot_import run directory or a records.jsonl file, inside the workspace |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--adjudicate` | `string` |  |  | free text | build adjudication packets from a disagreements file or merge run (no value: the store's own two labellings) |
| `--per-class` | `integer` | `300` |  | free number | random sample lines per codebook |
| `--packet-size` | `integer` | `100` |  | free number | lines per packet |
| `--control-share` | `number` | `0.05` |  | free number | share of each packet that is a known-answer control |
| `--ablate` | `integer` | `300` |  | free number | sample lines repeated without the script hints, over all codebooks |
| `--mutants` | `integer` | `30` |  | free number | minimal pairs per codebook (ending or bearer swapped) |
| `--seed` | `integer` | `20261225` |  | free number | seed of the sample |
| `--workers` | `integer` | `8` |  | free number | corpus parsing processes (1 = in this process) |
| `--replaces` | `string` |  |  | free text | run id of an earlier packet run this one replaces (recorded in the manifest) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annot-readings` { #analysis-annot-readings }

Check the reading table against the annotation store: every label of the store has exactly one row; --review lists clauses to decide

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.annot-readings">Command flow</a>

**Examples**

```bash
lawlean-cli analysis annot-readings
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--store` | `string` |  |  | free text | annotation store: an annot_import run directory or a records.jsonl file |
| `--table` | `path` |  |  | free path | reading table (default vocab/readings.tsv) |
| `--json` | `boolean` | `false` |  | switch | print the whole result as JSON |
| `--review` | `boolean` | `false` |  | switch | write the review list of clauses kept out of the constitutive default |
| `--out-dir` | `path` |  |  | free path | with --review: write the list here instead of a new run (no manifest) |
| `--workers` | `integer` | `8` |  | free number | corpus parsing processes (1 = in this process) |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--guide` | `boolean` | `false` |  | switch | write docs/labels.md and docs/labels.ko.md from the label guide |
| `--check` | `boolean` | `false` |  | switch | with --guide: write nothing, fail when a document is stale |
| `--label` | `string` |  |  | free text | print one entry of the label guide (a reading, a label or codebook/label) |
| `--lang` | `string` | `en` |  | one of `en`, `ko` | language of --label |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annot-report` { #analysis-annot-report }

Label shares of the annotation store, sample and weighted, with intervals, by text state and supplementary provisions, tier counts and agreement

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.annot-report">Command flow</a>

**Examples**

```bash
lawlean-cli analysis annot-report
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--store` | `path` |  |  | free path | annotation store: an annot_import run directory or a records.jsonl file, inside the workspace |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis annot-rules` { #analysis-annot-rules }

Decision list learned from the annotation store: rules accepted on held-out lines, test precision with intervals, coverage and the residual that still needs a labeller

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.annot-rules">Command flow</a>

**Examples**

```bash
lawlean-cli analysis annot-rules
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--store` | `path` |  |  | free path | annotation store: an annot_import run directory or a records.jsonl file, inside the workspace |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--sanction` | `path` |  |  | free path | evidence.jsonl of annot_evidence, or JSONL of cited uids (adds the sanction-link feature) |
| `--purity` | `number` | `0.95` |  | free number | purity a rule needs on the accept lines |
| `--min-n` | `integer` | `30` |  | free number | accept lines a rule needs |
| `--max-terms` | `integer` | `2` |  | free number | features combined in one rule |
| `--seed` | `integer` | `20261225` |  | free number | seed of the split |
| `--workers` | `integer` | `8` |  | free number | corpus parsing processes (1 = in this process) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis base-vocab` { #analysis-base-vocab }

Links from the corpus to the base vocabulary

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.base-vocab">Command flow</a>

Links from the corpus to the base vocabulary. Reads the outputs of earlier runs: `laws`, `terms`, `units` (the current run of the producing stage unless --input-run names another). Writes: `base_links`.

**Examples**

```bash
lawlean-cli analysis base-vocab
lawlean-cli analysis base-vocab --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--lean` | `string` |  |  | free text | Law uid for which a Lean scaffold of the base vocabulary is written. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis base-vocab-build` { #analysis-base-vocab-build }

Build the base vocabulary files

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.base-vocab-build">Command flow</a>

**Examples**

```bash
lawlean-cli analysis base-vocab-build --out <OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--out` | `path` |  | yes | free path | 01/02 output dir that contains the six codes |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis cannot-study` { #analysis-cannot-study }

Every '<verb> 수 없다' form of the pinned corpus by the verb it attaches to, with labelling packets (HS1; the cannot modality of modal-study)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.cannot-study">Command flow</a>

**Examples**

```bash
lawlean-cli analysis cannot-study
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--limit` | `integer` |  |  | free number | read only the first N law files (trial) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis cc-status` { #analysis-cc-status }

Constitutional Court notes on articles (XK3)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.cc-status">Command flow</a>

Constitutional Court notes on articles (XK3). Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis cc-status
lawlean-cli analysis cc-status --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis clauses` { #analysis-clauses }

Clause split and particle role candidates (Q1.2)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.clauses">Command flow</a>

**Examples**

```bash
lawlean-cli analysis clauses
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--out` (common) | `path` |  |  | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--law` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | L-ID (repeat) |
| `--all` | `boolean` | `false` |  | switch | every statute (no comparison) |
| `--jobs` | `integer` | `6` |  | free number | Number of parallel processes. |
| `--plain` | `boolean` | `false` |  | switch | status lines instead of the progress screen |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-build` { #analysis-codes-build }

Build one chunk IR of a basic code into Lean and unit records; optionally accept it and run lake (F6.3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-build">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-build --code <CODE> --ir-file <IR_FILE>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--code` | `string` |  | yes | one of `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | which of the six basic codes (one of the choices) |
| `--units-dir` | `string` |  |  | free text | directory with units_<code>.jsonl (F6.1 output); default: newest codes_units run |
| `--no-tui` | `boolean` | `false` |  | switch | accepted for the daemon; there is no live screen |
| `--codes-root` | `string` |  |  | free text | default lean/Lawlean/Codes of this checkout |
| `--no-corpus` | `boolean` | `false` |  | switch | skip the corpus pin and file-hash check (fixtures only) |
| `--ir-file` | `string` |  | yes | free text | the IR file the model wrote |
| `--chunk` | `string` |  |  | free text | chunk id (default: the IR's `chunk` header or its file name) |
| `--articles` | `string` |  |  | free text | the chunk's articles; every one must be in the IR and nothing else |
| `--lineage` | `string` |  |  | free text | lineage.json of the brief (prompt hash, run id, model) |
| `--model-version` | `string` |  |  | free text | version string the run reported (default: not recorded) |
| `--accept` | `boolean` | `false` |  | switch | copy the IR to lean/Lawlean/Codes/<Code>/ir/ when it is clean |
| `--lake` | `boolean` | `false` |  | switch | run `lake build Lawlean.Codes.<Code>` and record it (use run_in_background) |
| `--run-dir` | `string` |  |  | free path | run directory of the brief (default: a new run) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-build-brief` { #analysis-codes-build-brief }

Run directory and brief (system and task `prompts`, `vocabulary`, `lineage`) for one chunk of a basic code (F6.4)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-build-brief">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-build-brief --code <CODE> --chunk <CHUNK> --articles <ARTICLES>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--code` | `string` |  | yes | one of `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | which of the six basic codes (one of the choices) |
| `--units-dir` | `string` |  |  | free text | directory with units_<code>.jsonl (F6.1 output); default: newest codes_units run |
| `--no-tui` | `boolean` | `false` |  | switch | accepted for the daemon; there is no live screen |
| `--codes-root` | `string` |  |  | free text | default lean/Lawlean/Codes of this checkout |
| `--no-corpus` | `boolean` | `false` |  | switch | skip the corpus pin and file-hash check (fixtures only) |
| `--chunk` | `string` |  | yes | free text | chunk id, CODE-NNN (e.g. constitution-001) |
| `--articles` | `string` |  | yes | free text | e.g. A1..A9 or A1,A3 (the chunk, from state.json of F6.5) |
| `--prompts` | `string` |  |  | free text | directory with system.md and task.md (default prompts/f6) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-build-check` { #analysis-codes-build-check }

Check one chunk IR of a basic code: parse, coverage, cross-references, vocabulary (F6.3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-build-check">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-build-check --code <CODE> --ir-file <IR_FILE>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--code` | `string` |  | yes | one of `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | which of the six basic codes (one of the choices) |
| `--units-dir` | `string` |  |  | free text | directory with units_<code>.jsonl (F6.1 output); default: newest codes_units run |
| `--no-tui` | `boolean` | `false` |  | switch | accepted for the daemon; there is no live screen |
| `--codes-root` | `string` |  |  | free text | default lean/Lawlean/Codes of this checkout |
| `--no-corpus` | `boolean` | `false` |  | switch | skip the corpus pin and file-hash check (fixtures only) |
| `--ir-file` | `string` |  | yes | free text | the IR file the model wrote |
| `--chunk` | `string` |  |  | free text | chunk id (default: the IR's `chunk` header or its file name) |
| `--articles` | `string` |  |  | free text | the chunk's articles; every one must be in the IR and nothing else |
| `--lineage` | `string` |  |  | free text | lineage.json of the brief (prompt hash, run id, model) |
| `--model-version` | `string` |  |  | free text | version string the run reported (default: not recorded) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-build-coverage` { #analysis-codes-build-coverage }

Code-level coverage of the accepted IR of a basic code (F6.3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-build-coverage">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-build-coverage --code <CODE>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--code` | `string` |  | yes | one of `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | which of the six basic codes (one of the choices) |
| `--units-dir` | `string` |  |  | free text | directory with units_<code>.jsonl (F6.1 output); default: newest codes_units run |
| `--no-tui` | `boolean` | `false` |  | switch | accepted for the daemon; there is no live screen |
| `--codes-root` | `string` |  |  | free text | default lean/Lawlean/Codes of this checkout |
| `--no-corpus` | `boolean` | `false` |  | switch | skip the corpus pin and file-hash check (fixtures only) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-build-init` { #analysis-codes-build-init }

Write the empty Lean module of a basic code (registry, review sheet) from the accepted IR (F6.3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-build-init">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-build-init --code <CODE>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--code` | `string` |  | yes | one of `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | which of the six basic codes (one of the choices) |
| `--units-dir` | `string` |  |  | free text | directory with units_<code>.jsonl (F6.1 output); default: newest codes_units run |
| `--no-tui` | `boolean` | `false` |  | switch | accepted for the daemon; there is no live screen |
| `--codes-root` | `string` |  |  | free text | default lean/Lawlean/Codes of this checkout |
| `--no-corpus` | `boolean` | `false` |  | switch | skip the corpus pin and file-hash check (fixtures only) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-chunks` { #analysis-codes-chunks }

Ordered chunks of about 20 live articles per code, cut at part/chapter/section boundaries, with a resumable state.json (F6.5)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-chunks">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-chunks
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--units-run` | `string` |  |  | free text | units run of the codes (id under out/runs or directory) |
| `--target` | `integer` | `20` |  | free number | target number of live articles per chunk |
| `--codes` (repeatable) | `string` |  |  | free text; accepts `@file` | codes to list (default: all six) |
| `--resume` | `boolean` | `false` |  | switch | continue the state.json in --out: keep finished chunks, recompute the rest |
| `--no-tui --plain` | `boolean` | `false` |  | switch | plain status lines instead of the live table |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-free-all` { #analysis-codes-free-all }

Coverage, lineage and check of a no-harness run in one run directory (FN3 + FN4 + FN5)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-free-all">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-free-all --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | no-harness run to examine (id under out/runs or directory) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--units` | `path` |  |  | from `runs` | units listing (units_<code>.jsonl) or the codes_units run holding it |
| `--code` | `string` | `constitution` |  | free text | code name of the listing when --units is a run directory |
| `--articles` | `string` |  |  | free text | article range to check, e.g. 1-39 (default: all) |
| `--lake-dir` | `path` |  |  | free path | Lake project to run single files from (default: lean/ of the workspace) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-free-check` { #analysis-codes-free-check }

Compile a no-harness run (file or Lake project), extract relations between readings, flag files without a satisfiable theorem (FN5)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-free-check">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-free-check --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | no-harness run to examine (id under out/runs or directory) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--lake-dir` | `path` |  |  | free path | Lake project to run single files from (default: lean/ of the workspace) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-free-coverage` { #analysis-codes-free-coverage }

Which 조/항/호 units of a units listing a no-harness Lean file covers: `covered`, `likely`, `missing`, `with` the evidence (FN3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-free-coverage">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-free-coverage --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | no-harness run to examine (id under out/runs or directory) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--units` | `path` |  |  | from `runs` | units listing (units_<code>.jsonl) or the codes_units run holding it |
| `--code` | `string` | `constitution` |  | free text | code name of the listing when --units is a run directory |
| `--articles` | `string` |  |  | free text | article range to check, e.g. 1-39 (default: all) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-free-join` { #analysis-codes-free-join }

Join no-harness findings (relations, NOTES candidates) with harness findings (IR candidates, judge verdicts) per unit: agree, free-only, harness-only, conflict; findings.jsonl for the findings flow (FN6)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-free-join">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-free-join --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | no-harness run to examine (id under out/runs or directory) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--units` | `path` |  |  | from `runs` | units listing (units_<code>.jsonl) or the codes_units run holding it |
| `--code` | `string` | `constitution` |  | free text | code name of the listing when --units is a run directory |
| `--articles` | `string` |  |  | free text | article range to check, e.g. 1-39 (default: all) |
| `--harness-run` (repeatable) | `string` |  |  | free text; accepts `@file` | f6-interpret run (ir/*.codes, issues.json); repeatable |
| `--judge-run` (repeatable) | `string` |  |  | free text; accepts `@file` | codes_judge run (key/key.json, verdicts/*.jsonl); repeatable |
| `--compare-run` (repeatable) | `string` |  |  | free text; accepts `@file` | f6_compare run (pass2 issues of the harness side); repeatable |
| `--relations` | `path` |  |  | free path | relations.jsonl of an earlier check (default: recomputed from the Lean files) |
| `--review` | `path` |  |  | free path | review.jsonl of an earlier review (default: recomputed when NOTES exist) |
| `--prefix` | `string` |  |  | free text | uid prefix of the law (default: from the units listing, else L001444) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-free-notes-check` { #analysis-codes-free-notes-check }

Validate a no-harness run's NOTES files against the NOTES schema and the Lean sources (FR2)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-free-notes-check">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-free-notes-check --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | no-harness run to examine (id under out/runs or directory) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--units` | `path` |  |  | from `runs` | units listing (units_<code>.jsonl) or the codes_units run holding it |
| `--code` | `string` | `constitution` |  | free text | code name of the listing when --units is a run directory |
| `--articles` | `string` |  |  | free text | article range to check, e.g. 1-39 (default: all) |
| `--strict` | `boolean` | `false` |  | switch | exit 1 when there are errors |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-free-postpass` { #analysis-codes-free-postpass }

Post-pass checklist of a no-harness run per module and article: unproved readings, sorry/axiom, count and name claims of the notes that the Lean file contradicts, stale cross-references, coverage gaps (FN2)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-free-postpass">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-free-postpass --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | no-harness run to examine (id under out/runs or directory) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--units` | `path` |  |  | from `runs` | units listing (units_<code>.jsonl) or the codes_units run holding it |
| `--code` | `string` | `constitution` |  | free text | code name of the listing when --units is a run directory |
| `--articles` | `string` |  |  | free text | article range to check, e.g. 1-39 (default: all) |
| `--strict` | `boolean` | `false` |  | switch | exit 1 when there are review rows |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-free-record` { #analysis-codes-free-record }

Lineage block (model, prompt and file `hashes`, `toolchain`, `axioms` per theorem, counts) for a no-harness run manifest (FN4)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-free-record">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-free-record --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | no-harness run to examine (id under out/runs or directory) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--lake-dir` | `path` |  |  | free path | Lake project to run single files from (default: lean/ of the workspace) |
| `--manifest-out` | `path` |  |  | free path | write the manifest with the lineage block to this file |
| `--in-place` | `boolean` | `false` |  | switch | update manifest.json of the run itself |
| `--dry-run` | `boolean` | `false` |  | switch | print the lineage JSON only (the default without the other two) |
| `--check-json` | `path` |  |  | free path | check.json of an earlier check, for the compile result |
| `--no-axioms` | `boolean` | `false` |  | switch | skip the `#print axioms` compile |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-free-review` { #analysis-codes-free-review }

Review record of a no-harness run: review.jsonl per article and review_sheet.md (FR3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-free-review">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-free-review --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | no-harness run to examine (id under out/runs or directory) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--units` | `path` |  |  | from `runs` | units listing (units_<code>.jsonl) or the codes_units run holding it |
| `--code` | `string` | `constitution` |  | free text | code name of the listing when --units is a run directory |
| `--articles` | `string` |  |  | free text | article range to check, e.g. 1-39 (default: all) |
| `--relations` | `path` |  |  | free path | relations.jsonl of an earlier check (default: recomputed from the Lean files) |
| `--coverage` | `path` |  |  | free path | coverage.jsonl of an earlier coverage run (default: recomputed) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-free-vocab` { #analysis-codes-free-vocab }

Shared vocabulary candidates across the modules of a no-harness run (`types`, `constructors`, `Reading` `names`, `holders`, `quoted` terms) linked to the terms layer (FN8)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-free-vocab">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-free-vocab --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | no-harness run to examine (id under out/runs or directory) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--terms` | `path` |  |  | free path | terms layer terms.tsv (default: vocab/terms/terms.tsv) |
| `--against` | `path` |  |  | free path | earlier vocab_candidates.jsonl: report the names that are new |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-judge-packets` { #analysis-codes-judge-packets }

Seeded stratified sample of basic-code units and blind judge packets with rubric and seeded mutants (F6.6)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-judge-packets">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-judge-packets --units <UNITS>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--units` | `string` |  | yes | from `runs` | units records jsonl (PLAN_F6 section 5) |
| `--texts` | `string` |  |  | free text | jsonl of {unit_id, text}; else each record's `text` field |
| `--seed` (common) | `integer` | `20261222` |  | free number | Seed of the random sample, so a run can be repeated. |
| `--fraction` | `number` | `0.1` |  | free number | share of the units to sample, per stratum (default 0.10) |
| `--mutants-per-op` | `integer` | `0` |  | free number | add up to N seeded altered copies per mutation operator (30 or more for calibration) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-judge-read` { #analysis-codes-judge-read }

Read the judge verdict files and print the summary (F6.6)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-judge-read">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-judge-read --verdicts <VERDICTS>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--verdicts` (repeatable) | `string` |  | yes | free text; accepts `@file` | verdict files written by the judge |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-record-check` { #analysis-codes-record-check }

Validate interpretation records (units.jsonl) of the basic codes against schemas/codes_unit.v1.json (F6.2)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-record-check">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-record-check <FILES>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `files` (positional) (repeatable) | `path` |  | yes | free path | interpretation record files (units.jsonl) to validate |
| `--quiet` | `boolean` | `false` |  | switch | print only the result line of each file, not each problem |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis codes-units` { #analysis-codes-units }

Exact unit list of the six basic codes at the corpus pin: ids, normalized text hashes, deleted flags, addenda future tags (F6.1)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.codes-units">Command flow</a>

**Examples**

```bash
lawlean-cli analysis codes-units
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--codes` (repeatable) | `string` |  |  | free text; accepts `@file` | codes to list (default: all six) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | plain status lines instead of the live table |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis conflicts` { #analysis-conflicts }

Conflict candidates and report

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.conflicts">Command flow</a>

Conflict candidates and report. Reads the outputs of earlier runs: `edges`, `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `analysis`.

**Examples**

```bash
lawlean-cli analysis conflicts
lawlean-cli analysis conflicts --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cmd` | `string` | `collect` |  | one of `collect`, `report` | `collect`: gather conflict candidates; `report`: write the report after the model review. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--sort` | `string` |  |  | one of `p`, `margin` | `report`: order by the model's probability of the verdict: `p` = highest first, `margin` = smallest p1 - p2 first. The probabilities are an ordering, not calibrated figures. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis decompose` { #analysis-decompose }

Split sentences into clauses

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.decompose">Command flow</a>

Split sentences into clauses. Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `decomp`.

**Examples**

```bash
lawlean-cli analysis decompose
lawlean-cli analysis decompose --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--samples` | `integer` |  |  | free number | Number of example sentences kept per pattern. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis ext-analyses` { #analysis-ext-analyses }

Analyses across rules, ordinances and precedents

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.ext-analyses">Command flow</a>

Analyses across rules, ordinances and precedents. Reads the outputs of earlier runs: `edges`, `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `analysis`.

**Examples**

```bash
lawlean-cli analysis ext-analyses
lawlean-cli analysis ext-analyses --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis extract-rules` { #analysis-extract-rules }

Extract by rule what needs no model: `sanctions`, `delegations`, `comparisons`

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.extract-rules">Command flow</a>

**Examples**

```bash
lawlean-cli analysis extract-rules --graph <GRAPH> --gate <GATE> --answers <ANSWERS>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `path` |  | yes | from `runs` | stage 02 run directory |
| `--gate` | `path` |  | yes | from `runs` | ml_gate run (best.jsonl, articles.jsonl) |
| `--answers` | `path` |  | yes | from `runs` | batch recovery run |
| `--name` | `string` | `haiku_laws` |  | free text | sym run inside <answers>/sym_run |
| `--corpus` | `path` |  |  | free path | Corpus to work on. The choices list the corpora of this command. |
| `--ml` | `path` |  |  | free path | Directory of lawlean-ml output to use. |
| `--cache` | `path` |  |  | free path | Directory with the cached law.go.kr answers. |
| `--admrule` | `path` |  |  | free path | Directory of the administrative-rule corpus (admrule-kr checkout at the pinned commit). |
| `--out` (common) | `path` |  |  | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--workers` (common) | `integer` | `6` |  | free number | Number of parallel workers. |
| `--seed` (common) | `integer` | `20261212` |  | free number | Seed of the random sample, so a run can be repeated. |
| `--profile` | `string` | `local` |  | from `profiles` | compute profile name recorded in the manifest |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis foundation-measure` { #analysis-foundation-measure }

Measure how sym answers name their predicates (ADR 0004)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.foundation-measure">Command flow</a>

**Examples**

```bash
lawlean-cli analysis foundation-measure
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `cmd` (positional) | `string` | `measure` |  | one of `measure`, `score` | Which action to run; the choices list every action of this command. |
| `--run` | `path` |  |  | from `runs` | Run (or run directory) to read the input from. |
| `--sample-per-tier` | `integer` | `40` |  | free number | Sample size per tier. |
| `--seed` (common) | `integer` | `20261212` |  | free number | Seed of the random sample, so a run can be repeated. |
| `--terms` | `path` |  |  | free path | stage 02 terms.jsonl of the full corpus (law-defined terms) |
| `--sample` | `path` |  |  | free path | Use a random sample of this size instead of everything. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis gosi-link` { #analysis-gosi-link }

Link administrative rules to the statute provisions that delegate to them (Q3.1)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.gosi-link">Command flow</a>

**Examples**

```bash
lawlean-cli analysis gosi-link
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--data` | `path` |  |  | from `data_dirs` | Data directory that holds the corpora (the workspace data folder by default). |
| `--statutes` | `path` |  |  | free path | Directory or run with the statute texts. |
| `--limit` | `integer` | `0` |  | free number | Stop after this many items (0 or empty: no limit). |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis implicit-terms` { #analysis-implicit-terms }

Implicit cross-law term links

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.implicit-terms">Command flow</a>

Implicit cross-law term links. Reads the outputs of earlier runs: `law_graph`, `laws`, `terms`, `units` (the current run of the producing stage unless --input-run names another). Writes: `implicit_terms`.

**Examples**

```bash
lawlean-cli analysis implicit-terms
lawlean-cli analysis implicit-terms --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--max-cand` | `integer` |  |  | free number | Largest number of candidate links kept per term. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis interp-bai` { #analysis-interp-bai }

Audit-office pre-consulting opinions against the provisions they cite (E8)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.interp-bai">Command flow</a>

Audit-office pre-consulting opinions against the provisions they cite (E8). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis interp-bai
lawlean-cli analysis interp-bai --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--fields` | `string` |  |  | free text | Fields of an interpretation the citations are read from, comma separated; default: the case title, the question and the related-law field. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis interp-bodies` { #analysis-interp-bodies }

Interpreting bodies against the ministries of the cited laws (E6)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.interp-bodies">Command flow</a>

Interpreting bodies against the ministries of the cited laws (E6). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis interp-bodies
lawlean-cli analysis interp-bodies --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--index` | `string` |  |  | from `runs` | Reuse the citations of an interpretation-index run instead of reading every interpretation again (run id or directory). |
| `--fields` | `string` |  |  | free text | Fields of an interpretation the citations are read from, comma separated; default: the case title, the question and the related-law field. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis interp-cases` { #analysis-interp-cases }

Official interpretations as candidate test cases for the pilot laws (E4)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.interp-cases">Command flow</a>

Official interpretations as candidate test cases for the pilot laws (E4). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis interp-cases
lawlean-cli analysis interp-cases --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Rows per class written to sample.jsonl for hand judgement (seeded); default: 30, 0 for none. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--interp-index` | `string` |  |  | from `runs` | Interpretation-index run (E1, official-interp-index) (run id or directory); default: the current run of that stage. |
| `--targets` | `string` |  |  | from `lawgo_targets` | Target laws of the cases: group names (pipa, pilot) or law uids, comma separated; default: pipa,pilot. |
| `--seed` | `integer` |  |  | free number | Seed of the bootstrap and of the samples; default: 20261219. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis interp-index` { #analysis-interp-index }

Article-level index of interpretations (E1)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.interp-index">Command flow</a>

Article-level index of interpretations (E1). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis interp-index
lawlean-cli analysis interp-index --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--fields` | `string` |  |  | free text | Fields of an interpretation the citations are read from, comma separated; default: the case title, the question and the related-law field. |
| `--threshold` | `integer` |  |  | free number | Interpretations that make a provision contested; default: 10. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis interp-stale` { #analysis-interp-stale }

Interpretations that the law has outrun (E5)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.interp-stale">Command flow</a>

Interpretations that the law has outrun (E5). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis interp-stale
lawlean-cli analysis interp-stale --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--min-amendments` | `integer` |  |  | free number | Amendments of a law after the interpretation that make it a candidate; default: 1. |
| `--index` | `string` |  |  | from `runs` | Reuse the citations of an interpretation-index run instead of reading every interpretation again (run id or directory). |
| `--fields` | `string` |  |  | free text | Fields of an interpretation the citations are read from, comma separated; default: the case title, the question and the related-law field. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis interp-vs-findings` { #analysis-interp-vs-findings }

Review candidates on interpreted provisions (E2)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.interp-vs-findings">Command flow</a>

Review candidates on interpreted provisions (E2). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis interp-vs-findings
lawlean-cli analysis interp-vs-findings --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--findings` (repeatable) | `string` |  |  | from `runs`; accepts `@file` | Runs or files of review candidates to join (a check run's defects.jsonl, an analysis's rows.jsonl). |
| `--index` | `string` |  |  | from `runs` | Reuse the citations of an interpretation-index run instead of reading every interpretation again (run id or directory). |
| `--fields` | `string` |  |  | free text | Fields of an interpretation the citations are read from, comma separated; default: the case title, the question and the related-law field. |
| `--threshold` | `integer` |  |  | free number | Interpretations that make a provision contested; default: 10. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis interp-vs-questions` { #analysis-interp-vs-questions }

Interpretations that bear on the open questions of the review sheet (E3)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.interp-vs-questions">Command flow</a>

Interpretations that bear on the open questions of the review sheet (E3). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis interp-vs-questions
lawlean-cli analysis interp-vs-questions --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--questions` | `string` |  |  | free path | Review sheet with the open questions; default: pipa/REVIEW.md of the checkout. |
| `--top` | `integer` |  |  | free number | Candidate interpretations kept per question; default: 5. |
| `--index` | `string` |  |  | from `runs` | Reuse the citations of an interpretation-index run instead of reading every interpretation again (run id or directory). |
| `--fields` | `string` |  |  | free text | Fields of an interpretation the citations are read from, comma separated; default: the case title, the question and the related-law field. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis ir-prompt-trial` { #analysis-ir-prompt-trial }

Trial of sym prompt versions on a labelled sample: targets, seeded DEV/TEST/EFFECT lists, self-contained request packets, scoring of the answer files with intervals and McNemar counts; calls no model

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.ir-prompt-trial">Command flow</a>

**Examples**

```bash
lawlean-cli analysis ir-prompt-trial <COMMAND> --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `command` (positional) | `string` |  | yes | one of `targets`, `sample`, `confirm`, `repair`, `packets`, `score`, `checksample`, `sanctionsample`, `check`, `checkrepair`, `checksheet` | step of the trial, run in this order |
| `--run` | `path` |  | yes | from `runs` | run directory of the trial |
| `--store` | `path` |  |  | free path | targets: annot_merge run directory |
| `--graph` | `path` |  |  | from `runs` | sample/confirm/repair: graph run directory (laws.jsonl, parsed/, edges) |
| `--prior` | `path` |  |  | free path | confirm: the trial run whose DEV and TEST laws are left out |
| `--confirm` | `path` |  |  | free path | checksample: the run whose CONFIRM laws are left out as well |
| `--checked` | `path` |  |  | free path | sanctionsample: the targeted-check run whose laws are left out as well |
| `--plan` | `path` |  |  | free path | checksample: plan.tsv of the batch run (the articles to draw from) |
| `--seed` | `string` | `irt-1` |  | free text | sample: seed (default irt-1) |
| `--dev-share` | `number` | `0.2` |  | free number | sample: share of laws kept for DEV |
| `--max-chars` | `integer` | `7000` |  | free number | sample: longest article packet taken |
| `--max-slots` | `integer` | `10` |  | free number | sample: most norm slots of an article taken |
| `--packet-dir` | `path` |  |  | free path | packets: where the request and answer files go (default DIR/arms); the runner sees this path, so it should say nothing about the trial |
| `--arms` | `string` |  |  | free text | packets/score: comma list of A1,A2,A3,D2,D3 (default all) |
| `--leave-out` | `string` |  |  | free text | score: comma list of packet numbers dropped in every arm (side result) |
| `--workers` | `integer` | `8` |  | free number | targets: corpus parsing processes |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis law-dates` { #analysis-law-dates }

Date table of the pinned snapshot and date-based queries (Q1.1)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.law-dates">Command flow</a>

**Examples**

```bash
lawlean-cli analysis law-dates <CMD>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `cmd` (positional) | `string` |  | yes | one of `build`, `at`, `verify` | `build`: make the date table; `at`: laws in force on a date; `verify`: check the table. |
| `--data` | `path` |  |  | from `data_dirs` | Data directory that holds the corpora (the workspace data folder by default). |
| `--corpus` (repeatable) | `string` |  |  | one of `law`, `admrule`, `ordinance` | Corpus to work on. The choices list the corpora of this command. |
| `--run` | `path` |  |  | from `runs` | Run of the date table to read. |
| `--at` | `string` |  |  | free date | Date to look at, as YYYY-MM-DD. |
| `--list` | `string` |  |  | one of `in_force`, `pending`, `unavailable`, `repealed`, `unknown` | Which kind of law to list: in `force`, `pending`, `unavailable`, `repealed` or unknown. |
| `--limit` | `integer` | `10` |  | free number | Stop after this many items (0 or empty: no limit). |
| `--seed` (common) | `integer` | `0` |  | free number | Seed of the random sample, so a run can be repeated. |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis legal-checks` { #analysis-legal-checks }

Statute-specific structures and checks

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.legal-checks">Command flow</a>

Statute-specific structures and checks. Reads the outputs of earlier runs: `edges`, `law_graph`, `laws`, `parsed_docs`, `term_uses`, `terms`, `units` (the current run of the producing stage unless --input-run names another). Writes: `analysis`.

**Examples**

```bash
lawlean-cli analysis legal-checks
lawlean-cli analysis legal-checks --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--min-cite` | `integer` |  |  | free number | Smallest number of citations for a statute to be listed. |
| `--cc-status` | `string` |  |  | free text | cc_status.jsonl of `analysis cc-status` (court notes of the law.go.kr cache): its notes join cc_decisions.jsonl. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis modal-study` { #analysis-modal-study }

Clause-final predicates of every modality of the harness (`prohibition`, `cannot`, `obligation`, `may`, `negation`, `deeming`, `presumption`, `declarative`) by verb, a seeded stratified sample, labelling packets and an open-coding sample per modality (HS3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.modal-study">Command flow</a>

**Examples**

```bash
lawlean-cli analysis modal-study
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--limit` | `integer` |  |  | free number | read only the first N law files (trial) |
| `--target` | `integer` | `30000` |  | free number | about this many sample lines over all sampled modalities |
| `--seed` | `integer` | `20261222` |  | free number | sampling seed |
| `--workers` | `integer` | `8` |  | free number | scan processes (1 = in this process) |
| `--min-group` | `integer` | `10` |  | free number | verb groups with fewer distinct sentences are pooled as (rare) |
| `--rare-cap` | `integer` | `500` |  | free number | sample cap of each modality's (rare) pool |
| `--include-cannot` | `boolean` | `false` |  | switch | also sample and pack the cannot modality (done by HS1) |
| `--replaces` | `string` |  |  | free text | run id of an earlier modal study this run replaces (recorded in the manifest params as `replaces`) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis modality-diff` { #analysis-modality-diff }

Changed modality classes between two snapshots, with counts, examples and a seeded sample (NM3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.modality-diff">Command flow</a>

**Examples**

```bash
lawlean-cli analysis modality-diff --before <BEFORE> --after <AFTER>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--before` | `path` |  | yes | free path | snapshot run directory before the change |
| `--after` | `path` |  | yes | free path | snapshot run directory after the change |
| `--seed` | `integer` | `20261225` |  | free number | sampling seed |
| `--per-change` | `integer` | `40` |  | free number | distinct clauses sampled per changed class pair |
| `--replaces` | `string` |  |  | free text | run id of an earlier diff this run supersedes (recorded in the manifest params) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines instead of the progress screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis modality-score` { #analysis-modality-score }

Precision and recall of the modality detector per class against a span-keyed label store, per tier (NM3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.modality-score">Command flow</a>

**Examples**

```bash
lawlean-cli analysis modality-score --store <STORE>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--store` | `path` |  | yes | free path | annotation store: an annot_import run directory or a records.jsonl file, inside the workspace |
| `--workers` | `integer` | `8` |  | free number | scan processes |
| `--replaces` | `string` |  |  | free text | run id of an earlier score this run supersedes (recorded in the manifest params) |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines instead of the progress screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis modality-snapshot` { #analysis-modality-snapshot }

Record the class the modality detector gives every clause of the pinned legalize-kr text (NM3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.modality-snapshot">Command flow</a>

**Examples**

```bash
lawlean-cli analysis modality-snapshot
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--limit` | `integer` |  |  | free number | read only the first N law files (trial) |
| `--workers` | `integer` | `8` |  | free number | scan processes |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines instead of the progress screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis numeric-ranges` { #analysis-numeric-ranges }

Decree values against the statutory range on delegation edges, and per-concept distributions split by in-force status (XK11+XK13)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.numeric-ranges">Command flow</a>

**Examples**

```bash
lawlean-cli analysis numeric-ranges --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--unit-dates` | `string` |  |  | free text | official_article_dates run with unit_dates.jsonl (per-unit in-force flag, XK1); optional |
| `--no-distributions` | `boolean` | `false` |  | switch | only the delegation ranges (skips the per-concept tables) |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis numeric-ranges-sample` { #analysis-numeric-ranges-sample }

Seeded sample of 30 items per class from a numeric-ranges run, for an independent judge (XK11+XK13)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.numeric-ranges-sample">Command flow</a>

**Examples**

```bash
lawlean-cli analysis numeric-ranges-sample --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | numeric-ranges run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-aliases` { #analysis-official-aliases }

Official short law names against the graph (C1)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-aliases">Command flow</a>

Official short law names against the graph (C1). Reads the outputs of earlier runs: `edges`, `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis official-aliases
lawlean-cli analysis official-aliases --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-amend-stats` { #analysis-official-amend-stats }

Amendment statistics

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-amend-stats">Command flow</a>

Amendment statistics. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_amend_stats`.

**Examples**

```bash
lawlean-cli analysis official-amend-stats
lawlean-cli analysis official-amend-stats --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD; default: the corpus pin date. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-amendment-content` { #analysis-official-amendment-content }

What the latest amendment of each law changed

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-amendment-content">Command flow</a>

What the latest amendment of each law changed. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_amendment_content`.

**Examples**

```bash
lawlean-cli analysis official-amendment-content
lawlean-cli analysis official-amendment-content --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-annex-sanctions` { #analysis-official-annex-sanctions }

Duties sanctioned through an annex

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-annex-sanctions">Command flow</a>

Duties sanctioned through an annex. Reads the outputs of earlier runs: `analysis`, `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_annex_sanctions`.

**Examples**

```bash
lawlean-cli analysis official-annex-sanctions
lawlean-cli analysis official-annex-sanctions --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-annex-stats` { #analysis-official-annex-stats }

Annex counts per instrument

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-annex-stats">Command flow</a>

Annex counts per instrument. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_annex_stats`.

**Examples**

```bash
lawlean-cli analysis official-annex-stats
lawlean-cli analysis official-annex-stats --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-article-dates` { #analysis-official-article-dates }

Article-level effective dates

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-article-dates">Command flow</a>

Article-level effective dates. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_article_dates`.

**Examples**

```bash
lawlean-cli analysis official-article-dates
lawlean-cli analysis official-article-dates --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD; default: the corpus pin date. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-batch-corpus` { #analysis-official-batch-corpus }

Corpus version of the submitted batches

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-batch-corpus">Command flow</a>

Corpus version of the submitted batches. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_batch_corpus`.

**Examples**

```bash
lawlean-cli analysis official-batch-corpus
lawlean-cli analysis official-batch-corpus --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--batch-laws` | `string` |  |  | free text | `laws.jsonl` of the corpus the batches were made from; default: the legacy `out/` folder. |
| `--batch-plan` | `string` |  |  | free text | `plan.tsv` of the batch run: adds the articles sent per law. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-citation-marks` { #analysis-official-citation-marks }

Citations marked in the delegation answers

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-citation-marks">Command flow</a>

Citations marked in the delegation answers. Reads the outputs of earlier runs: `edges`, `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_citation_marks`.

**Examples**

```bash
lawlean-cli analysis official-citation-marks
lawlean-cli analysis official-citation-marks --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-constitutional` { #analysis-official-constitutional }

Constitutional decisions cited by amendments

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-constitutional">Command flow</a>

Constitutional decisions cited by amendments. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_constitutional`.

**Examples**

```bash
lawlean-cli analysis official-constitutional
lawlean-cli analysis official-constitutional --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid, law id or title). |
| `--sample` | `integer` |  |  | free number | Rows of every class written to sample.jsonl for hand judgement (default 30; 0 = none). |
| `--workers` | `integer` |  |  | free number | Processes that read the cached bodies (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-cross-ministry` { #analysis-official-cross-ministry }

Delegation across ministries

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-cross-ministry">Command flow</a>

Delegation across ministries. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_cross_ministry`.

**Examples**

```bash
lawlean-cli analysis official-cross-ministry
lawlean-cli analysis official-cross-ministry --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-definitions` { #analysis-official-definitions }

Recall of our definition extraction against the official dictionary (D1)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-definitions">Command flow</a>

Recall of our definition extraction against the official dictionary (D1). Reads the outputs of earlier runs: `laws`, `terms` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis official-definitions
lawlean-cli analysis official-definitions --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-delegation-agreement` { #analysis-official-delegation-agreement }

Delegation agreement per class

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-delegation-agreement">Command flow</a>

Delegation agreement per class. Reads the outputs of earlier runs: `edges`, `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_delegation_agreement`.

**Examples**

```bash
lawlean-cli analysis official-delegation-agreement
lawlean-cli analysis official-delegation-agreement --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-delegation-depth` { #analysis-official-delegation-depth }

Delegation chain depth and fan-out

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-delegation-depth">Command flow</a>

Delegation chain depth and fan-out. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_delegation_depth`.

**Examples**

```bash
lawlean-cli analysis official-delegation-depth
lawlean-cli analysis official-delegation-depth --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-delegation-lag` { #analysis-official-delegation-lag }

Delegated legislation lag

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-delegation-lag">Command flow</a>

Delegated legislation lag. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_delegation_lag`.

**Examples**

```bash
lawlean-cli analysis official-delegation-lag
lawlean-cli analysis official-delegation-lag --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD; default: the corpus pin date. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid, law id or title). |
| `--sample` | `integer` |  |  | free number | Rows of every class written to sample.jsonl for hand judgement (default 30; 0 = none). |
| `--workers` | `integer` |  |  | free number | Processes that read the cached bodies (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-deleted-refs` { #analysis-official-deleted-refs }

References to repealed or deleted instruments

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-deleted-refs">Command flow</a>

References to repealed or deleted instruments. Reads the outputs of earlier runs: `edges`, `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `official_deleted_refs`.

**Examples**

```bash
lawlean-cli analysis official-deleted-refs
lawlean-cli analysis official-deleted-refs --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD; default: the corpus pin date. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-english-lag` { #analysis-official-english-lag }

Lag of the English versions

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-english-lag">Command flow</a>

Lag of the English versions. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_english_lag`.

**Examples**

```bash
lawlean-cli analysis official-english-lag
lawlean-cli analysis official-english-lag --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD; default: the corpus pin date. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-everyday-terms` { #analysis-official-everyday-terms }

Everyday terms and their legal terms (D6)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-everyday-terms">Command flow</a>

Everyday terms and their legal terms (D6). Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis official-everyday-terms
lawlean-cli analysis official-everyday-terms --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-hierarchy` { #analysis-official-hierarchy }

Law hierarchy against law.go.kr lsStmd

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-hierarchy">Command flow</a>

Law hierarchy against law.go.kr lsStmd. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_hierarchy`.

**Examples**

```bash
lawlean-cli analysis official-hierarchy
lawlean-cli analysis official-hierarchy --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-history-stats` { #analysis-official-history-stats }

Amendment history statistics from every version

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-history-stats">Command flow</a>

Amendment history statistics from every version. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_history_stats`.

**Examples**

```bash
lawlean-cli analysis official-history-stats
lawlean-cli analysis official-history-stats --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD; default: the corpus pin date. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid, law id or title). |
| `--sample` | `integer` |  |  | free number | Rows of every class written to sample.jsonl for hand judgement (default 30; 0 = none). |
| `--workers` | `integer` |  |  | free number | Processes that read the cached bodies (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-homonyms` { #analysis-official-homonyms }

Homonyms among official definitions (D4)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-homonyms">Command flow</a>

Homonyms among official definitions (D4). Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis official-homonyms
lawlean-cli analysis official-homonyms --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-lex-specialis` { #analysis-official-lex-specialis }

Special and general law pairs

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-lex-specialis">Command flow</a>

Special and general law pairs. Reads the outputs of earlier runs: `edges`, `law_graph`, `laws`, `terms`, `units` (the current run of the producing stage unless --input-run names another). Writes: `official_lex_specialis`.

**Examples**

```bash
lawlean-cli analysis official-lex-specialis
lawlean-cli analysis official-lex-specialis --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-list-topics` { #analysis-official-list-topics }

Topics of list-only interpretations

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-list-topics">Command flow</a>

Topics of list-only interpretations. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_list_topics`.

**Examples**

```bash
lawlean-cli analysis official-list-topics
lawlean-cli analysis official-list-topics --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-local-coverage` { #analysis-official-local-coverage }

Local implementation coverage of delegating statute articles

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-local-coverage">Command flow</a>

Local implementation coverage of delegating statute articles. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_local_coverage`.

**Examples**

```bash
lawlean-cli analysis official-local-coverage
lawlean-cli analysis official-local-coverage --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-notice-delegation` { #analysis-official-notice-delegation }

Delegations to admin rules (고시) and their resolution

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-notice-delegation">Command flow</a>

Delegations to admin rules (고시) and their resolution. Reads the outputs of earlier runs: `edges`, `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_notice_delegation`.

**Examples**

```bash
lawlean-cli analysis official-notice-delegation
lawlean-cli analysis official-notice-delegation --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-oldnew-agreement` { #analysis-official-oldnew-agreement }

Our history diff against the official old/new tables

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-oldnew-agreement">Command flow</a>

Our history diff against the official old/new tables. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_oldnew_agreement`.

**Examples**

```bash
lawlean-cli analysis official-oldnew-agreement
lawlean-cli analysis official-oldnew-agreement --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid, law id or title). |
| `--sample` | `integer` |  |  | free number | Rows of every class written to sample.jsonl for hand judgement (default 30; 0 = none). |
| `--workers` | `integer` |  |  | free number | Processes that read the cached bodies (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-ordinance-basis` { #analysis-official-ordinance-basis }

Ordinance articles without a statutory basis

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-ordinance-basis">Command flow</a>

Ordinance articles without a statutory basis. Reads the outputs of earlier runs: `docs_ordinance`, `laws`, `units_ordinance` (the current run of the producing stage unless --input-run names another). Writes: `official_local_ordinance_basis`.

**Examples**

```bash
lawlean-cli analysis official-ordinance-basis
lawlean-cli analysis official-ordinance-basis --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these rules or ordinances (uid or title). |
| `--sample` | `integer` |  |  | free number | Seeded rows per class written to sample.jsonl for hand judgement (default 30; 0: none). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-ordinance-delegation` { #analysis-official-ordinance-delegation }

Statute articles and the ordinance articles law.go.kr links to them

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-ordinance-delegation">Command flow</a>

Statute articles and the ordinance articles law.go.kr links to them. Reads the outputs of earlier runs: `laws`, `units_ordinance` (the current run of the producing stage unless --input-run names another). Writes: `official_ordinance_delegation`.

**Examples**

```bash
lawlean-cli analysis official-ordinance-delegation
lawlean-cli analysis official-ordinance-delegation --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-ordinance-deviation` { #analysis-official-ordinance-deviation }

Deviation from the standard ordinance

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-ordinance-deviation">Command flow</a>

Deviation from the standard ordinance. Reads the outputs of earlier runs: `docs_ordinance`, `laws`, `units_ordinance` (the current run of the producing stage unless --input-run names another). Writes: `official_local_standard_deviation`.

**Examples**

```bash
lawlean-cli analysis official-ordinance-deviation
lawlean-cli analysis official-ordinance-deviation --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these rules or ordinances (uid or title). |
| `--sample` | `integer` |  |  | free number | Seeded rows per class written to sample.jsonl for hand judgement (default 30; 0: none). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-ordinance-reasons` { #analysis-official-ordinance-reasons }

Amendment reasons of ordinances

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-ordinance-reasons">Command flow</a>

Amendment reasons of ordinances. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_ordinance_reasons`.

**Examples**

```bash
lawlean-cli analysis official-ordinance-reasons
lawlean-cli analysis official-ordinance-reasons --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-outside-definitions` { #analysis-official-outside-definitions }

Terms used in a law that only other laws define (D3)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-outside-definitions">Command flow</a>

Terms used in a law that only other laws define (D3). Reads the outputs of earlier runs: `laws`, `terms`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis official-outside-definitions
lawlean-cli analysis official-outside-definitions --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-parallel-articles` { #analysis-official-parallel-articles }

Korean-English parallel articles and glossary candidates

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-parallel-articles">Command flow</a>

Korean-English parallel articles and glossary candidates. Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `official_parallel_articles`.

**Examples**

```bash
lawlean-cli analysis official-parallel-articles
lawlean-cli analysis official-parallel-articles --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-redelegation` { #analysis-official-redelegation }

Re-delegation candidates

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-redelegation">Command flow</a>

Re-delegation candidates. Reads the outputs of earlier runs: `edges`, `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_redelegation`.

**Examples**

```bash
lawlean-cli analysis official-redelegation
lawlean-cli analysis official-redelegation --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-relation-types` { #analysis-official-relation-types }

Relation types between laws and the citation graph

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-relation-types">Command flow</a>

Relation types between laws and the citation graph. Reads the outputs of earlier runs: `law_graph`, `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_relation_types`.

**Examples**

```bash
lawlean-cli analysis official-relation-types
lawlean-cli analysis official-relation-types --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-renames` { #analysis-official-renames }

Citations of old law titles (C2)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-renames">Command flow</a>

Citations of old law titles (C2). Reads the outputs of earlier runs: `edges`, `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis official-renames
lawlean-cli analysis official-renames --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-renumbering` { #analysis-official-renumbering }

Article renumbering

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-renumbering">Command flow</a>

Article renumbering. Reads the outputs of earlier runs: `edges`, `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `official_renumbering`.

**Examples**

```bash
lawlean-cli analysis official-renumbering
lawlean-cli analysis official-renumbering --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD; default: the corpus pin date. |
| `--versions` | `string` |  |  | one of `latest`, `all` | Bodies to read per law: the version in force, or every cached version. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-repealed` { #analysis-official-repealed }

Pinned laws missing from the current law list

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-repealed">Command flow</a>

Pinned laws missing from the current law list. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_repealed`.

**Examples**

```bash
lawlean-cli analysis official-repealed
lawlean-cli analysis official-repealed --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD; default: the corpus pin date. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-review-deadline` { #analysis-official-review-deadline }

Review deadlines of administrative rules

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-review-deadline">Command flow</a>

Review deadlines of administrative rules. Reads the outputs of earlier runs: `docs_admrule`, `laws`, `units_admrule` (the current run of the producing stage unless --input-run names another). Writes: `official_local_review_deadline`.

**Examples**

```bash
lawlean-cli analysis official-review-deadline
lawlean-cli analysis official-review-deadline --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD; default: the corpus pin date. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these rules or ordinances (uid or title). |
| `--sample` | `integer` |  |  | free number | Seeded rows per class written to sample.jsonl for hand judgement (default 30; 0: none). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-rule-amendments` { #analysis-official-rule-amendments }

What the latest amendment of each rule changed

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-rule-amendments">Command flow</a>

What the latest amendment of each rule changed. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_rule_amendments`.

**Examples**

```bash
lawlean-cli analysis official-rule-amendments
lawlean-cli analysis official-rule-amendments --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-rule-owners` { #analysis-official-rule-owners }

Ownership and contacts of administrative rules

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-rule-owners">Command flow</a>

Ownership and contacts of administrative rules. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_rule_owners`.

**Examples**

```bash
lawlean-cli analysis official-rule-owners
lawlean-cli analysis official-rule-owners --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-rule-pins` { #analysis-official-rule-pins }

Pin freshness of rules and ordinances

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-rule-pins">Command flow</a>

Pin freshness of rules and ordinances. Reads the outputs of earlier runs: `docs_admrule`, `docs_ordinance`, `laws` (the current run of the producing stage unless --input-run names another). Writes: `official_rule_pins`.

**Examples**

```bash
lawlean-cli analysis official-rule-pins
lawlean-cli analysis official-rule-pins --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-term-conflicts` { #analysis-official-term-conflicts }

Terms with differing official definitions (D2)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-term-conflicts">Command flow</a>

Terms with differing official definitions (D2). Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis official-term-conflicts
lawlean-cli analysis official-term-conflicts --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-term-scope` { #analysis-official-term-scope }

Defined terms used outside the scope of their definition

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-term-scope">Command flow</a>

Defined terms used outside the scope of their definition. Reads the outputs of earlier runs: `laws`, `terms`, `units` (the current run of the producing stage unless --input-run names another). Writes: `official_term_scope`.

**Examples**

```bash
lawlean-cli analysis official-term-scope
lawlean-cli analysis official-term-scope --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-term-translations` { #analysis-official-term-translations }

English renderings of the same legal term

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-term-translations">Command flow</a>

English renderings of the same legal term. Reads the outputs of earlier runs: `laws`, `terms` (the current run of the producing stage unless --input-run names another). Writes: `official_term_translations`.

**Examples**

```bash
lawlean-cli analysis official-term-translations
lawlean-cli analysis official-term-translations --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | free path | Read only the cache files an earlier run recorded (run id, directory or file). |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis official-unknown-words` { #analysis-official-unknown-words }

Triage of words not found in their law (D5)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.official-unknown-words">Command flow</a>

Triage of words not found in their law (D5). Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis official-unknown-words
lawlean-cli analysis official-unknown-words --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--findings` | `string` |  |  | from `runs` | Run (id or directory) or file with the grounding findings (grounding.jsonl) to triage. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis open-texture` { #analysis-open-texture }

Open-texture registry

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.open-texture">Command flow</a>

Open-texture registry. Reads the outputs of earlier runs: `units` (the current run of the producing stage unless --input-run names another). Writes: `analysis`.

**Examples**

```bash
lawlean-cli analysis open-texture
lawlean-cli analysis open-texture --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--corpus` (repeatable) | `string` |  |  | one of `law`, `admrule`, `ordinance` | Corpora to scan; empty means all. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis predicates` { #analysis-predicates }

Clause-final predicates and action families

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.predicates">Command flow</a>

Clause-final predicates and action families. Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `predicates`.

**Examples**

```bash
lawlean-cli analysis predicates
lawlean-cli analysis predicates --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--min-freq` | `integer` |  |  | free number | Smallest frequency for an item to be listed. |
| `--examples` | `integer` |  |  | free number | Number of example sentences kept per predicate. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis prefilter` { #analysis-prefilter }

Rule routes over the pinned corpora (T0 prefilter)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.prefilter">Command flow</a>

**Examples**

```bash
lawlean-cli analysis prefilter
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--corpus` (repeatable) | `string` |  |  | one of `admrule-kr`, `legalize-kr`, `ordinance-kr` | default: all three |
| `--workers` (common) | `integer` | `8` |  | free number | Number of parallel workers. |
| `--sample` | `integer` | `100` |  | free number | Use a random sample of this size instead of everything. |
| `--seed` (common) | `integer` | `20261212` |  | free number | Seed of the random sample, so a run can be repeated. |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis q5-compare` { #analysis-q5-compare }

Compare sym answers across the corpus (Q5)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.q5-compare">Command flow</a>

**Examples**

```bash
lawlean-cli analysis q5-compare --sym <SYM> --out <OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--sym` | `path` |  | yes | from `sym_runs` | Run or directory with the sym (symbolic IR) answers. |
| `--out` (common) | `path` |  | yes | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--workers` (common) | `integer` | `8` |  | free number | Number of parallel workers. |
| `--sample` | `integer` | `25` |  | free number | Use a random sample of this size instead of everything. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis q5-corpus` { #analysis-q5-corpus }

Corpus measurements for Q5

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.q5-corpus">Command flow</a>

**Examples**

```bash
lawlean-cli analysis q5-corpus --out <OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--out` (common) | `path` |  | yes | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--workers` (common) | `integer` | `8` |  | free number | Number of parallel workers. |
| `--sample` | `integer` | `100` |  | free number | Use a random sample of this size instead of everything. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis quantities` { #analysis-quantities }

Numbers in sym answers as typed values (N1.1)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.quantities">Command flow</a>

Environment: `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli analysis quantities --sym <SYM>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--sym` | `path` |  | yes | from `sym_runs` | sym run directory with answers.jsonl |
| `--out` | `path` |  |  | free path | pipeline out the answers were made from |
| `--sanctions` | `path` |  |  | free path | sanctions.jsonl of an extract_rules run (rule ceilings) |
| `--lean-dir` | `path` |  |  | from `lean_dirs` | built Lake project (lake build Lawlean.Sym) |
| `--compile` | `boolean` | `false` |  | switch | elaborate PIPA and --sample-laws other groups |
| `--sample-laws` | `integer` | `20` |  | free number | Use a random sample of this many laws. |
| `--max-lean-kb` | `integer` | `400` |  | free number | skip larger groups in the compile sample |
| `--sample` | `integer` | `50` |  | free number | Use a random sample of this size instead of everything. |
| `--seed` (common) | `integer` | `20261213` |  | free number | Seed of the random sample, so a run can be repeated. |
| `--labels` | `path` |  |  | free path | File with labels used for the check. |
| `--runs` | `path` |  |  | from `out_dirs` | Directory that holds the runs (out/runs by default). |
| `--to` | `path` |  |  | free path | write into this directory instead of a new run directory |
| `--workers` (common) | `integer` | `6` |  | free number | Number of parallel workers. |
| `--timeout` | `integer` | `1800` |  | free number | Seconds before a single step is given up. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis quantity-anchor` { #analysis-quantity-anchor }

Numbers of the statute text against the numbers of the IR/Lean, per unit and law (XK6 step 1)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.quantity-anchor">Command flow</a>

**Examples**

```bash
lawlean-cli analysis quantity-anchor --graph <GRAPH> --sym <SYM>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--sym` | `path` |  | yes | from `sym_runs` | sym run directory with answers.jsonl |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis reader-bundle` { #analysis-reader-bundle }

Article reading bundles: 준용 `targets`, `terms`, `delegation` chain, 부칙, decisions (RE1)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.reader-bundle">Command flow</a>

**Examples**

```bash
lawlean-cli analysis reader-bundle --graph <GRAPH> --extract-rules <EXTRACT_RULES>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `path` |  | yes | from `runs` | graph run (`units`, `laws`, `edges`, `parsed/`) |
| `--analyses` | `path` |  |  | from `runs` | analyses run (stage 03): hub_laws.csv and the reference date |
| `--today` | `string` |  |  | free date | reference date YYYY-MM-DD for in-force status (default: the analyses run's date) |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--extract-rules` | `path` |  | yes | from `runs` | extract_rules run (mutatis.jsonl with substitutions) |
| `--budget` | `integer` | `20000` |  | free number | largest size of one bundle in bytes |
| `--law` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | law uid to build; repeat for several (default: every law) |
| `--sample` | `integer` | `0` |  | free number | also write this many seeded articles with their source text for judging |
| `--article` (repeatable) | `string` |  |  | free text; accepts `@file` | article uid to write with its source text for judging; repeat for several |
| `--seed` | `integer` | `7` |  | free number | seed of the sample |
| `--ccourt` | `path` |  |  | from `runs` | ccourt.jsonl of 01c_ccourt (Constitutional Court decisions), if collected |
| `--judgements` | `path` |  |  | free path | json with the hand judgement of the sample (kept in the run) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis reader-impact` { #analysis-reader-impact }

Amendment impact index: what depends on each article, to what depth (RE3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.reader-impact">Command flow</a>

**Examples**

```bash
lawlean-cli analysis reader-impact --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `path` |  | yes | from `runs` | graph run (`units`, `laws`, `edges`, `parsed/`) |
| `--analyses` | `path` |  |  | from `runs` | analyses run (stage 03): hub_laws.csv and the reference date |
| `--today` | `string` |  |  | free date | reference date YYYY-MM-DD for in-force status (default: the analyses run's date) |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--max-depth` | `integer` | `3` |  | free number | how many steps of dependents to follow |
| `--cap` | `integer` | `300` |  | free number | largest number of entries listed per article |
| `--check` (repeatable) | `string` |  |  | free text; accepts `@file` | article uid to check against an independent scan; repeat for several |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis reader-lint` { #analysis-reader-lint }

Draft lint: `complexity`, `style`, `abbreviations`, `delegation` scope and citations of pasted draft text (RE5)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.reader-lint">Command flow</a>

**Examples**

```bash
lawlean-cli analysis reader-lint <FILE> --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `file` (positional) (repeatable) | `path` |  | yes | free path | Draft text files to check: article headings, circled-number paragraphs, numbered items, lettered sub-items. |
| `--graph` | `path` |  | yes | from `runs` | Graph run whose laws and parsed/ files the citations of the draft are resolved against. |
| `--complexity-run` | `path` |  |  | free path | Complexity run whose article metrics give the 95th-percentile limits; default: the newest one that is not superseded. |
| `--kind` | `string` | `statute` |  | one of `ministerial`, `ordinance`, `presidential`, `statute` | Kind of the drafted rule: `statute`, `presidential`, `ministerial` or `ordinance`; a blanket delegation in a statute next to penalties or duties is a candidate. |
| `--parent` | `string` |  |  | free text | Title of the parent statute when the draft is an enforcement decree or rule, so that its short citations resolve. |
| `--show` | `boolean` | `false` |  | switch | Print the findings after the run. |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis reader-obligations` { #analysis-reader-obligations }

Per-actor obligation sheets: `filings`, `deadlines`, `forms`, `sanctions` (RE2)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.reader-obligations">Command flow</a>

**Examples**

```bash
lawlean-cli analysis reader-obligations --graph <GRAPH> --extract-rules <EXTRACT_RULES>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `path` |  | yes | from `runs` | graph run (`units`, `laws`, `edges`, `parsed/`) |
| `--analyses` | `path` |  |  | from `runs` | analyses run (stage 03): hub_laws.csv and the reference date |
| `--today` | `string` |  |  | free date | reference date YYYY-MM-DD for in-force status (default: the analyses run's date) |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--extract-rules` | `path` |  | yes | from `runs` | extract_rules run (sanctions.jsonl) |
| `--law` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | law uid to build; repeat for several (default: every law) |
| `--export` | `string` | `md` |  | one of `md`, `docx`, `both`, `none` | sheet files to write next to the JSON |
| `--actors` | `path` |  |  | free path | actor table (default vocab/actors.tsv) |
| `--filings` | `path` |  |  | free path | filing-noun table (default vocab/filings.tsv) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis reader-similar` { #analysis-reader-similar }

Similar-provision finder: nearest boilerplate cluster members and the majority form (RE4)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.reader-similar">Command flow</a>

**Examples**

```bash
lawlean-cli analysis reader-similar --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `path` |  | yes | from `runs` | graph run (`units`, `laws`, `edges`, `parsed/`) |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--article` (repeatable) | `string` |  |  | free text; accepts `@file` | article or unit uid to look up; repeat for several |
| `--text` (repeatable) | `string` |  |  | free text; accepts `@file` | pasted provision text to look up; repeat for several |
| `--queries` | `path` |  |  | free path | file with one uid or one text per line |
| `--boilerplate` | `path` |  |  | free path | adopted survey_boilerplate run; checked that the clusters are reproduced |
| `--seed` | `integer` | `20261213` |  | free number | seed of the MinHash (the adopted PA6 run used 20261213) |
| `--index-cache` | `path` |  |  | free path | directory that keeps the built index between runs |
| `--judgements` | `path` |  |  | free path | json with the hand judgement of the queries (kept in the run, precision in counts) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis signal-validation` { #analysis-signal-validation }

Do our review signals line up with outside evidence? (N8)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.signal-validation">Command flow</a>

Do our review signals line up with outside evidence? (N8). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis signal-validation
lawlean-cli analysis signal-validation --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Rows per class written to sample.jsonl for hand judgement (seeded); default: 30, 0 for none. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--complexity` | `string` |  |  | from `runs` | Drafting-complexity run (PA2, survey-complexity) (run id or directory); default: the current run of that stage. |
| `--delegation-scope` | `string` |  |  | from `runs` | Delegation-scope run (PA7, survey-delegation-scope) (run id or directory); default: the current run of that stage. |
| `--boilerplate` | `string` |  |  | from `runs` | Boilerplate run (PA6, survey-boilerplate) (run id or directory); default: the current run of that stage. |
| `--verify` | `string` |  |  | from `runs` | Reference-check run (verify_refs) (run id or directory); default: the current run of that stage. |
| `--term-conflicts` | `string` |  |  | from `runs` | Term-conflict run (official-term-conflicts) (run id or directory); default: the current run of that stage. |
| `--interp-index` | `string` |  |  | from `runs` | Interpretation-index run (E1, official-interp-index) (run id or directory); default: the current run of that stage. |
| `--amendment-content` | `string` |  |  | from `runs` | Old/new article run of the latest amendments (B6, official-amendment-content) (run id or directory); default: the current run of that stage. |
| `--hist-n1` | `string` |  |  | free text | Table of constitutional decisions cited by amendments (N1) of lane NH: run id, directory or rows file; optional, skipped when absent. |
| `--hist-n7` | `string` |  |  | free text | Table of amendment history (N7) of lane NH: run id, directory or rows file; optional, skipped when absent. |
| `--years` | `integer` |  |  | free number | Window of the amendment outcome in years before the reference date; default: 5. |
| `--scope` | `string` |  |  | one of `in_force`, `all` | Laws in scope: those in force at the reference date, or all pinned laws; default: in_force. |
| `--reps` | `integer` |  |  | free number | Bootstrap resamples for the 95 percent intervals; default: 200. |
| `--seed` | `integer` |  |  | free number | Seed of the bootstrap and of the samples; default: 20261219. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis structure-baseline` { #analysis-structure-baseline }

Deterministic structure baseline (`condition`, `exception`, `effect`, `ending` class from the Kiwi clause split) against the IR norm fields per 본문/항, with a disagreement list for selective reruns (XK8)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.structure-baseline">Command flow</a>

**Examples**

```bash
lawlean-cli analysis structure-baseline --graph <GRAPH> --sym <SYM>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--sym` | `path` |  | yes | from `sym_runs` | sym run directory with answers.jsonl |
| `--laws` | `string` |  |  | from `laws` | Comma-separated law uids to work on. |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-abbrev` { #analysis-survey-abbrev }

Defined-term and abbreviation consistency review candidates (PA4)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-abbrev">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-abbrev --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-bodies` { #analysis-survey-bodies }

Registry of bodies created by statute, who refers to them, near-duplicate names (PA9)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-bodies">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-bodies --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-boilerplate` { #analysis-survey-boilerplate }

Boilerplate clusters (shingles + MinHash), deviants and 양벌규정 without the due-care proviso (PA6)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-boilerplate">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-boilerplate --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-complexity` { #analysis-survey-complexity }

Article complexity metrics and composite score by law, ministry and year (PA2)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-complexity">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-complexity --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-delegation-scope` { #analysis-survey-delegation-scope }

Scope classes of the delegations: `stated`, `partial`, `blanket`, `procedure` (PA7)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-delegation-scope">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-delegation-scope --graph <GRAPH> --rules <RULES>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--rules` | `string` |  | yes | from `runs` | extract_rules run with the rule records (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-holders` { #analysis-survey-holders }

Holder changes between neighbouring paragraphs (국민 vs 누구든지, 형사피고인 vs 형사피의자) as review candidates (FN7)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-holders">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-holders --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-legal-checks` { #analysis-survey-legal-checks }

Stage 03d on the graph run: periods, deeming, 준용, transitional rules, court annotations (input of PA8)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-legal-checks">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-legal-checks --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-network` { #analysis-survey-network }

Law and article network: degree, PageRank, k-core, `betweenness`, `communities`, `reading` burden (PA1)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-network">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-network --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--analyses` | `string` |  |  | from `runs` | analyses run, for the hub_laws cross-check (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-penalty` { #analysis-survey-penalty }

Penalty proportionality on sanction records; provisional, owner must confirm the ratio table (PA5)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-penalty">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-penalty --graph <GRAPH> --rules <RULES>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--rules` | `string` |  | yes | from `runs` | extract_rules run with the rule records (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-procedure-periods` { #analysis-survey-procedure-periods }

The same procedure with different periods, by procedure noun, with the outliers (PA8)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-procedure-periods">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-procedure-periods --graph <GRAPH> --legal <LEGAL>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--legal` | `string` |  | yes | free text | legal-checks run with legal/periods.jsonl (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis survey-style` { #analysis-survey-style }

Plain-statute wording rule hits per law and ministry, from a sourced rule table (PA3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.survey-style">Command flow</a>

**Examples**

```bash
lawlean-cli analysis survey-style --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | free number | seed of every sampling step |
| `--judgements` | `path` |  |  | free path | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis sym-analyze` { #analysis-sym-analyze }

`Word`, `citation`, `closure` and grounding analyses of a recovered sym run (Q2)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.sym-analyze">Command flow</a>

**Examples**

```bash
lawlean-cli analysis sym-analyze --run <RUN> --out <OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `path` |  | yes | from `runs` | Run (or run directory) to read the input from. |
| `--out` (common) | `path` |  | yes | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--tasks` | `string` | `grounding,citations,closure,words,glossary` |  | free text | Comma-separated analyses to run (all when empty). |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis tax-chain` { #analysis-tax-chain }

Tax computation chain of the pilot law: quantity `nodes`, `operation`, `delegation`, `reference` and overlay edges, exact rate tables, review-candidate checks (TX1, TX2)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.tax-chain">Command flow</a>

**Examples**

```bash
lawlean-cli analysis tax-chain
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--data` | `path` |  |  | from `data_dirs` | pinned corpora directory (contains legalize-kr/); read-only |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--status` | `string` | `in_force` |  | one of `all`, `in_force`, `not_yet_effective` | text read: in_force (default; later versions are listed apart, never read), all (pinned files as they are), or only not_yet_effective |
| `--today` | `string` |  |  | free date | reference date YYYY-MM-DD for in-force status (default: the corpus pin date 2026-12-09) |
| `--overlay` | `path` |  |  | free path | in-force overlay directory (default: <data>/collection/inforce-20261209); used where a pinned file takes effect later |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis tax-lean-spec` { #analysis-tax-lean-spec }

Generate (or check) the Lean constants of the 소득세법 제55조 rate table from the corpus text (TX3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.tax-lean-spec">Command flow</a>

**Examples**

```bash
lawlean-cli analysis tax-lean-spec
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--data` | `path` |  |  | from `data_dirs` | pinned corpora directory (contains legalize-kr/); read-only |
| `--check` | `boolean` | `false` |  | switch | compare the committed Lean file with the regenerated text; exit 1 if it differs |
| `--out-file` | `path` |  |  | free path | Lean file to write (default lean/Lawlean/Tax/Generated/Article55.lean) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis tax-ops` { #analysis-tax-ops }

Arithmetic phrase forms of the pilot tax law and its companions, with coverage counts and a sample for a judge (TX0)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.tax-ops">Command flow</a>

**Examples**

```bash
lawlean-cli analysis tax-ops
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--data` | `path` |  |  | from `data_dirs` | pinned corpora directory (contains legalize-kr/); read-only |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--no-companions` | `boolean` | `false` |  | switch | read only the pilot income tax law, not its companion laws |
| `--sample-n` | `integer` | `20` |  | free number | sentences in the sample for the independent judge |
| `--seed` | `integer` | `20261219` |  | free number | seed of the sample |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis temporal` { #analysis-temporal }

Time axis over the version chain (needs full history)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.temporal">Command flow</a>

Time axis over the version chain (needs full history). Reads the outputs of earlier runs: `edges`, `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `analysis`.

**Examples**

```bash
lawlean-cli analysis temporal --history-git <HISTORY_GIT>
lawlean-cli analysis temporal --history-git <HISTORY_GIT> --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cmd` | `string` | `drift` |  | one of `drift`, `snapshot`, `diff` | `drift`: laws whose amendments missed a dependent; `snapshot`: the state at one date; `diff`: the changes between two dates. |
| `--history-git` | `string` |  | yes | free text | Bare git history of the statute corpus (needs the full history, not the pinned shallow clone). |
| `--at` | `string` |  |  | free date | Date to look at, as YYYY-MM-DD. |
| `--at2` | `string` |  |  | free date | Second date of a comparison, as YYYY-MM-DD. |
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--max-versions` | `integer` |  |  | free number | `drift`: how many versions to walk back. |
| `--workers` | `integer` |  |  | free number | `drift`: number of processes (0 = the smaller of 8 and the CPU count). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis term-clusters` { #analysis-term-clusters }

Frequent terms and clusters

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.term-clusters">Command flow</a>

Frequent terms and clusters. Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `term_clusters`.

**Examples**

```bash
lawlean-cli analysis term-clusters
lawlean-cli analysis term-clusters --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--top` | `integer` |  |  | free number | Number of most frequent terms to keep. |
| `--min-freq` | `integer` |  |  | free number | Smallest frequency for an item to be listed. |
| `--min-variety` | `integer` |  |  | free number | Smallest number of different contexts for a term to be listed. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis term-types` { #analysis-term-types }

Rule-based term types

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.term-types">Command flow</a>

Rule-based term types. Reads the outputs of earlier runs: `laws`, `term_clusters` (the current run of the producing stage unless --input-run names another). Writes: `term_types`.

**Examples**

```bash
lawlean-cli analysis term-types
lawlean-cli analysis term-types --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--min-margin` | `number` |  |  | free number | Smallest score margin between the best and the second type. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis terms-apply` { #analysis-terms-apply }

Term relations: add outcome columns (`explained`, `provisional`, `open`, `no` relation) to the candidates of a holders survey run; no candidate is dropped

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.terms-apply">Command flow</a>

**Examples**

```bash
lawlean-cli analysis terms-apply --run <RUN> --holders <HOLDERS>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | Terms run that holds the data and the closure to apply. |
| `--holders` | `string` |  | yes | free text | Holders survey run whose candidates.tsv and low_priority.tsv get the outcome columns. |
| `--allow-conflicts` | `boolean` | `false` |  | switch | Apply even if the terms run has consistency conflicts. |
| `--no-tui --plain` | `boolean` | `false` |  | switch | Print plain lines instead of the dashboard. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis terms-build` { #analysis-terms-build }

Term relations: check the data files (vocab/terms) against the pinned graph, derive the closure with provenance and write a terms run

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.terms-build">Command flow</a>

**Examples**

```bash
lawlean-cli analysis terms-build --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | Graph run with laws.jsonl and units.jsonl; every quote of the term data is checked against its unit. |
| `--data` | `path` |  |  | from `data_dirs` | Directory with terms.tsv, relations.jsonl, anchors.tsv, families.tsv and policy.json (default: vocab/terms). |
| `--no-tui --plain` | `boolean` | `false` |  | switch | Print plain lines instead of the dashboard. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis terms-check` { #analysis-terms-check }

Term relations: consistency checks C0-C8 of a terms run (strict-subset cycles, disjoint vs `subset`, `scope`, `sources`, `readings`); exit code 1 on a conflict

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.terms-check">Command flow</a>

**Examples**

```bash
lawlean-cli analysis terms-check --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | Terms run to check (an id under out/runs or a directory). |
| `--graph` | `string` |  |  | from `runs` | Graph run for the source checks of C6 (default: the graph run the terms run was built from). |
| `--no-tui --plain` | `boolean` | `false` |  | switch | Print plain lines instead of the dashboard. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis terms-lean` { #analysis-terms-lean }

Term relations: generate the Lean modules Lawlean.Terms (relations as hypothesis bundles by status, disputed readings as alternative Props) and optionally build them

Kind: tool (a script behind one command); Resource class: `lean`

<a href="../command-flow/#analysis.terms-lean">Command flow</a>

**Examples**

```bash
lawlean-cli analysis terms-lean --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | Terms run whose data the Lean modules are generated from. |
| `--install` | `boolean` | `false` |  | switch | Also write the generated files into the Lean project (lean/Lawlean/Terms). |
| `--lean-dir` | `path` |  |  | from `lean_dirs` | Lean project directory (default: lean/ of this repository). |
| `--build` | `boolean` | `false` |  | switch | Run `lake build Lawlean.Terms` in the Lean project and record the result. |
| `--no-tui --plain` | `boolean` | `false` |  | switch | Print plain lines instead of the dashboard. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis terms-status` { #analysis-terms-status }

Term relations: counts by type and status, open relations and the head of the worklist of a terms run

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.terms-status">Command flow</a>

**Examples**

```bash
lawlean-cli analysis terms-status
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  |  | from `runs` | Terms run to summarise (default: the data files of vocab/terms). |
| `--data` | `path` |  |  | from `data_dirs` | Data directory to summarise when no run is given. |
| `--json` | `boolean` | `false` |  | switch | Print machine-readable JSON. |
| `--no-tui --plain` | `boolean` | `false` |  | switch | Print plain lines instead of the dashboard. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis terms-treaty-lean` { #analysis-terms-treaty-lean }

Treaty extension: generate the Lean modules Lawlean.Treaty from a treaty_ext run (treaty provisions as units, holdsByTreaty per record with its verdict, domestic effect as an open hypothesis) and optionally build them

Kind: tool (a script behind one command); Resource class: `lean`

<a href="../command-flow/#analysis.terms-treaty-lean">Command flow</a>

**Examples**

```bash
lawlean-cli analysis terms-treaty-lean --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | Treaty_ext run (extension.jsonl, treaties.tsv, rights.tsv) the Lean modules are generated from. |
| `--install` | `boolean` | `false` |  | switch | Also write the generated files into the Lean project (lean/Lawlean/Treaty/Gen). |
| `--lean-dir` | `path` |  |  | from `lean_dirs` | Lean project directory (default: lean/ of this repository). |
| `--build` | `boolean` | `false` |  | switch | Run `lake build Lawlean.Treaty` in the Lean project and record the result. |
| `--no-tui --plain` | `boolean` | `false` |  | switch | Print plain lines instead of the dashboard. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis translation-status` { #analysis-translation-status }

Translation status per unit (typed, structural-only, `opaque`, `unsplit`, `skipped`) with numeric anchor coverage (XK9)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.translation-status">Command flow</a>

**Examples**

```bash
lawlean-cli analysis translation-status --graph <GRAPH> --sym <SYM>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `string` |  | yes | from `runs` | graph run (id under out/runs or directory) |
| `--sym` | `path` |  | yes | from `sym_runs` | sym run directory with answers.jsonl |
| `--no-tui --plain` | `boolean` | `false` |  | switch | status lines (the default; kept for the stage wrapper) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis treaty-implementation` { #analysis-treaty-implementation }

Statutes that implement treaties (G2)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.treaty-implementation">Command flow</a>

Statutes that implement treaties (G2). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis treaty-implementation
lawlean-cli analysis treaty-implementation --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis treaty-refs` { #analysis-treaty-refs }

Treaty names in statutes against the law.go.kr treaty records (G1)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.treaty-refs">Command flow</a>

Treaty names in statutes against the law.go.kr treaty records (G1). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli analysis treaty-refs
lawlean-cli analysis treaty-refs --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | free path | law.go.kr cache directory; default: data/collection/lawgo-api. |
| `--snapshot` | `string` |  |  | from `runs` | Read the same cache files as an earlier run of this analysis (run id or directory). |
| `--date` | `string` |  |  | free text | Reference date, YYYY-MM-DD; default: 2026-12-09. |
| `--laws` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | Restrict to these laws (uid or title). |
| `--sample` | `integer` |  |  | free number | Also write this many seeded rows to sample.jsonl for hand judgement. |
| `--settle` | `number` |  |  | free number | Skip cache files written within this many seconds (the collector may still be writing). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis unit-cycles` { #analysis-unit-cycles }

Cycles at article and unit level

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#analysis.unit-cycles">Command flow</a>

Cycles at article and unit level. Reads the outputs of earlier runs: `edges`, `law_graph`, `laws`, `term_uses`, `terms` (the current run of the producing stage unless --input-run names another). Writes: `analysis`.

**Examples**

```bash
lawlean-cli analysis unit-cycles
lawlean-cli analysis unit-cycles --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `analysis verbs` { #analysis-verbs }

Legal verb lexicon candidates (Q1.3)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#analysis.verbs">Command flow</a>

**Examples**

```bash
lawlean-cli analysis verbs
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--out` (common) | `path` |  |  | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--top` | `integer` | `200` |  | free number | How many of the highest-ranked items to keep. |
| `--workers` (common) | `integer` | `6` |  | free number | Number of parallel workers. |
| `--tsv` | `path` |  |  | free path | Path of the TSV file to write. |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |
