# 수집 (collection)

Collect and enumerate inputs: corpora, law.go.kr Open API answers, court decisions.

| 명령 | 요약 |
|---|---|
| [`ccourt`](#collection-ccourt) | Constitutional Court decisions |
| [`enumerate`](#collection-enumerate) | Enumerate statutes and units |
| [`enumerate-ext`](#collection-enumerate-ext) | Enumerate administrative rules, ordinances or precedents |
| [`lawgo-api`](#collection-lawgo-api) | law.go.kr Open API: collect, build the network, reconcile, fetch one answer, compare (all modes) |
| [`lawgo-build`](#collection-lawgo-build) | Inter-law network from the collected law.go.kr answers |
| [`lawgo-collect`](#collection-lawgo-collect) | Collect law.go.kr Open API answers into data/collection |
| [`lawgo-collect-all`](#collection-lawgo-collect-all) | Collect every law.go.kr Open API target except case law |
| [`lawgo-reconcile`](#collection-lawgo-reconcile) | Compare the law.go.kr network with the reference graph |

### `collection ccourt` { #collection-ccourt }

Constitutional Court decisions

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`

Constitutional Court decisions. Reads the outputs of earlier runs: laws (the current run of the producing stage unless --input-run names another). Writes: ccourt.

**예시**

```bash
lawlean-cli collection ccourt
lawlean-cli collection ccourt --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--mode` | `string` | `import` |  | 다음 중 하나 `import`, `fetch` | Whether to import a file or fetch from the server. |
| `--file` | `string` |  |  | 자유 입력 (path) | Local file to read instead of fetching. |
| `--max-pages` | `integer` |  |  | 자유 입력 (number) | Stop after this many result pages. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `collection enumerate` { #collection-enumerate }

Enumerate statutes and units

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Enumerate statutes and units. Writes: enumerate_report, laws, parsed_docs, units.

**예시**

```bash
lawlean-cli collection enumerate
lawlean-cli collection enumerate --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--only` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | kr/ directory names |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `collection enumerate-ext` { #collection-enumerate-ext }

Enumerate administrative rules, ordinances or precedents

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Enumerate administrative rules, ordinances or precedents. Writes: parsed_docs.

**예시**

```bash
lawlean-cli collection enumerate-ext --corpus <CORPUS>
lawlean-cli collection enumerate-ext --corpus <CORPUS> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` | `string` |  | 예 | 다음 중 하나 `admrule`, `ordinance`, `precedent` | Which corpus to enumerate: admrule, ordinance or precedent. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | Stop after this many items (0 or empty: no limit). |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `collection lawgo-api` { #collection-lawgo-api }

law.go.kr Open API: collect, build the network, reconcile, fetch one answer, compare (all modes)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `io`; 읽는 비밀값: `LAWGO_OC`

The whole command line of the law.go.kr collector. The stages lawgo_collect, lawgo_build and lawgo_reconcile cover the usual runs with a run manifest each; use this when you need fetch or compare, or an option the stages do not offer.

**예시**

```bash
lawlean-cli collection lawgo-api <COMMAND>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `command` (위치 인자) | `string` |  | 예 | 다음 중 하나 `collect`, `build`, `reconcile`, `fetch`, `compare` | Which action to run: collect, build, reconcile, fetch or compare. |
| `--units` | `path` |  |  | `runs`에서 | 01_enumerate output (laws.jsonl); reconcile defaults to --graph |
| `--graph` | `path` |  |  | `runs`에서 | 02_build_graph output (compare, reconcile) |
| `--network` | `path` |  |  | `runs`에서 | build output (reconcile; default: the newest one) |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | law uid, e.g. L011357 (repeatable; fetch, compare, collect) |
| `--targets` | `string` |  |  | `lawgo_targets`에서 | comma list from lawList, lsDelegated, licbyl, lsRlt, lsStmd, thdCmpCite, thdCmpDeleg, lnkLsOrdJo |
| `--gap` | `number` | `1.0` |  | 자유 입력 (number) | seconds between a worker's requests (collect) |
| `--workers` | `integer` | `4` |  | 자유 입력 (number) | requests in flight, at most 16 (collect) |
| `--retries` | `integer` | `2` |  | 자유 입력 (number) | retries of a transient failure (collect) |
| `--summary` | `path` |  |  | 자유 입력 (path) | also write the result of collect to this file |
| `--to` | `path` |  |  | 자유 입력 (path) | write build or reconcile here instead of a new run directory |
| `--daily-limit` | `integer` | `0` |  | 자유 입력 (number) | requests per day, 0 = none (collect) |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | stop after N requests in this run (collect) |
| `--latency` | `number` | `0.5` |  | 자유 입력 (number) | assumed seconds per answer (collect --dry-run) |
| `--sample` | `integer` | `5` |  | 자유 입력 (number) | rows per type, level and side (reconcile) |
| `--cache` | `path` |  |  | 자유 입력 (path) | Directory with the cached law.go.kr answers. |
| `--runs` | `path` |  |  | `out_dirs`에서 | Directory that holds the runs (out/runs by default). |
| `--dry-run` | `boolean` | `false` |  | 켜고 끄는 스위치 | Show what would be done and stop; nothing is requested or written. |
| `--refresh` | `boolean` | `false` |  | 켜고 끄는 스위치 | Fetch again even when the answer is cached. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `collection lawgo-build` { #collection-lawgo-build }

Inter-law network from the collected law.go.kr answers

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Inter-law network from the collected law.go.kr answers. Writes: lawgo_network.

**예시**

```bash
lawlean-cli collection lawgo-build
lawlean-cli collection lawgo-build --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `collection lawgo-collect` { #collection-lawgo-collect }

Collect law.go.kr Open API answers into data/collection

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`; 읽는 비밀값: `LAWGO_OC`

Collect law.go.kr Open API answers into data/collection. Reads the outputs of earlier runs: laws (the current run of the producing stage unless --input-run names another). Writes: lawgo_collect.

**예시**

```bash
lawlean-cli collection lawgo-collect
lawlean-cli collection lawgo-collect --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--targets` | `string` |  |  | `lawgo_targets`에서 | comma list; default: all but lnkLsOrdJo |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--workers` | `integer` |  |  | 자유 입력 (number) | Number of parallel workers. |
| `--gap` | `number` |  |  | 자유 입력 (number) | Seconds to wait between requests to the same server. |
| `--retries` | `integer` |  |  | 자유 입력 (number) | How many times a failed request is tried again. |
| `--daily-limit` | `integer` |  |  | 자유 입력 (number) | Stop after this many requests in one day (the Open API has a daily quota). |
| `--limit` | `integer` |  |  | 자유 입력 (number) | Stop after this many requests. |
| `--refresh` | `boolean` |  |  | 켜고 끄는 스위치 | Fetch again even when the answer is cached. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `collection lawgo-collect-all` { #collection-lawgo-collect-all }

Collect every law.go.kr Open API target except case law

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`; 읽는 비밀값: `LAWGO_OC`

Collect every law.go.kr Open API target except case law. Writes: lawgo_collect_all.

**예시**

```bash
lawlean-cli collection lawgo-collect-all
lawlean-cli collection lawgo-collect-all --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--targets` | `string` |  |  | `lawgo_targets`에서 | comma list; default: all (--list shows them) |
| `--workers` | `integer` |  |  | 자유 입력 (number) | Number of parallel workers. |
| `--gap` | `number` |  |  | 자유 입력 (number) | Seconds to wait between requests to the same server. |
| `--retries` | `integer` |  |  | 자유 입력 (number) | How many times a failed request is tried again. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | Stop after this many requests per target. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `collection lawgo-reconcile` { #collection-lawgo-reconcile }

Compare the law.go.kr network with the reference graph

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Compare the law.go.kr network with the reference graph. Reads the outputs of earlier runs: edges, law_graph, lawgo_network, laws, term_uses, terms (the current run of the producing stage unless --input-run names another). Writes: lawgo_reconcile.

**예시**

```bash
lawlean-cli collection lawgo-reconcile
lawlean-cli collection lawgo-reconcile --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sample` | `integer` |  |  | 자유 입력 (number) | Number of disagreeing links kept as examples in the report. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |
