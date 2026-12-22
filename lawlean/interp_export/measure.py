# SPDX-License-Identifier: Apache-2.0
"""Measure mode: size of the in-scope output per producer and stage, raw and deduplicated by sha256 within a track."""
from __future__ import annotations

from collections import defaultdict

from .scan import RunRec, split_plans
from .stagemap import StageMap

TOP = 15
STUDIES = "studies"


def domain(r: RunRec) -> str:
    """Dedupe domain and blob directory of a run: its producer track, or `studies` for the study section."""
    return STUDIES if r.placement.scope == "study" else r.placement.producer


def measure(recs: list[RunRec], smap: StageMap, top: int = TOP, workers: int = 1) -> dict:
    thr, limit = smap.split_threshold, smap.github_limit
    doms = [*smap.tracks, STUDIES]
    tracks = {t: {"files": 0, "bytes": 0, "unique_files": 0, "unique_bytes": 0, "runs": 0} for t in doms}
    seen: dict[str, dict[str, int]] = {t: {} for t in doms}
    skipped = []
    stages: dict[tuple[str, str], dict] = {}
    law_runs, in_run = [], []
    allfiles, unplaced, out_scope = [], [], defaultdict(lambda: {"runs": 0, "bytes": 0, "reason": ""})
    for r in recs:
        p = r.placement
        if p.scope == "unplaced":
            unplaced.append({"run_id": r.run_id, "stage": p.stage, "model": p.model, "reason": p.reason})
            continue
        if p.scope == "in":
            row = {"run_id": r.run_id, "stage": p.stage, "track": p.producer, "laws": r.laws or ["_run"], "evidence": r.evidence}
            if r.many:      # a run over many laws: do not list them all
                row.update(laws=r.laws[:10], law_count=r.law_count, many_law=True,
                           run_level_files=sum(1 for f in r.files if f.law == "_run"),
                           per_law_files=sum(1 for f in r.files if f.law != "_run"), per_law_laws=len(r.laws) - 1,
                           evidence={k: v[:10] for k, v in r.evidence.items()})
            law_runs.append(row)
            if row["laws"] == ["_run"] and not r.many:
                in_run.append({**row, "reason": "no law evidence: no path rule, manifest law, or unit ids in the files"})
        if p.scope == "skipped":
            skipped.append({"run_id": r.run_id, "stage": p.stage, "status": r.status, "reason": p.reason})
            continue
        if p.scope == "out":
            o = out_scope[p.stage]
            o["runs"] += 1
            o["bytes"] += r.out_bytes
            o["reason"] = p.reason
            continue
        dom = domain(r)
        t = tracks[dom]
        t["runs"] += 1
        s = stages.setdefault((dom, p.stage), {"runs": 0, "files": 0, "bytes": 0, "new_unique_bytes": 0})
        s["runs"] += 1
        for f in r.files:
            t["files"] += 1
            t["bytes"] += f.size
            s["files"] += 1
            s["bytes"] += f.size
            if f.sha256 not in seen[dom]:
                seen[dom][f.sha256] = f.size
                t["unique_files"] += 1
                t["unique_bytes"] += f.size
                s["new_unique_bytes"] += f.size
            allfiles.append((dom, r, f))
    largest = sorted(allfiles, key=lambda x: -x[2].size)[:top]
    over = [x for x in allfiles if x[2].size > thr]
    splits, seen_split, todo = [], set(), []
    for track, r, f in sorted(over, key=lambda x: -x[2].size):
        if (track, f.sha256) in seen_split:
            continue
        seen_split.add((track, f.sha256))
        todo.append((track, r, f))
    for (track, r, f), plan in zip(todo, split_plans([x[2] for x in todo], smap, workers)):
        row = {"track": track, "run_id": r.run_id, "file": f.rel, "bytes": f.size, "sha256": f.sha256,
               "over_github_limit": f.size > limit}
        if "parts" in plan:
            row.update(action="split_by_law", by=plan["by"], parts=len(plan["parts"]), largest_part=plan["largest_part"],
                       parts_over_threshold=sum(1 for v in plan["parts"].values() if v > thr))
        else:
            row.update(action="unsplittable", why=plan["unsplittable"])
        splits.append(row)
    for t in tracks.values():
        t["dedupe_saved_bytes"] = t["bytes"] - t["unique_bytes"]
    return {
        "schema": "lawlean.interp-export-measure/v1",
        "thresholds": {"split_bytes": thr, "github_limit_bytes": limit},
        "runs_total": len(recs),
        "tracks": tracks,
        "total": {k: sum(t[k] for t in tracks.values()) for k in ("files", "bytes", "unique_files", "unique_bytes")},
        "stages": [{"track": k[0], "stage": k[1], **v} for k, v in sorted(stages.items())],
        "largest_files": [{"track": tr, "run_id": r.run_id, "file": f.rel, "bytes": f.size, "sha256": f.sha256}
                          for tr, r, f in largest],
        "over_split_threshold": [{"track": tr, "run_id": r.run_id, "file": f.rel, "bytes": f.size} for tr, r, f in over],
        "split_by_law": [s for s in splits if s["action"] == "split_by_law"],
        "unsplittable_over_threshold": [s for s in splits if s["action"] == "unsplittable"],
        "unplaced": unplaced,
        "law_of_runs": law_runs,
        "runs_in_pseudo_law": in_run,
        "skipped_non_complete": skipped,
        "out_of_scope": {k: v for k, v in sorted(out_scope.items())},
    }


