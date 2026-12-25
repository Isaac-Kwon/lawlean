# 내보내기 (export)

데이터 공개: 내보내기 트리, 릴리스 묶음, 질의 카탈로그.

| 명령 | 요약 |
|---|---|
| [`analyses`](#export-analyses) | 지도, 구문 분석 분석 결과, 독자용 분석 결과를 데이터 트리(analyses/)로 내보내기 |
| [`data`](#export-data) | 실행 결과를 lawlean-data 트리로 내보내기 |
| [`index`](#export-index) | 채택된 실행으로 질의 카탈로그(통계, 본문 검색) 만들기 |
| [`interp-index`](#export-interp-index) | 법령과 생산자 갈래마다 단계 색인(실행, 모델, 날짜, 파일 해시와 크기, 이전 단계와의 차이)을 쓰고, 범위 밖 실행의 참조와 갈래를 정하지 못한 실행을 함께 냄 |
| [`interp-measure`](#export-interp-measure) | 법령별 해석 산출물을 생산자 갈래(하네스, 배치, 하이쿠, 자유 변환)와 단계마다 크기로 재고, `sha256` 중복 제거 전후와 가장 큰 파일, 법령별로 나눌 파일을 보임 |
| [`interp-scan`](#export-interp-scan) | 이미 만든 해석 내보내기 디렉터리에 로컬 절대 경로, 호스트 이름, 전자우편, IP 주소가 있는지 검사하고, 있으면 파일, 줄, 종류를 보이며 종료 코드 3으로 끝남 |
| [`interp-write`](#export-interp-write) | 내보내기 본체를 씀(생산자 갈래별 내용 주소 파일, 연구 구역, 50 MB가 넘는 파일의 법령별 분할과 재조립 검증, 단계 색인). 대상 디렉터리나 새 실행에 쓰며 `--dry-run`은 계획만 세움 |
| [`precedent`](#export-precedent) | 뷰어용 판례 데이터 쓰기 |
| [`release`](#export-release) | 분석 데이터셋 릴리스(Parquet, CSV 표) 만들기 |
| [`split`](#export-split) | 내보내기 트리 하나를 데이터 트리와 Lean 트리로 나누기 |

### `export analyses` { #export-analyses }

지도, 구문 분석 분석 결과, 독자용 분석 결과를 데이터 트리(analyses/)로 내보내기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.analyses">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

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
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export data` { #export-data }

실행 결과를 lawlean-data 트리로 내보내기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.data">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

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
| `--reading-ko` | `boolean` | `false` |  | 켜고 끄는 스위치 | 모든 규범 레코드에 선택 문자열 reading_ko(Lean의 한국어 읽기)를 더합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export index` { #export-index }

채택된 실행으로 질의 카탈로그(통계, 본문 검색) 만들기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#export.index">명령 흐름</a>

채택된 실행으로 질의 카탈로그(통계, 본문 검색) 만들기. 쓰는 산출물: `catalog_report`.

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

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
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export interp-index` { #export-interp-index }

법령과 생산자 갈래마다 단계 색인(실행, 모델, 날짜, 파일 해시와 크기, 이전 단계와의 차이)을 쓰고, 범위 밖 실행의 참조와 갈래를 정하지 못한 실행을 함께 냄

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.interp-index">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_PRIVACY_DENYLIST`, `LAWLEAN_PRIVACY_DENYLIST_FILE`

**예시**

```bash
lawlean-cli export interp-index
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `runs_root` (위치 인자) | `path` |  |  | 자유 입력 (path) | 훑어볼 실행 디렉터리들의 디렉터리 (기본값: 작업 공간의 out/runs). |
| `--map` | `path` |  |  | 자유 입력 (path) | 실행을 생산자 갈래로 나누는 단계 지도 파일 (기본값: 패키지에 든 파일). |
| `--producer-override` | `path` |  |  | 자유 입력 (path) | 단계 지도 위에 덮어 쓸 단계, 실행, 모델 규칙 배치를 담은 JSON 파일 (코드를 고치지 않고 어긋남을 바로잡음). |
| `--complete-only` | `boolean` | `false` |  | 켜고 끄는 스위치 | 매니페스트 상태가 완료가 아닌 실행(진행 중, 실패, 중단)을 건너뜀. |
| `--sym-run-root` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 매니페스트가 없는 옛 `sym_run` 태그 디렉터리들이 있는 곳을 지정합니다. 태그마다 합성한 기록을 붙여 두 번째 원천으로 내보내며 여러 번 쓸 수 있습니다. |
| `--redact-hosts` | `string` |  |  | 자유 입력 (text) | 해시를 계산하기 전에 호스트 자리표시자로 바꿀 호스트나 계정 이름을 쉼표로 구분해 지정합니다(더 많은 이름은 개인정보 금지어 목록 출처에서 읽습니다). |
| `--redact-hosts-file` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 한 줄에 호스트나 계정 이름 하나를 적은 파일(`#`은 주석)을 지정합니다. 여러 번 쓸 수 있습니다. |
| `--redact-root` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 절대 경로를 작업 공간 상대 경로로 바꿀 추가 작업 공간 루트를 지정합니다. 여러 번 쓸 수 있습니다. |
| `--corpus-repo` | `path` |  |  | 자유 입력 (path) | 법전 슬러그마다 법령 식별자를 읽어 올 코퍼스 체크아웃입니다. 색인의 별칭 표와 법령마다 하나인 키를 만드는 데 씁니다. 기본값은 작업공간의 `data/legalize-kr`이고, 없으면 키가 섞이므로 모든 명령이 경고하고 `write`는 실패합니다. |
| `--no-aliases` | `boolean` | `false` |  | 켜고 끄는 스위치 | 코퍼스 체크아웃 없이 실행하는 것을 받아들입니다. 별칭 표가 비고, 한 법령이 식별자와 슬러그 두 키로 나뉘어 담길 수 있습니다. 코퍼스가 없을 때 `write`는 이 옵션이 있어야 실행됩니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 갱신되는 표 대신 한 줄씩 상태를 출력합니다. |
| `--workers` | `integer` | `0` |  | 자유 입력 (number) | 스캔, 가림 처리, 해시, 분할, 블롭 쓰기, 색인 만들기, 사후 검사에 쓰는 프로세스 수 (0 = 8과 CPU 수 중 작은 값, 1 = 프로세스 하나). 값에 관계없이 쓰이는 파일은 같습니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export interp-measure` { #export-interp-measure }

법령별 해석 산출물을 생산자 갈래(하네스, 배치, 하이쿠, 자유 변환)와 단계마다 크기로 재고, `sha256` 중복 제거 전후와 가장 큰 파일, 법령별로 나눌 파일을 보임

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.interp-measure">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_PRIVACY_DENYLIST`, `LAWLEAN_PRIVACY_DENYLIST_FILE`

**예시**

```bash
lawlean-cli export interp-measure
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `runs_root` (위치 인자) | `path` |  |  | 자유 입력 (path) | 훑어볼 실행 디렉터리들의 디렉터리 (기본값: 작업 공간의 out/runs). |
| `--map` | `path` |  |  | 자유 입력 (path) | 실행을 생산자 갈래로 나누는 단계 지도 파일 (기본값: 패키지에 든 파일). |
| `--producer-override` | `path` |  |  | 자유 입력 (path) | 단계 지도 위에 덮어 쓸 단계, 실행, 모델 규칙 배치를 담은 JSON 파일 (코드를 고치지 않고 어긋남을 바로잡음). |
| `--complete-only` | `boolean` | `false` |  | 켜고 끄는 스위치 | 매니페스트 상태가 완료가 아닌 실행(진행 중, 실패, 중단)을 건너뜀. |
| `--sym-run-root` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 매니페스트가 없는 옛 `sym_run` 태그 디렉터리들이 있는 곳을 지정합니다. 태그마다 합성한 기록을 붙여 두 번째 원천으로 내보내며 여러 번 쓸 수 있습니다. |
| `--redact-hosts` | `string` |  |  | 자유 입력 (text) | 해시를 계산하기 전에 호스트 자리표시자로 바꿀 호스트나 계정 이름을 쉼표로 구분해 지정합니다(더 많은 이름은 개인정보 금지어 목록 출처에서 읽습니다). |
| `--redact-hosts-file` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 한 줄에 호스트나 계정 이름 하나를 적은 파일(`#`은 주석)을 지정합니다. 여러 번 쓸 수 있습니다. |
| `--redact-root` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 절대 경로를 작업 공간 상대 경로로 바꿀 추가 작업 공간 루트를 지정합니다. 여러 번 쓸 수 있습니다. |
| `--corpus-repo` | `path` |  |  | 자유 입력 (path) | 법전 슬러그마다 법령 식별자를 읽어 올 코퍼스 체크아웃입니다. 색인의 별칭 표와 법령마다 하나인 키를 만드는 데 씁니다. 기본값은 작업공간의 `data/legalize-kr`이고, 없으면 키가 섞이므로 모든 명령이 경고하고 `write`는 실패합니다. |
| `--no-aliases` | `boolean` | `false` |  | 켜고 끄는 스위치 | 코퍼스 체크아웃 없이 실행하는 것을 받아들입니다. 별칭 표가 비고, 한 법령이 식별자와 슬러그 두 키로 나뉘어 담길 수 있습니다. 코퍼스가 없을 때 `write`는 이 옵션이 있어야 실행됩니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 갱신되는 표 대신 한 줄씩 상태를 출력합니다. |
| `--workers` | `integer` | `0` |  | 자유 입력 (number) | 스캔, 가림 처리, 해시, 분할, 블롭 쓰기, 색인 만들기, 사후 검사에 쓰는 프로세스 수 (0 = 8과 CPU 수 중 작은 값, 1 = 프로세스 하나). 값에 관계없이 쓰이는 파일은 같습니다. |
| `--json` | `boolean` | `false` |  | 켜고 끄는 스위치 | 보고서를 글 대신 JSON으로 출력. |
| `--top` | `integer` | `15` |  | 자유 입력 (number) | 나열할 가장 큰 파일의 수. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export interp-scan` { #export-interp-scan }

이미 만든 해석 내보내기 디렉터리에 로컬 절대 경로, 호스트 이름, 전자우편, IP 주소가 있는지 검사하고, 있으면 파일, 줄, 종류를 보이며 종료 코드 3으로 끝남

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.interp-scan">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_PRIVACY_DENYLIST`, `LAWLEAN_PRIVACY_DENYLIST_FILE`

**예시**

```bash
lawlean-cli export interp-scan <TREE>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `tree` (위치 인자) | `path` |  | 예 | 자유 입력 (path) | 검사할 내보내기 디렉터리를 지정합니다. |
| `--redact-hosts` | `string` |  |  | 자유 입력 (text) | 해시를 계산하기 전에 호스트 자리표시자로 바꿀 호스트나 계정 이름을 쉼표로 구분해 지정합니다(더 많은 이름은 개인정보 금지어 목록 출처에서 읽습니다). |
| `--redact-hosts-file` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 한 줄에 호스트나 계정 이름 하나를 적은 파일(`#`은 주석)을 지정합니다. 여러 번 쓸 수 있습니다. |
| `--json` | `boolean` | `false` |  | 켜고 끄는 스위치 | 보고서를 글 대신 JSON으로 출력. |
| `--workers` | `integer` | `0` |  | 자유 입력 (number) | 스캔, 가림 처리, 해시, 분할, 블롭 쓰기, 색인 만들기, 사후 검사에 쓰는 프로세스 수 (0 = 8과 CPU 수 중 작은 값, 1 = 프로세스 하나). 값에 관계없이 쓰이는 파일은 같습니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export interp-write` { #export-interp-write }

내보내기 본체를 씀(생산자 갈래별 내용 주소 파일, 연구 구역, 50 MB가 넘는 파일의 법령별 분할과 재조립 검증, 단계 색인). 대상 디렉터리나 새 실행에 쓰며 `--dry-run`은 계획만 세움

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.interp-write">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_PRIVACY_DENYLIST`, `LAWLEAN_PRIVACY_DENYLIST_FILE`

**예시**

```bash
lawlean-cli export interp-write
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `runs_root` (위치 인자) | `path` |  |  | 자유 입력 (path) | 훑어볼 실행 디렉터리들의 디렉터리 (기본값: 작업 공간의 out/runs). |
| `--map` | `path` |  |  | 자유 입력 (path) | 실행을 생산자 갈래로 나누는 단계 지도 파일 (기본값: 패키지에 든 파일). |
| `--producer-override` | `path` |  |  | 자유 입력 (path) | 단계 지도 위에 덮어 쓸 단계, 실행, 모델 규칙 배치를 담은 JSON 파일 (코드를 고치지 않고 어긋남을 바로잡음). |
| `--complete-only` | `boolean` | `false` |  | 켜고 끄는 스위치 | 매니페스트 상태가 완료가 아닌 실행(진행 중, 실패, 중단)을 건너뜀. |
| `--dest` | `path` |  |  | 자유 입력 (path) | 내보내기를 쓸 디렉터리 (기본값: 새 내보내기 실행 디렉터리, 허용하지 않으면 lawlean-data에는 쓰지 않음). |
| `--dry-run` | `boolean` | `false` |  | 켜고 끄는 스위치 | 내보내기를 계획해 개수만 출력하고 아무것도 쓰지 않음. |
| `--split-bytes` | `integer` |  |  | 자유 입력 (number) | 이 바이트 수를 넘는 파일을 법령별로 나눔 (기본값: 단계 지도의 50 MB). |
| `--allow-data-repo` | `boolean` | `false` |  | 켜고 끄는 스위치 | 경로에 lawlean-data가 든 대상 디렉터리를 허용함. |
| `--sym-run-root` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 매니페스트가 없는 옛 `sym_run` 태그 디렉터리들이 있는 곳을 지정합니다. 태그마다 합성한 기록을 붙여 두 번째 원천으로 내보내며 여러 번 쓸 수 있습니다. |
| `--redact-hosts` | `string` |  |  | 자유 입력 (text) | 해시를 계산하기 전에 호스트 자리표시자로 바꿀 호스트나 계정 이름을 쉼표로 구분해 지정합니다(더 많은 이름은 개인정보 금지어 목록 출처에서 읽습니다). |
| `--redact-hosts-file` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 한 줄에 호스트나 계정 이름 하나를 적은 파일(`#`은 주석)을 지정합니다. 여러 번 쓸 수 있습니다. |
| `--redact-root` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 절대 경로를 작업 공간 상대 경로로 바꿀 추가 작업 공간 루트를 지정합니다. 여러 번 쓸 수 있습니다. |
| `--corpus-repo` | `path` |  |  | 자유 입력 (path) | 법전 슬러그마다 법령 식별자를 읽어 올 코퍼스 체크아웃입니다. 색인의 별칭 표와 법령마다 하나인 키를 만드는 데 씁니다. 기본값은 작업공간의 `data/legalize-kr`이고, 없으면 키가 섞이므로 모든 명령이 경고하고 `write`는 실패합니다. |
| `--no-aliases` | `boolean` | `false` |  | 켜고 끄는 스위치 | 코퍼스 체크아웃 없이 실행하는 것을 받아들입니다. 별칭 표가 비고, 한 법령이 식별자와 슬러그 두 키로 나뉘어 담길 수 있습니다. 코퍼스가 없을 때 `write`는 이 옵션이 있어야 실행됩니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 갱신되는 표 대신 한 줄씩 상태를 출력합니다. |
| `--workers` | `integer` | `0` |  | 자유 입력 (number) | 스캔, 가림 처리, 해시, 분할, 블롭 쓰기, 색인 만들기, 사후 검사에 쓰는 프로세스 수 (0 = 8과 CPU 수 중 작은 값, 1 = 프로세스 하나). 값에 관계없이 쓰이는 파일은 같습니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export precedent` { #export-precedent }

뷰어용 판례 데이터 쓰기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.precedent">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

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
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export release` { #export-release }

분석 데이터셋 릴리스(Parquet, CSV 표) 만들기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.release">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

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
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `export split` { #export-split }

내보내기 트리 하나를 데이터 트리와 Lean 트리로 나누기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#export.split">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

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
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
