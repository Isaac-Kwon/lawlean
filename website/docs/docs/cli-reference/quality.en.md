# `lawlean-cli quality`

Checks of answers and references.

| Commands | Summary |
|---|---|
| [`check`](#quality-check) | Defect checks in Python and Lean |
| [`check-pins`](#quality-check-pins) | Check that every corpus is at its pinned commit |
| [`coverage`](#quality-coverage) | Source-to-IR coverage gate (omission checks and anchors) |
| [`grounding`](#quality-grounding) | Check that every predicate of a sym answer is grounded in the source text |
| [`ir-accounting`](#quality-ir-accounting) | Check that every deontic ending of a sym run's articles is consumed by exactly one norm or skip slot (review candidates, no model call) |
| [`ir-gate`](#quality-ir-gate) | Compare the norms of a sym run with the annotation labels and list the units to rerun, with a reason (draft reading table, no model call) |
| [`linkcheck`](#quality-linkcheck) | Check relative links and heading anchors in Markdown files |
| [`parse-vs-official`](#quality-parse-vs-official) | Our 조/항/호/목 segmentation against law.go.kr bodies (I1) |
| [`rule-checks`](#quality-rule-checks) | Rule checks without IR (citation wording, sanction to deleted article, R3 deeming) |
| [`spdx`](#quality-spdx) | Check or add the SPDX licence header of every tracked source file |
| [`transdefects-check`](#quality-transdefects-check) | Translation-defect layer over a sym run: findings TD1-TD6, report only (XK17) |
| [`transdefects-sample`](#quality-transdefects-sample) | Draw a seeded sample of translation-defect findings for review (XK17) |
| [`unit-hashes`](#quality-unit-hashes) | Unit text hashes against law.go.kr bodies (I2) |
| [`unit-headings`](#quality-unit-headings) | List the units whose text holds a heading of the next article or paragraph (XK19; plain-text output) |
| [`verify-refs`](#quality-verify-refs) | Check the graph's article references (review candidates) |

### `quality check` { #quality-check }

Defect checks in Python and Lean

Kind: stage (writes a run with a manifest); Resource class: `lean`

<a href="../command-flow/#quality.check">Command flow</a>

Defect checks in Python and Lean. Writes: `check_report`.

**Examples**

```bash
lawlean-cli quality check
lawlean-cli quality check --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--cmd` | `string` | `check` |  | one of `check`, `lean`, `all` | `check`: Python checks; `lean`: compile the Lean files; `all`: both. |
| `--laws` | `string` |  |  | from `laws` | Comma-separated law uids to work on. |
| `--today` | `string` |  |  | free date | Date taken as today, as YYYY-MM-DD (default: the corpus pin date). |
| `--examples` | `integer` |  |  | free number | Number of example rows kept per finding. |
| `--jobs` | `integer` |  |  | free number | Number of parallel processes. |
| `--timeout` | `integer` |  |  | free number | Seconds before a single step is given up. |
| `--transdefects` | `boolean` |  |  | switch | Also run the translation-defect layer (TD1-TD6, TV1-TV3) over the sym docs; off by default and the other outputs stay the same. |
| `--td-gate` | `string` |  |  | free text | Comma list of translation-defect classes that make the run fail (none by default; TD6 is report-only and refused). |
| `--aux` | `string` |  |  | free text | Directory with legal/cc_decisions.jsonl and temporal/drift.csv, for when the inputs have none. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality check-pins` { #quality-check-pins }

Check that every corpus is at its pinned commit

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.check-pins">Command flow</a>

**Examples**

```bash
lawlean-cli quality check-pins
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--lock` | `path` |  |  | free path | Path of the corpus lock file (corpus.lock.json by default). |
| `--data` | `path` |  |  | from `data_dirs` | Data directory that holds the corpora (the workspace data folder by default). |
| `--tree` | `boolean` | `false` |  | switch | also require `git status` to be clean |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality coverage` { #quality-coverage }

Source-to-IR coverage gate (omission checks and anchors)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#quality.coverage">Command flow</a>

Source-to-IR coverage gate (omission checks and anchors). Reads the outputs of earlier runs: `laws`, `parsed_docs`, `sym_answers` (the current run of the producing stage unless --input-run names another). Writes: `coverage_report`.

**Examples**

```bash
lawlean-cli quality coverage
lawlean-cli quality coverage --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--laws` | `string` |  |  | from `laws` | Comma-separated law uids to work on. |
| `--workers` (common) | `integer` |  |  | free number | Number of parallel workers. |
| `--mismatches` | `string` |  |  | free text | mismatches.tsv of the recovery run (default: next to the sym run). |
| `--compare` | `string` |  |  | free text | answers.jsonl of a lawlean-ml gate run: also writes m52_comparison.md. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality grounding` { #quality-grounding }

Check that every predicate of a sym answer is grounded in the source text

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.grounding">Command flow</a>

**Examples**

```bash
lawlean-cli quality grounding --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `path` |  | yes | from `runs` | Run (or run directory) to read the input from. |
| `--out` | `path` |  |  | free path | stage 01–02 outputs (default: two levels above --run if it has units.jsonl, else <workspace>/lawlean/out) |
| `--glossary` | `path` |  |  | free path | File with the glossary of accepted terms. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality ir-accounting` { #quality-ir-accounting }

Check that every deontic ending of a sym run's articles is consumed by exactly one norm or skip slot (review candidates, no model call)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.ir-accounting">Command flow</a>

**Examples**

```bash
lawlean-cli quality ir-accounting --sym <SYM>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--sym` | `string` |  | yes | from `sym_runs` | Sym run directory with answers.jsonl whose articles are accounted. |
| `--workers` | `integer` | `8` |  | free number | corpus parsing processes |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality ir-gate` { #quality-ir-gate }

Compare the norms of a sym run with the annotation labels and list the units to rerun, with a reason (draft reading table, no model call)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.ir-gate">Command flow</a>

**Examples**

```bash
lawlean-cli quality ir-gate --sym <SYM>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--sym` | `string` |  | yes | from `sym_runs` | Sym run directory with answers.jsonl whose norms are compared with the labels. |
| `--workers` | `integer` | `8` |  | free number | corpus parsing processes |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--store` | `string` |  |  | free text | annotation store: an annot_import run directory or records.jsonl (newest run by default) |
| `--table` | `path` |  |  | free path | reading table (default vocab/readings.tsv) |
| `--drafts` | `boolean` | `false` |  | switch | also use the draft rows of the reading table (decided rows need no flag) |
| `--actors` | `path` |  |  | free path | actor table for the bearer comparison |
| `--codes` | `string` | `K1,P1,U1,F1,B1,N1,N2` |  | free text | conflict codes that put a unit on the rerun list (default: all) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality linkcheck` { #quality-linkcheck }

Check relative links and heading anchors in Markdown files

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.linkcheck">Command flow</a>

**Examples**

```bash
lawlean-cli quality linkcheck
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `paths` (positional) (repeatable) | `string` |  |  | free path | Markdown files or directories to check. |
| `--all` | `boolean` | `false` |  | switch | include website/ |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality parse-vs-official` { #quality-parse-vs-official }

Our 조/항/호/목 segmentation against law.go.kr bodies (I1)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#quality.parse-vs-official">Command flow</a>

Our 조/항/호/목 segmentation against law.go.kr bodies (I1). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli quality parse-vs-official
lawlean-cli quality parse-vs-official --job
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

### `quality rule-checks` { #quality-rule-checks }

Rule checks without IR (citation wording, sanction to deleted article, R3 deeming)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#quality.rule-checks">Command flow</a>

Rule checks without IR (citation wording, sanction to deleted article, R3 deeming). Reads the outputs of earlier runs: `edges`, `laws`, `parsed_docs`, `units` (the current run of the producing stage unless --input-run names another). Writes: `rule_checks`.

**Examples**

```bash
lawlean-cli quality rule-checks
lawlean-cli quality rule-checks --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--sanctions` | `string` |  |  | from `runs` | Run of extract_rules whose sanction records are checked (or a sanctions.jsonl path); empty skips the sanction check. |
| `--judgements` | `string` |  |  | free text | JSON file with the hand judgement of the 30-row samples; its hash is kept in the run. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality spdx` { #quality-spdx }

Check or add the SPDX licence header of every tracked source file

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.spdx">Command flow</a>

**Examples**

```bash
lawlean-cli quality spdx
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--check` | `boolean` | `false` |  | switch | report files without the header; exit 1 if any |
| `--write` | `boolean` | `false` |  | switch | add the header to files that lack it |
| `--list-excluded` | `boolean` | `false` |  | switch | also print skipped files with the reason |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality transdefects-check` { #quality-transdefects-check }

Translation-defect layer over a sym run: findings TD1-TD6, report only (XK17)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.transdefects-check">Command flow</a>

**Examples**

```bash
lawlean-cli quality transdefects-check --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `string` |  | yes | from `runs` | Translation-defect check: the sym run to read. |
| `--gate` | `string` |  |  | from `runs` | Comma list of classes that fail the gate (none by default; never TD6). |
| `--labels` | `string` |  |  | free path | annotation store (annot_import run or records.jsonl): TD6 takes polarity from the reading of the labelled clause |
| `--drafts` | `boolean` | `false` |  | switch | with --labels: use readings of draft rows of the reading table |
| `--table` | `string` |  |  | free text | with --labels: reading table (default vocab/readings.tsv) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality transdefects-sample` { #quality-transdefects-sample }

Draw a seeded sample of translation-defect findings for review (XK17)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.transdefects-sample">Command flow</a>

**Examples**

```bash
lawlean-cli quality transdefects-sample
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--n` | `integer` | `50` |  | free number | Findings to draw for the sample. |
| `--seed` (common) | `integer` | `0` |  | free number | Seed of the random sample, so a run can be repeated. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality unit-hashes` { #quality-unit-hashes }

Unit text hashes against law.go.kr bodies (I2)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#quality.unit-hashes">Command flow</a>

Unit text hashes against law.go.kr bodies (I2). Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `tool_output`.

**Examples**

```bash
lawlean-cli quality unit-hashes
lawlean-cli quality unit-hashes --job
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

### `quality unit-headings` { #quality-unit-headings }

List the units whose text holds a heading of the next article or paragraph (XK19; plain-text output)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.unit-headings">Command flow</a>

**Examples**

```bash
lawlean-cli quality unit-headings --units <UNITS>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--units` | `path` |  | yes | from `runs` | Units file of the enumerate stage (read only). |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `quality verify-refs` { #quality-verify-refs }

Check the graph's article references (review candidates)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#quality.verify-refs">Command flow</a>

**Examples**

```bash
lawlean-cli quality verify-refs --graph <GRAPH>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--graph` | `path` |  | yes | from `runs` | stage 02 run directory |
| `--cache` | `path` |  |  | free path | Directory with the cached law.go.kr answers. |
| `--network` | `path` |  |  | from `runs` | use this lawgo-network run instead of rebuilding from the cache |
| `--out` (common) | `path` |  |  | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--workers` (common) | `integer` | `4` |  | free number | Number of parallel workers. |
| `--seed` (common) | `integer` | `0` |  | free number | Seed of the random sample, so a run can be repeated. |
| `--broken-csv` | `path` |  |  | free path | analysis/broken_refs.csv of the matching 03 run: adds precision per grade |
| `--snapshot` | `path` |  |  | free path | read only the cache files this list names (default: the graph's lawgo_snapshot.jsonl if it has one) |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |
