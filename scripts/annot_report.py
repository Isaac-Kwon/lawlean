#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Label shares of an annotation store, weighted by the sample of the label study (docs/contracts/annot.md). No model is called.

  python scripts/annot_report.py [--store RUN] [--out-dir DIR]

Writes report.json, report.md and shares.tsv: per codebook the sample share and the weighted share of every label with a
Wilson interval and the Kish effective n, split into in-force and future text and into body and supplementary provisions,
the tier counts and the agreement of the existing second labellings. Without --out-dir a run is made under out/runs with
a manifest. The study runs named by the records are only read.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import cli, report, study                     # noqa: E402
from lawlean.annot.view import View                              # noqa: E402
from lawlean.platform import atomicio                            # noqa: E402
from lawlean.quality import runio                                # noqa: E402

STAGE = "annot_report"


def main(argv: list[str] | None = None) -> int:
    cli.utf8_streams()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_common(ap)
    a = ap.parse_args(argv)
    ws = runio.workspace().resolve()
    path = cli.store_path(ws, a.store)
    with View("Annotation report", a.plain) as view:
        view.say("read the store and the study files")
        st = study.Study.open(ws, path)
        lines = st.lines()
        rep = report.build(st, lines, progress=lambda d, t: view.step("codebooks", d, t))
        params = {"command": cli.command("annot_report.py", argv), "store": path.name}
        with cli.output(ws, STAGE, a.out_dir, params, st.files) as out:
            atomicio.write_text(out.path("report.json"), json.dumps(rep, ensure_ascii=False, indent=1) + "\n")
            atomicio.write_text(out.path("report.md"), report.markdown(rep))
            atomicio.write_text(out.path("shares.tsv"), "\n".join(report.table(rep)) + "\n")
            out.counts = len(lines)
    print(out.dir)
    print(json.dumps({"owner_audited": rep["owner_audited"],
                      "frames": {c["codebook"]: c["frame"]["status"] for c in rep["classes"]}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
