# `lawlean-cli ml`

Dedicated models in lawlean-ml (optional package).

| Commands | Summary |
|---|---|
| [`baselines`](#ml-baselines) | Score the stored gold baselines of lawlean |
| [`build`](#ml-build) | Write the training dataset from a recovered run |
| [`eval`](#ml-eval) | Compare predictions with a reference file |
| [`gate`](#ml-gate) | Coverage gate v2 and defect checks over a recovery run |
| [`goldv2`](#ml-goldv2) | Gold v2 selection, drafting requests and review sheet |
| [`groups`](#ml-groups) | Triage groups A, B and C from a gate run |
| [`leaderboard`](#ml-leaderboard) | Rebuild the leaderboard from scored runs |
| [`score`](#ml-score) | Evaluation harness: score one predictions file |
| [`triage`](#ml-triage) | Gate and split a recovered run into training examples (summary only) |

### `ml baselines` { #ml-baselines }

Score the stored gold baselines of lawlean

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#ml.baselines">Command flow</a>

Environment: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**Examples**

```bash
lawlean-cli ml baselines --lawlean-out <LAWLEAN_OUT> --to <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--lawlean-out` | `path` |  | yes | from `runs` | Pipeline result (a run with laws and parsed text) that the articles are read from. |
| `--to` | `path` |  | yes | free path | Directory the result is written to. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `ml build` { #ml-build }

Write the training dataset from a recovered run

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#ml.build">Command flow</a>

Environment: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**Examples**

```bash
lawlean-cli ml build --run <RUN> --lawlean-out <LAWLEAN_OUT> --to <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `path` |  | yes | from `runs` | recovery run directory (only batches/ is read) |
| `--lawlean-out` | `path` |  | yes | from `runs` | directory with laws.jsonl and parsed/ |
| `--files` | `integer` | `0` |  | free number | first N batch files (0 = all) |
| `--limit` | `integer` | `0` |  | free number | at most N answers (0 = all) |
| `--to` | `path` |  | yes | free path | output directory, outside this repo |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `ml eval` { #ml-eval }

Compare predictions with a reference file

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#ml.eval">Command flow</a>

Environment: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**Examples**

```bash
lawlean-cli ml eval --reference <REFERENCE> --predictions <PREDICTIONS> --lawlean-out <LAWLEAN_OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--reference` | `path` |  | yes | free path | File with the reference answers. |
| `--predictions` | `path` |  | yes | from `runs` | File with the predicted answers, one JSON object per line. |
| `--lawlean-out` | `path` |  | yes | from `runs` | Pipeline result (a run with laws and parsed text) that the articles are read from. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `ml gate` { #ml-gate }

Coverage gate v2 and defect checks over a recovery run

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#ml.gate">Command flow</a>

Environment: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**Examples**

```bash
lawlean-cli ml gate --run <RUN> --lawlean-out <LAWLEAN_OUT> --pin-laws <PIN_LAWS> --to <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `path` |  | yes | from `runs` | recovery run directory |
| `--name` | `string` | `haiku_laws` |  | free text | sym run inside <run>/sym_run |
| `--lawlean-out` | `path` |  | yes | from `runs` | corpus the batches were built from |
| `--pin-laws` | `path` |  | yes | free path | laws.jsonl of the pinned corpus |
| `--to` | `path` |  | yes | free path | directory for the new run (out/runs) |
| `--jobs` | `integer` | `0` |  | free number | Number of parallel processes. |
| `--laws` | `string` |  |  | from `laws` | only these law uids (comma separated) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `ml goldv2` { #ml-goldv2 }

Gold v2 selection, drafting requests and review sheet

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#ml.goldv2">Command flow</a>

Environment: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**Examples**

```bash
lawlean-cli ml goldv2 --corpus <CORPUS> --admrule <ADMRULE> --ordinance <ORDINANCE> --to <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--corpus` | `path` |  | yes | free path | law corpus directory at the pin |
| `--admrule` | `path` |  | yes | free path | Directory of the administrative-rule corpus (admrule-kr checkout at the pinned commit). |
| `--ordinance` | `path` |  | yes | free path | Directory of the ordinance corpus (ordinance-kr checkout at the pinned commit). |
| `--to` | `path` |  | yes | free path | Directory the result is written to. |
| `--pool` | `integer` | `3000` |  | free number | documents sampled from admrule / ordinance |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `ml groups` { #ml-groups }

Triage groups A, B and C from a gate run

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#ml.groups">Command flow</a>

Environment: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**Examples**

```bash
lawlean-cli ml groups --gate-run <GATE_RUN> --to <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--gate-run` | `path` |  | yes | from `runs` | Run of the coverage gate whose result is grouped. |
| `--to` | `path` |  | yes | free path | directory for the new run (out/runs) |
| `--holdout` (repeatable) | `path` |  |  | free path; accepts `@file` | jsonl with a "law" field per row |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `ml leaderboard` { #ml-leaderboard }

Rebuild the leaderboard from scored runs

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#ml.leaderboard">Command flow</a>

Environment: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**Examples**

```bash
lawlean-cli ml leaderboard --runs <RUNS> --to <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--runs` | `path` |  | yes | from `out_dirs` | Directory that holds the runs (out/runs by default). |
| `--to` | `path` |  | yes | free path | Directory the result is written to. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `ml score` { #ml-score }

Evaluation harness: score one predictions file

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#ml.score">Command flow</a>

Environment: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**Examples**

```bash
lawlean-cli ml score <PREDICTIONS> --name <NAME> --lawlean-out <LAWLEAN_OUT> --to <TO>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `predictions` (positional) | `path` |  | yes | from `runs` | File with the predicted answers, one JSON object per line. |
| `--name` | `string` |  | yes | free text | Name of the result (used in file names and on the leaderboard). |
| `--task` | `string` | `sym` |  | one of `sym`, `ir`, `classify` | What the model is asked to do. The choices list the tasks of this command. |
| `--lawlean-out` | `path` |  | yes | from `runs` | Pipeline result (a run with laws and parsed text) that the articles are read from. |
| `--to` | `path` |  | yes | free path | Directory the result is written to. |
| `--articles` | `path` |  |  | free path | file with one article uid per line (default: gold articles) |
| `--set` | `string` | `gold` |  | free text | name of the article set on the leaderboard |
| `--lean-dir` | `path` |  |  | from `lean_dirs` | built lawlean lean/ directory (compile rate) |
| `--jobs` | `integer` | `8` |  | free number | Number of parallel processes. |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |

### `ml triage` { #ml-triage }

Gate and split a recovered run into training examples (summary only)

Kind: tool (a script behind one command); Resource class: `cpu`

<a href="../command-flow/#ml.triage">Command flow</a>

Environment: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**Examples**

```bash
lawlean-cli ml triage --run <RUN> --lawlean-out <LAWLEAN_OUT>
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--run` | `path` |  | yes | from `runs` | recovery run directory (only batches/ is read) |
| `--lawlean-out` | `path` |  | yes | from `runs` | directory with laws.jsonl and parsed/ |
| `--files` | `integer` | `0` |  | free number | first N batch files (0 = all) |
| `--limit` | `integer` | `0` |  | free number | at most N answers (0 = all) |
| `--job` (common) | `boolean` |  |  | switch | Queue the command on the daemon instead of running it here. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
| `--print-run-id` (common) | `boolean` |  |  | switch | Write only the new run id to standard output and all progress and log text to standard error (`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero. |
| `--remote` (common) | `string` |  |  | from `hosts` | Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, otherwise the command runs there and its output streams back. `local` is this computer. With --job, LAWLEAN_HOST is the default. |
| `--allow-commit-mismatch` (common) | `boolean` |  |  | switch | With --remote: submit although this checkout and the host's differ in commit (both commits are shown otherwise). |
