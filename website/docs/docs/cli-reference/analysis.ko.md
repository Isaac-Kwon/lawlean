# 분석 (analysis)

Rule-based analyses over the corpus and the graph.

| 명령 | 요약 |
|---|---|
| [`adr-measure`](#analysis-adr-measure) | Measurements quoted in the architecture decision records (Q3.2) |
| [`analyses`](#analysis-analyses) | Rule-based analyses on the graph |
| [`base-vocab`](#analysis-base-vocab) | Links from the corpus to the base vocabulary |
| [`base-vocab-build`](#analysis-base-vocab-build) | Build the base vocabulary files |
| [`clauses`](#analysis-clauses) | Clause split and particle role candidates (Q1.2) |
| [`conflicts`](#analysis-conflicts) | Conflict candidates and report |
| [`decompose`](#analysis-decompose) | Split sentences into clauses |
| [`ext-analyses`](#analysis-ext-analyses) | Analyses across rules, ordinances and precedents |
| [`extract-rules`](#analysis-extract-rules) | Extract by rule what needs no model: sanctions, delegations, comparisons |
| [`foundation-measure`](#analysis-foundation-measure) | Measure how sym answers name their predicates (ADR 0004) |
| [`gosi-link`](#analysis-gosi-link) | Link administrative rules to the statute provisions that delegate to them (Q3.1) |
| [`implicit-terms`](#analysis-implicit-terms) | Implicit cross-law term links |
| [`law-dates`](#analysis-law-dates) | Date table of the pinned snapshot and date-based queries (Q1.1) |
| [`legal-checks`](#analysis-legal-checks) | Statute-specific structures and checks |
| [`open-texture`](#analysis-open-texture) | Open-texture registry |
| [`predicates`](#analysis-predicates) | Clause-final predicates and action families |
| [`prefilter`](#analysis-prefilter) | Rule routes over the pinned corpora (T0 prefilter) |
| [`q5-compare`](#analysis-q5-compare) | Compare sym answers across the corpus (Q5) |
| [`q5-corpus`](#analysis-q5-corpus) | Corpus measurements for Q5 |
| [`quantities`](#analysis-quantities) | Numbers in sym answers as typed values (N1.1) |
| [`reader-bundle`](#analysis-reader-bundle) | Article reading bundles: 준용 targets, terms, delegation chain, 부칙, decisions (RE1) |
| [`reader-impact`](#analysis-reader-impact) | Amendment impact index: what depends on each article, to what depth (RE3) |
| [`reader-obligations`](#analysis-reader-obligations) | Per-actor obligation sheets: filings, deadlines, forms, sanctions (RE2) |
| [`survey-abbrev`](#analysis-survey-abbrev) | Defined-term and abbreviation consistency review candidates (PA4) |
| [`survey-bodies`](#analysis-survey-bodies) | Registry of bodies created by statute, who refers to them, near-duplicate names (PA9) |
| [`survey-boilerplate`](#analysis-survey-boilerplate) | Boilerplate clusters (shingles + MinHash), deviants and 양벌규정 without the due-care proviso (PA6) |
| [`survey-complexity`](#analysis-survey-complexity) | Article complexity metrics and composite score by law, ministry and year (PA2) |
| [`survey-delegation-scope`](#analysis-survey-delegation-scope) | Scope classes of the delegations: stated, partial, blanket, procedure (PA7) |
| [`survey-legal-checks`](#analysis-survey-legal-checks) | Stage 03d on the graph run: periods, deeming, 준용, transitional rules, court annotations (input of PA8) |
| [`survey-network`](#analysis-survey-network) | Law and article network: degree, PageRank, k-core, betweenness, communities, reading burden (PA1) |
| [`survey-penalty`](#analysis-survey-penalty) | Penalty proportionality on sanction records; provisional, owner must confirm the ratio table (PA5) |
| [`survey-procedure-periods`](#analysis-survey-procedure-periods) | The same procedure with different periods, by procedure noun, with the outliers (PA8) |
| [`survey-style`](#analysis-survey-style) | Plain-statute wording rule hits per law and ministry, from a sourced rule table (PA3) |
| [`sym-analyze`](#analysis-sym-analyze) | Word, citation, closure and grounding analyses of a recovered sym run (Q2) |
| [`temporal`](#analysis-temporal) | Time axis over the version chain (needs full history) |
| [`term-clusters`](#analysis-term-clusters) | Frequent terms and clusters |
| [`term-types`](#analysis-term-types) | Rule-based term types |
| [`unit-cycles`](#analysis-unit-cycles) | Cycles at article and unit level |
| [`verbs`](#analysis-verbs) | Legal verb lexicon candidates (Q1.3) |

### `analysis adr-measure` { #analysis-adr-measure }

Measurements quoted in the architecture decision records (Q3.2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis adr-measure
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--statutes` | `path` |  |  | 자유 입력 (path) | Directory or run with the statute texts. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis analyses` { #analysis-analyses }

Rule-based analyses on the graph

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Rule-based analyses on the graph. Reads the outputs of earlier runs: edges, law_graph, laws, term_uses, terms, units (the current run of the producing stage unless --input-run names another). Writes: analysis.

**예시**

```bash
lawlean-cli analysis analyses
lawlean-cli analysis analyses --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--today` | `string` |  |  | 자유 입력 (date) | YYYY-MM-DD; default: the corpus pin date |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis base-vocab` { #analysis-base-vocab }

Links from the corpus to the base vocabulary

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Links from the corpus to the base vocabulary. Reads the outputs of earlier runs: laws, terms, units (the current run of the producing stage unless --input-run names another). Writes: base_links.

**예시**

```bash
lawlean-cli analysis base-vocab
lawlean-cli analysis base-vocab --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--lean` | `string` |  |  | 자유 입력 (text) | Law uid for which a Lean scaffold of the base vocabulary is written. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis base-vocab-build` { #analysis-base-vocab-build }

Build the base vocabulary files

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis base-vocab-build --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  | 예 | 자유 입력 (path) | 01/02 output dir that contains the six codes |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis clauses` { #analysis-clauses }

Clause split and particle role candidates (Q1.2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis clauses
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  |  | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | L-ID (repeat) |
| `--all` | `boolean` | `false` |  | 켜고 끄는 스위치 | every statute (no comparison) |
| `--jobs` | `integer` | `22` |  | 자유 입력 (number) | Number of parallel processes. |
| `--plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines instead of the progress screen |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis conflicts` { #analysis-conflicts }

Conflict candidates and report

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Conflict candidates and report. Reads the outputs of earlier runs: edges, laws, units (the current run of the producing stage unless --input-run names another). Writes: analysis.

**예시**

```bash
lawlean-cli analysis conflicts
lawlean-cli analysis conflicts --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cmd` | `string` | `collect` |  | 다음 중 하나 `collect`, `report` | collect: gather conflict candidates; report: write the report after the model review. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis decompose` { #analysis-decompose }

Split sentences into clauses

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Split sentences into clauses. Reads the outputs of earlier runs: laws, units (the current run of the producing stage unless --input-run names another). Writes: decomp.

**예시**

```bash
lawlean-cli analysis decompose
lawlean-cli analysis decompose --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--samples` | `integer` |  |  | 자유 입력 (number) | Number of example sentences kept per pattern. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis ext-analyses` { #analysis-ext-analyses }

Analyses across rules, ordinances and precedents

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Analyses across rules, ordinances and precedents. Reads the outputs of earlier runs: edges, laws, units (the current run of the producing stage unless --input-run names another). Writes: analysis.

**예시**

```bash
lawlean-cli analysis ext-analyses
lawlean-cli analysis ext-analyses --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis extract-rules` { #analysis-extract-rules }

Extract by rule what needs no model: sanctions, delegations, comparisons

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis extract-rules --graph <GRAPH> --gate <GATE> --answers <ANSWERS>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | stage 02 run directory |
| `--gate` | `path` |  | 예 | `runs`에서 | ml_gate run (best.jsonl, articles.jsonl) |
| `--answers` | `path` |  | 예 | `runs`에서 | batch recovery run |
| `--name` | `string` | `haiku_laws` |  | 자유 입력 (text) | sym run inside <answers>/sym_run |
| `--corpus` | `path` |  |  | 자유 입력 (path) | Corpus to work on. The choices list the corpora of this command. |
| `--ml` | `path` |  |  | 자유 입력 (path) | Directory of lawlean-ml output to use. |
| `--cache` | `path` |  |  | 자유 입력 (path) | Directory with the cached law.go.kr answers. |
| `--admrule` | `path` |  |  | 자유 입력 (path) | Directory of the administrative-rule corpus (admrule-kr checkout at the pinned commit). |
| `--out` | `path` |  |  | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--workers` | `integer` | `6` |  | 자유 입력 (number) | Number of parallel workers. |
| `--seed` | `integer` | `20261212` |  | 자유 입력 (number) | Seed of the random sample, so a run can be repeated. |
| `--profile` | `string` | `local` |  | `profiles`에서 | compute profile name recorded in the manifest |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis foundation-measure` { #analysis-foundation-measure }

Measure how sym answers name their predicates (ADR 0004)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis foundation-measure
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `cmd` (위치 인자) | `string` | `measure` |  | 다음 중 하나 `measure`, `score` | Which action to run; the choices list every action of this command. |
| `--run` | `path` |  |  | `runs`에서 | Run (or run directory) to read the input from. |
| `--sample-per-tier` | `integer` | `40` |  | 자유 입력 (number) | Sample size per tier. |
| `--seed` | `integer` | `20261212` |  | 자유 입력 (number) | Seed of the random sample, so a run can be repeated. |
| `--terms` | `path` |  |  | 자유 입력 (path) | stage 02 terms.jsonl of the full corpus (law-defined terms) |
| `--sample` | `path` |  |  | 자유 입력 (path) | Use a random sample of this size instead of everything. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis gosi-link` { #analysis-gosi-link }

Link administrative rules to the statute provisions that delegate to them (Q3.1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis gosi-link
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--data` | `path` |  |  | `data_dirs`에서 | Data directory that holds the corpora (the workspace data folder by default). |
| `--statutes` | `path` |  |  | 자유 입력 (path) | Directory or run with the statute texts. |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | Stop after this many items (0 or empty: no limit). |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis implicit-terms` { #analysis-implicit-terms }

Implicit cross-law term links

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Implicit cross-law term links. Reads the outputs of earlier runs: law_graph, laws, terms, units (the current run of the producing stage unless --input-run names another). Writes: implicit_terms.

**예시**

```bash
lawlean-cli analysis implicit-terms
lawlean-cli analysis implicit-terms --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--max-cand` | `integer` |  |  | 자유 입력 (number) | Largest number of candidate links kept per term. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis law-dates` { #analysis-law-dates }

Date table of the pinned snapshot and date-based queries (Q1.1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis law-dates <CMD>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `cmd` (위치 인자) | `string` |  | 예 | 다음 중 하나 `build`, `at`, `verify` | build: make the date table; at: laws in force on a date; verify: check the table. |
| `--data` | `path` |  |  | `data_dirs`에서 | Data directory that holds the corpora (the workspace data folder by default). |
| `--corpus` (반복 가능) | `string` |  |  | 다음 중 하나 `law`, `admrule`, `ordinance` | Corpus to work on. The choices list the corpora of this command. |
| `--run` | `path` |  |  | `runs`에서 | Run of the date table to read. |
| `--at` | `string` |  |  | 자유 입력 (date) | Date to look at, as YYYY-MM-DD. |
| `--list` | `string` |  |  | 다음 중 하나 `in_force`, `pending`, `unavailable`, `repealed`, `unknown` | Which kind of law to list: in force, pending, unavailable, repealed or unknown. |
| `--limit` | `integer` | `10` |  | 자유 입력 (number) | Stop after this many items (0 or empty: no limit). |
| `--seed` | `integer` | `0` |  | 자유 입력 (number) | Seed of the random sample, so a run can be repeated. |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis legal-checks` { #analysis-legal-checks }

Statute-specific structures and checks

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Statute-specific structures and checks. Reads the outputs of earlier runs: edges, law_graph, laws, parsed_docs, term_uses, terms, units (the current run of the producing stage unless --input-run names another). Writes: analysis.

**예시**

```bash
lawlean-cli analysis legal-checks
lawlean-cli analysis legal-checks --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--min-cite` | `integer` |  |  | 자유 입력 (number) | Smallest number of citations for a statute to be listed. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis open-texture` { #analysis-open-texture }

Open-texture registry

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Open-texture registry. Reads the outputs of earlier runs: units (the current run of the producing stage unless --input-run names another). Writes: analysis.

**예시**

```bash
lawlean-cli analysis open-texture
lawlean-cli analysis open-texture --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` (반복 가능) | `string` |  |  | 다음 중 하나 `law`, `admrule`, `ordinance` | Corpora to scan; empty means all. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis predicates` { #analysis-predicates }

Clause-final predicates and action families

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Clause-final predicates and action families. Reads the outputs of earlier runs: laws, units (the current run of the producing stage unless --input-run names another). Writes: predicates.

**예시**

```bash
lawlean-cli analysis predicates
lawlean-cli analysis predicates --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--min-freq` | `integer` |  |  | 자유 입력 (number) | Smallest frequency for an item to be listed. |
| `--examples` | `integer` |  |  | 자유 입력 (number) | Number of example sentences kept per predicate. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis prefilter` { #analysis-prefilter }

Rule routes over the pinned corpora (T0 prefilter)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis prefilter
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` (반복 가능) | `string` |  |  | 다음 중 하나 `admrule-kr`, `legalize-kr`, `ordinance-kr` | default: all three |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | Number of parallel workers. |
| `--sample` | `integer` | `100` |  | 자유 입력 (number) | Use a random sample of this size instead of everything. |
| `--seed` | `integer` | `20261212` |  | 자유 입력 (number) | Seed of the random sample, so a run can be repeated. |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis q5-compare` { #analysis-q5-compare }

Compare sym answers across the corpus (Q5)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis q5-compare --sym <SYM> --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` | `path` |  | 예 | `sym_runs`에서 | Run or directory with the sym (symbolic IR) answers. |
| `--out` | `path` |  | 예 | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | Number of parallel workers. |
| `--sample` | `integer` | `25` |  | 자유 입력 (number) | Use a random sample of this size instead of everything. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis q5-corpus` { #analysis-q5-corpus }

Corpus measurements for Q5

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis q5-corpus --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  | 예 | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | Number of parallel workers. |
| `--sample` | `integer` | `100` |  | 자유 입력 (number) | Use a random sample of this size instead of everything. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis quantities` { #analysis-quantities }

Numbers in sym answers as typed values (N1.1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis quantities --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` | `path` |  | 예 | `sym_runs`에서 | sym run directory with answers.jsonl |
| `--out` | `path` |  |  | 자유 입력 (path) | pipeline out the answers were made from |
| `--sanctions` | `path` |  |  | 자유 입력 (path) | sanctions.jsonl of an extract_rules run (rule ceilings) |
| `--lean-dir` | `path` |  |  | `lean_dirs`에서 | built Lake project (lake build Lawlean.Sym) |
| `--compile` | `boolean` | `false` |  | 켜고 끄는 스위치 | elaborate PIPA and --sample-laws other groups |
| `--sample-laws` | `integer` | `20` |  | 자유 입력 (number) | Use a random sample of this many laws. |
| `--max-lean-kb` | `integer` | `400` |  | 자유 입력 (number) | skip larger groups in the compile sample |
| `--sample` | `integer` | `50` |  | 자유 입력 (number) | Use a random sample of this size instead of everything. |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | Seed of the random sample, so a run can be repeated. |
| `--labels` | `path` |  |  | 자유 입력 (path) | File with labels used for the check. |
| `--runs` | `path` |  |  | `out_dirs`에서 | Directory that holds the runs (out/runs by default). |
| `--to` | `path` |  |  | 자유 입력 (path) | write into this directory instead of a new run directory |
| `--workers` | `integer` | `6` |  | 자유 입력 (number) | Number of parallel workers. |
| `--timeout` | `integer` | `1800` |  | 자유 입력 (number) | Seconds before a single step is given up. |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | Print plain lines instead of the full-screen dashboard. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis reader-bundle` { #analysis-reader-bundle }

Article reading bundles: 준용 targets, terms, delegation chain, 부칙, decisions (RE1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis reader-bundle --graph <GRAPH> --extract-rules <EXTRACT_RULES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | graph run (units, laws, edges, parsed/) |
| `--analyses` | `path` |  |  | 자유 입력 (path) | analyses run (stage 03): hub_laws.csv and the reference date |
| `--today` | `string` |  |  | 자유 입력 (date) | reference date YYYY-MM-DD for in-force status (default: the analyses run's date) |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines instead of the screen |
| `--extract-rules` | `path` |  | 예 | 자유 입력 (path) | extract_rules run (mutatis.jsonl with substitutions) |
| `--budget` | `integer` | `20000` |  | 자유 입력 (number) | largest size of one bundle in bytes |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | law uid to build; repeat for several (default: every law) |
| `--sample` | `integer` | `0` |  | 자유 입력 (number) | also write this many seeded articles with their source text for judging |
| `--article` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | article uid to write with its source text for judging; repeat for several |
| `--seed` | `integer` | `7` |  | 자유 입력 (number) | seed of the sample |
| `--ccourt` | `path` |  |  | 자유 입력 (path) | ccourt.jsonl of 01c_ccourt (Constitutional Court decisions), if collected |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json with the hand judgement of the sample (kept in the run) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis reader-impact` { #analysis-reader-impact }

Amendment impact index: what depends on each article, to what depth (RE3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis reader-impact --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | graph run (units, laws, edges, parsed/) |
| `--analyses` | `path` |  |  | 자유 입력 (path) | analyses run (stage 03): hub_laws.csv and the reference date |
| `--today` | `string` |  |  | 자유 입력 (date) | reference date YYYY-MM-DD for in-force status (default: the analyses run's date) |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines instead of the screen |
| `--max-depth` | `integer` | `3` |  | 자유 입력 (number) | how many steps of dependents to follow |
| `--cap` | `integer` | `300` |  | 자유 입력 (number) | largest number of entries listed per article |
| `--check` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | article uid to check against an independent scan; repeat for several |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis reader-obligations` { #analysis-reader-obligations }

Per-actor obligation sheets: filings, deadlines, forms, sanctions (RE2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis reader-obligations --graph <GRAPH> --extract-rules <EXTRACT_RULES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | graph run (units, laws, edges, parsed/) |
| `--analyses` | `path` |  |  | 자유 입력 (path) | analyses run (stage 03): hub_laws.csv and the reference date |
| `--today` | `string` |  |  | 자유 입력 (date) | reference date YYYY-MM-DD for in-force status (default: the analyses run's date) |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines instead of the screen |
| `--extract-rules` | `path` |  | 예 | 자유 입력 (path) | extract_rules run (sanctions.jsonl) |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | law uid to build; repeat for several (default: every law) |
| `--export` | `string` | `md` |  | 다음 중 하나 `md`, `docx`, `both`, `none` | sheet files to write next to the JSON |
| `--actors` | `path` |  |  | 자유 입력 (path) | actor table (default vocab/actors.tsv) |
| `--filings` | `path` |  |  | 자유 입력 (path) | filing-noun table (default vocab/filings.tsv) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-abbrev` { #analysis-survey-abbrev }

Defined-term and abbreviation consistency review candidates (PA4)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-abbrev --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-bodies` { #analysis-survey-bodies }

Registry of bodies created by statute, who refers to them, near-duplicate names (PA9)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-bodies --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-boilerplate` { #analysis-survey-boilerplate }

Boilerplate clusters (shingles + MinHash), deviants and 양벌규정 without the due-care proviso (PA6)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-boilerplate --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-complexity` { #analysis-survey-complexity }

Article complexity metrics and composite score by law, ministry and year (PA2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-complexity --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-delegation-scope` { #analysis-survey-delegation-scope }

Scope classes of the delegations: stated, partial, blanket, procedure (PA7)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-delegation-scope --graph <GRAPH> --rules <RULES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--rules` | `string` |  | 예 | 자유 입력 (text) | extract_rules run with the rule records (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-legal-checks` { #analysis-survey-legal-checks }

Stage 03d on the graph run: periods, deeming, 준용, transitional rules, court annotations (input of PA8)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-legal-checks --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-network` { #analysis-survey-network }

Law and article network: degree, PageRank, k-core, betweenness, communities, reading burden (PA1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-network --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--analyses` | `string` |  |  | 자유 입력 (text) | analyses run, for the hub_laws cross-check (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-penalty` { #analysis-survey-penalty }

Penalty proportionality on sanction records; provisional, owner must confirm the ratio table (PA5)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-penalty --graph <GRAPH> --rules <RULES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--rules` | `string` |  | 예 | 자유 입력 (text) | extract_rules run with the rule records (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-procedure-periods` { #analysis-survey-procedure-periods }

The same procedure with different periods, by procedure noun, with the outliers (PA8)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-procedure-periods --graph <GRAPH> --legal <LEGAL>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--legal` | `string` |  | 예 | 자유 입력 (text) | legal-checks run with legal/periods.jsonl (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis survey-style` { #analysis-survey-style }

Plain-statute wording rule hits per law and ministry, from a sourced rule table (PA3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis survey-style --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | graph run (id under out/runs or directory) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | seed of every sampling step |
| `--judgements` | `path` |  |  | 자유 입력 (path) | json file with the hand judgement of the 30-row samples |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines (the default; kept for the stage wrapper) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis sym-analyze` { #analysis-sym-analyze }

Word, citation, closure and grounding analyses of a recovered sym run (Q2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis sym-analyze --run <RUN> --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | Run (or run directory) to read the input from. |
| `--out` | `path` |  | 예 | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--tasks` | `string` | `grounding,citations,closure,words,glossary` |  | 자유 입력 (text) | Comma-separated analyses to run (all when empty). |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `analysis temporal` { #analysis-temporal }

Time axis over the version chain (needs full history)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Time axis over the version chain (needs full history). Reads the outputs of earlier runs: edges, laws, units (the current run of the producing stage unless --input-run names another). Writes: analysis.

**예시**

```bash
lawlean-cli analysis temporal --history-git <HISTORY_GIT>
lawlean-cli analysis temporal --history-git <HISTORY_GIT> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cmd` | `string` | `drift` |  | 다음 중 하나 `drift`, `snapshot`, `diff` | drift: laws whose amendments missed a dependent; snapshot: the state at one date; diff: the changes between two dates. |
| `--history-git` | `string` |  | 예 | 자유 입력 (text) | Bare git history of the statute corpus (needs the full history, not the pinned shallow clone). |
| `--at` | `string` |  |  | 자유 입력 (date) | Date to look at, as YYYY-MM-DD. |
| `--at2` | `string` |  |  | 자유 입력 (date) | Second date of a comparison, as YYYY-MM-DD. |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis term-clusters` { #analysis-term-clusters }

Frequent terms and clusters

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Frequent terms and clusters. Reads the outputs of earlier runs: laws, units (the current run of the producing stage unless --input-run names another). Writes: term_clusters.

**예시**

```bash
lawlean-cli analysis term-clusters
lawlean-cli analysis term-clusters --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--top` | `integer` |  |  | 자유 입력 (number) | Number of most frequent terms to keep. |
| `--min-freq` | `integer` |  |  | 자유 입력 (number) | Smallest frequency for an item to be listed. |
| `--min-variety` | `integer` |  |  | 자유 입력 (number) | Smallest number of different contexts for a term to be listed. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis term-types` { #analysis-term-types }

Rule-based term types

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Rule-based term types. Reads the outputs of earlier runs: laws, term_clusters (the current run of the producing stage unless --input-run names another). Writes: term_types.

**예시**

```bash
lawlean-cli analysis term-types
lawlean-cli analysis term-types --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--min-margin` | `number` |  |  | 자유 입력 (number) | Smallest score margin between the best and the second type. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis unit-cycles` { #analysis-unit-cycles }

Cycles at article and unit level

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Cycles at article and unit level. Reads the outputs of earlier runs: edges, law_graph, laws, term_uses, terms (the current run of the producing stage unless --input-run names another). Writes: analysis.

**예시**

```bash
lawlean-cli analysis unit-cycles
lawlean-cli analysis unit-cycles --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `analysis verbs` { #analysis-verbs }

Legal verb lexicon candidates (Q1.3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli analysis verbs
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  |  | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--top` | `integer` | `200` |  | 자유 입력 (number) | How many of the highest-ranked items to keep. |
| `--workers` | `integer` | `22` |  | 자유 입력 (number) | Number of parallel workers. |
| `--tsv` | `path` |  |  | 자유 입력 (path) | Path of the TSV file to write. |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
