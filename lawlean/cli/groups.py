# SPDX-License-Identifier: Apache-2.0
"""``lawlean-cli <group> <command>``, built from the schema, plus ``schema``, ``choices`` and ``complete``.

Nothing here is written per command: parsers, execution and value listing all read ``lawlean.cli.schema``.
"""
from __future__ import annotations

import argparse
import json
import sys
from argparse import SUPPRESS
from pathlib import Path
from types import SimpleNamespace

from lawlean.cli import hostcmd, providers, schema
from lawlean.daemon import remote
from lawlean.platform import executor, hosts, presets, stages

COMMON_STAGE = {"input_run", "law", "article", "base_run", "preset", "job", "yes"}
CONVERT = {"integer": int, "number": float}


def add_options(p: argparse.ArgumentParser, cmd: schema.Command) -> None:
    for o in cmd.options:
        kw: dict = {"help": o.help, "default": SUPPRESS}
        if o.positional:           # optional for argparse: --params-file may supply it; run_command checks `required`
            p.add_argument(o.name, nargs="*" if o.multiple else "?", type=CONVERT.get(o.type), **kw)
            continue
        kw["dest"] = o.name
        if o.type == "boolean":
            p.add_argument(*o.flags, action="store_true", **kw)
            continue
        if o.multiple:
            kw["action"] = "append"
        if o.choices:
            kw["choices"] = o.choices
        if o.type in CONVERT:
            kw["type"] = CONVERT[o.type]
        p.add_argument(*o.flags, metavar=o.name.upper(), **kw)


def add_groups(sub) -> None:
    by_group: dict[str, list[schema.Command]] = {}
    for c in schema.commands():
        by_group.setdefault(c.group, []).append(c)
    for g, cmds in by_group.items():
        gp = sub.add_parser(g, help=schema.GROUPS[g])
        gs = gp.add_subparsers(dest="sub", metavar="command", required=True)
        for c in cmds:
            p = gs.add_parser(c.name, help=c.summary, description=c.description,
                              epilog="Example: " + c.examples[0] if c.examples else None)
            add_options(p, c)
            p.set_defaults(func=run_command, schema_command=c)

    p = sub.add_parser("schema", help="the command schema (groups, commands, options, choice providers)")
    p.add_argument("--json", action="store_true", help="the full lawlean.cli-schema/v1 document")
    p.add_argument("group", nargs="?")
    p.add_argument("name", nargs="?", metavar="command")
    p.set_defaults(func=cmd_schema)

    p = sub.add_parser("choices", help="list the valid values of one option")
    p.add_argument("group")
    p.add_argument("name", metavar="command")
    p.add_argument("option")
    p.add_argument("--filter", help="only values or labels that contain this text")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--arg", action="append", default=[], metavar="k=v", help="override an argument of the provider")
    hostcmd.add_host(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_choices)

    p = sub.add_parser("inventory", help="every script and entry point, its behaviours and the command that covers it")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_inventory)

    p = sub.add_parser("env", help="every environment variable lawlean reads, with its default and current value (keys are hidden)")
    p.add_argument("names", nargs="*", help="only these variables (default: all of the chosen scope)")
    p.add_argument("--scope", choices=["user", "system", "internal", "dev", "all"], default="user")
    p.add_argument("--ko", action="store_true", help="Korean text")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_env)

    p = sub.add_parser("complete", help="completion candidates for the words typed so far (used by the shell scripts)")
    p.add_argument("words", nargs="*")
    p.set_defaults(func=cmd_complete)

    p = sub.add_parser("completion", help="print the shell completion script")
    p.add_argument("shell", choices=["bash", "powershell"])
    p.set_defaults(func=cmd_completion)


# ---------- run ----------

def values_of(cmd: schema.Command, a: argparse.Namespace) -> dict:
    from lawlean.cli.main import expand_files
    v = {o.name: getattr(a, o.name) for o in cmd.options if hasattr(a, o.name)}
    for o in cmd.options:
        if o.accepts_file and o.name in v:
            v[o.name] = expand_files(v[o.name])
    return v


NOT_FROM_FILE = ("yes", "job")      # the confirmation and where a command runs always come from the command line or the terminal
META = ("params_file", "print_params", "print_run_id", "host", "allow_commit_mismatch")       # about how the command runs, no parameters of it


def load_params_file(cmd: schema.Command, path: str) -> dict:
    """The options of a --params-file: a JSON object keyed by option name (the keys of a daemon job's params). An unknown key,
    or a value of the wrong type, is an error that names the key."""
    from lawlean.cli.main import expand_files
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as e:
        raise executor.StageError(f"--params-file {path}: {e.strerror or e}") from None
    except ValueError as e:
        raise executor.StageError(f"--params-file {path} is not JSON: {e}") from None
    if not isinstance(doc, dict):
        raise executor.StageError(f"--params-file {path}: the file must hold a JSON object keyed by option name")
    known = {o.name: o for o in cmd.options if o.name not in META}
    out: dict = {}
    for key, value in doc.items():
        if key in NOT_FROM_FILE and any(x.name == key for x in cmd.options):
            raise executor.StageError(f"--params-file {path}: {key!r} cannot come from a params file; pass --{key} on the command line")
        o = known.get(key)
        if o is None:
            raise executor.StageError(f"--params-file {path}: unknown key {key!r} for {cmd.id} "
                                      f"(options: {', '.join(sorted(known))})")
        items = value if isinstance(value, list) else [value]
        if o.multiple != isinstance(value, list) and not (o.multiple and value is None):
            raise executor.StageError(f"--params-file {path}: {key!r} must be {'a list' if o.multiple else 'a single value'}")
        for item in items:
            ok = (isinstance(item, bool) if o.type == "boolean" else
                  isinstance(item, int) and not isinstance(item, bool) if o.type == "integer" else
                  isinstance(item, (int, float)) and not isinstance(item, bool) if o.type == "number" else
                  isinstance(item, str))
            if not ok:
                raise executor.StageError(f"--params-file {path}: {key!r} must be of type {o.type}")
        if o.choices and any(i not in o.choices for i in items):
            raise executor.StageError(f"--params-file {path}: {key!r} must be one of {', '.join(map(str, o.choices))}")
        out[key] = expand_files(value) if o.accepts_file and isinstance(value, list) else value
    return out


def open_terminal():
    """The terminal to ask on when standard input is not one (a command inside ``$(...)``): CON on Windows, /dev/tty elsewhere.
    None when there is no terminal."""
    if sys.stdin is not None and sys.stdin.isatty():
        return sys.stdin
    try:
        return open("CON" if sys.platform == "win32" else "/dev/tty", encoding="utf-8", errors="replace")
    except OSError:
        return None


def confirm_model(stage_id: str) -> bool:
    """Ask before a model stage runs. The question goes to standard error, so a captured standard output stays the run id.
    Without a terminal this is an error that says how to run unattended."""
    tty = open_terminal()
    if tty is None:
        raise executor.StageError(f"{stage_id} calls a model and can cost money, and there is no terminal to ask on; "
                                  "add --yes for unattended runs")
    print(f"{stage_id} calls a model and can cost money. Continue? [y/N] ", end="", file=sys.stderr, flush=True)
    try:
        answer = tty.readline().strip().lower()
    finally:
        if tty is not sys.stdin:
            tty.close()
    return answer in ("y", "yes")


def effective_values(cmd: schema.Command, a: argparse.Namespace) -> dict:
    """The command-line values over the file's: a flag given wins, a switch that is false is left out."""
    v = values_of(cmd, a)
    given = {k: val for k, val in v.items() if k not in META and val is not None and val is not False and val != []}
    if v.get("params_file"):
        given = {**load_params_file(cmd, v["params_file"]), **given}
    return {o.name: given[o.name] for o in cmd.options if o.name in given}


def schema_host(v: dict) -> str | None:
    """The host a stage or tool command goes to: --host, or with --job the LAWLEAN_HOST default. A command that only runs here
    is never sent away by the environment variable alone."""
    if v.get("host"):
        return hostcmd.host_of(SimpleNamespace(host=v["host"]))
    return hostcmd.host_of(SimpleNamespace(host=None)) if v.get("job") else None


def run_on_host(cfg, a, cmd: schema.Command, v: dict) -> int:
    """``--host``: with --job the job goes to the daemon of the host; otherwise the command runs there and its output streams back."""
    from lawlean.cli import main as cli
    h = schema_host(v)
    if v.get("job"):
        ns = stage_namespace(cmd, v)
        ns.host, ns.allow_commit_mismatch = h, bool(v.get("allow_commit_mismatch"))
        return cli.cmd_jobs_submit(cfg, ns)
    if getattr(a, "params_file", None):
        raise executor.StageError("--params-file is read on this computer; with --host and no --job, give the options as flags "
                                  "(or add --job, which sends the effective options)")
    skip = {"--host", "--allow-commit-mismatch"}
    argv, raw, i = [], list(getattr(a, "raw_argv", [])), 0
    while i < len(raw):
        if raw[i] == "--host":
            i += 2
            continue
        if raw[i].startswith("--host=") or raw[i] in skip:
            i += 1
            continue
        argv.append(raw[i])
        i += 1
    if v.get("yes") and "--yes" not in argv:
        argv.append("--yes")                    # the question was answered here, on this terminal
    h_obj = hosts.get(cfg.workspace, h)
    return remote.inline(h_obj, argv)


def run_command(cfg, a) -> int:
    from lawlean.cli import main as cli
    cmd: schema.Command = a.schema_command
    v = values_of(cmd, a)
    eff = effective_values(cmd, a)
    if v.get("print_params"):
        print(json.dumps({k: x for k, x in eff.items() if k not in NOT_FROM_FILE}, ensure_ascii=False, indent=1))
        return 0
    missing = [(o.name if o.positional else o.flags[0]) for o in cmd.options if o.required and o.name not in eff]
    if missing:
        raise executor.StageError(f"{cmd.id}: missing required option(s): {', '.join(missing)} "
                                  "(give them as flags or in --params-file)")
    v = {**{k: val for k, val in v.items() if k in META}, **eff}
    if cmd.kind in ("stage", "tool") and not v.get("job") and not v.get("yes") and stages.get(cmd.target).resource_class == "llm":
        v["yes"] = confirm_model(stages.get(cmd.target).id)
    if cmd.kind in ("stage", "tool") and schema_host(v):
        return run_on_host(cfg, a, cmd, v)
    if v.get("print_run_id"):
        if cmd.kind == "native" or v.get("job"):
            raise executor.StageError("--print-run-id prints the run of a command that runs here: not for a pipeline, not with --job")
        import contextlib
        with contextlib.redirect_stdout(sys.stderr):        # whatever prints in this process goes to standard error
            code, run_id = run_stage(cfg, cmd, v)
        if code == 0 and run_id:
            print(run_id)
        return code
    if cmd.kind == "native":
        from lawlean.cli import pipeline
        return pipeline.run(cfg, cmd, v, quiet=getattr(a, "quiet", False))
    ns = stage_namespace(cmd, v)
    if v.get("job"):
        return cli.cmd_jobs_submit(cfg, ns)
    return cli.cmd_run(cfg, ns)


def stage_namespace(cmd: schema.Command, v: dict) -> argparse.Namespace:
    stage = stages.get(cmd.target)
    params = {k: val for k, val in v.items() if k in stage.params}
    sets = [f"{k}={val if isinstance(val, str) else json.dumps(val)}" for k, val in params.items()]
    return argparse.Namespace(stage=stage.id, set=sets, input_run=v.get("input_run", []), preset=v.get("preset"),
                              law=[] if "law" in stage.params else v.get("law", []), article=v.get("article", []),
                              base_run=v.get("base_run"), yes=bool(v.get("yes")), quiet=False, split_laws=False, priority=0)


def run_stage(cfg, cmd: schema.Command, v: dict) -> tuple[int, str | None]:
    """Run a stage or tool command here (as `cmd_run`); -> (exit code, the new run id)."""
    ns = stage_namespace(cmd, v)
    stage = stages.get(ns.stage)
    params = presets.load(cfg, ns.preset, stage.id) if ns.preset else {}
    from lawlean.cli.main import expand_files, parse_sets
    params.update(parse_sets(stage, ns.set))
    run = executor.execute(cfg, stage.id, params, ns.input_run, expand_files(ns.law), confirm_llm=ns.yes,
                           echo=lambda line: print(line, end="", file=sys.stderr), articles=expand_files(ns.article),
                           base_run=ns.base_run)
    if run.status != "succeeded":
        print(f"{run.status}: {run.m.get('error', {}).get('message', '')} (see {run.dir / 'logs'})", file=sys.stderr)
        return 1, run.id
    from lawlean.cli.main import adoption_line
    line = adoption_line(run)
    if line:
        print(line, file=sys.stderr)
    return 0, run.id


