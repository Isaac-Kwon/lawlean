# SPDX-License-Identifier: Apache-2.0
"""Ladder runner (PLAN B2.3): nemotron small sample → Claude Haiku sync sample → Haiku Message Batch.

  python -m lawlean.llmops.ladder --out PIPELINE_OUT --dry-run          # request dumps only, no network, no key
  python -m lawlean.llmops.ladder --out PIPELINE_OUT --nemotron-backend openrouter --nemotron-model SLUG
  python -m lawlean.llmops.ladder --out PIPELINE_OUT --run-dir RUN --submit-batch      # after the gates passed

Every step runs scripts/13_sym_run.py on an evenly spaced sample of the plan and then a gate:
  validation  accepted articles (parsed and emitted by symir) / sampled articles
  grounding   grounded terms / terms of the accepted answers (lawlean.quality.grounding)
A step starts only when every earlier step passed (or was skipped with --skip). The batch step costs money and is
submitted only with --submit-batch. State: RUN/ladder.json; passed steps are not repeated (--redo STEP).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from lawlean.llmops import recover, runs

STAGE = "ladder"
STEPS = ("nemotron", "haiku-sync", "batch")
SIZES = {"nemotron": 10, "haiku-sync": 30, "batch": 500}
GATES = {"nemotron": (0.5, 0.8), "haiku-sync": (0.8, 0.9), "batch": (0.8, 0.9)}    # (validation, grounding)


def sample(plan: list, n: int) -> list:
    """n rows spread evenly over the plan (all of it when n is 0 or larger). Deterministic."""
    if not n or n >= len(plan):
        return list(plan)
    return [plan[i * len(plan) // n] for i in range(n)]


def step_command(step: str, a, step_dir: Path, plan_file: Path) -> list[str]:
    cmd = [sys.executable, str(runs.ROOT / "scripts" / "13_sym_run.py"), "--out", str(a.out),
           "--run-dir", str(step_dir), "--plan-file", str(plan_file)]
    if a.per_law:
        cmd.append("--per-law")
    if a.candidates:
        cmd.append("--candidates")
    if step == "nemotron":
        cmd += ["--backend", a.nemotron_backend, "--model", a.nemotron_model or "<nemotron-model>", "--workers", "1"]
        if a.nemotron_host:
            cmd += ["--host", a.nemotron_host]
    else:
        cmd += ["--backend", "anthropic", "--model", a.haiku_model]
        if step == "haiku-sync":
            cmd += ["--sync", "--workers", "1"]
        elif a.budget_usd:
            cmd += ["--budget-usd", str(a.budget_usd)]
    return cmd


def measure(step_dir: Path, out: Path, keys: list[str]) -> dict:
    """Validation and grounding rate of one step over its sampled articles."""
    from lawlean.quality import grounding
    accepted = {}
    p = step_dir / "answers.jsonl"
    if p.exists():
        for ln in p.open(encoding="utf-8"):
            r = json.loads(ln)
            if r.get("ok") and r["key"] in keys:
                accepted[r["key"]] = r
    gate_dir = step_dir / "gate"
    gate_dir.mkdir(parents=True, exist_ok=True)
    (gate_dir / "answers.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in accepted.values()), encoding="utf-8")
    found, st = grounding.run_check(gate_dir, out) if accepted else ([], {})
    (gate_dir / "ungrounded.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found), encoding="utf-8")
    terms = st.get("terms", 0)
    return {"sampled": len(keys), "accepted": len(accepted), "validation": len(accepted) / max(1, len(keys)),
            "terms": terms, "ungrounded": len(found), "grounding": 1 - len(found) / terms if terms else 0.0}


def judge(m: dict, min_validation: float, min_grounding: float) -> str:
    return "passed" if m["validation"] >= min_validation and m["grounding"] >= min_grounding else "failed"


def archive(rd: Path, step: str) -> None:
    """--redo: move the step's output aside (13_sym_run would skip every article that already has an answer)."""
    step_dir = rd / "sym_run" / step
    if not step_dir.exists():
        return
    bs = step_dir / "batch_state.json"
    if bs.exists() and any(not r.get("collected") for r in json.loads(bs.read_text(encoding="utf-8"))["rounds"]):
        raise SystemExit(f"{step}: a submitted batch is not collected yet; run without --redo {step} first")
    n = 1
    while (dst := rd / "redone" / f"{step}-{n}").exists():
        n += 1
    dst.parent.mkdir(parents=True, exist_ok=True)
    step_dir.rename(dst)


