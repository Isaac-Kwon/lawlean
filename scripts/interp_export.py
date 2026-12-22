#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare the per-law interpretation outputs of all producers for the public data repository (lane DX).

  python scripts/interp_export.py measure [RUNS_ROOT] [--out DIR] [--json] [--plain]
  python scripts/interp_export.py index   [RUNS_ROOT] [--out DIR] [--plain]
  python scripts/interp_export.py write   [RUNS_ROOT] [--dest DIR] [--dry-run] [--split-bytes N] [--plain]
  python scripts/interp_export.py scan    TREE [--redact-hosts a,b] [--json]      post-scan of an existing export tree
common options: --producer-override FILE (fix placements without code changes), --complete-only (skip runs whose status is not complete),
--corpus-repo DIR (law uid of each code: one key per law; without it commands warn and `write` fails unless --no-aliases)

measure  sizes the in-scope output per producer track (harness, batch, haiku, free) and stage, raw and deduplicated by
         sha256 within a track, lists the largest files, the files over 50 MB and the files an export would split by law
         (GitHub refuses files over 100 MB). Writes no export; its report is a run (data_measure).
index    the stage index per law and track (stages.json: stage, run id, producer, model, date, sha256 and size of each file,
         counts, diff stats against the previous stage), the runs referenced by id and sha256 only, and the runs the map
         cannot place. Writes no blobs (data_index run).
write     the export itself: blobs (content-addressed per track, `studies` for the study section, files over 50 MB split by
         law with the order to rejoin them; each split is rejoined and checked against the whole-file sha256), the
         stage indexes per law and track, `studies/<stage>/stages.json`, out_of_scope.json (images as "assets"),
         unplaced.json, skipped.json. Into DIR when given (never lawlean-data by default; a path naming lawlean-data needs
         --allow-data-repo), otherwise into a new data_export run. --dry-run plans and writes nothing.
RUNS_ROOT defaults to out/runs of the workspace. The stage-to-track mapping is lawlean/interp_export/stage_map.json.
Layout: docs/interp-export.md.
Progress: a live table on a terminal, one line per run otherwise (--plain / --no-tui).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.codes import tui                                          # noqa: E402
from lawlean.interp_export import index as idx, measure as ms, par, redact, scan    # noqa: E402
from lawlean.interp_export.stagemap import MAP_FILE, StageMap          # noqa: E402
from lawlean.platform import atomicio, runs                            # noqa: E402
from lawlean.quality import runio                                      # noqa: E402
from lawlean.quality.stagerun import stage_run                         # noqa: E402


WORKERS_HELP = "Processes for scanning, redaction, hashing, splitting, blob writes, index building and the post-scan (0 = the smaller of 8 and the CPU count, 1 = one process). The files written are identical for any value."


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, helptext in (("measure", "size the in-scope output per producer and stage (writes no export)"),
                           ("index", "write the stage indexes per law and track (no blobs)"),
                           ("write", "write the export: blobs, split files and indexes")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("runs_root", nargs="?", type=Path, help="directory of run directories (default: out/runs of the workspace)")
        p.add_argument("--map", type=Path, default=None, help="stage map file (default: the one in the package)")
        p.add_argument("--producer-override", type=Path, help="JSON file with stage, run and model-rule placements applied over the stage map")
        p.add_argument("--complete-only", action="store_true", help="skip runs whose manifest status is not complete (running, failed, ...)")
        if name != "write":
            p.add_argument("--out", type=Path, help="write the outputs here instead of a new run directory")
        else:
            p.add_argument("--dest", type=Path, help="directory to write the export into (default: a new data_export run directory)")
            p.add_argument("--dry-run", action="store_true", help="plan the export and print the counts; write nothing")
            p.add_argument("--split-bytes", type=int, default=None, help="split files above this many bytes by law (default: the map's 50 MB)")
            p.add_argument("--allow-data-repo", action="store_true", help="allow a destination whose path names lawlean-data")
        p.add_argument("--sym-run-root", type=Path, action="append", default=[], help="a directory of older sym_run/<tag> trees (no manifests) exported as a second source with a synthesised record per tag; repeatable")
        p.add_argument("--redact-hosts", default="", help="comma-separated host or account names to replace by a host placeholder (more come from the privacy denylist sources)")
        p.add_argument("--redact-hosts-file", type=Path, action="append", default=[], help="file with one host or account name per line (# comments); repeatable")
        p.add_argument("--redact-root", type=Path, action="append", default=[], help="extra workspace root whose absolute paths become <workspace>/...; repeatable")
        p.add_argument("--corpus-repo", type=Path, default=None, help="legalize-kr checkout that gives the law uid of each code slug: `aliases` of index.json and the one key of each law (default: data/legalize-kr of the workspace). Without it the keys are mixed (uid and slug): every command warns and `write` fails")
        p.add_argument("--no-aliases", action="store_true", help="accept running without a corpus checkout (no aliases; a law may then be filed under its uid and under its slug); `write` refuses without a corpus unless this is given")
        p.add_argument("--plain", "--no-tui", action="store_true", help="plain status lines instead of the live table")
        p.add_argument("--workers", type=int, default=0, help=WORKERS_HELP)
        if name == "measure":
            p.add_argument("--json", action="store_true", help="print the report as JSON instead of text")
            p.add_argument("--top", type=int, default=ms.TOP, help="how many largest files to list")
    p = sub.add_parser("scan", help="post-scan an existing export tree for local paths, host names, e-mail and IP addresses")
    p.add_argument("tree", type=Path, help="export directory to scan")
    p.add_argument("--redact-hosts", default="", help="comma-separated host or account names to look for (more come from the privacy denylist sources)")
    p.add_argument("--redact-hosts-file", type=Path, action="append", default=[], help="file with one host or account name per line (# comments); repeatable")
    p.add_argument("--json", action="store_true", help="print the result as JSON")
    p.add_argument("--workers", type=int, default=0, help=WORKERS_HELP)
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
    if a.cmd == "scan":
        return scan_cmd(a, ws)
    root = (a.runs_root or ws / "out" / "runs").resolve()
    if not root.is_dir():
        print(f"runs root not found: {root}", file=sys.stderr)
        return 2
    smap = StageMap.load(a.map, a.producer_override)
    red = redact.Redactor(workspace=ws, tokens=redact.load_tokens(a.redact_hosts.split(","), a.redact_hosts_file, ws),
                          extra_roots=a.redact_root)
    with tempfile.TemporaryDirectory(prefix="interp_redacted_") as stage_dir:
        return _run(a, ws, root, smap, red, Path(stage_dir))


def _run(a, ws: Path, root: Path, smap: StageMap, red, stage_dir: Path) -> int:
    status = tui.Status(f"interp_export {a.cmd}", ["runs"], plain=a.plain)
    info = _alias_info(a, ws)
    if info["source"] == "missing":
        print(f"WARNING: aliases missing: {info['why']}. Law keys may be mixed (uid and slug of one law); "
              f"fix --corpus-repo, or give --no-aliases to accept this.", file=sys.stderr)
        if a.cmd == "write" and not a.dry_run:
            print("refusing to write an export without aliases (give --corpus-repo, or --no-aliases to accept mixed keys)", file=sys.stderr)
            return 2
    uid_slug = {uid: slug for slug, uid in info["aliases"].items()}
    recs = scan.scan(root, smap, lambda name, i, n: status.set("runs", i, n, name), a.complete_only, red, stage_dir,
                     uid_slug=uid_slug, workers=a.workers)
    for sr_root in a.sym_run_root:
        if not sr_root.is_dir():
            print(f"sym_run root not found: {sr_root}", file=sys.stderr)
            return 2
        recs += scan.scan(sr_root.resolve(), smap, lambda name, i, n: status.set("runs", i, n, name), a.complete_only, red,
                          stage_dir, layout="sym_run", uid_slug=uid_slug, workers=a.workers)
    recs.sort(key=lambda r: (r.created, r.run_id))
    stage = {"measure": "data_measure", "index": "data_index", "write": "data_export"}[a.cmd]
    rep = ms.measure(recs, smap, getattr(a, "top", ms.TOP), a.workers)
    rep.update(aliases_source=info["source"], aliases_missing=info["missing"], runs_root=root.name, map_sha256=runio.sha256(a.map or MAP_FILE),
               override_sha256=smap.override_sha256, complete_only=a.complete_only,
               redaction={"files": red.stats["files"], "changed": red.stats["changed"], "binary_excluded": red.stats["binary"],
                          "host_tokens": len(red.tokens)},
               binary_excluded=[{"run_id": r.run_id, "files": r.binary_skipped} for r in recs if r.binary_skipped])
    if a.cmd == "write":
        return write_cmd(a, ws, root, smap, recs, rep, status, stage, red)
    docs = idx.build_indexes(recs, smap, workers=a.workers) if a.cmd == "index" else {}

    def produce(dest: Path, add) -> None:
        atomicio.write_text(add("measure.json", "interp_export_measure"), _jdump(rep))
        atomicio.write_text(add("measure.txt", "interp_export_measure"), "\n".join(ms.report_lines(rep)) + "\n")
        for st, doc in idx.build_study_indexes(recs, smap, workers=a.workers).items() if a.cmd == "index" else []:
            p = add(f"studies/{st}/stages.json", "interp_export_stages")
            p.parent.mkdir(parents=True, exist_ok=True)
            atomicio.write_text(p, _jdump(doc))
        for (law, track), doc in docs.items():
            p = add(f"laws/{law}/{track}/stages.json", "interp_export_stages")
            p.parent.mkdir(parents=True, exist_ok=True)
            atomicio.write_text(p, _jdump(doc))
        if a.cmd == "index":
            refs = [{"run_id": r.run_id, "stage": r.placement.stage, "reason": r.placement.reason, "bytes": r.out_bytes,
                     "manifest_sha256": r.manifest_sha256,
                     "category": "assets" if r.placement.stage == "assets" else "out_of_scope"}
                    for r in recs if r.placement.scope == "out"]
            top = {"schema": "lawlean.interp-export-index/v1", "map_sha256": rep["map_sha256"], "tracks": smap.tracks,
                   "laws": {f"{law}/{track}": len(d["entries"]) for (law, track), d in docs.items()},
                   "aliases": info["aliases"], "aliases_source": info["source"]}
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
        inputs = [r.dir / "manifest.json" for r in recs if r.manifest_sha256 and (r.dir / "manifest.json").is_file()]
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


def scan_cmd(a, ws: Path) -> int:
    """Post-scan of an existing tree: exit 0 when clean, 3 with the findings (file, line, kind) otherwise."""
    if not a.tree.is_dir():
        print(f"not a directory: {a.tree}", file=sys.stderr)
        return 2
    red = redact.Redactor(workspace=ws, tokens=redact.load_tokens(a.redact_hosts.split(","), a.redact_hosts_file, ws))
    res = redact.scan_tree(a.tree, red, workers=a.workers)
    if a.json:
        sys.stdout.write(_jdump(res))
    else:
        print(f"scanned {res['files_scanned']} text files ({res['binary_skipped']} binary skipped): {res['finding_count']} finding(s)")
        for f in res["findings"][:100]:
            print(f"  {f['file']}:{f['line']} {f['kind']}")
    return 3 if res["finding_count"] else 0


def _tree(d: Path) -> tuple[int, int]:
    files = [p for p in d.rglob("*") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files)


def _alias_info(a, ws: Path) -> dict:
    """{aliases: {code slug: law uid} read from the pinned corpus (--corpus-repo, default data/legalize-kr of the workspace),
    source: corpus | missing | disabled (--no-aliases), missing: slugs without a uid, why}."""
    if getattr(a, "_alias_info", None):
        return a._alias_info
    from lawlean.codes import units
    from lawlean.interp_export.aliases import code_aliases
    if a.no_aliases:
        info = {"aliases": {}, "source": "disabled", "missing": [], "why": "--no-aliases"}
    else:
        repo = a.corpus_repo or (ws / "data" / "legalize-kr")
        al = code_aliases(repo if repo.is_dir() else None)
        miss = sorted(set(units.ASCII.values()) - set(al))
        info = {"aliases": al, "source": "missing" if miss else "corpus", "missing": miss,
                "why": ("no corpus checkout at the given or default path" if not repo.is_dir()
                        else f"no corpus file for {', '.join(miss)}") if miss else ""}
    a._alias_info = info
    return info


def _aliases(a, ws: Path) -> dict[str, str]:
    return _alias_info(a, ws)["aliases"]


def write_cmd(a, ws: Path, root: Path, smap: StageMap, recs, rep: dict, status, stage: str, red) -> int:
    from lawlean.interp_export import writer
    prog = lambda name, i, n: status.set(name, i, n)        # noqa: E731
    status.rows.append("blobs")
    status.state["blobs"] = (0, 0, "")
    if a.dry_run:
        res = writer.export(recs, smap, Path("(dry-run)"), dry=True, split_bytes=a.split_bytes, progress=prog, aliases=_aliases(a, ws), aliases_source=_alias_info(a, ws)["source"], workers=a.workers)
        print(json.dumps(res.asdict(), ensure_ascii=False, indent=1))
        return 0
    if a.dest:
        if "lawlean-data" in a.dest.resolve().as_posix() and not a.allow_data_repo:
            print("refusing a destination that names lawlean-data (use --allow-data-repo after review)", file=sys.stderr)
            return 2
        if a.dest.exists() and any(a.dest.iterdir()):
            print(f"destination is not empty: {a.dest} (write into a new directory)", file=sys.stderr)
            return 2
        a.dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = a.dest.parent / f".{a.dest.name}.tmp-{os.getpid()}"
        tmp.mkdir()
        try:
            res = writer.export(recs, smap, tmp, split_bytes=a.split_bytes, progress=prog, aliases=_aliases(a, ws), aliases_source=_alias_info(a, ws)["source"], workers=a.workers)
            post = _post_scan(tmp, red, mark=False, workers=a.workers)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)        # a failed scan leaves no tree behind (only this temp directory is removed)
            raise
        if a.dest.exists():
            a.dest.rmdir()
        os.replace(tmp, a.dest)
        where, tree = a.dest, _tree(a.dest)
    else:
        params = {"command": "interp_export.py write", "runs_root": root.name, "map_sha256": rep["map_sha256"],
                  "override_sha256": rep["override_sha256"], "complete_only": a.complete_only,
                  "split_bytes": a.split_bytes or smap.split_threshold}
        inputs = [p for p in (r.dir / "manifest.json" for r in recs if r.manifest_sha256) if p.is_file() and _under(p, ws)]
        with stage_run(ws, stage, params, inputs, {}) as sr:
            dest = sr.dir / "export"
            dest.mkdir()
            res = writer.export(recs, smap, dest, split_bytes=a.split_bytes, progress=prog, aliases=_aliases(a, ws), aliases_source=_alias_info(a, ws)["source"], workers=a.workers)
            post = _post_scan(dest, red, workers=a.workers)
            atomicio.write_text(sr.output("postscan.json", "interp_export_postscan"), _jdump(post))
            atomicio.write_text(sr.output("measure.json", "interp_export_measure"), _jdump(rep))
            sr.output("export", "interp_export")
            tree = _tree(dest)
            sr.counts = {"unit": "file", "total": tree[0]}
            where = sr.dir
        _add_file_key(where)
    status.done()
    print(json.dumps({**res.asdict(), "tree_files": tree[0], "tree_bytes": tree[1],
                      "postscan": {k: post[k] for k in ("files_scanned", "binary_skipped", "finding_count")},
                      "redaction": rep["redaction"], "binary_excluded": rep["binary_excluded"]}, ensure_ascii=False, indent=1))
    print(f"export: {where}")
    return 0


def _post_scan(dest: Path, red, mark: bool = True, workers: int = 1) -> dict:
    """Scan the written tree; any hit fails the write (findings give file, line and kind only). With `mark` the tree is
    left unusable: index.json is removed and POSTSCAN_FAILED.json names the findings."""
    post = redact.scan_tree(dest, red, workers=workers)
    if post["finding_count"]:
        if mark:
            (dest / "index.json").unlink(missing_ok=True)
            (dest / "POSTSCAN_FAILED.json").write_text(_jdump(post), encoding="utf-8", newline="\n")
        raise redact.PostScanError(post)
    return post


def _under(p: Path, ws: Path) -> bool:
    try:
        p.resolve().relative_to(ws.resolve())
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("interrupted (workers stopped; no export tree left behind)", file=sys.stderr)
        sys.exit(130)
    except (par.WorkerError, redact.PostScanWorkerError) as e:
        print(f"FAILED: {e}", file=sys.stderr)
        sys.exit(1)
    except redact.PostScanError as e:
        print(f"POST-SCAN FAILED: {e}", file=sys.stderr)
        for f in e.result["findings"][:50]:
            print(f"  {f['file']}:{f['line']} {f['kind']}", file=sys.stderr)
        sys.exit(3)
