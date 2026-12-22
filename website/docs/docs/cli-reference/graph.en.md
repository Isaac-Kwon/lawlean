# `lawlean-cli graph`

Reference graph of laws, articles and terms; graph comparison and views.

| Commands | Summary |
|---|---|
| [`alias-table`](#graph-alias-table) | Corpus-wide table of short law names |
| [`build`](#graph-build) | Name and reference graph |
| [`closure`](#graph-closure) | Concept closure of a `term`, `article`, `actor` or act |
| [`compare-graphs`](#graph-compare-graphs) | Compare two graph runs and list what changed |
| [`ext-graph`](#graph-ext-graph) | References of administrative rules and ordinances |
| [`lawmap`](#graph-lawmap) | Law map data (`domains`, `folding`, `aggregated` cross-law edges, finding counts) |
| [`lawmap-domain-table`](#graph-lawmap-domain-table) | Make or check the ministry-to-domain table of the law map |
| [`precedent-graph`](#graph-precedent-graph) | Precedent to statute graph (needs full history) |
| [`visualize-dashboard`](#graph-visualize-dashboard) | HTML dashboard of the graph statistics |
| [`visualize-ego`](#graph-visualize-ego) | HTML view of the neighbourhood of one unit |
| [`visualize-laws`](#graph-visualize-laws) | HTML view of the law-to-law graph |

### `graph alias-table` { #graph-alias-table }

Corpus-wide table of short law names

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#graph.alias-table">Command flow</a>

Corpus-wide table of short law names. Reads the outputs of earlier runs: `laws`, `units` (the current run of the producing stage unless --input-run names another). Writes: `aliases`.

**Examples**

```bash
lawlean-cli graph alias-table
lawlean-cli graph alias-table --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--min-count` | `integer` |  |  | free number | Smallest number of laws that must use a short name. |
| `--min-share` | `number` |  |  | free number | Smallest share of the corpus that must use a short name. |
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

### `graph build` { #graph-build }

Name and reference graph

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#graph.build">Command flow</a>

Name and reference graph. Reads the outputs of earlier runs: `laws`, `parsed_docs`, `units` (the current run of the producing stage unless --input-run names another). Writes: `article_order`, `edges`, `graph_report`, `law_graph`, `term_uses`, `terms`.

**Examples**

```bash
lawlean-cli graph build
lawlean-cli graph build --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--max-term-uses` | `integer` |  |  | free number | Largest number of uses kept per term. |
| `--workers` | `integer` |  |  | free number | Processes for the per-law relation loop and the law.go.kr reads (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value. |
| `--treaties` | `string` |  |  | free text | Treaty records for resolving quoted treaty names in references: a records file (.json, .jsonl) or a law.go.kr cache directory with trty/ and trtyList/. Off by default; off leaves the output unchanged (LG8d). |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--overlay` | `string` |  |  | free text | In-force texts to build on: an inforce_convert run, or a directory laid out like the pinned corpus (kr/<dir>/<kind>.md). A law in it replaces the pinned law with the same id. The run is a variant and is not made current by itself. |
| `--note` | `string` |  |  | free text | Free text recorded in the run manifest. |
| `--lawgo-cache` | `string` |  |  | free text | Directory with cached law.go.kr answers: also writes edges_lawgo_admrule.jsonl. |
| `--admrule` | `string` |  |  | free path | Directory of the administrative-rule corpus (admrule-kr checkout at the pinned commit). |
| `--ordinance` | `string` |  |  | free path | Directory of the ordinance corpus (ordinance-kr checkout at the pinned commit). |
| `--snapshot` | `string` |  |  | free path | Read the cached files this snapshot lists instead of taking a new snapshot of the cache. |
| `--settle` | `number` |  |  | free number | Skip cache files written less than this many seconds ago (a collector may still be running). |
| `--rule-records` | `string` |  |  | free text | Run of extract_rules whose delegation and application-by-analogy records are joined to the edges. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `graph closure` { #graph-closure }

Concept closure of a `term`, `article`, `actor` or act

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#graph.closure">Command flow</a>

Concept closure of a `term`, `article`, `actor` or act. Reads the outputs of earlier runs: `edges`, `law_graph`, `laws`, `term_uses`, `terms`, `units` (the current run of the producing stage unless --input-run names another). Writes: `closure`.

**Examples**

```bash
lawlean-cli graph closure --query <QUERY>
lawlean-cli graph closure --query <QUERY> --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--query` (repeatable) | `string` |  | yes | free text; accepts `@file` | `Term`, `article`, `actor` or act to start from; repeat for several. |
| `--group` | `string` |  |  | free text | Restrict the closure to one group of units. |
| `--depth` | `integer` |  |  | free number | How many steps of relations to follow from the query. |
| `--rels` | `string` |  |  | free text | Comma-separated relation names to follow. |
| `--limit` | `integer` |  |  | free number | Largest number of nodes returned. |
| `--format` | `string` | `md` |  | one of `md`, `json`, `dot`, `lean` | Output format: `md`, `json`, `dot` (graph) or `lean`. |
| `--forward` | `boolean` |  |  | switch | Follow links forward (what the item refers to) instead of backward (what refers to it). |
| `--through-laws` | `boolean` |  |  | switch | Follow links across law boundaries. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `graph compare-graphs` { #graph-compare-graphs }

Compare two graph runs and list what changed

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#graph.compare-graphs">Command flow</a>

**Examples**

```bash
lawlean-cli graph compare-graphs --old <OLD> --new <NEW>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--old` | `path` |  | yes | from `runs` | The older graph run. |
| `--new` | `path` |  | yes | from `runs` | The newer graph run. |
| `--out` | `path` |  |  | free path | Directory with the pinned graph, for lookups. |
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

### `graph ext-graph` { #graph-ext-graph }

References of administrative rules and ordinances

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#graph.ext-graph">Command flow</a>

References of administrative rules and ordinances. Reads the outputs of earlier runs: `laws`, `parsed_docs`, `units` (the current run of the producing stage unless --input-run names another).

**Examples**

```bash
lawlean-cli graph ext-graph --corpus <CORPUS>
lawlean-cli graph ext-graph --corpus <CORPUS> --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--corpus` | `string` |  | yes | one of `admrule`, `ordinance` | Which corpus to build the reference graph for. |
| `--limit` | `integer` |  |  | free number | Stop after this many items (0 or empty: no limit). |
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

### `graph lawmap` { #graph-lawmap }

Law map data (`domains`, `folding`, `aggregated` cross-law edges, finding counts)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#graph.lawmap">Command flow</a>

Law map data (`domains`, `folding`, `aggregated` cross-law edges, finding counts). Reads the outputs of earlier runs: `edges`, `law_graph`, `laws` (the current run of the producing stage unless --input-run names another). Writes: `lawmap`.

**Examples**

```bash
lawlean-cli graph lawmap
lawlean-cli graph lawmap --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--analyses-run` | `string` |  |  | from `runs` | analyses run (stage 03) for the broken-reference counts |
| `--checks-run` | `string` |  |  | from `runs` | 17_check run for the defect counts |
| `--rules-run` | `string` |  |  | from `runs` | q7_rule_checks run for the rule-check counts |
| `--verify-run` | `string` |  |  | from `runs` | verify_refs run for the law.go.kr disagreement counts |
| `--lawgo-cache` | `string` |  |  | free text | lsStmd cache directory (parent fallback) |
| `--today` | `string` |  |  | free date | YYYY-MM-DD for the pending flag |
| `--note` | `string` |  |  | free text | Free text recorded in the run manifest. |
| `--audited-cross-law-refs` | `integer` |  |  | free number | Audited number of cross-law references, shown beside the reconciliation. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `graph lawmap-domain-table` { #graph-lawmap-domain-table }

Make or check the ministry-to-domain table of the law map

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#graph.lawmap-domain-table">Command flow</a>

**Examples**

```bash
lawlean-cli graph lawmap-domain-table
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--write` | `boolean` | `false` |  | switch | Rewrite vocab/ministry_domain.tsv from the ministries at the corpus pin. |
| `--check` | `boolean` | `false` |  | switch | Compare the table with what the rules make; exit 1 if it differs. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `graph precedent-graph` { #graph-precedent-graph }

Precedent to statute graph (needs full history)

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#graph.precedent-graph">Command flow</a>

Precedent to statute graph (needs full history). Reads the outputs of earlier runs: `docs_precedent`, `laws`, `parsed_docs`, `units` (the current run of the producing stage unless --input-run names another). Writes: `edges_precedent`.

**Examples**

```bash
lawlean-cli graph precedent-graph --history-git <HISTORY_GIT>
lawlean-cli graph precedent-graph --history-git <HISTORY_GIT> --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--history-git` | `string` |  | yes | free text | Bare git history of the statute corpus (needs the full history, not the pinned shallow clone). |
| `--limit` | `integer` |  |  | free number | Stop after this many items (0 or empty: no limit). |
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

### `graph visualize-dashboard` { #graph-visualize-dashboard }

HTML dashboard of the graph statistics

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#graph.visualize-dashboard">Command flow</a>

**Examples**

```bash
lawlean-cli graph visualize-dashboard
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--html` | `path` |  |  | free path | Path of the HTML file to write. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `graph visualize-ego` { #graph-visualize-ego }

HTML view of the neighbourhood of one unit

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#graph.visualize-ego">Command flow</a>

**Examples**

```bash
lawlean-cli graph visualize-ego --unit <UNIT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--unit` | `string` |  | yes | free text | Unit (article or paragraph) to start from, for example L011357.A15. |
| `--depth` | `integer` | `1` |  | free number | How many steps to follow from the start item. |
| `--max-edges` | `integer` | `400` |  | free number | Largest number of edges drawn. |
| `--html` | `path` |  |  | free path | Path of the HTML file to write. |
| `--vis-js` | `path` |  |  | free path | Path of a local vis-network script to embed instead of the default. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `graph visualize-laws` { #graph-visualize-laws }

HTML view of the law-to-law graph

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#graph.visualize-laws">Command flow</a>

**Examples**

```bash
lawlean-cli graph visualize-laws
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--top` | `integer` | `150` |  | free number | How many of the highest-ranked items to keep. |
| `--rank-top` | `integer` | `2000` |  | free number | Number of top-ranked laws to label. |
| `--with-subordinate` | `boolean` | `false` |  | switch | Include subordinate regulations (decrees and rules). |
| `--peel` | `integer` | `30` |  | free number | How many times to remove the strongest hub from the giant strongly connected component, to see what holds the cycle together. |
| `--max-cycle-len` | `integer` | `4` |  | free number | Longest cycle to search for. |
| `--cycle-cap` | `integer` | `200000` |  | free number | Largest number of cycles to list. |
| `--html` | `path` |  |  | free path | Path of the HTML file to write. |
| `--vis-js` | `path` |  |  | free path | Path of a local vis-network script to embed instead of the default. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |
