#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Learn a decision list from an annotation store and report what it covers (docs/contracts/annot.md). No model is called.

  python scripts/annot_rules.py [--store RUN] [--sanction FILE] [--purity 0.95] [--min-n 30] [--seed N]

Writes rules.json (the rules with the store they were learned from), rules.md (per codebook: coverage, held-out
precision with its interval, candidates tried), residual.jsonl (lines no rule takes: they still need a labeller) and
split.tsv (the split of every line). Without --out-dir a run is made under out/runs with a manifest.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import cli, marks, rules, store, study         # noqa: E402
from lawlean.annot.view import View                              # noqa: E402
from lawlean.platform import atomicio                            # noqa: E402
from lawlean.quality import runio                                # noqa: E402

STAGE = "annot_rules"


def sanction_uids(path: Path) -> set[str]:
    """The `uid` of each line of a JSONL file: units or articles that a penalty provision cites as violated."""
    return {json.loads(x)["uid"] for x in path.read_text(encoding="utf-8").splitlines() if x.strip()}


def main(argv: list[str] | None = None) -> int:
    cli.utf8_streams()
    d = rules.Params()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_common(ap)
    ap.add_argument("--sanction", type=Path, help="JSONL of uids that a penalty provision cites (adds the sanction-link feature)")
    ap.add_argument("--purity", type=float, default=d.purity, help="purity a rule needs on the accept lines")
    ap.add_argument("--min-n", type=int, default=d.min_n, help="accept lines a rule needs")
    ap.add_argument("--max-terms", type=int, default=d.max_terms, help="features combined in one rule")
    ap.add_argument("--seed", type=int, default=d.seed, help="seed of the split")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="corpus parsing processes (1 = in this process)")
    a = ap.parse_args(argv)
    ws = runio.workspace().resolve()
    path = cli.store_path(ws, a.store)
    params = rules.Params(purity=a.purity, min_n=a.min_n, max_terms=a.max_terms, seed=a.seed)
    with View("Annotation rules", a.plain) as view:
        view.say("read the store and the study files")
        st = study.Study.open(ws, path)
        lines = st.lines()
        sentences, files = marks.Sentences.read(ws / "data" / "legalize-kr", [x.rec for x in lines if x.rec], a.workers,
                                                progress=lambda i, n: view.step("parse corpus", i, n))
        actors = ROOT / "vocab" / "actors.tsv"
        sanctioned = sanction_uids(a.sanction) if a.sanction else None
        view.say("features and split")
        rows, left = rules.examples(st, lines, sentences, rules.actors(actors), params, sanctioned)
        result = rules.learn_all(rows, params, progress=lambda i, n, b: view.step("learn", i, n))
        records = path / store.RECORDS if path.is_dir() else path
        learned_from = {"store": path.name, "records_sha256": runio.sha256(records), "actors_sha256": runio.sha256(actors),
                        "sanction_sha256": runio.sha256(a.sanction) if a.sanction else None,
                        "extraction_runs": sorted({r["lineage"]["extraction_run"] for r in st.records}),
                        "label_runs": sorted({r["lineage"]["source_run"] for r in st.records})}
        manifest = {"command": cli.command("annot_rules.py", argv), "store": path.name, "seed": a.seed, "purity": a.purity,
                    "min_n": a.min_n, "max_terms": a.max_terms}
        inputs = set(st.files) | set(files) | ({a.sanction.resolve()} if a.sanction else set())
        with cli.output(ws, STAGE, a.out_dir, manifest, inputs) as out:
            data = rules.data(result, params, learned_from, left)
            atomicio.write_text(out.path("rules.json"), json.dumps(data, ensure_ascii=False, indent=1) + "\n")
            atomicio.write_text(out.path("rules.md"), rules.markdown(data))
            split = {e.id: e for e in rows}
            atomicio.write_jsonl(out.path("residual.jsonl"),
                                 [{"record": i, "codebook": b, "uid": split[i].uid, "split": split[i].split}
                                  for b, r in result.items() for i in r["residual"]])
            atomicio.write_text(out.path("split.tsv"), "record\tsplit\n" + "".join(f"{e.id}\t{e.split}\n" for e in rows))
            out.counts = len(rows)
    print(out.dir)
    print(json.dumps({b: {"rules": len(r["rules"]), "coverage": round(r["coverage"]["share"], 4),
                          "test_precision": r["list_on_test"]["precision"], "residual": len(r["residual"])}
                      for b, r in result.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
