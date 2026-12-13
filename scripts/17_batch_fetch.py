#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Download the raw results of every Message Batch of a 13_sym_run run (from its batch_state.json) to
out/sym_run/<name>/batches/<batch_id>.jsonl. Existing complete files are kept; results stay downloadable
for 29 days after a batch was created.

배치 원본 결과를 batches/<id>.jsonl 로 내려받음 (이미 있으면 건너뜀). 배치 생성 후 29일까지 가능.

    python3 scripts/17_batch_fetch.py --out out --name haiku_laws
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.llm.claude import Claude  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--name", help="실행 이름 (out/sym_run/<name>)")
    ap.add_argument("--run-dir", type=Path, help="실행 디렉터리를 직접 지정")
    a = ap.parse_args()
    if not (a.name or a.run_dir):
        ap.error("--name or --run-dir is required")
    od = a.run_dir or a.out / "sym_run" / a.name
    bs = json.loads((od / "batch_state.json").read_text(encoding="utf-8"))
    c = Claude()
    for rnd in bs["rounds"]:
        for bid in rnd["ids"]:
            p = od / "batches" / f"{bid}.jsonl"
            if p.exists():
                print(f"{rnd['round']}회차 {bid}: 있음 ({p})")
                continue
            st = c.status(bid)
            if st["status"] != "ended":
                print(f"{rnd['round']}회차 {bid}: 아직 {st['status']} — 건너뜀")
                continue
            try:
                c.download(bid, p)
                n = sum(1 for _ in p.open(encoding="utf-8"))
                print(f"{rnd['round']}회차 {bid}: {n:,}건 → {p}")
            except Exception as e:  # noqa: BLE001
                print(f"{rnd['round']}회차 {bid}: 실패 {e}")


if __name__ == "__main__":
    main()
