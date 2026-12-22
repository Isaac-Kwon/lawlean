#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recover Message Batch results from the Anthropic account. Owner-only tool: `list` and `fetch-all` need
ANTHROPIC_API_KEY. Results can be downloaded for 29 days after a batch was created.

  python scripts/batch_recover.py list [--since 2026-12-09] [--json]
  python scripts/batch_recover.py fetch-all [--since …] [--workers N]   # → out/runs/<id>-batch-recover-xxxx/batches/
  python scripts/batch_recover.py plan --out PIPELINE_OUT         # regenerate the plans only (no key)
  python scripts/batch_recover.py map --out PIPELINE_OUT [--recheck [--judge-workers N]]   # custom_id → article (no key)

fetch-all downloads N batches at a time (default 4). Ctrl-C: 1st = start no new download, 2nd = abort the running
ones; rerun to resume. It exits 1 if a batch failed, 130 if interrupted.
fetch-all and map work on the newest *-batch-recover run unless --run-dir or --new says otherwise.
map --from-run NAME reads the results of another run directory. Under the daemon this is the stage batch_map.
map writes <run>/recover_report.md and <run>/sym_run/<name>/ (plan.tsv, answers.jsonl, batch_state.json,
batches/); --recheck then validates each with 13_sym_run.py --recheck. --config FILE replaces the default run
list (haiku_laws, haiku_rest): a JSON list of {"name", "kinds", "exclude_kinds", "scope", "max_articles",
"seed_from"}.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.llmops import recheck as recheck_mod, recover, runs  # noqa: E402
from lawlean.platform import interrupt, log, progress  # noqa: E402

STAGE = "batch-recover"


def api():
    from lawlean.llm.claude import Claude
    return Claude()


def run_dir(a) -> Path:
    if a.run_dir:
        a.run_dir.mkdir(parents=True, exist_ok=True)
        return a.run_dir.resolve()
    return (not a.new and runs.latest_run_dir(a.runs, STAGE)) or runs.new_run_dir(a.runs, STAGE)


def configs(a) -> list:
    if not a.config:
        return recover.DEFAULT_CONFIGS
    return [recover.Config(**c) for c in json.loads(a.config.read_text(encoding="utf-8"))]


def check_pins(data: Path) -> None:
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "dev" / "check_pins.py"), "--data", str(data)])
    if r.returncode:
        sys.exit("corpus pins do not match; not regenerating the plan")


def cmd_list(a) -> None:
    bar = log.Bar(None, "listing batches", "batch")
    try:
        rows = recover.list_batches(api().client, a.since, tick=lambda: bar.update(1))
    finally:
        bar.close()
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    print("id\tcreated_at\tstatus\trequest_counts\tended_at\tresults_expire_at")
    for d in rows:
        counts = ",".join(f"{k}={v}" for k, v in d["request_counts"].items() if v)
        exp = "expired" if d["archived"] else d["results_expire_at"]
        print("\t".join((d["id"], d["created_at"], d["status"], counts, d["ended_at"], exp)))
    print(f"{len(rows)} batches", file=sys.stderr)


def cmd_fetch(a) -> None:
    c = api()
    rd = run_dir(a)
    intr = interrupt.Interrupt()
    previous = signal.getsignal(signal.SIGINT)

    def install() -> None:          # only once downloading starts: Ctrl-C while listing just raises
        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGINT, intr)

    try:
        stats = recover.fetch_all(c.client, c.download, rd, a.since, say=lambda m: log.say(1, m),
                                  workers=a.workers, intr=intr, on_start=install)
    finally:
        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGINT, previous)
    files = sorted((rd / "batches").glob("*.jsonl"))
    status = "interrupted" if stats["cancelled"] else "failed" if stats["failed"] else "ok"
    runs.write_manifest(rd, STAGE, params={"command": "fetch-all", "since": a.since, "workers": a.workers,
                                           "stats": stats},
                        inputs=[{"source": "Anthropic Message Batches API"}], outputs=files + [rd / "batches.json"],
                        status=status)
    print(f"{stats} → {rd}")
    interrupt.exit_if_abandoned(intr)
    if status != "ok":
        sys.exit(130 if status == "interrupted" else 1)


def inputs_of(out: Path) -> list[dict]:
    return [{"file": str(out / f), "sha256": runs.sha256(out / f)}
            for f in ("laws.jsonl", "edges.jsonl", "law_edges.csv", "law_nodes.csv")]


def cmd_plan(a) -> None:
    check_pins(a.data)
    rd = run_dir(a)
    sym = recover.sym_run_module()
    store = sym.Store(a.out)
    written = []
    for c in configs(a):
        plan = recover.make_plan(sym, store, a.out, c)
        text = recover.plan_text(plan)
        if recover.plan_text(recover.make_plan(sym, store, a.out, c)) != text:
            sys.exit(f"{c.name}: plan is not deterministic")
        p = rd / "plan" / f"{c.name}.tsv"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        written.append(p)
        print(f"{c.name}: {len(plan):,} articles, {len({r[1] for r in plan}):,} laws → {p}")
    runs.write_manifest(rd, STAGE, params={"command": "plan", "configs": [c.__dict__ for c in configs(a)]},
                        inputs=inputs_of(a.out), outputs=written)


