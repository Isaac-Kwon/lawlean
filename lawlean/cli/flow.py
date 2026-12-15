# SPDX-License-Identifier: Apache-2.0
"""Command flow (lawlean.command-flow/v1): which command reads and writes which artifact, and what must run first.

    flow = build_flow()                    # nodes, edges, artifacts, gaps
    predecessors(flow, "graph.build", 2)   # {command id: distance}, what must run before
    successors(flow, "graph.build", 1)     # what it enables

    plan(flow, {"kind": "command", "id": "graph.build"})   # jobs to run, in a valid order (see "Plans" below)

scripts/dev/cli_docs.py calls build_flow() and writes website/docs/assets/command-flow.json (`cli_docs.py --check` keeps
it in sync); the docs page draws it. Everything is derived from the code; nothing is written by hand.

Sources, in order of authority:
  * stage commands: the stage registry (lawlean/platform/stages.py): `inputs` (artifact, producing stage, required) and
    `outputs` (artifact, file patterns, optional). An edge runs from the producing stage to the consumer through the artifact.
  * options that select a run (provider `runs` / `sym_runs` in the CLI schema): the provider arguments `artifact` and
    `stage` say which runs the option accepts, so the option is an input read from the commands that produce them.
    `--input-run` of a stage selects the runs of all its declared inputs.
  * pipelines (`pipeline.*`): the steps they run.
Nothing is invented. What the code does not declare is listed under `gaps`:
  * `tool_outputs`: tools write into `<run>/tool/` and declare no artifact of their own,
  * `tool_inputs`: tools with no option that selects a run, so no declared input,
  * `run_inputs_unspecified`: options that take any run (no `artifact` or `stage` argument),
  * `undescribed`: an artifact or command without an English and Korean description.
  * `unproduced_artifacts`: an input names an artifact that no registered stage outputs.
"""
from __future__ import annotations

from lawlean.cli import schema as cli_schema
from lawlean.platform import stages

SCHEMA = "lawlean.command-flow/v1"
TOOL_OUTPUT = "tool_output"


def _split(value) -> list[str]:
    return [v for v in str(value or "").split(",") if v]


# The fixed text of a script, as templates: ``lawlean.cli.flowplan.script`` fills them in, and the docs page builds the same
# script from the plan steps with the same templates (they are part of the command-flow document).
SCRIPT_TEXT = {
    "title": "lawlean-cli flow script {goal} --shell {shell} --settings {settings}",
    "steps": "{count} step(s). The run id of each step is kept in {vars} and read by the steps after it.",
    "settings_json": ["Settings: every step reads its own params file, params-s1.json, params-s2.json and so on (written below, keys are option names). Edit a file to change a setting;",
                      "add keys from `lawlean-cli GROUP COMMAND --help`. --params-file and the daemon's job params use the same keys."],
    "settings_flags": "Settings: flags on each command line. Add flags from `lawlean-cli GROUP COMMAND --help`, or use "
                      "--settings json for a params file per step.",
    "env_title": "---- environment: optional unless marked REQUIRED; remove the leading '# ' of a line to set it ----",
    "env_none": "(no variables)",
    "env_required": "REQUIRED by {steps}. ",
    "env_when": "Needed when {when} (used by {steps}). ",
    "env_default": " (default: {default})",
    "env_secret": " Secret: keep it in the environment or in the file named by LAWLEAN_SECRETS_FILE; never write it here.",
    "values_title": "---- values you supply ----",
    "value_what": "the {name} option of {step}",
    "value_note": "({step}, option {name})",
    "fill_in": "fill in {var} at the top of this script",
    "reused_title": "---- runs that already exist and are used as they are (--reuse-runs) ----",
    "goal_existing": "note: the goal's own output already exists in run {run}; the last step makes it again.",
    "step_title": "---- {id} {command}{after}",
    "step_after": " (after {deps})",
    "model": "asks before calling the model; add --yes for unattended runs",
}


