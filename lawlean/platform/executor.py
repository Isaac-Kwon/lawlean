# SPDX-License-Identifier: Apache-2.0
"""Prepare and execute one stage run and write its manifest (docs/contracts/run.md)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

from . import argvrun, parity, partial, pins, progress, runfiles, runs, stages
from .config import Config, get_secret, repo_root, secret_env

SCOPE_STAGES = ("01_enumerate",)


class StageError(Exception):
    pass


# ---------- laws and params ----------

def law_dirs(repo: Path, laws: list[str]) -> list[str]:
    """legalize-kr ``kr/`` directory names for law uids (L011357), 법령ID or titles."""
    wanted_id = {x[1:] for x in laws if re.fullmatch(r"L\d+", x)}
    names = {re.sub(r"\s", "", x) for x in laws if not re.fullmatch(r"L\d+", x)}
    found, hit_ids, hit_names = [], set(), set()
    for d in sorted(p for p in (repo / "kr").iterdir() if p.is_dir()):
        match = d.name in names
        if match:
            hit_names.add(d.name)
        if wanted_id - hit_ids:
            for f in sorted(d.glob("*.md")):
                with f.open(encoding="utf-8") as fh:
                    head = fh.read(600)
                m = re.search(r"^법령ID:\s*'?(\d+)'?\s*$", head, re.M)
                if m and m.group(1) in wanted_id:
                    hit_ids.add(m.group(1))
                    match = True
        if match:
            found.append(d.name)
    missing = [f"L{i}" for i in sorted(wanted_id - hit_ids)] + sorted(names - hit_names)
    if missing:
        raise StageError(f"law not found in the corpus: {', '.join(missing)}")
    return found


def effective_params(cfg: Config, stage: stages.Stage, params: dict, laws: list[str]) -> dict:
    out = dict(params)
    if laws:
        if not stage.law_param:
            raise StageError(f"{stage.id} cannot be restricted by --law; restrict its input runs instead")
        out[stage.law_param] = law_dirs(cfg.corpus("legalize-kr"), laws) if stage.id == "01_enumerate" else list(laws)
    for name, schema in stage.params.items():
        if name not in out and "default" in schema:
            out[name] = schema["default"]
    if stage.id == "03_analyses":
        out.setdefault("today", pins.pinned_at())      # reproducible: not the day of the run
    errs = list(Draft202012Validator(stage.schema()).iter_errors(out))
    if errs:
        raise StageError(f"bad params for {stage.id}: " + "; ".join(e.message for e in errs))
    return out


# ---------- overlay ----------

def overlay_source(cfg: Config, ref: str) -> tuple[Path, runs.Run | None]:
    """The `overlay` parameter of 02_build_graph -> (overlay directory, the inforce_convert run naming it or None).
    ``ref``: a directory laid out like the pinned corpus (kr/<dir>/<kind>.md), or an inforce_convert run (id or
    directory): its directory is the ``--overlay`` the run's command wrote to."""
    store = runs.Store(cfg.out, cfg.workspace)
    path = Path(ref)
    if path.is_dir() and not (path / "inforce_convert.json").is_file():
        return path.resolve(), None
    try:
        run = runs.read(path / "manifest.json", cfg.workspace) if path.is_dir() else store.get(ref)
    except runs.RunError as e:
        raise StageError(f"bad params for 02_build_graph: overlay is neither a directory nor a run: {e}") from None
    if run is None or run.stage != "inforce_convert":
        raise StageError(f"bad params for 02_build_graph: overlay run {ref} is not an inforce_convert run")
    if run.status != "succeeded":
        raise StageError(f"input run {run.id} is not usable: status is {run.status}")
    command = run.m.get("command") or []
    if "--overlay" not in command[:-1]:
        raise StageError(f"input run {run.id} is not usable: its command names no overlay directory")
    named = command[command.index("--overlay") + 1]           # recorded without the checkout or workspace prefix
    d = (repo_root() / named[len("lawlean/"):]) if named.startswith("lawlean/") else (cfg.workspace / named)
    if not d.is_dir():
        raise StageError(f"missing_input: the overlay directory of {run.id} is not here: {named}")
    # a later conversion from another in-force list writes into the same directory
    try:
        listed = json.loads((run.dir / "inforce_convert.json").read_text(encoding="utf-8"))["version_list_run"]
        now = json.loads((d / "manifest.json").read_text(encoding="utf-8"))["version_list_run"]
    except (OSError, ValueError, KeyError) as e:
        raise StageError(f"input run {run.id} is not usable: {type(e).__name__}: {e}") from None
    if listed != now:
        raise StageError(f"input run {run.id} is not usable: the overlay directory now holds the conversion of "
                         f"{now}, not of {listed}")
    return d.resolve(), run


