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

## Plans

`lawlean-cli flow plan <goal>` lists the jobs that bring about a command or an output artifact, in order. `--submit` sends them to the daemon as one plan: a job that reads the output of an earlier one waits (status `waiting`) until that job has succeeded, then starts on its run; if the earlier job fails or is cancelled, the waiting jobs are cancelled and the reason names it. The plan keeps going after the client is closed, also across a restart of the daemon.

```
lawlean-cli flow plan artifact:analysis [--choose ARTIFACT=COMMAND] [--set NAME=VALUE] [--reuse-runs] [--json]
lawlean-cli flow plan analysis.survey-penalty --set gate=<run> --submit [--yes]
lawlean-cli flow show graph.build          # reads, writes, what runs before and after
lawlean --plan <plan_id>                   # the plan view of the terminal UI
```

`lawlean-cli flow script <goal> [--shell bash|powershell] [--settings flags|json]` prints the same plan as a shell script you can paste and run: environment variables first (secrets by name only), the values you supply as variables, then every command with `--print-run-id` so the next one reads the captured run id. With `--settings json` each step writes its options to a file and passes `--params-file`. Every schema command also takes `--params-file FILE` (a JSON object keyed by option name; flags win over the file) and `--print-params`. The API is `GET /v1/cli/script`.

`--reuse-runs` binds inputs to existing succeeded runs and leaves out the steps whose outputs already exist (the goal step stays). A model stage in the plan is confirmed once for the whole plan (`--yes` skips it). In the terminal UI, `l` on a command shows its plan and `s` submits it. The API is in the daemon contract (`POST /v1/plans`).
