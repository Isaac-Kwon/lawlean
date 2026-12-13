# LLM (llm)

Model work: per-article analysis, symbolic IR, batches, benchmarks.

| 명령 | 요약 |
|---|---|
| [`batch`](#llm-batch) | Per-article LLM analysis (classify, ir, refcheck, lean, holding, conflict) |
| [`batch-fetch`](#llm-batch-fetch) | Download raw batch results |
| [`batch-fetch-all`](#llm-batch-fetch-all) | Download the results of every recorded batch |
| [`batch-list`](#llm-batch-list) | List Anthropic batches known from the local record |
| [`batch-map`](#llm-batch-map) | Map downloaded batch results to articles and recheck them |
| [`batch-plan`](#llm-batch-plan) | Plan how batch results map back to articles |
| [`batch-stats`](#llm-batch-stats) | Token and cost statistics of a batch run |
| [`bench-diag`](#llm-bench-diag) | Explain low per-slot axis scores of one bench raw file |
| [`bench-llm`](#llm-bench-llm) | Throughput and accuracy of a model server by concurrency and thinking mode |
| [`decider`](#llm-decider) | Quick choice questions to a decision model |
| [`ladder`](#llm-ladder) | Ladder runner: small local sample, then Haiku sync, then batch |
| [`sym-axes`](#llm-sym-axes) | Backfill direct object and subject matter |
| [`sym-compare`](#llm-sym-compare) | Compare sym runs |
| [`sym-merge`](#llm-sym-merge) | Merge sym answers, one row per article |
| [`sym-run`](#llm-sym-run) | Symbolic IR with an LLM |
| [`sym-trial`](#llm-sym-trial) | Trial: can a local model write the symbolic IR for a few articles |

### `llm batch` { #llm-batch }

Per-article LLM analysis (classify, ir, refcheck, lean, holding, conflict)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `llm`

Per-article LLM analysis (classify, ir, refcheck, lean, holding, conflict). Reads the outputs of earlier runs: edges, law_graph, laws, parsed_docs, term_uses, terms, units (the current run of the producing stage unless --input-run names another). Writes: llm_answers. Calls a model and can cost money: it asks for confirmation (--yes).

**예시**

```bash
lawlean-cli llm batch --task <TASK>
lawlean-cli llm batch --task <TASK> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--task` | `string` |  | 예 | 다음 중 하나 `classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict` | What the model is asked to do: classify, ir, refcheck, lean, holding or conflict. |
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: ollama, openai (any OpenAI-compatible server), openrouter or anthropic. |
| `--model` | `string` |  |  | `models`에서 | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--workers` | `integer` |  |  | 자유 입력 (number) | Number of parallel workers. |
| `--corpus` | `string` |  |  | 다음 중 하나 `law`, `admrule`, `ordinance`, `precedent` | Corpus the articles are read from. |
| `--skip-deleted` | `boolean` |  |  | 켜고 끄는 스위치 | Leave out deleted articles. |
| `--think` | `string` |  |  | 다음 중 하나 `on`, `off` | Switch the model's thinking mode on or off. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | Stop after this many items (0 or empty: no limit). |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--article` (반복 가능) | `string` |  |  | 자유 입력 (text) | Restrict the run to these articles, as L<uid>.A<n>, or A<n> with one --law. |
| `--base-run` | `string` |  |  | `runs`에서 | Keep this run's records outside the scope (a partial run is merged into it). |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | Confirm that the stage calls a model and can cost money. |

### `llm batch-fetch` { #llm-batch-fetch }

Download raw batch results

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`

Download raw batch results. Reads the outputs of earlier runs: batch_state (the current run of the producing stage unless --input-run names another). Writes: batch_results.

**예시**

```bash
lawlean-cli llm batch-fetch
lawlean-cli llm batch-fetch --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `llm batch-fetch-all` { #llm-batch-fetch-all }

Download the results of every recorded batch

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `io`

**예시**

```bash
lawlean-cli llm batch-fetch-all
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--runs` | `path` |  |  | `out_dirs`에서 | Directory that holds the runs (out/runs by default). |
| `--run-dir` | `path` |  |  | 자유 입력 (path) | use this run directory |
| `--new` | `boolean` | `false` |  | 켜고 끄는 스위치 | start a new run directory |
| `--since` | `string` |  |  | 자유 입력 (date) | Only items from this date on, as YYYY-MM-DD. |
| `--workers` | `integer` | `4` |  | 자유 입력 (number) | parallel downloads (default 4) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `llm batch-list` { #llm-batch-list }

List Anthropic batches known from the local record

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli llm batch-list
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--since` | `string` |  |  | 자유 입력 (date) | created at or after (ISO date or time) |
| `--json` | `boolean` | `false` |  | 켜고 끄는 스위치 | Print the batches as JSON. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `llm batch-map` { #llm-batch-map }

Map downloaded batch results to articles and recheck them

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Map downloaded batch results to articles and recheck them. Reads the outputs of earlier runs: edges, law_graph, laws, parsed_docs, term_uses, terms (the current run of the producing stage unless --input-run names another). Writes: batch_mapping.

**예시**

```bash
lawlean-cli llm batch-map
lawlean-cli llm batch-map --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--from-run` | `string` |  |  | `runs`에서 | directory under out/runs with batches/; default: the newest batch-recover run that has results |
| `--judge-workers` | `integer` |  |  | 자유 입력 (number) | recheck processes (0 = CPU count) |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `llm batch-plan` { #llm-batch-plan }

Plan how batch results map back to articles

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli llm batch-plan --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--runs` | `path` |  |  | `out_dirs`에서 | Directory that holds the runs (out/runs by default). |
| `--run-dir` | `path` |  |  | 자유 입력 (path) | use this run directory |
| `--new` | `boolean` | `false` |  | 켜고 끄는 스위치 | start a new run directory |
| `--out` | `path` |  | 예 | 자유 입력 (path) | outputs of stages 01–02 (laws.jsonl, edges.jsonl …) |
| `--data` | `path` |  |  | `data_dirs`에서 | Data directory that holds the corpora (the workspace data folder by default). |
| `--config` | `path` |  |  | 자유 입력 (path) | Path of a configuration file for the batch planner. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `llm batch-stats` { #llm-batch-stats }

Token and cost statistics of a batch run

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Token and cost statistics of a batch run. Reads the outputs of earlier runs: batch_results, batch_state, sym_answers, sym_plan (the current run of the producing stage unless --input-run names another). Writes: batch_stats.

**예시**

```bash
lawlean-cli llm batch-stats
lawlean-cli llm batch-stats --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--top` | `integer` |  |  | 자유 입력 (number) | Number of most expensive articles to list. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `llm bench-diag` { #llm-bench-diag }

Explain low per-slot axis scores of one bench raw file

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli llm bench-diag <RAW>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `raw` (위치 인자) | `path` |  | 예 | 자유 입력 (path) | Raw benchmark file to look at. |
| `--gold` | `path` |  |  | 자유 입력 (path) | Gold answers file to compare with. |
| `--examples` | `integer` | `15` |  | 자유 입력 (number) | Number of example rows to keep per finding in the report. |
| `--axis` | `string` |  |  | 자유 입력 (text) | examples only where this axis is wrong |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `llm bench-llm` { #llm-bench-llm }

Throughput and accuracy of a model server by concurrency and thinking mode

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `llm`

**예시**

```bash
lawlean-cli llm bench-llm --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  | 예 | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 파일럿 법령 (기본: 개인정보 보호법) |
| `--task` | `string` | `ir` |  | 다음 중 하나 `classify`, `ir`, `refcheck`, `holding` | What the model is asked to do. The choices list the tasks of this command. |
| `--workers` | `string` |  |  | 자유 입력 (text) | 쉼표로 여러 값 (기본: --backends JSON 의 workers, 없으면 1,2,4,8) |
| `--think` | `string` | `off,on` |  | 자유 입력 (text) | off,on 중 하나 또는 둘 |
| `--n` | `integer` | `48` |  | 자유 입력 (number) | requests per setting; raised to 4× the largest worker count so the tail doesn't dominate (설정마다 요청 수) |
| `--no-repeat` | `boolean` | `false` |  | 켜고 끄는 스위치 | skip re-running the first setting (the repeat measures run-to-run noise / 같은 설정 반복 일치도) |
| `--warmup` | `integer` | `1` |  | 자유 입력 (number) | Requests to send before measuring. |
| `--host` | `string` |  |  | 자유 입력 (text) | Address of the model server. Leave empty to use the configured one. |
| `--model` | `string` |  |  | `models`에서 | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: ollama, openai (any OpenAI-compatible server), openrouter or anthropic. |
| `--backends` | `string` |  |  | `backend_profiles`에서 | 여러 엔드포인트 부하분산 JSON (server/backends.example.json). 기본 LAWLEAN_BACKENDS |
| `--max-tokens` | `integer` |  |  | 자유 입력 (number) | Largest number of tokens in one model answer. |
| `--num-ctx` | `integer` |  |  | 자유 입력 (number) | fixed num_ctx (default: longest sampled prompt + reserve, bucketed) |
| `--gold` | `path` |  |  | 자유 입력 (path) | 사람이 고친 정답 jsonl (labeled=true 인 줄만 채점). 기본 gold/<task>.jsonl |
| `--gold-only` | `boolean` | `false` |  | 켜고 끄는 스위치 | send exactly the gold-labeled articles (all laws in the gold file, ignores --law/--n) so gold scores are comparable across runs / 정답지에 있는 조문만, 전부 |
| `--make-gold` | `boolean` | `false` |  | 켜고 끄는 스위치 | 첫 설정의 결과로 정답 틀 gold/<task>.draft.jsonl 생성 (사람이 고치고 labeled=true) |
| `--corpus-jobs` | `integer` | `0` |  | 자유 입력 (number) | 전체 코퍼스 요청 수 (예상 소요 시간 계산용, 0 이면 units 에서 조 수를 셈) |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--no-log` | `boolean` | `false` |  | 켜고 끄는 스위치 | don't write out/bench/bench_<stamp>.log (로그 파일 끄기) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | Confirm that the command calls a model and can cost money. |

### `llm decider` { #llm-decider }

Quick choice questions to a decision model

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `llm`

**예시**

```bash
lawlean-cli llm decider --units <UNITS>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--units` | `path` |  | 예 | `runs`에서 | 01_enumerate output (units.jsonl) |
| `--lean-run` | `path` |  |  | `runs`에서 | lean_emit run (laws/*/lean/pure.lean, index.json) |
| `--sym-run` | `path` |  |  | `sym_runs`에서 | 13_sym_run directory (answers.jsonl) |
| `--questions` | `string` | `faithful,norm_kind` |  | 자유 입력 (path) | File with the questions to ask. |
| `--model` | `string` | `perplexity/pplx-decider-v1.3:free` |  | `models`에서 | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--url` | `string` | `https://openrouter.ai/api/alpha/decisions` |  | 자유 입력 (text) | Address of the model service. Leave empty to use the default. |
| `--rpm` | `integer` | `20` |  | 자유 입력 (number) | Largest number of requests per minute. |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | ask at most N new requests |
| `--dry-run` | `boolean` | `false` |  | 켜고 끄는 스위치 | Show what would be done and stop; nothing is requested or written. |
| `--runs` | `path` |  |  | `out_dirs`에서 | Directory that holds the runs (out/runs by default). |
| `--run-dir` | `path` |  |  | 자유 입력 (path) | resume this run |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | Confirm that the command calls a model and can cost money. |

### `llm ladder` { #llm-ladder }

Ladder runner: small local sample, then Haiku sync, then batch

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `llm`

**예시**

```bash
lawlean-cli llm ladder --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  | 예 | 자유 입력 (path) | outputs of stages 01–02 |
| `--data` | `path` |  |  | `data_dirs`에서 | Data directory that holds the corpora (the workspace data folder by default). |
| `--runs` | `path` |  |  | `out_dirs`에서 | Directory that holds the runs (out/runs by default). |
| `--run-dir` | `path` |  |  | 자유 입력 (path) | continue this ladder run |
| `--plan-file` | `path` |  |  | 자유 입력 (path) | sample from this plan.tsv instead of building one |
| `--kinds` | `string` | `법률,헌법` |  | 자유 입력 (text) | Comma-separated kinds of provisions to include. |
| `--nemotron-n` | `integer` | `10` |  | 자유 입력 (number) | articles of the nemotron step (0 = whole plan) |
| `--haiku-n` | `integer` | `30` |  | 자유 입력 (number) | articles of the haiku-sync step (0 = whole plan) |
| `--batch-n` | `integer` | `500` |  | 자유 입력 (number) | articles of the batch step (0 = whole plan) |
| `--nemotron-backend` | `string` | `openrouter` |  | 다음 중 하나 `ollama`, `openai`, `openrouter` | Backend of the small-model step. |
| `--nemotron-model` | `string` |  |  | `models`에서 | Model of the small-model step. |
| `--nemotron-host` | `string` |  |  | 자유 입력 (text) | Address of the server of the small-model step. |
| `--haiku-model` | `string` | `claude-haiku-5-5` |  | `models`에서 | Model that answers the synchronous Haiku step. |
| `--budget-usd` | `number` | `0` |  | 자유 입력 (number) | Stop before the estimated cost of the model calls exceeds this many US dollars. |
| `--no-per-law --per-law` | `string` | `true` |  | 자유 입력 (text) | Run one law at a time, so a failure stays inside its law. |
| `--no-candidates --candidates` | `string` | `true` |  | 자유 입력 (text) | Include candidate articles in the sample. |
| `--min-validation` | `number` |  |  | 자유 입력 (number) | override every step's gate |
| `--min-grounding` | `number` |  |  | 자유 입력 (number) | Smallest share of grounded predicates for an answer to pass. |
| `--skip` (반복 가능) | `string` |  |  | 다음 중 하나 `nemotron`, `haiku-sync`, `batch` | Steps to leave out. |
| `--redo` (반복 가능) | `string` |  |  | 다음 중 하나 `nemotron`, `haiku-sync`, `batch` | Steps to run again even if their result exists. |
| `--submit-batch` | `boolean` | `false` |  | 켜고 끄는 스위치 | really submit the batch step |
| `--dry-run` | `boolean` | `false` |  | 켜고 끄는 스위치 | write every step's first requests; no network |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | Confirm that the command calls a model and can cost money. |

### `llm sym-axes` { #llm-sym-axes }

Backfill direct object and subject matter

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `llm`

Backfill direct object and subject matter. Reads the outputs of earlier runs: edges, laws, parsed_docs, sym_answers (the current run of the producing stage unless --input-run names another). Writes: sym_axes. Calls a model and can cost money: it asks for confirmation (--yes).

**예시**

```bash
lawlean-cli llm sym-axes
lawlean-cli llm sym-axes --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: ollama, openai (any OpenAI-compatible server), openrouter or anthropic. |
| `--model` | `string` |  |  | `models`에서 | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--workers` | `integer` |  |  | 자유 입력 (number) | Number of parallel workers. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--article` (반복 가능) | `string` |  |  | 자유 입력 (text) | Restrict the run to these articles, as L<uid>.A<n>, or A<n> with one --law. |
| `--base-run` | `string` |  |  | `runs`에서 | Keep this run's records outside the scope (a partial run is merged into it). |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | Confirm that the stage calls a model and can cost money. |

### `llm sym-compare` { #llm-sym-compare }

Compare sym runs

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Compare sym runs. Reads the outputs of earlier runs: edges, law_graph, laws, parsed_docs, sym_answers, term_uses, terms (the current run of the producing stage unless --input-run names another). Writes: sym_report.

**예시**

```bash
lawlean-cli llm sym-compare
lawlean-cli llm sym-compare --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `llm sym-merge` { #llm-sym-merge }

Merge sym answers, one row per article

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Merge sym answers, one row per article. Reads the outputs of earlier runs: sym_answers (the current run of the producing stage unless --input-run names another). Writes: sym_merged.

**예시**

```bash
lawlean-cli llm sym-merge
lawlean-cli llm sym-merge --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--all-tries` | `boolean` |  |  | 켜고 끄는 스위치 | Keep every try of an article, not only the accepted one. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `llm sym-run` { #llm-sym-run }

Symbolic IR with an LLM

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `llm`

Symbolic IR with an LLM. Reads the outputs of earlier runs: edges, law_graph, laws, parsed_docs, term_uses, terms (the current run of the producing stage unless --input-run names another). Writes: sym_answers, sym_plan, sym_report. Calls a model and can cost money: it asks for confirmation (--yes).

**예시**

```bash
lawlean-cli llm sym-run
lawlean-cli llm sym-run --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: ollama, openai (any OpenAI-compatible server), openrouter or anthropic. |
| `--model` | `string` |  |  | `models`에서 | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--workers` | `integer` |  |  | 자유 입력 (number) | Number of parallel workers. |
| `--scope` | `string` |  |  | 다음 중 하나 `cited`, `all` | Which articles are included: cited (only those that other provisions cite) or all. |
| `--kinds` | `string` |  |  | 자유 입력 (text) | Kinds of provisions to include. |
| `--max-articles` | `integer` |  |  | 자유 입력 (number) | Stop after this many articles. |
| `--retries` | `integer` |  |  | 자유 입력 (number) | How many times an answer that fails validation is asked again with its errors. |
| `--budget-usd` | `number` |  |  | 자유 입력 (number) | Stop before the estimated cost of the model calls exceeds this many US dollars. |
| `--sync` | `boolean` |  |  | 켜고 끄는 스위치 | Ask synchronously, one request at a time, instead of using the batch interface. |
| `--per-law` | `boolean` |  |  | 켜고 끄는 스위치 | Run one law at a time, so a failure stays inside its law. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--article` (반복 가능) | `string` |  |  | 자유 입력 (text) | Restrict the run to these articles, as L<uid>.A<n>, or A<n> with one --law. |
| `--base-run` | `string` |  |  | `runs`에서 | Keep this run's records outside the scope (a partial run is merged into it). |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | Confirm that the stage calls a model and can cost money. |

### `llm sym-trial` { #llm-sym-trial }

Trial: can a local model write the symbolic IR for a few articles

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `llm`

**예시**

```bash
lawlean-cli llm sym-trial --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  | 예 | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--law` | `string` | `개인정보 보호법` |  | `laws`에서 | Law to work on, by uid or title; repeat for several. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 조문 목록 (A15,A34,…). 없으면 정답지의 이 법 조문에서 --n 개 |
| `--n` | `integer` | `12` |  | 자유 입력 (number) | Number of articles to try. |
| `--retries` | `integer` | `2` |  | 자유 입력 (number) | 파서 오류 시 다시 묻는 횟수 |
| `--lexicon` | `path` |  |  | 자유 입력 (path) | 시작 어휘 (sym 파일의 vocab) |
| `--think` | `string` | `off` |  | 다음 중 하나 `on`, `off` | Switch the model's thinking mode on or off. |
| `--host` | `string` |  |  | 자유 입력 (text) | Address of the model server. Leave empty to use the configured one. |
| `--model` | `string` |  |  | `models`에서 | Model name. The choices list priced models, models seen in earlier runs and local model files. |
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | Model backend that answers: ollama, openai (any OpenAI-compatible server), openrouter or anthropic. |
| `--backends` | `string` |  |  | `backend_profiles`에서 | 여러 엔드포인트 부하분산 JSON (server/backends.example.json). 기본 LAWLEAN_BACKENDS |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | Confirm that the command calls a model and can cost money. |
