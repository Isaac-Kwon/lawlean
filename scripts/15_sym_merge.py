#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Merge sym answers into one file: one row per article, tgt/obj filled from the backfill where missing.

Reads out/sym_run/<name>/answers.jsonl (13_sym_run, keeps growing while it runs) and answers_axes.jsonl
(14_sym_axes backfill). For each article keeps its final row (the accepted one, else the last try), and fills
tgt/tgt_class/obj/obj_class of each norm from the backfill when the answer lacks them (an answer that already
has them wins). Safe to rerun any time; 14 can be rerun later for articles added since.
원본(13)과 보충본(14)을 조문당 한 줄로 합친다. 답에 이미 있는 tgt·obj 가 우선.

  python3 scripts/15_sym_merge.py --out out             [--all-tries]
Writes out/sym_run/<name>/answers_merged.jsonl and prints fill rates.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.llm import runlog  # noqa: E402

AX = ("tgt", "tgt_class", "obj", "obj_class")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--name", default="latest", help="out/sym_run 아래 디렉터리 (기본: 가장 최근 실행)")
    ap.add_argument("--all-tries", action="store_true", help="조문당 한 줄 대신 모든 시도 줄을 그대로 (축만 채움)")
    a = ap.parse_args()
    od = runlog.sym_run_dir(a.out, a.name)
    print(f"실행 디렉터리 → {od}", flush=True)
    rows = [json.loads(ln) for ln in (od / "answers.jsonl").open(encoding="utf-8")]
    ax = {}
    p = od / "answers_axes.jsonl"
    if p.exists():
        for ln in p.open(encoding="utf-8"):
            r = json.loads(ln)
            for n in r.get("norms") or []:
                ax[(r["key"], n.get("slot"))] = n
    if not a.all_tries:
        best: dict[str, dict] = {}
        for r in rows:                      # order of answers.jsonl = time order
            k = r["key"]
            if r.get("ok") or k not in best or not best[k].get("ok"):
                best[k] = r
        rows = list(best.values())
    n_norm = n_t = n_o = n_fill = 0
    for r in rows:
        for n in (r.get("answer") or {}).get("norms", []) or []:
            if not isinstance(n, dict) or n.get("skip"):
                continue
            b = ax.get((r["key"], n.get("slot")))
            if b and not (n.get("tgt") and n.get("obj")):
                for f in AX:
                    if not n.get(f) and b.get(f):
                        n[f] = b[f]
                n_fill += 1
            for pn in (r.get("part") or {}).get("norms", []):   # the merged doc copy used for Lean
                if pn.get("slot") == n.get("slot"):
                    for f in AX:
                        if n.get(f):
                            pn[f] = n[f]
            n_norm += 1
            n_t += int(bool(n.get("tgt")))
            n_o += int(bool(n.get("obj")))
    dst = od / "answers_merged.jsonl"
    with dst.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)}줄 → {dst}; 규범 {n_norm}개 중 tgt {n_t / max(1, n_norm):.0%}, obj {n_o / max(1, n_norm):.0%} "
          f"(보충본에서 채운 규범 {n_fill})")


if __name__ == "__main__":
    main()
