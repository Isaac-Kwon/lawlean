# `lawlean-cli collection`

Collect and enumerate inputs: corpora, law.go.kr Open API answers, court decisions.

| Commands | Summary |
|---|---|
| [`ccourt`](#collection-ccourt) | Constitutional Court decisions |
| [`enumerate`](#collection-enumerate) | Enumerate statutes and units |
| [`enumerate-ext`](#collection-enumerate-ext) | Enumerate administrative rules, ordinances or precedents |
| [`inforce-convert`](#collection-inforce-convert) | Convert the fetched in-force texts to the legalize-kr layout |
| [`inforce-fetch`](#collection-inforce-fetch) | Fetch the in-force texts from law.go.kr into the overlay |
| [`inforce-list`](#collection-inforce-list) | Versions in force on a date for the laws whose pinned text is not |
| [`lawgo-api`](#collection-lawgo-api) | law.go.kr Open API: collect, build the `network`, `reconcile`, `fetch` one answer, compare (all modes) |
| [`lawgo-build`](#collection-lawgo-build) | Inter-law network from the collected law.go.kr answers |
| [`lawgo-collect`](#collection-lawgo-collect) | Collect law.go.kr Open API answers into data/collection |
| [`lawgo-collect-all`](#collection-lawgo-collect-all) | Collect every law.go.kr Open API target except case law |
| [`lawgo-reconcile`](#collection-lawgo-reconcile) | Compare the law.go.kr network with the reference graph |

### `collection ccourt` { #collection-ccourt }

Constitutional Court decisions

Kind: stage (writes a run with a manifest); Resource class: `io`; Secrets read: `LAWGO_OC`

<a href="../command-flow/#collection.ccourt">Command flow</a>

Constitutional Court decisions. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `ccourt`.

Environment: `LAWGO_OC`

**Examples**

```bash
lawlean-cli collection ccourt
lawlean-cli collection ccourt --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--mode` | `string` | `import` |  | one of `import`, `fetch` | Whether to import a file or fetch from the server. |
| `--file` | `string` |  |  | free path | Local file to read instead of fetching. |
| `--max-pages` | `integer` |  |  | free number | Stop after this many result pages. |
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

### `collection enumerate` { #collection-enumerate }

Enumerate statutes and units

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#collection.enumerate">Command flow</a>

Enumerate statutes and units. Writes: `enumerate_report`, `laws`, `parsed_docs`, `units`.

**Examples**

```bash
lawlean-cli collection enumerate
lawlean-cli collection enumerate --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--only` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | kr/ directory names |
| `--workers` | `integer` |  |  | free number | Processes that parse the law directories (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value. |
| `--unit-dates` | `string` |  |  | free text | Path of a unit_dates.jsonl (official article dates): units then carry optional in_force and effective keys (optional; without it units.jsonl is unchanged). |
| `--date` | `string` |  |  | free text | Reference `date`, `YYYYMMDD`, `for` the unit dates (default: the corpus pin date). |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `collection enumerate-ext` { #collection-enumerate-ext }

Enumerate administrative rules, ordinances or precedents

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#collection.enumerate-ext">Command flow</a>

Enumerate administrative rules, ordinances or precedents. Writes: `parsed_docs`.

**Examples**

```bash
lawlean-cli collection enumerate-ext --corpus <CORPUS>
lawlean-cli collection enumerate-ext --corpus <CORPUS> --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--corpus` | `string` |  | yes | one of `admrule`, `ordinance`, `precedent` | Which corpus to enumerate: `admrule`, `ordinance` or `precedent`. |
| `--limit` | `integer` |  |  | free number | Stop after this many items (0 or empty: no limit). |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `collection inforce-convert` { #collection-inforce-convert }

Convert the fetched in-force texts to the legalize-kr layout

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#collection.inforce-convert">Command flow</a>

Convert the fetched in-force texts to the legalize-kr layout. Writes: `inforce_convert`.

**Examples**

```bash
lawlean-cli collection inforce-convert
lawlean-cli collection inforce-convert --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--list-run` | `string` |  |  | from `runs` | In-force list to convert: an inforce-list run (default: the latest). |
| `--only` | `string` |  |  | from `laws` | Convert only these laws (comma-separated law ids) and keep the other items of the manifest. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `collection inforce-fetch` { #collection-inforce-fetch }

Fetch the in-force texts from law.go.kr into the overlay

Kind: stage (writes a run with a manifest); Resource class: `io`; Secrets read: `LAWGO_OC`

<a href="../command-flow/#collection.inforce-fetch">Command flow</a>

Fetch the in-force texts from law.go.kr into the overlay. Writes: `inforce_fetch`.

Environment: `LAWGO_OC`

**Examples**

```bash
lawlean-cli collection inforce-fetch
lawlean-cli collection inforce-fetch --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--list-run` | `string` |  |  | from `runs` | In-force list to fetch for: an inforce-list run (default: the latest). |
| `--gap` | `number` |  |  | free number | Seconds to wait between two requests. |
| `--dry-run` | `boolean` |  |  | switch | Count and write down the requests, then stop; no network, no key needed. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `collection inforce-list` { #collection-inforce-list }

Versions in force on a date for the laws whose pinned text is not

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#collection.inforce-list">Command flow</a>

Versions in force on a date for the laws whose pinned text is not. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `inforce_list`.

**Examples**

```bash
lawlean-cli collection inforce-list
lawlean-cli collection inforce-list --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--unit-dates` | `string` |  |  | free text | Path of a unit_dates.jsonl (official article dates): also list the same-version laws that have staged articles (optional). |
| `--date` | `string` |  |  | free text | Reference date, YYYYMMDD: the version in force on this date is listed (default: the corpus pin date). |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `collection lawgo-api` { #collection-lawgo-api }

law.go.kr Open API: collect, build the `network`, `reconcile`, `fetch` one answer, compare (all modes)

Kind: tool (a script behind one command); Resource class: `io`; Secrets read: `LAWGO_OC`

<a href="../command-flow/#collection.lawgo-api">Command flow</a>

The whole command line of the law.go.kr collector. The stages lawgo_collect, lawgo_build and lawgo_reconcile cover the usual runs with a run manifest each; use this when you need fetch or compare, or an option the stages do not offer.

Environment: `LAWGO_OC`

**Examples**

```bash
lawlean-cli collection lawgo-api <COMMAND>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `command` (positional) | `string` |  | yes | one of `collect`, `build`, `reconcile`, `fetch`, `compare` | Which action to run: `collect`, `build`, `reconcile`, `fetch` or `compare`. |
| `--units` | `path` |  |  | from `runs` | 01_enumerate output (laws.jsonl); reconcile defaults to --graph |
| `--graph` | `path` |  |  | from `runs` | 02_build_graph output (`compare`, `reconcile`) |
| `--network` | `path` |  |  | from `runs` | build output (reconcile; default: the newest one) |
| `--law` (repeatable) | `string` |  |  | from `laws`; accepts `@file` | law uid, e.g. L011357 (repeatable; `fetch`, `compare`, `collect`) |
| `--targets` | `string` |  |  | from `lawgo_targets` | comma list from `lawList`, `lsDelegated`, `licbyl`, `lsRlt`, `lsStmd`, `thdCmpCite`, `thdCmpDeleg`, `lnkLsOrdJo` |
| `--gap` | `number` | `1.0` |  | free number | seconds between a worker's requests (collect) |
| `--workers` | `integer` | `4` |  | free number | requests in flight, at most 16 (collect) |
| `--retries` | `integer` | `2` |  | free number | retries of a transient failure (collect) |
| `--summary` | `path` |  |  | free path | also write the result of collect to this file |
| `--to` | `path` |  |  | free path | write build or reconcile here instead of a new run directory |
| `--view` | `path` |  |  | free path | write view.json here (reconcile; default: inside the run) |
| `--daily-limit` | `integer` | `0` |  | free number | requests per day, 0 = none (collect) |
| `--limit` | `integer` | `0` |  | free number | stop after N requests in this run (collect) |
| `--latency` | `number` | `0.5` |  | free number | assumed seconds per answer (collect --dry-run) |
| `--sample` | `integer` | `5` |  | free number | rows per type, level and side (reconcile) |
| `--cache` | `path` |  |  | free path | Directory with the cached law.go.kr answers. |
| `--runs` | `path` |  |  | from `out_dirs` | Directory that holds the runs (out/runs by default). |
| `--dry-run` | `boolean` | `false` |  | switch | Show what would be done and stop; nothing is requested or written. |
| `--refresh` | `boolean` | `false` |  | switch | Fetch again even when the answer is cached. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `collection lawgo-build` { #collection-lawgo-build }

Inter-law network from the collected law.go.kr answers

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#collection.lawgo-build">Command flow</a>

Inter-law network from the collected law.go.kr answers. Writes: `lawgo_network`.

**Examples**

```bash
lawlean-cli collection lawgo-build
lawlean-cli collection lawgo-build --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `collection lawgo-collect` { #collection-lawgo-collect }

Collect law.go.kr Open API answers into data/collection

Kind: stage (writes a run with a manifest); Resource class: `io`; Secrets read: `LAWGO_OC`

<a href="../command-flow/#collection.lawgo-collect">Command flow</a>

Collect law.go.kr Open API answers into data/collection. Reads the outputs of earlier runs: `laws` (the current run of the producing stage unless --input-run names another). Writes: `lawgo_collect`.

Environment: `LAWGO_OC`

**Examples**

```bash
lawlean-cli collection lawgo-collect
lawlean-cli collection lawgo-collect --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--targets` | `string` |  |  | from `lawgo_targets` | comma list; default: all but lnkLsOrdJo |
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--workers` (common) | `integer` |  |  | free number | Number of parallel workers. |
| `--gap` | `number` |  |  | free number | Seconds to wait between requests to the same server. |
| `--retries` | `integer` |  |  | free number | How many times a failed request is tried again. |
| `--daily-limit` | `integer` |  |  | free number | Stop after this many requests in one day (the Open API has a daily quota). |
| `--limit` | `integer` |  |  | free number | Stop after this many requests. |
| `--refresh` | `boolean` |  |  | switch | Fetch again even when the answer is cached. |
| `--latency` | `number` |  |  | free number | Assumed seconds per answer; dry_run uses it to estimate the time. |
| `--dry-run` | `boolean` |  |  | switch | Show what would be done and stop; nothing is requested or written. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `collection lawgo-collect-all` { #collection-lawgo-collect-all }

Collect every law.go.kr Open API target except case law

Kind: stage (writes a run with a manifest); Resource class: `io`; Secrets read: `LAWGO_OC`

<a href="../command-flow/#collection.lawgo-collect-all">Command flow</a>

Collect every law.go.kr Open API target except case law. Writes: `lawgo_collect_all`.

Environment: `LAWGO_OC`

**Examples**

```bash
lawlean-cli collection lawgo-collect-all
lawlean-cli collection lawgo-collect-all --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--targets` | `string` |  |  | from `lawgo_targets` | comma list; default: all (--list shows them) |
| `--workers` (common) | `integer` |  |  | free number | Number of parallel workers. |
| `--gap` | `number` |  |  | free number | Seconds to wait between requests to the same server. |
| `--retries` | `integer` |  |  | free number | How many times a failed request is tried again. |
| `--limit` | `integer` |  |  | free number | Stop after this many requests per target. |
| `--probe` | `boolean` |  |  | switch | Send one request per target to check the key and each service, then stop; answers go to _probe/, not into the data. |
| `--dry-run` | `boolean` |  |  | switch | Count the requests left per target and the expected time, then stop; no network, no key needed. |
| `--list` | `boolean` |  |  | switch | Show the targets in priority order, then stop; no network, no key needed. |
| `--retry-failed` (repeatable) | `string` |  |  | free text; accepts `@file` | Ask again for items that failed for a permanent cause: name the causes (`refused`, `not-a-file`, `empty`, `not-json`, `no_match`), or `all` for every cause. Network failures are always retried. |
| `--retry-older-than` | `integer` |  |  | free number | Also ask again for permanent failures last tried more than this many days ago. |
| `--plain` | `boolean` |  |  | switch | Write status lines instead of the dashboard. |
| `--glyphs` | `string` |  |  | one of `auto`, `unicode`, `basic`, `ascii` | Characters of the dashboard: `auto` (ASCII in a classic console with a CJK code page), `unicode`, `basic` or `ascii`. |
| `--no-color` | `boolean` |  |  | switch | Draw the dashboard without colours (the NO_COLOR variable does the same). |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `collection lawgo-reconcile` { #collection-lawgo-reconcile }

Compare the law.go.kr network with the reference graph

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#collection.lawgo-reconcile">Command flow</a>

Compare the law.go.kr network with the reference graph. Reads the outputs of earlier runs: `edges`, `law_graph`, `lawgo_network`, `laws`, `term_uses`, `terms` (the current run of the producing stage unless --input-run names another). Writes: `lawgo_reconcile`.

**Examples**

```bash
lawlean-cli collection lawgo-reconcile
lawlean-cli collection lawgo-reconcile --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--sample` | `integer` |  |  | free number | Number of disagreeing links kept as examples in the report. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |
