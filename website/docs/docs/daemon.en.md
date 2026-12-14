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

## The job dashboard

A job in the terminal UI shows the same full-screen dashboard a script draws when it runs alone: overall bar with an ETA range, accepted / rejected / retried, one row per endpoint (state, in flight, latency p50 and p95, requests per minute, tokens per second, daily use, last error), one row per worker (item, age, last result), throughput over the last ten minutes, tokens and cost (`n/a` when the backend has no price table), errors grouped by kind, machine load and the identity of the run. Scripts publish this through the job's progress file (`dash` in `progress`), so the daemon needs nothing extra. On a terminal 140 columns wide the dashboard uses two columns; in a small window the least important panels shrink to one line each.

A stage can add a region of its own below the shared panels (`progress.panel`: a title, named counts, a few lines and a small table; for example the sym-run result counts and the current article, the law.go.kr collection quota, the graph build edge and term counts). A stage that declares nothing shows nothing there. The job screen has three tabs: `1` Dashboard, `2` Live I/O (samples of what the job reads and writes: the last items with their input and output excerpts, item id, worker and time, refreshed every 1.5 s, `,` and `.` change the rate; it polls only while the tab is visible; secrets and headers are removed, each field is at most 2 KB) and `3` Progress state view. The samples come from `GET /v1/jobs/{id}/samples`. Details: [view.json contract](https://github.com/Isaac-Kwon/lawlean/blob/main/docs/contracts/view.md) section 7.

```
lawlean                      # Jobs tab: enter on a job opens its dashboard (the hint is on the tab)
lawlean --job <job_id>       # open the dashboard of a job directly
lawlean --attach <run_id>    # the same view of a run started outside the daemon, read-only; reads out/runs/<run_id>/progress, no daemon needed
lawlean-cli jobs watch <job_id>   # status lines until the job ends; on a terminal it points to `lawlean --job`
```

The cap of the `+` key (workers of a running job) is computed per job and reported as `workers_max` in the job's `controls`: the largest of 16, the backend pool capacity (sum of `max_concurrency`, for model jobs) and the worker count the job runs now. `LAWLEAN_WORKERS_MAX` overrides it. The daemon refuses a higher value and names the cap.

## A remote host over SSH

A machine that holds a copy of the workspace can be the main analysis host. Its aliases are local data (`hosts.local.toml` in the workspace, `compute-profiles.local.toml`, or settings.json): `[hosts.gpu1]` with `destination` (anything `ssh` takes), `workspace` (the path there; `~/` means the login home) and `profile` (its compute profile). Nothing of it is printed or committed; commands say the alias and the profile.

```
lawlean-cli host list                              # aliases and compute profiles
lawlean-cli jobs ls --host gpu1                    # jobs submit/ls/show/cancel/logs/watch, flow plan --submit, runs ls/show, choices, daemon status
lawlean-cli flow plan graph.build --submit --host gpu1
lawlean-cli graph build --job --host gpu1          # every stage and tool command takes --host too
lawlean-cli collection enumerate --host gpu1     # without --job: runs there, the output streams back
lawlean-cli runs pull RUN --host gpu1              # copy a run for validation: manifest first, then files; run again to resume
lawlean-cli host connect gpu1 --json               # leave the SSH forward open; prints the local port
lawlean-cli host disconnect gpu1
```

`LAWLEAN_HOST` is the default alias of the daemon-backed commands (`--host local` is this computer). One SSH forward to the host's daemon is opened per command and closed when it ends; `host connect` leaves one open for a program that stays (the GUI). The token of the remote daemon is read over SSH and never written to a file here. A submit is refused when this checkout and the host's differ in commit, unless `--allow-commit-mismatch`. When no daemon runs there, the command offers to start one (`lawleand --detach` over SSH); a command without `--job` can run on the host directly instead. The contract is in the daemon API (section 2a).

### Validating a remote run

```bash
lawlean-cli validate RUN --host gpu1                 # pull, check here, write a validation run
lawlean-cli validate RUN --host gpu1 --lean-build    # also compile its Lean files (trusted hosts only)
lawlean-cli validate RUN --json                      # a run already pulled, without the host
```

It checks the manifest, the file hashes, that the outputs parse and match their schemas and export contracts, the corpus pins and the code commit; runs `verify_refs` and the check stages (`17_check`, `q6_coverage`, `q7_rule_checks`) again and compares the result files; and generates the Lean of a sym run again from its data. Each check is `ok`, `differs` or `not_run` (with the reason; not a pass), and the command exits 1 when anything differs. The report is in the new `validate` run (`report.md`, `report.json`). Pulled files are data: nothing in them is executed. Compiling Lean can run code, so it happens only with `--lean-build`, only for files identical to the ones generated here, and not for files with commands such as `#eval`. On a terminal a live view shows the progress (`--plain` for lines).
