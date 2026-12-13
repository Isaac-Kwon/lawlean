# 품질 (quality)

Checks of answers and references.

| 명령 | 요약 |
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

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `lean`

Defect checks in Python and Lean. Writes: check_report.

**예시**

```bash
lawlean-cli quality check
lawlean-cli quality check --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cmd` | `string` | `check` |  | 다음 중 하나 `check`, `lean`, `all` | check: Python checks; lean: compile the Lean files; all: both. |
| `--laws` | `string` |  |  | `laws`에서 | Comma-separated law uids to work on. |
| `--today` | `string` |  |  | 자유 입력 (date) | Date taken as today, as YYYY-MM-DD (default: the corpus pin date). |
| `--examples` | `integer` |  |  | 자유 입력 (number) | Number of example rows kept per finding. |
| `--jobs` | `integer` |  |  | 자유 입력 (number) | Number of parallel processes. |
| `--timeout` | `integer` |  |  | 자유 입력 (number) | Seconds before a single step is given up. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `quality check-pins` { #quality-check-pins }

Check that every corpus is at its pinned commit

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli quality check-pins
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--lock` | `path` |  |  | 자유 입력 (path) | Path of the corpus lock file (corpus.lock.json by default). |
| `--data` | `path` |  |  | `data_dirs`에서 | Data directory that holds the corpora (the workspace data folder by default). |
| `--tree` | `boolean` | `false` |  | 켜고 끄는 스위치 | also require `git status` to be clean |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `quality coverage` { #quality-coverage }

Source-to-IR coverage gate (omission checks and anchors)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Source-to-IR coverage gate (omission checks and anchors). Reads the outputs of earlier runs: laws, parsed_docs, sym_answers (the current run of the producing stage unless --input-run names another). Writes: coverage_report.

**예시**

```bash
lawlean-cli quality coverage
lawlean-cli quality coverage --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` | `string` |  |  | `laws`에서 | Comma-separated law uids to work on. |
| `--workers` | `integer` |  |  | 자유 입력 (number) | Number of parallel workers. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `quality grounding` { #quality-grounding }

Check that every predicate of a sym answer is grounded in the source text

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli quality grounding --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | Run (or run directory) to read the input from. |
| `--out` | `path` |  |  | 자유 입력 (path) | stage 01–02 outputs (default: two levels above --run if it has units.jsonl, else <workspace>/lawlean/out) |
| `--glossary` | `path` |  |  | 자유 입력 (path) | File with the glossary of accepted terms. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `quality linkcheck` { #quality-linkcheck }

Check relative links and heading anchors in Markdown files

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli quality linkcheck
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `paths` (위치 인자) (반복 가능) | `string` |  |  | 자유 입력 (path) | Markdown files or directories to check. |
| `--all` | `boolean` | `false` |  | 켜고 끄는 스위치 | include website/ |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `quality rule-checks` { #quality-rule-checks }

Rule checks without IR (citation wording, sanction to deleted article, R3 deeming)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Rule checks without IR (citation wording, sanction to deleted article, R3 deeming). Reads the outputs of earlier runs: edges, laws, parsed_docs, units (the current run of the producing stage unless --input-run names another). Writes: rule_checks.

**예시**

```bash
lawlean-cli quality rule-checks
lawlean-cli quality rule-checks --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sanctions` | `string` |  |  | `runs`에서 | Run of extract_rules whose sanction records are checked (or a sanctions.jsonl path); empty skips the sanction check. |
| `--judgements` | `string` |  |  | 자유 입력 (text) | JSON file with the hand judgement of the 30-row samples; its hash is kept in the run. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `quality spdx` { #quality-spdx }

Check or add the SPDX licence header of every tracked source file

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli quality spdx
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--check` | `boolean` | `false` |  | 켜고 끄는 스위치 | report files without the header; exit 1 if any |
| `--write` | `boolean` | `false` |  | 켜고 끄는 스위치 | add the header to files that lack it |
| `--list-excluded` | `boolean` | `false` |  | 켜고 끄는 스위치 | also print skipped files with the reason |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `quality verify-refs` { #quality-verify-refs }

Check the graph's article references (review candidates)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli quality verify-refs --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | stage 02 run directory |
| `--cache` | `path` |  |  | 자유 입력 (path) | Directory with the cached law.go.kr answers. |
| `--network` | `path` |  |  | `runs`에서 | use this lawgo-network run instead of rebuilding from the cache |
| `--out` | `path` |  |  | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--workers` | `integer` | `4` |  | 자유 입력 (number) | Number of parallel workers. |
| `--seed` | `integer` | `0` |  | 자유 입력 (number) | Seed of the random sample, so a run can be repeated. |
| `--broken-csv` | `path` |  |  | 자유 입력 (path) | analysis/broken_refs.csv of the matching 03 run: adds precision per grade |
| `--snapshot` | `path` |  |  | 자유 입력 (path) | read only the cache files this list names (default: the graph's lawgo_snapshot.jsonl if it has one) |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
