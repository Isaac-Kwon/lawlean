# SPDX-License-Identifier: Apache-2.0
"""``lawlean-cli flow plan|show``: goal plans (lawlean/cli/flow.py) made usable.

A plan is the list of jobs that bring about a goal (a command, or an artifact), in the form the daemon takes
(``POST /v1/plans``, docs/contracts/daemon-api.md §4a). This module is shared by the CLI, the TUI and, through the
daemon's ``/v1/cli/schema``, the GUI:

    plan = build(cfg, goal, choose={"edges": "graph.build"}, sets={"gate": "<run id>"}, reuse=True)
    plan["jobs"]           # the request bodies, with ``depends_on`` and "step:<id>" values
    plan["reused"]         # [{"step", "command", "stage", "run_id"}]: steps left out because a succeeded run exists
    plan["placeholders"]   # [{"step", "key", "value"}]: values the user still has to supply
    model_steps(plan)      # the steps that call a model; a confirmation lists each of them once
    submit(client, plan)   # one atomic request; the daemon keeps the plan going when the client disconnects

``--reuse-runs`` only reuses a run that is safe: it succeeded, may be adopted under the corpus pins, was made from the very
runs this plan binds (its ``parent_runs``), and has the parameters the plan fixes. The goal step itself is always kept.
"""
from __future__ import annotations

import copy
import json
import re

from lawlean.cli import flow as cflow
from lawlean.daemon import submitkeys
from lawlean.platform import executor, pins, runs, stages

PLACEHOLDER = re.compile(r"^<([^<>]+)>$")
STEP_VALUE = "step:"


def parse_goal(text: str) -> dict:
    """``graph.build`` or ``artifact:analysis``."""
    if text.startswith("artifact:"):
        return {"kind": "artifact", "id": text.split(":", 1)[1]}
    return {"kind": "command", "id": text}


def goal_text(goal: dict) -> str:
    return goal["id"] if goal["kind"] == "command" else f"artifact:{goal['id']}"


