# Daemon API (lawleand)

The CLI, TUI and GUI are clients of one local daemon. Paths and bodies:
[daemon-openapi.yaml](daemon-openapi.yaml) (draft). This page holds the rules the OpenAPI file cannot express.

## 1. Binding and discovery

- Listens on `127.0.0.1` only (default port 8765). No option to bind another address.
- On start the daemon writes `out/daemon.json` `{"pid", "port", "version", "api_version", "started_at"}` and
  removes it on clean exit. Clients read it, then call `/v1/health` and compare `workspace`.
- One daemon per workspace; a second start finds the live one and exits.
- Closing a client never stops a job.

## 2. No authentication, but not open to web pages

There are no accounts or tokens. Any local process of the machine can use the API. A web page in the user's
browser must not be able to, so the daemon:

1. rejects requests whose `Host` is not `127.0.0.1:<port>` or `localhost:<port>` (DNS rebinding);
2. rejects any `Origin` not in the allow list (the GUI's app origin, plus origins set in the config for
   development); `Origin: null` is rejected. This applies to the WebSocket handshake too. No wildcard CORS;
3. requires the `Lawlean-Client` header on state-changing requests and on `/v1/query`, and
   `Content-Type: application/json` on request bodies, which forces a CORS preflight;
4. never passes request values through a shell; stage commands are argv arrays and params are checked against
   the stage schema;
5. resolves file paths and refuses anything outside the run directory or dataset root.

The GUI must load its UI from a custom app origin (not `file://`).

## 3. Versioning

- All paths start with `/v1`. Every response carries `Lawlean-Api-Version: 1`.
- A client may send `Lawlean-Api-Version`; a different major version gives `409 api_version_mismatch`.
- Within v1, changes are additive. Clients ignore unknown fields and unknown event types.

## 4. Jobs and runs

- A job executes one stage and owns one run ([run.md](run.md)); `job_id` is the daemon's key, `run_id` the
  directory. Job status uses the run status values.
- The queue is `out/jobs.sqlite`. After a restart, `queued` jobs stay queued; `running` jobs become
  `interrupted`, and those of resumable stages are re-queued automatically. `waiting_external` jobs are
  collected when the daemon next runs.
- `inputs` not given are taken from `current/`. A missing input is `missing_input`; a corpus HEAD different
  from the lock file is `pin_mismatch`. Both are reported at submit time and no run is created.
- Secrets (API keys) come from the daemon's environment or config, never from a request body.
- The balancer limits concurrency per `resource_class` and per LLM endpoint. Anthropic batch uploads run one
  at a time.
- Submitting an LLM job can cost money: clients show the stage, scope and model before sending. An
  `Idempotency-Key` makes a retried submit return the same job.
- The CLI can run a stage inline without the daemon; it writes the same manifests. A run directory is worked on
  by one process at a time (lock file in the run directory).

## 5. Events

`GET /v1/events` upgrades to WebSocket. The first message is `hello`. Each message has `epoch` and `seq`.
To continue after a disconnect, connect with `?epoch=…&since=…`; if the daemon cannot replay from there (restart
or buffer overrun) it sends `reset`, and the client reloads jobs and runs over REST. `job.progress` is rate
limited (at most about 2 per second per job); the last value before `job.finished` is always sent.

## 6. Query

`POST /v1/query` runs one statement over the catalog (table names: [export.md](export.md) §7).

- Read-only connection, external access disabled (no file or network functions, no `COPY`, `ATTACH`, `INSTALL`
  or `SET`). Only `SELECT`/`WITH`.
- Parameters are bound with `?`. Results are capped by `limit` (`truncated` says so) and by a server timeout
  (`query_timeout`).
- The catalog is rebuildable from runs and may lag behind a running job.

## 7. Dataset

`GET /v1/dataset/<path>` serves the tree of [export.md](export.md) (`export.json`, `laws/…`, `index/…`) built
from the adopted runs. The viewer therefore reads local and published data with the same code; only the base
URL differs. The daemon may build files on demand and cache them; it sends `ETag`.

## 8. Errors

Every error body is `{"error": {"code", "message", "details"?}}` with a matching HTTP status (400, 403, 404,
409, 500).
