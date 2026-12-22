#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Chunker of the six basic codes (F6.5). Reads the unit listing, never calls a model.

  python scripts/codes_chunks.py plan [--units-run RUN] [--target 20] [--out DIR [--resume]] [--plain]
  python scripts/codes_chunks.py status --state STATE.json
  python scripts/codes_chunks.py next --state STATE.json [--count 6]
  python scripts/codes_chunks.py mark --state STATE.json --chunk civil-003 --status done [--run-id ID]

`plan` cuts every code into chunks of about 20 live 조 at 편/장/절 boundaries and writes `state.json` (the ordered list with a
status per chunk), `chunks.jsonl` (the unit ids of each chunk) and `counts.json`. Without --units-run the units are listed
from the pinned corpus in-process (the pin check of codes_units.py applies). With --out and --resume the state.json in that
directory is kept: finished chunks stay finished when their content is unchanged, changed ones become `stale`.
`next` prints the chunks that may start (the chunk before it in its code is done); `mark` sets one chunk's status.
Nothing here starts an interpretation run.
진행: 터미널이면 갱신되는 표, 아니면 한 줄씩 (--plain).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.codes import chunker, tui, units                         # noqa: E402
from lawlean.platform import atomicio, pins as pins_mod, runfiles, runs  # noqa: E402
from lawlean.quality import runio                                     # noqa: E402
from lawlean.quality.stagerun import stage_run                        # noqa: E402

STAGE = "codes_chunks"


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="cut the codes into ordered chunks and write state.json")
    p.add_argument("--units-run", help="units run of the codes (id under out/runs or directory)")
    p.add_argument("--target", type=int, default=20, help="target number of live articles per chunk")
    p.add_argument("--codes", nargs="+", default=list(units.CODES), help="codes to list (default: all six)")
    p.add_argument("--out", type=Path, help="write the outputs here instead of a new run directory")
    p.add_argument("--resume", action="store_true", help="continue the state.json in --out: keep finished chunks, recompute the rest")
    p.add_argument("--plain", "--no-tui", action="store_true", help="plain status lines instead of the live table")
    for name, h in (("status", "print the chunk table of a state.json"), ("next", "print the chunks that may start"),
                    ("mark", "set the status of one chunk")):
        q = sub.add_parser(name, help=h)
        q.add_argument("--state", type=Path, required=True, help="state.json of a chunks run")
        if name == "next":
            q.add_argument("--count", type=int, default=6, help="how many chunks at most (the owner's cap is 6)")
        if name == "mark":
            q.add_argument("--chunk", required=True, help="chunk id, e.g. civil-003")
            q.add_argument("--status", required=True, choices=chunker.STATUSES, help="new status")
            q.add_argument("--run-id", help="run id of the interpretation run")
    return ap


def rows_from(a, names: list[str], ws: Path, status: tui.Status) -> tuple[dict, list[Path], dict]:
    """(rows by code, input files, extra params). From a units run, or listed from the corpus here."""
    rows: dict[str, list[dict]] = {}
    files: list[Path] = []
    if a.units_run:
        run = runfiles.resolve_run(a.units_run)
        for n in names:
            f = Path(run) / f"units_{units.ASCII[n]}.jsonl"
            rows[n] = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
            files.append(f)
            status.set(n, 1, 1, f"{len(rows[n])} units from the run")
        return rows, files, {"units_run": runfiles.run_id_of(Path(run))}
    pins = runio.pins(ws / "data", ("legalize-kr",))
    if not pins["legalize-kr"]["head_matches_pin"]:
        raise SystemExit(f"pin_mismatch: legalize-kr HEAD {pins['legalize-kr']['head'][:12]} != pin {pins['legalize-kr']['pin'][:12]}")
    for n in names:
        status.set(n, 0, 1, "listing")
        cu = units.load_code(n, ws / "data" / "legalize-kr", pins_mod.pinned_at())
        rows[n] = cu.units
        files.append(cu.file)
        status.set(n, 1, 1, f"{len(cu.units)} units")
    return rows, files, {"units_run": None, "corpus_pin": pins["legalize-kr"]["pin"]}


def write_all(dest: Path, a, chunks_state: dict, members: dict, add) -> None:
    atomicio.write_text(dest / "state.json", json.dumps(chunks_state, ensure_ascii=False, indent=1) + "\n")
    add("state.json", "codes_chunks_state")
    atomicio.write_jsonl(dest / "chunks.jsonl", [{"chunk_id": c["chunk_id"], "unit_ids": members[c["chunk_id"]]} for c in chunks_state["chunks"]])
    add("chunks.jsonl", "codes_chunks_units")
    per = {}
    for c in chunks_state["chunks"]:
        d = per.setdefault(c["code"], [])
        d.append(c)
    counts = {"schema": "lawlean.codes-chunks-counts/v1", "target": a.target, "totals": chunks_state["totals"],
              "codes": {k: chunker.totals(v) for k, v in per.items()}}
    atomicio.write_text(dest / "counts.json", json.dumps(counts, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    add("counts.json", "codes_chunks_counts")


def plan(a) -> int:
    names = [n for n in chunker.ORDER if n in set(units.iter_codes(a.codes))]
    ws = runio.workspace()
    status = tui.Status("F6.5 codes_chunks", names, plain=a.plain)
    rows, files, extra = rows_from(a, names, ws, status)
    chunks, members = chunker.plan(rows, a.target)
    for n in names:
        mine = [c for c in chunks if c["code"] == n]
        status.set(n, len(mine), len(mine), f"{len(mine)} chunks, {sum(c['live_articles'] for c in mine)} live 조")
    params = {"codes": names, "target": a.target, "command": "codes_chunks.py plan", "code": runs.code_info(), **extra}
    old = None
    if a.out and a.resume and (a.out / "state.json").exists():
        old = chunker.read_state(a.out / "state.json")
    chunks, dropped = chunker.carry(chunks, old)
    state = chunker.make_state(chunks, {k: v for k, v in params.items() if k != "code"}, dropped)
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        outputs: list[str] = []
        write_all(a.out, a, state, members, lambda n, art: outputs.append(n))
        atomicio.write_text(a.out / "codes_manifest.json", json.dumps(
            {"schema": "lawlean.codes-manifest/v1", "stage": STAGE, "params": params, "resumed": bool(old),
             "inputs": [{"file": p.relative_to(ws).as_posix(), "sha256": runio.sha256(p)} for p in files],
             "outputs": [{"file": n, "sha256": runio.sha256(a.out / n)} for n in sorted(outputs)]},
            ensure_ascii=False, indent=1, sort_keys=True) + "\n")
        where = a.out
    else:
        pins = runio.pins(ws / "data", ("legalize-kr",))
        with stage_run(ws, STAGE, params, files, pins) as sr:
            write_all(sr.dir, a, state, members, sr.output)
            sr.counts = {"unit": "row", "total": len(chunks)}
            where = sr.dir
    print(where)
    print(json.dumps(state["totals"], ensure_ascii=False))
    return 0


def table(state: dict, only: list[dict] | None = None) -> None:
    for c in only if only is not None else state["chunks"]:
        print(f"{c['order']:>3} {c['chunk_id']:<20} {c['status']:<8} {c['live_articles']:>3} 조 {c['units']:>4} units "
              f"{c['first_article'].split('.', 1)[1]}..{c['last_article'].split('.', 1)[1]}{' pilot' if c['pilot'] else ''}")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    if a.cmd == "plan":
        return plan(a)
    if a.cmd == "mark":
        try:
            c = chunker.mark(a.state, a.chunk, a.status, a.run_id)
        except (KeyError, ValueError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        print(f"{c['chunk_id']}: {c['status']}")
        return 0
    state = chunker.read_state(a.state)
    if a.cmd == "status":
        table(state)
        by = {}
        for c in state["chunks"]:
            by[c["status"]] = by.get(c["status"], 0) + 1
        print(json.dumps({"totals": state["totals"], "status": by}, ensure_ascii=False))
    else:
        table(state, chunker.next_chunks(state, a.count))
    return 0


if __name__ == "__main__":
    sys.exit(main())
