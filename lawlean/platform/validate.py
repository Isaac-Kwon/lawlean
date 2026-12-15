# SPDX-License-Identifier: Apache-2.0
"""Check a run pulled from another host on this computer (``lawlean-cli validate``; docs/contracts/validation.md).

The pulled directory came from another machine, so everything in it is data: nothing in it is executed. Every script run
here is a script of this checkout, started with the checkout as working directory, on copies of the pulled files; names
and parameters taken from the pulled manifest are checked before they reach a path or an argument list. The one thing that
executes data is compiling pulled Lean (elaboration can run code), and that happens only with ``lean_build``.

Each check ends as ``ok``, ``differs`` or ``not_run``. A check that does not apply to a run, or that cannot run here, is
``not_run`` with the reason; it is never reported as passed.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from types import SimpleNamespace

from jsonschema import Draft202012Validator

from lawlean.daemon import remote
from lawlean.platform import executor, pins, progress, runs, stages, view
from lawlean.platform.config import Config, repo_root

SCHEMA = "lawlean.validation/v1"
STAGE = "validate"
OK, DIFFERS, NOT_RUN = "ok", "differs", "not_run"
CHECKS = ("pull", "manifest", "outputs", "parse", "schema", "export", "corpus_pins", "code_commit", "verify_refs",
          "recheck", "lean_regenerate", "lean_build")
TITLES = {
    "pull": "Run copied from the host, checksums of the copy",
    "manifest": "Manifest against schemas/run.v1.json and the run rules",
    "outputs": "Output files against the sha256, size and row counts of the manifest",
    "parse": "Every .json and .jsonl output parses",
    "schema": "Outputs that have a schema (view.json, lawmap.json)",
    "export": "Export, analyses and release trees against their contracts",
    "corpus_pins": "Corpus pins of the run against corpus.lock.json of this checkout",
    "code_commit": "Code commit of the run against this checkout",
    "verify_refs": "verify_refs run again here and compared",
    "recheck": "The check stage run again here on the same inputs and compared",
    "lean_regenerate": "Lean files of a sym run generated again from their sym documents and compared",
    "lean_build": "Lean files compile (only with --lean-build)",
}
RECHECKABLE = ("17_check", "q6_coverage", "q7_rule_checks")
VERIFY_STAGE = "tool_quality_verify_refs"
# keys of a JSON output that record when it was made, not what was found
VOLATILE = ("generated", "generated_at", "seconds", "elapsed", "elapsed_s", "duration")
# commands a generated Lean file never needs; a file that has one is not compiled even with --lean-build
FORBIDDEN_LEAN = re.compile(r"#eval|#exit|\brun_(?:cmd|elab|tac|meta)\b|\binitialize\b|\bbuiltin_initialize\b|\bmacro(?:_rules)?\b|"
                            r"\belab(?:_rules)?\b|\bsyntax\b|@\[\s*(?:implemented_by|extern|init|command_elab|term_elab|tactic)|"
                            r"\bIO\.|\binclude_str\b|\bunsafe\b")
LEAN_IMPORT = re.compile(r"^\s*(?:public\s+)?(?:meta\s+)?import\s+(?!Lawlean(?:\.|\s*$))", re.M)
MAX_DETAILS = 20


@dataclass
class Check:
    id: str
    status: str = NOT_RUN
    note: str = ""
    details: list = field(default_factory=list)

    def doc(self) -> dict:
        return {**asdict(self), "title": TITLES[self.id], "details": self.details[:MAX_DETAILS],
                "n_details": len(self.details)}


class Skip(Exception):
    """The check cannot run for this run or on this computer; the message says why."""


def ok(note: str = "") -> tuple[str, str, list]:
    return OK, note, []


def result(problems: list, note_ok: str = "") -> tuple[str, str, list]:
    if problems:
        return DIFFERS, f"{len(problems)} difference(s)", problems
    return OK, note_ok, []


@dataclass
class Context:
    cfg: Config
    run: runs.Run                    # the pulled run
    dest: Path                       # the validation run directory
    remote: object = None            # remote.Remote, None when validating a copy without the host
    lean_build: bool = False
    workers: int = 4
    say: object = lambda text: None
    regenerated: dict = field(default_factory=dict)     # pulled .lean path (relative) -> local file that may be compiled
    replay_dir: Path | None = None
    lean_refused: list = field(default_factory=list)

    @property
    def work(self) -> Path:
        return self.dest / "work"


# ---------- reading pulled data ----------

def inside(run: runs.Run, rel: str) -> Path:
    """A path the pulled manifest names, checked like a file name the host sent."""
    return run.root / remote._safe_rel(str(rel).rstrip("/"))


def output_files(run: runs.Run) -> list[tuple[str, Path]]:
    """(relative name, path) of every file below the declared outputs."""
    found = []
    for o in run.m.get("outputs", []):
        p = inside(run, o["path"])
        if p.is_dir():
            found += [(f"{o['path'].rstrip('/')}/{n}", f) for n, f in runs.dir_listing(p)]
        elif p.is_file():
            found.append((o["path"], p))
    return found


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _load_repo_module(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, repo_root() / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------- the checks that only read ----------

def check_manifest(ctx: Context):
    return result(runs.validate(ctx.run.m), f"status of the run: {ctx.run.status}")


def check_outputs(ctx: Context):
    problems = []
    outs = ctx.run.m.get("outputs", [])
    if not outs:
        raise Skip("the run has no outputs")
    for o in outs:
        p = inside(ctx.run, o["path"])
        if not p.exists():
            problems.append(f"{o['path']}: missing")
            continue
        have = runs.describe(p, o["path"], o["artifact"])
        problems += [f"{o['path']}: {k} is {have.get(k)}, the manifest says {o[k]}"
                     for k in ("sha256", "bytes", "rows", "files") if k in o and have.get(k) != o[k]]
    return result(problems, f"{len(outs)} output(s)")


def check_parse(ctx: Context):
    problems, n = [], 0
    for rel, p in output_files(ctx.run):
        if p.suffix not in (".json", ".jsonl"):
            continue
        n += 1
        try:
            if p.suffix == ".json":
                load_json(p)
            else:
                with p.open(encoding="utf-8-sig") as fh:
                    for i, line in enumerate(fh, 1):
                        if line.strip():
                            json.loads(line)
        except (ValueError, UnicodeError) as e:
            problems.append(f"{rel}: {f'line {i}: ' if p.suffix == '.jsonl' else ''}{e}"[:200])
    if not n:
        raise Skip("the run has no .json or .jsonl output")
    return result(problems, f"{n} file(s)")


def check_schema(ctx: Context):
    problems, checked = [], []
    lawmap = json.loads((repo_root() / "schemas" / "lawmap.v1.json").read_text(encoding="utf-8"))
    for rel, p in output_files(ctx.run):
        if p.name == "view.json":
            checked.append(rel)
            try:
                problems += [f"{rel}: {x}" for x in view.validate(load_json(p))]
            except (ValueError, AttributeError, TypeError) as e:
                problems.append(f"{rel}: {e}"[:200])
        elif p.name == "lawmap.json":
            checked.append(rel)
            try:
                errs = Draft202012Validator(lawmap).iter_errors(load_json(p))
                problems += [f"{rel}: {'/'.join(map(str, e.path)) or '.'}: {e.message}"[:200] for e in list(errs)[:MAX_DETAILS]]
            except ValueError as e:
                problems.append(f"{rel}: {e}"[:200])
    if not checked:
        raise Skip("no output of this run has a schema (the manifest itself is the check `manifest`)")
    return result(problems, ", ".join(checked))


def check_export(ctx: Context):
    """Trees this run wrote: an export (export.json), analyses (manifest lawlean.analyses/v1), a dataset release."""
    trees: list[tuple[str, Path]] = []
    for rel, p in output_files(ctx.run):
        if p.name == "export.json":
            trees.append(("export", p.parent))
        elif p.name == "manifest.json":
            try:
                schema = str(load_json(p).get("schema", ""))
            except (ValueError, AttributeError):
                continue
            if schema == "lawlean.analyses/v1":
                trees.append(("analyses", p.parent))
            elif schema == "lawlean.dataset_release/v1":
                trees.append(("release", p.parent))
    if not trees:
        raise Skip("this run wrote no export, analyses or release tree")
    checker = _load_repo_module("schemas/validate.py", "lawlean_schemas_validate")
    problems = []
    for kind, root in trees:
        name = root.relative_to(ctx.run.root).as_posix()
        if kind == "release":
            for f in load_json(root / "manifest.json").get("files", []):
                p = root / remote._safe_rel(f["path"])
                if not p.is_file():
                    problems.append(f"{name}/{f['path']}: missing")
                elif runs.sha256_file(p) != f.get("sha256"):
                    problems.append(f"{name}/{f['path']}: sha256 differs from the release manifest")
            continue
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                bad = (checker.check_export if kind == "export" else checker.check_analyses)(root)
            except Exception as e:  # noqa: BLE001  (a malformed tree is a finding, not a crash)
                bad, _ = 1, print(f"FAIL {type(e).__name__}: {e}")
        if bad:
            problems += [f"{name}: {x[5:]}"[:200] for x in out.getvalue().splitlines() if x.startswith("FAIL ")] or [f"{name}: {bad} error(s)"]
    return result(problems, f"{len(trees)} tree(s)")


def check_corpus_pins(ctx: Context):
    corpus = ctx.run.m.get("corpus") or {}
    used = corpus.get("pins") or []
    if not used:
        raise Skip("the run records no corpus pin")
    here = pins.pinned()
    problems = [f"{p['name']}: the run read {p['commit'][:12]}, this checkout pins {str(here.get(p['name']))[:12]}"
                for p in used if here.get(p["name"]) != p["commit"]]
    if corpus.get("lock_sha256") not in (None, pins.lock_sha256()):
        problems.append("corpus.lock.json of the run differs from the one here")
    return result(problems, ", ".join(p["name"] for p in used))


def check_code_commit(ctx: Context):
    code = ctx.run.m.get("code")
    if not code:
        raise Skip("the run records no code commit")
    mine = runs.code_info()
    problems = []
    if code["commit"] != mine["commit"]:
        problems.append(f"the run used {code['commit'][:12]}, this checkout is at {mine['commit'][:12]}")
    if code.get("dirty"):
        problems.append("the run was made with uncommitted changes")
    return result(problems, mine["commit"][:12])


# ---------- inputs on this computer ----------

def input_run(ctx: Context, run_id: str) -> runs.Run:
    """The run ``run_id`` here: a run of this computer, or pulled from the host."""
    if not remote.RUN_ID.fullmatch(run_id):
        raise Skip(f"{run_id!r} is not a run id")
    mine = runs.read(ctx.cfg.out / "runs" / run_id / "manifest.json", ctx.cfg.workspace)
    if mine and not (mine.m.get("pulled") and not mine.m["pulled"].get("complete")) and not (mine.m.get("pulled") and ctx.remote):
        return mine
    if ctx.remote is None:
        raise Skip(f"input run {run_id} is not complete here; give --host to pull it")
    ctx.say(f"pulling input run {run_id}")
    try:
        remote.pull_run(ctx.cfg, ctx.remote, run_id)
    except remote.RemoteError as e:
        if mine and not mine.m.get("pulled"):
            return mine
        raise Skip(f"input run {run_id} could not be pulled: {e}") from None
    return runs.read(ctx.cfg.out / "runs" / run_id / "manifest.json", ctx.cfg.workspace)


def input_sources(ctx: Context) -> tuple[list, list]:
    """((input run, output entry) pairs of the manifest, differences found while matching them)."""
    found: dict[str, runs.Run] = {}
    out, problems = [], []
    for i in ctx.run.m.get("inputs", []):
        if i.get("type") != "run":
            continue
        src = found.get(i["run_id"]) or input_run(ctx, i["run_id"])
        found[i["run_id"]] = src
        entry = next((o for o in src.outputs(i["artifact"]) if o["path"] == i["file"]), None)
        if entry is None or entry["sha256"] != i["sha256"]:
            problems.append(f"input {i['file']} of run {src.id} is not the file this run read")
            continue
        p = inside(src, entry["path"])
        if not p.exists() or runs.describe(p, entry["path"], entry["artifact"])["sha256"] != i["sha256"]:
            problems.append(f"input {i['file']} of run {src.id}: the copy here does not match its checksum")
            continue
        out.append((src, entry))
    return out, problems


def place_inputs(sources: list, work: Path, stage_id: str) -> None:
    """Copies of the input files, laid out as the stage expects them (as the executor does)."""
    for src, o in sources:
        dst = o["path"].rstrip("/")
        if o["artifact"].startswith(("sym_", "batch_")):
            dst = next((p.rstrip("/") for p in stages.ART.get(o["artifact"], ()) if Path(p).name == Path(dst).name), dst)
        executor.place(inside(src, o["path"]), work / remote._safe_rel(dst), copy=True)


def run_script(ctx: Context, argv: list[str], name: str) -> None:
    """A script of this checkout; its output goes to the log of the validation run."""
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "LAWLEAN_TUI": "0"}
    env.pop(progress.ENV, None)
    env.pop(progress.PHASE_ENV, None)
    log = ctx.dest / "logs" / f"{name}.log"
    with log.open("ab") as fh:
        code = subprocess.run(argv, cwd=repo_root(), env=env, stdout=fh, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL).returncode
    if code:
        tail = " | ".join(log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-3:])
        raise Skip(f"the local run failed with exit code {code} (logs/{name}.log): {tail}"[:400])


# ---------- comparing two result directories ----------

def _strip(doc):
    if isinstance(doc, dict):
        return {k: _strip(v) for k, v in doc.items() if k not in VOLATILE}
    return [_strip(v) for v in doc] if isinstance(doc, list) else doc


def _same_content(a: Path, b: Path) -> bool:
    if a.suffix == ".json":
        try:
            return _strip(load_json(a)) == _strip(load_json(b))
        except ValueError:
            return a.read_bytes() == b.read_bytes()
    lines = lambda p: p.read_bytes().replace(b"\r\n", b"\n").split(b"\n")  # noqa: E731
    if a.suffix == ".lean":
        return lines(a) == lines(b)
    return Counter(lines(a)) == Counter(lines(b))


def compare_dirs(theirs: Path, ours: Path, suffixes=(".jsonl", ".csv", ".tsv", ".json", ".lean"),
                 ignore=()) -> tuple[list, list]:
    """(differences, names that are equal) of the result files of two directories; reports (.md) carry dates and are
    not compared."""
    def names(root: Path) -> set[str]:
        return {n for n, f in runs.dir_listing(root) if f.suffix in suffixes and n not in ignore} if root.is_dir() else set()
    a, b = names(theirs), names(ours)
    problems = [f"{n}: only in the run of the host" for n in sorted(a - b)]
    problems += [f"{n}: only in the run made here" for n in sorted(b - a)]
    same = []
    for n in sorted(a & b):
        if _same_content(theirs / n, ours / n):
            same.append(n)
        else:
            problems.append(f"{n}: content differs")
    return problems, same


# ---------- re-running checks ----------

def replay_params(ctx: Context, stage: stages.Stage) -> dict:
    """The parameters of the pulled manifest that may reach an argument list: those of the stage, valid and harmless."""
    given = {k: v for k, v in (ctx.run.m.get("params") or {}).items() if k in stage.params}
    errs = [e.message for e in Draft202012Validator(stage.schema()).iter_errors(given)]
    if errs:
        raise Skip("the parameters of the run are not valid here: " + errs[0][:200])
    for k, v in given.items():
        for item in v if isinstance(v, list) else [v]:
            if isinstance(item, str) and (item.startswith("-") or any(c in item for c in "/\\\0\n")):
                raise Skip(f"parameter {k} names a file or looks like an option; it is not passed on")
    return given


def check_recheck(ctx: Context):
    stage_id = ctx.run.stage
    if stage_id not in RECHECKABLE:
        raise Skip(f"a {stage_id} run is not a check stage (check stages: {', '.join(RECHECKABLE)})")
    if ctx.run.status != "succeeded":
        raise Skip(f"the run is {ctx.run.status}")
    stage = stages.get(stage_id)
    params = replay_params(ctx, stage)
    theirs_cmd = params.get("cmd", "check")
    if stage_id == "17_check":          # never `all`: that compiles Lean, which is the lean_build check
        params["cmd"] = "check" if theirs_cmd == "check" else "lean"
    if "workers" in stage.params:
        params["workers"] = ctx.workers
    sources, problems = input_sources(ctx)
    if problems:
        return DIFFERS, "the inputs are not the ones the run read", problems
    if "sanctions" in params:
        if not remote.RUN_ID.fullmatch(params["sanctions"]):
            raise Skip("the sanctions parameter is not a run id")
        input_run(ctx, params["sanctions"])
    work = ctx.work / "recheck"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    place_inputs(sources, work, stage_id)
    argv = executor._adapt(stage, executor.expand_command(ctx.cfg, stage, params, work), params, work, sources)
    ctx.say(f"running {stage_id} here")
    run_script(ctx, argv, "recheck")
    out_name = next(p for o in stage.outputs for p in o.paths()).rstrip("/")
    theirs, ours = inside(ctx.run, out_name), work / out_name
    problems, same = compare_dirs(theirs, ours, ignore=("lean/manifest.json", "lean_verify.json"))
    ctx.replay_dir = ours
    # Lean that 17_check writes was just generated here from the inputs: what equals it may be compiled
    ctx.regenerated.update({f"{out_name}/{n}": ours / n for n in same if n.endswith(".lean")})
    return result(problems, f"{len(same)} result file(s) equal")


def verify_runs_of(ctx: Context, graph_id: str) -> list[str]:
    """Run ids of the host's verify_refs runs over ``graph_id``, newest first."""
    items = ctx.remote.client.get(f"/v1/runs?limit=50&stage={VERIFY_STAGE}")["items"]
    found = []
    for r in sorted(items, key=lambda r: r["created_at"], reverse=True):
        m = ctx.remote.client.get(f"/v1/runs/{r['run_id']}")
        if m.get("status") == "succeeded" and graph_name(m.get("params") or {}) == graph_id:
            found.append(r["run_id"])
    return found


