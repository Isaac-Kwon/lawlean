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
import re

from lawlean.cli import flow as cflow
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


def submit(client, plan: dict, key: str | None = None) -> dict:
    """POST the plan to the daemon in one request; -> {"plan_id", "steps": [{"id", "job"}]}."""
    check_ready(plan)
    if not plan["jobs"]:
        raise executor.StageError("nothing to submit: the plan has no steps")
    return client.post("/v1/plans", {"steps": plan["jobs"]}, {"Idempotency-Key": key} if key else None)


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