def build_flow(doc: dict | None = None) -> dict:
    """The command-flow document for the CLI schema ``doc`` (default: the schema of this installation)."""
    doc = doc if doc is not None else cli_schema.document()
    cmds = doc["commands"]
    by_target = {c["target"]: c["id"] for c in cmds if c["kind"] in ("stage", "tool")}
    registry = {s.id: s for s in stages.STAGES}

    def command_of(stage_id: str) -> str | None:
        return by_target.get(stage_id.split(":")[0])

    # artifact -> commands that output it (declared outputs of the registry, optional ones included)
    producers: dict[str, list[str]] = {}
    for s in stages.STAGES:
        cid = command_of(s.id)
        for o in s.outputs:
            if o.when:          # only a variant run writes it: not where a plan gets the artifact from
                continue
            if cid and cid not in producers.setdefault(o.artifact, []):
                producers[o.artifact].append(cid)

    def outputs_of(stage_id: str) -> list[str]:
        s = registry.get(stage_id)
        return sorted({o.artifact for o in s.outputs if not o.optional}) if s else []

    nodes, edges_raw = [], []
    gaps = {"tool_outputs": [], "tool_inputs": [], "run_inputs_unspecified": [], "unproduced_artifacts": [], "undescribed": []}

    for c in cmds:
        node = {"id": c["id"], "group": c["group"], "name": c["name"], "kind": c["kind"], "target": c["target"], "summary": c["summary"],
                "summary_ko": c.get("summary_ko") or "", "resource_class": c.get("resource_class") or "",
                "inputs": [], "outputs": [], "env": list(c.get("env") or []), "secrets": list(c.get("secrets") or []),
                "required_options": [{"name": o["name"], "flag": o["flags"][0], "positional": bool(o.get("positional")),
                                      "type": o["type"]}
                                     for o in c["options"] if o["required"] and o["name"] != "input_run"],
                # what a script needs of the options a plan puts on the command line: required ones, runs it reads, --input-run
                "options": {o["name"]: {"type": o["type"], "multiple": bool(o["multiple"]), "help": o.get("help") or "",
                                        "help_ko": o.get("help_ko") or ""}
                            for o in c["options"] if o["required"] or o["provider"] in ("runs", "sym_runs") or o["name"] == "input_run"}}
        s = registry.get(c["target"]) if c["kind"] in ("stage", "tool") else None
        if s is not None:
            if c["kind"] == "stage":
                for i in s.inputs:
                    src = command_of(i.from_stage)
                    node["inputs"].append({"artifact": i.artifact, "required": i.required, "from": [src] if src else [],
                                           "option": "--input-run", "self": src == c["id"]})
                    made = registry.get(i.from_stage.split(":")[0])
                    if made is None or i.artifact not in {o.artifact for o in made.outputs}:
                        gaps["unproduced_artifacts"].append(f"{c['id']}: {i.artifact} from {i.from_stage}")
                for o in s.outputs:
                    if o.when:
                        continue
                    node["outputs"].append({"artifact": o.artifact, "paths": list(o.paths()), "optional": o.optional})
            else:
                node["outputs"].append({"artifact": TOOL_OUTPUT, "paths": list(stages.ART[TOOL_OUTPUT]), "optional": True,
                                        "declared": False})
                gaps["tool_outputs"].append(c["id"])
        steps = None
        if c["kind"] == "native":
            steps = cli_schema.official_steps() if c["name"] == "official" else cli_schema.PIPELINES[c["name"]][1]
            node["steps"] = [cid for cid in dict.fromkeys(command_of(x) for x in steps) if cid]
        # options that select an existing run
        unspecified = []
        for o in c["options"]:
            if o["provider"] not in ("runs", "sym_runs") or o["name"] == "input_run":
                continue
            args = o.get("provider_args") or {}
            arts = _split(args.get("artifact")) or (["sym_answers"] if o["provider"] == "sym_runs" else [])
            sts = _split(args.get("stage"))
            if not arts and not sts:
                unspecified.append(o["flags"][0])
                node["inputs"].append({"artifact": None, "required": bool(o["required"]), "from": [],
                                       "option": o["flags"][0], "any_run": True})
                continue
            if arts:
                for a in arts:
                    node["inputs"].append({"artifact": a, "required": bool(o["required"]), "from": sorted(producers.get(a, [])),
                                           "option": o["flags"][0], "self": c["id"] in producers.get(a, [])})
            else:
                srcs = [command_of(x) for x in sts if command_of(x)]
                if not srcs:
                    unspecified.append(o["flags"][0])  # only unregistered stage ids named: the run is not declared
                    node["inputs"].append({"artifact": None, "required": bool(o["required"]), "from": [],
                                           "option": o["flags"][0], "any_run": True})
                    continue
                outs = [set(outputs_of(x.split(":")[0])) for x in sts if command_of(x)]
                common = sorted(set.intersection(*outs)) if outs else []
                if not common and all(registry[x.split(":")[0]].kind == "tool" for x in sts if command_of(x)):
                    common = [TOOL_OUTPUT]  # a tool run: its files are the run's `tool_output`
                node["inputs"].append({"artifact": common[0] if len(common) == 1 else None, "required": bool(o["required"]),
                                       "from": srcs, "option": o["flags"][0], "self": c["id"] in srcs,
                                       "run_of_stage": ",".join(sts)})
        if unspecified:
            gaps["run_inputs_unspecified"].append({"command": c["id"], "options": unspecified})
        if c["kind"] == "tool" and not any(i.get("from") for i in node["inputs"]):
            gaps["tool_inputs"].append(c["id"])
        nodes.append(node)

    # edges: one per (producer, consumer), with every artifact that flows through it
    grouped: dict[tuple[str, str], dict] = {}
    for n in nodes:
        for i in n["inputs"]:
            for src in i["from"]:
                if src == n["id"]:
                    continue
                e = grouped.setdefault((src, n["id"]), {"from": src, "to": n["id"], "artifacts": []})
                key = (i["artifact"], i["option"])
                if not any((a["artifact"], a["option"]) == key for a in e["artifacts"]):
                    e["artifacts"].append({"artifact": i["artifact"], "required": i["required"], "option": i["option"]})
    for e in grouped.values():
        e["artifacts"].sort(key=lambda a: (a["artifact"] or "~", a["option"]))
    edges = sorted(grouped.values(), key=lambda e: (e["from"], e["to"]))
    adoc = stages.ARTIFACT_DOC
    artifacts = {a: {"paths": list(stages.ART.get(a, ())), "producers": sorted(p),
                     "desc": adoc.get(a, ("", ""))[0], "desc_ko": adoc.get(a, ("", ""))[1]}
                 for a, p in sorted(producers.items())}
    gaps["undescribed"] = sorted([f"artifact {a}" for a, v in artifacts.items() if not (v["desc"] and v["desc_ko"])]
                                 + [f"command {n['id']}" for n in nodes if not (n.get("summary") and n.get("summary_ko"))])
    gaps["unproduced_artifacts"] = sorted(set(gaps["unproduced_artifacts"]))
    env = {e["name"]: {k: e[k] for k in ("summary", "summary_ko", "type", "default", "allowed", "secret", "scope")}
           for e in doc.get("env", []) if e["scope"] == "user"}
    return {"schema": SCHEMA, "from": ["lawlean.platform.stages", "lawlean.cli.schema"], "nodes": nodes, "edges": edges,
            "artifacts": artifacts, "env": env, "script_text": SCRIPT_TEXT, "gaps": gaps}


