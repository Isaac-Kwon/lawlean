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
  directory. Job status uses the run status values.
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
  `Idempotency-Key` makes a retried submit return the same job.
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
- A job whose progress has `controls` takes `POST /v1/jobs/{id}/control` (hold, workers, gap) while running.
  `lawgo_collect` and `lawgo_collect_all` are such jobs; both write into `data/collection/lawgo-api`, one of the
  two at a time (a collector started by hand is not counted), and need `LAWGO_OC`
  in the daemon's environment or secrets file (`missing_input` otherwise). The key is in no record or response.
- The query catalog is built by the stage `index_build` (one at a time), like `lawlean-cli index build`.
  `GET /v1/runs/{id}/files` lists a run's servable files.
- The CLI can run a stage inline without the daemon; it writes the same manifests. A run directory is worked on
  by one process at a time (the OS lock of [run.md](run.md) §3.1).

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
