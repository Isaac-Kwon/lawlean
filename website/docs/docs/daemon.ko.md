# 데몬과 작업

`lawleand` 는 workspace 하나의 작업 큐를 관리하고 `127.0.0.1` 에서만 HTTP API 를 제공합니다. [터미널 UI](tui.md), [데스크톱 앱](gui.md), `lawlean-cli jobs` 가 클라이언트입니다. 클라이언트를 닫아도 작업은 멈추지 않습니다.

## 시작과 종료

```bash
lawlean-cli daemon start
lawlean-cli daemon status        # address, version, running jobs per class
lawlean-cli daemon stop          # running jobs become interrupted
lawleand [--port PORT]           # run it in the foreground (default port 8765, a free one if taken)
```

`jobs` 명령은 데몬이 없으면 먼저 시작합니다. 주소는 `out/daemon.json`, 출력은 `out/logs/daemon.log` 에 기록합니다.

## 작업

작업(job) 하나는 단계 하나를 실행하고 run 하나를 가집니다.

```bash
lawlean-cli jobs submit <stage> [--set k=v] [--law ID] [--split-laws] [--priority N] [--yes]
lawlean-cli jobs ls [--status running] [--limit 50]
lawlean-cli jobs show <job_id>
lawlean-cli jobs cancel <job_id>
lawlean-cli jobs resume <job_id>
```

`jobs submit` 은 [`run`](cli.md) 처럼 `--input-run`, `--preset`, `--article`, `--base-run` 도 받습니다. `--split-laws` 는 `--law` 마다 작업을 하나씩 만듭니다. 모델을 호출하는 단계에는 `--yes` 가 필요합니다.

큐는 재시작해도 유지됩니다. 대기 중인 작업은 그대로 대기하고, 이어서 실행할 수 있는 단계의 중단된 작업은 다시 큐에 들어갑니다. 동시 실행 수는 자원 종류(`cpu`, `io`, `llm`, `lean`)와 LLM 엔드포인트별로 제한합니다.

HTTP 인터페이스는 [데몬 API](protocols/daemon-api.md)에 있습니다.

## 계획

`lawlean-cli flow plan <목표>`는 명령이나 출력 산출물에 이르는 작업을 순서대로 보여 줍니다. `--submit`을 주면 데몬에 계획 하나로 보냅니다. 앞선 작업의 산출물을 읽는 작업은 그 작업이 성공할 때까지 `waiting` 상태로 기다리다가 성공한 실행을 입력으로 받아 시작합니다. 앞선 작업이 실패하거나 취소되면 기다리던 작업도 취소되고, 취소 사유에 그 작업이 적힙니다. 클라이언트를 닫아도, 데몬을 다시 시작해도 계획은 이어집니다.

```
lawlean-cli flow plan artifact:analysis [--choose ARTIFACT=COMMAND] [--set NAME=VALUE] [--reuse-runs] [--json]
lawlean-cli flow plan analysis.survey-penalty --set gate=<run> --submit [--yes]
lawlean-cli flow show graph.build          # 읽는 것, 쓰는 것, 앞뒤 명령
lawlean --plan <plan_id>                   # 터미널 UI의 계획 화면
```

`lawlean-cli flow script <목표> [--shell bash|powershell] [--settings flags|json]`는 같은 계획을 그대로 붙여 넣어 실행할 수 있는 셸 스크립트로 출력합니다. 환경 변수(비밀 값은 이름만), 직접 채울 값, 그리고 `--print-run-id`로 실행 번호를 받아 다음 명령에 넘기는 명령들이 차례로 나옵니다. `--settings json`이면 단계마다 옵션을 파일에 쓰고 `--params-file`로 넘깁니다. 모든 스키마 명령은 `--params-file 파일`(옵션 이름을 키로 하는 JSON 객체, 명령줄 플래그가 우선)과 `--print-params`도 받습니다. API는 `GET /v1/cli/script`입니다.

`--reuse-runs`는 입력을 이미 성공한 실행에 연결하고, 산출물이 이미 있는 단계는 뺍니다(목표 단계는 남깁니다). 계획에 모델 단계가 있으면 계획 전체에 대해 한 번 확인합니다(`--yes`로 건너뜁니다). 터미널 UI에서는 명령 위에서 `l`로 계획을 보고 `s`로 제출합니다. API는 데몬 계약(`POST /v1/plans`)에 있습니다.

## 작업 대시보드

터미널 UI의 작업 화면은 스크립트를 혼자 실행할 때 그리는 전체 화면 대시보드와 같은 그림입니다. 전체 진행 막대와 남은 시간 범위, 수락·실패·재시도, 엔드포인트별 한 줄(상태, 진행 중, 지연 p50·p95, 분당 요청, 초당 토큰, 일일 사용량, 마지막 오류), 작업자별 한 줄(조문, 경과, 직전 결과), 최근 10분 처리량, 토큰과 비용(가격표가 없으면 `n/a`), 종류별 오류, 장비 부하, 실행 정보를 보여 줍니다. 스크립트가 작업의 진행 파일(`progress`의 `dash`)로 내보내므로 데몬에 따로 할 일은 없습니다. 터미널이 140칸 이상이면 두 열로, 작은 창에서는 덜 중요한 패널이 한 줄 요약으로 줄어듭니다.

