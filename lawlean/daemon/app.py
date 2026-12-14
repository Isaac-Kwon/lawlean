# SPDX-License-Identifier: Apache-2.0
"""The HTTP and WebSocket interface of lawleand (docs/contracts/daemon-openapi.yaml, daemon-api.md)."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import re
import threading
import time
from pathlib import Path

import duckdb
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from lawlean.platform import catalog, pins, presets, runs, stages

from .manager import ApiError, Manager, as_api_error

API_VERSION = 1
MAX_BODY = 1024 * 1024
RUN_ID = re.compile(r"^[0-9]{8}-[0-9]{6}-[a-z0-9]+([_-][a-z0-9]+)*-[0-9a-f]{4}$")
JOB_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
DEVICES = re.compile(r"^(con|nul|aux|prn|com[0-9¹²³]|lpt[0-9¹²³])(\..*)?$", re.I)
QUERY_TIMEOUT = 30.0
JOB_REQUEST = {"stage": str, "preset": str, "params": dict, "inputs": dict, "scope": dict, "base_run": str,
               "priority": int, "depends_on": list}
STEP_REQUEST = {**JOB_REQUEST, "id": str}
PLAN_REQUEST = {"steps": list}


def error_body(code: str, message: str, details=None) -> dict:
    return {"error": {"code": code, "message": message, **({"details": details} if details is not None else {})}}


def safe_parts(path: str) -> list[str]:
    """Path rules of daemon-api.md §2 item 5."""
    parts = path.split("/")
    for p in parts:
        if not p or p in (".", "..") or "\\" in p or ":" in p or "\0" in p or p.endswith((".", " ")) or DEVICES.match(p):
            raise ApiError("bad_request", "path not allowed")
    return parts


def inside(base: Path, parts: list[str]) -> Path:
    """The real file below `base`, links followed."""
    p = base.joinpath(*parts).resolve()
    if not p.is_relative_to(base.resolve()) or not p.is_file():
        raise ApiError("not_found", "no such file", 404)
    return p


class Guard:
    """Host, Origin, client header, body size and CORS checks for HTTP and WebSocket (daemon-api.md §2, §3)."""

    LOOPBACK = re.compile(r"(?:127\.0\.0\.1|localhost):\d{1,5}")

    def __init__(self, app, port: int, origins: list[str], token: str | None = None):
        self.app, self.origins = app, set(origins)
        self.hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.token = token

    def forwarded(self, headers: dict) -> bool:
        """A request that arrives through an SSH port forward carries the loopback port of the client's side as its Host.
        It is accepted only with the daemon's token, which a web page cannot know (daemon-api.md section 2)."""
        host, sent = headers.get("host") or "", headers.get("lawlean-token") or ""
        return bool(self.token and sent and self.LOOPBACK.fullmatch(host) and hmac.compare_digest(sent.encode("latin-1"), self.token.encode("latin-1")))

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        origin = headers.get("origin")
        cors = {}
        if origin is not None and origin != "null" and origin in self.origins:
            cors = {"Access-Control-Allow-Origin": origin, "Vary": "Origin",
                    "Access-Control-Expose-Headers": "Lawlean-Api-Version, ETag, Content-Range"}

        async def reject(status: int, code: str, message: str):
            if scope["type"] == "websocket":
                await receive()
                return await send({"type": "websocket.close", "code": 1008})
            res = JSONResponse(error_body(code, message), status, {"Lawlean-Api-Version": str(API_VERSION), **cors})
            return await res(scope, receive, send)

        if headers.get("host") not in self.hosts and not self.forwarded(headers):
            return await reject(403, "forbidden", "Host not allowed")
        if origin is not None and (origin == "null" or origin not in self.origins):
            return await reject(403, "forbidden", "Origin not allowed")
        version = headers.get("lawlean-api-version")
        if version and version.split(".")[0] != str(API_VERSION):
            return await reject(409, "api_version_mismatch", f"this daemon speaks v{API_VERSION}")
        if scope["type"] == "websocket":
            return await self.app(scope, receive, send)

        method = scope["method"]
        if method == "OPTIONS" and cors:
            res = Response(status_code=204, headers={
                **cors, "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE",
                "Access-Control-Allow-Headers":
                    "Content-Type, Lawlean-Client, Lawlean-Api-Version, Idempotency-Key, If-None-Match, Range"})
            return await res(scope, receive, send)
        if (method not in ("GET", "HEAD") or scope["path"] == "/v1/query") and not headers.get("lawlean-client"):
            return await reject(403, "forbidden", "Lawlean-Client header required")
        body = b""
        while True:
            message = await receive()
            body += message.get("body", b"")
            if len(body) > MAX_BODY:
                return await reject(400, "bad_request", "request body over 1 MiB")
            if not message.get("more_body"):
                break
        if body and headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            return await reject(400, "bad_request", "Content-Type must be application/json")
        sent = False

        async def replay():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        async def with_headers(message):
            if message["type"] == "http.response.start":
                extra = {"Lawlean-Api-Version": str(API_VERSION), **cors}
                added = [(k.lower().encode(), v.encode("latin-1")) for k, v in extra.items()]
                message = {**message, "headers": [*message.get("headers", []), *added]}
            await send(message)

        return await self.app(scope, replay, with_headers)


