# ML (ml)

Dedicated models in lawlean-ml (optional package).

| 명령 | 요약 |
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

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli ml baselines --lawlean-out <LAWLEAN_OUT> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | Pipeline result (a run with laws and parsed text) that the articles are read from. |
| `--to` | `path` |  | 예 | 자유 입력 (path) | Directory the result is written to. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `ml build` { #ml-build }

Write the training dataset from a recovered run

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli ml build --run <RUN> --lawlean-out <LAWLEAN_OUT> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | recovery run directory (only batches/ is read) |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | directory with laws.jsonl and parsed/ |
| `--files` | `integer` | `0` |  | 자유 입력 (number) | first N batch files (0 = all) |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | at most N answers (0 = all) |
| `--to` | `path` |  | 예 | 자유 입력 (path) | output directory, outside this repo |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `ml eval` { #ml-eval }

Compare predictions with a reference file

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli ml eval --reference <REFERENCE> --predictions <PREDICTIONS> --lawlean-out <LAWLEAN_OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--reference` | `path` |  | 예 | 자유 입력 (path) | File with the reference answers. |
| `--predictions` | `path` |  | 예 | `runs`에서 | File with the predicted answers, one JSON object per line. |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | Pipeline result (a run with laws and parsed text) that the articles are read from. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `ml gate` { #ml-gate }

Coverage gate v2 and defect checks over a recovery run

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli ml gate --run <RUN> --lawlean-out <LAWLEAN_OUT> --pin-laws <PIN_LAWS> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | recovery run directory |
| `--name` | `string` | `haiku_laws` |  | 자유 입력 (text) | sym run inside <run>/sym_run |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | corpus the batches were built from |
| `--pin-laws` | `path` |  | 예 | 자유 입력 (path) | laws.jsonl of the pinned corpus |
| `--to` | `path` |  | 예 | 자유 입력 (path) | directory for the new run (out/runs) |
| `--jobs` | `integer` | `0` |  | 자유 입력 (number) | Number of parallel processes. |
| `--laws` | `string` |  |  | `laws`에서 | only these law uids (comma separated) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `ml goldv2` { #ml-goldv2 }

Gold v2 selection, drafting requests and review sheet

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli ml goldv2 --corpus <CORPUS> --admrule <ADMRULE> --ordinance <ORDINANCE> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` | `path` |  | 예 | 자유 입력 (path) | law corpus directory at the pin |
| `--admrule` | `path` |  | 예 | 자유 입력 (path) | Directory of the administrative-rule corpus (admrule-kr checkout at the pinned commit). |
| `--ordinance` | `path` |  | 예 | 자유 입력 (path) | Directory of the ordinance corpus (ordinance-kr checkout at the pinned commit). |
| `--to` | `path` |  | 예 | 자유 입력 (path) | Directory the result is written to. |
| `--pool` | `integer` | `3000` |  | 자유 입력 (number) | documents sampled from admrule / ordinance |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `ml groups` { #ml-groups }

Triage groups A, B and C from a gate run

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli ml groups --gate-run <GATE_RUN> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--gate-run` | `path` |  | 예 | `runs`에서 | Run of the coverage gate whose result is grouped. |
| `--to` | `path` |  | 예 | 자유 입력 (path) | directory for the new run (out/runs) |
| `--holdout` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | jsonl with a "law" field per row |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `ml leaderboard` { #ml-leaderboard }

Rebuild the leaderboard from scored runs

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli ml leaderboard --runs <RUNS> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--runs` | `path` |  | 예 | `out_dirs`에서 | Directory that holds the runs (out/runs by default). |
| `--to` | `path` |  | 예 | 자유 입력 (path) | Directory the result is written to. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `ml score` { #ml-score }

Evaluation harness: score one predictions file

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli ml score <PREDICTIONS> --name <NAME> --lawlean-out <LAWLEAN_OUT> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `predictions` (위치 인자) | `path` |  | 예 | `runs`에서 | File with the predicted answers, one JSON object per line. |
| `--name` | `string` |  | 예 | 자유 입력 (text) | Name of the result (used in file names and on the leaderboard). |
| `--task` | `string` | `sym` |  | 다음 중 하나 `sym`, `ir`, `classify` | What the model is asked to do. The choices list the tasks of this command. |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | Pipeline result (a run with laws and parsed text) that the articles are read from. |
| `--to` | `path` |  | 예 | 자유 입력 (path) | Directory the result is written to. |
| `--articles` | `path` |  |  | 자유 입력 (path) | file with one article uid per line (default: gold articles) |
| `--set` | `string` | `gold` |  | 자유 입력 (text) | name of the article set on the leaderboard |
| `--lean-dir` | `path` |  |  | `lean_dirs`에서 | built lawlean lean/ directory (compile rate) |
| `--jobs` | `integer` | `8` |  | 자유 입력 (number) | Number of parallel processes. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `ml triage` { #ml-triage }

Gate and split a recovered run into training examples (summary only)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli ml triage --run <RUN> --lawlean-out <LAWLEAN_OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | recovery run directory (only batches/ is read) |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | directory with laws.jsonl and parsed/ |
| `--files` | `integer` | `0` |  | 자유 입력 (number) | first N batch files (0 = all) |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | at most N answers (0 = all) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
