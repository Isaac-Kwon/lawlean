# 내보내기 (export)

Publish data: export trees, release bundles, the query catalog.

| 명령 | 요약 |
|---|---|
| [`data`](#export-data) | Export runs to a lawlean-data tree |
| [`index`](#export-index) | Build the query catalog (statistics, text search) from the adopted runs |
| [`precedent`](#export-precedent) | Write the viewer's precedent data |
| [`release`](#export-release) | Build the analysis dataset release (Parquet and CSV tables) |
| [`split`](#export-split) | Split one export tree into a data tree and a Lean tree |

### `export data` { #export-data }

Export runs to a lawlean-data tree

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli export data --run <RUN> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` (반복 가능) | `string` |  | 예 | `runs`에서; `@파일` 가능 | input run (repeatable; later ones win) |
| `--to` | `path` |  | 예 | 자유 입력 (path) | export tree (lawlean-data checkout) |
| `--lean-to` | `path` |  |  | `workspace_repos`에서 | write the Lean files to their own tree (lawlean-lean checkout) |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | law uid (repeatable, or comma separated) |
| `--out-root` | `path` |  |  | 자유 입력 (path) | where run_ids are looked up |
| `--sym-units` | `path` |  |  | 자유 입력 (path) | units.jsonl the sym run was made from; articles whose text hash differs are left out |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `export index` { #export-index }

Build the query catalog (statistics, text search) from the adopted runs

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Build the query catalog (statistics, text search) from the adopted runs. Writes: catalog_report.

**예시**

```bash
lawlean-cli export index
lawlean-cli export index --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--no-closure` | `boolean` |  |  | 켜고 끄는 스위치 | Skip building the closure index (faster, but closure queries are unavailable). |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `export precedent` { #export-precedent }

Write the viewer's precedent data

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli export precedent <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `to` (위치 인자) | `path` |  | 예 | 자유 입력 (path) | JSON file to write (the viewer's src/precedents/data.json) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `export release` { #export-release }

Build the analysis dataset release (Parquet and CSV tables)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli export release --db <DB> --to <TO> --data-repo <DATA_REPO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--db` | `path` |  | 예 | 자유 입력 (path) | catalog (out/index/lawlean.duckdb) |
| `--to` | `path` |  | 예 | 자유 입력 (path) | new bundle directory |
| `--data-repo` | `path` |  | 예 | `workspace_repos`에서 | lawlean-data checkout (LICENSE, CITATION.cff) |
| `--name` | `string` |  |  | 자유 입력 (text) | release name (default: the directory name) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `export split` { #export-split }

Split one export tree into a data tree and a Lean tree

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli export split <TREE> --to <TO> --lean-to <LEAN_TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `tree` (위치 인자) | `path` |  | 예 | 자유 입력 (path) | single export tree |
| `--to` | `path` |  | 예 | 자유 입력 (path) | data tree to write |
| `--lean-to` | `path` |  | 예 | `workspace_repos`에서 | Lean tree to write |
| `--plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | status lines instead of the progress screen |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
