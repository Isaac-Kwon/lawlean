# SPDX-License-Identifier: Apache-2.0
"""Command flow (lawlean.command-flow/v1): which command reads and writes which artifact, and what must run first.

    flow = build_flow()                    # nodes, edges, artifacts, gaps
    predecessors(flow, "graph.build", 2)   # {command id: distance}, what must run before
    successors(flow, "graph.build", 1)     # what it enables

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
  * `unproduced_artifacts`: an input names an artifact that no registered stage outputs.
"""
from __future__ import annotations

from lawlean.cli import schema as cli_schema
from lawlean.platform import stages

SCHEMA = "lawlean.command-flow/v1"
TOOL_OUTPUT = "tool_output"


def _split(value) -> list[str]:
    return [v for v in str(value or "").split(",") if v]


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
            if cid and cid not in producers.setdefault(o.artifact, []):
                producers[o.artifact].append(cid)

    def outputs_of(stage_id: str) -> list[str]:
        s = registry.get(stage_id)
        return sorted({o.artifact for o in s.outputs if not o.optional}) if s else []

    nodes, edges_raw = [], []
    gaps = {"tool_outputs": [], "tool_inputs": [], "run_inputs_unspecified": [], "unproduced_artifacts": []}

    for c in cmds:
        node = {"id": c["id"], "group": c["group"], "name": c["name"], "kind": c["kind"], "target": c["target"], "summary": c["summary"],
                "summary_ko": c.get("summary_ko") or "", "resource_class": c.get("resource_class") or "",
                "inputs": [], "outputs": []}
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
    artifacts = {a: {"paths": list(stages.ART.get(a, ())), "producers": sorted(p)} for a, p in sorted(producers.items())}
    gaps["unproduced_artifacts"] = sorted(set(gaps["unproduced_artifacts"]))
    return {"schema": SCHEMA, "from": ["lawlean.platform.stages", "lawlean.cli.schema"], "nodes": nodes, "edges": edges,
            "artifacts": artifacts, "gaps": gaps}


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