def human(n: int) -> str:
    x = float(n)
    for u in ("B", "KB", "MB", "GB"):
        if x < 1024 or u == "GB":
            return f"{x:.0f} {u}" if u == "B" else f"{x:.1f} {u}"
        x /= 1024
    return str(n)


def report_lines(rep: dict) -> list[str]:
    out = []
    if rep.get("aliases_source") in ("missing", "disabled"):
        out += [f"WARNING: aliases {rep['aliases_source']}: law keys may be mixed (uid and slug of one law)", ""]
    out += [f"runs scanned: {rep['runs_total']}",
           f"in scope: {human(rep['total']['bytes'])} raw, {human(rep['total']['unique_bytes'])} deduplicated "
           f"({rep['total']['files']} files, {rep['total']['unique_files']} unique)", "", "per track:"]
    for t, v in rep["tracks"].items():
        out.append(f"  {t:<8} runs {v['runs']:>3}  raw {human(v['bytes']):>10}  dedup {human(v['unique_bytes']):>10}  files {v['files']}")
    out += ["", "per stage:"]
    for s in rep["stages"]:
        out.append(f"  {s['track']:<8} {s['stage']:<16} runs {s['runs']:>3}  raw {human(s['bytes']):>10}  new unique {human(s['new_unique_bytes']):>10}")
    out += ["", "largest files:"]
    for f in rep["largest_files"]:
        out.append(f"  {human(f['bytes']):>10}  {f['track']:<8} {f['run_id']}/{f['file']}")
    out += ["", f"files over {human(rep['thresholds']['split_bytes'])}: {len(rep['over_split_threshold'])}"]
    for s in rep["split_by_law"]:
        out.append(f"  split by {s['by']}: {s['run_id']}/{s['file']} {human(s['bytes'])} into {s['parts']} parts (largest {human(s['largest_part'])})")
    for s in rep["unsplittable_over_threshold"]:
        out.append(f"  UNSPLITTABLE: {s['run_id']}/{s['file']} {human(s['bytes'])} ({s['why']})")
    if rep["skipped_non_complete"]:
        out += ["", f"skipped (not complete): {len(rep['skipped_non_complete'])}"]
        out += [f"  {u['run_id']}  {u['reason']}" for u in rep["skipped_non_complete"]]
    out += ["", f"runs filed under _run (no law evidence): {len(rep['runs_in_pseudo_law'])}"]
    out += [f"  {u['run_id']}  stage={u['stage']}  {u['reason']}" for u in rep["runs_in_pseudo_law"]]
    out += ["", f"unplaced runs: {len(rep['unplaced'])}"]
    for u in rep["unplaced"]:
        out.append(f"  {u['run_id']}  stage={u['stage'] or '-'}  {u['reason']}")
    out += ["", "out of scope (by run id and sha256 only):"]
    for k, v in rep["out_of_scope"].items():
        out.append(f"  {k:<18} runs {v['runs']:>2}  {human(v['bytes']):>10}  {v['reason']}")
    return out