def _adjacent(flow: dict, key_from: str, key_to: str, start: str, depth: int) -> dict[str, int]:
    adj: dict[str, list[str]] = {}
    for e in flow["edges"]:
        adj.setdefault(e[key_from], []).append(e[key_to])
    dist, queue = {}, [start]
    seen = {start: 0}
    while queue:
        x = queue.pop(0)
        if seen[x] >= depth:
            continue
        for y in adj.get(x, []):
            if y not in seen:
                seen[y] = seen[x] + 1
                queue.append(y)
                dist[y] = seen[y]
    return dist


def predecessors(flow: dict, command: str, depth: int = 99) -> dict[str, int]:
    """Commands that produce something ``command`` reads, up to ``depth`` links away, as {command id: distance}."""
    return _adjacent(flow, "to", "from", command, depth)


def successors(flow: dict, command: str, depth: int = 99) -> dict[str, int]:
    """Commands that read something ``command`` produces, up to ``depth`` links away, as {command id: distance}."""
    return _adjacent(flow, "from", "to", command, depth)


# ---------------------------------------------------------------- plans
PLAN_SCHEMA = "lawlean.flow-plan/v1"
EXPECTED_GOALS = [{"kind": "command", "id": "llm.sym-merge"}, {"kind": "command", "id": "analysis.survey-penalty"},
                  {"kind": "artifact", "id": "analysis"}]


def _flag_name(flag: str) -> str:
    return flag.lstrip("-").replace("-", "_")


