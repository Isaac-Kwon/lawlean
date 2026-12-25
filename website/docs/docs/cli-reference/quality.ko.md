# 품질 (quality)

답과 참조의 점검.

| 명령 | 요약 |
|---|---|
| [`check`](#quality-check) | 파이썬과 Lean의 결함 점검 |
| [`check-pins`](#quality-check-pins) | 모든 말뭉치가 고정 커밋에 있는지 점검 |
| [`coverage`](#quality-coverage) | 원문에서 IR로의 범위 점검 (누락 확인과 앵커) |
| [`grounding`](#quality-grounding) | sym 답의 모든 술어가 원문에 근거하는지 점검 |
| [`ir-accounting`](#quality-ir-accounting) | sym 실행의 조문에서 모든 당위 어미가 규범이나 skip 슬롯 하나에만 쓰였는지 점검합니다(검토 후보, 모델 호출 없음). |
| [`ir-gate`](#quality-ir-gate) | sym 실행의 규범을 주석 라벨과 대조해 다시 돌릴 단위를 이유와 함께 냅니다(초안 읽기 표, 모델 호출 없음). |
| [`linkcheck`](#quality-linkcheck) | 마크다운 파일의 상대 링크와 제목 앵커 점검 |
| [`parse-vs-official`](#quality-parse-vs-official) | 고정 말뭉치의 조·항·호·목 분할을 같은 MST의 law.go.kr 본문과 단위별로 비교 (I1) |
| [`rule-checks`](#quality-rule-checks) | IR 없이 하는 규칙 점검 (인용 문구, 삭제된 조문을 가리키는 벌칙, R3 간주) |
| [`spdx`](#quality-spdx) | 추적 중인 모든 소스 파일의 SPDX 라이선스 머리말 점검 또는 추가 |
| [`transdefects-check`](#quality-transdefects-check) | 번역 결함 점검: 발견 사항만 보고함 (XK17) |
| [`transdefects-sample`](#quality-transdefects-sample) | 검토용으로 번역 결함 발견 사항의 표본을 시드로 뽑음 (XK17) |
| [`unit-hashes`](#quality-unit-hashes) | 단위 본문 해시가 law.go.kr 본문과 일치하는지 확인 (I2) |
| [`unit-headings`](#quality-unit-headings) | 다음 조문·항의 표제가 본문 안에 들어 있는 단위 목록 (XK19, 평문 출력) |
| [`verify-refs`](#quality-verify-refs) | 그래프의 조문 참조 점검 (검토 후보) |

### `quality check` { #quality-check }

파이썬과 Lean의 결함 점검

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `lean`

<a href="../command-flow/#quality.check">명령 흐름</a>

파이썬과 Lean의 결함 점검. 쓰는 산출물: `check_report`.

**예시**

```bash
lawlean-cli quality check
lawlean-cli quality check --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cmd` | `string` | `check` |  | 다음 중 하나 `check`, `lean`, `all` | `check`: 파이썬 검사, `lean`: Lean 파일 컴파일, `all`: 둘 다. |
| `--laws` | `string` |  |  | `laws`에서 | 작업할 법령 uid. 쉼표로 구분. |
| `--today` | `string` |  |  | 자유 입력 (date) | 오늘로 삼을 날짜. YYYY-MM-DD 형식 (기본: 말뭉치 고정일). |
| `--examples` | `integer` |  |  | 자유 입력 (number) | 발견 사항마다 남기는 예시 행 수. |
| `--jobs` | `integer` |  |  | 자유 입력 (number) | 병렬 프로세스 수. |
| `--timeout` | `integer` |  |  | 자유 입력 (number) | 한 단계를 포기하기까지의 시간(초). |
| `--transdefects` | `boolean` |  |  | 켜고 끄는 스위치 | 번역 결함 층(`TD1`-`TD6`, `TV1`-`TV3`)도 sym 문서에 대해 돌립니다(기본 꺼짐, 다른 출력은 그대로). |
| `--td-gate` | `string` |  |  | 자유 입력 (text) | 실행을 실패로 만드는 번역 결함 종류의 쉼표 목록(기본값은 없음, `TD6`은 보고만 하므로 거부). |
| `--aux` | `string` |  |  | 자유 입력 (text) | 입력에 없을 때 쓸 legal/cc_decisions.jsonl과 temporal/drift.csv가 든 디렉터리입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality check-pins` { #quality-check-pins }

모든 말뭉치가 고정 커밋에 있는지 점검

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.check-pins">명령 흐름</a>

**예시**

```bash
lawlean-cli quality check-pins
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--lock` | `path` |  |  | 자유 입력 (path) | 말뭉치 잠금 파일 경로 (기본: corpus.lock.json). |
| `--data` | `path` |  |  | `data_dirs`에서 | 말뭉치가 있는 데이터 디렉터리 (기본: 작업 공간의 data 폴더). |
| `--tree` | `boolean` | `false` |  | 켜고 끄는 스위치 | `git status`가 깨끗해야 한다는 조건도 확인합니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality coverage` { #quality-coverage }

원문에서 IR로의 범위 점검 (누락 확인과 앵커)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#quality.coverage">명령 흐름</a>

원문에서 IR로의 범위 점검 (누락 확인과 앵커). 앞선 실행의 산출물을 읽습니다: `laws`, `parsed_docs`, `sym_answers` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `coverage_report`.

**예시**

```bash
lawlean-cli quality coverage
lawlean-cli quality coverage --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` | `string` |  |  | `laws`에서 | 작업할 법령 uid. 쉼표로 구분. |
| `--workers` (공통) | `integer` |  |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--mismatches` | `string` |  |  | 자유 입력 (text) | 복구 실행의 mismatches.tsv입니다(기본값은 sym 실행 옆). |
| `--compare` | `string` |  |  | 자유 입력 (text) | lawlean-ml gate 실행의 answers.jsonl입니다. m52_comparison.md도 함께 씁니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality grounding` { #quality-grounding }

sym 답의 모든 술어가 원문에 근거하는지 점검

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.grounding">명령 흐름</a>

**예시**

```bash
lawlean-cli quality grounding --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | 입력을 읽을 실행 (또는 실행 디렉터리). |
| `--out` | `path` |  |  | 자유 입력 (path) | 01–02단계 산출물 (기본: --run의 두 단계 위에 units.jsonl이 있으면 그곳, 없으면 <workspace>/lawlean/out) |
| `--glossary` | `path` |  |  | 자유 입력 (path) | 인정된 용어집 파일. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality ir-accounting` { #quality-ir-accounting }

sym 실행의 조문에서 모든 당위 어미가 규범이나 skip 슬롯 하나에만 쓰였는지 점검합니다(검토 후보, 모델 호출 없음).

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.ir-accounting">명령 흐름</a>

**예시**

```bash
lawlean-cli quality ir-accounting --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` | `string` |  | 예 | `sym_runs`에서 | 조문의 당위 어미를 점검할 sym 실행 디렉터리(answers.jsonl). |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 말뭉치를 파싱하는 프로세스 수. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality ir-gate` { #quality-ir-gate }

sym 실행의 규범을 주석 라벨과 대조해 다시 돌릴 단위를 이유와 함께 냅니다(초안 읽기 표, 모델 호출 없음).

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.ir-gate">명령 흐름</a>

**예시**

```bash
lawlean-cli quality ir-gate --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` | `string` |  | 예 | `sym_runs`에서 | 라벨과 규범을 대조할 sym 실행 디렉터리(answers.jsonl). |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 말뭉치를 파싱하는 프로세스 수. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--store` | `string` |  |  | 자유 입력 (text) | 주석 저장소: annot_import 실행 디렉터리 또는 records.jsonl(기본: 가장 최근 실행). |
| `--table` | `path` |  |  | 자유 입력 (path) | 읽기 표를 지정합니다(기본값 vocab/readings.tsv). |
| `--drafts` | `boolean` | `false` |  | 켜고 끄는 스위치 | 읽기 표의 초안 행도 사용합니다(확정된 행은 이 옵션이 필요 없습니다). |
| `--actors` | `path` |  |  | 자유 입력 (path) | 수범자 비교에 쓰는 행위자 표를 지정합니다. |
| `--codes` | `string` | `K1,P1,U1,F1,B1,N1,N2` |  | 자유 입력 (text) | 단위를 재실행 목록에 올리는 충돌 코드(기본: 전부). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality linkcheck` { #quality-linkcheck }

마크다운 파일의 상대 링크와 제목 앵커 점검

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.linkcheck">명령 흐름</a>

**예시**

```bash
lawlean-cli quality linkcheck
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `paths` (위치 인자) (반복 가능) | `string` |  |  | 자유 입력 (path) | 점검할 마크다운 파일 또는 디렉터리. |
| `--all` | `boolean` | `false` |  | 켜고 끄는 스위치 | website/ 포함 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality parse-vs-official` { #quality-parse-vs-official }

고정 말뭉치의 조·항·호·목 분할을 같은 MST의 law.go.kr 본문과 단위별로 비교 (I1)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#quality.parse-vs-official">명령 흐름</a>

고정 말뭉치의 조·항·호·목 분할을 같은 MST의 law.go.kr 본문과 단위별로 비교 (I1). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli quality parse-vs-official
lawlean-cli quality parse-vs-official --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality rule-checks` { #quality-rule-checks }

IR 없이 하는 규칙 점검 (인용 문구, 삭제된 조문을 가리키는 벌칙, R3 간주)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#quality.rule-checks">명령 흐름</a>

IR 없이 하는 규칙 점검 (인용 문구, 삭제된 조문을 가리키는 벌칙, R3 간주). 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `parsed_docs`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `rule_checks`.

**예시**

```bash
lawlean-cli quality rule-checks
lawlean-cli quality rule-checks --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sanctions` | `string` |  |  | `runs`에서 | 벌칙 기록을 점검할 extract_rules 실행 (또는 sanctions.jsonl 경로). 비우면 벌칙 점검을 건너뜁니다. |
| `--judgements` | `string` |  |  | 자유 입력 (text) | 30행 표본에 대한 수작업 판정이 든 JSON 파일. 해시는 실행에 기록됩니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality spdx` { #quality-spdx }

추적 중인 모든 소스 파일의 SPDX 라이선스 머리말 점검 또는 추가

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.spdx">명령 흐름</a>

**예시**

```bash
lawlean-cli quality spdx
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--check` | `boolean` | `false` |  | 켜고 끄는 스위치 | 머리말이 없는 파일을 보고합니다. 하나라도 있으면 종료 코드 1로 끝냅니다. |
| `--write` | `boolean` | `false` |  | 켜고 끄는 스위치 | 머리말이 없는 파일에 머리말을 추가합니다. |
| `--list-excluded` | `boolean` | `false` |  | 켜고 끄는 스위치 | 건너뛴 파일도 이유와 함께 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality transdefects-check` { #quality-transdefects-check }

번역 결함 점검: 발견 사항만 보고함 (XK17)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.transdefects-check">명령 흐름</a>

**예시**

```bash
lawlean-cli quality transdefects-check --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 번역 결함 점검: 읽을 sym 실행. |
| `--gate` | `string` |  |  | `runs`에서 | 점검을 실패로 만드는 결함 종류의 쉼표 목록(기본값은 없음, TD6은 포함하지 않음). |
| `--labels` | `string` |  |  | 자유 입력 (path) | 주석 저장소(annot_import 실행 또는 records.jsonl): TD6 이 라벨 절의 읽기로 극성을 판단합니다. |
| `--drafts` | `boolean` | `false` |  | 켜고 끄는 스위치 | `--labels` 와 함께: 읽기 표의 초안 행에 있는 읽기도 사용합니다. |
| `--table` | `string` |  |  | 자유 입력 (text) | `--labels` 와 함께: 읽기 표(기본 vocab/readings.tsv). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality transdefects-sample` { #quality-transdefects-sample }

검토용으로 번역 결함 발견 사항의 표본을 시드로 뽑음 (XK17)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.transdefects-sample">명령 흐름</a>

**예시**

```bash
lawlean-cli quality transdefects-sample
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--n` | `integer` | `50` |  | 자유 입력 (number) | 표본으로 뽑을 발견 사항의 수. |
| `--seed` (공통) | `integer` | `0` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality unit-hashes` { #quality-unit-hashes }

단위 본문 해시가 law.go.kr 본문과 일치하는지 확인 (I2)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#quality.unit-hashes">명령 흐름</a>

단위 본문 해시가 law.go.kr 본문과 일치하는지 확인 (I2). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli quality unit-hashes
lawlean-cli quality unit-hashes --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality unit-headings` { #quality-unit-headings }

다음 조문·항의 표제가 본문 안에 들어 있는 단위 목록 (XK19, 평문 출력)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.unit-headings">명령 흐름</a>

**예시**

```bash
lawlean-cli quality unit-headings --units <UNITS>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--units` | `path` |  | 예 | `runs`에서 | enumerate 단계의 units.jsonl(읽기 전용). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `quality verify-refs` { #quality-verify-refs }

그래프의 조문 참조 점검 (검토 후보)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#quality.verify-refs">명령 흐름</a>

**예시**

```bash
lawlean-cli quality verify-refs --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | 02단계 실행 디렉터리 |
| `--cache` | `path` |  |  | 자유 입력 (path) | law.go.kr 응답을 캐시해 둔 디렉터리. |
| `--network` | `path` |  |  | `runs`에서 | 캐시에서 다시 만드는 대신 이 lawgo-network 실행을 씁니다 |
| `--out` (공통) | `path` |  |  | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--workers` (공통) | `integer` | `4` |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--seed` (공통) | `integer` | `0` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--broken-csv` | `path` |  |  | 자유 입력 (path) | 짝이 되는 03 실행의 analysis/broken_refs.csv: 등급별 정밀도를 더합니다 |
| `--snapshot` | `path` |  |  | 자유 입력 (path) | 이 목록에 적힌 캐시 파일만 읽습니다 (기본: 그래프에 lawgo_snapshot.jsonl이 있으면 그것) |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