스크립트(stage)는 공용 패널 아래에 자기만의 영역을 둘 수 있습니다(`progress.panel`: 제목, 이름 붙은 수치, 몇 줄의 글, 작은 표. 예를 들어 sym-run의 결과 수치와 현재 조문, law.go.kr 수집의 남은 호출량, 그래프 빌드의 간선·용어 수). 선언하지 않은 단계는 아무것도 그리지 않습니다. 작업 화면은 탭이 셋입니다. `1` 대시보드, `2` 실시간 입출력(작업이 읽고 쓰는 것의 표본: 최근 항목의 입력·출력 발췌, 항목 ID, 작업자, 시각. 1.5초마다 갱신하고 `,` `.` 키로 바꿉니다. 이 탭이 보일 때만 읽어 오고, 비밀값과 헤더는 지우며 항목당 2 KB로 제한합니다), `3` 진행 상태 보기. 표본은 `GET /v1/jobs/{id}/samples`로 받습니다.

```
lawlean                      # 작업 탭에서 작업을 고르고 Enter: 대시보드 (탭에 안내가 있습니다)
lawlean --job <job_id>       # 작업의 대시보드를 바로 엽니다
lawlean --attach <run_id>    # 데몬 밖에서 시작한 실행을 읽기 전용으로 봅니다. out/runs/<run_id>/progress를 읽으므로 데몬이 필요 없습니다
lawlean-cli jobs watch <job_id>   # 작업이 끝날 때까지 상태 줄을 출력합니다. 터미널이면 `lawlean --job` 안내도 보여 줍니다
```

실행 중인 작업의 작업자 수(`+` 키) 상한은 작업마다 계산해 `controls`의 `workers_max`로 알려 줍니다. 16, 백엔드 풀 용량(모델 작업의 `max_concurrency` 합), 작업이 지금 쓰는 작업자 수 중 가장 큰 값입니다. `LAWLEAN_WORKERS_MAX`로 덮어쓸 수 있고, 이보다 큰 값은 데몬이 거절하며 상한을 알려 줍니다.

## SSH로 쓰는 원격 호스트

작업 공간의 사본을 가진 컴퓨터를 주 분석 호스트로 쓸 수 있습니다. 호스트 별칭은 로컬 자료입니다(작업 공간의 `hosts.local.toml`, `compute-profiles.local.toml`, 또는 settings.json). `[hosts.gpu1]`에 `destination`(`ssh`가 받는 값), `workspace`(그쪽 경로. `~/`는 로그인 홈 기준), `profile`(컴퓨트 프로필)을 적습니다. 이 값은 출력하지도 커밋하지도 않고, 명령은 별칭과 프로필만 말합니다.

```
lawlean-cli host list                              # 별칭과 컴퓨트 프로필
lawlean-cli jobs ls --host gpu1                    # jobs, flow plan --submit, runs ls/show, choices, daemon status
lawlean-cli flow plan graph.build --submit --host gpu1
lawlean-cli graph build --job --host gpu1          # 모든 단계·도구 명령도 --host를 받습니다
lawlean-cli collection enumerate --host gpu1       # --job 없이: 그쪽에서 바로 실행하고 출력을 이어 받습니다
lawlean-cli runs pull RUN --host gpu1              # 검증용으로 실행 하나를 복사(매니페스트 먼저). 다시 실행하면 이어 받습니다
lawlean-cli host connect gpu1 --json               # SSH 포워드를 열어 두고 로컬 포트를 알려 줍니다
lawlean-cli host disconnect gpu1
```

`LAWLEAN_HOST`가 기본 별칭입니다(`--host local`은 이 컴퓨터). 원격 데몬의 토큰은 SSH로 읽어 메모리에만 두고 파일에 쓰지 않습니다. 이 체크아웃과 호스트의 커밋이 다르면 `--allow-commit-mismatch`가 없는 한 올리기를 거절합니다. 데몬이 없으면 확인을 받은 뒤 `lawleand --detach`를 SSH로 실행할 수 있고, `--job`이 없는 명령은 호스트에서 바로 실행할 수도 있습니다. 규약은 데몬 API 2a절에 있습니다.

### 원격 실행 검증

```bash
lawlean-cli validate RUN --host gpu1                 # 가져와서 여기서 점검하고 검증 실행을 만듭니다
lawlean-cli validate RUN --host gpu1 --lean-build    # Lean 파일도 컴파일합니다(신뢰하는 호스트만)
lawlean-cli validate RUN --json                      # 이미 가져온 실행은 호스트 없이 점검합니다
```

매니페스트, 파일 해시, 산출물의 파싱·스키마·내보내기 규약, 말뭉치 고정 커밋, 코드 커밋을 확인합니다. `verify_refs`와 점검 단계(`17_check`, `q6_coverage`, `q7_rule_checks`)는 여기서 다시 실행해 결과 파일을 비교하고, 기호 실행의 Lean은 데이터에서 다시 만들어 비교합니다. 각 항목은 `ok`, `differs`, `not_run`(사유를 함께 표시하며 통과가 아닙니다) 가운데 하나이고, 다른 항목이 있으면 종료 코드는 1입니다. 보고서는 새 `validate` 실행의 `report.md`와 `report.json`입니다. 가져온 파일은 데이터로만 다루며 그 안의 어떤 것도 실행하지 않습니다. Lean 컴파일은 코드를 실행할 수 있으므로 `--lean-build`를 준 때에만, 여기서 만든 것과 같은 파일만 컴파일하며 `#eval` 같은 명령이 있는 파일은 거절합니다. 터미널에서는 진행 화면이 나옵니다(`--plain`은 줄 단위 출력).
