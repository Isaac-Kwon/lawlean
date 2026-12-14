# ML (ml)

lawlean-ml의 전용 모델 (선택 설치 패키지).

| 명령 | 요약 |
|---|---|
| [`baselines`](#ml-baselines) | lawlean에 저장된 정답 기준선 채점 |
| [`build`](#ml-build) | 복구한 실행으로 학습 데이터셋 쓰기 |
| [`eval`](#ml-eval) | 예측을 기준 파일과 비교 |
| [`gate`](#ml-gate) | 복구 실행에 대한 범위 점검 v2와 결함 점검 |
| [`goldv2`](#ml-goldv2) | 정답 v2 선정, 초안 요청, 검토 시트 |
| [`groups`](#ml-groups) | gate 실행에서 분류 그룹 `A`, `B`, `C` 나누기 |
| [`leaderboard`](#ml-leaderboard) | 채점된 실행으로 리더보드 다시 만들기 |
| [`score`](#ml-score) | 평가 도구: 예측 파일 하나 채점 |
| [`triage`](#ml-triage) | 복구한 실행을 gate로 거르고 학습 예시로 나누기 (요약만) |

### `ml baselines` { #ml-baselines }

lawlean에 저장된 정답 기준선 채점

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#ml.baselines">명령 흐름</a>

환경 변수: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**예시**

```bash
lawlean-cli ml baselines --lawlean-out <LAWLEAN_OUT> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | 조문을 읽어 올 파이프라인 결과 (법령과 파싱된 본문이 든 실행). |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `ml build` { #ml-build }

복구한 실행으로 학습 데이터셋 쓰기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#ml.build">명령 흐름</a>

환경 변수: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**예시**

```bash
lawlean-cli ml build --run <RUN> --lawlean-out <LAWLEAN_OUT> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | 복구 실행 디렉터리 (batches/만 읽음) |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | laws.jsonl과 parsed/가 있는 디렉터리 |
| `--files` | `integer` | `0` |  | 자유 입력 (number) | 앞의 N개 배치 파일 (0 = 전체) |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | 답을 최대 N개까지 (0 = 전체) |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 이 저장소 밖에 둘 출력 디렉터리 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `ml eval` { #ml-eval }

예측을 기준 파일과 비교

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#ml.eval">명령 흐름</a>

환경 변수: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**예시**

```bash
lawlean-cli ml eval --reference <REFERENCE> --predictions <PREDICTIONS> --lawlean-out <LAWLEAN_OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--reference` | `path` |  | 예 | 자유 입력 (path) | 기준 답이 든 파일. |
| `--predictions` | `path` |  | 예 | `runs`에서 | 예측 답이 든 파일. 한 줄에 JSON 객체 하나. |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | 조문을 읽어 올 파이프라인 결과 (법령과 파싱된 본문이 든 실행). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `ml gate` { #ml-gate }

복구 실행에 대한 범위 점검 v2와 결함 점검

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#ml.gate">명령 흐름</a>

환경 변수: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**예시**

```bash
lawlean-cli ml gate --run <RUN> --lawlean-out <LAWLEAN_OUT> --pin-laws <PIN_LAWS> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | 복구 실행 디렉터리 |
| `--name` | `string` | `haiku_laws` |  | 자유 입력 (text) | <run>/sym_run 안의 sym 실행 |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | 배치를 만든 말뭉치 |
| `--pin-laws` | `path` |  | 예 | 자유 입력 (path) | 고정 말뭉치의 laws.jsonl |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 새 실행을 만들 디렉터리 (out/runs) |
| `--jobs` | `integer` | `0` |  | 자유 입력 (number) | 병렬 프로세스 수. |
| `--laws` | `string` |  |  | `laws`에서 | 이 법령 uid만 (쉼표로 구분) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `ml goldv2` { #ml-goldv2 }

정답 v2 선정, 초안 요청, 검토 시트

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#ml.goldv2">명령 흐름</a>

환경 변수: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**예시**

```bash
lawlean-cli ml goldv2 --corpus <CORPUS> --admrule <ADMRULE> --ordinance <ORDINANCE> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` | `path` |  | 예 | 자유 입력 (path) | 고정 커밋의 법령 말뭉치 디렉터리 |
| `--admrule` | `path` |  | 예 | 자유 입력 (path) | 행정규칙 말뭉치(고정 커밋의 admrule-kr 체크아웃) 디렉터리. |
| `--ordinance` | `path` |  | 예 | 자유 입력 (path) | 조례 말뭉치(고정 커밋의 ordinance-kr 체크아웃) 디렉터리. |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. |
| `--pool` | `integer` | `3000` |  | 자유 입력 (number) | 행정규칙/조례에서 뽑는 문서 수 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `ml groups` { #ml-groups }

gate 실행에서 분류 그룹 `A`, `B`, `C` 나누기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#ml.groups">명령 흐름</a>

환경 변수: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**예시**

```bash
lawlean-cli ml groups --gate-run <GATE_RUN> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--gate-run` | `path` |  | 예 | `runs`에서 | 결과를 묶어 볼 범위 점검(coverage gate) 실행. |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 새 실행을 만들 디렉터리 (out/runs) |
| `--holdout` (반복 가능) | `path` |  |  | 자유 입력 (path); `@파일` 가능 | 행마다 "law" 필드가 있는 jsonl |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `ml leaderboard` { #ml-leaderboard }

채점된 실행으로 리더보드 다시 만들기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#ml.leaderboard">명령 흐름</a>

환경 변수: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**예시**

```bash
lawlean-cli ml leaderboard --runs <RUNS> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--runs` | `path` |  | 예 | `out_dirs`에서 | 실행들이 있는 디렉터리 (기본: out/runs). |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `ml score` { #ml-score }

평가 도구: 예측 파일 하나 채점

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#ml.score">명령 흐름</a>

환경 변수: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**예시**

```bash
lawlean-cli ml score <PREDICTIONS> --name <NAME> --lawlean-out <LAWLEAN_OUT> --to <TO>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `predictions` (위치 인자) | `path` |  | 예 | `runs`에서 | 예측 답이 든 파일. 한 줄에 JSON 객체 하나. |
| `--name` | `string` |  | 예 | 자유 입력 (text) | 결과의 이름 (파일 이름과 리더보드에 쓰입니다). |
| `--task` | `string` | `sym` |  | 다음 중 하나 `sym`, `ir`, `classify` | 모델에게 시킬 작업. 선택지에 이 명령의 작업이 나옵니다. |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | 조문을 읽어 올 파이프라인 결과 (법령과 파싱된 본문이 든 실행). |
| `--to` | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. |
| `--articles` | `path` |  |  | 자유 입력 (path) | 한 줄에 조문 uid 하나씩 적은 파일 (기본: 정답 조문) |
| `--set` | `string` | `gold` |  | 자유 입력 (text) | 리더보드에 표시할 조문 집합 이름 |
| `--lean-dir` | `path` |  |  | `lean_dirs`에서 | 빌드된 lawlean lean/ 디렉터리 (컴파일 성공률) |
| `--jobs` | `integer` | `8` |  | 자유 입력 (number) | 병렬 프로세스 수. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `ml triage` { #ml-triage }

복구한 실행을 gate로 거르고 학습 예시로 나누기 (요약만)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#ml.triage">명령 흐름</a>

환경 변수: `LAWLEAN_ML_PATH`, `PYTHONPATH`

**예시**

```bash
lawlean-cli ml triage --run <RUN> --lawlean-out <LAWLEAN_OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | 복구 실행 디렉터리 (batches/만 읽음) |
| `--lawlean-out` | `path` |  | 예 | `runs`에서 | laws.jsonl과 parsed/가 있는 디렉터리 |
| `--files` | `integer` | `0` |  | 자유 입력 (number) | 앞의 N개 배치 파일 (0 = 전체) |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | 답을 최대 N개까지 (0 = 전체) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--remote` (공통) | `string` |  |  | `hosts`에서 | 이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, 아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. --job과 함께면 LAWLEAN_HOST가 기본값입니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --remote와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