def job_bodies(cfg, cmd: schema.Command, v: dict) -> list[dict]:
    """Daemon job requests for a stage or tool command from typed option values (the TUI and the GUI use this)."""
    from lawlean.cli.main import job_requests
    stage = stages.get(cmd.target)
    params = {k: val for k, val in v.items() if k in stage.params}
    return job_requests(cfg, stage.id, params, v.get("input_run", []), [] if "law" in stage.params else v.get("law", []),
                        v.get("article", []), v.get("base_run"), v.get("preset"), 0, False, bool(v.get("yes")))


# ---------- schema, choices, inventory ----------

def cmd_schema(cfg, a) -> int:
    if a.json:
        print(json.dumps(schema.document(), ensure_ascii=False, indent=1, sort_keys=True))
        return 0
    if a.group and a.name:
        c = schema.find(a.group, a.name)
        print(f"{c.id}  [{c.kind}]  {c.summary}\n")
        for o in c.options:
            how = o.provider or "free text"
            print(f"  {' '.join(o.flags) if not o.positional else o.name:<28} {o.type:<8} {how:<18} {o.help}")
        return 0
    rows = [(c.id, c.kind, c.summary) for c in schema.commands() if not a.group or c.group == a.group]
    w = max(len(r[0]) for r in rows)
    for r in rows:
        print(f"{r[0]:<{w}}  {r[1]:<6}  {r[2]}")
    return 0


def resolve_choices(cfg, group: str, command: str, option: str, overrides: dict | None = None) -> dict:
    c = schema.find(group, command)
    o = c.option(option)
    if o.provider == "enum":
        items = [providers.item(x) for x in o.choices or []]
    elif o.provider:
        items = providers.choices(cfg, o.provider, **{**o.provider_args, **(overrides or {})})
    else:
        items = []
    return {"option": o.name, "provider": o.provider, "free_text": o.free_text, "free_text_kind": o.free_text_kind,
            "where": o.provider_where, "items": items}


def cmd_choices(cfg, a) -> int:
    try:
        over = dict(x.split("=", 1) for x in a.arg)
        if hostcmd.host_of(a):
            res = hostcmd.cmd_choices_remote(cfg, a, over)
            res.pop("total", None)
        else:
            res = resolve_choices(cfg, a.group, a.name, a.option, over)
    except (KeyError, ValueError) as e:
        print(f"error: {e.args[0] if isinstance(e, KeyError) else e}", file=sys.stderr)
        return 1
    items = res["items"]
    if a.filter:
        f = a.filter.lower()
        items = [i for i in items if f in i["value"].lower() or f in i["label"].lower()]
    if a.limit:
        items = items[:a.limit]
    if a.json:
        print(json.dumps({**res, "items": items}, ensure_ascii=False, indent=1))
        return 0
    for i in items:
        print(i["value"] + (f"\t{i['label']}" if i["label"] != i["value"] else ""))
    if res["free_text"]:
        print(f"(free text: {res['free_text_kind']}; {res['where']})", file=sys.stderr)
    elif not items:
        print("(no values found)", file=sys.stderr)
    return 0


def cmd_inventory(cfg, a) -> int:
    from lawlean.cli import inventory
    rows = inventory.rows()
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return 0
    for r in rows:
        print(f"{r['source']:<42} {r['behaviour'][:60]:<60} {r['command'] or '-':<28} {r['status']}")
    t = inventory.totals()
    print(f"\n{t['sources']} sources, {t['behaviours']} behaviours, covered {t['covered_before']} before, "
          f"{t['covered']} now, missing {t['missing']}", file=sys.stderr)
    return 0


def cmd_env(cfg, a) -> int:
    from lawlean.cli import envvars
    rows = [e for e in envvars.ENV if (a.scope == "all" or e.scope == a.scope) and (not a.names or e.name in a.names)]
    unknown = [n for n in a.names if n not in envvars.BY_NAME]
    if unknown:
        print("unknown variable: " + ", ".join(unknown), file=sys.stderr)
        return 2
    cmds = schema.commands()
    if a.json:
        print(json.dumps([{**e.doc(envvars.readers(e, cmds)), "current": envvars.masked(e)} for e in rows],
                         ensure_ascii=False, indent=1))
        return 0
    for e in rows:
        shown = "(secret)" if e.secret else (e.default or "-")
        used = len(envvars.readers(e, cmds))
        print(f"{e.name:<28} {e.type:<8} default {shown:<22} now {envvars.masked(e):<14} {used:>3} commands")
        print(f"    {e.summary_ko if a.ko else e.summary}")
        print(f"    {'미설정 시' if a.ko else 'unset'}: {e.when_unset_ko if a.ko else e.when_unset}")
    return 0


# ---------- completion ----------

def complete(cfg, words: list[str]) -> list[str]:
    """Candidates for the last word given the words before it."""
    cur = words[-1] if words else ""
    before = words[:-1]
    groups = list(schema.GROUPS)
    if not before:
        return [g for g in groups + ["schema", "choices", "inventory", "env", "run", "stages", "runs", "jobs", "daemon", "flow"] if g.startswith(cur)]
    if before[0] == "flow":
        if len(before) == 1:
            return [x for x in ("plan", "script", "show") if x.startswith(cur)]
        if len(before) == 2 and not cur.startswith("-"):
            from lawlean.cli import flow as cflow
            from lawlean.cli import flowplan
            found = [flowplan.goal_text(g) for g in cflow.goals(cflow.build_flow())]
            return [g for g in found if g.startswith(cur) and (before[1] in ("plan", "script") or not g.startswith("artifact:"))]
        return [f for f in ("--choose", "--set", "--reuse-runs", "--json", "--plain", "--submit", "--yes", "--shell", "--settings")
                    if f.startswith(cur)]
    if before[0] in ("run", "stages") and len(before) == 1:
        return [s.id for s in stages.STAGES if s.id.startswith(cur)]
    if before[0] == "choices":
        before = before[1:]
        if len(before) == 0:
            return [g for g in groups if g.startswith(cur)]
    if before[0] in groups:
        if len(before) == 1:
            return [c.name for c in schema.commands() if c.group == before[0] and c.name.startswith(cur)]
        try:
            c = schema.find(before[0], before[1])
        except KeyError:
            return []
        if len(before) >= 3 or (words and words[0] == "choices" and len(before) == 2):
            prev = before[-1]
            try:
                o = next(o for o in c.options if prev in o.flags or prev == o.name)
            except StopIteration:
                o = None
            if o and o.type != "boolean" and (len(before) >= 3 or words[0] != "choices"):
                return [i["value"] for i in resolve_choices(cfg, c.group, c.name, o.name)["items"] if i["value"].startswith(cur)][:200]
        if words[0] == "choices":
            return [o.name for o in c.options if o.name.startswith(cur)]
        return [f for o in c.options for f in o.flags[:1] if f.startswith(cur)]
    return []


def cmd_complete(cfg, a) -> int:
    for w in complete(cfg, a.words):
        print(w)
    return 0


BASH = '''_lawlean_cli() {
  local IFS=$'\\n'
  COMPREPLY=($(lawlean-cli complete -- "${COMP_WORDS[@]:1:$COMP_CWORD}" 2>/dev/null))
}
complete -F _lawlean_cli lawlean-cli
'''
POWERSHELL = '''Register-ArgumentCompleter -Native -CommandName lawlean-cli -ScriptBlock {
  param($wordToComplete, $commandAst, $cursorPosition)
  $words = @($commandAst.CommandElements | Select-Object -Skip 1 | ForEach-Object { $_.ToString() })
  if ($wordToComplete -eq '') { $words += '' }
  lawlean-cli complete -- @words 2>$null | ForEach-Object {
    [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
  }
}
'''


def cmd_completion(cfg, a) -> int:
    print(BASH if a.shell == "bash" else POWERSHELL, end="")
    return 0
