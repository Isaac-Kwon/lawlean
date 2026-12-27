# SPDX-License-Identifier: Apache-2.0
"""Inventory of every script and entry point, its behaviours, and the command that covers each (P5.1).

``rows()`` builds the table from the stage registry, the tool list and the declarations below, so it cannot fall
behind the code; ``tests/cli/test_inventory.py`` also compares the sources listed here with the files in the
checkout. Status values:

    covered      a ``lawlean-cli <group> <command>`` runs this behaviour
    library      imported by other code; no behaviour of its own
    entry-point  a console script of the package itself (lawlean, lawleand, lawlean-cli, lawlean-gui)
    dev-only     repository maintenance (tests, formatting); not a product behaviour
    retired      loose tool under out/ that a command replaced or that was a one-off; kept for the record
"""
from __future__ import annotations

from lawlean.cli import schema
from lawlean.platform import stages, tools

# behaviours covered before this work: `lawlean-cli run <stage>` and the `export` hook
BEFORE_TOOLS = {"export.data"}
MODE_PARAMS = ("cmd", "task", "mode", "command")

LIBRARY = {
    "lawlean/cli/flowplan.py": "goal plans for `lawlean-cli flow plan|show`, the TUI plan view and the daemon's /v1/cli/plan; built on cli/flow.py",
    "scripts/lawgo_catalog.py": "target catalogue of the law.go.kr collector; read by collection.lawgo-collect-all (choice provider lawgo_targets)",
    "scripts/lawgo_dashboard.py": "dashboard of collect_lawgo_all.py, drawn with platform/dashkit; no command line",
}
ENTRY_POINTS = {
    "lawlean/llmops/irsend.py": "python -m lawlean.llmops.irsend: sends the frozen request bodies of one check run, one arm at a time, from the pinned worktree; needs the owner's approval",
    "lawlean/tui/app.py": "lawlean (the TUI)",
    "lawlean/daemon/main.py": "lawleand (the daemon)",
    "lawlean/daemon/worker.py": "daemon worker process, started by lawleand for each job",
    "lawlean/daemon/stub.py": "stand-in daemon for tests",
    "lawlean/cli/main.py": "lawlean-cli itself",
    "lawlean/gui/launcher.py": "lawlean-gui (starts the daemon and opens the desktop shell)",
    "lawlean/cli/introspect.py": "reads a script's argparse definition to make cli/tool_specs.json",
    "lawlean/platform/parity.py": "prints the parameter parity table: every script option, exposed or managed (P5.13)",
    "lawlean/platform/tools.py": "regenerates cli/tool_specs.json (--regen)",
    "lawlean/platform/argvrun.py": "starts a script with arguments read from a file (long lists)",
}
DEV = {
    "scripts/dev/check.ps1": "runs the whole test and build suite for the repository",
    "scripts/dev/check.sh": "same, for POSIX shells",
    "scripts/dev/cli_docs.py": "regenerates and checks the CLI reference pages of the docs site from the command schema",
    "scripts/dev/cli_flow.py": "prints the command-flow data (what each command reads and writes) for the command-flow docs page; used by cli_docs.py",
}
RETIRED = {
    "out/lawgo_fetch_all.py": ("collection.lawgo-collect-all", "first version of scripts/collect_lawgo_all.py; replaced by it"),
    "out/v11-align-20261213/show.py": ("", "one-off inspection of a single analysis; not reproducible, not kept as a command"),
    "out/v11-align-20261213/sizes.py": ("", "one-off size listing of a single analysis"),
}
SHELL = {
    "scripts/run_rules.sh": ("pipeline.rules", "every rule-based stage in order"),
    "scripts/run_llm_all.sh": ("pipeline.llm", "the per-article model stages in order, then the conflict review"),
    "scripts/run_all.sh": ("pipeline.rules", "clone, rule stages, dashboards, model stages (rules part; the model part is pipeline.llm)"),
}


def source_of(stage: stages.Stage) -> str:
    if stage.module == "lawlean_ml":
        return "ml/lawlean_ml/__main__.py"
    if stage.module:
        path = stage.module.replace(".", "/")
        return path + "/__main__.py" if stage.module == "lawlean.export" else path + ".py"
    return f"scripts/{stage.script}"


def _row(source: str, behaviour: str, command: str, status: str, before: bool = False, note: str = "") -> dict:
    return {"source": source, "behaviour": behaviour, "command": command, "status": status, "before": before, "note": note}


def rows() -> list[dict]:
    out: list[dict] = []
    for c in schema.commands():
        if c.kind == "native":
            continue
        st = stages.get(c.target)
        src = source_of(st)
        before = c.kind == "stage" or c.id in BEFORE_TOOLS
        modes = [o for o in c.options if o.name in MODE_PARAMS and o.choices]
        if modes:
            for v in modes[0].choices:
                out.append(_row(src, f"{c.summary}: {modes[0].name} {v}", f"{c.id} --{modes[0].name.replace('_', '-')} {v}"
                                if not modes[0].positional else f"{c.id} {v}", "covered", before))
        else:
            out.append(_row(src, c.summary, c.id, "covered", before))
    for n, (cmd, what) in SHELL.items():
        out.append(_row(n, what, cmd, "covered"))
    for n, why in LIBRARY.items():
        out.append(_row(n, why, "", "library"))
    for n, why in ENTRY_POINTS.items():
        out.append(_row(n, why, "", "entry-point"))
    for n, why in DEV.items():
        out.append(_row(n, why, "", "dev-only"))
    for n, (cmd, why) in RETIRED.items():
        out.append(_row(n, why, cmd, "retired"))
    return sorted(out, key=lambda r: (r["source"], r["behaviour"]))


def totals() -> dict:
    rs = rows()
    beh = [r for r in rs if r["status"] in ("covered", "missing")]
    return {"sources": len({r["source"] for r in rs}), "behaviours": len(beh),
            "covered": sum(r["status"] == "covered" for r in beh), "covered_before": sum(r["before"] for r in beh),
            "missing": sum(r["status"] == "missing" for r in beh)}
