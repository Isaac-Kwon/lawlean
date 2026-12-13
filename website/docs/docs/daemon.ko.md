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
