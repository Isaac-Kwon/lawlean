# SPDX-License-Identifier: Apache-2.0
"""``lawlean-cli pipeline rules|llm``: the stage sequences that scripts/run_rules.sh and run_llm_all.sh ran.

Each step is an ordinary stage run (with a manifest). Its inputs are the runs made earlier by the same invocation
(per corpus where a stage runs once per corpus), else the current runs. Each step that succeeds becomes current at
once, replacing the previous current run, so a resumed sequence reads what was just made; a failed run is never
adopted. A failed step stops the sequence. ``--from-stage`` resumes a sequence at a step.
The precedent step is skipped with a plain message when the precedent corpus is not pinned or not present.

``official`` (assumed meaning, see schema.official_steps): the steps are the law.go.kr network, its reconcile and every
registry stage named ``official_*``. A step whose input data is missing (a ``missing_input`` error or no collected
data) is skipped with a plain message and the rest still run; any other failure stops the sequence.
"""
from __future__ import annotations

import sys
from pathlib import Path

from lawlean.cli import schema
from lawlean.annex import registry as _annex
from lawlean.interp import registry as _interp
from lawlean.signals import registry as _signals
from lawlean.officialcheck import registry as officialcheck
from lawlean.official_net import registry as _official_net
from lawlean.official_hist import registry as _official_hist
from lawlean.official_local import registry as _official_local
from lawlean.official_terms import registry as _official_terms
from lawlean.official_parse import registry as _official_parse
from lawlean.platform import executor, pins, runs


def steps_of(name: str) -> list[tuple[str, dict]]:
    out = []
    for step in schema.PIPELINES[name][1]:
        sid, _, arg = step.partition(":")
        out.append((sid, {runs.VARIANT_PARAM[sid]: arg} if arg else {}))
    return out


# stages that do nothing without a query: step id -> the parameters of which one must be given
NEEDS_QUERY = {"tool_analysis_reader_similar": ("article", "text", "queries")}


def skip_reason(cfg, sid: str, params: dict) -> str | None:
    """Why a step cannot run now, from the data that is already known to be missing."""
    if sid in NEEDS_QUERY and not any(params.get(k) for k in NEEDS_QUERY[sid]):
        return "no query given (a pipeline has none): give --article, --text or --queries to run it by itself"
    if sid == "01b_enumerate_ext" and params.get("corpus") == "precedent":
        if "precedent-kr" not in pins.pinned():
            return "the precedent corpus precedent-kr is not pinned in corpus.lock.json"
        try:
            cfg.corpus("precedent-kr")
        except FileNotFoundError:
            return "no precedent corpus under data/precedent-kr"
    if sid == "lawgo_build" and not any(Path(cfg.data, "collection", "lawgo-api").glob("*")):
        return "no collected law.go.kr answers under data/collection/lawgo-api (run `collection lawgo-collect-all`)"
    return (officialcheck.skip_reason(cfg.data, sid, params)
            or _official_net.skip_reason(cfg, sid, params)
            or _official_hist.skip_reason(cfg, sid, params)
            or _official_local.skip_reason(cfg, sid, params)
            or _annex.skip_reason(cfg, sid, params)
            or _official_terms.skip_reason(cfg, sid, params)
            or _official_parse.skip_reason(cfg.data, sid, params)
            or _interp.skip_reason(cfg.data, sid, params)
            or _signals.skip_reason(cfg.data, sid, params))


def run(cfg, cmd: schema.Command, v: dict, quiet: bool = False) -> int:
    steps = steps_of(cmd.name)
    # decided over the whole sequence: a resumed run must not read old runs of a corpus that cannot be read now
    skipped = frozenset((sid, p["corpus"]) for sid, p in steps if "corpus" in p and skip_reason(cfg, sid, p))
    made: list[runs.Run] = []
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
        why = skip_reason(cfg, sid, params)
        if why:
            print(f"{sid} skipped: {why}", file=sys.stderr)
            continue
        try:
            run_ = executor.execute(cfg, sid, params, None, [], confirm_llm=bool(v.get("yes")), echo=echo,
                                    made=made, skipped=skipped)
        except executor.StageError as e:
            if skipping and str(e).startswith("missing_input"):
                print(f"{sid} skipped: {str(e).partition(': ')[2] or e}", file=sys.stderr)
                continue
            raise
        print(run_.id)
        if run_.status != "succeeded":
            print(f"{sid} {run_.status}: stopping", file=sys.stderr)
            return 1
        adopt(cfg, run_)
        made.append(run_)
    return 0


def adopt(cfg, run_: runs.Run) -> None:
    """A successful pipeline step becomes current, also over an older current run."""
    store = runs.Store(cfg.out, cfg.workspace)
    pinned = pins.pinned()
    why = store.adoption_problem(run_, pinned) or store.variant_reason(run_)
    if why:
        print(f"{run_.id} was not made current: {why}", file=sys.stderr)
        return
    store.adopt(run_, pinned)
    run_.m["adoption"] = {"current": True}
    run_.save()
