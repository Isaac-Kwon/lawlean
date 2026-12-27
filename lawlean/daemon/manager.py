# SPDX-License-Identifier: Apache-2.0
"""The job manager: submit, schedule under the resource balancer, watch workers, recover after a restart."""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import threading
import time
from collections import Counter
from urllib.parse import urlsplit

import psutil

from lawlean.platform import config, executor, partial, pins, presets, progress, runs, stages

from .events import Hub
from .proc import Tree
from .queue import Queue

TICK = 0.3
PAUSED = "paused by the user"
ACTIVE = ("waiting", "queued", "running", "waiting_external")
STEP = "step:"                                    # an input or parameter value "step:<id>": the run of that job
LOCAL_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,31}$")
JOB_ID_FORM = re.compile(r"^j[0-9a-f]{16}$")      # what the queue generates; a plan-local step id never has this form
MAX_STEPS = 200


def step_refs(req: dict) -> list[str]:
    """The ids named by ``"step:<id>"`` values of ``inputs`` and ``params`` (a string, or a list of strings)."""
    found: list[str] = []
    for key in ("inputs", "params"):
        for value in (req.get(key) or {}).values():
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, str) and item.startswith(STEP) and item[len(STEP):] not in found:
                    found.append(item[len(STEP):])
    return found


class Ident(dict):
    """A mapping for ``bind_steps``: the listed ids are replaced, any other id stays as it is (or becomes ``fill``)."""

    def __init__(self, fill: str | None = None, known: dict | None = None, prefix: str = ""):
        super().__init__({k: prefix + v for k, v in (known or {}).items()})
        self.fill, self.prefix = fill, prefix

    def __missing__(self, key: str) -> str:
        return self.fill if self.fill is not None else self.prefix + key


def bind_steps(req: dict, mapping: dict[str, str]) -> dict:
    """``req`` with every ``"step:<id>"`` value of ``inputs`` and ``params`` replaced through ``mapping``."""
    def one(item):
        if isinstance(item, str) and item.startswith(STEP):
            return mapping[item[len(STEP):]]
        return item

    out = dict(req)
    for key in ("inputs", "params"):
        if key in out and isinstance(out[key], dict):
            out[key] = {k: [one(i) for i in v] if isinstance(v, list) else one(v) for k, v in out[key].items()}
    return out


class ApiError(Exception):
    def __init__(self, code: str, message: str, http: int = 400, details=None):
        super().__init__(message)
        self.code, self.message, self.http, self.details = code, message, http, details


def as_api_error(e: Exception) -> ApiError:
    msg = str(e.args[0] if isinstance(e, KeyError) and e.args else e)
    if isinstance(e, pins.PinError):
        return ApiError("pin_mismatch", msg, 409)
    if msg.startswith("missing_input"):
        return ApiError("missing_input", msg, 409)
    if msg.startswith("bad params") or isinstance(e, (presets.PresetError, partial.ScopeError)):
        return ApiError("invalid_params", msg)
    if isinstance(e, KeyError) or msg.startswith("no run matches"):
        return ApiError("not_found", msg, 404)
    return ApiError("bad_request", msg)