def graph_name(params: dict) -> str:
    """The run id of the ``graph`` parameter of a verify_refs run (a run id, or a path on the host that ends in one)."""
    return str(params.get("graph") or "").replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]


def check_verify_refs(ctx: Context):
    if ctx.run.stage == VERIFY_STAGE:
        theirs, graph_id = ctx.run, graph_name(ctx.run.m.get("params") or {})
    elif ctx.run.stage == "02_build_graph":
        if ctx.remote is None:
            raise Skip("give --host to look up the verify_refs run of this graph")
        found = verify_runs_of(ctx, ctx.run.id)
        if not found:
            raise Skip("the host has no verify_refs run of this graph to compare with")
        theirs, graph_id = input_run(ctx, found[0]), ctx.run.id
    else:
        raise Skip(f"verify_refs belongs to a graph or verify_refs run, not to {ctx.run.stage}")
    params = theirs.m.get("params") or {}
    other = [k for k in ("network", "broken_csv", "snapshot") if params.get(k)]
    if other:
        raise Skip(f"the run used {', '.join(other)}; that input of the host is not reproduced here")
    seed = params.get("seed") or 0
    if not isinstance(seed, int):
        raise Skip("the seed of the run is not a number")
    cache = ctx.cfg.data / "collection" / "lawgo-api"
    if not cache.is_dir():
        raise Skip("no law.go.kr response cache here (data/collection/lawgo-api)")
    graph = ctx.run if ctx.run.id == graph_id else input_run(ctx, graph_id)
    work = ctx.work / "graph"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    # the graph run holds edges; laws and units come from the runs it read
    own = {o["artifact"] for o in graph.m.get("outputs", [])}      # an overlay graph holds its own laws and units
    for i in graph.m.get("inputs", []):
        if i.get("type") == "run" and i.get("artifact") in ("laws", "units") and i["artifact"] not in own:
            src = input_run(ctx, i["run_id"])
            p = inside(src, i["file"])
            if not p.is_file() or runs.sha256_file(p) != i["sha256"]:
                return DIFFERS, "an input of the graph is not the one it read", [f"{i['file']} of {src.id}"]
            executor.place(p, work / remote._safe_rel(i["file"]), copy=True)
    for _, p in output_files(graph):
        executor.place(p, work / p.relative_to(graph.root), copy=True)
    missing = [n for n in ("laws.jsonl", "units.jsonl", "edges.jsonl") if not (work / n).is_file()]
    if missing:
        raise Skip(f"the graph run and its inputs have no {', '.join(missing)}")
    ours = ctx.dest / "verify_refs"
    ctx.say(f"running verify_refs here on {graph.id}")
    run_script(ctx, [sys.executable, str(repo_root() / "scripts" / "verify_refs.py"), "--graph", str(work), "--cache", str(cache),
                     "--to", str(ours), "--seed", str(seed), "--workers", str(ctx.workers), "--no-tui"], "verify_refs")
    problems, same = compare_dirs(inside(theirs, "tool"), ours, ignore=("manifest.json",))     # its own, with dates
    status, note, problems = result(problems, f"{len(same)} result file(s) equal")
    if problems:
        note += " (the law.go.kr cache here may hold other answers than the host's)"
    return status, f"against {theirs.id}: {note}", problems


# ---------- Lean ----------

def check_lean_regenerate(ctx: Context):
    """The sym stage writes <group>.json and <group>.lean; the Lean is generated again here from the JSON."""
    from lawlean.lean.symir import SymError, to_lean
    docs = [(rel, p) for rel, p in output_files(ctx.run)
            if p.suffix == ".json" and p.parent.name == "lean" and p.with_suffix(".lean").is_file()]
    if not docs:
        raise Skip("this run has no sym document beside its Lean files")
    out = ctx.dest / "lean"
    out.mkdir(exist_ok=True)
    problems = []
    for rel, p in docs:
        theirs = p.with_suffix(".lean")
        name = rel[:-5] + ".lean"
        try:
            text, _ = to_lean(load_json(p), allow_dangling=True, autofix=True)
        except (SymError, KeyError, TypeError, ValueError, AttributeError) as e:
            problems.append(f"{name}: not generated again: {e}"[:200])
            continue
        text = text.replace("namespace Lawlean.Sym.", "namespace Lawlean.SymRun.").replace("end Lawlean.Sym.", "end Lawlean.SymRun.")
        mine = out / theirs.name
        mine.write_text(text, encoding="utf-8")
        if _same_content(theirs, mine):
            ctx.regenerated[name] = mine
        else:
            problems.append(f"{name}: differs from the Lean generated here")
    return result(problems, f"{len(docs)} file(s) equal")


