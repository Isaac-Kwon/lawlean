# `lawlean-cli llm`

Model work: per-article analysis, symbolic IR, batches, benchmarks.

| Commands | Summary |
|---|---|
| [`batch`](#llm-batch) | Per-article LLM analysis (`classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict`) |
| [`batch-fetch`](#llm-batch-fetch) | Download raw batch results |
| [`batch-fetch-all`](#llm-batch-fetch-all) | Download the results of every recorded batch |
| [`batch-list`](#llm-batch-list) | List Anthropic batches known from the local record |
| [`batch-map`](#llm-batch-map) | Map downloaded batch results to articles and recheck them |
| [`batch-plan`](#llm-batch-plan) | Plan how batch results map back to articles |
| [`batch-stats`](#llm-batch-stats) | Token and cost statistics of a batch run |
| [`bench-diag`](#llm-bench-diag) | Explain low per-slot axis scores of one bench raw file |
| [`bench-llm`](#llm-bench-llm) | Throughput and accuracy of a model server by concurrency and thinking mode |
| [`decider`](#llm-decider) | Quick choice questions to a decision model |
| [`ir-batch-compare`](#llm-ir-batch-compare) | Stored answers against the rerun: kinds changed per `class`, `skips`, `effects` and a seeded sample |
| [`ir-batch-init`](#llm-ir-batch-init) | Set up a sym rerun by Message Batches: freeze `model`, `prompts`, `prices` and the two tranches |
| [`ir-batch-measure`](#llm-ir-batch-measure) | Build and size every request of a sym batch rerun without sending anything |
| [`ir-batch-report`](#llm-ir-batch-report) | Measured tokens, cost and extrapolated total of a sym batch rerun |
| [`ir-batch-resolve`](#llm-ir-batch-resolve) | Say whether an interrupted batch submission reached the server |
| [`ir-batch-run`](#llm-ir-batch-run) | Send and collect a tranche of the sym batch rerun under a hard cost cap; sends nothing without the approval flag |
| [`ir-batch-score`](#llm-ir-batch-score) | Count the filled verdicts of the reading sheets and the run's own figures against the bars fixed before the answers (review candidates) |
| [`ir-batch-sheet`](#llm-ir-batch-sheet) | Two blind reading sheets from the answers of a sym batch rerun, with some articles on both (no model call) |
| [`ladder`](#llm-ladder) | Ladder runner: small local sample, then Haiku sync, then batch |
| [`sym-axes`](#llm-sym-axes) | Backfill direct object and subject matter |
| [`sym-compare`](#llm-sym-compare) | Compare sym runs |
| [`sym-merge`](#llm-sym-merge) | Merge sym answers, one row per article |
| [`sym-run`](#llm-sym-run) | Symbolic IR with an LLM |
| [`sym-trial`](#llm-sym-trial) | Trial: can a local model write the symbolic IR for a few articles |

### `llm batch` { #llm-batch }

Per-article LLM analysis (`classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict`)

Kind: stage (writes a run with a manifest); Resource class: `llm`

<a href="../command-flow/#llm.batch">Command flow</a>

Per-article LLM analysis (`classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict`). Reads the outputs of earlier runs: `edges`, `law_graph`, `laws`, `parsed_docs`, `term_uses`, `terms`, `units` (the current run of the producing stage unless --input-run names another). Writes: `llm_answers`. Calls a model and can cost money: it asks for confirmation (--yes).

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MAX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_PIN_SLOTS`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm batch --task <TASK>
lawlean-cli llm batch --task <TASK> --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--task` | `string` |  | yes | one of `classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict` | What the model is asked to do: `classify`, `ir`, `refcheck`, `lean`, `holding` or `conflict`. |
| `--backend` | `string` |  |  | one of `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: `ollama`, `openai` (any OpenAI-compatible server), `openrouter` or `anthropic`. |
| `--model` | `string` |  |  | from `models` | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--workers` (common) | `integer` |  |  | free number | Number of parallel workers. |
| `--corpus` | `string` |  |  | one of `law`, `admrule`, `ordinance`, `precedent` | Corpus the articles are read from. |
| `--skip-deleted` | `boolean` |  |  | switch | Leave out deleted articles. |
| `--think` | `string` |  |  | one of `on`, `off` | Switch the model's thinking mode on or off. |
| `--limit` | `integer` |  |  | free number | Stop after this many items (0 or empty: no limit). |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--shard` | `string` |  |  | free text | Work on slice i of n of the document list, written i/n (to spread work over several servers). |
| `--llm-host` | `string` |  |  | free text | Address of the model server (the script's --host). Leave empty to use the configured one. |
| `--backends` | `string` |  |  | from `backend_profiles` | Name of a backend section of the configuration file ([backends.<name>]); sets backend and endpoint together. |
| `--num-ctx` | `integer` |  |  | free number | Fixed context size for every request. Default: per document, the longest prompt plus the output reserve, rounded up to 16k, 32k or 64k. |
| `--max-tokens` | `integer` |  |  | free number | Largest number of tokens in an answer (stops runaway thinking). |
| `--dry-run` | `boolean` |  |  | switch | Write the prompts to llm/_dry/ without calling a model, then stop; no model, no key. |
| `--ping` | `boolean` |  |  | switch | Check the server connection and the model list, then stop. |
| `--review-list` | `boolean` |  |  | switch | `refcheck`: write the review list of the stored answers (llm/refcheck/review_list.csv), then stop; no model, no key. |
| `--sort` | `string` |  |  | one of `p`, `margin` | Order of the review list: `p` = highest probability of the first choice first, `margin` = smallest p1 - p2 first. The probabilities are an ordering, not calibrated figures. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--article` (repeatable) | `string` |  |  | free text | Restrict the run to these articles, as L<uid>.A<n>, or A<n> with one --law. |
| `--base-run` | `string` |  |  | from `runs` | Keep this run's records outside the scope (a partial run is merged into it). |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | switch | Confirm that the command calls a model and can cost money. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm batch-fetch` { #llm-batch-fetch }

Download raw batch results

Kind: stage (writes a run with a manifest); Resource class: `io`

<a href="../command-flow/#llm.batch-fetch">Command flow</a>

Download raw batch results. Reads the outputs of earlier runs: `batch_state` (the current run of the producing stage unless --input-run names another). Writes: `batch_results`.

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm batch-fetch
lawlean-cli llm batch-fetch --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm batch-fetch-all` { #llm-batch-fetch-all }

Download the results of every recorded batch

Kind: tool (a script behind one command); Resource class: `io`

<a href="../command-flow/#llm.batch-fetch-all">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm batch-fetch-all
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--runs` | `path` |  |  | from `out_dirs` | Directory that holds the runs (out/runs by default). |
| `--run-dir` | `path` |  |  | free path | use this run directory |
| `--new` | `boolean` | `false` |  | switch | start a new run directory |
| `--since` | `string` |  |  | free date | Only items from this date on, as YYYY-MM-DD. |
| `--workers` | `integer` | `4` |  | free number | parallel downloads (default 4) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm batch-list` { #llm-batch-list }

List Anthropic batches known from the local record

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.batch-list">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm batch-list
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--since` | `string` |  |  | free date | created at or after (ISO date or time) |
| `--json` | `boolean` | `false` |  | switch | Print the batches as JSON. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm batch-map` { #llm-batch-map }

Map downloaded batch results to articles and recheck them

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#llm.batch-map">Command flow</a>

Map downloaded batch results to articles and recheck them. Reads the outputs of earlier runs: `edges`, `law_graph`, `laws`, `parsed_docs`, `term_uses`, `terms` (the current run of the producing stage unless --input-run names another). Writes: `batch_mapping`.

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm batch-map
lawlean-cli llm batch-map --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--from-run` | `string` |  |  | from `runs` | directory under out/runs with batches/; default: the newest batch-recover run that has results |
| `--judge-workers` | `integer` |  |  | free number | recheck processes (0 = CPU count) |
| `--data` | `string` |  |  | from `data_dirs` | Data directory the batch records refer to. |
| `--config` | `string` |  |  | free path | Configuration file of the batch planner. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm batch-plan` { #llm-batch-plan }

Plan how batch results map back to articles

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.batch-plan">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm batch-plan --out <OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--runs` | `path` |  |  | from `out_dirs` | Directory that holds the runs (out/runs by default). |
| `--run-dir` | `path` |  |  | free path | use this run directory |
| `--new` | `boolean` | `false` |  | switch | start a new run directory |
| `--out` | `path` |  | yes | free path | outputs of stages 01–02 (laws.jsonl, edges.jsonl …) |
| `--data` | `path` |  |  | from `data_dirs` | Data directory that holds the corpora (the workspace data folder by default). |
| `--config` | `path` |  |  | free path | Path of a configuration file for the batch planner. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm batch-stats` { #llm-batch-stats }

Token and cost statistics of a batch run

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#llm.batch-stats">Command flow</a>

Token and cost statistics of a batch run. Reads the outputs of earlier runs: `batch_results`, `batch_state`, `sym_answers`, `sym_plan` (the current run of the producing stage unless --input-run names another). Writes: `batch_stats`.

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm batch-stats
lawlean-cli llm batch-stats --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--top` | `integer` |  |  | free number | Number of most expensive articles to list. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm bench-diag` { #llm-bench-diag }

Explain low per-slot axis scores of one bench raw file

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.bench-diag">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm bench-diag <RAW>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `raw` (positional) | `path` |  | yes | free path | Raw benchmark file to look at. |
| `--gold` | `path` |  |  | free path | Gold answers file to compare with. |
| `--examples` | `integer` | `15` |  | free number | Number of example rows to keep per finding in the report. |
| `--axis` | `string` |  |  | free text | examples only where this axis is wrong |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm bench-llm` { #llm-bench-llm }

Throughput and accuracy of a model server by concurrency and thinking mode

Kind: tool (a script behind one command); Resource class: `llm`

<a href="../command-flow/#llm.bench-llm">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm bench-llm --out <OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--out` (common) | `path` |  | yes | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--task` | `string` | `ir` |  | one of `classify`, `ir`, `refcheck`, `holding` | What the model is asked to do. The choices list the tasks of this command. |
| `--workers` | `string` |  |  | free text | Number of parallel workers. |
| `--think` | `string` | `off,on` |  | free text | Switch the model's thinking mode on or off. |
| `--n` | `integer` | `48` |  | free number | Requests per setting; raised to 4 times the largest worker count so the tail does not dominate. |
| `--no-repeat` | `boolean` | `false` |  | switch | Skip re-running the first setting; that repeat measures the noise between runs. |
| `--warmup` | `integer` | `1` |  | free number | Requests to send before measuring. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--model` | `string` |  |  | from `models` | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--backend` | `string` |  |  | one of `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: `ollama`, `openai` (any OpenAI-compatible server), `openrouter` or `anthropic`. |
| `--backends` | `string` |  |  | from `backend_profiles` | Name of a backend section of the configuration file ([backends.<name>]); sets backend and endpoint together. |
| `--max-tokens` | `integer` |  |  | free number | Largest number of tokens in one model answer. |
| `--num-ctx` | `integer` |  |  | free number | fixed num_ctx (default: longest sampled prompt + reserve, bucketed) |
| `--gold` | `path` |  |  | free path | Gold answers corrected by hand (jsonl; only lines with labeled=true are scored). Default gold/<task>.jsonl. |
| `--gold-only` | `boolean` | `false` |  | switch | Send exactly the gold-labelled articles (every law of the gold file; --law and --n are ignored) so gold scores compare across runs. |
| `--make-gold` | `boolean` | `false` |  | switch | Write a gold file from the answers. |
| `--corpus-jobs` | `integer` | `0` |  | free number | Parallel processes for reading the corpus. |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--no-log` | `boolean` | `false` |  | switch | Do not write the log file out/bench/bench_<stamp>.log. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | switch | Confirm that the command calls a model and can cost money. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm decider` { #llm-decider }

Quick choice questions to a decision model

Kind: tool (a script behind one command); Resource class: `llm`

<a href="../command-flow/#llm.decider">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm decider --units <UNITS>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--units` | `path` |  | yes | from `runs` | 01_enumerate output (units.jsonl) |
| `--lean-run` | `path` |  |  | from `runs` | lean_emit run (laws/*/lean/pure.lean, index.json) |
| `--sym-run` | `path` |  |  | from `sym_runs` | 13_sym_run directory (answers.jsonl) |
| `--questions` | `string` | `faithful,norm_kind` |  | free path | File with the questions to ask. |
| `--model` | `string` | `perplexity/pplx-decider-v1.3:free` |  | from `models` | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--url` | `string` | `https://openrouter.ai/api/alpha/decisions` |  | free text | Address of the model service. Leave empty to use the default. |
| `--rpm` | `integer` | `20` |  | free number | Largest number of requests per minute. |
| `--limit` | `integer` | `0` |  | free number | ask at most N new requests |
| `--dry-run` | `boolean` | `false` |  | switch | Show what would be done and stop; nothing is requested or written. |
| `--runs` | `path` |  |  | from `out_dirs` | Directory that holds the runs (out/runs by default). |
| `--run-dir` | `path` |  |  | free path | resume this run |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | switch | Confirm that the command calls a model and can cost money. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm ir-batch-compare` { #llm-ir-batch-compare }

Stored answers against the rerun: kinds changed per `class`, `skips`, `effects` and a seeded sample

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.ir-batch-compare">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm ir-batch-compare --run-dir <RUN_DIR> --stored <STORED>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | yes | free path | the run directory, the same for both tranches |
| `--stored` | `path` |  | yes | free path | accepted answers of the stored run (JSONL, .gz) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm ir-batch-init` { #llm-ir-batch-init }

Set up a sym rerun by Message Batches: freeze `model`, `prompts`, `prices` and the two tranches

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.ir-batch-init">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm ir-batch-init --run-dir <RUN_DIR> --graph <GRAPH> --plan <PLAN> --tranche1 <TRANCHE1>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | yes | free path | the run directory, the same for both tranches |
| `--graph` | `path` |  | yes | from `runs` | graph run (laws.jsonl, parsed/, edges.jsonl) |
| `--plan` | `path` |  | yes | free path | plan.tsv of the stored sym run |
| `--tranche1` | `path` |  | yes | free path | TSV with a column article |
| `--config` | `path` |  |  | free path | Path of a configuration file for the batch planner. |
| `--alts` | `boolean` | `false` |  | switch | add the other-readings part to the prompt |
| `--owner-approved-review` | `boolean` | `false` |  | switch | set up a review tranche of a version that has not passed its check (only on the owner's word) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm ir-batch-measure` { #llm-ir-batch-measure }

Build and size every request of a sym batch rerun without sending anything

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.ir-batch-measure">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm ir-batch-measure --run-dir <RUN_DIR>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | yes | free path | the run directory, the same for both tranches |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm ir-batch-report` { #llm-ir-batch-report }

Measured tokens, cost and extrapolated total of a sym batch rerun

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.ir-batch-report">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm ir-batch-report --run-dir <RUN_DIR>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | yes | free path | the run directory, the same for both tranches |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm ir-batch-resolve` { #llm-ir-batch-resolve }

Say whether an interrupted batch submission reached the server

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.ir-batch-resolve">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm ir-batch-resolve --run-dir <RUN_DIR> --part <PART>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | yes | free path | the run directory, the same for both tranches |
| `--part` | `string` |  | yes | free text | the interrupted part, e.g. part-0003 |
| `--batch-id` | `string` |  |  | free text | the batch exists: its ID |
| `--not-sent` | `boolean` | `false` |  | switch | no batch was made: send the part again |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm ir-batch-run` { #llm-ir-batch-run }

Send and collect a tranche of the sym batch rerun under a hard cost cap; sends nothing without the approval flag

Kind: tool (a script behind one command); Resource class: `llm`

<a href="../command-flow/#llm.ir-batch-run">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm ir-batch-run --run-dir <RUN_DIR>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | yes | free path | the run directory, the same for both tranches |
| `--tranche` | `integer` | `1` |  | one of `1`, `2` | 1: the listed articles; 2: the rest |
| `--max-usd` | `number` |  |  | free number | optional cap in dollars over the whole run directory (no default) |
| `--owner-approved-submit` | `boolean` | `false` |  | switch | send batches (only on the owner's word) |
| `--owner-approved-review` | `boolean` | `false` |  | switch | run a review tranche; its answers are marked unread review candidates (only on the owner's word) |
| `--poll` | `number` | `60.0` |  | free number | seconds between status checks |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | switch | Confirm that the command calls a model and can cost money. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm ir-batch-score` { #llm-ir-batch-score }

Count the filled verdicts of the reading sheets and the run's own figures against the bars fixed before the answers (review candidates)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.ir-batch-score">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm ir-batch-score --run-dir <RUN_DIR> --out <OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | yes | free path | the run directory of the batch |
| `--out` | `path` |  | yes | free path | directory of the sheets, the verdicts and the count |
| `--plan-articles` | `integer` | `82866` |  | free number | articles of the whole plan, for the cost of the rest |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm ir-batch-sheet` { #llm-ir-batch-sheet }

Two blind reading sheets from the answers of a sym batch rerun, with some articles on both (no model call)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#llm.ir-batch-sheet">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm ir-batch-sheet --run-dir <RUN_DIR> --out <OUT> --list <LIST>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | yes | free path | the run directory of the batch |
| `--out` | `path` |  | yes | free path | directory of the sheets, the verdicts and the count |
| `--recheck-dir` | `path` |  |  | free path | the recheck run of the same list: three sheets over both versions |
| `--list` | `path` |  | yes | free path | TSV with a column article: the articles to read |
| `--seed` | `string` | `ir-p8-tranche1` |  | free text | seed of the order, the split and the shared articles |
| `--shared` | `integer` | `20` |  | free number | articles put on both sheets |
| `--sanction-rows` | `integer` | `0` |  | free number | make only the sanction sheet (sym/p9, term D): sanction rows of the listed articles up to this many |
| `--new-run` | `path` |  |  | free path | the first run of the other prompt version over the same list |
| `--new-reask` | `path` |  |  | free path | its targeted second request (sym/p11) |
| `--new-recheck` | `path` |  |  | free path | its recheck run |
| `--audit` | `boolean` | `false` |  | switch | after the verdicts: the sheet of the phrases said carried |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm ladder` { #llm-ladder }

Ladder runner: small local sample, then Haiku sync, then batch

Kind: tool (a script behind one command); Resource class: `llm`

<a href="../command-flow/#llm.ladder">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm ladder --out <OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--out` | `path` |  | yes | free path | outputs of stages 01–02 |
| `--data` | `path` |  |  | from `data_dirs` | Data directory that holds the corpora (the workspace data folder by default). |
| `--runs` | `path` |  |  | from `out_dirs` | Directory that holds the runs (out/runs by default). |
| `--run-dir` | `path` |  |  | free path | continue this ladder run |
| `--plan-file` | `path` |  |  | free path | sample from this plan.tsv instead of building one |
| `--kinds` | `string` | `법률,헌법` |  | free text | Comma-separated kinds of provisions to include. |
| `--nemotron-n` | `integer` | `10` |  | free number | articles of the nemotron step (0 = whole plan) |
| `--haiku-n` | `integer` | `30` |  | free number | articles of the haiku-sync step (0 = whole plan) |
| `--batch-n` | `integer` | `500` |  | free number | articles of the batch step (0 = whole plan) |
| `--nemotron-backend` | `string` | `openrouter` |  | one of `ollama`, `openai`, `openrouter` | Backend of the small-model step. |
| `--nemotron-model` | `string` |  |  | from `models` | Model of the small-model step. |
| `--nemotron-host` | `string` |  |  | free text | Address of the server of the small-model step. |
| `--haiku-model` | `string` | `claude-haiku-5-5` |  | from `models` | Model that answers the synchronous Haiku step. |
| `--budget-usd` | `number` | `0` |  | free number | Stop before the estimated cost of the model calls exceeds this many US dollars. |
| `--no-per-law --per-law` | `string` | `true` |  | free text | Run one law at a time, so a failure stays inside its law. |
| `--no-candidates --candidates` | `string` | `true` |  | free text | Include candidate articles in the sample. |
| `--min-validation` | `number` |  |  | free number | override every step's gate |
| `--min-grounding` | `number` |  |  | free number | Smallest share of grounded predicates for an answer to pass. |
| `--skip` (repeatable) | `string` |  |  | one of `nemotron`, `haiku-sync`, `batch` | Steps to leave out. |
| `--redo` (repeatable) | `string` |  |  | one of `nemotron`, `haiku-sync`, `batch` | Steps to run again even if their result exists. |
| `--submit-batch` | `boolean` | `false` |  | switch | really submit the batch step |
| `--dry-run` | `boolean` | `false` |  | switch | write every step's first requests; no network |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | switch | Confirm that the command calls a model and can cost money. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm sym-axes` { #llm-sym-axes }

Backfill direct object and subject matter

Kind: stage (writes a run with a manifest); Resource class: `llm`

<a href="../command-flow/#llm.sym-axes">Command flow</a>

Backfill direct object and subject matter. Reads the outputs of earlier runs: `edges`, `laws`, `parsed_docs`, `sym_answers` (the current run of the producing stage unless --input-run names another). Writes: `sym_axes`. Calls a model and can cost money: it asks for confirmation (--yes).

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm sym-axes
lawlean-cli llm sym-axes --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--backend` | `string` |  |  | one of `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: `ollama`, `openai` (any OpenAI-compatible server), `openrouter` or `anthropic`. |
| `--model` | `string` |  |  | from `models` | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--workers` (common) | `integer` |  |  | free number | Number of parallel workers. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--llm-host` | `string` |  |  | free text | Address of the model server (the script's --host). Leave empty to use the configured one. |
| `--backends` | `string` |  |  | from `backend_profiles` | Name of a backend section of the configuration file ([backends.<name>]); sets backend and endpoint together. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--article` (repeatable) | `string` |  |  | free text | Restrict the run to these articles, as L<uid>.A<n>, or A<n> with one --law. |
| `--base-run` | `string` |  |  | from `runs` | Keep this run's records outside the scope (a partial run is merged into it). |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | switch | Confirm that the command calls a model and can cost money. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm sym-compare` { #llm-sym-compare }

Compare sym runs

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#llm.sym-compare">Command flow</a>

Compare sym runs. Reads the outputs of earlier runs: `edges`, `law_graph`, `laws`, `parsed_docs`, `sym_answers`, `term_uses`, `terms` (the current run of the producing stage unless --input-run names another). Writes: `sym_report`.

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm sym-compare
lawlean-cli llm sym-compare --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm sym-merge` { #llm-sym-merge }

Merge sym answers, one row per article

Kind: stage (writes a run with a manifest); Resource class: `cpu`

<a href="../command-flow/#llm.sym-merge">Command flow</a>

Merge sym answers, one row per article. Reads the outputs of earlier runs: `sym_answers` (the current run of the producing stage unless --input-run names another). Writes: `sym_merged`.

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm sym-merge
lawlean-cli llm sym-merge --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--all-tries` | `boolean` |  |  | switch | Keep every try of an article, not only the accepted one. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm sym-run` { #llm-sym-run }

Symbolic IR with an LLM

Kind: stage (writes a run with a manifest); Resource class: `llm`

<a href="../command-flow/#llm.sym-run">Command flow</a>

Symbolic IR with an LLM. Reads the outputs of earlier runs: `edges`, `law_graph`, `laws`, `parsed_docs`, `term_uses`, `terms` (the current run of the producing stage unless --input-run names another). Writes: `sym_answers`, `sym_plan`, `sym_report`. Calls a model and can cost money: it asks for confirmation (--yes).

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_FIXED`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm sym-run
lawlean-cli llm sym-run --job
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--backend` | `string` |  |  | one of `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: `ollama`, `openai` (any OpenAI-compatible server), `openrouter` or `anthropic`. |
| `--model` | `string` |  |  | from `models` | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--workers` (common) | `integer` |  |  | free number | Number of parallel workers. |
| `--scope` | `string` |  |  | one of `cited`, `all` | Which articles are included: cited (only those that other provisions cite) or all. |
| `--kinds` | `string` |  |  | free text | Kinds of provisions to include. |
| `--max-articles` | `integer` |  |  | free number | Stop after this many articles. |
| `--retries` | `integer` |  |  | free number | How many times an answer that fails validation is asked again with its errors. |
| `--budget-usd` | `number` |  |  | free number | Stop before the estimated cost of the model calls exceeds this many US dollars. |
| `--sync` | `boolean` |  |  | switch | Ask synchronously, one request at a time, instead of using the batch interface. |
| `--per-law` | `boolean` |  |  | switch | Run one law at a time, so a failure stays inside its law. |
| `--verbose` (common) | `integer` |  |  | free number | Print more detail. |
| `--quiet` (common) | `boolean` |  |  | switch | Print only warnings and errors. |
| `--upload-workers` | `integer` |  |  | free number | Parallel batch uploads (Anthropic always uses 1). |
| `--retry-failed` | `boolean` |  |  | switch | When continuing, ask again for articles that ended as failed (in plan order, with the new ones). |
| `--only-failed` | `boolean` |  |  | switch | Run only the articles that ended as failed, then stop. |
| `--recheck` | `boolean` |  |  | switch | No model call: check the last answer of each failed article again with the current parser (with its automatic fixes) and accept those that pass. |
| `--num-ctx` | `integer` |  |  | free number | Ollama context size, fixed for the whole run (default 32768). Articles that do not fit are recorded as too_long. |
| `--batch-poll` | `integer` |  |  | free number | Seconds between checks of a batch's status. |
| `--est-out` | `integer` |  |  | free number | Output tokens per article assumed for the cost estimate. |
| `--hours` | `number` |  |  | free number | Do not start a new article after this many hours (0 = no limit). |
| `--rate` | `number` |  |  | free number | Throughput assumed for planning, in articles per minute, retries included. |
| `--per-base` | `integer` |  |  | free number | Most-cited articles taken from each of the six base laws. |
| `--per-hub` | `integer` |  |  | free number | Most-cited articles taken from each hub law. |
| `--exclude-kinds` | `string` |  |  | free text | Kinds of law to leave out, comma-separated, as the script names them; all other kinds are kept. |
| `--seed-from` | `string` |  |  | free text | Names of other runs, comma-separated: articles finished there are skipped and their accepted vocabulary is put into the law groups first. |
| `--batch-chunk` | `integer` |  |  | free number | Requests per batch; each chunk is uploaded as soon as it is ready (default 2000). |
| `--judge-workers` | `integer` |  |  | free number | Processes that prepare batch requests, check answers and run recheck (0 = CPU count). |
| `--think` | `string` |  |  | one of `on`, `off` | Switch the model's thinking on or off; the default is the script's own. |
| `--plan-only` | `boolean` |  |  | switch | Write the plan of articles and stop; no model call. |
| `--llm-host` | `string` |  |  | free text | Address of the model server (the script's --host). Leave empty to use the configured one. |
| `--backends` | `string` |  |  | from `backend_profiles` | Name of a backend section of the configuration file ([backends.<name>]); sets backend and endpoint together. |
| `--batch-min` | `integer` |  |  | free number | With per_law: hold uploads until this many requests have gathered, so small laws are bundled. |
| `--candidates` | `boolean` |  |  | switch | Candidate-limited assembly: put clause and particle candidates in the packet; subject, target and object may only be candidate ids. |
| `--plan-file` | `string` |  |  | free path | Use this plan.tsv (`article`, `law`, `group`) instead of making a plan. |
| `--dump-requests` | `string` |  |  | free text | Write the first round of requests to this JSONL file and stop; no network, no key. |
| `--label-hints` | `string` |  |  | free text | Annotation store (annot_import run or records.jsonl): add the clause labels of each article to the prompt, as a new prompt version the model may disagree with. Off by default. |
| `--label-table` | `string` |  |  | free text | With label hints: reading table (default vocab/readings.tsv). |
| `--label-drafts` | `boolean` |  |  | switch | With label hints: also use draft rows of the reading table. |
| `--input-run` (repeatable) (common) | `string` |  |  | from `runs` | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--law` (repeatable) (common) | `string` |  |  | from `laws`; accepts `@file` | Law to work on, by uid or title; repeat for several. |
| `--article` (repeatable) | `string` |  |  | free text | Restrict the run to these articles, as L<uid>.A<n>, or A<n> with one --law. |
| `--base-run` | `string` |  |  | from `runs` | Keep this run's records outside the scope (a partial run is merged into it). |
| `--preset` (common) | `string` |  |  | from `presets` | Start from this saved parameter set. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | switch | Confirm that the command calls a model and can cost money. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `llm sym-trial` { #llm-sym-trial }

Trial: can a local model write the symbolic IR for a few articles

Kind: tool (a script behind one command); Resource class: `llm`

<a href="../command-flow/#llm.sym-trial">Command flow</a>

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli llm sym-trial --out <OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--out` (common) | `path` |  | yes | free path | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--law` (common) | `string` | `개인정보 보호법` |  | from `laws` | Law to work on, by uid or title; repeat for several. |
| `--articles` | `string` |  |  | free text | Articles to process, as uids. |
| `--n` | `integer` | `12` |  | free number | Number of articles to try. |
| `--retries` | `integer` | `2` |  | free number | How many times a failed request is tried again. |
| `--lexicon` | `path` |  |  | free path | Vocabulary file for the prompt. |
| `--think` | `string` | `off` |  | one of `on`, `off` | Switch the model's thinking mode on or off. |
| `--host` (common) | `string` |  |  | from `hosts` | Address of the model server. Leave empty to use the configured one. |
| `--model` | `string` |  |  | from `models` | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--backend` | `string` |  |  | one of `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: `ollama`, `openai` (any OpenAI-compatible server), `openrouter` or `anthropic`. |
| `--backends` | `string` |  |  | from `backend_profiles` | Name of a backend section of the configuration file ([backends.<name>]); sets backend and endpoint together. |
| `--verbose -v` (common) | `integer` | `0` |  | free number | Print more detail. |
| `--no-tui` (common) | `boolean` | `false` |  | switch | Print plain lines instead of the full-screen dashboard. |
| `--quiet -q` (common) | `boolean` | `false` |  | switch | Print only warnings and errors. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | switch | Confirm that the command calls a model and can cost money. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |
