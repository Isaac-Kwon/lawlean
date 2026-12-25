# `lawlean-cli export`

Publish data: export trees, release bundles, the query catalog.

| Commands | Summary |
|---|---|
| [`analyses`](#export-analyses) | Export the law map, the parsing-only analyses and the reader analyses to the data tree (analyses/) |
| [`data`](#export-data) | Export runs to a lawlean-data tree |
| [`index`](#export-index) | Build the query catalog (statistics, text search) from the adopted runs |
| [`interp-index`](#export-interp-index) | Stage index per law and producer track (`run`, `model`, `date`, `file` hashes and sizes, diff against the previous stage), references to out-of-scope runs, unplaced runs |
| [`interp-measure`](#export-interp-measure) | Size the per-law interpretation outputs per producer track (`harness`, `batch`, `haiku`, `free`) and stage, raw and deduplicated by sha256; list the largest files and the files to split by law |
| [`interp-scan`](#export-interp-scan) | Post-scan an existing interpretation export tree for absolute local paths, host names, e-mail and IP addresses; exit 3 with the findings (`file`, `line`, `kind`) when there are any |
| [`interp-write`](#export-interp-write) | Write the interpretation export (content-addressed blobs per producer track and for studies, files over 50 MB split by law and verified, stage indexes) into a target directory or a new run; --dry-run plans only |
| [`precedent`](#export-precedent) | Write the viewer's precedent data |
| [`release`](#export-release) | Build the analysis dataset release (Parquet and CSV tables) |
| [`split`](#export-split) | Split one export tree into a data tree and a Lean tree |

### `export analyses` { #export-analyses }

Export the law map, the parsing-only analyses and the reader analyses to the data tree (analyses/)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#export.analyses">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli export analyses --to <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--to` | `path` |  | yes | free path | lawlean-data checkout |
| `--run` (repeatable) | `string` |  |  | from `runs`; accepts `@file` | use this run of a stage |
| `--out-root` | `path` |  |  | free path | where runs are looked up |
| `--workers` | `integer` | `0` |  | free number | processes for the reader files (default: all cores) |
| `--allow-dirty` | `boolean` | `false` |  | switch | export from uncommitted code (the manifest says so) |
| `--no-tui --plain` (common) | `boolean` | `false` |  | switch | status lines instead of the screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `export data` { #export-data }

Export runs to a lawlean-data tree

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#export.data">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli export data --run <RUN> --to <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` (repeatable) | `string` |  | yes | from `runs`; accepts `@file` | input run (repeatable; later ones win) |
| `--to` | `path` |  | yes | free path | export tree (lawlean-data checkout) |
| `--lean-to` | `path` |  |  | from `workspace_repos` | write the Lean files to their own tree (lawlean-lean checkout) |
| `--law` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | law uid (repeatable, or comma separated) |
| `--out-root` | `path` |  |  | free path | where run_ids are looked up |
| `--sym-units` | `path` |  |  | free path | units.jsonl the sym run was made from; articles whose text hash differs are left out |
| `--reading-ko` | `boolean` | `false` |  | switch | Add the optional string reading_ko, a Korean reading of the Lean, to every norm record. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `export index` { #export-index }

Build the query catalog (statistics, text search) from the adopted runs

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#export.index">Command flow</a>

Build the query catalog (statistics, text search) from the adopted runs. Writes: `catalog_report`.

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli export index
lawlean-cli export index --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--no-closure` | `boolean` |  |  | switch | Skip building the closure index (faster, but closure queries are unavailable). |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `export interp-index` { #export-interp-index }

Stage index per law and producer track (`run`, `model`, `date`, `file` hashes and sizes, diff against the previous stage), references to out-of-scope runs, unplaced runs

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#export.interp-index">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_PRIVACY_DENYLIST`, `LAWLEAN_PRIVACY_DENYLIST_FILE`

**Examples**

```bash
lawlean-cli export interp-index
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `runs_root` (positional) | `path` |  |  | free path | Directory of run directories to scan (default: out/runs of the workspace). |
| `--map` | `path` |  |  | free path | Stage map file that places runs into producer tracks (default: the one in the package). |
| `--producer-override` | `path` |  |  | free path | JSON file with stage, run and model-rule placements applied over the stage map (fixes a mismatch without code changes). |
| `--complete-only` | `boolean` | `false` |  | switch | Skip runs whose manifest status is not complete (`running`, `failed`, `interrupted`). |
| `--sym-run-root` (repeatable) | `path` |  |  | free path; accepts `@file` | A directory of older sym_run tag trees (no manifests), exported as a second source with a synthesised record per tag; repeatable. |
| `--redact-hosts` | `string` |  |  | free text | Comma-separated host or account names replaced by the host placeholder before hashing (more names come from the privacy denylist sources). |
| `--redact-hosts-file` (repeatable) | `path` |  |  | free path; accepts `@file` | File with one host or account name per line (# comments); repeatable. |
| `--redact-root` (repeatable) | `path` |  |  | free path; accepts `@file` | Extra workspace root whose absolute paths become workspace-relative placeholders; repeatable. |
| `--corpus-repo` | `path` |  |  | free path | legalize-kr checkout that gives the law uid of each code slug: `aliases` of index.json and the one key of each law (default: data/legalize-kr of the workspace). Without it the keys are mixed (uid and slug): every command warns and `write` fails |
| `--no-aliases` | `boolean` | `false` |  | switch | accept running without a corpus checkout (no aliases; a law may then be filed under its uid and under its slug); `write` refuses without a corpus unless this is given |
| `--no-tui --plain` | `boolean` | `false` |  | switch | plain status lines instead of the live table |
| `--workers` | `integer` | `0` |  | free number | Processes for `scanning`, `redaction`, `hashing`, `splitting`, `blob` writes, index building and the post-scan (0 = the smaller of 8 and the CPU count, 1 = one process). The files written are identical for any value. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `export interp-measure` { #export-interp-measure }

Size the per-law interpretation outputs per producer track (`harness`, `batch`, `haiku`, `free`) and stage, raw and deduplicated by sha256; list the largest files and the files to split by law

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#export.interp-measure">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_PRIVACY_DENYLIST`, `LAWLEAN_PRIVACY_DENYLIST_FILE`

**Examples**

```bash
lawlean-cli export interp-measure
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `runs_root` (positional) | `path` |  |  | free path | Directory of run directories to scan (default: out/runs of the workspace). |
| `--map` | `path` |  |  | free path | Stage map file that places runs into producer tracks (default: the one in the package). |
| `--producer-override` | `path` |  |  | free path | JSON file with stage, run and model-rule placements applied over the stage map (fixes a mismatch without code changes). |
| `--complete-only` | `boolean` | `false` |  | switch | Skip runs whose manifest status is not complete (`running`, `failed`, `interrupted`). |
| `--sym-run-root` (repeatable) | `path` |  |  | free path; accepts `@file` | A directory of older sym_run tag trees (no manifests), exported as a second source with a synthesised record per tag; repeatable. |
| `--redact-hosts` | `string` |  |  | free text | Comma-separated host or account names replaced by the host placeholder before hashing (more names come from the privacy denylist sources). |
| `--redact-hosts-file` (repeatable) | `path` |  |  | free path; accepts `@file` | File with one host or account name per line (# comments); repeatable. |
| `--redact-root` (repeatable) | `path` |  |  | free path; accepts `@file` | Extra workspace root whose absolute paths become workspace-relative placeholders; repeatable. |
| `--corpus-repo` | `path` |  |  | free path | legalize-kr checkout that gives the law uid of each code slug: `aliases` of index.json and the one key of each law (default: data/legalize-kr of the workspace). Without it the keys are mixed (uid and slug): every command warns and `write` fails |
| `--no-aliases` | `boolean` | `false` |  | switch | accept running without a corpus checkout (no aliases; a law may then be filed under its uid and under its slug); `write` refuses without a corpus unless this is given |
| `--no-tui --plain` | `boolean` | `false` |  | switch | plain status lines instead of the live table |
| `--workers` | `integer` | `0` |  | free number | Processes for `scanning`, `redaction`, `hashing`, `splitting`, `blob` writes, index building and the post-scan (0 = the smaller of 8 and the CPU count, 1 = one process). The files written are identical for any value. |
| `--json` | `boolean` | `false` |  | switch | Print the report as JSON instead of text. |
| `--top` | `integer` | `15` |  | free number | How many of the largest files to list. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `export interp-scan` { #export-interp-scan }

Post-scan an existing interpretation export tree for absolute local paths, host names, e-mail and IP addresses; exit 3 with the findings (`file`, `line`, `kind`) when there are any

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#export.interp-scan">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_PRIVACY_DENYLIST`, `LAWLEAN_PRIVACY_DENYLIST_FILE`

**Examples**

```bash
lawlean-cli export interp-scan <TREE>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `tree` (positional) | `path` |  | yes | free path | Export directory to scan. |
| `--redact-hosts` | `string` |  |  | free text | Comma-separated host or account names replaced by the host placeholder before hashing (more names come from the privacy denylist sources). |
| `--redact-hosts-file` (repeatable) | `path` |  |  | free path; accepts `@file` | File with one host or account name per line (# comments); repeatable. |
| `--json` | `boolean` | `false` |  | switch | Print the report as JSON instead of text. |
| `--workers` | `integer` | `0` |  | free number | Processes for `scanning`, `redaction`, `hashing`, `splitting`, `blob` writes, index building and the post-scan (0 = the smaller of 8 and the CPU count, 1 = one process). The files written are identical for any value. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `export interp-write` { #export-interp-write }

Write the interpretation export (content-addressed blobs per producer track and for studies, files over 50 MB split by law and verified, stage indexes) into a target directory or a new run; --dry-run plans only

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#export.interp-write">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_PRIVACY_DENYLIST`, `LAWLEAN_PRIVACY_DENYLIST_FILE`

**Examples**

```bash
lawlean-cli export interp-write
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `runs_root` (positional) | `path` |  |  | free path | Directory of run directories to scan (default: out/runs of the workspace). |
| `--map` | `path` |  |  | free path | Stage map file that places runs into producer tracks (default: the one in the package). |
| `--producer-override` | `path` |  |  | free path | JSON file with stage, run and model-rule placements applied over the stage map (fixes a mismatch without code changes). |
| `--complete-only` | `boolean` | `false` |  | switch | Skip runs whose manifest status is not complete (`running`, `failed`, `interrupted`). |
| `--dest` | `path` |  |  | free path | Directory to write the export into (default: a new data_export run directory; never lawlean-data unless allowed). |
| `--dry-run` | `boolean` | `false` |  | switch | Plan the export and print the counts; write nothing. |
| `--split-bytes` | `integer` |  |  | free number | Split files above this many bytes by law (default: 50 MB from the stage map). |
| `--allow-data-repo` | `boolean` | `false` |  | switch | Allow a destination whose path names lawlean-data. |
| `--sym-run-root` (repeatable) | `path` |  |  | free path; accepts `@file` | A directory of older sym_run tag trees (no manifests), exported as a second source with a synthesised record per tag; repeatable. |
| `--redact-hosts` | `string` |  |  | free text | Comma-separated host or account names replaced by the host placeholder before hashing (more names come from the privacy denylist sources). |
| `--redact-hosts-file` (repeatable) | `path` |  |  | free path; accepts `@file` | File with one host or account name per line (# comments); repeatable. |
| `--redact-root` (repeatable) | `path` |  |  | free path; accepts `@file` | Extra workspace root whose absolute paths become workspace-relative placeholders; repeatable. |
| `--corpus-repo` | `path` |  |  | free path | legalize-kr checkout that gives the law uid of each code slug: `aliases` of index.json and the one key of each law (default: data/legalize-kr of the workspace). Without it the keys are mixed (uid and slug): every command warns and `write` fails |
| `--no-aliases` | `boolean` | `false` |  | switch | accept running without a corpus checkout (no aliases; a law may then be filed under its uid and under its slug); `write` refuses without a corpus unless this is given |
| `--no-tui --plain` | `boolean` | `false` |  | switch | plain status lines instead of the live table |
| `--workers` | `integer` | `0` |  | free number | Processes for `scanning`, `redaction`, `hashing`, `splitting`, `blob` writes, index building and the post-scan (0 = the smaller of 8 and the CPU count, 1 = one process). The files written are identical for any value. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `export precedent` { #export-precedent }

Write the viewer's precedent data

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#export.precedent">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli export precedent <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `to` (positional) | `path` |  | yes | free path | JSON file to write (the viewer's src/precedents/data.json) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `export release` { #export-release }

Build the analysis dataset release (Parquet and CSV tables)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#export.release">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli export release --db <DB> --to <TO> --data-repo <DATA_REPO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--db` | `path` |  | yes | free path | catalog (out/index/lawlean.duckdb) |
| `--to` | `path` |  | yes | free path | new bundle directory |
| `--data-repo` | `path` |  | yes | from `workspace_repos` | lawlean-data checkout (LICENSE, CITATION.cff) |
| `--name` | `string` |  |  | free text | release name (default: the directory name) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `export split` { #export-split }

Split one export tree into a data tree and a Lean tree

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#export.split">Command flow</a>

Environment: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**Examples**

```bash
lawlean-cli export split <TREE> --to <TO> --lean-to <LEAN_TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `tree` (positional) | `path` |  | yes | free path | single export tree |
| `--to` | `path` |  | yes | free path | data tree to write |
| `--lean-to` | `path` |  | yes | from `workspace_repos` | Lean tree to write |
| `--plain` | `boolean` | `false` |  | switch | status lines instead of the progress screen |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |
