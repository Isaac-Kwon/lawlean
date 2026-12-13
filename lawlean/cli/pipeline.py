# SPDX-License-Identifier: Apache-2.0
"""``lawlean-cli pipeline rules|llm``: the stage sequences that scripts/run_rules.sh and run_llm_all.sh ran.

Each step is an ordinary stage run (with a manifest); its inputs are the current runs of the stages before it.
A failed step stops the sequence. ``--from-stage`` resumes a sequence at a step.

``official`` (assumed meaning, see schema.official_steps): the steps are the law.go.kr network, its reconcile and every
registry stage named ``official_*``. A step whose input data is missing (a ``missing_input`` error or no collected
data) is skipped with a plain message and the rest still run; any other failure stops the sequence.
"""
from __future__ import annotations

import sys
from pathlib import Path

from lawlean.cli import schema
from lawlean.platform import executor

ARG = {"01b_enumerate_ext": "corpus", "02b_ext_graph": "corpus", "04_llm_batch": "task"}


def steps_of(name: str) -> list[tuple[str, dict]]:
    out = []
    for step in schema.PIPELINES[name][1]:
        sid, _, arg = step.partition(":")
        out.append((sid, {ARG[sid]: arg} if arg else {}))
    return out


def skip_reason(cfg, sid: str) -> str | None:
    """Why a step of a skipping pipeline cannot run now, from the data that is already known to be missing."""
    if sid == "lawgo_build" and not any(Path(cfg.data, "collection", "lawgo-api").glob("*")):
        return "no collected law.go.kr answers under data/collection/lawgo-api (run `collection lawgo-collect-all`)"
    return None


def run(cfg, cmd: schema.Command, v: dict, quiet: bool = False) -> int:
    steps = steps_of(cmd.name)
    start = v.get("from_stage")
    if start:
        names = schema.PIPELINES[cmd.name][1]
        steps = steps[names.index(start):]
    if cmd.name == "llm" and not v.get("yes"):
        raise executor.StageError("the llm pipeline calls a model and can cost money; pass --yes")
    echo = None if quiet else lambda line: print(line, end="", file=sys.stderr)
    skipping = cmd.name in schema.SKIP_MISSING
    for sid, params in steps:
        print(f"== {sid} {params or ''}".rstrip(), file=sys.stderr)
        why = skip_reason(cfg, sid) if skipping else None
        if why:
            print(f"{sid} skipped: {why}", file=sys.stderr)
            continue
        try:
            run_ = executor.execute(cfg, sid, params, None, [], confirm_llm=bool(v.get("yes")), echo=echo)
        except executor.StageError as e:
            if skipping and str(e).startswith("missing_input"):
                print(f"{sid} skipped: {str(e).partition(': ')[2] or e}", file=sys.stderr)
                continue
            raise
        print(run_.id)
        if run_.status != "succeeded":
            print(f"{sid} {run_.status}: stopping", file=sys.stderr)
            return 1
    return 0
