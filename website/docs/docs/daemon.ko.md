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
