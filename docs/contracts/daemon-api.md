# Daemon API (lawleand)

The CLI, TUI and GUI are clients of one local daemon. Paths and bodies:
[daemon-openapi.yaml](daemon-openapi.yaml) (draft). This page holds the rules the OpenAPI file cannot express.

## 1. Binding and discovery

- Listens on `127.0.0.1` only (default port 8765; if it is taken, the daemon picks a free port). No option to
  bind another address, and no IPv6 listener.
- On start the daemon writes `out/daemon.json` `{"pid", "port", "version", "api_version", "started_at"}` and
  removes it on clean exit. Clients read it, then call `/v1/health` and compare `workspace`. A stale file (no
  answer on that port, or another workspace) is ignored.
- Clients connect to `http://127.0.0.1:<port>`, never `localhost`: on Windows `localhost` may resolve to `::1`
  first, which the daemon does not listen on.
- One daemon per workspace; a second start finds the live one and exits.
- Closing a client never stops a job. The GUI and TUI start the daemon as a detached process (on Windows
  without a console window and outside the client's job object) with stdout/stderr going to
  `out/logs/daemon.log`, so closing the client neither kills it nor breaks its output pipes.

## 2. No authentication, but not open to web pages

There are no accounts or tokens. Any local process of the machine can use the API. A web page in the user's
browser must not be able to, so the daemon:

1. rejects requests whose `Host` is not `127.0.0.1:<port>` or `localhost:<port>` (DNS rebinding);
2. rejects any `Origin` not in the allow list (the GUI's app origin, plus origins set in the config for
   development); `Origin: null` is rejected. A request without `Origin` (CLI, TUI, scripts) is allowed. This
   applies to the WebSocket handshake too. No wildcard CORS: for an allowed origin the daemon answers with that
   exact origin, allows the request headers `Content-Type`, `Lawlean-Client`, `Lawlean-Api-Version`,
   `Idempotency-Key`, `If-None-Match`, `Range`, and exposes `Lawlean-Api-Version`, `ETag`, `Content-Range`;
3. requires the `Lawlean-Client` header on state-changing requests and on `/v1/query`, and
   `Content-Type: application/json` on request bodies, which forces a CORS preflight; bodies over 1 MiB are
   rejected (400 `bad_request`);
4. never passes request values through a shell; stage commands are argv arrays and params are checked against
   the stage schema; path ids (`runId`, `stageId`, preset names) must match their patterns in the OpenAPI file;
5. serves files only by relative paths: it rejects `\`, `:`, empty, `.` or `..` segments, segments ending in a
   dot or space, and Windows device names (`CON`, `NUL`, `AUX`, `PRN`, `COM1`…, `LPT1`…, with or without an
   extension); it then resolves the real path (following links) and refuses anything outside the run
   directory or the dataset tree. Run files are limited to declared outputs and `logs/`.

The GUI must load its UI from a custom app origin (not `file://`). The public web viewer never talks to a local
daemon; it reads the published lawlean-data only.

### 2a. A daemon on another machine (SSH)

The daemon never listens on anything but its own `127.0.0.1`. A client on another computer reaches it through SSH, which is the
only transport and the only authentication (`lawlean-cli --host ALIAS`, `host connect`; aliases are local data in
`hosts.local.toml`, settings.json or `compute-profiles.local.toml`, never in a repository or an output):

1. The client reads the remote `out/daemon.json` over SSH. Besides `port` it holds a `token`, a random string made at each daemon
   start (the file has mode 600 from its creation). The token is kept in memory by the client, never stored in a file on the client's side, and is not
   served by any endpoint.
2. The client opens `ssh -N -L 127.0.0.1:LOCAL:127.0.0.1:PORT` (one per host; a managed process, also on Windows) and talks to
   `http://127.0.0.1:LOCAL`. Such a request has `Host: 127.0.0.1:LOCAL`, a port the daemon does not know, so the daemon accepts a
   loopback `Host` with any port only when the request carries `Lawlean-Token` equal to its token (constant-time comparison).
   A wrong or missing token, or a `Host` that is not loopback, is `403 forbidden` as before; the `Origin` rules are unchanged, so a
   web page cannot use a forward.
3. Before a client submits work it compares `health.commit` with its own checkout and refuses with both commits shown unless told
   to go on (`--allow-commit-mismatch`). Run manifests record the compute profile of a host, never its name.
4. `lawleand --detach` starts a daemon in the background and returns when it answers; a client offers it after a confirmation when
   `daemon.json` is missing or stale.
5. Results stay on the host. A client copies a run for validation with the ordinary read endpoints (`GET /v1/runs/{id}`, `.../files`,
   `.../files/{path}` with `Range`): manifest first, then the files, resumable; the copy's manifest has `pulled` (profile, time,
   complete).