def lean_refusal(text: str) -> str:
    m = FORBIDDEN_LEAN.search(text) or LEAN_IMPORT.search(text)
    return f"contains `{m.group(0).strip()}`" if m else ""


def check_lean_build(ctx: Context):
    pulled = [rel for rel, p in output_files(ctx.run) if p.suffix == ".lean"]
    if not pulled:
        raise Skip("this run has no Lean file")
    if not ctx.lean_build:
        raise Skip(f"{len(pulled)} Lean file(s) not compiled: compiling a file from another computer can run code; "
                   "pass --lean-build to compile them")
    lean_dir = repo_root() / "lean"
    if not shutil.which("lake"):
        raise Skip("lake is not on PATH")
    targets, refused = [], []
    for rel in pulled:
        mine = ctx.regenerated.get(rel)
        if mine is None:
            refused.append(f"{rel}: not the file this checkout generates from the run's data")
            continue
        why = lean_refusal(mine.read_text(encoding="utf-8"))
        if why:
            refused.append(f"{rel}: {why}")
        else:
            targets.append((rel, mine))
    if not targets:
        raise Skip(f"none of the {len(pulled)} Lean file(s) may be compiled: " + "; ".join(refused[:3]))
    imports = sorted({m for _, p in targets for m in re.findall(r"^import (Lawlean[\w.]*)", p.read_text(encoding="utf-8"), re.M)})
    ctx.say("lake build " + " ".join(imports))
    run_script_in(ctx, ["lake", "build", *imports], lean_dir, "lean_build")
    problems = []
    for n, (rel, p) in enumerate(targets, 1):
        ctx.say(f"compiling {rel} ({n}/{len(targets)})")
        r = subprocess.run(["lake", "env", "lean", str(p.resolve())], cwd=lean_dir, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=900)
        if r.returncode:
            problems.append(f"{rel}: does not compile: " + " ".join((r.stdout + r.stderr).split())[:200])
    if problems:
        return DIFFERS, f"{len(problems)} of {len(targets)} file(s) do not compile", problems + refused
    if refused:
        return NOT_RUN, f"{len(targets)} file(s) compile; {len(refused)} file(s) were not compiled", refused
    return ok(f"{len(targets)} file(s) compile")