def run_ladder(a, rd: Path, plan: list, execute=None, say=print) -> dict:
    """execute(cmd) → return code (tests replace it). Returns the state written to rd/ladder.json."""
    execute = execute or (lambda cmd: subprocess.run(cmd, env={**os.environ, "PYTHONUTF8": "1"}).returncode)
    sp = rd / "ladder.json"
    state = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {"steps": {}}
    for step in STEPS:
        prev = state["steps"].get(step, {})
        if step in a.skip:
            state["steps"][step] = {"status": "skipped"}
            continue
        if prev.get("status") == "passed" and step not in a.redo and not a.dry_run:
            say(f"{step}: passed earlier")
            continue
        rows = sample(plan, getattr(a, step.split("-")[0] + "_n"))
        plan_file = rd / "samples" / f"{step}.tsv"
        plan_file.parent.mkdir(parents=True, exist_ok=True)
        plan_file.write_text(recover.plan_text(rows), encoding="utf-8", newline="\n")
        if a.dry_run:
            dump = rd / "dry" / f"{step}.jsonl"
            cmd = step_command(step, a, rd / "dry" / step, plan_file) + ["--dump-requests", str(dump)]
            if execute(cmd):
                raise SystemExit(f"{step}: dry run failed")
            continue
        cmd = step_command(step, a, rd / "sym_run" / step, plan_file)
        if step == "nemotron" and not a.nemotron_model:
            say("nemotron: --nemotron-model is required (or --skip nemotron)")
            state["steps"][step] = {"status": "waiting"}
            break
        if step == "batch" and not a.submit_batch:
            say(f"batch: ready, not submitted. Add --submit-batch --run-dir {rd}, or run:\n  "
                + subprocess.list2cmdline(cmd))
            state["steps"][step] = {"status": "waiting", "command": cmd}
            break
        if step in a.redo:
            archive(rd, step)
        code = execute(cmd)
        gate = GATES[step]
        gate = (a.min_validation if a.min_validation is not None else gate[0],
                a.min_grounding if a.min_grounding is not None else gate[1])
        m = measure(rd / "sym_run" / step, a.out, [r[0] for r in rows])
        status = "error" if code else judge(m, *gate)
        state["steps"][step] = {"status": status, "exit": code, "gate": list(gate), "command": cmd, **m}
        sp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        say(f"{step}: {status}: validation {m['validation']:.2f} (min {gate[0]}), "
            f"grounding {m['grounding']:.2f} (min {gate[1]})")
        if status != "passed":
            break
    if not a.dry_run:
        sp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    return state


def parser() -> argparse.ArgumentParser:
    ws = runs.workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True, help="outputs of stages 01–02")
    ap.add_argument("--data", type=Path, default=ws / "data")
    ap.add_argument("--runs", type=Path, default=ws / "out" / "runs")
    ap.add_argument("--run-dir", type=Path, help="continue this ladder run")
    ap.add_argument("--plan-file", type=Path, help="sample from this plan.tsv instead of building one")
    ap.add_argument("--kinds", default="법률,헌법")
    for step in STEPS:
        ap.add_argument(f"--{step.split('-')[0]}-n", type=int, default=SIZES[step],
                        help=f"articles of the {step} step (0 = whole plan)")
    ap.add_argument("--nemotron-backend", choices=["ollama", "openai", "openrouter"], default="openrouter")
    ap.add_argument("--nemotron-model", default="")
    ap.add_argument("--nemotron-host", default="")
    ap.add_argument("--haiku-model", default="claude-haiku-5-5")
    ap.add_argument("--budget-usd", type=float, default=0)
    ap.add_argument("--per-law", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--candidates", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--min-validation", type=float, help="override every step's gate")
    ap.add_argument("--min-grounding", type=float)
    ap.add_argument("--skip", action="append", default=[], choices=STEPS)
    ap.add_argument("--redo", action="append", default=[], choices=STEPS)
    ap.add_argument("--submit-batch", action="store_true", help="really submit the batch step")
    ap.add_argument("--dry-run", action="store_true", help="write every step's first requests; no network")
    return ap


def main(argv: list[str] | None = None) -> None:
    a = parser().parse_args(argv)
    if (a.data / "legalize-kr").is_dir():
        check = runs.ROOT / "scripts" / "dev" / "check_pins.py"
        if subprocess.run([sys.executable, str(check), "--data", str(a.data)]).returncode:
            sys.exit("corpus pins do not match")
    if a.run_dir:
        a.run_dir.mkdir(parents=True, exist_ok=True)
        rd = a.run_dir.resolve()
    else:
        rd = runs.new_run_dir(a.runs, STAGE)
    if a.plan_file:
        plan = [tuple(ln.rstrip("\n").split("\t")) for ln in a.plan_file.open(encoding="utf-8")][1:]
    else:
        sym = recover.sym_run_module()
        plan = recover.make_plan(sym, sym.Store(a.out), a.out, recover.Config("ladder", kinds=a.kinds))
    state = run_ladder(a, rd, plan)
    models = f"{a.nemotron_model or '-'}, {a.haiku_model}"
    outputs = sorted((rd / "samples").glob("*.tsv")) + sorted((rd / "dry").glob("*.jsonl")) + \
        [p for p in [rd / "ladder.json"] if p.exists()]
    status = "failed" if any(s["status"] in ("failed", "error") for s in state["steps"].values()) else "ok"
    prompts = [runs.ROOT / "prompts" / n for n in ("system_base.md", "task_sym.md", "task_sym_candidates.md")]
    runs.write_manifest(rd, STAGE, model=models, status=status, outputs=outputs,
                        params={k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()},
                        inputs=[{"file": str(p), "sha256": runs.sha256(p)} for p in prompts + [a.out / "laws.jsonl"]])
    print(f"ladder run → {rd}")


if __name__ == "__main__":
    main()