## 3. Versioning

- All paths start with `/v1`. Every response carries `Lawlean-Api-Version: 1`.
- A client may send `Lawlean-Api-Version`; a different major version gives `409 api_version_mismatch`.
- Within v1, changes are additive. Clients ignore unknown fields and unknown event types.

### 3a. Command schema and choices (the run forms of the GUI)

- `GET /v1/cli/schema` serves the `lawlean.cli-schema/v1` document of `lawlean-cli schema --json` (commands, options,
  providers, environment variables). The GUI builds its run forms from it, as the TUI does.
- `GET /v1/cli/choices` serves what `lawlean-cli choices` prints: `?provider=runs&artifact=laws` for a provider with its
  arguments as further query parameters, or `?group=…&command=…&option=…` for the option a command takes. Also
  `filter` (substring of value or label) and `limit` (1..1000, default 200); `total` counts the matches before the limit.
  Providers cover models, compute profiles, directories, batches, law.go.kr targets, presets, runs and laws.
- Both are read-only `GET`s on the same loopback listener and under the same Host and Origin rules as every other path.
  They return names and workspace-relative paths read from local state, never call a paid or outside API, and never
  carry a secret: a secret environment variable is described in the schema (`secret: true`, no default), its value is
  never read.

## 4. Jobs and runs

- A job executes one stage and owns one run ([run.md](run.md)); `job_id` is the daemon's key, `run_id` the
  directory. Job status uses the run status values, plus `waiting` for a job that waits for other jobs (§4a; its `run_id`
  is null until then).
- The queue is `out/jobs.sqlite`. After a restart, `queued` jobs stay queued; `running` jobs become
  `interrupted`, and those of resumable stages are re-queued automatically. `waiting_external` jobs are
  collected when the daemon next runs.
- An `inputs` value is a run_id, or a list of them for a stage that reads several runs (16_sym_compare). A run
  the stage takes nothing from is refused.
- `inputs` not given are taken from `current/`. A missing input is `missing_input`; a corpus HEAD different
  from the lock file is `pin_mismatch`. Both are reported at submit time and no run is created.
- Secrets (API keys) come from the daemon's environment or config, never from a request body.
- The balancer limits concurrency per `resource_class` and per LLM endpoint. Anthropic batch uploads run one
  at a time.
- Submitting an LLM job can cost money: clients show the stage, scope and model before sending. An
  `Idempotency-Key` makes a retried submit return the same job. Every client (web, TUI, CLI) sends one with a job or plan and keeps
  it until the daemon answers; without an answer it reports the outcome as unknown, and repeating the submit is safe. The TUI
  and CLI keep the unanswered keys in `out/submit_keys.json` for up to 7 days.
- `base_run` in a job request asks for a partial rerun that completes an earlier run ([run.md](run.md) §3.4).
- Cancelling a job stops the whole process tree of the stage (on Windows the daemon starts each stage in its
  own job object and terminates that; elsewhere a process group). Child processes get the UTF-8 environment of
  [run.md](run.md) §3.3.
- Pausing a running job of a resumable stage stops its process tree and leaves job and run `interrupted`;
  a restart of the daemon does not start it again, `resume` does.
- A job may report structured progress (the `phase`, `workers`, `errors` … of `Progress`): the daemon gives
  every stage a directory in `LAWLEAN_PROGRESS`, written through `lawlean/platform/progress.py`. The last
  report stays readable on the finished job.
- A job may add a **peek** to its progress: `progress.peek(columns, rows, counts)`, a live excerpt of the step in
  progress (the most recent rows, at most 20, and some counts). Any process of any job may send it, not only
  analyses. The sender limits itself to one peek every ~10 s (`PEEK_EVERY`) and the payload to 16 KiB of UTF-8 (20 rows, 20 columns, 20 counts; cells at most 120 characters, column and count names 40); a new phase
  clears it. The daemon needs no extra call: `job.progress` events and `GET /v1/jobs` carry it as `progress.peek`
  (`{title, step, note, t, columns, rows, counts}`; see `Progress` in the OpenAPI file). It is the data of the
  "progress state view" tab of the job screen in the TUI and the GUI; a client without that tab ignores it. The
  last peek stays readable on the finished job.
- A run that wrote `view.json` ([view.md](view.md)) serves it at `GET /v1/runs/{id}/view` (404 `not_found`
  otherwise); the file itself is also listed and served under `files/` like any declared output. The TUI and
  the GUI build the step view and the result view from it.
- A job whose progress has `controls` takes `POST /v1/jobs/{id}/control` (hold, workers, gap) while running. The daemon adds `workers_max` to the reported `controls`, the cap of that job (largest of 16, the pool capacity of a model job and the current workers; `LAWLEAN_WORKERS_MAX` overrides), and refuses a higher `workers` naming it. A script dashboard travels as `progress.dash` (lawlean/platform/dashview.py) and a stage region as `progress.panel`. `GET /v1/jobs/{id}/samples?limit=5` returns the newest items the job read and wrote (`{t, items[{item, worker, t, input, output, note}]}`, newest first; each field at most 2 KB, secrets removed), for the Live I/O tab and for clients that reach a daemon through a forward.
  `lawgo_collect` and `lawgo_collect_all` are such jobs; both write into `data/collection/lawgo-api`, one of the
  two at a time (a collector started by hand is not counted), and need `LAWGO_OC`
  in the daemon's environment or secrets file (`missing_input` otherwise). The key is in no record or response.
- The query catalog is built by the stage `index_build` (one at a time), like `lawlean-cli index build`.
  `GET /v1/runs/{id}/files` lists a run's servable files.
- The CLI can run a stage inline without the daemon; it writes the same manifests. A run directory is worked on
  by one process at a time (the OS lock of [run.md](run.md) §3.1).

### 4a. Plans: jobs that wait for other jobs

A goal plan (`lawlean-cli flow plan`, [command flow](../../website/docs/docs/cli-reference/command-flow.en.md)) is a list of jobs
in which a job reads the output of earlier ones. The daemon takes it as one unit and keeps it going after the client has gone.

- `POST /v1/plans` with `{"steps": [...]}` (1 to 200 steps). A step is a job request ([JobRequest](daemon-openapi.yaml)) plus
  `id`, local to the plan (`s1`; letters, digits, `-`, `_`; not of the form `j` + 16 hex digits, which is a job id) and
  `depends_on`: ids of other steps, or of jobs already in the queue. It answers `201` with `{"plan_id", "steps": [{"id", "job"}]}`
  (`200` and the same plan when an `Idempotency-Key` repeats). `GET /v1/plans/{id}` gives the same document with the current
  state of each job; `POST /v1/plans/{id}/cancel` cancels every job of the plan that has not finished.
- A value `"step:<id>"` in `inputs` (artifact to run, or a list) or in `params` (an option that selects a run) names the run of
  that step or job. It also makes the job depend on it. A single `POST /v1/jobs` takes `depends_on` and `step:<job id>` values
  the same way (the dependencies are existing jobs).
- **All or nothing.** Before anything is created the daemon checks every step: stage, params (a `step:` value stands for a run
  id), scope, ids, unknown dependencies, cycles, that a `step:` value names an artifact the stage reads, and that a run named
  directly has the artifact. A step that waits for nothing is also prepared (inputs, pins); when any step is refused the whole
  request fails with the error of that step, no job is queued and no run directory is left.
- **Waiting.** A step with dependencies is stored with status `waiting` and `run_id` null; `depends_on` lists the job ids and
  `waiting_for` those that have not succeeded yet. When all of them have succeeded the daemon binds the `step:` values to the
  run ids of those jobs, prepares the run like a normal submit (so inputs not named still come from `current/`, and a
  `missing_input` or `pin_mismatch` found now makes the job `failed` with that message) and queues it. Events: `job.queued`
  when the job is created and again when it leaves `waiting`; `job.finished` when it fails or is cancelled.
- **Cascade.** When a job a waiting job depends on ends `failed` or `cancelled`, the waiting job is `cancelled` with
  `error: "dependency <job id> (<stage>) <failed|cancelled>[: <message>]"`; the jobs that depend on that one follow, and each
  reason names the job before it, so the chain leads to the first failure. An `interrupted` dependency (paused, or stopped by a
  restart) leaves its dependents waiting; they continue when it has succeeded. Cancelling a waiting job is allowed and
  cancels what depends on it the same way. Resuming a failed job does not undo the cancellation of its dependents.
- **Restart.** `waiting` jobs live in `out/jobs.sqlite` with their request, so a restart loses none of them; the usual recovery
  of `running` jobs applies to their dependencies, and the dependents are released when those finish.
- Only a job with a `stage` of the registry can be a step; a tool is a stage (`tool_...`). The balancer treats a released job
  like any other queued job, so a plan never runs more than the class limits allow.
- A model-calling step is not confirmed by the daemon (clients show the confirmation once for the whole plan before sending,
  as for a single job).

`GET /v1/cli/flow` returns the command-flow document and the goals a plan can be made for; `GET /v1/cli/plan?goal=…` returns the
plan of a goal exactly as `lawlean-cli flow plan` makes it (`choose=ARTIFACT=COMMAND`, `set=NAME=VALUE`, `reuse=true`, each
repeatable where it makes sense). **Contract for a GUI that offers "plan and submit":** read the goals from `/v1/cli/flow`, show
the plan from `/v1/cli/plan` (steps, `choices` to pick from, `placeholders` the user must fill, `reused` steps), let the user
fill the placeholders by calling `/v1/cli/plan` again with `set=`, show one confirmation that lists the model-calling steps
(`steps[].resource_class == "llm"`) once, then `POST /v1/plans` with the `jobs` of the plan and follow `GET /v1/plans/{id}` or
the events. `run_id` of a job can be null while it is `waiting`, and `status` can be `waiting`.

`GET /v1/cli/script?goal=…&shell=bash|powershell&settings=flags|json` (plus the `choose`, `set` and `reuse` of `/v1/cli/plan`)
returns the same plan as a shell script, the text `lawlean-cli flow script` prints: `{schema: "lawlean.flow-script/v1", goal,
shell, settings, script, values, env, reused, goal_existing}`. `values` are the names the user fills in at the top, `env` the
environment variables of the steps (name, summary, default, required, secret; a secret has no value, only the name and the
secrets file). Every command runs with `--print-run-id` and the next one reads the captured id. A step of a plan carries `argv`
(the command line as `{name, flag, value}`) and `env`. The docs page builds the same text in the browser from the command-flow document (the plan steps with `argv` and `env`,
the `env` descriptions and `script_text`); `tests/docs/fixtures/flow_expected_scripts.json` holds the expected text of three
goals. A model step is not given `--yes`: the command asks on the terminal (standard error, answer read from the terminal
even inside `$(...)`) and without a terminal it fails and says to add `--yes`.

## 5. Events

`GET /v1/events` upgrades to WebSocket. The first message is `hello`. Each message has `epoch` and `seq`.
To continue after a disconnect, connect with `?epoch=…&since=…`; if the daemon cannot replay from there (restart
or buffer overrun) it sends `reset`, and the client reloads jobs and runs over REST. `job.progress` is rate
limited (at most about 2 per second per job); the last value before `job.finished` is always sent.

## 6. Query

`POST /v1/query` runs one statement over the catalog (table names: [export.md](export.md) §7).

- Read-only connection, external access disabled (no file or network functions, no `COPY`, `ATTACH`, `INSTALL`
  or `SET`), then `lock_configuration` so a statement cannot turn it back on; memory and thread limits set
  by the daemon. Only `SELECT`/`WITH`.
- Parameters are bound with `?`. Results are capped by `limit` (`truncated` says so) and by a server timeout
  (`query_timeout`).
- The catalog is rebuildable from runs and may lag behind a running job.

## 7. Dataset

`GET /v1/dataset/<path>` serves the tree of [export.md](export.md) (`export.json`, `laws/…`, `index/…`) built
from the adopted runs. The viewer therefore reads local and published data with the same code; only the base
URL differs. The daemon may build files on demand and cache them; it sends `ETag` and honours
`If-None-Match`. When a `current/` pointer changes, the tree changes too: the daemon sends `current.changed`, and
clients drop their cached dataset files.

## 8. Errors

Every error body is `{"error": {"code", "message", "details"?}}` with a matching HTTP status (400, 403, 404,
409, 500).
