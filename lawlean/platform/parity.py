# SPDX-License-Identifier: Apache-2.0
"""Parameter parity of every command with the script behind it (P5.13).

The rule: ``lawlean-cli`` takes every parameter of the script behind a command. Each option of the script is

* **exposed**: a parameter of the stage or tool (so an option of the command, the TUI form and the GUI form), or
* **managed**: the stage fills it, and the reason is written down here or in the stage's own ``args`` (see ``fixed_flags``).

There is no third state. ``tests/platform/test_parity.py`` builds each script's parser without running it
(``lawlean.cli.introspect``) and fails when a script gains an option that is neither exposed nor declared managed, when a
declared-managed option no longer exists, and when an exposed parameter does not match the script's option in type or choices.

Where things live:

* ``EXPOSE``    parameters added to a stage on top of the ones declared in ``stages.py`` (``extend`` applies them);
* ``MANAGED``   options a stage fills itself, with the reason; options wired in the stage's ``args`` (``--out {work_dir}``) are
                managed by construction and described by ``fixed_flags``;
* ``STOPS``     parameters that make a script stop without its normal output (probe, dry run, list, plan only): the run still
                succeeds, writes ``summary.json`` saying what was done, is not adopted as the stage's current run, and asks
                for no secret when the parameter says it asks no server;
* tools         every option of the script is a parameter, except the result directory (``Tool.out_flag``), which is the run
                directory.

``python -m lawlean.platform.parity`` prints the table (script, option, status, reason); ``--json`` the same as JSON.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from lawlean.officialcheck import registry as _officialcheck

STR = {"type": "string"}
INT = {"type": "integer", "minimum": 0}
POS = {"type": "integer", "minimum": 1}
NUM = {"type": "number", "minimum": 0}
BOOL = {"type": "boolean"}
STRS = {"type": "array", "items": {"type": "string"}}
COUNT = {"type": "integer", "minimum": 0, "maximum": 3}          # -v -vv -vvv: the flag repeated
THINK = {"enum": ["on", "off"]}


@dataclass(frozen=True)
class Opt:
    """A parameter added to a stage: its JSON schema, and the script flag when it differs from ``--<name>``.
    ``many``: the script takes one flag followed by several values (``nargs="*"``), not the flag repeated."""
    schema: dict
    flag: str | None = None
    many: bool = False


@dataclass(frozen=True)
class Managed:
    """An option the stage fills itself. ``see`` names a command that exposes it (an option of another mode of the script)."""
    reason: str
    see: str | None = None


@dataclass(frozen=True)
class Stop:
    what: str                       # one sentence for summary.json: what the run did instead of its normal work
    offline: bool = False           # asks no server and no model, so a secret is not needed


# ---------- exposed ----------

# platform/log.py adds -v/-q/--no-tui to many scripts: they change what the run log holds, so they are parameters like any other.
DISPLAY = {"verbose": Opt(COUNT), "quiet": Opt(BOOL)}      # --no-tui is managed: see NO_TUI
DISPLAY_STAGES = ("01_enumerate", "01b_enumerate_ext", "01c_ccourt", "02a_alias_table", "02_build_graph", "02b_ext_graph",
                  "02c_precedent_graph", "03_analyses", "03b_ext_analyses", "03c_open_texture", "03d_legal_checks",
                  "03e_temporal", "03f_unit_cycles", "03g_implicit_terms", "04_llm_batch", "06_conflicts", "08_term_clusters",
                  "09_predicates", "10_decompose", "11_term_types", "12_base_vocab", "13_sym_run", "14_sym_axes")
# --host stays reserved for the remote execution host of the CLI; the script's --host (the model server) is --llm-host here
LLM_SERVER = {"llm_host": Opt(STR, "--host"), "backends": Opt(STR)}

EXPOSE: dict[str, dict[str, Opt]] = {
    "02_build_graph": {"overlay": Opt(STR), "note": Opt(STR), "lawgo_cache": Opt(STR), "admrule": Opt(STR),
                       "ordinance": Opt(STR), "snapshot": Opt(STR), "settle": Opt(NUM), "rule_records": Opt(STR)},
    "03_analyses": {"note": Opt(STR), "supersedes": Opt(STR)},
    "03e_temporal": {"max_versions": Opt(POS), "workers": Opt(INT)},
    "04_llm_batch": {"shard": Opt(STR), **LLM_SERVER, "num_ctx": Opt(POS), "max_tokens": Opt(POS), "dry_run": Opt(BOOL),
                     "ping": Opt(BOOL), "review_list": Opt(BOOL), "sort": Opt({"enum": ["p", "margin"]})},
    "06_conflicts": {"sort": Opt({"enum": ["p", "margin"]})},
    "13_sym_run": {"upload_workers": Opt(POS), "retry_failed": Opt(BOOL), "only_failed": Opt(BOOL), "recheck": Opt(BOOL),
                   "num_ctx": Opt(POS), "batch_poll": Opt(POS), "est_out": Opt(POS), "hours": Opt(NUM), "rate": Opt(NUM),
                   "per_base": Opt(INT), "per_hub": Opt(INT), "exclude_kinds": Opt(STR), "seed_from": Opt(STR),
                   "batch_chunk": Opt(POS), "judge_workers": Opt(INT), "think": Opt(THINK), "plan_only": Opt(BOOL),
                   **LLM_SERVER, "batch_min": Opt(POS), "candidates": Opt(BOOL), "plan_file": Opt(STR),
                   "dump_requests": Opt(STR), "label_hints": Opt(STR), "label_table": Opt(STR), "label_drafts": Opt(BOOL)},
    "14_sym_axes": {**LLM_SERVER},
    "q6_coverage": {"mismatches": Opt(STR), "compare": Opt(STR)},
    "lawmap": {"audited_cross_law_refs": Opt(INT)},
    "17_check": {"aux": Opt(STR)},
    "batch_map": {"data": Opt(STR), "config": Opt(STR)},
    "lawgo_collect": {"latency": Opt(NUM), "dry_run": Opt(BOOL)},
    "lawgo_collect_all": {"list": Opt(BOOL), "retry_failed": Opt(STRS, many=True),
                          "retry_older_than": Opt(POS),
                          "plain": Opt(BOOL), "glyphs": Opt({"enum": ["auto", "unicode", "basic", "ascii"]}),
                          "no_color": Opt(BOOL)},
}
# parameters that name a run and reach the script as that run's directory
RUN_DIR_PARAMS: dict[str, tuple[str, ...]] = {"02_build_graph": ("rule_records",), "inforce_fetch": ("list_run",),
                                              "13_sym_run": ("label_hints",),
                                              "inforce_convert": ("list_run",),
                                              **{i.stage: ("snapshot", *i.extra) for i in _officialcheck.ITEMS},
                                              **{i.stage: ("snapshot",) for i in __import__("lawlean.official_parse.registry", fromlist=["ITEMS"]).ITEMS}}

from lawlean.interp import registry as _interp  # noqa: E402  (LG7)
RUN_DIR_PARAMS.update(_interp.run_dir_params())
from lawlean.annex import registry as _annex  # noqa: E402  (lane NX)
RUN_DIR_PARAMS.update(_annex.RUN_DIR_PARAMS)
from lawlean.signals import registry as _signals  # noqa: E402  (lane NV)
RUN_DIR_PARAMS.update(_signals.run_dir_params())


def flag_of(name: str, opt: Opt) -> str:
    return opt.flag or "--" + name.replace("_", "-")


def tokens(name: str, opt: Opt) -> list[str]:
    """The argv template elements that carry a parameter to the script."""
    flag = flag_of(name, opt)
    if opt.schema.get("type") == "boolean":
        return ["{bool:%s:%s}" % (name, flag)]
    if opt.schema is COUNT:
        return ["{count:%s:%s}" % (name, flag)]
    if opt.many:
        return ["{many:%s:%s}" % (name, flag)]
    return [flag, "{param:%s}" % name]


def extend(stage) -> None:
    """Add the exposed parameters of this module to a stage (called once, from stages.py). New lists and dicts: the stage tables
    share some of theirs."""
    add = {**(DISPLAY if stage.id in DISPLAY_STAGES else {}), **EXPOSE.get(stage.id, {})}
    new = {k: v for k, v in add.items() if k not in stage.params}
    if not new:
        return
    stage.params = {**stage.params, **{k: v.schema for k, v in new.items()}}
    stage.args = [*stage.args, *[t for k, v in new.items() for t in tokens(k, v)]]


# ---------- managed ----------

FROM_RUN = "filled from the run directory"
ELSEWHERE_LAWGO = "belongs to another mode of the script (collect, fetch, compare, reconcile); the whole command line is collection.lawgo-api"
NO_TUI = "runs never draw a TUI (the executor sets LAWLEAN_TUI=0)"
SCOPE = "set from the scope of the command (--law, --article) by lawlean/platform/partial.py"
INPUT = "the stage links its inputs into the work directory, which is --out; choose them with --input-run"

MANAGED: dict[str, dict[str, Managed]] = {
    "01c_ccourt": {"--oc": Managed("secret: the script falls back to LAWGO_OC (environment or secrets file), checked before a fetch; "
                                   "a key given as a flag would be written into the run manifest")},
    "02_build_graph": {"--aliases": Managed("added by the executor when the aliases input (02a_alias_table) is present")},
    "03_analyses": {"--graph": Managed("the script copies the files of a stage 02 run into --out; " + INPUT)},
    "04_llm_batch": {"--law": Managed(SCOPE), "--articles": Managed(SCOPE),
                     "--all": Managed("added when the command has no scope (the whole corpus)")},
    "13_sym_run": {"--run-dir": Managed("the output directory is OUT/sym_run/run, inside the run directory (--out, --name run)"),
                   "--resume": Managed("a run continues its own answers when it is started again (--name is fixed to run)")},
    "17_batch_fetch": {"--run-dir": Managed("the output directory is OUT/sym_run/run, inside the run directory (--out, --name run)")},
    "18_batch_stats": {"--run-dir": Managed("the directory is OUT/sym_run/run, inside the run directory (--out, --name run)")},
    "q7_rule_checks": {"--analyses": Managed("added by the executor when the analyses input (stage 03) is present")},
    "17_check": {"--run": Managed("added by the executor when a sym run is among the inputs"),
                 "--out": Managed("added by the executor when the 01/02 graph inputs are present"),
                 "--new-run": Managed("a stage run is always a run with a manifest in the run store; the script must not write a second one"),
                 "--note": Managed("only meaningful with --new-run")},
    "batch_map": {"--new": Managed("every stage run starts a new run directory (--run-dir {work_dir}/recover)")},
    "18_closure": {"--run": Managed("added by the executor when a sym run is among the inputs"),
                   "--interactive": Managed("reads queries from standard input, which a run does not have; the query is the parameter")},
    "lawgo_collect": {"--graph": Managed(ELSEWHERE_LAWGO, "collection.lawgo-api"), "--network": Managed(ELSEWHERE_LAWGO, "collection.lawgo-api"),
                      "--to": Managed(ELSEWHERE_LAWGO, "collection.lawgo-api"), "--sample": Managed(ELSEWHERE_LAWGO, "collection.lawgo-api"),
                      "--view": Managed(ELSEWHERE_LAWGO, "collection.lawgo-api")},
    "lawgo_build": {k: Managed(ELSEWHERE_LAWGO, "collection.lawgo-api") for k in (
        "--units", "--graph", "--network", "--law", "--targets", "--gap", "--workers", "--retries", "--summary", "--daily-limit",
        "--limit", "--latency", "--sample", "--runs", "--dry-run", "--refresh", "--view")},
    "lawgo_reconcile": {k: Managed(ELSEWHERE_LAWGO, "collection.lawgo-api") for k in (
        "--law", "--targets", "--gap", "--workers", "--retries", "--summary", "--daily-limit", "--limit", "--latency", "--cache",
        "--runs", "--dry-run", "--refresh")},
    "lawgo_collect_all": {"--workspace": Managed("the workspace of the run: the script is started from this checkout, and the cache and "
                                                 "summary paths are given explicitly")},
}


for _sid in DISPLAY_STAGES:
    MANAGED.setdefault(_sid, {})["--no-tui"] = Managed(NO_TUI)
for _sid, _flags in _annex.MANAGED.items():
    MANAGED.setdefault(_sid, {}).update({f: Managed(why) for f, why in _flags.items()})


def fixed_flags(args: list[str]) -> dict[str, str]:
    """Flags written into a stage's ``args`` without a parameter, with the reason: the value is wired by the stage."""
    out: dict[str, str] = {}
    for i, a in enumerate(args):
        if not a.startswith("-"):
            continue
        nxt = args[i + 1] if i + 1 < len(args) else ""
        if re.fullmatch(r"\{(param|bool|count|many):.*\}", nxt):
            continue                                    # the flag carries a parameter
        if not nxt or nxt.startswith("-"):
            out[a] = "switch fixed by the stage"
            continue
        out[a] = ("filled from the run directory" if "{work_dir}" in nxt else
                  "the pinned corpus checkout" if nxt.startswith("{corpus:") else
                  "the workspace data directory" if "{data_dir}" in nxt else
                  "the workspace run store" if "{runs_dir}" in nxt else
                  "the workspace output directory" if "{out_dir}" in nxt else
                  f"fixed by the stage: {nxt}")
    return out


