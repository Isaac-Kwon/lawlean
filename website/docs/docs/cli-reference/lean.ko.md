# Lean (lean)

Lean 생성, 컴파일, 검증.

| 명령 | 요약 |
|---|---|
| [`backtranslate`](#lean-backtranslate) | Lean을 템플릿으로 다시 평이한 한국어로 |
| [`check`](#lean-check) | Lean 초안을 모아 컴파일 |
| [`civil-minor-table`](#lean-civil-minor-table) | 미성년자의 법률행위와 취소를 다룬 Lean 모형의 결정표 (민법) |
| [`emit`](#lean-emit) | sym 문서에서 기호 그룹 하나의 Lean 버전 둘 만들기 |
| [`gold-to-lean`](#lean-gold-to-lean) | IR에서 Lean으로의 결정적 변환 (모델 없음) |
| [`mutants`](#lean-mutants) | sym 문서를 변이시켜 Lean이 변이본을 거부하는지 확인 |
| [`pipa-build`](#lean-pipa-build) | 손으로 쓴 IR로 개인정보 보호법(PIPA) 형식화 만들기 |
| [`sym-lean-batch`](#lean-sym-lean-batch) | 채택된 sym 답을 법령 그룹별 Lean으로 바꿔 컴파일 |
| [`to-korean`](#lean-to-korean) | Lean 파일을 규범별 또는 선언별로 한국어로 읽기 (모델 없음) |
| [`validate`](#lean-validate) | Lean 검증 모음 실행 |

### `lean backtranslate` { #lean-backtranslate }

Lean을 템플릿으로 다시 평이한 한국어로

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#lean.backtranslate">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_UNITS`

**예시**

```bash
lawlean-cli lean backtranslate --lean <LEAN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--lean` (반복 가능) | `string` |  | 예 | 자유 입력 (text); `@파일` 가능 | 읽을 Lean 파일 또는 디렉터리. |
| `--conversion` | `string` |  |  | 자유 입력 (path) | pure.lean 입력의 conversion.json |
| `--out` | `string` |  |  | 자유 입력 (path) | 실행 디렉터리 (기본: out/runs/<run_id>) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `lean check` { #lean-check }

Lean 초안을 모아 컴파일

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

<a href="../command-flow/#lean.check">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli lean check --out <OUT> --lean-root <LEAN_ROOT> --law <LAW>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` (공통) | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--lean-root` | `path` |  | 예 | `lean_dirs`에서 | Lean 프로젝트의 루트 디렉터리. |
| `--law` (반복 가능) (공통) | `string` |  | 예 | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `lean civil-minor-table` { #lean-civil-minor-table }

미성년자의 법률행위와 취소를 다룬 Lean 모형의 결정표 (민법)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

<a href="../command-flow/#lean.civil-minor-table">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli lean civil-minor-table
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  |  | 자유 입력 (path) | 실행 디렉터리들이 있는 디렉터리 |
| `--corpus` | `path` |  |  | 자유 입력 (path) | 고정 커밋의 legalize-kr 체크아웃 (읽기 전용) |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `lean emit` { #lean-emit }

sym 문서에서 기호 그룹 하나의 Lean 버전 둘 만들기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#lean.emit">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli lean emit --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` (반복 가능) | `string` |  | 예 | `sym_runs`에서; `@파일` 가능 | sym 문서. 기호 그룹마다 하나 |
| `--out` | `string` |  |  | 자유 입력 (path) | 실행 디렉터리 (기본: out/runs/<run_id>) |
| `--autofix` | `boolean` | `false` |  | 켜고 끄는 스위치 | 작은 Lean 오류를 자동으로 고치고 고친 내용을 각각 알립니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `lean gold-to-lean` { #lean-gold-to-lean }

IR에서 Lean으로의 결정적 변환 (모델 없음)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#lean.gold-to-lean">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli lean gold-to-lean
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--gold` | `string` | `gold/ir.jsonl` |  | 자유 입력 (path) | 견줄 정답 파일. |
| `--keys` | `string` |  |  | 자유 입력 (text) | 쉼표로 구분한 조문 키 (없으면 전부) |
| `--out` | `string` |  |  | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--ns` | `string` | `Lawlean.GoldMap` |  | 자유 입력 (text) | 생성되는 선언에 쓸 Lean 네임스페이스. |
| `--stats` | `boolean` | `false` |  | 켜고 끄는 스위치 | 통계를 출력하고 아무것도 쓰지 않습니다. |
| `--raw` | `string` |  |  | 자유 입력 (path) | 정답 대신 쓰는 bench/04 출력 jsonl ({key, result}) |
| `--sym` | `string` |  |  | `sym_runs`에서 | 정답 IR 대신 쓰는 심볼릭 IR 파일 (sym/SPEC.md): 공유되는 유형 있는 술어 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `lean mutants` { #lean-mutants }

sym 문서를 변이시켜 Lean이 변이본을 거부하는지 확인

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

<a href="../command-flow/#lean.mutants">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli lean mutants --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` (반복 가능) | `string` |  | 예 | `sym_runs`에서; `@파일` 가능 | sym(심볼릭 IR) 답이 든 실행 또는 디렉터리. |
| `--limit` | `integer` | `30` |  | 자유 입력 (number) | 법령당 변이 수 |
| `--jobs -j` | `integer` | `4` |  | 자유 입력 (number) | 병렬 프로세스 수. |
| `--out` | `string` |  |  | 자유 입력 (path) | 실행 디렉터리 (기본: out/runs/<run_id>) |
| `--autofix` | `boolean` | `false` |  | 켜고 끄는 스위치 | 배치 문서: 기계적 수정을 적용해 내보냅니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `lean pipa-build` { #lean-pipa-build }

손으로 쓴 IR로 개인정보 보호법(PIPA) 형식화 만들기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#lean.pipa-build">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli lean pipa-build
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--check` | `boolean` | `false` |  | 켜고 끄는 스위치 | 쓰지 않습니다. 산출물이 오래되었거나 범위가 덜 채워졌으면 실패로 처리합니다 |
| `--stats` | `boolean` | `false` |  | 켜고 끄는 스위치 | 통계를 출력하고 아무것도 쓰지 않습니다. |
| `--src` | `path` |  |  | 자유 입력 (path) | .pipa 파일 디렉터리 (기본: pipa/src) |
| `--dry` | `boolean` | `false` |  | 켜고 끄는 스위치 | 검증만: 쓰지 않고 오류와 범위를 보고합니다 |
| `--range` | `string` |  |  | 자유 입력 (text) | 이 조문들의 설명되지 않은 단위만 보고합니다. 예: A7-A14_2 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `lean sym-lean-batch` { #lean-sym-lean-batch }

채택된 sym 답을 법령 그룹별 Lean으로 바꿔 컴파일

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

<a href="../command-flow/#lean.sym-lean-batch">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli lean sym-lean-batch <CMD> --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `cmd` (위치 인자) | `string` |  | 예 | 다음 중 하나 `gen`, `compile`, `report`, `doc` | 실행할 동작. 선택지에 이 명령의 동작이 모두 나옵니다. |
| `--law` (공통) | `string` |  |  | `laws`에서 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--run` | `path` |  | 예 | `runs`에서 | 입력을 읽을 실행 (또는 실행 디렉터리). |
| `--sym` | `path` |  |  | `sym_runs`에서 | sym(심볼릭 IR) 답이 든 실행 또는 디렉터리. |
| `--out` (공통) | `path` |  |  | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--lean-dir` | `path` |  |  | `lean_dirs`에서 | 빌드된 Lean 파일이 있는 디렉터리. |
| `--jobs -j` | `integer` | `10` |  | 자유 입력 (number) | 병렬 프로세스 수. |
| `--timeout` | `integer` | `1800` |  | 자유 입력 (number) | 한 단계를 포기하기까지의 시간(초). |
| `--sample` | `integer` | `0` |  | 자유 입력 (number) | 전체 대신 이 크기의 무작위 표본을 씁니다. |
| `--seed` (공통) | `integer` | `1` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `lean to-korean` { #lean-to-korean }

Lean 파일을 규범별 또는 선언별로 한국어로 읽기 (모델 없음)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#lean.to-korean">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`, `LAWLEAN_UNITS`

**예시**

```bash
lawlean-cli lean to-korean
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--lean` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | 한국어로 읽을 Lean 파일. 규범이나 선언마다 한국어 읽기를 만듭니다. --law로 대신할 수 있습니다. |
| `--law` | `string` |  |  | `laws`에서 | lean/Lawlean 아래에서 읽을 Lean 파일의 법령 uid (예: L011357). |
| `--conversion` | `string` |  |  | 자유 입력 (path) | pure.lean 입력의 conversion.json. ASCII 식별자를 법령의 용어로 되돌립니다. |
| `--lexicon` | `string` |  |  | 자유 입력 (path) | {술어 이름: 한국어 낱말} 형태의 JSON 객체. 읽기에 Lean 이름 대신 이 낱말을 씁니다. |
| `--mode` | `string` | `declarations` |  | 다음 중 하나 `norms`, `declarations` | `declarations`(기본)는 선언마다 원문, Lean 이름, 읽기를 보여 줍니다. `norms`는 규범별로 재현율을 함께 보여 줍니다(LAWLEAN_UNITS 필요). |
| `--format` | `string` | `md` |  | 다음 중 하나 `md`, `jsonl`, `tsv` | 출력 형식: `md`(기본), `jsonl`, `tsv`. |
| `--out` | `string` |  |  | 자유 입력 (path) | 읽기 결과와 manifest.json을 쓸 실행 디렉터리 (기본값 out/runs/<run_id>). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `lean validate` { #lean-validate }

Lean 검증 모음 실행

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

<a href="../command-flow/#lean.validate">명령 흐름</a>

환경 변수: `LAWLEAN_CC_STATUS`, `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli lean validate
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--timeout` | `integer` | `600` |  | 자유 입력 (number) | Lean 호출 하나당 제한 시간(초) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
