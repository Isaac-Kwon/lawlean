#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Blind labelling packets from an annotation store (docs/contracts/annot.md). No model is called.

  python scripts/annot_packets.py [--store RUN] [--per-class 300] [--ablate 300] [--mutants 30] [--seed N]
  python scripts/annot_packets.py --adjudicate [FILE|RUN] [--store RUN]

The first form writes a seeded random agreement sample per codebook with known-answer controls (from consensus and owner
labels, when the store has any), a variant of part of the sample without the script hints and minimal pairs. The second
writes packets that show two differing labels with their reasons (FILE or RUN with disagreements.jsonl; without a value
the two labellings already in the store). Output: packets/<name>.jsonl with its guide packets/<name>.guide.md (definitions
and answer format: first to third label with probabilities) for the labellers, key.jsonl (never given to them),
guides.json and summary.json. Answers go to <name>.labels.jsonl and <name>.meta.json in a directory of their own, by
default answers/ in the run. Without --out-dir a run is made under out/runs with a manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import cli, marks, packets, packets_guide, study  # noqa: E402
from lawlean.annot.view import View                              # noqa: E402
from lawlean.platform import atomicio                            # noqa: E402
from lawlean.quality import runio                                # noqa: E402

STAGE = "annot_packets"
FROM_STORE = "store"


def disagreements_file(ws: Path, value: str) -> Path:
    for p in (Path(value), ws / "out" / "runs" / value):
        if p.is_dir():
            p = p / "disagreements.jsonl"
        if p.is_file():
            return p.resolve()
    raise SystemExit(f"disagreements not found: {value}")


def main(argv: list[str] | None = None) -> int:
    cli.utf8_streams()
    d = packets.Plan()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_common(ap)
    ap.add_argument("--adjudicate", nargs="?", const=FROM_STORE, help="build adjudication packets from a disagreements file or merge run (no value: the store's own two labellings)")
    ap.add_argument("--per-class", type=int, default=d.per_class, help="random sample lines per codebook")
    ap.add_argument("--packet-size", type=int, default=d.packet_size, help="lines per packet")
    ap.add_argument("--control-share", type=float, default=d.control_share, help="share of each packet that is a known-answer control")
    ap.add_argument("--ablate", type=int, default=d.ablate, help="sample lines repeated without the script hints, over all codebooks")
    ap.add_argument("--mutants", type=int, default=d.mutants, help="minimal pairs per codebook (ending or bearer swapped)")
    ap.add_argument("--seed", type=int, default=d.seed, help="seed of the sample")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="corpus parsing processes (1 = in this process)")
    ap.add_argument("--replaces", help="run id of an earlier packet run this one replaces (recorded in the manifest)")
    a = ap.parse_args(argv)
    if not 0 <= a.control_share < 1:
        raise SystemExit("--control-share must be in [0, 1)")
    ws = runio.workspace().resolve()
    path = cli.store_path(ws, a.store)
    plan = packets.Plan(per_class=a.per_class, packet_size=a.packet_size, control_share=a.control_share,
                        ablate=a.ablate, mutants=a.mutants, seed=a.seed)
    with View("Annotation packets", a.plain) as view:
        view.say("read the store and the study files")
        st = study.Study.open(ws, path)
        lines = st.lines()
        sentences, files = marks.Sentences.read(ws / "data" / "legalize-kr", [x.rec for x in lines if x.rec], a.workers,
                                                progress=lambda i, n: view.step("parse corpus", i, n))
        view.say("build packets")
        extra: list[Path] = []
        if a.adjudicate:
            if a.adjudicate == FROM_STORE:
                rows = packets.store_disagreements(st)
            else:
                src = disagreements_file(ws, a.adjudicate)
                extra.append(src)
                rows = [json.loads(x) for x in src.read_text(encoding="utf-8").splitlines() if x.strip()]
            out_packets, keys, summary = packets.build_adjudication(lines, rows, sentences, plan)
        else:
            out_packets, keys, summary = packets.build(lines, sentences, plan)
        books = packets.guides(lines)
        sources = {}
        for book in sorted({k["codebook"] for k in keys}):
            sources[book] = packets_guide.read_sources(books[book]["guides"], [ROOT, ws])
            extra += [p for p, _ in sources[book]]
        book_of = {k["file"]: k["codebook"] for k in keys}
        compose = packets_guide.adjudication_guide if a.adjudicate else packets_guide.guide
        params = {"command": cli.command("annot_packets.py", argv), "store": path.name, "seed": a.seed,
                  "adjudicate": a.adjudicate or "", "per_class": a.per_class, "ablate": a.ablate, "mutants": a.mutants,
                  "control_share": a.control_share, "packet_size": a.packet_size, "replaces": a.replaces or ""}
        with cli.output(ws, STAGE, a.out_dir, params, set(st.files) | set(files) | set(extra)) as out:
            files_of = {}
            for n, (name, rows) in enumerate(sorted(out_packets.items()), 1):
                atomicio.write_jsonl(out.path(f"packets/{name}.jsonl"), rows)
                guide = out.path(f"packets/{name}.guide.md")
                atomicio.write_text(guide, compose(name, book_of[name], sources[book_of[name]]))
                files_of[name] = {"codebook": book_of[name], "items": len(rows),
                                  "guide_sha256": hashlib.sha256(guide.read_bytes()).hexdigest()}
                view.step("write packets", n, len(out_packets))
            atomicio.write_jsonl(out.path("key.jsonl"), keys)
            atomicio.write_text(out.path("guides.json"), json.dumps(
                {"answer": packets.ANSWER_FORMAT, "codebooks": books}, ensure_ascii=False, indent=1) + "\n")
            atomicio.write_text(out.path("summary.json"), json.dumps(
                {"schema": "lawlean.annot-packets/v1", "seed": a.seed, "items": len(keys), "packets": len(out_packets),
                 "codebooks": summary,
                 "answers": {"labels": "answers/<packet>.labels.jsonl", "meta": "answers/<packet>.meta.json",
                             "format": packets.ANSWER_FORMAT}, "files": files_of}, ensure_ascii=False, indent=1) + "\n")
            out.counts = len(keys)
    print(out.dir)
    print(json.dumps({"items": len(keys), "packets": len(out_packets), "codebooks": summary}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