# ---------- stops ----------

STOP_LIST = Stop("listed what it would work on and stopped", offline=True)
STOPS: dict[str, dict[str, Stop]] = {
    "inforce_fetch": {"dry_run": Stop("listed the requests and stopped; no request was sent", offline=True)},
    "lawgo_collect": {"dry_run": Stop("counted the requests and the expected time and stopped; no request was sent", offline=True)},
    "lawgo_collect_all": {
        "probe": Stop("sent one request per target to check the key and the services, then stopped; answers went to _probe/"),
        "dry_run": Stop("counted the requests left per target and the expected time, then stopped; no request was sent", offline=True),
        "list": STOP_LIST},
    "04_llm_batch": {"dry_run": Stop("wrote the prompts to llm/_dry/ without calling a model", offline=True),
                     "ping": Stop("checked the server connection and the model list, then stopped"),
                     "review_list": Stop("wrote the refcheck review list from stored answers; no model was called", offline=True)},
    "13_sym_run": {"plan_only": Stop("wrote the plan and stopped; no model was called", offline=True),
                   "dump_requests": Stop("wrote the first round of requests to the file named by dump_requests and stopped; "
                                         "no network and no key", offline=True)},
    "tool_collection_lawgo_api": {"dry_run": Stop("counted the requests and stopped; no request was sent", offline=True)},
}


def stopped_by(stage_id: str, params: dict) -> list[tuple[str, Stop]]:
    return [(k, s) for k, s in STOPS.get(stage_id, {}).items() if params.get(k)]


def secrets_needed(stage, params: dict) -> tuple[str, ...]:
    """Secrets to check before a run. A stop that asks no server needs none; the Constitutional Court import needs none."""
    if any(s.offline for _, s in stopped_by(stage.id, params)):
        return ()
    if stage.id == "01c_ccourt":
        return ("LAWGO_OC",) if params.get("mode") == "fetch" else ()
    return tuple(stage.secrets)


def summary(stage_id: str, params: dict, stops: list[tuple[str, Stop]]) -> dict:
    return {"schema": "lawlean.stop-summary/v1", "stage": stage_id, "stopped_by": [k for k, _ in stops],
            "what": "; ".join(s.what for _, s in stops), "params": {k: v for k, v in sorted(params.items())}}


# ---------- comparison with the scripts ----------

REPO = Path(__file__).resolve().parents[2]


def script_target(stage) -> str:
    return ("module:" + stage.module) if stage.module else "scripts/" + stage.script


def introspect(targets: list[str]) -> dict:
    """Argparse definition of each target (``scripts/x.py`` or ``module:x``), read in a fresh interpreter without running anything."""
    from lawlean.platform import tools
    root, env = tools.introspection_env()
    argv = [str(root / t) if t.startswith("scripts/") else t for t in targets]
    r = subprocess.run([sys.executable, "-m", "lawlean.cli.introspect", *argv], capture_output=True, text=True,
                       encoding="utf-8", env=env, cwd=root)
    got = json.loads(r.stdout)
    return {t: got[a] for t, a in zip(targets, argv)}


