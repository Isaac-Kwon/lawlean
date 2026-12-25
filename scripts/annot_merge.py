#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Merge labels written for annotation packets (docs/contracts/annot.md). No model is called.

  python scripts/annot_merge.py --packets RUN --labels DIR [--packets RUN --labels DIR] [--store RUN] [--model NAME]

Each --packets is an annot_packets run (its key.jsonl is read); each --labels a directory of <packet>.labels.jsonl and
<packet>.meta.json. Writes records.jsonl (the store plus the new records: a store that later stages can read),
merge.json, merge.md (kappa per codebook, same-model and cross-model apart, tiers, control drift alarm, minimal pairs),
disagreements.jsonl (cross-model differences without adjudication) and rejected.jsonl. The exit status is 2 when a
control alarm is raised. Without --out-dir a run is made under out/runs with a manifest.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import cli, merge, store                      # noqa: E402
from lawlean.annot.view import View                              # noqa: E402
from lawlean.platform import atomicio                            # noqa: E402
from lawlean.quality import runio                                # noqa: E402

STAGE = "annot_merge"


def directory(ws: Path, value: str) -> Path:
    for p in (Path(value), ws / "out" / "runs" / value):
        if p.is_dir():
            return p.resolve()
    raise SystemExit(f"directory not found: {value}")


def main(argv: list[str] | None = None) -> int:
    cli.utf8_streams()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_common(ap)
    ap.add_argument("--packets", action="append", default=[], help="an annot_packets run (repeatable)")
    ap.add_argument("--labels", action="append", default=[], help="a directory of label files (repeatable)")
    ap.add_argument("--model", help="model of label files that have no meta file")
    ap.add_argument("--control-min", type=float, default=0.9, help="control accuracy below which the drift alarm is raised")
    a = ap.parse_args(argv)
    if not a.packets or not a.labels:
        ap.error("give --packets and --labels")
    ws = runio.workspace().resolve()
    path = cli.store_path(ws, a.store)
    with View("Annotation merge", a.plain) as view:
        view.say("read the store, the keys and the labels")
        records = list(store.read_records(path))
        inputs = {path / store.RECORDS if path.is_dir() else path}
        keys, answers, problems = [], [], []
        for value in a.packets:
            p = directory(ws, value) / "key.jsonl"
            keys += merge.read_jsonl(p)
            inputs.add(p)
        for n, value in enumerate(a.labels, 1):
            got, bad, files = merge.read_labels(directory(ws, value), a.model)
            answers += got
            problems += bad
            inputs |= set(files)
            view.step("read labels", n, len(a.labels), answers=len(answers))
        params = {"command": cli.command("annot_merge.py", argv), "store": path.name, "packets": list(a.packets),
                  "labels": list(a.labels), "control_min": a.control_min}
        with cli.output(ws, STAGE, a.out_dir, params, inputs) as out:
            def file_of(p: Path) -> str:
                p = p.resolve()
                return p.relative_to(ws).as_posix() if p.is_relative_to(ws) else p.as_posix()

            result = merge.merge(records, keys, answers, out.dir.name, a.control_min, file_of)
            result["rejected"] = problems + result["rejected"]
            result["summary"]["rejected"] = len(result["rejected"])
            view.say("validate and write")
            store.write_records(out.path(store.RECORDS), result["records"])
            atomicio.write_text(out.path("merge.json"), json.dumps(result["summary"], ensure_ascii=False, indent=1) + "\n")
            atomicio.write_text(out.path("merge.md"), merge.markdown(result["summary"]))
            atomicio.write_jsonl(out.path("disagreements.jsonl"), result["disagreements"])
            atomicio.write_jsonl(out.path("rejected.jsonl"), result["rejected"])
            out.counts = len(result["records"])
    print(out.dir)
    s = result["summary"]
    print(json.dumps({k: s[k] for k in ("answered", "missing", "rejected", "tiers", "control_alarm")}))
    return 2 if s["control_alarm"] else 0


if __name__ == "__main__":
    sys.exit(main())
