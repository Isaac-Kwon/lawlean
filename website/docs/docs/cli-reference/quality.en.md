# `lawlean-cli quality`

Checks of answers and references.

| Commands | Summary |
|---|---|
| [`check`](#quality-check) | Defect checks in Python and Lean |
| [`check-pins`](#quality-check-pins) | Check that every corpus is at its pinned commit |
| [`coverage`](#quality-coverage) | Source-to-IR coverage gate (omission checks and anchors) |
| [`grounding`](#quality-grounding) | Check that every predicate of a sym answer is grounded in the source text |
| [`linkcheck`](#quality-linkcheck) | Check relative links and heading anchors in Markdown files |
| [`rule-checks`](#quality-rule-checks) | Rule checks without IR (citation wording, sanction to deleted article, R3 deeming) |
| [`spdx`](#quality-spdx) | Check or add the SPDX licence header of every tracked source file |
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
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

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
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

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
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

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
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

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
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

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
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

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
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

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
| `--verbose -v` (common) | `string` | `0` |  | free text | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |
