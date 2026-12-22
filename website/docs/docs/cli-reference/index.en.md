# Command reference

Every command of `lawlean-cli`, generated from `lawlean-cli schema --json` (`lawlean.cli-schema/v1`): 9 groups, 213 commands, 2632 options. To see how a command line is put together, use the [interactive explainer](explorer.md); to see what each command reads and writes, use the [command flow](command-flow.md).

| Group | Commands | Summary |
|---|---|---|
| [`collection`](collection.md) | 11 | Collect and enumerate inputs: corpora, law.go.kr Open API answers, court decisions. |
| [`graph`](graph.md) | 11 | Reference graph of laws, articles and terms; graph comparison and views. |
| [`analysis`](analysis.md) | 131 | Rule-based analyses over the corpus and the graph. |
| [`llm`](llm.md) | 16 | Model work: per-article analysis, symbolic IR, batches, benchmarks. |
| [`quality`](quality.md) | 13 | Checks of answers and references. |
| [`lean`](lean.md) | 10 | Lean generation, compilation and validation. |
| [`export`](export.md) | 9 | Publish data: export trees, release bundles, the query catalog. |
| [`ml`](ml.md) | 9 | Dedicated models in lawlean-ml (optional package). |
| [`pipeline`](pipeline.md) | 3 | Whole sequences of stages run in order. |

Options marked *common* behave the same on every command that has them: the name, flags, type and help text are identical on at least 8 commands of at least 3 groups (`common-options.json`: 15 options).

## Environment variables

Every environment variable lawlean reads. Keys are secrets: no value is shown or kept anywhere. `lawlean-cli env` prints this table with the current values. Scope: `user` is set by a person on purpose, `system` is set by the OS or the terminal, `internal` is set by lawlean for the processes it starts, `dev` is read only by tests and developer tools.

| Variable | Scope | Type | Default | Meaning | When unset | Commands |
|---|---|---|---|---|---|---|
| `ANTHROPIC_API_KEY` | user | `string` | secret | API key of the Anthropic backend (or sign in with `ant auth login`). | The sign-in of `ant auth login` is used. | 17 |
| `LAWGO_OC` | user | `string` | secret | OC key of the law.go.kr Open API. | Commands that call the Open API stop with a message. | 5 |
| `LAWLEAN_BACKEND` | user | `ollama | openai | openrouter | anthropic` | `ollama` | Model backend. | ollama is used. | 17 |
| `LAWLEAN_BACKENDS` | user | `path` |  | Backend pool configuration file (several endpoints with their own limits). | A single backend is used. | 17 |
| `LAWLEAN_CC_STATUS` | user | `path` |  | cc_status.jsonl whose Constitutional Court notes add `-- court:` lines to the Lean header. | No court lines are written. | 19 |
| `LAWLEAN_DATA` | user | `path` |  | Directory that holds the corpora (legalize-kr, admrule-kr, ordinance-kr). | <workspace>/data is used (or the path in lawlean.toml). | all |
| `LAWLEAN_DESKTOP` | user | `path` |  | Checkout of lawlean-desktop that lawlean-gui starts. | The lawlean-desktop next to the checkout is used. | none (entry point) |
| `LAWLEAN_EFFORT` | user | `string` |  | Reasoning effort of the Anthropic backend. | The model default is used. | 17 |
| `LAWLEAN_GUI_BIN` | user | `path` |  | Executable of a packaged desktop build for lawlean-gui. | An installed build or the viewer checkout is used. | none (entry point) |
| `LAWLEAN_HOST` | user | `string` |  | Alias of a remote host (hosts.local.toml): daemon-backed commands go to the daemon of that host over SSH. `local` means this computer. | This computer's daemon is used. | none (entry point) |
| `LAWLEAN_KEEP_ALIVE` | user | `string` | `30m` | How long ollama keeps the model loaded. | 30m is used. | 17 |
| `LAWLEAN_LANG` | user | `ko | en` |  | Language of the terminal UI dashboard: ko or en. | The locale (LC_ALL, LC_MESSAGES, LANG) decides: Korean gives ko, anything else en. | none (entry point) |
| `LAWLEAN_LANG_RETRY` | user | `integer` | `1` | How many times an answer in the wrong language is asked again. | 1 is used. | 17 |
| `LAWLEAN_LAWS` | user | `path` |  | laws.jsonl that gives the law names of the Lean header. | The nearest out/ of the checkout or workspace is searched. | 20 |
| `LAWLEAN_LOGPROBS` | user | `boolean` |  | Set to 1 to ask ollama for log probabilities (label confidence). | Not requested. | 17 |
| `LAWLEAN_MAX_TOKENS` | user | `integer` |  | Largest number of tokens in one model answer. | The room left in the context (ollama) or 16000 (anthropic). | 17 |
| `LAWLEAN_ML_PATH` | user | `path` |  | Directory of the lawlean-ml checkout (the optional ml package). | A lawlean-ml folder next to the checkout is used when there is one. | 9 |
| `LAWLEAN_MODEL` | user | `string` |  | Model name. | qwen4:latest for ollama, claude-haiku-5-5 for anthropic. | 17 |
| `LAWLEAN_NUM_CTX` | user | `integer` | `16384` | Context window in tokens (ollama). | 16384 is used. | 17 |
| `LAWLEAN_NUM_CTX_FIXED` | user | `integer` | `32768` | Context window kept for a whole symbolic-IR run (no reloads of the model). | 32768 is used. | `llm.sym-run` |
| `LAWLEAN_NUM_CTX_MAX` | user | `integer` | `65536` | Largest context for one document of the per-article stage. | 65536 is used. | `llm.batch`, `pipeline.llm` |
| `LAWLEAN_NUM_CTX_MIN` | user | `integer` | `16384` | Smallest context bucket; larger needs double it step by step (ollama). | 16384 is used. | 17 |
| `LAWLEAN_OPENROUTER_PROVIDER` | user | `json` |  | Provider routing for OpenRouter, as a JSON object. | OpenRouter chooses. | 17 |
| `LAWLEAN_OUT` | user | `path` |  | Directory for run outputs. | <workspace>/out is used (or the path in lawlean.toml). | all |
| `LAWLEAN_OUT_RESERVE` | user | `integer` |  | Tokens kept free for the answer. | 8192 with thinking, 3072 without. | 17 |
| `LAWLEAN_PIN_SLOTS` | user | `tuple | count | 0` | `tuple` | How the slots of an ir answer are fixed by the schema. | tuple is used. | `llm.batch`, `pipeline.llm` |
| `LAWLEAN_POOL_USAGE` | user | `path` |  | File in which a backend pool keeps its daily usage counts. | ~/.cache/lawlean/pool_usage.json is used. | 17 |
| `LAWLEAN_PRIVACY_DENYLIST` | user | `string` |  | Comma- or newline-separated host or account names that the interpretation export replaces by a host placeholder. | Only the names given by option, by file and this machine's own host and user name are replaced. | `export.interp-index`, `export.interp-measure`, `export.interp-write` |
| `LAWLEAN_PRIVACY_DENYLIST_FILE` | user | `path` |  | File with one host or account name per line (# comments) for the interpretation export. | A privacy-denylist.local.txt in a directory above the workspace is used when there is one. | `export.interp-index`, `export.interp-measure`, `export.interp-write` |
| `LAWLEAN_REPO` | user | `path` |  | Root of the lawlean checkout that jobs run from. | The directory of the installed package. | all |
| `LAWLEAN_SECRETS_FILE` | user | `path` | `~/.lawlean/secrets.json` | Path of the JSON file that holds API keys (a variable of the same name as a key wins). | ~/.lawlean/secrets.json is used. | 17 |
| `LAWLEAN_SEED` | user | `integer` | `42` | Seed of the model's sampling. | 42 is used. | 17 |
| `LAWLEAN_SETTINGS_FILE` | user | `path` | `~/.lawlean/settings.json` | Path of the user settings file (paths, corpus, backends, presets, defaults, pool, hosts). | ~/.lawlean/settings.json is used when it exists. | all |
| `LAWLEAN_SSH` | user | `string` |  | The ssh program and its fixed leading arguments (a JSON list or a command line) used for remote hosts. | `ssh` from the PATH is used. | none (entry point) |
| `LAWLEAN_TIMEOUT` | user | `number` | `600` | Seconds before one model request is given up. | 600 is used. | 17 |
| `LAWLEAN_TUI` | user | `boolean` | `1` | Set to 0 to print plain lines instead of the full-screen dashboard. | The dashboard is shown on a terminal. | all |
| `LAWLEAN_UNITS` | user | `path` |  | units.jsonl for the back-translation of Lean. | The command stops with a message. | `lean.backtranslate`, `lean.to-korean` |
| `LAWLEAN_USER_CONFIG` | user | `path` |  | Path of the user configuration file. | The file config.toml in the user configuration directory: %APPDATA%/lawlean/config.toml on Windows, ~/Library/Application Support/lawlean/config.toml on macOS, $XDG_CONFIG_HOME/lawlean/config.toml or ~/.config/lawlean/config.toml elsewhere (the older form; see LAWLEAN_SETTINGS_FILE). | all |
| `LAWLEAN_VERBOSE` | user | `integer` | `1` | Level of detail of the log lines (0 quiet, 1 normal, 2 and more detailed). | 1 is used. | all |
| `LAWLEAN_VIEWER` | user | `path` |  | Former layout: lawlean-viewer checkout whose desktop/ folder holds the shell. | lawlean-desktop is looked for first. | none (entry point) |
| `LAWLEAN_WORKERS_MAX` | user | `integer` |  | Most workers a running job may be given with the + key or the daemon control. By default the largest of 16, the backend pool capacity and the workers the job runs now. | The cap is computed per job. | all |
| `LAWLEAN_WORKSPACE` | user | `path` |  | Workspace directory (the folder that holds data/, out/ and the repositories). | The first directory from the current one upwards that holds data/legalize-kr. | all |
| `NO_COLOR` | user | `boolean` |  | Any non-empty value turns colours off. | Colours are used. | all |
| `NVIDIA_API_KEY` | user | `string` | secret | API key of the NVIDIA API (OpenAI-compatible), for pool entries that name it in api_key_env. | Pool entries that name it refuse to start. | 17 |
| `OLLAMA_HOST` | user | `string` |  | Address of the ollama or OpenAI-compatible server. | The local server on port 11434 (ollama) or 8000 (openai). | 17 |
| `OPENAI_API_KEY` | user | `string` | secret | API key of an OpenAI-compatible server, if it asks for one. | No key is sent. | 17 |
| `OPENROUTER_API_KEY` | user | `string` | secret | API key of OpenRouter. | The openrouter backend refuses to start. | 17 |
| `OPENROUTER_HOST` | user | `string` | `https://openrouter.ai/api` | Address of the OpenRouter API. | https://openrouter.ai/api is used. | 17 |
| `APPDATA` | system | `path` |  | Base of the user configuration directory on Windows. | The configuration is looked up in the home directory instead. | all |
| `ConEmuANSI` | system | `string` |  | ON when ConEmu understands ANSI; picks Unicode glyphs. | The console code page decides. | all |
| `LAWLEAN_LAWGO_BASE` | dev | `string` |  | Address of a mock law.go.kr server; only a local address is accepted. | The real law.go.kr address is used. | none (entry point) |
| `LAWLEAN_LIVE_HOST` | dev | `string` |  | Alias of a real host for the opt-in live test of the remote transport. | The live test is skipped. | none (entry point) |
| `LAWLEAN_PROGRESS` | internal | `path` |  | Directory in which a job writes its progress files; set by the executor for every job. | No progress files are written. | all |
| `LAWLEAN_PROGRESS_PHASE` | internal | `string` |  | Phase name passed to the processes of a job; set by lawlean. | The phase is not named. | all |
| `LAWLEAN_PYTHON` | dev | `path` |  | Python interpreter for the check script and the docs build. | The .venv of the checkout is used. | none (entry point) |
| `LAWLEAN_READ_LOG` | internal | `path` |  | File in which a tool command notes the files of runs it read; set by the executor, which records those runs in the manifest. | Nothing is noted. | none (entry point) |
| `LOCALAPPDATA` | system | `path` |  | Where Windows keeps per-user programs; lawlean-gui looks for an installed build there. | No installed build is searched for. | none (entry point) |
| `PYTHONPATH` | internal | `path` |  | Python module search path; lawlean puts the checkout (and lawlean-ml for ml commands) in front. | Only the paths lawlean adds are used. | 9 |
| `TERM` | system | `string` |  | Terminal type; dumb turns the dashboard off. | The dashboard is allowed. | all |
| `TERM_PROGRAM` | system | `string` |  | Set by many terminals; picks Unicode glyphs. | The console code page decides. | all |
| `WT_SESSION` | system | `string` |  | Set by Windows Terminal; picks Unicode glyphs. | The console code page decides. | all |
| `XDG_CONFIG_HOME` | system | `path` |  | Base of the user configuration directory (not on Windows). | ~/.config is used. | all |

## Choice providers

A provider lists the valid values of an option from the real state of the workspace. Their values are not part of the schema.

| Provider | Where the values come from |
|---|---|
| `backend_profiles` | Backend sections [backends.*] of the user and workspace configuration (names only). |
| `batches` | Anthropic Message Batches recorded in run directories (batches.json, batch_state.json); read from the local record, the API is never called. |
| `boolean` | A switch: true or false. |
| `corpora` | Corpora pinned in corpus.lock.json, with whether a checkout is present. |
| `corpus_kinds` | Corpus kinds of the pipeline: law, admrule, ordinance, precedent. |
| `data_dirs` | The data directory and the corpus and collection directories below it. |
| `hosts` | Remote host aliases of hosts.local.toml in the workspace, with the compute profile of each (no machine names, no paths). `local` is this computer. |
| `lawgo_targets` | Target names of the law.go.kr collector catalog (scripts/lawgo_catalog.py). |
| `laws` | Laws of the current 01_enumerate run: uid and title (the corpus at the pinned commit). |
| `lean_dirs` | Directories that hold a Lean project (lakefile): the lawlean repository and sibling repos. |
| `models` | Model names: priced Anthropic models, models recorded in run manifests, and local model files under models/ (names only). |
| `out_dirs` | The run directory (out/runs) and the output directory (out). |
| `presets` | Saved parameter sets: out/presets and [presets.*] of the configuration. Argument: stage. |
| `profiles` | Compute profile names of lawlean-ml (names and memory budgets only, never machines). Empty when lawlean-ml is not installed. |
| `run_stages` | Stage and tool ids of the stage registry (lawlean-cli stages ls). |
| `runs` | Runs in out/runs and out/legacy. Arguments: stage (several separated by commas), artifact (the run must output it; several separated by commas mean any of them), stage, status (default succeeded). The run that is current for its stage is marked. |
| `sym_runs` | Runs that hold sym answers (artifact sym_answers), newest first. |
| `workspace_repos` | Sibling repositories of the workspace that take exported files: lawlean-data and lawlean-lean. |
