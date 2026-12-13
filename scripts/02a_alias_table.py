#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 2a: build a corpus-wide table of short law names.

Administrative rules, ordinances and precedents often use short names ("보조금법", "국가계약법 시행령")
without declaring them. Collect the 「정식명」(이하 "약칭"이라 한다) declarations from every document and keep
a short name only when it (almost) always means one law.
Output: out/aliases_global.json {short name (normalized): full title}
Usage: python scripts/02a_alias_table.py --out out [--min-count 3] [--min-share 0.9]

[한국어]
2a단계: 전체 코퍼스에서 법령 약칭표 만들기.

행정규칙·자치법규·판례는 '보조금법', '국가계약법 시행령' 처럼 약칭을 선언 없이 쓰는 일이 많다.
다른 문서들에 있는 「정식명」(이하 "약칭"이라 한다) 선언을 모아, 같은 약칭이 한 법령으로만
(또는 압도적으로) 쓰인 경우만 전역 약칭으로 채택한다.

출력: out/aliases_global.json  {약칭(정규화): 정식명}
사용: python scripts/02a_alias_table.py --out out [--min-count 3] [--min-share 0.9]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.platform import log  # noqa: E402
from lawlean.corpus.ids import normalize_title  # noqa: E402
from lawlean.graph.refs import RE_ALIAS_DECL  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--min-count", type=int, default=3)
    ap.add_argument("--min-share", type=float, default=0.9)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    titles = {json.loads(l)["title_norm"] for l in (args.out / "laws.jsonl").open(encoding="utf-8")}
    pairs: dict[str, Counter] = defaultdict(Counter)
    for name in ("units.jsonl", "units_admrule.jsonl", "units_ordinance.jsonl", "units_precedent.jsonl"):
        p = args.out / name
        if not p.exists():
            continue
        if True:
            for line in log.lines(p, f"별칭 {name}"):
                if "이하" not in line or "」" not in line:
                    continue
                text = json.loads(line)["text"]
                for m in RE_ALIAS_DECL.finditer(text):
                    short, full = m.group("short").strip(), m.group("full").strip()
                    if len(short) >= 2 and normalize_title(full) in titles and short not in ("시행령", "시행규칙", "대통령령"):
                        pairs[normalize_title(short)][full] += 1
    table = {}
    for short, c in pairs.items():
        full, n = c.most_common(1)[0]
        if n >= args.min_count and n / sum(c.values()) >= args.min_share:
            table[short] = full
    (args.out / "aliases_global.json").write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"약칭 {len(table)}개 (후보 {len(pairs)})")


if __name__ == "__main__":
    main()
