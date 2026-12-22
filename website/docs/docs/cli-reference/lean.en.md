# `lawlean-cli lean`

Lean generation, compilation and validation.

| Commands | Summary |
|---|---|
| [`backtranslate`](#lean-backtranslate) | Lean back to plain Korean by templates |
| [`check`](#lean-check) | Collect Lean drafts and compile them |
| [`civil-minor-table`](#lean-civil-minor-table) | Decision table of the Lean model of minors' acts and rescission (민법) |
| [`emit`](#lean-emit) | Two Lean versions of one symbol group from a sym document |
| [`gold-to-lean`](#lean-gold-to-lean) | Deterministic IR to Lean mapping (no model) |
| [`mutants`](#lean-mutants) | Mutate a sym document and check that Lean rejects the mutants |
| [`pipa-build`](#lean-pipa-build) | Build the PIPA formalisation from its hand-written IR |
| [`sym-lean-batch`](#lean-sym-lean-batch) | Accepted sym answers to Lean per law group, compiled |
| [`to-korean`](#lean-to-korean) | Korean reading of Lean files, per norm or per declaration |
| [`validate`](#lean-validate) | Run the Lean validation suite |

### `lean backtranslate` { #lean-backtranslate }

Lean back to plain Korean by templates

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#lean.backtranslate">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_UNITS`

**Examples**

```bash
lawlean-cli lean backtranslate --lean <LEAN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--lean` (repeatable) | `string` |  | yes | free text; accepts `@file` | Lean file or directory to read. |
| `--conversion` | `string` |  |  | free path | conversion.json of a pure.lean input |
| `--out` | `string` |  |  | free path | run directory (default: out/runs/<run_id>) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `lean check` { #lean-check }

Collect Lean drafts and compile them

Kind: tool (a script behind one command); Resource class: `lean`

<a href="../command-flow/#lean.check">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli lean check --out <OUT> --lean-root <LEAN_ROOT> --law <LAW>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--out` (common) | `path` |  | yes | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--lean-root` | `path` |  | yes | from `lean_dirs` | Root directory of the Lean project. |
| `--law` (repeatable) (common) | `string` |  | yes | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `lean civil-minor-table` { #lean-civil-minor-table }

Decision table of the Lean model of minors' acts and rescission (민법)

Kind: tool (a script behind one command); Resource class: `lean`

<a href="../command-flow/#lean.civil-minor-table">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli lean civil-minor-table
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--out` | `path` |  |  | free path | directory of run directories |
| `--corpus` | `path` |  |  | free path | pinned legalize-kr checkout (read only) |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `lean emit` { #lean-emit }

Two Lean versions of one symbol group from a sym document

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#lean.emit">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli lean emit --sym <SYM>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--sym` (repeatable) | `string` |  | yes | from `sym_runs`; accepts `@file` | sym document(s), one per symbol group |
| `--out` | `string` |  |  | free path | run directory (default: out/runs/<run_id>) |
| `--autofix` | `boolean` | `false` |  | switch | Repair small Lean errors automatically and report each repair. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `lean gold-to-lean` { #lean-gold-to-lean }

Deterministic IR to Lean mapping (no model)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#lean.gold-to-lean">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli lean gold-to-lean
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--gold` | `string` | `gold/ir.jsonl` |  | free path | Gold answers file to compare with. |
| `--keys` | `string` |  |  | free text | Keys of the items to convert. |
| `--out` | `string` |  |  | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--ns` | `string` | `Lawlean.GoldMap` |  | free text | Lean namespace for the generated declarations. |
| `--stats` | `boolean` | `false` |  | switch | Print statistics and write nothing. |
| `--raw` | `string` |  |  | free path | bench/04 output jsonl ({key, result}) instead of the gold |
| `--sym` | `string` |  |  | from `sym_runs` | symbolic IR file (sym/SPEC.md) instead of gold IR: shared, typed predicates |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `lean mutants` { #lean-mutants }

Mutate a sym document and check that Lean rejects the mutants

Kind: tool (a script behind one command); Resource class: `lean`

<a href="../command-flow/#lean.mutants">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli lean mutants --sym <SYM>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--sym` (repeatable) | `string` |  | yes | from `sym_runs`; accepts `@file` | Run or directory with the sym (symbolic IR) answers. |
| `--limit` | `integer` | `30` |  | free number | mutants per law |
| `--jobs -j` | `integer` | `4` |  | free number | Number of parallel processes. |
| `--out` | `string` |  |  | free path | run directory (default: out/runs/<run_id>) |
| `--autofix` | `boolean` | `false` |  | switch | batch documents: emit with the mechanical repairs |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `lean pipa-build` { #lean-pipa-build }

Build the PIPA formalisation from its hand-written IR

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#lean.pipa-build">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli lean pipa-build
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--check` | `boolean` | `false` |  | switch | do not write; fail if outputs are stale or coverage is incomplete |
| `--stats` | `boolean` | `false` |  | switch | Print statistics and write nothing. |
| `--src` | `path` |  |  | free path | directory of .pipa files (default pipa/src) |
| `--dry` | `boolean` | `false` |  | switch | validate only: write nothing, report errors and coverage |
| `--range` | `string` |  |  | free text | report unaccounted units of these articles only, e.g. A7-A14_2 |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `lean sym-lean-batch` { #lean-sym-lean-batch }

Accepted sym answers to Lean per law group, compiled

Kind: tool (a script behind one command); Resource class: `lean`

<a href="../command-flow/#lean.sym-lean-batch">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli lean sym-lean-batch <CMD> --run <RUN>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `cmd` (positional) | `string` |  | yes | one of `gen`, `compile`, `report`, `doc` | Which action to run; the choices list every action of this command. |
| `--law` (common) | `string` |  |  | from `laws` | Law to work on, by uid or title; repeat for several. |
| `--run` | `path` |  | yes | from `runs` | Run (or run directory) to read the input from. |
| `--sym` | `path` |  |  | from `sym_runs` | Run or directory with the sym (symbolic IR) answers. |
| `--out` (common) | `path` |  |  | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--lean-dir` | `path` |  |  | from `lean_dirs` | Directory with the built Lean files. |
| `--jobs -j` | `integer` | `10` |  | free number | Number of parallel processes. |
| `--timeout` | `integer` | `1800` |  | free number | Seconds before a single step is given up. |
| `--sample` | `integer` | `0` |  | free number | Use a random sample of this size instead of everything. |
| `--seed` (common) | `integer` | `1` |  | free number | Seed of the random sample, so a run can be repeated. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `lean to-korean` { #lean-to-korean }

Korean reading of Lean files, per norm or per declaration

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#lean.to-korean">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_UNITS`

**Examples**

```bash
lawlean-cli lean to-korean
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--lean` (repeatable) | `string` |  |  | free text; accepts `@file` | Lean files to read (a norm or a declaration each gets a Korean reading); or use --law. |
| `--law` | `string` |  |  | from `laws` | Law uid whose Lean files under lean/Lawlean are read, for example L011357. |
| `--conversion` | `string` |  |  | free path | conversion.json of a pure.lean input; turns the ASCII identifiers back into the statute's terms. |
| `--lexicon` | `string` |  |  | free path | JSON object {predicate name: Korean word}; the readings use these words instead of the Lean names. |
| `--mode` | `string` | `declarations` |  | one of `norms`, `declarations` | `declarations` (default): every declaration with its source text, Lean name and reading; `norms`: norms with recall figures (needs LAWLEAN_UNITS). |
| `--format` | `string` | `md` |  | one of `md`, `jsonl`, `tsv` | Output format: `md` (default), `jsonl` or `tsv`. |
| `--out` | `string` |  |  | free path | Run directory for the reading and manifest.json (default: out/runs/<run_id>). |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `lean validate` { #lean-validate }

Run the Lean validation suite

Kind: tool (a script behind one command); Resource class: `lean`

<a href="../command-flow/#lean.validate">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli lean validate
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--timeout` | `integer` | `600` |  | free number | seconds per Lean call |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |
