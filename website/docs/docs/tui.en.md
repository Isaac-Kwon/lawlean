# Terminal UI (`lawlean`)

`lawlean` is the terminal client of the [daemon](daemon.md). It shows the job queue, runs, commands and presets, and a live dashboard for each job. Quitting only detaches: jobs keep running in the daemon, and the next `lawlean` attaches to them again.

It needs a real terminal. When output is piped or redirected it prints `lawlean needs a terminal; use lawlean-cli in scripts` and exits with status 2. For scripts use the [command line](cli.md).

## Start it

```bash
lawlean                       # the main screen: Jobs, Runs, Commands, Presets
lawlean --host <alias>        # the same screen, on a remote host (see "Remote hosts")
lawlean --job <job_id>        # open the dashboard of one job directly
lawlean --plan <plan_id>      # open the view of a submitted plan
lawlean --attach <run_id>     # read-only dashboard of a run started outside the daemon
```

| Option | Meaning |
|---|---|
| `--job JOB_ID` | Opens the main screen with the dashboard of this job on top. `esc` goes back to the lists. An unknown id shows an error and stays on the lists. |
| `--plan PLAN_ID` | Opens the plan view of a plan sent with `lawlean-cli flow plan --submit` (see [command line](cli.md)). |
| `--attach RUN_ID` | Read-only dashboard of `out/runs/<run_id>/`. No daemon is started or needed. See [attach to a finished run](#attach-to-a-finished-run). |
| `--host ALIAS` | Starts on this remote host (an alias of the hosts file; `local` is this computer). Default: `LAWLEAN_HOST`, else this computer. See [remote hosts](#remote-hosts). |
| `--help` | Lists these options. |

There are no other options. There is no `--plain` flag. The text language of the job dashboard follows `LAWLEAN_LANG` (`ko` or `en`); when it is unset, a Korean locale (`LC_ALL`, `LC_MESSAGES`, `LANG`) gives Korean and anything else English. The colour and glyph settings of the script dashboards (`NO_COLOR`, `LAWLEAN_TUI`) do not apply to `lawlean`: it always draws with Unicode box characters and colours.

### When no daemon is running

`lawlean` looks for the daemon of the current workspace (`out/daemon.json`). If there is none, it starts one in the background (output goes to `out/logs/daemon.log`) and waits up to 30 seconds. If the daemon does not come up, it prints `error: the daemon did not start; see ...` and exits with status 1. When you quit it prints `detached; jobs keep running`. Stop the daemon with `lawlean-cli daemon stop`, or with `Ctrl+K` inside the TUI (it asks first, and running jobs become `interrupted`). The workspace rules are the same as for the [command line](cli.md).

`--attach` is the exception: it reads the run directory directly and never starts a daemon.

## The main screen

Four tabs. Below the header, the host bar names the selected host and the state of its connection. The header shows the daemon port or the host alias; `F5` refreshes everything, and the Jobs tab also refreshes by itself every second.

| Tab | Content | Keys |
|---|---|---|
| Jobs | queue (job, stage, status, progress, run). Below the table: summary, progress bar, rate and remaining time, log tail of the selected job | `Enter` open the job dashboard, `l` plan of the job, `c` cancel, `p` stop, `r` resume |
| Runs | runs with a `*` on the current one of each stage | `Enter` steps and results of the run, `a` adopt (make it the current run of its stage) |
| Commands | every `lawlean-cli` command, with kind and resource class | `Enter` open the launch form, `l` plan that reaches this command |
| Presets | saved parameter sets | `Enter` launch with these values, `d` delete |

Global keys: `h` host picker, `q` detach, `F5` refresh, `Ctrl+K` stop the daemon. Each tab has a hint line above its table with the keys that work there.

### Launch form

`Enter` on a command opens a form with the options of that command, filled with defaults. A `Pick` button next to an option lists the allowed values. A field at the bottom saves the values as a preset (optional). `Submit` queues the job; the TUI then switches to the Jobs tab. A command that calls a model asks once for confirmation and shows the scope and the model. A pipeline command queues its steps one by one, the next after the previous one succeeded.

### Plan view

`l` on a command shows the plan that reaches it (the steps, what each waits for, `*` marks a step that calls a model). `s` submits it (with a confirmation when a model is called). `l` on a job of a plan, or `--plan`, shows the plan the daemon is running: per step waiting, running or done, with a progress bar. `Up`/`Down` select a step, `Enter` opens its job, `c` cancels the plan (asks first), `esc` goes back.

### Run view

`Enter` on a run in the Runs tab (or `v` in a job dashboard) opens the steps and results of that run from its `view.json`: `tab` switches between the steps table and the result views, `Up`/`Down` scroll the result views, `t` opens the job of the run (when the daemon has one; a run started outside it says so), `esc` goes back. A run without `view.json` says so.

## The job dashboard

`Enter` on a job opens its dashboard. It has three tabs, chosen with `1`, `2`, `3` or switched with `tab`.

| Tab | Shows |
|---|---|
| 1 Dashboard | the panels below, then the log tail |
| 2 Live I/O | the newest items the job read and wrote: item id, worker, time, and an excerpt of the input and of the output |
| 3 Progress state view | the overall panel and the live excerpt of the current step (recent rows, counts, how old it is) |

The panels of tab 1 (a panel only appears when the job reports its data):

| Panel | Content |
|---|---|
| overall | status badge, progress bar, counts (accepted, rejected, retried), rate, elapsed, ETA, tokens and cost, and the controls line `workers N / max M  gap G s` |
| endpoints | one row per model endpoint: model, state (working, cooldown), in-flight requests, ok and failed counts, requests per minute, tokens per second, latency p50 and p95, daily limit, last error |
| workers | one row per worker thread: phase, time in the phase, the item it holds, attempt, last result |
| throughput | completions per minute over the last minutes, as a sparkline |
| errors | error kinds with counts and the last message |
| machine | CPU, memory and GPU load of the host |
| identity | model, backend, profile, corpus commit, prompt hash, output size |
| per-stage panel | tables that a stage adds itself (for example targets) |

A job that is not an LLM job shows fewer panels.

### Layout and terminal size

- 140 columns or more: two columns, progress on the left, throughput and errors on the right.
- Below 140 columns: one column.
- When the window is short (for example 80x24) the least important panels shrink to one summary line each, listed under `summary`. Make the window taller or wider to see them in full.
- The minimum drawn size is 40x10.
- The key bar at the bottom shows only whole hints. When the window is narrow it drops the least important ones from the right (`v`, then the gap, workers, and so on); `q` always stays.

The dashboard of an LLM job at 140x38 (two columns) and at 80x24 (summary lines). The data is a fake job.

![Job dashboard at 140x38](../assets/tui-dashboard.svg)

![Job dashboard at 80x24](../assets/tui-dashboard-80x24.svg)

### Keys of the job dashboard

| Key | Action |
|---|---|
| `esc` | back to the lists |
| `1` `2` `3`, `tab` | choose or cycle the tabs |
| `c` | cancel the job (asks first) |
| `p` | stop the job so that it can be resumed |
| `r` | resume a stopped, interrupted or failed job (only for stages that can resume) |
| `space` | hold or continue (the controls line shows `HELD (space continues)`) |
| `+` / `-` | one more or one fewer worker |
| `]` / `[` | longer or shorter gap between requests (steps: 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 5, 10, 30 s) |
| `,` / `.` | refresh the Live I/O tab faster or slower (0.5, 1, 1.5, 2, 3 or 5 s; default 1.5 s; only on tab 2) |
| `v` | steps and results of the run |
| `q` | detach |

`space`, `+ -` and `[ ]` work only on a running job that reports controls. Changes you make quickly add up before the job reports them back.

### Worker cap

The controls line reads `workers N / max M`. `M` is the most workers this job may be given. By default it is the largest of 16, the capacity of the backend pool (the sum of `max_concurrency` of the enabled endpoints) and the number of workers the job runs now. Override it with:

- the environment variable `LAWLEAN_WORKERS_MAX` (first), or
- `defaults.workers_max` in `~/.lawlean/settings.json` (second).

`+` stops at `M`. A request above `M`, from another client or the API, is refused by the daemon with `invalid_params` ("give ... workers (1-M, the cap of this job)"), because too many workers can overload a backend or trigger rate limits. The daemon computes the cap, so set the environment variable in the environment that starts the daemon (then restart the daemon), or use the settings file. To go higher, raise the cap first.

## Common tasks

### Submit a job and watch it

1. Run `lawlean`.
2. Open the Commands tab and select a command, then press `Enter`.
3. Fill the form, press `Submit`. Confirm if it calls a model.
4. The Jobs tab shows the new job. Press `Enter` on it for the dashboard.
5. Press `esc` to go back, `q` to detach. The job keeps running.

### Follow a running LLM job

1. `lawlean --job <job_id>` (or `Enter` on the job in the Jobs tab).
2. On tab 1 watch endpoints (cooldowns, errors), workers and throughput.
3. On tab 3 read the live excerpt of the current step.
4. Use `space` to hold the job while you look at something, and `space` again to continue.

### Look at the model's recent input and output

1. Open the job dashboard and press `2`.
2. Each item shows its id, worker, time, and the input (`in`) and output (`out`) excerpts. Long text is wrapped and ends with an ellipsis.
3. `,` and `.` change how often it refreshes. Only stages that send samples fill this tab; otherwise it says there are none yet.

### Raise the worker count

1. On the dashboard, look at `workers N / max M`.
2. Press `+` (repeatedly) until the number you want, `-` to go down.
3. If it stops at `M`, raise `defaults.workers_max` in the settings file, or set `LAWLEAN_WORKERS_MAX` for the daemon and restart it.
4. Press `]` to slow requests down if the endpoints start to hit limits.

### Attach to a finished run

A run started outside the daemon (a script run directly, or a finished run) can be opened read-only.

1. Find the run id: `lawlean-cli runs ls`.
2. `lawlean --attach <run_id>`.
3. The dashboard reads the manifest, the `progress/` files and the end of `logs/stage.log` of `out/runs/<run_id>/`. A finished run shows its final state.
4. Keys: `1` `2` `3` and `tab` for tabs, `,` `.` for the Live I/O rate, `q` or `esc` to quit. There are no controls (`attached, read-only (no controls)` is shown on the tab line).

If the run has no `manifest.json`, `lawlean` prints `error: no run <run_id> under ...` and exits with status 1.

## Remote hosts

The terminal UI can work with the daemon of another computer over SSH while it runs here. Define the host once in `hosts.local.toml` of the workspace (see the [command line](cli.md) and `lawlean-cli host list`); the file is local and never committed.

Press `h` (or start with `lawlean --host <alias>`) to open the **host picker**. It lists `local` (this computer) and every alias with its compute profile, the state of the connection, the time a request takes and, when it applies, the commit difference. `Enter` switches; selecting the current host again reconnects it. No host name, user or path is shown.

After a switch, everything follows the selected host: the Jobs, Runs and Presets lists, the job dashboard with its log and Live I/O, the run view, the values behind the `Pick` buttons, the plan view (the host makes the plan with its own runs, data and models) and whatever you submit. Each host keeps its place: the tab, the selected rows and the open screens are there again when you come back. Run forms have no host field; the picker chooses the host.

| Shown in the host bar | Meaning |
|---|---|
| `connecting...` | the SSH connection is being opened; the screen stays usable |
| `connected \| 12 ms` | connected; how long the last request took |
| `connection lost, retrying` | no answer. It is tried again by itself (after 1, 2, 5, 10, then every 30 seconds). Jobs keep running on the host; the lists keep what was last read |
| `no daemon runs there` | the host answers but has no daemon. You are asked whether to start one |
| `cannot connect, retrying` | the first connection failed; the reason follows |
| `code differs: here ..., there ...` | this checkout and the host's are at different commits. Before anything is submitted you are asked whether to go on |

A pipeline started on a host continues while you look at another host, as long as the TUI is open. Quitting closes the SSH forwards the TUI opened; jobs keep running. `Ctrl+K` on a remote host stops the daemon of that host (it asks first).

### Use it on the remote host itself

You can also run the TUI where the workspace is: `ssh` to the host (a terminal of at least 80x24; 140 columns or more gives the two-column layout), activate the virtual environment, run `lawlean`, and quit with `q` to detach. For a long session use `tmux` or `screen`. To only read a run later, `lawlean --attach <run_id>` works without the daemon.

## Related pages

- [Command line](cli.md): `lawlean-cli`, every command; the same jobs can be queued there.
- [Daemon and jobs](daemon.md): the queue and API behind the TUI, the job states.
- [Install and quickstart](getting-started.md).
- [Desktop app](gui.md): the graphical client of the same daemon.