async def body_of(request: Request, allowed: dict, required: tuple = ()) -> dict:
    raw = await request.body()
    try:
        doc = json.loads(raw or b"null")
    except ValueError:
        raise ApiError("bad_request", "body is not JSON") from None
    if not isinstance(doc, dict):
        raise ApiError("bad_request", "body must be a JSON object")
    return check_fields(doc, allowed, required)


def check_fields(doc: dict, allowed: dict, required: tuple = ()) -> dict:
    for k, v in doc.items():
        if k not in allowed or not isinstance(v, allowed[k]) or (isinstance(v, bool) and allowed[k] is not bool):
            raise ApiError("bad_request", f"field {k!r} is unknown or has the wrong type")
    missing = [k for k in required if k not in doc]
    if missing:
        raise ApiError("bad_request", f"missing field(s): {', '.join(missing)}")
    return doc


def check_run_id(run_id: str) -> str:
    if not RUN_ID.match(run_id):
        raise ApiError("bad_request", "not a run id")
    return run_id


def check_job_id(job_id: str) -> str:
    if not JOB_ID.match(job_id):
        raise ApiError("bad_request", "not a job id")
    return job_id


def limit_of(value: int) -> int:
    if not 1 <= value <= 500:
        raise ApiError("bad_request", "limit must be 1..500")
    return value


