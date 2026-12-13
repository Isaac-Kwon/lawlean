#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cut OUT/units.jsonl down to the articles in gold files, for the review page (viewer/review/index.html).
리뷰 페이지용으로 정답 파일에 나오는 조문의 단위만 뽑는다 (units.jsonl 전체를 넣어도 되지만 느리다).

  python viewer/review/extract_units.py --units OUT/units.jsonl gold/ir.jsonl gold/refcheck.jsonl > review_units.jsonl
"""
import argparse
import json
import sys


def art_of(uid: str) -> str:
    p = uid.split(".")
    return ".".join(p[:2]) if len(p) >= 2 else uid


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--units", required=True, help="OUT/units.jsonl (also units_<corpus>.jsonl)")
    ap.add_argument("gold", nargs="+", help="gold jsonl files (rows with 'key')")
    args = ap.parse_args()
    need = set()
    for g in args.gold:
        with open(g, encoding="utf-8") as fh:
            need.update(art_of(json.loads(line)["key"]) for line in fh if line.strip())
    n = 0
    with open(args.units, encoding="utf-8") as fh:
        for line in fh:
            # cheap prefilter before parsing
            uid = line[9:line.find('"', 9)] if line.startswith('{"uid": "') else json.loads(line)["uid"]
            if art_of(uid) in need:
                sys.stdout.write(line)
                n += 1
    print(f"{n} units for {len(need)} articles", file=sys.stderr)


if __name__ == "__main__":
    main()