def arg_tokens(args: list[str], params: dict) -> tuple[dict[str, tuple[str, str]], list[str]]:
    """(flag -> (kind, param) for flags that carry a parameter, positional parameters) of an argv template."""
    flags: dict[str, tuple[str, str]] = {}
    pos: list[str] = []
    for i, a in enumerate(args):
        m = re.fullmatch(r"\{(bool|count|many):(\w+):(-[\w-]+)\}", a)
        if m:
            flags[m.group(3)] = (m.group(1), m.group(2))
            continue
        m = re.fullmatch(r"\{param:(\w+)\}", a)
        if not m:
            continue
        prev = args[i - 1] if i else ""
        if prev.startswith("-"):
            flags[prev] = ("param", m.group(1))
        elif (params.get(m.group(1)) or {}).get("type") == "boolean":
            flags["--" + m.group(1).replace("_", "-")] = ("bool", m.group(1))
        else:
            pos.append(m.group(1))
    return flags, pos


def mode_options(spec: dict, args: list[str], params: dict) -> list[dict]:
    """The options of the script as this stage runs it: the parser's own and those of the sub-command it starts."""
    opts = list(spec["options"])
    subs = spec.get("subcommands") or {}
    first = next((a for a in args if not a.startswith("-")), "")
    if first in subs:
        opts += subs[first]["options"]
    elif subs:
        raise ValueError(f"the stage starts none of the sub-commands {sorted(subs)}")
    return opts


def type_ok(o: dict, schema: dict) -> bool:
    item = schema.get("items", schema) if schema.get("type") == "array" else schema
    kind = {"bool": "boolean", "int": "integer", "float": "number"}.get(o["type"], "string")
    ok = (item.get("type") == kind or "enum" in item and kind == "string"
          or kind == "integer" and item.get("type") == "number" or kind == "string" and not item.get("type"))
    if o["multiple"] != (schema.get("type") == "array"):
        ok = False
    if o.get("choices") and "enum" in item and set(o["choices"]) != set(item["enum"]):
        ok = False
    return ok


def stage_rows(stage, spec: dict, commands: dict | None = None) -> tuple[list[dict], list[str]]:
    """(rows, problems) of one stage: a row per script option with its status, and what is wrong."""
    rows, problems = [], []
    flags, pos = arg_tokens(stage.args, stage.params)
    fixed = fixed_flags(stage.args)
    managed = MANAGED.get(stage.id, {})
    opts = mode_options(spec, stage.args, stage.params)
    seen: set[str] = set()
    for o in opts:
        if o["positional"]:
            continue
        mine = [f for f in o["flags"] if f in flags]
        key = max(o["flags"], key=len)
        seen.update(o["flags"])
        if mine:
            kind, name = flags[mine[0]]
            row = {"option": key, "status": "exposed", "param": name, "reason": ""}
            if name not in stage.params:
                problems.append(f"{stage.id}: {key} is wired to the parameter {name}, which the stage does not declare")
            elif not type_ok(o, stage.params[name]):
                problems.append(f"{stage.id}: parameter {name} does not match {key} ({o['type']}"
                                f"{', choices ' + str(o['choices']) if o.get('choices') else ''}"
                                f"{', repeatable' if o['multiple'] else ''}): {stage.params[name]}")
            if any(f in managed for f in o["flags"]):
                problems.append(f"{stage.id}: {key} is declared managed and is also a parameter")
        elif any(f in fixed for f in o["flags"]):
            f = next(f for f in o["flags"] if f in fixed)
            row = {"option": key, "status": "managed", "param": "", "reason": fixed[f]}
        elif any(f in managed for f in o["flags"]):
            m = managed[next(f for f in o["flags"] if f in managed)]
            row = {"option": key, "status": "managed", "param": "", "reason": m.reason}
            if m.see:
                if not commands or not set(o["flags"]) & set(commands.get(m.see, [])):
                    problems.append(f"{stage.id}: {key} is said to be an option of {m.see}, which does not have it")
        else:
            row = {"option": key, "status": "GAP", "param": "", "reason": ""}
            problems.append(f"{stage.id}: {key} of {stage.script or stage.module} is neither a parameter nor declared managed")
        rows.append(row)
    for f in managed:
        if f not in seen:
            problems.append(f"{stage.id}: {f} is declared managed but the script has no such option")
    for f in fixed:
        if f not in seen:
            problems.append(f"{stage.id}: the stage's args pass {f}, which the script does not have")
    for name in stage.params:
        if name not in {n for _, n in flags.values()} and name not in pos:
            problems.append(f"{stage.id}: parameter {name} is not passed to the script by the stage's args")
    return rows, problems