def source_batches(a, rd: Path) -> Path:
    """The downloaded results to map: --from-run, else the run directory's own, else with --latest-source the
    newest batch-recover run that has some."""
    d = rd / "batches"
    if a.from_run:
        d = a.runs / a.from_run / "batches"
    elif a.latest_source and not any(d.glob("*.jsonl")):
        found = sorted(p for p in a.runs.glob(f"*-{STAGE}-????/batches") if any(p.glob("*.jsonl")))
        d = found[-1] if found else d
    if not any(d.glob("*.jsonl")):
        sys.exit(f"no batch results in {d}")
    print(f"batch results: {d}", flush=True)
    return d


def cut_partial_line(p: Path) -> None:
    """Drop a last line that a killed process did not finish."""
    if p.is_file():
        data = p.read_bytes()
        if data and not data.endswith(b"\n"):
            with p.open("r+b") as fh:
                fh.truncate(data.rfind(b"\n") + 1)


def cmd_map(a) -> None:
    if not a.pins_checked:
        check_pins(a.data)
    rd = run_dir(a)
    cfg = configs(a)
    marker = rd / "mapped.json"
    if a.resume and marker.is_file():          # the mapping is complete: keep it and the accepted rows
        saved = json.loads(marker.read_text(encoding="utf-8"))
        batch_dir = Path(saved["batches"])
        done = {name: rd / rel for name, rel in saved["runs"].items()}
        for od in done.values():
            cut_partial_line(od / "answers.jsonl")
    else:
        batch_dir = source_batches(a, rd)
        done = recover.recover(batch_dir, rd, a.out, cfg)
        marker.write_text(json.dumps({"batches": str(batch_dir), "runs": {
            name: od.relative_to(rd).as_posix() for name, od in done.items()}}), encoding="utf-8")
    failed = []
    if a.recheck:
        for c in cfg:                      # in config order: a seeded run needs the earlier one validated
            if c.name not in done:
                continue
            cmd = [sys.executable, str(ROOT / "scripts" / "13_sym_run.py"), "--out", str(a.out),
                   "--run-dir", str(done[c.name]), "--recheck", "--judge-workers", str(a.judge_workers), *c.flags()]
            seeds = [str(done[s].resolve()) for s in c.seed_from.split(",") if s in done]
            if seeds:
                cmd += ["--seed-from", ",".join(seeds)]
            progress.phase(f"{c.name}: loading")
            env = {**os.environ, "PYTHONUTF8": "1", progress.PHASE_ENV: c.name}
            if subprocess.run(cmd, env=env).returncode:
                failed.append(c.name)
                progress.error(f"{c.name}: recheck failed")
    batch_files = sorted(batch_dir.glob("*.jsonl"))
    outputs = [rd / "recover_report.md", rd / "mismatches.tsv"] + \
        [p for od in done.values() for p in (od / "plan.tsv", od / "answers.jsonl", od / "batch_state.json")]
    runs.write_manifest(rd, STAGE,
                        params={"command": "map", "recheck": a.recheck, "configs": [c.__dict__ for c in cfg]},
                        inputs=inputs_of(a.out) + [{"file": str(p), "sha256": runs.sha256(p)} for p in batch_files],
                        outputs=outputs, status="failed" if failed else "ok",
                        model=", ".join(sorted({m for od in done.values()
                                                for m in recheck_mod.recorded_models(od / "answers.jsonl")})))
    print((rd / "recover_report.md").read_text(encoding="utf-8").split("## Mismatches")[0])
    for name, od in done.items():
        print(f"{name}: {od}")
    if failed:
        sys.exit(f"recheck failed for {failed}")


def main(argv: list[str] | None = None) -> None:
    ws = runs.workspace()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--runs", type=Path, default=ws / "out" / "runs")
    common.add_argument("--run-dir", type=Path, help="use this run directory")
    common.add_argument("--new", action="store_true", help="start a new run directory")
    src = argparse.ArgumentParser(add_help=False)
    src.add_argument("--out", type=Path, required=True, help="outputs of stages 01–02 (laws.jsonl, edges.jsonl …)")
    src.add_argument("--data", type=Path, default=ws / "data")
    src.add_argument("--config", type=Path)

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("--since", default="", help="created at or after (ISO date or time)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_list)
    p = sub.add_parser("fetch-all", parents=[common])
    p.add_argument("--since", default="")
    p.add_argument("--workers", type=int, default=4, help="parallel downloads (default 4)")
    p.set_defaults(fn=cmd_fetch)
    sub.add_parser("plan", parents=[common, src]).set_defaults(fn=cmd_plan)
    p = sub.add_parser("map", parents=[common, src])
    p.add_argument("--recheck", action="store_true", help="validate with 13_sym_run.py --recheck")
    p.add_argument("--judge-workers", type=int, default=0, help="--recheck processes (0 = CPU count)")
    p.add_argument("--from-run", help="map the batches/ of this run directory under --runs")
    p.add_argument("--latest-source", action="store_true",
                   help="without --from-run or own batches: the newest batch-recover run that has results")
    p.add_argument("--resume", action="store_true", help="keep a finished mapping of the run directory")
    p.add_argument("--pins-checked", action="store_true", help="the caller has verified the corpus pins")
    p.set_defaults(fn=cmd_map)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
