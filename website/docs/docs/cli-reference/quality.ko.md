# 품질 (quality)

답과 참조의 점검.

| 명령 | 요약 |
|---|---|
| [`check`](#quality-check) | 파이썬과 Lean의 결함 점검 |
| [`check-pins`](#quality-check-pins) | 모든 말뭉치가 고정 커밋에 있는지 점검 |
| [`coverage`](#quality-coverage) | 원문에서 IR로의 범위 점검 (누락 확인과 앵커) |
| [`grounding`](#quality-grounding) | sym 답의 모든 술어가 원문에 근거하는지 점검 |
| [`linkcheck`](#quality-linkcheck) | 마크다운 파일의 상대 링크와 제목 앵커 점검 |
| [`rule-checks`](#quality-rule-checks) | IR 없이 하는 규칙 점검 (인용 문구, 삭제된 조문을 가리키는 벌칙, R3 간주) |
| [`spdx`](#quality-spdx) | 추적 중인 모든 소스 파일의 SPDX 라이선스 머리말 점검 또는 추가 |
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
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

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
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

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
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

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
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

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
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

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
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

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
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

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
| `--verbose -v` (공통) | `string` | `0` |  | 자유 입력 (text) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