def overlay_inputs(cfg: Config, directory: Path) -> list[dict]:
    """One manifest input per overlay file (the files lawlean.graph.overlay reads)."""
    out = []
    for f in sorted(directory.glob("kr/*/*.md")):
        rel = cfg.rel(f)
        if Path(rel).is_absolute():                     # outside the workspace: relative to the overlay directory
            rel = "overlay/" + f.relative_to(directory).as_posix()
        out.append({"type": "file", "file": rel, "sha256": runs.sha256_file(f), "artifact": "overlay"})
    if not out:
        raise StageError(f"missing_input: no kr/*/*.md file in the overlay {directory.name}")
    return out


# ---------- inputs ----------

def _expected_paths(spec: stages.In) -> tuple[str, ...]:
    producer = stages.BY_ID.get(spec.from_stage)
    if producer:
        paths = tuple(p for o in producer.outputs if o.artifact == spec.artifact for p in o.paths())
        if paths:
            return paths
    return stages.ART[spec.artifact]


def _matching(run: runs.Run, spec: stages.In) -> list[dict]:
    want = _expected_paths(spec)
    return [o for o in run.outputs(spec.artifact) if run.stage == spec.from_stage or o["path"] in want]


def wanted_inputs(stage: stages.Stage, params: dict) -> list[stages.In]:
    """04 reads earlier answers only to draft Lean, and conflict candidates only to review them."""
    if stage.id != "04_llm_batch":
        return stage.inputs
    only = {"llm_answers": "lean", "analysis": "conflict"}
    return [i for i in stage.inputs if only.get(i.artifact, params.get("task")) == params.get("task")]


def resolve_inputs(store: runs.Store, stage: stages.Stage, explicit: list[str],
                   params: dict | None = None, made: list[runs.Run] = (),
                   skipped: frozenset = frozenset()) -> list[tuple[runs.Run, dict]]:
    """[(source run, its output entry)]: an explicit run first, else the run the same pipeline made (`made`), else
    the current run of the producing stage, per corpus or task where the stage has one (stages.input_variant).
    `skipped`: (stage, variant) pairs a pipeline left out; nothing is read for them."""
    given = [store.get(r) for r in explicit]
    used: set[str] = set()
    out: list[tuple[runs.Run, dict]] = []
    pinned = pins.pinned()
    # A graph built on an overlay keeps its own laws, units and parsed/: a stage that reads that graph takes them
    # from it, never the pinned enumeration.
    overlaid = None
    if any(i.from_stage == "02_build_graph" for i in stage.inputs):
        mine = [r for r in (*given, *made) if r.stage == "02_build_graph"]
        graph = mine[0] if mine else store.current("02_build_graph")
        overlaid = graph if graph and runs.is_overlay_graph(graph) else None
    for spec in wanted_inputs(stage, params or {}):
        variant = stages.input_variant(stage.id, spec, params or {})
        given_sorted = sorted(given, key=lambda r: r.stage != spec.from_stage)
        srcs = [r for r in given_sorted if _matching(r, spec)
                and (not variant or not runs.variants(r) or variant in runs.variants(r))]
        if overlaid and spec.from_stage == "01_enumerate" and _matching(overlaid, spec):
            srcs = [overlaid]
        if (stage.id, spec.from_stage) != ("16_sym_compare", "13_sym_run"):
            srcs = srcs[:1]                                     # only the comparison reads several runs
        if not srcs and (spec.from_stage, variant) not in skipped:
            mine = [r for r in made if r.stage == spec.from_stage and (not variant or variant in runs.variants(r))]
            if mine:
                cur = mine[-1]
            elif variant:
                cur = store.current_for(spec.from_stage, variant, pinned)
            else:
                cur = store.current(spec.from_stage)
            srcs = [cur] if cur and _matching(cur, spec) else []
        if not srcs:
            if spec.required:
                raise StageError(f"missing_input: {stage.id} needs {spec.artifact} from {spec.from_stage}; "
                                 "run that stage or pass --input-run")
            continue
        for src in srcs:
            used.add(src.id)
            out += [(src, o) for o in _matching(src, spec) if (src, o) not in out]
    unused = [r.id for r in given if r.id not in used]
    if unused:
        raise StageError(f"{stage.id} takes nothing from {', '.join(unused)}")
    for r in {r.id: r for r, _ in out}.values():
        why = store.adoption_problem(r, pinned)
        if why:
            raise StageError(f"input run {r.id} is not usable: {why}")
    return out


