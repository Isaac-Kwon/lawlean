#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""`lawlean-cli index build` as the stage index_build: the query catalog of the adopted runs."""
import argparse
import dataclasses
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lawlean.platform import catalog, config, progress  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace-out", required=True, type=Path, help="the out/ directory whose runs are read")
    ap.add_argument("--report", required=True, type=Path)
    ap.add_argument("--no-closure", action="store_true")
    a = ap.parse_args(argv)
    cfg = dataclasses.replace(config.load(), out=a.workspace_out)
    progress.phase("building the catalog", unit="step")

    def say(line: str) -> None:
        print(line, flush=True)
        progress.update(note=line, force=True)

    path = catalog.build(cfg, with_closure=not a.no_closure, say=say)
    con = catalog.connect(cfg)
    try:
        sources = con.execute("SELECT artifact, run_id FROM catalog_sources ORDER BY artifact").fetchall()
    finally:
        con.close()
    a.report.write_text(json.dumps({"catalog": path.name, "sources": dict(sources)}, indent=1) + "\n",
                        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