def goals(flow: dict) -> list[dict]:
    """What a plan can be made for: every stage or tool command, and every artifact a registered stage outputs."""
    out = [{"kind": "command", "id": n["id"]} for n in flow["nodes"] if n["kind"] in ("stage", "tool")]
    return out + [{"kind": "artifact", "id": a} for a in flow["artifacts"] if a != TOOL_OUTPUT]


def plan(flow: dict, goal: dict, choices: dict | None = None) -> dict:
    """The jobs that bring about ``goal`` ({"kind": "command" | "artifact", "id": ...}), as a daemon-ready job list.

    The closure runs back through every *required* declared input (optional inputs and options that accept any run are
    not followed: the latter appear as placeholders). Steps come in a valid order (producers before consumers; depth
    first, inputs in declaration order). Where several commands produce the artifact an input needs, the plan lists the
    choice under ``choices`` (key ``"<consumer>:<artifact or option>"``) and takes the first producer unless ``choices``
    names another. Each step is the body of ``POST /v1/jobs`` (daemon-api.md, JobRequest) plus ``depends_on``: the
    earlier steps whose outputs it reads. A run it reads from step ``sN`` is written ``"step:sN"`` in ``request.inputs``
    (artifact -> run) or ``request.params`` (an option that selects a run); a value the reader must supply is a
    ``"<placeholder>"`` string. ``shell`` is the same step as a command line; ``jobs`` is the list of request bodies
    (``{"id", "depends_on", **request}``) that the daemon can take once it supports ``depends_on``.
    """
    choices = choices or {}
    nodes = {n["id"]: n for n in flow["nodes"]}
    picked: list[dict] = []
    if goal["kind"] == "command":
        if goal["id"] not in nodes or nodes[goal["id"]]["kind"] not in ("stage", "tool"):
            raise KeyError(f"not a command that runs as a job: {goal['id']}")
        target = goal["id"]
    else:
        producers = [p for p in flow["artifacts"].get(goal["id"], {}).get("producers", []) if p in nodes]
        if not producers:
            raise KeyError(f"no command outputs the artifact {goal['id']}")
        key = f"goal:{goal['id']}"
        target = _pick(producers, key, goal["id"], "", choices, picked)
    seen: dict[str, str] = {}      # command -> step id
    steps: list[dict] = []
    visiting: set[str] = set()

    def visit(cid: str) -> str | None:
        if cid in seen:
            return seen[cid]
        if cid in visiting:
            return None
        visiting.add(cid)
        node = nodes[cid]
        deps: dict[str, list[dict]] = {}       # dependency command -> [{"artifact", "option"}]
        for i in node["inputs"]:
            if not i["required"] or not i["from"]:
                continue
            cands = [c for c in i["from"] if c != cid and c in nodes and nodes[c]["kind"] in ("stage", "tool")]
            if not cands:
                continue
            chosen = _pick(cands, f"{cid}:{i['artifact'] or i['option']}", i["artifact"], cid, choices, picked)
            dep = visit(chosen)
            if dep is None:
                continue
            deps.setdefault(chosen, []).append({"artifact": i["artifact"], "option": i["option"]})
        visiting.discard(cid)
        sid = f"s{len(steps) + 1}"
        seen[cid] = sid
        steps.append(_step(sid, node, deps, seen, flow.get("env") or {}))
        return sid

    visit(target)
    for s in steps:   # provides: who reads what this step writes
        s["provides"] = []
    by_id = {s["id"]: s for s in steps}
    for s in steps:
        for dep, arts in s.pop("_reads").items():
            for a in arts:
                prov = by_id[dep]["provides"]
                entry = next((p for p in prov if p["artifact"] == a), None)
                if entry is None:
                    entry = {"artifact": a, "to": []}
                    prov.append(entry)
                if s["id"] not in entry["to"]:
                    entry["to"].append(s["id"])
    jobs = [{"id": s["id"], "depends_on": s["depends_on"], **s["request"]} for s in steps]
    return {"schema": PLAN_SCHEMA, "goal": {"kind": goal["kind"], "id": goal["id"]}, "choices": picked, "steps": steps,
            "jobs": jobs}


def _pick(cands: list[str], key: str, artifact, consumer: str, choices: dict, picked: list[dict]) -> str:
    chosen = choices.get(key) if choices.get(key) in cands else cands[0]
    if len(cands) > 1:
        picked.append({"key": key, "artifact": artifact, "consumer": consumer, "options": list(cands), "chosen": chosen})
    return chosen