def run_script_in(ctx: Context, argv: list[str], cwd: Path, name: str) -> None:
    with (ctx.dest / "logs" / f"{name}.log").open("ab") as fh:
        code = subprocess.run(argv, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode
    if code:
        raise Skip(f"`{argv[0]} {argv[1]}` failed here with exit code {code} (logs/{name}.log)")


FUNCS = {"manifest": check_manifest, "outputs": check_outputs, "parse": check_parse, "schema": check_schema,
         "export": check_export, "corpus_pins": check_corpus_pins, "code_commit": check_code_commit,
         "verify_refs": check_verify_refs, "recheck": check_recheck, "lean_regenerate": check_lean_regenerate,
         "lean_build": check_lean_build}


# ---------- the validation run ----------

class Screen:
    """The dashboard of a terminal (platform/tui.py), else plain lines on standard error."""

    def __init__(self, run_dir: Path, plain: bool, quiet: bool):
        from lawlean.platform import tui
        self.quiet, self.dash, self.done, self.ok, self.failed = quiet, None, 0, 0, 0
        self.saved = os.environ.get(progress.ENV)
        if not plain:
            client = SimpleNamespace(model="", backend="", snapshot=lambda: [])
            dash = tui.start("validate", len(CHECKS), client, sub=str(run_dir), unit="check")
            self.dash = None if isinstance(dash, tui.Null) else dash
        self.live = bool(self.dash and self.dash.active)

    def say(self, text: str) -> None:
        if self.dash:
            self.dash.update(note=text)
        if self.live:
            self.dash.log(text)
        elif not self.quiet:
            print(text, file=sys.stderr, flush=True)

    def checked(self, c: Check) -> None:
        self.done += 1
        self.ok += c.status == OK
        self.failed += c.status == DIFFERS
        if self.dash:
            self.dash.update(done=self.done, ok=self.ok, fail=self.failed)
        self.say(line(c))

    def stop(self) -> None:
        if self.dash:
            self.dash.stop()
        if self.saved is None:
            os.environ.pop(progress.ENV, None)


def line(c: Check) -> str:
    return f"{c.status:8}{c.id:16}{c.note}"


def pulled_run(cfg: Config, run_id: str) -> runs.Run:
    r = runs.read(cfg.out / "runs" / run_id / "manifest.json", cfg.workspace) if remote.RUN_ID.fullmatch(run_id) else None
    if r is None or not r.m.get("pulled"):
        raise executor.StageError(f"{run_id} is not a pulled run here; give --host ALIAS to pull it")
    if not r.m["pulled"].get("complete"):
        raise executor.StageError(f"the pull of {run_id} is incomplete; give --host ALIAS to finish it")
    return r


def fetch(cfg: Config, rem, run_id: str, say) -> Check:
    """Pull the run. A copy whose checksum differs from the manifest is a finding; any other failure stops the command."""
    try:
        done = remote.pull_run(cfg, rem, run_id, say=say)
    except remote.RemoteError as e:
        if "does not match the checksum" not in str(e):
            raise
        return Check("pull", DIFFERS, "the copy does not match the manifest", [str(e)])
    return Check("pull", OK, f"{done['files']} files, {done['bytes']} bytes from {done['profile']}")


def _recordable(o: dict) -> bool:
    """An output entry of the host that can be written into the inputs of a manifest of this computer."""
    try:
        remote._safe_rel(str(o["path"]).rstrip("/"))
        return bool(re.fullmatch(r"[0-9a-f]{64}", o["sha256"]) and re.fullmatch(r"[a-z][a-z0-9_]*", o["artifact"]))
    except (remote.RemoteError, KeyError, TypeError):
        return False


def create_run(cfg: Config, target: runs.Run, argv: list[str], lean_build: bool) -> runs.Run:
    """The validation run; its inputs are the manifest and the outputs of the pulled run."""
    mpath = target.dir / "manifest.json"
    inputs = [{"type": "run", "run_id": target.id, "file": "manifest.json", "sha256": runs.sha256_file(mpath),
               "artifact": "manifest"}]
    inputs += [{"type": "run", "run_id": target.id, "file": o["path"], "sha256": o["sha256"], "artifact": o["artifact"]}
               for o in target.m.get("outputs", []) if _recordable(o)]     # the others are reported by `manifest`
    here = pins.pinned()
    used = [{"name": p["name"], "commit": here[p["name"]]} for p in (target.m.get("corpus") or {}).get("pins", [])
            if p.get("name") in here]
    profile = (target.m.get("pulled") or {}).get("profile", "remote")
    return runs.create(cfg.out, STAGE, 1, inputs=inputs, parent_runs=[target.id], code=runs.code_info(),
                       corpus={"lock_sha256": pins.lock_sha256(), "pins": used}, command=["lawlean-cli", "validate", *argv],
                       params={"run": target.id, "profile": profile, "lean_build": lean_build},
                       note=f"{runs.NO_ADOPT} validation of run {target.id} from {profile}")


def report_md(doc: dict) -> str:
    out = [f"# Validation of {doc['run']}", "", f"Host profile: {doc['profile']}. Run status on the host: {doc['run_status']}.",
           "`not_run` checks were not made; they are not passes.", "", "| check | status | note |", "|---|---|---|"]
    out += [f"| {c['id']} | {c['status']} | {c['note'].replace('|', '/')} |" for c in doc["checks"]]
    for c in doc["checks"]:
        if c["details"]:
            out += ["", f"## {c['id']}", ""] + [f"- {d}" for d in c["details"]]
            if c["n_details"] > len(c["details"]):
                out.append(f"- … {c['n_details'] - len(c['details'])} more")
    return "\n".join(out) + "\n"


def validate(cfg: Config, run_id: str, rem=None, *, lean_build: bool = False, workers: int = 4, plain: bool = False,
             quiet: bool = False, argv: list[str] | None = None) -> dict:
    """Validate run ``run_id`` (pulled from ``rem`` when given, else the pulled copy already here). Returns the report,
    with ``validation_run``."""
    first = None
    if rem is not None:
        first = fetch(cfg, rem, run_id, say=(lambda t: None) if quiet else lambda t: print(t, file=sys.stderr))
        target = runs.read(cfg.out / "runs" / run_id / "manifest.json", cfg.workspace)
    else:
        target = pulled_run(cfg, run_id)
        first = Check("pull", NOT_RUN, "no --host: the copy already here is validated, nothing was fetched again")
    run = create_run(cfg, target, argv or [run_id], lean_build)
    lock = runs.Lock(run.dir / ".lock")
    lock.acquire()
    screen = None
    try:
        run.set_status("running")
        screen = Screen(run.dir, plain, quiet)
        ctx = Context(cfg, target, run.dir, rem, lean_build, workers, screen.say)
        checks = [first]
        screen.checked(first)
        for cid in CHECKS[1:]:
            screen.say(f"checking {cid}")
            c = Check(cid)
            try:
                c.status, c.note, c.details = FUNCS[cid](ctx)
            except Skip as e:
                c.note = str(e)
            except Exception as e:  # noqa: BLE001  (bad data from the host must end as a line of the report, not a crash)
                c.note = f"the check itself failed: {type(e).__name__}: {e}"[:300]
            checks.append(c)
            screen.checked(c)
        screen.stop()
        summary = Counter(c.status for c in checks)
        doc = {"schema": SCHEMA, "run": run_id, "profile": run.m["params"]["profile"], "run_status": target.status,
               "validation_run": run.id, "summary": {s: summary.get(s, 0) for s in (OK, DIFFERS, NOT_RUN)},
               "checks": [c.doc() for c in checks]}
        runs.atomic_write(run.dir / "report.json", runs.dumps(doc))
        runs.atomic_write(run.dir / "report.md", report_md(doc))
        shutil.rmtree(run.dir / "work", ignore_errors=True)          # this run's own copies
        run.m["outputs"] = [runs.describe(run.dir / n, n, "validation_report") for n in ("report.json", "report.md")]
        run.m["counts"] = {"total": len(checks), "ok": summary.get(OK, 0), "failed": summary.get(DIFFERS, 0),
                           "skipped": summary.get(NOT_RUN, 0)}
        run.set_status("succeeded")
        return doc
    except KeyboardInterrupt:
        run.set_status("interrupted")
        raise
    except Exception as e:
        run.set_status("failed", {"message": f"{type(e).__name__}: {e}"[:2000]})
        raise
    finally:
        if screen:
            screen.stop()
        lock.release()