class Limits:
    """Balancer settings: [daemon] of the config files."""

    def __init__(self, doc: dict):
        cpus = os.cpu_count() or 2
        self.classes = {"cpu": max(1, cpus // 2), "io": 4, "llm": 4, "lean": 1, **doc.get("limits", {})}
        self.per_endpoint = int(doc.get("llm_per_endpoint", 1))       # one job already sends `workers` requests
        self.endpoints = dict(doc.get("endpoints", {}))
        self.cpu_cap = float(doc.get("cpu_percent", 90))
        self.mem_cap = float(doc.get("mem_percent", 90))

    def endpoint(self, name: str) -> int:
        return int(self.endpoints.get(name, self.per_endpoint))


def llm_endpoint(stage: stages.Stage, params: dict) -> tuple[str, bool]:
    """(endpoint key, is an Anthropic batch upload) of a job."""
    if stage.id in ("lawgo_collect", "lawgo_collect_all", "inforce_fetch"):
        return "law.go.kr", False                # one collection at a time: the pace and the quota are shared
    if stage.id == "index_build":
        return "catalog", False                  # one writer of out/index at a time
    if stage.resource_class != "llm":
        return "", False
    if stage.id == "tool_llm_ir_batch_run":      # waits for Anthropic: it must not hold the local model server's slot
        return "anthropic", False
    # the ladder names its small-model server nemotron_backend/nemotron_host: a remote API there is not the local ollama
    backend = params.get("backend") or params.get("nemotron_backend") or (
        "pool" if os.environ.get("LAWLEAN_BACKENDS") else (os.environ.get("LAWLEAN_BACKEND") or "ollama").lower())
    batch = backend == "anthropic" and stage.id == "13_sym_run" and not params.get("sync")
    host = params.get("host") or params.get("nemotron_host")
    if host and backend not in ("anthropic", "pool"):
        return f"{backend}@{urlsplit(host if '//' in host else '//' + host).netloc or host}", batch
    return backend, batch


class Manager:
    def __init__(self, cfg: config.Config, hub: Hub | None = None, worker_argv: list[str] | None = None):
        self.cfg, self.hub = cfg, hub or Hub()
        self.worker_argv = worker_argv or [sys.executable, "-m", "lawlean.daemon.worker"]
        self.limits = Limits(cfg.daemon)
        self.store = runs.Store(cfg.out, cfg.workspace)
        self.queue = Queue(cfg.out / "jobs.sqlite")
        self.lock = threading.RLock()
        self.procs: dict[str, Tree] = {}
        self.state: dict[str, dict] = {}         # job_id -> log offset, progress
        self.wake = threading.Event()
        self.stopping = False
        self.stopping_as: dict[str, str] = {}    # killed by cancel or pause, the run not yet marked
        self.thread: threading.Thread | None = None
        self.current = self.pointers()
        self._resources_at = 0.0
        psutil.cpu_percent(None)

    # ---------- views ----------

    def run_of(self, job: dict) -> runs.Run | None:
        if not job["run_id"]:
            return None                          # a waiting job has no run yet
        return runs.read(self.cfg.out / "runs" / job["run_id"] / "manifest.json", self.cfg.workspace)

    def view(self, job: dict) -> dict:
        out = {k: job[k] for k in ("job_id", "stage", "status", "resource_class", "priority", "run_id",
                                   "base_run", "created_at", "started_at", "ended_at", "error")}
        out["params"] = job["params"] or {}
        if job["scope"]:
            out["scope"] = job["scope"]
        if job.get("depends_on"):
            out["depends_on"] = list(job["depends_on"])
            if job["status"] == "waiting":
                out["waiting_for"] = [d for d in job["depends_on"] if (self.queue.get(d) or {}).get("status") != "succeeded"]
        for key in ("plan_id", "step"):
            if job.get(key):
                out[key] = job[key]
        reported = self.state.get(job["job_id"], {}).get("progress") \
            or (progress.read(self.cfg.out / "runs" / job["run_id"] / "progress") if job["run_id"] else None)
        if reported:
            out["progress"] = self._with_cap(job, reported)
        return out

    @staticmethod
    def _with_cap(job: dict, reported: dict) -> dict:
        """The job's controls say how many workers it may be given (platform/workercap.py)."""
        ctl = reported.get("controls")
        if not ctl:
            return reported
        from lawlean.platform import workercap
        llm = stages.get(job["stage"]).resource_class == "llm"
        return {**reported, "controls": {**ctl, "workers_max": workercap.cap(ctl.get("workers") or 0, llm)}}

    def job(self, job_id: str) -> dict:
        job = self.queue.get(job_id)
        if not job:
            raise ApiError("not_found", f"no job {job_id}", 404)
        return job

    def resources(self) -> dict:
        running = Counter(j["resource_class"] for j in self.queue.with_status("running"))
        return {"cpu_percent": psutil.cpu_percent(None), "mem_percent": psutil.virtual_memory().percent,
                "classes": {k: {"running": running[k], "limit": int(v)} for k, v in self.limits.classes.items()}}

    def summary(self, run: runs.Run) -> dict:
        cur = self.store.pointer(run.stage)
        out = {"run_id": run.id, "stage": run.stage, "status": run.status, "origin": run.m["origin"],
               "created_at": run.m["created_at"], "ended_at": run.m.get("ended_at"),
               "current": (cur.is_file() and cur.read_text(encoding="utf-8").strip() == run.id)
               or run.id in runs.variant_current_ids(self.cfg.out).values(),
               "model": (run.m.get("model") or {}).get("name")}
        if run.m.get("counts"):
            out["counts"] = run.m["counts"]
        return out

    # ---------- submit, cancel, resume ----------

    def submit(self, req: dict, idem_key: str | None = None) -> tuple[dict, bool]:
        """-> (job, created). Problems with params, inputs or pins are reported and no run is created."""
        if req.get("depends_on") or step_refs(req):
            doc = self.submit_plan([{**req, "id": "step"}], idem_key, single=True)
            return doc["steps"][0]["job"], doc["created"]
        with self.lock:
            if self.stopping:
                raise ApiError("conflict", "the daemon is shutting down", 409)
            body = runs.dumps(req)
            if idem_key:
                old = self.queue.by_key(idem_key)
                if old:
                    if old["request"] != body:
                        raise ApiError("conflict", "Idempotency-Key was used for another request", 409)
                    return self.view(old), False
            priority = req.get("priority") or 0
            if not -2 ** 63 <= priority < 2 ** 63:                 # SQLite INTEGER
                raise ApiError("invalid_params", "priority is out of range")
            try:
                stage = stages.get(req["stage"])
                params = presets.load(self.cfg, req["preset"], stage.id) if req.get("preset") else {}
                params.update(req.get("params") or {})
                run = self.prepare(stage, params, req)
            except ApiError:
                raise
            except Exception as e:  # noqa: BLE001
                raise as_api_error(e) from None
            endpoint, batch = llm_endpoint(stage, run.m["params"])
            job_id = self.queue.add(run_id=run.id, stage=stage.id, status="queued",
                                    resource_class=stage.resource_class, priority=priority,
                                    created_at=run.m["created_at"], params=run.m["params"], scope=run.m.get("scope"),
                                    base_run=run.m.get("base_run"), idem_key=idem_key, request=body,
                                    endpoint=endpoint, batch=int(batch))
            job = self.view(self.queue.get(job_id))
            self.hub.publish("job.queued", job, job_id)
        self.wake.set()
        return job, True

    # ---------- plans: jobs that wait for other jobs ----------

    def _check_step(self, step: dict) -> tuple[stages.Stage, dict]:
        """Everything about a step that can be checked before its inputs exist; -> (stage, parameters)."""
        priority = step.get("priority") or 0
        if not -2 ** 63 <= priority < 2 ** 63:
            raise ApiError("invalid_params", "priority is out of range")
        try:
            stage = stages.get(step["stage"])
            params = presets.load(self.cfg, step["preset"], stage.id) if step.get("preset") else {}
            params.update(step.get("params") or {})
            dummy = bind_steps({"params": params}, Ident("run"))["params"]
            executor.effective_params(self.cfg, stage, dummy, [])
        except ApiError:
            raise
        except Exception as e:  # noqa: BLE001
            raise as_api_error(e) from None
        scope = step.get("scope") or {}
        if set(scope) - {"laws", "articles"}:
            raise ApiError("invalid_params", "scope takes laws and articles")
        if stage.id not in partial.SCOPED and (scope.get("articles") or step.get("base_run")):
            raise ApiError("invalid_params", f"bad params for {stage.id}: it does not take an article scope or base_run")
        if step.get("base_run"):
            if not (scope.get("laws") or scope.get("articles")):
                raise ApiError("invalid_params", f"bad params for {stage.id}: base_run needs a scope")
            try:
                partial.check_earlier(self.store, stage, step["base_run"], pins.pinned(), "base run")
            except Exception as e:  # noqa: BLE001
                raise as_api_error(e) from None
        reads = {i.artifact for i in stage.inputs}
        for artifact, value in (step.get("inputs") or {}).items():
            for item in value if isinstance(value, list) else [value]:
                if not isinstance(item, str):
                    raise ApiError("invalid_params", f"inputs.{artifact} must be a run id or a list of run ids")
                if item.startswith(STEP):
                    if artifact not in reads:
                        raise ApiError("invalid_params", f"{stage.id} does not read {artifact}")
                else:                                # a run that exists already: refused now when it lacks the artifact
                    try:
                        has = bool(self.store.get(item).outputs(artifact))
                    except runs.RunError as e:
                        raise ApiError("not_found", str(e), 404) from None
                    if not has:
                        raise ApiError("missing_input", f"run {item} has no {artifact}", 409)
        return stage, params

    def submit_plan(self, steps: list[dict], idem_key: str | None = None, single: bool = False) -> dict:
        """Queue a list of jobs at once, or none (every step is checked before anything is created).

        A step is a job request plus ``id`` (local to the plan) and ``depends_on`` (local ids or ids of jobs already in
        the queue). A value ``"step:<id>"`` in ``inputs`` or ``params`` names the run of that job, which is bound when the
        job has succeeded; it also makes the job depend on it. A step without dependencies is queued at once, every
        other step is ``waiting`` (``run_id`` null) until all of its jobs have succeeded. -> {"plan_id", "steps", "created"}
        """
        with self.lock:
            if self.stopping:
                raise ApiError("conflict", "the daemon is shutting down", 409)
            if not steps or len(steps) > MAX_STEPS:
                raise ApiError("invalid_params", f"a plan has 1 to {MAX_STEPS} steps")
            local: dict[str, dict] = {}
            for st in steps:
                sid = st.get("id")
                if not isinstance(sid, str) or not LOCAL_ID.match(sid) or JOB_ID_FORM.match(sid):
                    raise ApiError("invalid_params", f"step id {sid!r}: letters, digits, - and _, starting with a letter")
                if sid in local:
                    raise ApiError("invalid_params", f"step id {sid} is used twice")
                local[sid] = st
            keys = {sid: (idem_key if single else f"{idem_key}#{sid}") if idem_key else None for sid in local}
            body = {sid: runs.dumps(st) for sid, st in local.items()}
            if idem_key:
                old = {sid: self.queue.by_key(k) for sid, k in keys.items()}
                if any(old.values()):                  # every key of the request is looked at, not only the first
                    first = next(iter(old.values()))
                    plan_id = first and first.get("plan_id")
                    rows = (self.queue.by_plan(plan_id) if plan_id else [first]) if first else []
                    if not first or len(rows) != len(local) or not all(old.values()) or \
                            {r["job_id"] for r in rows} != {r["job_id"] for r in old.values()} or \
                            any(r["idem_key"] != keys.get(r["step"] or "step") or r["stage"] != local[r["step"] or "step"].get("stage")
                                for r in rows):
                        raise ApiError("conflict", "Idempotency-Key was used for another request", 409)
                    return {**self.plan_view(plan_id or first["job_id"], rows), "created": False}
            ids = {sid: self.queue.new_id() for sid in local}
            deps: dict[str, list[str]] = {}
            for sid, st in local.items():
                refs = list(st.get("depends_on") or [])
                if not all(isinstance(r, str) for r in refs):
                    raise ApiError("invalid_params", f"step {sid}: depends_on takes ids")
                for r in step_refs(st):
                    if r not in refs:
                        refs.append(r)
                resolved: list[str] = []
                for r in refs:
                    if r == sid:
                        raise ApiError("invalid_params", f"step {sid} depends on itself")
                    if r in local:
                        job_id = ids[r]
                    else:
                        other = self.queue.get(r)
                        if not other:
                            raise ApiError("not_found", f"step {sid}: no step or job {r}", 404)
                        if other["status"] in ("failed", "cancelled"):
                            raise ApiError("conflict", f"step {sid}: job {r} is {other['status']}", 409)
                        job_id = r
                    if job_id not in resolved:
                        resolved.append(job_id)
                deps[sid] = resolved
            order: list[str] = []
            visiting: set[str] = set()

            def visit(sid: str) -> None:
                if sid in order:
                    return
                if sid in visiting:
                    raise ApiError("invalid_params", f"the steps depend on each other (around {sid})")
                visiting.add(sid)
                for d in deps[sid]:
                    back = next((k for k, v in ids.items() if v == d), None)
                    if back:
                        visit(back)
                visiting.discard(sid)
                order.append(sid)

            for sid in local:
                visit(sid)
            checked = {sid: self._check_step(local[sid]) for sid in order}
            made: list[runs.Run] = []
            try:                                     # steps that wait for nothing get their run now: a refusal stops the plan
                for sid in order:
                    st = local[sid]
                    if not deps[sid]:
                        stage, params = checked[sid]
                        made.append(self.prepare(stage, params, st))
                plan_id = "p" + ids[order[0]][1:]
                by_step = {sid: made[i] for i, sid in enumerate(s for s in order if not deps[s])}
                rows = []
                for sid in order:
                    st = local[sid]
                    stage, params = checked[sid]
                    req = {k: v for k, v in bind_steps(st, Ident(known=ids, prefix=STEP)).items() if k != "id"}
                    req["depends_on"] = deps[sid]
                    fields = dict(job_id=ids[sid], stage=stage.id, resource_class=stage.resource_class,
                                  priority=st.get("priority") or 0, idem_key=keys[sid], request=runs.dumps(req),
                                  depends_on=deps[sid] or None, plan_id=plan_id, step=sid)
                    if sid in by_step:
                        run = by_step[sid]
                        endpoint, batch = llm_endpoint(stage, run.m["params"])
                        fields.update(run_id=run.id, status="queued", created_at=run.m["created_at"], params=run.m["params"],
                                      scope=run.m.get("scope"), base_run=run.m.get("base_run"), endpoint=endpoint,
                                      batch=int(batch))
                    else:
                        held = bind_steps({"params": params}, Ident(known=ids, prefix=STEP))["params"]
                        endpoint, batch = llm_endpoint(stage, held)
                        fields.update(run_id=None, status="waiting", created_at=runs.now(), params=held,
                                      scope=st.get("scope"), base_run=st.get("base_run"), endpoint=endpoint, batch=int(batch))
                    rows.append(fields)
                self.queue.add_many(rows)            # one transaction: all rows or none
            except ApiError:
                self._discard(made)
                raise
            except Exception as e:  # noqa: BLE001
                self._discard(made)
                raise as_api_error(e) from None
            for sid in order:
                self.hub.publish("job.queued", self.view(self.queue.get(ids[sid])), ids[sid])
            result = {**self.plan_view(plan_id), "created": True}      # taken before the scheduler can start a job
        self.wake.set()
        return result

    def _discard(self, made: list[runs.Run]) -> None:
        """Remove runs created for a plan that was refused (no worker has seen them)."""
        for run in made:
            shutil.rmtree(self.cfg.out / "runs" / run.id, ignore_errors=True)

    def plan_view(self, plan_id: str, rows: list[dict] | None = None) -> dict:
        rows = rows if rows is not None else self.queue.by_plan(plan_id)
        if not rows:
            raise ApiError("not_found", f"no plan {plan_id}", 404)
        return {"plan_id": plan_id, "steps": [{"id": r["step"], "job": self.view(r)} for r in rows]}

    def cancel_plan(self, plan_id: str) -> dict:
        with self.lock:
            rows = self.queue.by_plan(plan_id)
            if not rows:
                raise ApiError("not_found", f"no plan {plan_id}", 404)
            for r in reversed(rows):                  # the last steps first: nothing starts in between
                if self.queue.get(r["job_id"])["status"] in ("waiting", "queued", "running", "waiting_external", "interrupted"):
                    self.cancel(r["job_id"])
        return self.plan_view(plan_id)

    def _release(self) -> None:
        """Waiting jobs: cancelled when a job they wait for failed or was cancelled, queued when all of them succeeded."""
        again = True
        while again:
            again = False
            for job in self.queue.with_status("waiting"):
                gone = [d for d in job["depends_on"] or [] if not self.queue.get(d)]
                dead = next((d for d in map(self.queue.get, job["depends_on"] or []) if d and d["status"] in ("failed", "cancelled")), None)
                if gone or dead:
                    why = (f"dependency {dead['job_id']} ({dead['stage']}) {dead['status']}"
                           + (f": {dead['error']}" if dead.get("error") else "")) if dead else f"dependency {gone[0]} is gone"
                    self._finish(job, "cancelled", None, why)
                    again = True
                elif all(self.queue.get(d)["status"] == "succeeded" for d in job["depends_on"] or []):
                    self._start_waiting(job)
                    again = True

    def _start_waiting(self, job: dict) -> None:
        job_id = job["job_id"]
        try:
            req = json.loads(job["request"])
            mapping = {d: self.queue.get(d)["run_id"] for d in job["depends_on"]}
            req = bind_steps(req, mapping)
            stage = stages.get(req["stage"])
            params = presets.load(self.cfg, req["preset"], stage.id) if req.get("preset") else {}
            params.update(req.get("params") or {})
            run = self.prepare(stage, params, req)
        except Exception as e:  # noqa: BLE001
            self._finish(job, "failed", None, as_api_error(e).message)
            return
        endpoint, batch = llm_endpoint(stage, run.m["params"])
        self.queue.update(job_id, run_id=run.id, status="queued", params=run.m["params"], scope=run.m.get("scope"),
                          base_run=run.m.get("base_run"), endpoint=endpoint, batch=int(batch))
        self.hub.publish("job.queued", self.view(self.queue.get(job_id)), job_id)

    def prepare(self, stage: stages.Stage, params: dict, req: dict) -> runs.Run:
        input_runs: list[str] = []
        for artifact, value in (req.get("inputs") or {}).items():
            ids = value if isinstance(value, list) else [value]
            if not ids or not all(isinstance(x, str) for x in ids):
                raise ApiError("invalid_params", f"inputs.{artifact} must be a run id or a list of run ids")
            for run_id in ids:
                if not self.store.get(run_id).outputs(artifact):
                    raise ApiError("missing_input", f"run {run_id} has no {artifact}", 409)
                input_runs.append(run_id)
        input_runs = list(dict.fromkeys(input_runs))
        scope = req.get("scope") or {}
        if set(scope) - {"laws", "articles"}:
            raise ApiError("invalid_params", "scope takes laws and articles")
        return executor.prepare(self.cfg, stage.id, params, input_runs, scope.get("laws"), scope.get("articles"),
                                req.get("base_run"))

    def cancel(self, job_id: str) -> dict:
        with self.lock:
            job = self.job(job_id)
            if job["status"] not in ("waiting", "queued", "running", "waiting_external", "interrupted"):
                raise ApiError("conflict", f"job is {job['status']}", 409)
            if job["status"] == "waiting":
                self._finish(job, "cancelled", None, None)
                self.wake.set()
                return self.view(self.queue.get(job_id))
            return self._stop_job(job, "cancelled")

    def pause(self, job_id: str) -> dict:
        """Stop a running job so that `resume` continues it; a daemon restart leaves it stopped."""
        with self.lock:
            job = self.job(job_id)
            if job["status"] != "running" or job_id not in self.procs:
                raise ApiError("conflict", f"job is {job['status']}", 409)
            if not stages.get(job["stage"]).resumable:
                raise ApiError("conflict", f"{job['stage']} is not resumable", 409)
            return self._stop_job(job, "interrupted")

    def _stop_job(self, job: dict, status: str) -> dict:
        job_id = job["job_id"]
        tree = self.procs.get(job_id)
        if tree:
            tree.kill()
            self.stopping_as[job_id] = status      # if the lock stays busy, _watch finishes this
        run = self._locked_run(job)
        status = self._stopped(run, status)
        self._forget(job_id)
        self._finish(job, status, run, PAUSED if status == "interrupted" else None)
        return self.view(self.queue.get(job_id))

    def _stopped(self, run: runs.Run | None, status: str) -> str:
        if run is None:
            return status
        if run.status in ("queued", "running", "waiting_external", "interrupted") and run.status != status:
            if run.status == "queued" and status == "interrupted":
                run.set_status("running")          # the worker was spawned but had not said so yet
            run.set_status(status)
        return run.status

    def _forget(self, job_id: str) -> None:
        """Drop the worker process of a job whose outcome is known."""
        tree = self.procs.pop(job_id, None)
        if tree:
            tree.close()
        self.stopping_as.pop(job_id, None)

    def control(self, job_id: str, changes: dict) -> dict:
        """Change a running job that reports `controls`: paused, workers, gap."""
        with self.lock:
            job = self.job(job_id)
            directory = self.cfg.out / "runs" / (job["run_id"] or "-") / "progress"
            if job["status"] != "running" or "controls" not in (progress.read(directory) or {}):
                raise ApiError("conflict", "the job is not running or takes no controls", 409)
            top = self._with_cap(job, progress.read(directory))["controls"]["workers_max"]
            if not changes or not (1 <= changes.get("workers", 1) <= top and 0.2 <= changes.get("gap", 1) <= 600):
                raise ApiError("invalid_params", f"give paused, workers (1-{top}, the cap of this job) or gap (0.2-600 s)")
            progress.set_control(directory, changes)
            return self.view(job)

    def samples(self, job_id: str, limit: int = 5) -> dict:
        """The newest items the job read and wrote (progress.sample), for the Live I/O tab: {t, items[]}."""
        job = self.job(job_id)
        if not job["run_id"]:
            return {"t": time.time(), "items": []}
        return progress.read_samples(self.cfg.out / "runs" / job["run_id"] / "progress", limit)

    def resume(self, job_id: str) -> dict:
        with self.lock:
            job = self.job(job_id)
            if job["status"] not in ("interrupted", "waiting_external", "failed"):
                raise ApiError("conflict", f"job is {job['status']}", 409)
            if not stages.get(job["stage"]).resumable:
                raise ApiError("conflict", f"{job['stage']} is not resumable", 409)
            self._requeue(job)
            job = self.view(self.queue.get(job_id))
            self.hub.publish("job.queued", job, job_id)
        self.wake.set()
        return job

    def _requeue(self, job: dict) -> None:
        run = self.run_of(job)
        if run is None:
            raise ApiError("not_found", f"run {job['run_id']} is gone", 404)
        if run.status in ("interrupted", "failed"):
            run.set_status("queued")
        self.queue.update(job["job_id"], status="queued", ended_at=None, error=None)

    def _locked_run(self, job: dict, tries: int = 50) -> runs.Run | None:
        """The run's manifest once no process holds its lock (a killed process releases it at once)."""
        lock = runs.Lock(self.cfg.out / "runs" / job["run_id"] / ".lock")
        for _ in range(tries):
            if lock.acquire():
                lock.release()
                break
            time.sleep(0.1)
        else:
            raise ApiError("conflict", f"run {job['run_id']} is in use by another process", 409)
        return self.run_of(job)

    # ---------- recovery and shutdown ----------

    def recover(self) -> None:
        """After a restart: running jobs are interrupted; those of resumable stages are queued again."""
        with self.lock:
            for job in self.queue.with_status("running", "interrupted"):
                try:
                    run = self._locked_run(job)
                    if run is None:
                        self._finish(job, "failed", None, "the run directory is gone")
                        continue
                    if run.status == "running":
                        run.set_status("interrupted")
                    if run.status in ("succeeded", "failed", "cancelled", "waiting_external"):
                        self._finish(job, run.status, run)
                    elif stages.get(job["stage"]).resumable and job["error"] != PAUSED:
                        self._requeue(job)
                    else:
                        self.queue.update(job["job_id"], status=run.status)
                except (ApiError, runs.RunError, KeyError, OSError) as e:
                    print(f"recovery of {job['job_id']} failed: {e}", file=sys.stderr)

    def start(self) -> None:
        self.recover()
        self.thread = threading.Thread(target=self._loop, name="scheduler", daemon=True)
        self.thread.start()

    def stop(self) -> None:
        with self.lock:
            self.stopping = True
        self.wake.set()
        if self.thread:
            self.thread.join(timeout=10)
        with self.lock:
            for job_id, tree in list(self.procs.items()):
                tree.kill()
                tree.close()
                job = self.queue.get(job_id)
                try:
                    run = self._locked_run(job)
                    if run.status == "running":
                        run.set_status("interrupted")
                    self.queue.update(job_id, status=run.status)
                except (ApiError, runs.RunError, OSError) as e:
                    print(f"could not interrupt {job['run_id']}: {e}", file=sys.stderr)
            self.procs.clear()
            self.queue.close()

    # ---------- scheduling ----------

    def _loop(self) -> None:
        while not self.stopping:
            try:
                self.tick()
            except Exception as e:  # noqa: BLE001  (the scheduler must not die)
                print(f"scheduler: {type(e).__name__}: {e}", file=sys.stderr, flush=True)
            self.wake.wait(TICK)
            self.wake.clear()

    def tick(self) -> None:
        with self.lock:
            if self.stopping:
                return
            self._watch()
            self._release()
            self._schedule()
            pointers = self.pointers()
            for stage_id, run_id in pointers.items():
                if self.current.get(stage_id) != run_id:
                    self.hub.publish("current.changed", {"stage": stage_id, "run_id": run_id})
            self.current = pointers
            if self.procs and time.monotonic() - self._resources_at > 5:
                self._resources_at = time.monotonic()
                self.hub.publish("resources", self.resources())

    def pointers(self) -> dict[str, str]:
        out = {}
        for p in sorted((self.cfg.out / "current").glob("*.txt")):
            try:
                out[p.stem] = p.read_text(encoding="utf-8").strip()
            except OSError:
                pass
        return out

    def _may_start(self, job: dict, running: list[dict]) -> bool:
        cls = job["resource_class"]
        if sum(r["resource_class"] == cls for r in running) >= self.limits.classes[cls]:
            return False
        if job["endpoint"] and sum(r["endpoint"] == job["endpoint"] for r in running) >= \
                self.limits.endpoint(job["endpoint"]):
            return False
        if job["batch"] and any(r["batch"] for r in running):      # Anthropic batch uploads: one at a time
            return False
        # machine caps: a loaded machine gets no second job
        return not running or (psutil.cpu_percent(None) <= self.limits.cpu_cap
                               and psutil.virtual_memory().percent <= self.limits.mem_cap)

    def _schedule(self) -> None:
        running = self.queue.with_status("running")
        for job in self.queue.with_status("queued"):
            if self._may_start(job, running):
                self._spawn(job)
                running.append(job)

    def _env(self) -> dict:
        root = str(config.repo_root())
        path = os.environ.get("PYTHONPATH")
        return {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1",   # live stage logs
                "LAWLEAN_WORKSPACE": str(self.cfg.workspace), "LAWLEAN_OUT": str(self.cfg.out),
                "LAWLEAN_DATA": str(self.cfg.data), "LAWLEAN_REPO": root,
                "PYTHONPATH": root + (os.pathsep + path if path else "")}

    def _spawn(self, job: dict) -> None:
        job_id = job["job_id"]
        log = self.cfg.out / "runs" / job["run_id"] / "logs" / "worker.log"
        stage_log = log.with_name("stage.log")
        self.state[job_id] = {"offset": stage_log.stat().st_size if stage_log.is_file() else 0}
        try:
            with log.open("ab") as fh:
                self.procs[job_id] = Tree([*self.worker_argv, job["run_id"]], config.repo_root(), self._env(), fh)
        except OSError as e:
            run = self.run_of(job)
            if run and run.status == "queued":
                run.set_status("failed", {"message": f"cannot start the worker: {e}"})
            self._finish(job, "failed", run)
            return
        self.queue.update(job_id, status="running", started_at=runs.now(), ended_at=None, error=None)
        self.hub.publish("job.started", self.view(self.queue.get(job_id)), job_id)

    # ---------- watching ----------

    def _watch(self) -> None:
        for job_id, tree in list(self.procs.items()):
            job = self.queue.get(job_id)
            code = tree.poll()
            self._tail(job)
            if code is None:
                continue
            try:
                run = self._locked_run(job, tries=1)
                wanted = self.stopping_as.get(job_id)
                if wanted:
                    status = self._stopped(run, wanted)
                else:
                    if run and run.status in ("queued", "running"):       # the worker died without saying why
                        run.set_status("failed", {"message": f"worker exited with {code}", "log": "logs/worker.log"})
                    status = run.status if run else "failed"
            except ApiError:
                continue                        # the lock is busy: the process stays listed for the next tick
            except (runs.RunError, OSError) as e:
                print(f"finishing {job_id}: {e}", file=sys.stderr, flush=True)
                continue
            self._forget(job_id)
            self._finish(job, status, run, PAUSED if wanted == "interrupted" else None)

    def _finish(self, job: dict, status: str, run: runs.Run | None, error: str | None = None) -> None:
        job_id = job["job_id"]
        if run:
            error = (run.m.get("error") or {}).get("message") or error
        self.queue.update(job_id, status=status, ended_at=(run.m.get("ended_at") if run else None) or runs.now(),
                          error=error)
        view = self.view(self.queue.get(job_id))
        if "progress" in view:
            self.hub.publish("job.progress", view["progress"], job_id)     # the last value always goes out
        if status not in ACTIVE:
            self.hub.publish("job.finished", view, job_id)
        if run:
            self.hub.publish("run.updated", self.summary(run), job_id)
        self.state.pop(job_id, None)

    def _tail(self, job: dict) -> None:
        """New lines of the stage log become job.log events; progress comes from them and the work files."""
        job_id = job["job_id"]
        st = self.state.setdefault(job_id, {"offset": 0})
        run_dir = self.cfg.out / "runs" / job["run_id"]
        log = run_dir / "logs" / "stage.log"
        lines: list[str] = []
        if log.is_file() and log.stat().st_size > st["offset"]:
            with log.open("rb") as fh:
                fh.seek(st["offset"])
                chunk = fh.read(256 * 1024)
            end = chunk.rfind(b"\n") + 1
            if end:
                st["offset"] += end
                text = chunk[:end].decode("utf-8", "replace").replace("\r", "\n")
                lines = [x for x in text.split("\n") if x.strip()]
        for line in lines[-20:]:
            self.hub.publish("job.log", {"line": line[:2000], "stream": "stdout"}, job_id)
        found = self.measure(job, run_dir, st) or {"done": 0, "total": None}
        note = lines[-1][:200] if lines else st.get("progress", {}).get("note")
        if note and not found.get("note"):
            found["note"] = note
        if found != st.get("progress"):
            st["progress"] = found
            self.hub.publish("job.progress", found, job_id)

    @staticmethod
    def _counted(job: dict, run_dir, reported: dict) -> dict:
        """The dashboard counts what the script does now; done/total of a resumed run come from its work files."""
        whole = partial.progress(job["stage"], job["params"], run_dir / "work")
        if not whole or not whole.get("total"):
            return reported
        out = {**reported, "done": whole["done"], "total": whole["total"], "unit": whole.get("unit", reported.get("unit")),
               "failed": whole.get("failed", reported["failed"])}
        out["eta_sec"] = int((out["total"] - out["done"]) / reported["rate"] * 60) if reported.get("rate") else None
        return out

    def measure(self, job: dict, run_dir, state: dict) -> dict | None:
        """What the job reports (progress.py), else done/total when its stage leaves something countable."""
        reported = progress.read(run_dir / "progress")
        if reported and reported.get("dash") and job["resource_class"] == "llm":
            return self._counted(job, run_dir, reported)       # a script dashboard: counts of the whole run
        if reported:
            return reported
        if job["resource_class"] != "llm":
            return None
        return partial.progress(job["stage"], job["params"], run_dir / "work")