def create_app(manager: Manager, port: int, origins: list[str], health: dict, shutdown, token: str | None = None) -> Guard:
    cfg, store = manager.cfg, manager.store
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    dataset_lock = threading.Lock()

    @api.exception_handler(ApiError)
    async def _api_error(request, e: ApiError):
        return JSONResponse(error_body(e.code, e.message, e.details), e.http)

    @api.exception_handler(StarletteHTTPException)
    async def _http_error(request, e):
        code = "not_found" if e.status_code in (404, 405) else "bad_request"
        return JSONResponse(error_body(code, str(e.detail)), e.status_code)

    @api.exception_handler(RequestValidationError)
    async def _invalid(request, e):
        return JSONResponse(error_body("bad_request", "invalid request", [str(x["loc"]) for x in e.errors()]), 400)

    @api.exception_handler(Exception)
    async def _internal(request, e):
        return JSONResponse(error_body("internal", f"{type(e).__name__}: {e}"), 500)

    def run_or_404(run_id: str) -> runs.Run:
        check_run_id(run_id)
        run = next((r for r in store.all() if r.id == run_id), None)
        if not run:
            raise ApiError("not_found", f"no run {run_id}", 404)
        return run

    def stage_or_404(stage_id: str) -> stages.Stage:
        if stage_id not in stages.BY_ID:
            raise ApiError("not_found", f"no stage {stage_id}", 404)
        return stages.BY_ID[stage_id]

    # ---------- meta ----------

    @api.get("/v1/health")
    def get_health():
        return health

    @api.get("/v1/resources")
    def get_resources():
        return manager.resources()

    @api.post("/v1/shutdown")
    async def post_shutdown(request: Request):
        await body_of(request, {})
        shutdown()
        return Response(status_code=202)

    # ---------- command schema and choices (the GUI run forms) ----------

    @api.get("/v1/cli/schema")
    def get_cli_schema():
        """The lawlean.cli-schema/v1 document of `lawlean-cli schema --json`: groups, providers, commands, options and
        environment variables. It holds no live values; a secret variable is described, never read."""
        from lawlean.cli import schema as cli_schema
        return cli_schema.document()

    @api.get("/v1/cli/choices")
    def get_cli_choices(request: Request, provider: str | None = None, group: str | None = None,
                        command: str | None = None, option: str | None = None, filter: str | None = None,
                        limit: int = 200):
        """The values `lawlean-cli choices` prints. Name a choice `provider` (with its own arguments as further query
        parameters, e.g. `artifact=laws`), or the option it is for: `group`, `command` and `option`. `filter` keeps
        values and labels that contain the text; `limit` is 1..1000. Values are names and workspace-relative
        paths, read from local state; the API of an outside service is never called."""
        from lawlean.cli import groups as cli_groups, providers as cli_providers
        if not 1 <= limit <= 1000:
            raise ApiError("bad_request", "limit must be 1..1000")
        extra = {k: v for k, v in request.query_params.items()
                 if k not in ("provider", "group", "command", "option", "filter", "limit")}
        if any(not re.fullmatch(r"[a-z_]{1,40}", k) or len(v) > 200 for k, v in extra.items()):
            raise ApiError("bad_request", "provider arguments are lower-case names with values of at most 200 characters")
        try:
            if provider:
                if provider not in cli_providers.PROVIDERS:
                    raise ApiError("not_found", f"no choice provider {provider!r}", 404)
                items = cli_providers.choices(cfg, provider, **extra)
                res = {"provider": provider, "where": cli_providers.PROVIDERS[provider].where, "free_text": None,
                       "free_text_kind": None}
            elif group and command and option:
                res = cli_groups.resolve_choices(cfg, group, command, option, extra)
                items = res.pop("items")
            else:
                raise ApiError("bad_request", "give provider, or group, command and option")
        except KeyError as e:
            raise ApiError("not_found", str(e.args[0]), 404) from None
        if filter:
            f = filter.lower()
            items = [i for i in items if f in i["value"].lower() or f in i["label"].lower()]
        return {**res, "items": items[:limit], "total": len(items)}

    @api.get("/v1/cli/flow")
    def get_cli_flow():
        """The lawlean.command-flow/v1 document (what each command reads and writes) and the goals a plan can be made for."""
        from lawlean.cli import flow as cflow
        flow = cflow.build_flow()
        return {"flow": flow, "goals": cflow.goals(flow)}

    @api.get("/v1/cli/plan")
    async def get_cli_plan(request: Request, goal: str, reuse: bool = False):
        """The lawlean.flow-plan/v1 plan of a goal (a command id or `artifact:<name>`), as `lawlean-cli flow plan` makes it:
        `choose=ARTIFACT=COMMAND` and `set=NAME=VALUE` (repeatable), `reuse=true` for `--reuse-runs` (the daemon's run
        registry). Its `jobs` are the steps of `POST /v1/plans`; `placeholders` lists what the caller still has to fill in."""
        from lawlean.cli import flowplan
        from lawlean.platform import executor

        def make():
            q = request.query_params
            return flowplan.build(cfg, flowplan.parse_goal(goal), flowplan.parse_pairs(q.getlist("choose"), "choose"),
                                  flowplan.parse_pairs(q.getlist("set"), "set"), reuse)
        try:
            return await run_in_threadpool(make)
        except (executor.StageError, KeyError) as e:
            raise ApiError("not_found" if isinstance(e, KeyError) else "invalid_params", str(e.args[0])) from None

    @api.get("/v1/cli/script")
    async def get_cli_script(request: Request, goal: str, reuse: bool = False, shell: str = "bash", settings: str = "flags"):
        """The plan of a goal (the query of /v1/cli/plan) as a script, as `lawlean-cli flow script` writes it: `shell` is
        bash or powershell, `settings` is flags or json. -> lawlean.flow-script/v1 with `script`, the `values` the user
        supplies (variables at the top) and the `env` the script mentions (a secret is named, never given)."""
        from lawlean.cli import flowplan
        from lawlean.platform import executor

        def make():
            q = request.query_params
            plan = flowplan.build(cfg, flowplan.parse_goal(goal), flowplan.parse_pairs(q.getlist("choose"), "choose"),
                                  flowplan.parse_pairs(q.getlist("set"), "set"), reuse)
            return flowplan.script_doc(plan, shell, settings)
        try:
            return await run_in_threadpool(make)
        except (executor.StageError, KeyError) as e:
            raise ApiError("not_found" if isinstance(e, KeyError) else "invalid_params", str(e.args[0])) from None

    # ---------- stages, runs ----------

    @api.get("/v1/stages")
    def list_stages():
        return {"items": [s.spec() for s in stages.STAGES]}

    @api.get("/v1/stages/{stage_id}")
    def get_stage(stage_id: str):
        return stage_or_404(stage_id).spec()

    @api.get("/v1/runs")
    def list_runs(stage: str | None = None, status: str | None = None, limit: int = 50, cursor: str | None = None):
        limit = limit_of(limit)
        found = [r for r in reversed(store.all())
                 if (not stage or r.stage == stage) and (not status or r.status == status)]
        if cursor:
            after = tuple(cursor.split("|", 1))
            found = [r for r in found if (r.m["created_at"], r.id) < after]
        page = found[:limit]
        nxt = f"{page[-1].m['created_at']}|{page[-1].id}" if len(found) > limit else None
        return {"items": [manager.summary(r) for r in page], "next_cursor": nxt}

    @api.get("/v1/runs/{run_id}")
    def get_run(run_id: str):
        return run_or_404(run_id).m

    @api.get("/v1/runs/{run_id}/files")
    def list_run_files(run_id: str):
        """What `files/{path}` serves: declared outputs (directories file by file) and logs."""
        run = run_or_404(run_id)
        items = []

        def add(base: Path, rel: str, artifact: str) -> None:
            try:
                f = inside(base, safe_parts(rel))
            except ApiError:
                return                      # not servable, so not listed
            items.append({"path": rel, "bytes": f.stat().st_size, "artifact": artifact})

        for o in run.m["outputs"]:
            name = o["path"].rstrip("/")
            if o["path"].endswith("/"):
                for rel, _ in runs.dir_listing(run.root / name):
                    add(run.root, f"{name}/{rel}", o["artifact"])
            else:
                add(run.root, name, o["artifact"])
        for rel, _ in runs.dir_listing(run.dir / "logs"):
            add(run.dir, f"logs/{rel}", "log")
        return {"items": items}

    @api.get("/v1/runs/{run_id}/view")
    def get_run_view(run_id: str):
        """The run's view.json (docs/contracts/view.md): steps, outputs and how to show the result."""
        from lawlean.platform import view
        doc = view.load(run_or_404(run_id).root)
        if doc is None:
            raise ApiError("not_found", "this run has no view.json", 404)
        return doc

    @api.get("/v1/runs/{run_id}/files/{path:path}")
    def get_run_file(run_id: str, path: str):
        run = run_or_404(run_id)
        parts = safe_parts(path)
        if parts[0] == "logs" and len(parts) > 1:
            return FileResponse(inside(run.dir, parts), media_type="application/octet-stream")
        for o in run.m["outputs"]:
            name = o["path"].rstrip("/")
            declared = path.startswith(name + "/") if o["path"].endswith("/") else path == name
            if declared:
                return FileResponse(inside(run.root, parts), media_type="application/octet-stream")
        raise ApiError("not_found", "not a declared output or log of this run", 404)

    @api.get("/v1/current")
    def get_current():
        return manager.pointers()

    @api.put("/v1/current/{stage_id}")
    async def put_current(stage_id: str, request: Request):
        stage_or_404(stage_id)
        doc = await body_of(request, {"run_id": str}, ("run_id",))
        run = run_or_404(doc["run_id"])
        if run.stage != stage_id:
            raise ApiError("conflict", f"run {run.id} is a {run.stage} run", 409)
        try:
            store.adopt(run, pins.pinned())
        except runs.RunError as e:
            raise ApiError("conflict", str(e), 409) from None
        manager.wake.set()
        return Response(status_code=204)

    # ---------- jobs ----------

    @api.get("/v1/jobs")
    def list_jobs(status: str | None = None, limit: int = 50, cursor: str | None = None):
        if cursor and not cursor.isdigit():
            raise ApiError("bad_request", "bad cursor")
        rows, nxt = manager.queue.page(status, limit_of(limit), int(cursor) if cursor else None)
        return {"items": [manager.view(j) for j in rows], "next_cursor": str(nxt) if nxt else None}

    @api.post("/v1/jobs")
    async def submit_job(request: Request):
        doc = await body_of(request, JOB_REQUEST, ("stage",))
        job, _ = await run_in_threadpool(manager.submit, doc, request.headers.get("idempotency-key"))
        return JSONResponse(job, 201)

    @api.post("/v1/plans")
    async def submit_plan(request: Request):
        doc = await body_of(request, PLAN_REQUEST, ("steps",))
        steps = []
        for i, st in enumerate(doc["steps"]):
            if not isinstance(st, dict):
                raise ApiError("bad_request", f"steps[{i}] must be an object")
            try:
                steps.append(check_fields(st, STEP_REQUEST, ("id", "stage")))
            except ApiError as e:
                raise ApiError(e.code, f"steps[{i}]: {e.message}") from None
        plan = await run_in_threadpool(manager.submit_plan, steps, request.headers.get("idempotency-key"))
        created = plan.pop("created")
        return JSONResponse(plan, 201 if created else 200)

    @api.get("/v1/plans/{plan_id}")
    def get_plan(plan_id: str):
        return manager.plan_view(check_job_id(plan_id))

    @api.post("/v1/plans/{plan_id}/cancel")
    async def cancel_plan(plan_id: str, request: Request):
        await body_of(request, {})
        return await run_in_threadpool(manager.cancel_plan, check_job_id(plan_id))

    @api.get("/v1/jobs/{job_id}")
    def get_job(job_id: str):
        return manager.view(manager.job(check_job_id(job_id)))

    @api.get("/v1/jobs/{job_id}/samples")
    def job_samples(job_id: str, limit: int = 5):
        """Samples of what the job reads and writes (Live I/O tab), newest first; docs/contracts/view.md section 7."""
        return manager.samples(check_job_id(job_id), limit)

    @api.post("/v1/jobs/{job_id}/cancel")
    async def cancel_job(job_id: str, request: Request):
        await body_of(request, {})
        return await run_in_threadpool(manager.cancel, check_job_id(job_id))

    @api.post("/v1/jobs/{job_id}/resume")
    async def resume_job(job_id: str, request: Request):
        await body_of(request, {})
        return await run_in_threadpool(manager.resume, check_job_id(job_id))

    @api.post("/v1/jobs/{job_id}/pause")
    async def pause_job(job_id: str, request: Request):
        return await run_in_threadpool(manager.pause, check_job_id(job_id))

    @api.post("/v1/jobs/{job_id}/control")
    async def control_job(job_id: str, request: Request):
        changes = await body_of(request, {"paused": bool, "workers": int, "gap": (int, float)})
        return await run_in_threadpool(manager.control, check_job_id(job_id), changes)

    # ---------- presets ----------

    def check_preset_name(name: str) -> str:
        if not presets.NAME.match(name):
            raise ApiError("bad_request", "bad preset name")
        return name

    @api.get("/v1/presets")
    def list_presets():
        return {"items": [{"name": n, "stage": p.get("stage"), "params": p.get("params", {}),
                           **({"description": p["description"]} if p.get("description") else {})}
                          for n, p in sorted(presets.all_presets(cfg).items())]}

    @api.put("/v1/presets/{name}")
    async def put_preset(name: str, request: Request):
        check_preset_name(name)
        doc = await body_of(request, {"name": str, "stage": str, "params": dict, "description": str},
                            ("name", "stage", "params"))
        if doc["name"] != name:
            raise ApiError("bad_request", "name differs from the path")
        stage_or_404(doc["stage"])
        try:
            presets.save(cfg, name, doc["stage"], doc["params"], doc.get("description", ""))
        except presets.PresetError as e:
            raise as_api_error(e) from None
        return Response(status_code=204)

    @api.delete("/v1/presets/{name}")
    def delete_preset(name: str):
        p = cfg.out / "presets" / f"{check_preset_name(name)}.json"
        if not p.is_file():
            raise ApiError("not_found", "no saved preset of that name (config presets are read only)", 404)
        p.unlink()
        return Response(status_code=204)

    # ---------- query ----------

    def run_query(doc: dict) -> dict:
        limit = doc.get("limit", 1000)
        params = doc.get("params", [])
        if len(doc["sql"]) > 20000 or not 1 <= limit <= 100000 or any(isinstance(x, (dict, list)) for x in params):
            raise ApiError("bad_request", "sql, params or limit out of range")
        try:
            con = catalog.connect(cfg, {"memory_limit": str(cfg.daemon.get("query_memory", "1GB")),
                                        "threads": int(cfg.daemon.get("query_threads", 4))})
        except (catalog.CatalogError, duckdb.Error) as e:
            raise ApiError("query_error", str(e)) from None
        timed_out = threading.Event()

        def interrupt():
            timed_out.set()
            con.interrupt()

        timer = threading.Timer(float(cfg.daemon.get("query_timeout", QUERY_TIMEOUT)), interrupt)
        timer.start()
        try:
            t0 = time.perf_counter()
            stmts = duckdb.extract_statements(doc["sql"])
            if len(stmts) != 1 or stmts[0].type != duckdb.StatementType.SELECT:
                raise ApiError("query_error", "only a single SELECT statement is allowed")
            cur = con.execute(stmts[0], params)
            rows = cur.fetchmany(limit + 1)
            columns = [{"name": c[0], "type": str(c[1])} for c in cur.description]
            ms = (time.perf_counter() - t0) * 1000
        except duckdb.Error as e:
            raise ApiError("query_timeout" if timed_out.is_set() else "query_error", str(e)) from None
        finally:
            timer.cancel()
            con.close()
        safe = json.loads(json.dumps(rows[:limit], default=str))
        return {"columns": columns, "rows": safe, "truncated": len(rows) > limit, "elapsed_ms": round(ms, 1)}

    @api.post("/v1/query")
    async def query(request: Request):
        doc = await body_of(request, {"sql": str, "params": list, "limit": int}, ("sql",))
        return await run_in_threadpool(run_query, doc)

    # ---------- dataset ----------

    def dataset_tree() -> Path:
        """The export tree of the adopted runs, built once per combination of pointers, code and corpus."""
        from lawlean.export.build import export, tree_key
        from lawlean.export.sources import assign, open_run
        found = [store.current(s) for s in ("01_enumerate", "02_build_graph")]
        if not all(found):
            raise ApiError("not_found", "no adopted 01_enumerate and 02_build_graph runs yet", 404)
        sym = store.current("13_sym_run")
        ids = [r.id for r in [*found, sym] if r]
        try:
            corpus = cfg.corpus("legalize-kr")
        except FileNotFoundError:
            corpus = None          # the tree then has no source/ files
        commit = runs.code_info()["commit"]
        dest = cfg.out / "cache" / "dataset" / tree_key(ids, commit, corpus)
        with dataset_lock:
            if not (dest / "export.json").is_file():
                try:
                    export(dest, assign([open_run(i, cfg.out) for i in ids]), None, commit,
                           log=lambda m: None, corpus=corpus)
                except Exception as e:  # noqa: BLE001
                    raise ApiError("internal", f"export failed: {e}", 500) from None
        return dest

    @api.get("/v1/dataset/{path:path}")
    def get_dataset(path: str, request: Request):
        parts = safe_parts(path)
        f = inside(dataset_tree(), parts)
        data = f.read_bytes()
        etag = '"' + hashlib.sha256(data).hexdigest()[:32] + '"'
        if request.headers.get("if-none-match") == etag:
            return Response(status_code=304, headers={"ETag": etag})
        kind = {".json": "application/json", ".jsonl": "application/x-ndjson",
                ".tsv": "text/tab-separated-values"}.get(f.suffix, "text/plain")
        return Response(data, media_type=kind, headers={"ETag": etag})

    # ---------- events ----------

    @api.websocket("/v1/events")
    async def events(ws: WebSocket):
        await ws.accept()
        loop = asyncio.get_running_loop()
        inbox: asyncio.Queue = asyncio.Queue()

        def deliver(ev):
            loop.call_soon_threadsafe(inbox.put_nowait, ev)

        q = ws.query_params
        since = int(q["since"]) if q.get("since", "").isdigit() else None
        replay, reset, seq = manager.hub.subscribe(deliver, q.get("epoch"), since)

        def meta(kind, data):
            return {"epoch": manager.hub.epoch, "seq": seq, "type": kind, "time": runs.now(), "data": data}

        async def pump():
            await ws.send_json(meta("hello", health))
            if reset:
                await ws.send_json(meta("reset", {}))
            for ev in replay:
                await ws.send_json(ev)
            while True:
                await ws.send_json(await inbox.get())

        async def watch_close():
            while (await ws.receive())["type"] != "websocket.disconnect":
                pass

        tasks = [asyncio.create_task(pump()), asyncio.create_task(watch_close())]
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        except (WebSocketDisconnect, asyncio.CancelledError):
            pass
        finally:
            manager.hub.unsubscribe(deliver)
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    return Guard(api, port, origins, token)
