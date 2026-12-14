# 내보내기 (export)

데이터 공개: 내보내기 트리, 릴리스 묶음, 질의 카탈로그.

| 명령 | 요약 |
|---|---|
| [`analyses`](#export-analyses) | 지도, 구문 분석 분석 결과, 독자용 분석 결과를 데이터 트리(analyses/)로 내보내기 |
| [`data`](#export-data) | 실행 결과를 lawlean-data 트리로 내보내기 |
| [`index`](#export-index) | 채택된 실행으로 질의 카탈로그(통계, 본문 검색) 만들기 |
| [`precedent`](#export-precedent) | 뷰어용 판례 데이터 쓰기 |
| [`release`](#export-release) | 분석 데이터셋 릴리스(Parquet, CSV 표) 만들기 |
| [`split`](#export-split) | 내보내기 트리 하나를 데이터 트리와 Lean 트리로 나누기 |

### `export analyses` { #export-analyses }

지도, 구문 분석 분석 결과, 독자용 분석 결과를 데이터 트리(analyses/)로 내보내기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.analyses">명령 흐름</a>

환경 변수: `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli export analyses --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--to` | `path` |  | 예 | 자유 입력 (path) | lawlean-data 체크아웃 |
| `--run` (반복 가능) | `string` |  |  | `runs`에서; `@파일` 가능 | 단계의 실행을 직접 지정합니다. 형식은 `STAGE=RUN_ID`입니다 |
| `--out-root` | `path` |  |  | 자유 입력 (path) | 실행 id를 찾는 디렉터리 |
| `--workers` | `integer` | `0` |  | 자유 입력 (number) | 독자용 파일을 처리하는 프로세스 수 (기본값은 모든 코어) |
| `--allow-dirty` | `boolean` | `false` |  | 켜고 끄는 스위치 | 커밋하지 않은 코드로도 내보냅니다 (매니페스트에 기록됩니다) |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄로 출력합니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export data` { #export-data }

실행 결과를 lawlean-data 트리로 내보내기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.data">명령 흐름</a>

환경 변수: `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli export data --run <RUN> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` (반복 가능) | `string` |  | 예 | `runs`에서; `@파일` 가능 | 입력 실행 (반복 가능. 나중 것이 우선) |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 내보내기 트리 (lawlean-data 체크아웃) |
| `--lean-to` | `path` |  |  | `workspace_repos`에서 | Lean 파일을 별도 트리(lawlean-lean 체크아웃)에 씁니다 |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 법령 uid (반복하거나 쉼표로 구분) |
| `--out-root` | `path` |  |  | 자유 입력 (path) | 실행 ID를 찾아볼 위치 |
| `--sym-units` | `path` |  |  | 자유 입력 (path) | sym 실행을 만든 units.jsonl. 본문 해시가 다른 조문은 제외됩니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export index` { #export-index }

채택된 실행으로 질의 카탈로그(통계, 본문 검색) 만들기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#export.index">명령 흐름</a>

채택된 실행으로 질의 카탈로그(통계, 본문 검색) 만들기. 쓰는 산출물: `catalog_report`.

환경 변수: `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli export index
lawlean-cli export index --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--no-closure` | `boolean` |  |  | 켜고 끄는 스위치 | 폐포 색인 만들기를 건너뜁니다 (빠르지만 폐포 질의를 쓸 수 없습니다). |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export precedent` { #export-precedent }

뷰어용 판례 데이터 쓰기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.precedent">명령 흐름</a>

환경 변수: `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli export precedent <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `to` (위치 인자) | `path` |  | 예 | 자유 입력 (path) | 쓸 JSON 파일 (뷰어의 src/precedents/data.json) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export release` { #export-release }

분석 데이터셋 릴리스(Parquet, CSV 표) 만들기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.release">명령 흐름</a>

환경 변수: `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli export release --db <DB> --to <TO> --data-repo <DATA_REPO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--db` | `path` |  | 예 | 자유 입력 (path) | 카탈로그 (out/index/lawlean.duckdb) |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 새 묶음 디렉터리 |
| `--data-repo` | `path` |  | 예 | `workspace_repos`에서 | lawlean-data 체크아웃 (LICENSE, CITATION.cff) |
| `--name` | `string` |  |  | 자유 입력 (text) | 릴리스 이름 (기본: 디렉터리 이름) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export split` { #export-split }

내보내기 트리 하나를 데이터 트리와 Lean 트리로 나누기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.split">명령 흐름</a>

환경 변수: `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli export split <TREE> --to <TO> --lean-to <LEAN_TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `tree` (위치 인자) | `path` |  | 예 | 자유 입력 (path) | 내보내기 트리 하나 |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 쓸 데이터 트리 |
| `--lean-to` | `path` |  | 예 | `workspace_repos`에서 | 쓸 Lean 트리 |
| `--plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 진행 화면 대신 상태 줄로 출력합니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
