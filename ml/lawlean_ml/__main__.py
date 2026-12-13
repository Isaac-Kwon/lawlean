# SPDX-License-Identifier: Apache-2.0
"""python -m lawlean_ml gate|groups|goldv2|triage|build|eval|score|baselines|leaderboard — see README.md."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from . import dataset, evaluate, load
from .bridge import ir_schema
from .triage import CHECKS

ROOT = Path(__file__).resolve().parents[1]


def jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def collect(a) -> tuple[dict[str, dict], Counter]:
    """Best example per article from a recovered run."""
    arts, schema = load.Articles(a.lawlean_out), ir_schema()
    best: dict[str, dict] = {}
    c: Counter = Counter()
    for answer, prov in load.answers(a.run, a.files, a.limit):
        c["answers"] += 1
        if answer is None:
            c["unparsed"] += 1
            continue
        uid = load.named_article(answer)
        found = arts.get(uid) if uid else None
        if not found:
            c["unmapped"] += 1
            continue
        try:
            ex = dataset.example(uid, *found, answer, prov, schema)
        except (KeyError, TypeError, AttributeError):
            c["malformed"] += 1
            continue
        c["mapped"] += 1
        if uid not in best or dataset.better(ex, best[uid]):
            best[uid] = ex
    return best, c


def summary(best: dict, c: Counter) -> dict:
    return {"counts": dict(c), "articles": len(best),
            "gate": dict(Counter(e["gate"]["gate"] for e in best.values())),
            "checks": {n: dict(Counter(e["gate"]["checks"][n]["status"] for e in best.values())) for n in CHECKS}}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="lawlean_ml", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("triage", "build"):
        p = sub.add_parser(name)
        p.add_argument("--run", type=Path, required=True, help="recovery run directory (only batches/ is read)")
        p.add_argument("--lawlean-out", type=Path, required=True, help="directory with laws.jsonl and parsed/")
        p.add_argument("--files", type=int, default=0, help="first N batch files (0 = all)")
        p.add_argument("--limit", type=int, default=0, help="at most N answers (0 = all)")
        if name == "build":
            p.add_argument("--to", type=Path, required=True, help="output directory, outside this repo")
    p = sub.add_parser("gate", help="coverage gate v2 and defect checks over a recovery run")
    p.add_argument("--run", type=Path, required=True, help="recovery run directory")
    p.add_argument("--name", default="haiku_laws", help="sym run inside <run>/sym_run")
    p.add_argument("--lawlean-out", type=Path, required=True, help="corpus the batches were built from")
    p.add_argument("--pin-laws", type=Path, required=True, help="laws.jsonl of the pinned corpus")
    p.add_argument("--to", type=Path, required=True, help="directory for the new run (out/runs)")
    p.add_argument("--jobs", type=int, default=0)
    p.add_argument("--laws", default="", help="only these law uids (comma separated)")
    p = sub.add_parser("groups", help="triage groups A/B/C from a gate run")
    p.add_argument("--gate-run", type=Path, required=True)
    p.add_argument("--to", type=Path, required=True, help="directory for the new run (out/runs)")
    p.add_argument("--holdout", type=Path, action="append", help='jsonl with a "law" field per row')
    p = sub.add_parser("goldv2", help="gold v2 selection, drafting requests and review sheet")
    p.add_argument("--corpus", type=Path, required=True, help="law corpus directory at the pin")
    p.add_argument("--admrule", type=Path, required=True)
    p.add_argument("--ordinance", type=Path, required=True)
    p.add_argument("--to", type=Path, required=True)
    p.add_argument("--pool", type=int, default=3000, help="documents sampled from admrule / ordinance")
    p = sub.add_parser("score", help="eval harness v2: score one predictions file")
    p.add_argument("predictions", type=Path)
    p.add_argument("--name", required=True)
    p.add_argument("--task", choices=("sym", "ir", "classify"), default="sym")
    p.add_argument("--lawlean-out", type=Path, required=True)
    p.add_argument("--to", type=Path, required=True)
    p.add_argument("--articles", type=Path, help="file with one article uid per line (default: gold articles)")
    p.add_argument("--set", dest="set_name", default="gold", help="name of the article set on the leaderboard")
    p.add_argument("--lean-dir", type=Path, help="built lawlean lean/ directory (compile rate)")
    p.add_argument("--jobs", type=int, default=8)
    p = sub.add_parser("baselines", help="score the stored gold baselines of lawlean")
    p.add_argument("--lawlean-out", type=Path, required=True)
    p.add_argument("--to", type=Path, required=True)
    p = sub.add_parser("leaderboard")
    p.add_argument("--runs", type=Path, required=True)
    p.add_argument("--to", type=Path, required=True)
    p = sub.add_parser("eval")
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--predictions", type=Path, required=True)
    p.add_argument("--lawlean-out", type=Path, required=True)
    a = ap.parse_args(argv)

    if a.cmd == "gate":
        from . import gate_run
        gate_run.main(a)
        return
    if a.cmd == "goldv2":
        from . import goldv2
        goldv2.main(a)
        return
    if a.cmd == "groups":
        from . import groups
        groups.main(a)
        return
    if a.cmd in ("score", "baselines", "leaderboard"):
        from . import scoring
        if a.cmd == "leaderboard":
            a.to.parent.mkdir(parents=True, exist_ok=True)
            a.to.write_text(scoring.leaderboard(a.runs), encoding="utf-8")
        elif a.cmd == "baselines":
            scoring.baselines(a.lawlean_out, a.to)
        else:
            keys = a.articles.read_text(encoding="utf-8").split() if a.articles else None
            res = scoring.score(a.predictions, a.task, a.lawlean_out, a.lean_dir, keys, a.jobs)
            run = scoring.write_score(a.to, a.name, a.task, a.predictions, res, a.set_name)
            print(json.dumps({"run": run.name, "scores": res}, ensure_ascii=False, indent=1))
        return
    if a.cmd == "eval":
        arts = load.Articles(a.lawlean_out)
        preds = {r["article"]: r.get("answer") for r in jsonl(a.predictions)}
        result = evaluate.evaluate(jsonl(a.reference), preds, arts.get)
    else:
        if a.cmd == "build" and a.to.resolve().is_relative_to(ROOT):
            sys.exit("datasets stay out of the repo: choose --to outside " + str(ROOT))
        best, c = collect(a)
        result = summary(best, c)
        if a.cmd == "build":
            a.to.mkdir(parents=True, exist_ok=True)
            names = {}
            for split in ("train", "dev", "test", "gold"):
                p = a.to / f"{split}.jsonl"
                rows = [best[k] for k in sorted(best) if best[k]["split"] == split and best[k]["gate"]["gate"] == "pass"]
                p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
                names[split] = {"file": p.name, "examples": len(rows), "sha256": load.sha256(p)}
            man = a.run / "manifest.json"
            (a.to / "dataset.json").write_text(json.dumps({
                "schema": dataset.SCHEMA, "ir_schema": ir_schema(), "trainable": False,
                "why_not_trainable": "IR schema not frozen", "run_id": a.run.name,
                "run_manifest_sha256": load.sha256(man) if man.is_file() else None,
                "params": {"files": a.files, "limit": a.limit}, "splits": names, "triage": result,
            }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