KEY_OF_BACKEND = {"ANTHROPIC_API_KEY": "anthropic", "OPENROUTER_API_KEY": "openrouter", "OPENAI_API_KEY": "openai"}
SECRETS_FILE = "LAWLEAN_SECRETS_FILE"


def step_env(node: dict, params: dict, env: dict) -> list[dict]:
    """The environment variables a step reads that a person may set (``scope`` user; internal, system and dev variables are
    never listed): ``required`` when the step cannot run without it, else optional with its ``default``. A secret has no value
    and no default; ``where`` says where it can be kept instead of the environment. A key of a backend is required only when
    the step calls a model with that backend (``params.backend``); otherwise it says ``when`` it is needed."""
    out = []
    for name in node.get("env") or []:
        e = env.get(name)
        if e is None:
            continue
        item = {"name": name, "summary": e["summary"], "summary_ko": e["summary_ko"], "type": e["type"],
                "default": None if e["secret"] else e["default"], "allowed": e["allowed"], "secret": e["secret"],
                "required": False, "when": ""}
        if e["secret"]:
            item["where"] = SECRETS_FILE
            backend = KEY_OF_BACKEND.get(name)
            if name in (node.get("secrets") or []):
                item["required"] = True
            elif backend and node["resource_class"] == "llm":
                if params.get("backend") == backend:
                    item["required"] = True
                else:
                    item["when"] = f"the backend is {backend}"
        out.append(item)
    return out


def _step(sid: str, node: dict, deps: dict, seen: dict, env: dict | None = None) -> dict:
    inputs, params, holders, reads, input_runs = {}, {}, {}, {}, []
    argv: list[dict] = []        # the command line as data: {"name": option, "flag": str | None, "value": ...}
    for dep, arts in deps.items():
        ref = f"step:{seen[dep]}"
        reads[seen[dep]] = [a["artifact"] or a["option"] for a in arts]
        for a in arts:
            if a["option"] == "--input-run":
                inputs[a["artifact"]] = ref
                if seen[dep] not in input_runs:
                    input_runs.append(seen[dep])
            else:
                params[_flag_name(a["option"])] = ref
                holders[a["option"]] = f"<run of {seen[dep]}>"
    shell = ["lawlean-cli", node["group"], node["name"]]
    for r in node["required_options"]:
        if r["name"] in params:
            shell.append(r["flag"] + " " + holders[r["flag"]])
            argv.append({"name": r["name"], "flag": r["flag"], "value": params[r["name"]]})
            continue
        any_run = any(i.get("any_run") and i["option"] == r["flag"] for i in node["inputs"])
        value = f"<{r['name']} run>" if any_run else f"<{r['name']}>"
        if r["positional"]:
            shell.append(value)
            argv.append({"name": r["name"], "flag": None, "value": value})
            params[r["name"]] = value
        elif r["type"] == "boolean":
            shell.append(r["flag"])
            argv.append({"name": r["name"], "flag": r["flag"], "value": True})
            params[r["name"]] = True
        else:
            shell.append(f"{r['flag']} {value}")
            argv.append({"name": r["name"], "flag": r["flag"], "value": value})
            params[r["name"]] = value
    for flag, value in holders.items():
        if not any(r["flag"] == flag for r in node["required_options"]):
            shell.append(f"{flag} {value}")
            argv.append({"name": _flag_name(flag), "flag": flag, "value": params[_flag_name(flag)]})
    for run_step in input_runs:
        shell += ["--input-run", f"<run of {run_step}>"]
        argv.append({"name": "input_run", "flag": "--input-run", "value": f"step:{run_step}"})
    request: dict = {"stage": node["target"]}
    if inputs:
        request["inputs"] = inputs
    if params:
        request["params"] = params
    return {"id": sid, "command": node["id"], "kind": node["kind"], "resource_class": node["resource_class"], "request": request,
            "depends_on": [seen[d] for d in deps], "shell": " ".join(shell), "argv": argv,
            "env": step_env(node, params, env or {}), "_reads": reads}


def expected_plans(flow: dict) -> dict:
    """The fixture the docs page and the CLI are tested against: the default plan of each of ``EXPECTED_GOALS``."""
    return {"schema": "lawlean.flow-expected-plans/v1", "plans": [plan(flow, g) for g in EXPECTED_GOALS]}