def parse_pairs(items: list[str], flag: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in items or []:
        key, sep, value = item.partition("=")
        if not sep or not key.strip():
            raise executor.StageError(f"{flag} needs NAME=VALUE, got {item!r}")
        out[key.strip()] = value
    return out


def _jobs(steps: list[dict]) -> list[dict]:
    return [{"id": s["id"], "depends_on": list(s["depends_on"]), **s["request"]} for s in steps]


def _holder(value: str) -> str | None:
    m = PLACEHOLDER.match(value) if isinstance(value, str) else None
    return m.group(1) if m else None


def _quote(value: str) -> str:
    return f'"{value}"' if re.search(r"\s", value) else value


def _choose(flow: dict, goal: dict, choose: dict[str, str]) -> dict:
    """The plan with ``ARTIFACT=COMMAND`` choices applied. ARTIFACT is an artifact (or the option) an input needs, or the full
    key ``<consumer>:<artifact>`` shown in the plan; the plan is made again until the choices it offers are all answered."""
    keys: dict[str, str] = {}
    plan = cflow.plan(flow, goal)
    used: set[str] = set()
    for _ in range(len(choose) + 8):
        changed = False
        for c in plan["choices"]:
            for name, command in choose.items():
                if name not in (c["key"], c["artifact"]) and c["key"].split(":", 1)[-1] != name:
                    continue
                used.add(name)
                if command not in c["options"]:
                    raise executor.StageError(f"{command} does not produce {c['artifact'] or name} here; "
                                              f"options: {', '.join(c['options'])}")
                if keys.get(c["key"]) != command:
                    keys[c["key"]] = command
                    changed = True
        if not changed:
            break
        plan = cflow.plan(flow, goal, keys)
    unknown = sorted(set(choose) - used)
    if unknown:
        offered = sorted({c["artifact"] or c["key"] for c in plan["choices"]})
        raise executor.StageError(f"no choice named {', '.join(unknown)} in this plan"
                                  + (f" (choices: {', '.join(offered)})" if offered else " (the plan has no alternative producers)"))
    return plan


def _apply_sets(plan: dict, sets: dict[str, str]) -> None:
    """``NAME=VALUE`` replaces every ``<NAME>`` / ``<NAME run>`` of the parameters; ``sN.NAME=VALUE`` only in that step."""
    used: set[str] = set()
    for step in plan["steps"]:
        params = step["request"].get("params") or {}
        for key, value in list(params.items()):
            holder = _holder(value)
            if holder is None or holder.startswith("run of "):
                continue
            for name, given in sets.items():
                scoped = name.split(".", 1)
                if len(scoped) == 2 and scoped[0] == step["id"]:
                    target = scoped[1]
                else:
                    target = name
                if target != key and target + " run" != holder and target != holder:
                    continue
                stage = stages.get(step["request"]["stage"])
                from lawlean.cli.main import parse_sets
                params[key] = parse_sets(stage, [f"{key}={given}"]).get(key, given)
                step["shell"] = step["shell"].replace(f"<{holder}>", _quote(given))
                for item in step["argv"]:
                    if item["name"] == key and item["value"] == value:
                        item["value"] = given
                used.add(name)
    unknown = sorted(set(sets) - used)
    if unknown:
        raise executor.StageError(f"no placeholder named {', '.join(unknown)} in this plan "
                                  f"(open: {', '.join(sorted({p['key'] for p in placeholders(plan)})) or 'none'})")


def placeholders(plan: dict) -> list[dict]:
    out = []
    for step in plan["steps"]:
        for section in ("inputs", "params"):
            for key, value in (step["request"].get(section) or {}).items():
                for item in value if isinstance(value, list) else [value]:
                    if _holder(item) is not None:
                        out.append({"step": step["id"], "key": key, "value": item})
    return out


def _reuse(cfg, plan: dict, store: runs.Store | None = None) -> None:
    """Drop the steps whose outputs already exist and bind their consumers to those runs."""
    store = store or runs.Store(cfg.out, cfg.workspace)
    pinned = pins.pinned()
    existing = [r for r in store.all() if not store.adoption_problem(r, pinned)]
    goal_step = plan["steps"][-1]["id"]
    plan["goal_existing"] = None
    bound: dict[str, str] = {}                       # step id -> run id, for the steps reused so far
    kept: list[dict] = []
    reused: list[dict] = []
    for step in plan["steps"]:
        req = step["request"]
        deps = step["depends_on"]
        found = None
        if all(d in bound for d in deps) and not placeholders({"steps": [step]}):
            fixed = {k: v for k, v in (req.get("params") or {}).items()
                     if not (isinstance(v, str) and v.startswith(STEP_VALUE)) and not
                     (isinstance(v, list) and any(str(i).startswith(STEP_VALUE) for i in v))}
            wanted = {bound[d] for d in deps}
            # a plan request carries no scope and no base_run, so a partial run (scoped, or a delta onto a base run) is no match
            cands = [r for r in existing if r.stage == req["stage"] and not r.m.get("scope") and not r.m.get("base_run")
                     and wanted <= set(r.m.get("parent_runs") or [])
                     and all((r.m.get("params") or {}).get(k) == v for k, v in fixed.items())]
            if cands:
                cur = store.current(req["stage"])
                cands.sort(key=lambda r: (cur is not None and r.id == cur.id, r.m["created_at"], r.id), reverse=True)
                found = cands[0]
        if found and step["id"] == goal_step:
            plan["goal_existing"] = {"run_id": found.id, "stage": req["stage"]}      # the goal step is kept all the same
            found = None
        if found:
            bound[step["id"]] = found.id
            reused.append({"step": step["id"], "command": step["command"], "stage": req["stage"], "run_id": found.id})
        else:
            kept.append(step)
    if not reused:
        return

    def bind(value):
        if isinstance(value, list):
            return [bind(v) for v in value]
        if isinstance(value, str) and value.startswith(STEP_VALUE) and value[len(STEP_VALUE):] in bound:
            return bound[value[len(STEP_VALUE):]]
        return value

    for step in kept:
        for section in ("inputs", "params"):
            if step["request"].get(section):
                step["request"][section] = {k: bind(v) for k, v in step["request"][section].items()}
        for item in step["argv"]:
            item["value"] = bind(item["value"])
        step["depends_on"] = [d for d in step["depends_on"] if d not in bound]
        for sid, run_id in bound.items():
            step["shell"] = step["shell"].replace(f"<run of {sid}>", run_id)
        step["provides"] = [{**p, "to": [t for t in p["to"]]} for p in step.get("provides", [])]
    left = {s["id"] for s in kept}
    for step in kept:
        step["provides"] = [{"artifact": p["artifact"], "to": [t for t in p["to"] if t in left]} for p in step["provides"]]
    plan["steps"] = kept
    plan["reused"] = reused


def build(cfg, goal: dict, choose: dict[str, str] | None = None, sets: dict[str, str] | None = None, reuse: bool = False,
          flow: dict | None = None, store: runs.Store | None = None) -> dict:
    """The goal plan of ``cflow.plan`` with choices, values and reuse applied (see the module text)."""
    flow = flow or cflow.build_flow()
    try:
        plan = _choose(flow, goal, choose or {})
    except KeyError as e:
        raise executor.StageError(str(e.args[0])) from None
    plan = copy.deepcopy(plan)
    plan["reused"] = []
    plan["goal_existing"] = None
    if sets:
        _apply_sets(plan, sets)
    if reuse:
        _reuse(cfg, plan, store)
    plan["jobs"] = _jobs(plan["steps"])
    plan["placeholders"] = placeholders(plan)
    return plan


def model_steps(plan: dict) -> list[dict]:
    """Steps that call a model: the confirmation names each stage once, with the model when the plan fixes it."""
    out, seen = [], set()
    for s in plan["steps"]:
        if s["resource_class"] == "llm" and s["request"]["stage"] not in seen:
            seen.add(s["request"]["stage"])
            out.append({"step": s["id"], "command": s["command"], "stage": s["request"]["stage"],
                        "model": (s["request"].get("params") or {}).get("model")})
    return out


def confirm_text(plan: dict) -> str:
    lines = [f"{len(plan['jobs'])} jobs for {goal_text(plan['goal'])}; these stages call a model and can cost money:"]
    lines += [f"  {m['step']}  {m['command']}  ({m['stage']}; model {m['model'] or 'the backend default'})" for m in model_steps(plan)]
    lines.append("Submit the whole plan?")
    return "\n".join(lines)


def check_ready(plan: dict) -> None:
    open_ = plan["placeholders"] if "placeholders" in plan else placeholders(plan)
    if open_:
        raise executor.StageError("the plan still needs values: " + ", ".join(f"{p['step']}.{p['key']} {p['value']}" for p in open_)
                                  + " (give them with --set NAME=VALUE)")


def submit(client, plan: dict, keys: submitkeys.SubmitKeys, host: str) -> dict:
    """POST the plan to the daemon in one request; -> {"plan_id", "steps": [{"id", "job"}]}."""
    check_ready(plan)
    if not plan["jobs"]:
        raise executor.StageError("nothing to submit: the plan has no steps")
    ((_, done, error),) = submitkeys.send(client, keys, host, "/v1/plans", [{"steps": plan["jobs"]}])
    if error:
        raise error
    return done


# ---------- text ----------

def lines(plan: dict) -> list[str]:
    """The plan as plain text: one block per step."""
    out = [f"plan for {goal_text(plan['goal'])}: {len(plan['steps'])} step(s)"
           + (f", {len(plan['reused'])} reused" if plan.get("reused") else "")]
    for r in plan.get("reused", []):
        out.append(f"  reuse {r['step']}  {r['command']}  run {r['run_id']}")
    if plan.get("goal_existing"):
        g = plan["goal_existing"]
        out.append(f"  note: the goal's own output already exists in run {g['run_id']} ({g['stage']}); the goal step is kept, "
                   "leave it out of the submit if that run is what you want")
    for c in plan["choices"]:
        out.append(f"  choice {c['key']}: {c['chosen']} (or {', '.join(o for o in c['options'] if o != c['chosen'])})")
    for s in plan["steps"]:
        after = f"  after {', '.join(s['depends_on'])}" if s["depends_on"] else ""
        model = "  [calls a model]" if s["resource_class"] == "llm" else ""
        out.append(f"{s['id']:<4}{s['command']}{after}{model}")
        out.append(f"      {s['shell']}")
    for p in plan["placeholders"]:
        out.append(f"  needs {p['step']}.{p['key']} = {p['value']}")
    return out


def show_lines(flow: dict, command: str) -> list[str]:
    node = next((n for n in flow["nodes"] if n["id"] == command), None)
    if node is None:
        raise executor.StageError(f"unknown command {command} (see `lawlean-cli schema`)")
    out = [f"{node['id']}  [{node['kind']}]  {node['summary']}", "reads:"]
    for i in node["inputs"]:
        what = i["artifact"] or "a run (any)"
        src = f"from {', '.join(i['from'])}" if i["from"] else "from a run you name"
        out.append(f"  {what}  via {i['option']}  {src}  ({'required' if i['required'] else 'optional'})")
    if not node["inputs"]:
        out.append("  nothing declared")
    out.append("writes:")
    for o in node["outputs"]:
        out.append(f"  {o['artifact']}  {', '.join(o['paths'])}" + ("  (optional)" if o["optional"] else ""))
    if not node["outputs"]:
        out.append("  nothing declared")
    before = cflow.predecessors(flow, command)
    after = cflow.successors(flow, command)
    out.append("before (direct): " + (", ".join(c for c, d in before.items() if d == 1) or "-"))
    out.append("before (all): " + (", ".join(sorted(before)) or "-"))
    out.append("after (direct): " + (", ".join(c for c, d in after.items() if d == 1) or "-"))
    out.append("after (all): " + (", ".join(sorted(after)) or "-"))
    return out


# ---------- scripts ----------
#
# ``script(plan, shell, settings)`` writes a plan as a shell script that runs as it stands:
#
#   header      the goal, `set -euo pipefail` (bash) or `$ErrorActionPreference = 'Stop'` (PowerShell), and how settings are given
#   environment one commented `export NAME=value` / `$env:NAME = 'value'` line per variable the steps read, with what it is for;
#               REQUIRED ones are marked (a secret is named, never given a value: keep it in the environment or in the JSON file
#               named by LAWLEAN_SECRETS_FILE)
#   values      what the user must supply (the plan's "<placeholder>" values) as variables with a comment; the script stops
#               when one is empty
#   steps       one command per step, `S1=$(lawlean-cli ... --print-run-id)`: the run id of a step is kept in S<n> and the later
#               steps read it. With settings "json" the step first writes `params-s<n>.json` (a heredoc / here-string) and the
#               command reads it with `--params-file`; with "flags" every setting is a flag on the command line.
#
# A failing step stops the script (`set -e`; in PowerShell an explicit check of $LASTEXITCODE after each command).

SCRIPT_SCHEMA = "lawlean.flow-script/v1"
SHELLS = ("bash", "powershell")
SETTINGS = ("flags", "json")
SAFE = re.compile(r"^[A-Za-z0-9_./:=+@%,-]+$")
PRINT_RUN_ID = "--print-run-id"
T = cflow.SCRIPT_TEXT


class _Ref:
    """A value that is only known when the script runs: the run id of a step, or a value the user supplies."""

    def __init__(self, var: str):
        self.var = var


def _command_of(command_id: str):
    from lawlean.cli import schema
    group, _, name = command_id.partition(".")
    return schema.find(group, name)


def _typed(option, value):
    if not isinstance(value, str) or option is None:
        return value
    try:
        if option.type == "integer":
            return int(value)
        if option.type == "number":
            return float(value)
    except ValueError:
        return value
    if option.type == "boolean":
        return value.lower() in ("1", "true", "yes")
    return value


def user_variables(plan: dict) -> list[dict]:
    """The values the user supplies: one variable per placeholder. A name used once is the option's name in capitals
    (``GATE``); used in several steps it gets the step in front (``S4_GATE``)."""
    found: list[tuple[str, str, str]] = []
    for step in plan["steps"]:
        for item in step["argv"]:
            if isinstance(item["value"], str) and _holder(item["value"]) is not None:
                found.append((step["id"], item["name"], item["value"]))
    out = []
    for sid, name, value in found:
        same = sum(1 for _, n, _ in found if n == name)
        var = re.sub(r"\W", "_", name).upper()
        if same > 1:
            var = f"{sid.upper()}_{var}"
        step = next(s for s in plan["steps"] if s["id"] == sid)
        try:
            opt = _command_of(step["command"]).option(name)
            help_ = opt.help
        except KeyError:
            help_ = ""
        out.append({"var": var, "step": sid, "name": name, "help": help_, "placeholder": value})
    return out


def script_env(plan: dict) -> list[dict]:
    """The environment of the whole script: the variables of every step once, REQUIRED when a step requires them."""
    merged: dict[str, dict] = {}
    for step in plan["steps"]:
        for e in step.get("env", []):
            m = merged.setdefault(e["name"], {**e, "required": False, "steps": [], "when": e["when"]})
            m["steps"].append(step["id"])
            if e["required"]:
                m["required"], m["when"] = True, ""
            elif not m["required"] and e["when"]:
                m["when"] = e["when"]
    return sorted(merged.values(), key=lambda e: (not e["required"], bool(e["when"]), e["secret"] is False, e["name"]))


def _sh_quote(text: str) -> str:
    return text if SAFE.match(text) else "'" + text.replace("'", "'\"'\"'") + "'"


def _ps_quote(text: str) -> str:
    return text if SAFE.match(text) else "'" + text.replace("'", "''") + "'"


def _comment(text: str) -> str:
    return " ".join(str(text).split())


def _json_lines(obj: dict, shell: str) -> list[str]:
    """Pretty JSON where a run id or a user value is `"$S1"` (expanded when the heredoc or here-string is read)."""
    def lit(text: str) -> str:
        t = json.dumps(text, ensure_ascii=False)
        if shell == "bash":
            return t.replace("\\", "\\\\").replace("$", "\\$").replace("`", "\\`")
        return t.replace("`", "``").replace("$", "`$")

    def one(v, quoted: bool = True) -> str:
        if isinstance(v, _Ref):
            return f'"${v.var}"' if quoted else f"${v.var}"
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return json.dumps(v)
        return lit(str(v))

    rows = []
    for key, v in obj.items():
        if isinstance(v, list):
            body = ",\n".join("  " + one(i) for i in v)
            rows.append(f' "{key}": [\n{body}\n ]')
        else:
            rows.append(f' "{key}": {one(v[0], v[1]) if isinstance(v, tuple) else one(v)}')
    return ["{", ",\n".join(rows), "}"] if rows else ["{}"]


def script(plan: dict, shell: str = "bash", settings: str = "flags") -> str:
    if shell not in SHELLS or settings not in SETTINGS:
        raise executor.StageError(f"--shell is one of {', '.join(SHELLS)}; --settings is one of {', '.join(SETTINGS)}")
    ps = shell == "powershell"
    goal = goal_text(plan["goal"])
    users = {(u["step"], u["name"]): u["var"] for u in user_variables(plan)}
    reused = {r["step"]: r for r in plan.get("reused", [])}
    q = _ps_quote if ps else _sh_quote
    out: list[str] = []
    add = out.append
    cmt = "#"
    if not ps:
        add("#!/usr/bin/env bash")
    add("# " + T["title"].format(goal=goal, shell=shell, settings=settings))
    names = ", ".join(f"{'$' if ps else ''}{s['id'].upper()}" for s in plan["steps"][:3]) + (", ..." if len(plan["steps"]) > 3 else "")
    add("# " + T["steps"].format(count=len(plan["steps"]), vars=names))
    if settings == "json":
        for line in T["settings_json"]:
            add("# " + line)
    else:
        add("# " + T["settings_flags"])
    add("$ErrorActionPreference = 'Stop'" if ps else "set -euo pipefail")
    add("")
    env = script_env(plan)
    add("# " + T["env_title"])
    if not env:
        add("# " + T["env_none"])
    for e in env:
        if e["secret"]:
            value = "..."
            note = _comment(e["summary"]) + T["env_secret"]
        else:
            value = e["default"] if e["default"] not in (None, "") else "..."
            note = _comment(e["summary"]) + (T["env_default"].format(default=e["default"]) if e["default"] not in (None, "") else "")
        flag = T["env_required"].format(steps=", ".join(e["steps"])) if e["required"] else (
            T["env_when"].format(when=e["when"], steps=", ".join(e["steps"])) if e["when"] else "")
        shown = "'...'" if value == "..." else (_ps_quote(value) if ps else _sh_quote(value))
        line = f"$env:{e['name']} = {shown}" if ps else f"export {e['name']}={shown}"
        add(f"# {line}   # {flag}{note}")
    if users:
        add("")
        add("# " + T["values_title"])
        for u in user_variables(plan):
            value = ""
            what = _comment(u["help"]) or T["value_what"].format(name=u["name"], step=u["step"])
            if ps:
                add(f"${u['var']} = ''   # {what} " + T["value_note"].format(step=u["step"], name=u["name"]))
                add(f"if (-not ${u['var']}) {{ throw '" + T["fill_in"].format(var="$" + u["var"]) + "' }")
            else:
                add(f"{u['var']}=''   # {what} " + T["value_note"].format(step=u["step"], name=u["name"]))
                add(f': "${{{u["var"]}:?' + T["fill_in"].format(var=u["var"]) + '}"')
    if reused:
        add("")
        add("# " + T["reused_title"])
        for r in reused.values():
            add(f"# {r['step']} {r['command']}: {r['run_id']}")
    if plan.get("goal_existing"):
        g = plan["goal_existing"]
        add("# " + T["goal_existing"].format(run=g["run_id"]))
    add("")
    steps = {s["id"]: s for s in plan["steps"]}
    for step in plan["steps"]:
        sid = step["id"]
        var = sid.upper()
        cmd = _command_of(step["command"])
        group, name = step["command"].split(".", 1)
        after = T["step_after"].format(deps=", ".join(step["depends_on"])) if step["depends_on"] else ""
        add("# " + T["step_title"].format(id=sid, command=step["command"], after=after))
        if step["resource_class"] == "llm":
            add("# " + T["model"])
        items = [dict(i) for i in step["argv"]]

        def val(item):
            v = item["value"]
            if isinstance(v, str) and v.startswith(STEP_VALUE):
                return _Ref(v[len(STEP_VALUE):].upper())
            if isinstance(v, str) and _holder(v) is not None:
                return _Ref(users[(sid, item["name"])])
            return _typed(next((o for o in cmd.options if o.name == item["name"]), None), v)

        def arg(v):
            if isinstance(v, _Ref):
                return f"${v.var}" if ps else f'"${v.var}"'
            return q(str(v))

        if settings == "json":
            data: dict = {}
            for item in items:
                opt = next((o for o in cmd.options if o.name == item["name"]), None)
                v = val(item)
                if isinstance(v, _Ref) and opt is not None and opt.type in ("integer", "number", "boolean") and v.var in users.values():
                    v = (v, False)
                if item["name"] == "input_run" or (opt is not None and opt.multiple):
                    data.setdefault(item["name"], []).append(v)
                else:
                    data[item["name"]] = v
            body = _json_lines(data, shell)
            file = f"params-{sid}.json"
            if ps:
                add(f"$Json = @\"")
                out.extend(body)
                add("\"@")
                add(f"$Params{var} = Join-Path (Get-Location).Path '{file}'")
                add(f"[System.IO.File]::WriteAllText($Params{var}, $Json)")
                args = ["--params-file", f"$Params{var}"]
            else:
                add(f"cat > {file} <<PARAMS_EOF")
                out.extend(body)
                add("PARAMS_EOF")
                args = ["--params-file", file]
        else:
            args = []
            for item in items:
                v = val(item)
                if item["flag"] is None:
                    args.append(arg(v))
                elif v is True:
                    args.append(item["flag"])
                else:
                    args += [item["flag"], arg(v)]
        line = " ".join(["lawlean-cli", group, name, *args, PRINT_RUN_ID])
        if ps:
            add(f"${var} = {line}")
            add(f"if ($LASTEXITCODE -ne 0) {{ throw '{step['command']} failed' }}")
        else:
            add(f"{var}=$({line})")
        add("")
    last = plan["steps"][-1]["id"].upper() if plan["steps"] else ""
    if last:
        add(f'Write-Output "{goal}: run ${last}"' if ps else f'echo "{goal}: run ${last}"')
    return "\n".join(out) + "\n"


def script_doc(plan: dict, shell: str = "bash", settings: str = "flags") -> dict:
    """The script and what a client shows beside it: the values to supply and the environment."""
    return {"schema": SCRIPT_SCHEMA, "goal": plan["goal"], "shell": shell, "settings": settings,
            "script": script(plan, shell, settings), "values": user_variables(plan), "env": script_env(plan),
            "reused": plan.get("reused", []), "goal_existing": plan.get("goal_existing")}


EXPECTED_SCRIPTS_SCHEMA = "lawlean.flow-expected-scripts/v1"


def expected_scripts(flow: dict) -> dict:
    """The fixture the docs page's script builder is tested against: the scripts of the default plan of each of
    ``cflow.EXPECTED_GOALS``, in every shell and settings form. ``{goal text: {shell: {settings: script}}}``."""
    goals = {}
    for g in cflow.EXPECTED_GOALS:
        plan = build(None, g, flow=flow)
        goals[goal_text(g)] = {sh: {st: script(plan, sh, st) for st in SETTINGS} for sh in SHELLS}
    return {"schema": EXPECTED_SCRIPTS_SCHEMA, "goals": goals}
