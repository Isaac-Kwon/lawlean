#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare the per-law interpretation outputs of all producers for the public data repository (lane DX).

  python scripts/interp_export.py measure [RUNS_ROOT] [--out DIR] [--json] [--plain]
  python scripts/interp_export.py index   [RUNS_ROOT] [--out DIR] [--plain]

measure  sizes the in-scope output per producer track (harness, batch, haiku, free) and stage, raw and deduplicated by
         sha256 within a track, lists the largest files, the files over 50 MB and the files an export would split by law
         (GitHub refuses files over 100 MB). Writes no export; its report is a run (data_measure).
index    the stage index per law and track (stages.json: stage, run id, producer, model, date, sha256 and size of each file,
         counts, diff stats against the previous stage), the runs referenced by id and sha256 only, and the runs the map
         cannot place. Writes no blobs (data_index run).
RUNS_ROOT defaults to out/runs of the workspace. The stage-to-track mapping is lawlean/interp_export/stage_map.json.
Layout: docs/interp-export.md.
Progress: a live table on a terminal, one line per run otherwise (--plain / --no-tui).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.codes import tui                                          # noqa: E402
from lawlean.interp_export import index as idx, measure as ms, scan    # noqa: E402
from lawlean.interp_export.stagemap import MAP_FILE, StageMap          # noqa: E402
from lawlean.platform import atomicio, runs                            # noqa: E402
from lawlean.quality import runio                                      # noqa: E402
from lawlean.quality.stagerun import stage_run                         # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, helptext in (("measure", "size the in-scope output per producer and stage (writes no export)"),
                           ("index", "write the stage indexes per law and track (no blobs)")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("runs_root", nargs="?", type=Path, help="directory of run directories (default: out/runs of the workspace)")
        p.add_argument("--map", type=Path, default=None, help="stage map file (default: the one in the package)")
        p.add_argument("--out", type=Path, help="write the outputs here instead of a new run directory")
        p.add_argument("--plain", "--no-tui", action="store_true", help="plain status lines instead of the live table")
        if name == "measure":
            p.add_argument("--json", action="store_true", help="print the report as JSON instead of text")
            p.add_argument("--top", type=int, default=ms.TOP, help="how many largest files to list")
    return ap


def _jdump(doc) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def _add_file_key(run_dir: Path) -> None:
    """Outputs of the run library carry `path`; the export runs also name each output by `file` (with its sha256)."""
    mp = run_dir / "manifest.json"
    m = json.loads(mp.read_text(encoding="utf-8"))
    for o in m.get("outputs", []):
        o.setdefault("file", o["path"])
    atomicio.write_text(mp, _jdump(m))


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    ws = runio.workspace()
    root = (a.runs_root or ws / "out" / "runs").resolve()
    if not root.is_dir():
        print(f"runs root not found: {root}", file=sys.stderr)
        return 2
    smap = StageMap.load(a.map)
    status = tui.Status(f"interp_export {a.cmd}", ["runs"], plain=a.plain)
    recs = scan.scan(root, smap, lambda name, i, n: status.set("runs", i, n, name))
    stage = "data_measure" if a.cmd == "measure" else "data_index"
    rep = ms.measure(recs, smap, getattr(a, "top", ms.TOP))
    rep.update(runs_root=root.name, map_sha256=runio.sha256(a.map or MAP_FILE))
    docs = idx.build_indexes(recs, smap) if a.cmd == "index" else {}

    def produce(dest: Path, add) -> None:
        atomicio.write_text(add("measure.json", "interp_export_measure"), _jdump(rep))
        atomicio.write_text(add("measure.txt", "interp_export_measure"), "\n".join(ms.report_lines(rep)) + "\n")
        for (law, track), doc in docs.items():
            p = add(f"laws/{law}/{track}/stages.json", "interp_export_stages")
            p.parent.mkdir(parents=True, exist_ok=True)
            atomicio.write_text(p, _jdump(doc))
        if a.cmd == "index":
            refs = [{"run_id": r.run_id, "stage": r.placement.stage, "reason": r.placement.reason, "bytes": r.out_bytes,
                     "manifest_sha256": r.manifest_sha256} for r in recs if r.placement.scope == "out"]
            top = {"schema": "lawlean.interp-export-index/v1", "map_sha256": rep["map_sha256"], "tracks": smap.tracks,
                   "laws": {f"{law}/{track}": len(d["entries"]) for (law, track), d in docs.items()}}
            atomicio.write_text(add("index.json", "interp_export_stages"), _jdump(top))
            atomicio.write_text(add("out_of_scope.json", "interp_export_refs"), _jdump(refs))
            atomicio.write_text(add("unplaced.json", "interp_export_refs"), _jdump(rep["unplaced"]))

    params = {"command": f"interp_export.py {a.cmd}", "runs_root": root.name, "map_sha256": rep["map_sha256"],
              "split_threshold_bytes": smap.split_threshold}
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        produce(a.out, lambda name, art: a.out / name)
        where = a.out
    else:
        inputs = [r.dir / "manifest.json" for r in recs if r.manifest_sha256]
        inputs = [p for p in inputs if _under(p, ws)]
        with stage_run(ws, stage, params, inputs, {}) as sr:
            produce(sr.dir, sr.output)
            sr.counts = {"unit": "file", "total": rep["total"]["files"]}
            where = sr.dir
        _add_file_key(where)
    status.done()
    if getattr(a, "json", False):
        sys.stdout.write(_jdump(rep))
    else:
        print("\n".join(ms.report_lines(rep)))
    print(f"report: {where}")
    return 0


def _under(p: Path, ws: Path) -> bool:
    try:
        p.resolve().relative_to(ws.resolve())
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    sys.exit(main())
