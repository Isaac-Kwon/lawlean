# SPDX-License-Identifier: Apache-2.0
"""Read the argparse definition of a script or module without running it.

``python -m lawlean.cli.introspect <script.py|module:name> ...`` prints one JSON document with the parser of each
target. The target is run as ``__main__`` with ``argparse`` patched so that the first ``parse_args`` call stops
the program and hands over the finished parser (sub-commands included). Nothing else of the script runs.
The result feeds ``lawlean/cli/tool_specs.json`` (see ``lawlean.cli.schema``); a test regenerates it.

The result must not depend on the machine: many scripts default ``--jobs`` or ``--workers`` to a value derived from the
CPU count, so the target runs with a fixed CPU count (``FIXED_CPUS``) and the recorded defaults are those of such a machine.
"""
from __future__ import annotations

import argparse
import json
import os
import runpy
import sys
from pathlib import Path


FIXED_CPUS = 8


def fix_cpu_count() -> None:
    """Report FIXED_CPUS everywhere a script may ask, so that CPU-derived defaults are the same on every machine."""
    import multiprocessing
    os.cpu_count = lambda: FIXED_CPUS
    multiprocessing.cpu_count = lambda: FIXED_CPUS
    if hasattr(os, "sched_getaffinity"):
        os.sched_getaffinity = lambda pid: set(range(FIXED_CPUS))
    if hasattr(os, "process_cpu_count"):
        os.process_cpu_count = lambda: FIXED_CPUS


class _Captured(Exception):
    def __init__(self, parser):
        self.parser = parser


def _type_name(a: argparse.Action) -> str:
    if isinstance(a, (argparse._StoreTrueAction, argparse._StoreFalseAction)):
        return "bool"
    if isinstance(a, argparse._CountAction):
        return "int"
    t = getattr(a.type, "__name__", None)
    return {"int": "int", "float": "float", "Path": "path", None: "str"}.get(t, "str")


def _default(v):
    return v if isinstance(v, (str, int, float, bool)) or v is None else None


def parser_spec(p: argparse.ArgumentParser) -> dict:
    opts, subs = [], {}
    for a in p._actions:
        if isinstance(a, (argparse._HelpAction, argparse._VersionAction)):
            continue
        if isinstance(a, argparse._SubParsersAction):
            helps = {c.dest: c.help for c in a._choices_actions}
            for name, sp in a.choices.items():
                subs[name] = {**parser_spec(sp), "help": helps.get(name) or sp.description or ""}
            continue
        flags = list(a.option_strings)
        opts.append({
            "name": (max(flags, key=len).lstrip("-") if flags else a.dest).replace("-", "_") if flags else a.dest,
            "flags": flags, "dest": a.dest, "type": _type_name(a),
            "count": isinstance(a, argparse._CountAction),
            "many": bool(flags) and (a.nargs in ("+", "*") or isinstance(a.nargs, int) and a.nargs > 1),   # one flag, several values
            "multiple": isinstance(a, argparse._AppendAction) or a.nargs in ("+", "*") or isinstance(a.nargs, int) and a.nargs > 1,
            "positional": not flags,
            "required": bool(a.required) if flags else a.nargs not in ("?", "*"),
            "default": _default(a.default) if a.default is not argparse.SUPPRESS else None,
            "choices": [c for c in a.choices] if a.choices and all(isinstance(c, (str, int)) for c in a.choices) else None,
            "help": (a.help or "") if a.help is not argparse.SUPPRESS else "",
            "metavar": a.metavar if isinstance(a.metavar, str) else None,
        })
    return {"options": opts, "subcommands": subs, "description": (p.description or "").strip().split("\n")[0]}


def capture(target: str) -> dict:
    orig = (argparse.ArgumentParser.parse_args, argparse.ArgumentParser.parse_known_args)

    def stop(self, *a, **k):
        raise _Captured(self)

    argparse.ArgumentParser.parse_args = stop
    argparse.ArgumentParser.parse_known_args = stop
    saved = (sys.argv[:], sys.path[:])
    try:
        sys.argv = [target]
        if target.startswith("call:"):                      # call:<module>:<function> returns the parser
            import importlib
            mod, _, fn = target[5:].partition(":")
            raise _Captured(getattr(importlib.import_module(mod), fn)())
        if target.startswith("module:"):
            runpy.run_module(target[7:], run_name="__main__", alter_sys=False)
        else:
            sys.path.insert(0, str(Path(target).parent))
            runpy.run_path(target, run_name="__main__")
        return {"error": "no parser was built"}
    except _Captured as c:
        return parser_spec(c.parser)
    except SystemExit:
        return {"error": "exit before parsing"}
    finally:
        argparse.ArgumentParser.parse_args, argparse.ArgumentParser.parse_known_args = orig
        sys.argv, sys.path[:] = saved


def main(argv: list[str]) -> int:
    fix_cpu_count()
    out = {}
    devnull = open(os.devnull, "w", encoding="utf-8")
    real = sys.stdout
    for t in argv:
        sys.stdout = devnull
        try:
            out[t] = capture(t)
        except Exception as e:      # noqa: BLE001 - report which target failed
            out[t] = {"error": f"{type(e).__name__}: {e}"}
        finally:
            sys.stdout = real
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
