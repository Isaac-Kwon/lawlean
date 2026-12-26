# SPDX-License-Identifier: Apache-2.0
"""lawlean-cli: run stages inline and inspect runs (no daemon needed), or queue jobs on the daemon."""
from __future__ import annotations

import argparse
import importlib
import json
import sys
import time
from importlib import metadata
from pathlib import Path

import duckdb

from lawlean.daemon import client as daemon_client
from lawlean.daemon import remote as daemon_remote
from lawlean.daemon import submitkeys
from lawlean.platform import (catalog, closure_index, config, executor, hosts as hosts_mod, legacy, partial, pins, presets,
                              runs, stages)


def version() -> str:
    try:
        return metadata.version("lawlean")
    except metadata.PackageNotFoundError:
        return "0.0.0+checkout"


# ---------- helpers ----------

def expand_files(values: list[str]) -> list[str]:
    """A list value ``@names.txt`` is replaced by the lines of that file (blank lines and #-comments dropped).
    Long lists (thousands of law names) belong in a file: the executor passes them to the script through a file
    in the run directory too, so no command line gets too long."""
    out: list[str] = []
    for v in values:
        if isinstance(v, str) and v.startswith("@") and len(v) > 1:
            f = Path(v[1:])
            if not f.is_file():
                raise executor.StageError(f"list file not found: {f}")
            out += [ln.strip() for ln in f.read_text(encoding="utf-8-sig").splitlines()
                    if ln.strip() and not ln.lstrip().startswith("#")]
        else:
            out.append(v)
    return out


def parse_sets(stage: stages.Stage, items: list[str]) -> dict:
    """--set k=v. Array params take commas or repeats; others are read as JSON when possible."""
    out: dict = {}
    for item in items:
        key, sep, raw = item.partition("=")
        if not sep:
            raise executor.StageError(f"--set needs k=v, got {item!r}")
        schema = stage.params.get(key, {})
        if schema.get("type") == "string":
            out[key] = raw
            continue
        try:
            value = json.loads(raw)
        except ValueError:
            value = raw
        if schema.get("type") == "array":
            value = value if isinstance(value, list) else expand_files(raw.split(",") if not raw.startswith("@") else [raw])
            out[key] = out.get(key, []) + expand_files(value)
        else:
            out[key] = value
    return out


def table(rows: list[tuple], head: tuple) -> None:
    rows = [head] + [tuple("" if c is None else str(c) for c in r) for r in rows]
    widths = [max(len(r[i]) for r in rows) for i in range(len(head))]
    for r in rows:
        print("  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip())


def store(cfg) -> runs.Store:
    return runs.Store(cfg.out, cfg.workspace)


# ---------- commands ----------

def cmd_run(cfg, a) -> int:
    stage = stages.get(a.stage)
    params = presets.load(cfg, a.preset, stage.id) if a.preset else {}
    params.update(parse_sets(stage, a.set))
    echo = None if a.quiet else lambda line: print(line, end="", file=sys.stderr)
    run = executor.execute(cfg, stage.id, params, a.input_run, expand_files(a.law), confirm_llm=a.yes, echo=echo,
                           articles=expand_files(a.article), base_run=a.base_run)
    return report_run(run, getattr(a, "json", False))


def adoption_line(run: runs.Run) -> str | None:
    ad = run.m.get("adoption")
    if not ad or run.status != "succeeded":
        return None
    if ad["current"]:
        return f"run {run.id} is now current for {run.stage}"
    return (f"run {run.id} was not made current for {run.stage}: {ad.get('reason', 'unknown reason')}. "
            f"Use it with `lawlean-cli runs adopt {run.id}`")


def report_run(run: runs.Run, as_json: bool = False) -> int:
    if as_json:
        ad = run.m.get("adoption") or {}
        print(json.dumps({"run_id": run.id, "stage": run.stage, "status": run.status,
                          "current": ad.get("current"), "adoption_reason": ad.get("reason"),
                          "error": run.m.get("error", {}).get("message")}, ensure_ascii=False))
    else:
        print(run.id)
        line = adoption_line(run)
        if line:
            print(line, file=sys.stderr)
    if run.status != "succeeded":
        print(f"{run.status}: {run.m.get('error', {}).get('message', '')} (see {run.dir / 'logs'})", file=sys.stderr)
        return 1
    return 0


def cmd_runs_merge(cfg, a) -> int:
    stage = stages.get(store(cfg).get(a.runs[0]).stage)
    echo = None if a.quiet else lambda line: print(line, end="", file=sys.stderr)
    return report_run(executor.execute(cfg, stage.id, confirm_llm=a.yes, echo=echo, merge=a.runs, base_run=a.base_run))


def cmd_stages_ls(cfg, a) -> int:
    if a.json:
        print(json.dumps([s.spec() for s in stages.STAGES], ensure_ascii=False, indent=1))
        return 0
    table([(s.id, s.status, s.resource_class, s.title) for s in stages.STAGES], ("id", "status", "class", "title"))
    return 0


def cmd_stages_show(cfg, a) -> int:
    print(json.dumps(stages.get(a.stage).spec(), ensure_ascii=False, indent=1))
    return 0


def cmd_runs_ls(cfg, a) -> int:
    from lawlean.cli import hostcmd
    if hostcmd.host_of(a):
        return hostcmd.cmd_runs_ls_remote(cfg, a)
    st = store(cfg)
    st.mark_interrupted()
    rows = []
    per_variant = set(runs.variant_current_ids(cfg.out).values())
    for r in st.all():
        if a.stage and r.stage != a.stage:
            continue
        cur = st.current(r.stage)
        mark = "*" if (cur and cur.id == r.id) or r.id in per_variant else ""
        rows.append((r.id, r.status, r.m["origin"] + (" (pulled)" if r.m.get("pulled") else ""), mark, r.m["created_at"],
                     len(r.m["outputs"])))
    table(rows, ("run_id", "status", "origin", "cur", "created", "outputs"))
    return 0


def cmd_runs_record(cfg, a) -> int:
    from lawlean.platform import record
    doc = record.build(Path(a.runs_dir) if a.runs_dir else cfg.out / "runs", cfg.data, a.stage, a.adopted_only)
    if a.out:
        for p in record.write(doc, Path(a.out)):
            print(p.name, "written")
    elif a.json:
        print(json.dumps(doc, ensure_ascii=False, indent=1))
    else:
        print(record.to_markdown(doc), end="")
    return 0


def cmd_runs_show(cfg, a) -> int:
    from lawlean.cli import hostcmd
    if hostcmd.host_of(a):
        return hostcmd.cmd_runs_show_remote(cfg, a)
    print(runs.dumps(store(cfg).get(a.run).m), end="")
    return 0


def diff_runs(x: runs.Run, y: runs.Run) -> list[str]:
    lines = []

    def cmp(label, a, b):
        if a != b:
            lines.append(f"{label}: {json.dumps(a, ensure_ascii=False)} -> {json.dumps(b, ensure_ascii=False)}")

    for key in ("status", "origin", "scope", "base_run", "counts"):
        cmp(key, x.m.get(key), y.m.get(key))
    cmp("stage", x.m["stage"], y.m["stage"])
    for k in sorted(set(x.m["params"]) | set(y.m["params"])):
        cmp(f"params.{k}", x.m["params"].get(k), y.m["params"].get(k))
    cmp("code.commit", (x.m["code"] or {}).get("commit"), (y.m["code"] or {}).get("commit"))
    cmp("corpus.pins", x.m["corpus"]["pins"], y.m["corpus"]["pins"])
    for label, key, name in (("input", "inputs", lambda i: i.get("file") or i.get("name")),
                             ("output", "outputs", lambda o: o["path"])):
        xs, ys = ({name(e): e for e in r.m[key]} for r in (x, y))
        for k in sorted(set(xs) | set(ys)):
            p, q = xs.get(k), ys.get(k)
            if p is None or q is None:
                lines.append(f"{label} {k}: only in {(x if q is None else y).id}")
            elif p.get("sha256") != q.get("sha256"):
                lines.append(f"{label} {k}: differs (rows {p.get('rows', '-')} -> {q.get('rows', '-')}, "
                             f"bytes {p.get('bytes', '-')} -> {q.get('bytes', '-')})")
    return lines


def cmd_runs_diff(cfg, a) -> int:
    st = store(cfg)
    lines = diff_runs(st.get(a.a), st.get(a.b))
    print("\n".join(lines) if lines else "no differences")
    return 0


def cmd_runs_adopt(cfg, a) -> int:
    st = store(cfg)
    r = st.get(a.run)
    st.adopt(r, pins.pinned())
    print(f"current/{r.stage}.txt -> {r.id}")
    return 0


def cmd_presets_save(cfg, a) -> int:
    stage = stages.get(a.stage)
    params = parse_sets(stage, a.set)
    if a.law:
        params = executor.effective_params(cfg, stage, params, a.law)
        params = {k: v for k, v in params.items() if k == stage.law_param or k in parse_sets(stage, a.set)}
    presets.save(cfg, a.name, stage.id, params, a.description)
    print(f"saved preset {a.name}")
    return 0


def cmd_presets_ls(cfg, a) -> int:
    table([(n, p.get("stage"), json.dumps(p.get("params", {}), ensure_ascii=False), p.get("description", ""))
           for n, p in sorted(presets.all_presets(cfg).items())], ("name", "stage", "params", "description"))
    return 0


def cmd_legacy_import(cfg, a) -> int:
    say = lambda line: print(line, file=sys.stderr)  # noqa: E731
    run = legacy.import_pipeline_out(cfg, a.source, say=say)
    print(run.id)
    for r in legacy.import_q1(cfg, say=say):
        print(r.id)
    return 0


def cmd_index_build(cfg, a) -> int:
    p = catalog.build(cfg, a.run, with_closure=not a.no_closure, say=lambda line: print(line, file=sys.stderr))
    print(p)
    return 0


def emit(cols: list[str], rows: list[tuple], as_json: bool) -> None:
    if as_json:
        print(json.dumps([dict(zip(cols, r)) for r in rows], ensure_ascii=False, default=str, indent=1))
        return
    clean = lambda v: "" if v is None else str(v).replace("\t", " ").replace("\n", " ")  # noqa: E731
    print("\t".join(cols))
    for r in rows:
        print("\t".join(clean(v) for v in r))


def _run_query(cfg, a, sql: str, params: list) -> int:
    con = catalog.connect(cfg)
    try:
        t0 = time.perf_counter()
        cols, rows, truncated = catalog.query(con, sql, params, a.limit)
        ms = (time.perf_counter() - t0) * 1000
    finally:
        con.close()
    emit(cols, rows, a.json)
    print(f"{len(rows)} rows{' (truncated)' if truncated else ''} in {ms:.0f} ms", file=sys.stderr)
    return 0


def cmd_query(cfg, a) -> int:
    return _run_query(cfg, a, a.sql, a.param)


def cmd_search(cfg, a) -> int:
    sql, params = catalog.search_sql(a.include, a.exclude, a.norm_kind, a.law)
    if a.count:
        sql = f"SELECT count(*) AS articles, count(DISTINCT law_uid) AS laws FROM ({sql})"
    else:
        sql += " ORDER BY article"
    return _run_query(cfg, a, sql, params)


def cmd_closure(cfg, a) -> int:
    con = catalog.connect(cfg)
    try:
        t0 = time.perf_counter()
        index = closure_index.ClosureIndex(con)
        t1 = time.perf_counter()
        found = index.query(a.item, a.depth, a.rels.split(",") if a.rels else None, a.include, a.exclude,
                            a.forward, a.through_laws, a.limit, a.group)
        t2 = time.perf_counter()
    finally:
        con.close()
    emit(["node", "depth", "via"], [(n, d, f"{p[1]} {p[2]} {p[0]}" if p else "") for n, d, p in found], a.json)
    print(f"{len(found)} nodes; load {t1 - t0:.1f} s, query {t2 - t1:.2f} s", file=sys.stderr)
    return 0


# ---------- daemon and jobs ----------

def _target(cfg, a, start: bool = True, submit: bool = False):
    """The daemon a command talks to: the host ``a.host`` / LAWLEAN_HOST over SSH, else this computer's (see ``_daemon``)."""
    from lawlean.cli import hostcmd
    if hostcmd.host_of(a):
        return hostcmd.client_for(cfg, a, start, submit)
    return _daemon(cfg) if start else _daemon(cfg, start=False)


def _daemon(cfg, start: bool = True):
    from lawlean.daemon import client
    found = client.ensure(cfg, "cli") if start else client.discover(cfg, "cli")
    if not found:
        raise executor.StageError("no daemon is running (lawlean-cli daemon start)")
    return found


def cmd_daemon(cfg, a) -> int:
    from lawlean.cli import hostcmd
    if hostcmd.host_of(a):
        return cmd_daemon_remote(cfg, a)
    from lawlean.daemon import client
    if a.sub == "start":
        d = client.ensure(cfg, "cli")
        print(f"lawleand on http://127.0.0.1:{d.port}")
        return 0
    d = client.discover(cfg, "cli")
    if not d:
        print("not running")
        return 0 if a.sub == "stop" else 1
    if a.sub == "stop":
        d.post("/v1/shutdown")
        print("stopping; running jobs become interrupted")
    else:
        print(json.dumps({**d.get("/v1/health"), "port": d.port, **d.get("/v1/resources")}, ensure_ascii=False, indent=1))
    return 0


def cmd_daemon_remote(cfg, a) -> int:
    alias = hostcmd_alias(a)
    if a.sub == "start":
        r = daemon_remote.connect(cfg, alias, "cli", start=lambda q: True)
        print(f"lawleand on {alias}, reached through port {r.local_port} of this computer")
        return 0
    try:
        r = daemon_remote.connect(cfg, alias, "cli", start=None)
    except daemon_client.DaemonError as e:
        if "no daemon runs" in str(e):
            print("not running")
            return 0 if a.sub == "stop" else 1
        raise
    if a.sub == "stop":
        r.client.post("/v1/shutdown")
        print("stopping; running jobs become interrupted")
    else:
        print(json.dumps({**r.health, "workspace": "(remote)", **r.client.get("/v1/resources")}, ensure_ascii=False, indent=1))
    return 0


def hostcmd_alias(a) -> str:
    from lawlean.cli import hostcmd
    return hostcmd.host_of(a)


def job_rows(jobs: list[dict]) -> list[tuple]:
    rows = []
    for j in jobs:
        p = j.get("progress") or {}
        done = f"{p['done']}/{p['total']}" if p.get("total") else ""
        rows.append((j["job_id"], j["stage"], j["status"], done, j["run_id"] or "", j.get("error") or ""))
    return rows


def cmd_jobs_ls(cfg, a) -> int:
    query = f"/v1/jobs?limit={a.limit}" + (f"&status={a.status}" if a.status else "")
    table(job_rows(_target(cfg, a).get(query)["items"]), ("job_id", "stage", "status", "done", "run_id", "error"))
    return 0


def cmd_jobs_show(cfg, a) -> int:
    print(json.dumps(_target(cfg, a).get(f"/v1/jobs/{a.job}"), ensure_ascii=False, indent=1))
    return 0


def cmd_jobs_watch(cfg, a) -> int:
    """Status lines of a job until it ends (exit 0 only when it succeeded); on a terminal, where the dashboard is."""
    daemon = _target(cfg, a)
    if not hostcmd_alias(a) and (sys.stdout.isatty() or sys.stderr.isatty()):
        print(f"full-screen dashboard of this job: lawlean --job {a.job}", file=sys.stderr)
    last = None
    while True:
        job = daemon.get(f"/v1/jobs/{a.job}")
        p = job.get("progress") or {}
        count = f" {p['done']}/{p['total']}" if p.get("total") else (f" {p['done']}" if p.get("done") else "")
        line = f"{job['job_id']} {job['stage']} {job['status']}{count}" + (f"  {job['error']}" if job.get("error") else "")
        if line != last:
            print(line, flush=True)
            last = line
        if job["status"] in ("succeeded", "failed", "cancelled", "interrupted"):
            return 0 if job["status"] == "succeeded" else 1
        time.sleep(a.every)


def cmd_jobs_act(cfg, a) -> int:
    job = _target(cfg, a).post(f"/v1/jobs/{a.job}/{a.sub}")
    print(f"{job['job_id']} {job['status']}")
    return 0


def job_requests(cfg, stage_id: str, params: dict, input_runs=(), laws=(), articles=(), base_run=None, preset=None,
                 priority: int = 0, split_laws: bool = False, yes: bool = False, lookup=None) -> list[dict]:
    """The bodies to POST to /v1/jobs for one command (the CLI, the TUI and the GUI all queue jobs this way).
    Lists may be given as ``@file``. A model stage needs ``yes``. ``lookup`` finds a run by id (default: this workspace's runs;
    for a remote host, the runs of its daemon)."""
    stage = stages.get(stage_id)
    laws, articles = expand_files(list(laws)), expand_files(list(articles))
    if stage.resource_class == "llm" and not yes:
        model = params.get("model") or "(backend default)"
        raise executor.StageError(f"{stage.id} calls a model ({model}; scope {', '.join(laws) or 'as configured'}) "
                                  "and can cost money; pass --yes to submit it")
    if split_laws and (not laws or articles):
        raise executor.StageError("--split-laws needs --law and no --article")
    req = {"stage": stage.id, "params": params, "priority": priority}
    if base_run:
        req["base_run"] = base_run
    if preset:
        req["preset"] = preset
    if input_runs:
        find = lookup or store(cfg).get
        wanted = {i.artifact for i in stage.inputs}
        inputs: dict[str, list[str]] = {}
        for r in map(find, input_runs):
            used = {o["artifact"] for o in r.m["outputs"]} & wanted
            if not used:
                raise executor.StageError(f"{stage.id} takes nothing from {r.id}")
            for artifact in sorted(used):
                inputs.setdefault(artifact, []).append(r.id)
        req["inputs"] = {k: v[0] if len(v) == 1 else v for k, v in inputs.items()}
    scope = {k: v for k, v in (("laws", laws), ("articles", articles)) if v}
    return [{**req, **({"scope": one} if one else {})}
            for one in ([{"laws": [law]} for law in laws] if split_laws else [scope])]


def _unknown_outcome(what: str, why) -> executor.StageError:
    return executor.StageError(f"no answer: outcome unknown, it is not known whether the {what} was queued. Repeating the "
                               f"same command is safe, it is not queued twice. ({why})")


def cmd_jobs_submit(cfg, a) -> int:
    stage = stages.get(a.stage)
    from lawlean.cli import hostcmd
    remote_host = hostcmd.host_of(a)
    daemon = _target(cfg, a, submit=True) if remote_host else None
    bodies = job_requests(cfg, stage.id, parse_sets(stage, a.set), a.input_run, a.law, a.article, a.base_run, a.preset,
                          a.priority, a.split_laws, a.yes, lookup=hostcmd.lookup_of(daemon) if daemon else None)
    daemon = daemon or _daemon(cfg)
    done = submitkeys.send(daemon, submitkeys.SubmitKeys(cfg.out), remote_host or "local", "/v1/jobs", bodies,
                           stop_when_refused=True)
    for _, job, error in done:
        if error is None:
            print(f"{job['job_id']} {job['run_id']}")
    for _, _, error in done:
        if error is not None:
            if isinstance(error, daemon_client.Unreachable):
                raise _unknown_outcome("job", error)
            raise error
    return 0


def cmd_flow_plan(cfg, a) -> int:
    """The jobs that bring about a goal, as the daemon takes them; optionally submitted as one plan."""
    from lawlean.cli import flowplan
    from lawlean.cli import hostcmd
    if hostcmd.host_of(a) and a.reuse_runs:
        raise executor.StageError("--reuse-runs looks at the runs of this computer; it cannot be used with --host")
    plan = flowplan.build(cfg, flowplan.parse_goal(a.goal), flowplan.parse_pairs(a.choose, "--choose"),
                          flowplan.parse_pairs(a.set, "--set"), a.reuse_runs)
    if not a.submit:
        if a.json:
            print(json.dumps(plan["jobs"], ensure_ascii=False, indent=1))
        else:
            print("\n".join(flowplan.lines(plan)))
        return 0
    flowplan.check_ready(plan)
    if not plan["jobs"]:
        raise executor.StageError("nothing to submit: the plan has no steps")
    model = flowplan.model_steps(plan)
    if model and not a.yes:
        if not sys.stdin.isatty():
            raise executor.StageError(f"{len(model)} stage(s) of the plan call a model "
                                      f"({', '.join(m['stage'] for m in model)}) and can cost money; pass --yes to submit")
        print(flowplan.confirm_text(plan), file=sys.stderr)
        if input("[y/N] ").strip().lower() not in ("y", "yes"):
            print("not submitted", file=sys.stderr)
            return 1
    try:
        done = flowplan.submit(_target(cfg, a, submit=True), plan, submitkeys.SubmitKeys(cfg.out), hostcmd.host_of(a) or "local")
    except daemon_client.Unreachable as e:
        raise _unknown_outcome("plan", e) from None
    if a.json:
        print(json.dumps(done, ensure_ascii=False, indent=1))
        return 0
    print(f"plan {done['plan_id']}")
    for s in done["steps"]:
        print(f"{s['id']:<4}{s['job']['job_id']}  {s['job']['stage']}  {s['job']['status']}")
    print(f"follow it with: lawlean --plan {done['plan_id']}", file=sys.stderr)
    return 0


def cmd_flow_script(cfg, a) -> int:
    """The plan of a goal as a shell script that runs as it stands (see lawlean/cli/flowplan.py)."""
    from lawlean.cli import flowplan
    plan = flowplan.build(cfg, flowplan.parse_goal(a.goal), flowplan.parse_pairs(a.choose, "--choose"),
                          flowplan.parse_pairs(a.set, "--set"), a.reuse_runs)
    if a.json:
        print(json.dumps(flowplan.script_doc(plan, a.shell, a.settings), ensure_ascii=False, indent=1))
    else:
        sys.stdout.write(flowplan.script(plan, a.shell, a.settings))
    return 0


def cmd_flow_show(cfg, a) -> int:
    from lawlean.cli import flow as cflow
    from lawlean.cli import flowplan
    flow = cflow.build_flow()
    if a.json:
        node = next((n for n in flow["nodes"] if n["id"] == a.command), None)
        if node is None:
            raise executor.StageError(f"unknown command {a.command} (see `lawlean-cli schema`)")
        print(json.dumps({**node, "before": cflow.predecessors(flow, a.command), "after": cflow.successors(flow, a.command)},
                         ensure_ascii=False, indent=1))
        return 0
    print("\n".join(flowplan.show_lines(flow, a.command)))
    return 0


def export_hook(argv: list[str]) -> int:
    """`lawlean-cli export …` is implemented by lawlean.export.cli (main(argv) -> int) when present."""
    try:
        mod = importlib.import_module("lawlean.export.cli")
    except ModuleNotFoundError as e:
        if e.name not in ("lawlean.export", "lawlean.export.cli"):
            raise
        print("export is not available in this checkout (lawlean.export.cli is missing)", file=sys.stderr)
        return 2
    return mod.main(argv) or 0


# ---------- parser ----------

def build_parser() -> argparse.ArgumentParser:
    from lawlean.cli import hostcmd
    ap = argparse.ArgumentParser(prog="lawlean-cli", description="Run and inspect lawlean pipeline stages.")
    ap.add_argument("--version", action="version", version=f"lawlean-cli {version()}")
    sub = ap.add_subparsers(dest="command", metavar="command")

    r = sub.add_parser("run", help="run a stage now")
    r.add_argument("stage")
    r.add_argument("--input-run", action="append", default=[], metavar="RUN", help="take inputs from this run")
    r.add_argument("--preset")
    r.add_argument("--law", action="append", default=[], help="law uid or title (repeatable)")
    r.add_argument("--set", action="append", default=[], metavar="k=v")
    r.add_argument("--article", action="append", default=[], help="LLM stages: L….A15, or A15 with one --law")
    r.add_argument("--base-run", metavar="RUN", help="keep this run's records outside the scope")
    r.add_argument("--yes", action="store_true", help="confirm a stage that calls a model")
    r.add_argument("-q", "--quiet", action="store_true", help="do not echo the script output")
    r.add_argument("--json", action="store_true", help="print {run_id, stage, status, current, adoption_reason} instead of the run id")
    r.set_defaults(func=cmd_run)

    s = sub.add_parser("stages", help="stage registry").add_subparsers(dest="sub", required=True)
    p = s.add_parser("ls")
    p.add_argument("--json", action="store_true", help="lawlean.stage/v1 entries")
    p.set_defaults(func=cmd_stages_ls)
    p = s.add_parser("show")
    p.add_argument("stage")
    p.set_defaults(func=cmd_stages_show)

    s = sub.add_parser("runs", help="runs").add_subparsers(dest="sub", required=True)
    p = s.add_parser("ls")
    hostcmd.add_host(p)
    p.add_argument("--stage")
    p.set_defaults(func=cmd_runs_ls)
    p = s.add_parser("show")
    hostcmd.add_host(p)
    p.add_argument("run")
    p.set_defaults(func=cmd_runs_show)
    p = s.add_parser("record", help="data-and-usage record of the runs (corpora, collections, lineage, models, gaps) as Markdown or JSON")
    p.add_argument("--runs-dir", metavar="DIR", help="directory that holds the runs (out/runs by default)")
    p.add_argument("--out", metavar="DIR", help="write record.md and record.json here instead of printing")
    p.add_argument("--stage", help="only runs of this stage")
    p.add_argument("--adopted-only", action="store_true", help="only runs that out/current points to")
    p.add_argument("--json", action="store_true", help="print the record as JSON")
    p.set_defaults(func=cmd_runs_record)
    p = s.add_parser("pull", help="copy a run of a remote host (--host) into out/runs/ for validation: manifest first, then the files; "
                                  "repeat to resume")
    hostcmd.add_host(p)
    p.add_argument("run")
    p.add_argument("--json", action="store_true")
    p.add_argument("-q", "--quiet", action="store_true", help="do not list the files while they arrive")
    p.set_defaults(func=hostcmd.cmd_runs_pull)

    p = s.add_parser("diff")
    p.add_argument("a")
    p.add_argument("b")
    p.set_defaults(func=cmd_runs_diff)
    p = s.add_parser("merge", help="combine scoped LLM runs (e.g. one per law) into one run")
    p.add_argument("runs", nargs="+")
    p.add_argument("--base-run", metavar="RUN")
    p.add_argument("--yes", action="store_true", help="confirm (13_sym_run contacts the model endpoint)")
    p.add_argument("-q", "--quiet", action="store_true")
    p.set_defaults(func=cmd_runs_merge)
    p = s.add_parser("adopt", help="make a run current for its stage")
    p.add_argument("run")
    p.set_defaults(func=cmd_runs_adopt)

    p = sub.add_parser("validate", help="check a run of a remote host here: pull it (--host), run its checks again, write a "
                                        "validation run (원격 실행 검증)")
    hostcmd.add_host(p)
    p.add_argument("run", help="run id on the host (without --host: a run already pulled)")
    p.add_argument("--lean-build", action="store_true",
                   help="also compile the run's Lean files; compiling a file from another computer can run code, so only for "
                        "a host you trust")
    p.add_argument("--workers", type=int, default=4, help="processes of the checks run here (default 4)")
    p.add_argument("--plain", action="store_true", help="plain progress lines, no live dashboard")
    p.add_argument("-q", "--quiet", action="store_true", help="no progress lines")
    p.add_argument("--json", action="store_true", help="the report (lawlean.validation/v1)")
    p.set_defaults(func=hostcmd.cmd_validate)

    s = sub.add_parser("presets", help="saved parameter sets").add_subparsers(dest="sub", required=True)
    p = s.add_parser("save")
    p.add_argument("name")
    p.add_argument("--stage", required=True)
    p.add_argument("--set", action="append", default=[], metavar="k=v")
    p.add_argument("--law", action="append", default=[])
    p.add_argument("--description", default="")
    p.set_defaults(func=cmd_presets_save)
    s.add_parser("ls").set_defaults(func=cmd_presets_ls)

    s = sub.add_parser("legacy", help="register pre-contract output").add_subparsers(dest="sub", required=True)
    p = s.add_parser("import", help="reference lawlean/out and the wave-1 q1 runs; nothing is moved")
    p.add_argument("--source", type=Path, help="default: <workspace>/lawlean/out")
    p.set_defaults(func=cmd_legacy_import)

    s = sub.add_parser("index", help="analytic catalog").add_subparsers(dest="sub", required=True)
    p = s.add_parser("build", help="rebuild out/index/lawlean.duckdb from runs")
    p.add_argument("--run", action="append", default=[], help="prefer this run as a source")
    p.add_argument("--no-closure", action="store_true", help="skip the closure index (faster)")
    p.set_defaults(func=cmd_index_build)

    def output_args(p, limit=1000):
        p.add_argument("--limit", type=int, default=limit)
        p.add_argument("--json", action="store_true")

    p = sub.add_parser("query", help="one SELECT over the catalog")
    p.add_argument("sql")
    p.add_argument("--param", action="append", default=[], help="value for ? (repeatable)")
    output_args(p)
    p.set_defaults(func=cmd_query)

    p = sub.add_parser("search", help="articles by phrases contained or excluded")
    p.add_argument("--include", action="append", default=[])
    p.add_argument("--exclude", action="append", default=[])
    p.add_argument("--norm-kind", help="needs sym results in the catalog")
    p.add_argument("--law", help="law uid")
    p.add_argument("--count", action="store_true")
    output_args(p)
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("closure", help="everything linked to a term, unit, actor or act")
    p.add_argument("item")
    p.add_argument("--depth", type=int, default=3)
    p.add_argument("--rels", help="comma-separated relations")
    p.add_argument("--include", action="append", default=[])
    p.add_argument("--exclude", action="append", default=[])
    p.add_argument("--group")
    p.add_argument("--forward", action="store_true")
    p.add_argument("--through-laws", action="store_true")
    output_args(p, 5000)
    p.set_defaults(func=cmd_closure)

    s = sub.add_parser("daemon", help="the job daemon (lawleand)").add_subparsers(dest="sub", required=True)
    for name in ("start", "stop", "status"):
        p = s.add_parser(name)
        hostcmd.add_host(p)
        p.set_defaults(func=cmd_daemon)

    s = sub.add_parser("jobs", help="jobs of the daemon (started if needed)").add_subparsers(dest="sub", required=True)
    p = s.add_parser("ls")
    hostcmd.add_host(p)
    p.add_argument("--status")
    p.add_argument("--limit", type=int, default=50)
    p.set_defaults(func=cmd_jobs_ls)
    p = s.add_parser("show")
    hostcmd.add_host(p)
    p.add_argument("job")
    p.set_defaults(func=cmd_jobs_show)
    p = s.add_parser("watch", help="status lines of a job until it ends (the dashboard: `lawlean --job JOB`)")
    hostcmd.add_host(p)
    p.add_argument("job")
    p.add_argument("--every", type=float, default=2.0, metavar="SECONDS", help="seconds between polls")
    p.set_defaults(func=cmd_jobs_watch)
    for name in ("cancel", "pause", "resume"):
        p = s.add_parser(name)
        hostcmd.add_host(p)
        p.add_argument("job")
        p.set_defaults(func=cmd_jobs_act)
    p = s.add_parser("logs", help="the log of a job's run (--follow until the job ends)")
    hostcmd.add_host(p)
    p.add_argument("job")
    p.add_argument("-f", "--follow", action="store_true")
    p.set_defaults(func=hostcmd.cmd_jobs_logs)
    p = s.add_parser("submit", help="queue a stage")
    hostcmd.add_host(p, submit=True)
    p.add_argument("stage")
    p.add_argument("--input-run", action="append", default=[], metavar="RUN")
    p.add_argument("--preset")
    p.add_argument("--law", action="append", default=[])
    p.add_argument("--set", action="append", default=[], metavar="k=v")
    p.add_argument("--article", action="append", default=[])
    p.add_argument("--base-run", metavar="RUN")
    p.add_argument("--split-laws", action="store_true", help="one job per --law")
    p.add_argument("--priority", type=int, default=0)
    p.add_argument("--yes", action="store_true", help="confirm a stage that calls a model")
    p.set_defaults(func=cmd_jobs_submit)

    s = sub.add_parser("flow", help="what a command reads and writes, and plans that reach a goal").add_subparsers(
        dest="sub", required=True)
    p = s.add_parser("plan", help="the jobs that bring about a command or an artifact, in order (optionally submitted as one plan)")
    hostcmd.add_host(p, submit=True)
    p.add_argument("goal", help="a command id (graph.build) or artifact:<name>")
    p.add_argument("--choose", action="append", default=[], metavar="ARTIFACT=COMMAND",
                   help="take this command where several can produce the artifact (the plan lists the choices)")
    p.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                   help="a value the plan leaves open (a run id, a path); sN.NAME=VALUE for one step")
    p.add_argument("--reuse-runs", action="store_true",
                   help="bind inputs to existing succeeded runs and leave out steps whose outputs already exist (the goal is kept)")
    p.add_argument("--json", action="store_true", help="the job list (bodies of POST /v1/plans steps), or the daemon answer with --submit")
    p.add_argument("--plain", action="store_true", help="plain text output (the default; kept for scripts)")
    p.add_argument("--submit", action="store_true", help="send the plan to the daemon (started if needed) as one request")
    p.add_argument("--yes", action="store_true", help="confirm that the plan's model stages can cost money")
    p.set_defaults(func=cmd_flow_plan)
    p = s.add_parser("script", help="the plan of a goal as a bash or PowerShell script that runs as it is")
    p.add_argument("goal", help="a command id (graph.build) or artifact:<name>")
    p.add_argument("--shell", choices=["bash", "powershell"], default="bash")
    p.add_argument("--settings", choices=["flags", "json"], default="flags",
                   help="flags on each command line, or one JSON params file per step (read with --params-file)")
    p.add_argument("--choose", action="append", default=[], metavar="ARTIFACT=COMMAND")
    p.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                   help="a value the plan leaves open; without it the script asks for it at the top")
    p.add_argument("--reuse-runs", action="store_true")
    p.add_argument("--json", action="store_true", help="the script with its values to supply and environment, as the daemon serves it")
    p.set_defaults(func=cmd_flow_script)
    p = s.add_parser("show", help="inputs, outputs and what runs before and after a command")
    p.add_argument("command")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_flow_show)

    s = sub.add_parser("host", help="remote hosts (hosts.local.toml): list them, open or close the SSH forward to a host's daemon"
                       ).add_subparsers(dest="sub", required=True)
    p = s.add_parser("list", help="the host aliases with their compute profile (no machine names)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=hostcmd.cmd_host_list)
    p = s.add_parser("connect", help="open the SSH forward to the daemon of a host and leave it open; prints the local port")
    p.add_argument("alias")
    p.add_argument("--json", action="store_true", help="alias, local port and url, token (keep it in memory) and the host's commit")
    p.add_argument("--no-start", action="store_true", help="do not offer to start a daemon when none runs there")
    p.set_defaults(func=hostcmd.cmd_host_connect)
    p = s.add_parser("disconnect", help="close the forward that `host connect` left open")
    p.add_argument("alias")
    p.set_defaults(func=hostcmd.cmd_host_disconnect)

    from lawlean.cli import configcmd, groups
    configcmd.add_parser(sub)
    groups.add_groups(sub)
    return ap


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    for stream in (sys.stdout, sys.stderr):          # Korean text on a cp1252/cp949 console
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["export"] and not (argv[1:2] and not argv[1].startswith("-")):
        return export_hook(argv[1:])         # the old form: lawlean-cli export --run … --to …
    ap = build_parser()
    a = ap.parse_args(argv)
    if not a.command:
        ap.print_help()
        return 1
    a.raw_argv = argv
    try:
        return a.func(config.load(), a)
    except (hosts_mod.HostError, daemon_client.DaemonError, catalog.CatalogError, duckdb.Error, executor.StageError, partial.ScopeError, pins.PinError, presets.PresetError, runs.RunError, KeyError,
            FileNotFoundError, ValueError) as e:
        print(f"error: {e.args[0] if isinstance(e, KeyError) else e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    finally:
        daemon_remote.close_all()


if __name__ == "__main__":
    sys.exit(main())
