# Daemon and jobs

`lawleand` keeps a job queue for one workspace and serves an HTTP API on `127.0.0.1` only. The [terminal UI](tui.md), the [desktop app](gui.md) and `lawlean-cli jobs` are its clients. Closing a client never stops a job.

## Start and stop

```bash
lawlean-cli daemon start
lawlean-cli daemon status        # address, version, running jobs per class
lawlean-cli daemon stop          # running jobs become interrupted
lawleand [--port PORT]           # run it in the foreground (default port 8765, a free one if taken)
```

`jobs` commands start the daemon if none is running. The address is written to `out/daemon.json`, output to `out/logs/daemon.log`.

## Jobs

A job runs one stage and owns one run.

```bash
lawlean-cli jobs submit <stage> [--set k=v] [--law ID] [--split-laws] [--priority N] [--yes]
lawlean-cli jobs ls [--status running] [--limit 50]
lawlean-cli jobs show <job_id>
lawlean-cli jobs cancel <job_id>
lawlean-cli jobs resume <job_id>
```

`jobs submit` also takes `--input-run`, `--preset`, `--article` and `--base-run` as [`run`](cli.md) does. `--split-laws` queues one job per `--law`. A stage that calls a model needs `--yes`.

The queue survives a restart: queued jobs stay queued, and interrupted jobs of resumable stages are queued again. Concurrency is limited per resource class (`cpu`, `io`, `llm`, `lean`) and per LLM endpoint.

The HTTP interface is described in [Daemon API](protocols/daemon-api.md).