def _link(src: Path, dst: Path, copy: bool) -> bool:
    """Hard link `src` to `dst`, or copy it. True when `dst` shares the inode of `src`."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return False
    if not copy:
        try:
            os.link(src, dst)
            return True
        except OSError:
            pass
    shutil.copyfile(src, dst)
    return False


def place(src: Path, dst: Path, copy: bool = False) -> bool:
    """Hard link (or copy) a file or a directory tree into the work directory. Never junctions or symlinks.
    True when at least one file was hard linked (a write through it would reach the source run)."""
    if src.is_dir():
        dst.mkdir(parents=True, exist_ok=True)
        return any([_link(f, dst / name, copy) for name, f in runs.dir_listing(src)])
    return _link(src, dst, copy)


def verify_inputs(linked: list[tuple[Path, str, str]]) -> list[str]:
    """Re-hash the hard linked inputs after the stage: [(source path, recorded sha256, label)] -> the changed ones.
    The files of a source run are immutable (run.md), and a hard link shares the inode, so a stage that opened a
    linked input for writing changed the source run; the recorded sha256 of the input shows it."""
    bad = []
    for path, want, label in linked:
        have = runs.describe(path, label, "")["sha256"] if path.exists() else "missing"
        if have != want:
            bad.append(label)
    return bad

# ---------- argv ----------

READ_LOG_FILE = "runs_read.txt"
RUN_ID = re.compile(r"^\d{8}-\d{6}-[\w.-]+$")


def _run_dir(cfg: Config, v):
    """A tool takes directories; the choices list run ids. An id of an existing run becomes its directory."""
    if isinstance(v, list):
        return [_run_dir(cfg, x) for x in v]
    if isinstance(v, str) and RUN_ID.match(v):
        for base in (cfg.out / "runs", cfg.out / "legacy"):
            if (base / v).is_dir():
                return str(base / v)
    return v


def expand_command(cfg: Config, stage: stages.Stage, params: dict, work: Path) -> list[str]:
    """The contract command template -> argv. An unset {param:x} also drops the flag before it."""
    if stage.kind == "tool":
        params = {k: _run_dir(cfg, v) for k, v in params.items()}
    if stage.id == "02_build_graph" and params.get("overlay"):
        params = {**params, "overlay": str(overlay_source(cfg, params["overlay"])[0])}
    if stage.id in parity.RUN_DIR_PARAMS:       # a parameter that names a run reaches the script as the run's directory
        params = {k: _run_dir(cfg, v) if k in parity.RUN_DIR_PARAMS[stage.id] else v for k, v in params.items()}
    if stage.id == "q7_rule_checks" and isinstance(params.get("sanctions"), str):
        d = Path(_run_dir(cfg, params["sanctions"]))          # an extract_rules run id -> its sanctions.jsonl
        found = runfiles.locate(d, "sanctions.jsonl") if d.is_dir() else None     # a tool run keeps it under tool/
        params = {**params, "sanctions": str(found or (d / "sanctions.jsonl" if d.is_dir() else params["sanctions"]))}
    out: list[str] = []
    head = ["-m", stage.module] if stage.module else ["{root}/scripts/" + stage.script]
    for el in ["{python}", *head, *stage.args]:
        b = re.fullmatch(r"\{bool:(\w+):(-[\w-]+)\}", el)
        if b:                               # a switch: its flag is written only when the parameter is true
            if params.get(b.group(1)):
                out.append(b.group(2))
            continue
        n = re.fullmatch(r"\{count:(\w+):(-[\w-]+)\}", el)
        if n:                               # -v -vv -vvv: the flag repeated as often as the parameter says
            out += [n.group(2)] * int(params.get(n.group(1)) or 0)
            continue
        k = re.fullmatch(r"\{many:(\w+):(-[\w-]+)\}", el)
        if k:                               # one flag followed by all its values (nargs="*")
            values = params.get(k.group(1))
            if isinstance(values, list) and values:
                out += [k.group(2), *map(str, values)]
            continue
        m = re.fullmatch(r"\{param:(\w+)\}", el)
        if m:
            name, value = m.group(1), params.get(m.group(1))
            flag = out.pop() if out and out[-1].startswith("-") else None
            if isinstance(value, bool):
                if value:
                    out.append(flag or "--" + name.replace("_", "-"))
            elif isinstance(value, list):
                for v in value:
                    out += [flag, str(v)] if flag else [str(v)]
            elif value is not None:
                out += [flag, str(value)] if flag else [str(value)]
            continue
        c = re.fullmatch(r"\{corpus:(.+)\}", el)
        if c:
            name = c.group(1).replace("{param:corpus}", str(params.get("corpus")))
            out.append(str(cfg.corpus(name)))
            continue
        out.append(el.replace("{python}", sys.executable).replace("{root}", repo_root().as_posix())
                   .replace("{work_dir}", str(work)).replace("{runs_dir}", str(cfg.out / "runs")).replace("{data_dir}", str(cfg.data))
                   .replace("{out_dir}", str(cfg.out)))
    return out


def _adapt(stage: stages.Stage, argv: list[str], params: dict, work: Path, sources) -> list[str]:
    """Arguments that depend on which inputs are present."""
    have = {o["artifact"] for _, o in sources}
    if stage.id == "02_build_graph" and "aliases" in have:
        argv += ["--aliases", str(work / "aliases_global.json")]
    if stage.id == "17_check":
        if "sym_answers" in have or "sym_lean" in have:
            argv += ["--run", str(work / stages.SYM)]
        if {"laws", "units", "edges"} <= have:
            argv += ["--out", str(work)]
        if "--run" not in argv and "--out" not in argv:
            raise StageError("17_check needs a sym run or the 01/02 graph inputs")
    if stage.id == "q7_rule_checks" and "analysis" in have:
        argv += ["--analyses", str(work)]            # the broken_refs cross-reference reads work/analysis/
    if stage.id == "18_closure" and ({"sym_answers", "sym_lean"} & have):
        argv += ["--run", str(work / stages.SYM)]
    if stage.id == "16_sym_compare":
        argv += sorted({r.id for r, o in sources if o["artifact"] == "sym_answers"})
    return argv


def _portable(cfg: Config, arg: str) -> str:
    """Recorded form of an argument: '/' and no machine-specific checkout or workspace prefix."""
    arg = arg.replace("\\", "/")
    return arg.replace(repo_root().as_posix() + "/", "lawlean/").replace(cfg.workspace.as_posix() + "/", "")


def required_corpora(stage: stages.Stage, params: dict, sources) -> set[str]:
    names = set(stage.corpora) if stage.kind == "tool" else {"legalize-kr", *stage.corpora}
    if stage.id == "01b_enumerate_ext":
        names = {f"{params['corpus']}-kr"}
    for run, _ in sources:
        names |= {p["name"] for p in run.m["corpus"]["pins"]}
    return names


# ---------- execution ----------

def prepare(cfg: Config, stage_id: str, params: dict | None = None, input_runs: list[str] | None = None,
            laws: list[str] | None = None, articles: list[str] | None = None, base_run: str | None = None,
            merge: list[str] | None = None, made: list[runs.Run] = (),
            skipped: frozenset = frozenset()) -> runs.Run:
    """Check params, inputs and pins and create a `queued` run. Nothing is created when a check fails."""
    stage = stages.get(stage_id)
    for name, value in (("laws", laws), ("articles", articles)):
        if value is not None and not (isinstance(value, (list, tuple)) and all(isinstance(x, str) for x in value)):
            raise StageError(f"bad params for {stage.id}: scope.{name} must be a list of strings")
    laws, articles = list(laws or []), list(articles or [])
    scoped = stage.id in partial.SCOPED
    if not scoped and (articles or base_run or merge):
        raise StageError(f"bad params for {stage.id}: it does not take an article scope, base_run or merge")
    for name in parity.secrets_needed(stage, params or {}):       # a dry run or a listing asks no server
        if not get_secret(name):
            raise StageError(f"missing_input: {name} is not set (environment or secrets file)")
    store = runs.Store(cfg.out, cfg.workspace)
    earlier, parts, base = None, [], None
    if merge:
        parts = [partial.check_earlier(store, stage, r, pins.pinned(), "merged run") for r in merge]
        if laws or articles or not all(p.m.get("scope") for p in parts):
            raise StageError("a merge takes its scope from scoped runs; give no laws or articles")
        params = {**parts[0].m["params"], **(params or {})}
    if base_run:
        base = partial.check_earlier(store, stage, base_run, pins.pinned(), "base run")
        if not (laws or articles or merge):
            raise StageError("base_run needs a scope (laws or articles)")
    params = effective_params(cfg, stage, params or {}, [] if scoped else laws)
    sources = resolve_inputs(store, stage, list(input_runs or []), params, made, skipped)
    for part in parts:
        sources += [(part, o) for o in part.outputs(partial.ANSWERS[stage.id])]
    if scoped and merge:
        earlier = partial.union([p.m["scope"] for p in parts])
    elif scoped and (laws or articles):
        laws_in = next((r.path(o) for r, o in sources if o["artifact"] == "laws"), None)
        earlier = partial.resolve_scope(laws_in, laws, articles)
    corpus = pins.verify(cfg, required_corpora(stage, params, sources))      # before anything runs
    scope_laws = laws or (params.get(stage.law_param) if stage.law_param and stage.id != "01_enumerate" else None)

    inputs = [{"type": "run", "run_id": r.id, "file": o["path"], "sha256": o["sha256"], "artifact": o["artifact"]}
              for r, o in sources]
    if stage.id == "01c_ccourt" and params.get("file"):
        f = Path(params["file"]).resolve()
        params["file"] = str(f)
        inputs.append({"type": "file", "file": cfg.rel(f), "sha256": runs.sha256_file(f)})
    parents = {r.id for r, _ in sources}
    if stage.id == "02_build_graph" and params.get("overlay"):
        directory, convert = overlay_source(cfg, params["overlay"])
        params["overlay"] = convert.id if convert else str(directory)
        if convert:
            entry = convert.outputs("inforce_convert")[0]
            inputs.append({"type": "run", "run_id": convert.id, "file": entry["path"], "sha256": entry["sha256"],
                           "artifact": entry["artifact"]})
            parents.add(convert.id)
        inputs += overlay_inputs(cfg, directory)
    fields = {"inputs": inputs, "params": params, "code": runs.code_info(),
              "corpus": {"lock_sha256": pins.lock_sha256(), "pins": corpus},
              "parent_runs": sorted(parents)}
    if earlier:
        fields["scope"] = earlier
    elif scope_laws and not scoped:
        fields["scope"] = {"laws": scope_laws if isinstance(scope_laws, list) else [scope_laws]}
    if base:
        fields["base_run"] = base.id
        fields["parent_runs"] = sorted({base.id, *fields["parent_runs"]})
    if isinstance(params.get("note"), str) and params["note"]:
        fields["note"] = params["note"]              # the free-text note of a stage is the run's note too (params keep it as well)
    if parts:
        fields["note"] = partial.MERGE_NOTE + ",".join(p.id for p in parts)
    if stage.id == "04_llm_batch" and earlier:
        if params["task"] == "conflict":
            raise StageError("bad params for 04_llm_batch: the conflict task has no law scope")
        partial.argv(runs.Run(cfg.out, {"stage": {"id": stage.id}, "params": params, "scope": earlier}, cfg.out),
                     cfg.out, [])                                   # reject an impossible scope now
    return runs.create(cfg.out, stage.id, stage.version, **fields)


def _sources(store: runs.Store, run: runs.Run) -> list[tuple[runs.Run, dict]]:
    """The input (run, output entry) pairs a queued or interrupted run recorded."""
    found: dict[str, runs.Run] = {}
    out = []
    for i in run.m["inputs"]:
        if i["type"] != "run":
            continue
        if i["run_id"] not in found:
            found[i["run_id"]] = store.get(i["run_id"])
        src = found[i["run_id"]]
        entry = next((o for o in src.outputs(i["artifact"]) if o["path"] == i["file"]), None)
        if entry is None or entry["sha256"] != i["sha256"]:
            raise StageError(f"input {i['file']} of run {src.id} changed since this run was created")
        out.append((src, entry))
    return out


def run_prepared(cfg: Config, run: runs.Run, echo=None) -> runs.Run:
    """Execute (or resume) a prepared run while holding its lock."""
    stage = stages.get(run.stage)
    lock = runs.Lock(run.dir / ".lock")
    if not lock.acquire():
        raise StageError(f"{run.id} is locked by another process")
    try:
        run = runs.read(run.dir / "manifest.json", cfg.workspace)       # the state under the lock
        store = runs.Store(cfg.out, cfg.workspace)
        try:
            pins.verify(cfg, {p["name"] for p in run.m["corpus"]["pins"]})
            sources = _sources(store, run)
        except (pins.PinError, StageError, runs.RunError) as e:
            run.set_status("failed", {"message": str(e)[:2000]})
            return run
        _run_locked(cfg, store, stage, run, dict(run.m["params"]), sources, echo)
    finally:
        lock.release()
    return run


def execute(cfg: Config, stage_id: str, params: dict | None = None, input_runs: list[str] | None = None,
            laws: list[str] | None = None, confirm_llm: bool = False, echo=None,
            articles: list[str] | None = None, base_run: str | None = None, merge: list[str] | None = None,
            made: list[runs.Run] = (), skipped: frozenset = frozenset()) -> runs.Run:
    """Run a stage now. Raises before creating a run for bad params, missing inputs or a pin mismatch."""
    stage = stages.get(stage_id)
    if stage.resource_class == "llm" and not confirm_llm:
        raise StageError(f"{stage.id} calls a model and can cost money; pass --yes to run it")
    run = prepare(cfg, stage_id, params, input_runs, laws, articles, base_run, merge, made, skipped)
    return run_prepared(cfg, run, echo)


def _run_locked(cfg, store, stage, run, params, sources, echo) -> None:
    work = run.dir / "work"
    log_path = run.dir / "logs" / "stage.log"
    invocation = {"started_at": runs.now(), "commit": run.m["code"]["commit"], "dirty": run.m["code"]["dirty"]}
    run.m.setdefault("invocations", []).append(invocation)
    run.set_status("running")
    code: int | None = None
    try:
        if not stage.keeps_work and work.exists():
            shutil.rmtree(work)       # a rule stage starts over; an LLM stage continues from its partial answers
        _reclaim(stage, run.dir, work)
        work.mkdir(exist_ok=True)
        merged = partial.merged_ids(run)
        linked: list[tuple[Path, str, str]] = []        # hard linked inputs to verify after the stage
        for src, o in sources:
            if src.id in merged:
                continue                  # the records of merged runs are combined by partial.seed
            dst = o["path"].rstrip("/")
            if stage.id == "16_sym_compare" and o["artifact"].startswith("sym_"):
                dst = f"sym_run/{src.id}/{Path(dst).name}"
            elif o["artifact"].startswith(("sym_", "batch_")):
                # sym files sit at the run root of the producer; scripts want them under sym_run/run
                dst = next((p.rstrip("/") for p in stages.ART[o["artifact"]] if Path(p).name == Path(dst).name), dst)
            # --overlay rewrites laws.jsonl and parsed/ in place: a hard link would change the parent run
            if place(src.path(o), work / dst, stage.copy_inputs or bool(stage.id == "02_build_graph" and params.get("overlay"))) \
                    and o.get("sha256"):
                linked.append((src.path(o), o["sha256"], f"{src.id}/{o['path']}"))
        if stage.id == "02_build_graph" and params.get("overlay"):
            recorded = [i for i in run.m["inputs"] if i["type"] == "file" and i.get("artifact") == "overlay"]
            if recorded != overlay_inputs(cfg, overlay_source(cfg, params["overlay"])[0]):
                raise StageError("the overlay files changed since this run was created")
        partial.seed(store, run, work)
        argv = _adapt(stage, expand_command(cfg, stage, params, work), params, work, sources)
        argv = partial.argv(run, work, argv)
        run.m["command"] = ["python"] + [_portable(cfg, a) for a in argv[1:]]
        run.save()
        shutil.rmtree(run.dir / "progress", ignore_errors=True)
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8",
               progress.ENV: str(run.dir / "progress"),
               "LAWLEAN_TUI": "0"}       # a job never draws a full-screen dashboard: the client shows its progress
        env.pop(progress.PHASE_ENV, None)
        if stage.kind == "tool":
            (work / "tool").mkdir(exist_ok=True)
            env[runfiles.READ_LOG] = str(work / READ_LOG_FILE)
            if stage.module == "lawlean_ml":         # optional package (ml/): reached by its own entry point
                from lawlean.platform import mlpath
                ml = mlpath.ml_dir(cfg.workspace) or cfg.workspace / "lawlean-ml"
                env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(ml), env.get("PYTHONPATH")]))
        if stage.resource_class in ("llm", "io"):
            env.update(secret_env())
        code = _spawn(stage, argv, env, work, log_path, echo) if partial.needs_script(run) else 0
        if stage.resource_class == "llm":
            run.m["model"] = partial.model_record(run, work, env)
        invocation.update(ended_at=runs.now(), exit_code=code)
        changed = verify_inputs(linked)
        if changed:               # the hard link was written through: the source run is damaged, say so loudly
            run.set_status("failed", {"message": "stage changed input files of other runs through hard links: "
                                                 + ", ".join(changed) + f" ({stage.script} must write its outputs "
                                                 "under names that no input has)", "log": "logs/stage.log"})
            return
        if code != 0:
            run.set_status("failed", {"message": f"{stage.script} exited with {code}", "exit_code": code,
                                      "log": "logs/stage.log"})
            return
        if stage.id == "14_sym_axes" and run.m.get("scope"):
            full = next(r.path(o) for r, o in sources if o["artifact"] == "sym_answers")
            partial.finish_axes(run, work, full)
        if stage.kind == "tool":
            _record_reads(store, run, work / READ_LOG_FILE)
        found = partial.counts(run, work)
        if found:
            run.m["counts"] = found
        missing = _collect(stage, run, work)
        stops = parity.stopped_by(stage.id, params)
        if stops:                    # the script stopped before its normal output: say what was done, keep the run out of the store
            missing = []
            _write_stop_summary(run, stage, params, stops)
        if missing:
            run.set_status("failed", {"message": f"missing outputs: {', '.join(missing)}", "log": "logs/stage.log"})
            return
        shutil.rmtree(work)          # only this run's own copies and hard links
        run.set_status("succeeded")
    except KeyboardInterrupt:
        invocation["ended_at"] = runs.now()
        run.set_status("interrupted")
        raise
    except Exception as e:
        run.set_status("failed", {"message": f"{type(e).__name__}: {e}"[:2000]})
        raise
    if run.status == "succeeded":
        now, why = store.adopt_first(run, pins.pinned())
        run.m["adoption"] = {"current": now} if now else {"current": False, "reason": why}
        run.save()


def _record_reads(store: runs.Store, run: runs.Run, log: Path) -> None:
    """The runs a tool read its run arguments from (lawlean/platform/runfiles.py) become inputs and parent runs."""
    if not log.is_file():
        return
    known = {r.id: r for r in store.all()}
    inputs, seen = list(run.m["inputs"]), set()
    for line in log.read_text(encoding="utf-8").splitlines():
        path = Path(line)
        src = known.get(runfiles.run_id_of(path) or "")
        if src is None or src.id == run.id or not path.is_relative_to(src.root.resolve()):
            continue
        rel = path.relative_to(src.root.resolve()).as_posix()
        for o in src.m["outputs"]:
            p = o.get("path") or ""
            if (rel == p.rstrip("/") or (p.endswith("/") and rel.startswith(p))) and (src.id, p) not in seen \
                    and o.get("sha256") and o.get("artifact"):
                seen.add((src.id, p))
                inputs.append({"type": "run", "run_id": src.id, "file": p, "sha256": o["sha256"], "artifact": o["artifact"]})
    run.m["inputs"] = inputs
    run.m["parent_runs"] = sorted({*run.m["parent_runs"], *(k[0] for k in seen)})


def _spawn(stage, argv, env, work: Path, log_path: Path, echo) -> int:
    """Child output goes to logs/stage.log (and to `echo` line by line)."""
    closure_format = argv[argv.index("--format") + 1] if stage.id == "18_closure" else None
    argv = argvrun.wrap(argv, log_path.parent.parent)       # a very long list goes through a file
    with log_path.open("ab") as log:
        if stage.id == "18_closure":          # the result is the script's stdout
            fmt = closure_format
            (work / "closure").mkdir(exist_ok=True)
            with (work / "closure" / f"closure.{fmt}").open("wb") as res:
                return subprocess.run(argv, cwd=repo_root(), env=env, stdout=res, stderr=log,
                                      stdin=subprocess.DEVNULL).returncode
        p = subprocess.Popen(argv, cwd=repo_root(), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL)
        try:
            for line in p.stdout:
                log.write(line)
                if echo:
                    echo(line.decode("utf-8", errors="replace"))
            return p.wait()
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


def _dest(name: str) -> str:
    """Place of a work file in the run directory: sym_run/run/x -> x (the producer's run root)."""
    return name[len(stages.SYM) + 1:] if name.startswith(stages.SYM + "/") else name


def _reclaim(stage: stages.Stage, run_dir: Path, work: Path) -> None:
    """An invocation stopped while collecting may have moved some outputs out of the work directory. A stage
    that continues gets them back (they hold paid answers); any other stage starts over without them."""
    for o in stage.outputs:
        for rel in o.paths():
            name = rel.rstrip("/")
            moved = run_dir / _dest(name)
            if not moved.exists():
                continue
            if stage.keeps_work and not (work / name).exists():
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                runs.replace(moved, work / name)
            elif moved.is_dir():
                shutil.rmtree(moved)
            else:
                moved.unlink()


def _write_stop_summary(run: runs.Run, stage: stages.Stage, params: dict, stops: list) -> None:
    """A run that stopped on purpose (probe, dry run, list, plan only) leaves summary.json: what was done instead of the work."""
    doc = parity.summary(stage.id, params, stops)
    (run.dir / "summary.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    run.m["outputs"] = [*run.m.get("outputs", []), runs.describe(run.dir / "summary.json", "summary.json", "stop_summary")]
    run.m["note"] = runs.NO_ADOPT + " " + doc["what"]


def _collect(stage: stages.Stage, run: runs.Run, work: Path) -> list[str]:
    """Move declared outputs to the run root and describe them. Returns the missing required paths."""
    outputs, missing = [], []
    for o in stage.outputs:
        if o.when and not run.m["params"].get(o.when):
            continue                  # the work directory holds the input under that name
        for rel in o.paths():
            name = rel.rstrip("/")
            src = work / name
            if not src.exists():
                if o.when or not o.optional:
                    missing.append(rel)
                continue
            dest = _dest(name)
            (run.dir / dest).parent.mkdir(parents=True, exist_ok=True)
            runs.replace(src, run.dir / dest)
            outputs.append(runs.describe(run.dir / dest, dest, o.artifact))
    run.m["outputs"] = outputs
    return missing