def tool_rows(tool, spec: dict, exposed: list[str]) -> tuple[list[dict], list[str]]:
    """The same for a tool: every option is a parameter, except the result directory."""
    from lawlean.platform import tools
    node = spec["subcommands"][tool.sub] if tool.sub else spec
    rows, problems = [], []
    for o in node["options"]:
        if o["positional"]:
            continue
        key = max(o["flags"], key=len)
        if o["dest"] == tool.out_flag:
            rows.append({"option": key, "status": "managed", "param": "", "reason": "the result directory is the run directory (<run>/tool/)"})
        elif o["dest"] in exposed:
            rows.append({"option": key, "status": "exposed", "param": o["dest"], "reason": ""})
        else:
            rows.append({"option": key, "status": "GAP", "param": "", "reason": ""})
            problems.append(f"{tool.id}: {key} is not an option of the command")
    return rows, problems


def table() -> tuple[list[dict], list[str]]:
    """Every command's rows: (script, command, option, status, parameter, reason), and the problems found."""
    from lawlean.cli import schema
    from lawlean.platform import stages, tools
    cmds = {c.id: c for c in schema.commands() if c.kind != "native"}
    by_target = {c.target: c for c in cmds.values()}
    flags_of = {cid: [f for o in c.options for f in o.flags] for cid, c in cmds.items()}
    targets = sorted({script_target(s) for s in stages.STAGES if s.kind == "stage"}
                     | {t.target for t in tools.TOOLS if not t.target.startswith("manual:")})
    specs = introspect(targets)
    specs.update(tools.MANUAL_SPECS)
    out, problems = [], []
    for s in stages.STAGES:
        if s.kind != "stage":
            continue
        t = script_target(s)
        if "error" in specs[t]:
            problems.append(f"{s.id}: {t}: {specs[t]['error']}")
            continue
        rows, p = stage_rows(s, specs[t], flags_of)
        problems += p
        out += [{"script": t, "command": by_target[s.id].id, **r} for r in rows if s.id in by_target]
    for t in tools.TOOLS:
        c = by_target[t.id]
        if t.target.startswith("manual:") or "error" in specs[t.target]:
            if not t.target.startswith("manual:"):
                problems.append(f"{t.id}: {t.target}: {specs[t.target]['error']}")
                continue
        rows, p = tool_rows(t, specs[t.target], [o.name for o in c.options])
        problems += p
        out += [{"script": t.target, "command": c.id, **r} for r in rows]
    return out, problems


if __name__ == "__main__":
    rows, problems = table()
    if "--json" in sys.argv:
        print(json.dumps({"rows": rows, "problems": problems}, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(f"{r['script']:40} {r['command']:34} {r['option']:26} {r['status']:8} {r['param'] or r['reason']}")
        print(f"\n{len(rows)} options, {sum(r['status'] == 'exposed' for r in rows)} exposed, "
              f"{sum(r['status'] == 'managed' for r in rows)} managed, {len(problems)} problems")
        for p in problems:
            print("PROBLEM", p)
    sys.exit(1 if problems else 0)

_NOT_HERE = "an option of another item of scripts/interp_check.py; see {}"
for _it in _interp.ITEMS:
    MANAGED.setdefault(_it.stage, {})
    for _p in ("fields", "threshold", "index", "findings", "questions", "top", "min_amendments"):
        if _p not in (*_interp.COMMON, *_it.params):
            _see = next(x for x in _interp.ITEMS if _p in x.params)
            MANAGED[_it.stage]["--" + _p.replace("_", "-")] = Managed(_NOT_HERE.format(_see.command), "analysis." + _see.command)

_NOT_HERE_SIG = "an option of another item of scripts/signals_check.py; see {}"
for _it in _signals.ITEMS:
    MANAGED.setdefault(_it.stage, {})
    for _p in (*_signals.RUNS, "years", "scope", "reps", "seed", "targets"):
        if _p not in (*_signals.COMMON, *_it.params):
            _see = next(x for x in _signals.ITEMS if _p in x.params)
            MANAGED[_it.stage]["--" + _p.replace("_", "-")] = Managed(_NOT_HERE_SIG.format(_see.command), "analysis." + _see.command)

# LG6: --findings belongs to official-unknown-words only
for _i in _officialcheck.ITEMS:
    if "findings" not in _i.extra:
        MANAGED.setdefault(_i.stage, {})["--findings"] = Managed(
            "an option of another item of scripts/official_check.py; see official-unknown-words",
            "analysis.official-unknown-words")
