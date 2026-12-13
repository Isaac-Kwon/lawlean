#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 3c: open-texture registry (불확정 개념).

Finds phrases such as "정당한 사유" and "지체 없이" in every unit, maps each occurrence 1:1 to a Lean `OT.*`
predicate, and attaches precedents that cite the same article and use the same phrase in a holding.
Output: out/open_texture/registry.jsonl, by_phrase.csv, summary.md
Usage: python scripts/03c_open_texture.py --out out [--corpus law --corpus admrule --corpus ordinance]

[한국어]
3c단계: 불확정 개념(open texture) 등록부.

법령·행정규칙·자치법규의 모든 단위에서 "정당한 사유", "지체 없이" 같은 표현을 찾아
Lean `OT.*` 술어와 1:1 로 대응하는 등록부를 만들고, 같은 조문을 참조조문으로 들면서
판시사항에 같은 표현이 나오는 판례를 붙인다 (해석 후보).

출력: out/open_texture/
  registry.jsonl   {id, phrase, category, unit, doc, lean, precedents:[J…H…]}
  by_phrase.csv    표현별 출현 수 / 판례가 붙은 비율
  summary.md

카테고리 → Lean
  evaluative   (정당한 사유, 현저히, 중대한, 부득이한 …)   OT.evaluative "표현" "단위ID"
  temporal     (지체 없이, 즉시, 상당한 기간 …)              OT.timely "표현" "단위ID" "사건"
  discretion   (필요하다고 인정하는, 적절한 조치 …)          OT.discretion "표현" "단위ID"

사용: python scripts/03c_open_texture.py --out out [--corpus law --corpus admrule --corpus ordinance]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.platform import log  # noqa: E402

PHRASES = {
    "evaluative": ["정당한 사유", "정당한 이유", "부득이한 사유", "부득이한 경우", "현저히", "현저한", "중대한 과실",
                   "중대한 사유", "중대한 위반", "상당한 이유", "상당한 관련", "합리적인 범위", "합리적 이유",
                   "사회통념", "선량한 풍속", "공공복리", "공익", "명백히", "명백한", "충분한", "적정한", "부당한",
                   "신의에 따라", "신의성실"],
    "temporal": ["지체 없이", "지체없이", "즉시", "상당한 기간", "조속히", "신속히", "적시에", "지체하지"],
    "discretion": ["필요하다고 인정", "필요한 경우", "필요한 조치", "적절한 조치", "특별한 사정", "그 밖에 필요한"],
}
FILES = {"law": "units.jsonl", "admrule": "units_admrule.jsonl", "ordinance": "units_ordinance.jsonl"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--corpus", action="append", choices=list(FILES), default=[])
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    corpora = args.corpus or list(FILES)
    od = args.out / "open_texture"
    od.mkdir(exist_ok=True)

    cat_of = {p: c for c, ps in PHRASES.items() for p in ps}
    pat = re.compile("|".join(re.escape(p) for p in sorted(cat_of, key=len, reverse=True)))

    # 판례: 조문(조 단위) → 판시사항 ID 들, 판시사항 텍스트
    holding_text = {}
    p = args.out / "units_precedent.jsonl"
    if p.exists():
        for line in p.open(encoding="utf-8"):
            u = json.loads(line)
            if u["kind"] == "holding":
                holding_text[u["uid"]] = u["text"]
    prec_by_art: dict[str, set] = defaultdict(set)
    p = args.out / "edges_precedent.jsonl"
    if p.exists():
        for line in p.open(encoding="utf-8"):
            e = json.loads(line)
            if e["kind"] == "ref" and e.get("dst") and ".H" in e["src"]:
                dst = e["dst"]
                base = e.get("version_of") or dst.split(".")[0]
                art = ".".join([base] + dst.split(".")[1:2])
                prec_by_art[art].add(e["src"])

    counts, with_prec = Counter(), Counter()
    n = 0
    with (od / "registry.jsonl").open("w", encoding="utf-8") as fh:
        for corpus in corpora:
            path = args.out / FILES[corpus]
            if not path.exists():
                continue
            for line in log.lines(path, f"불확정 개념 {corpus}"):
                if not pat.search(line):
                    continue
                u = json.loads(line)
                for phrase in dict.fromkeys(m.group(0) for m in pat.finditer(u["text"])):
                    cat = cat_of[phrase]
                    art = ".".join(u["uid"].split(".")[:2])
                    precs = sorted(h for h in prec_by_art.get(art, ()) if phrase.replace(" ", "") in holding_text.get(h, "").replace(" ", ""))
                    lean = {"evaluative": f'OT.evaluative "{phrase}" "{u["uid"]}"',
                            "temporal": f'OT.timely "{phrase}" "{u["uid"]}" "?"',
                            "discretion": f'OT.discretion "{phrase}" "{u["uid"]}"'}[cat]
                    fh.write(json.dumps({"id": f"OT:{phrase}@{u['uid']}", "phrase": phrase, "category": cat,
                                         "corpus": corpus, "unit": u["uid"], "doc": u["law_uid"], "lean": lean,
                                         "precedents": precs[:20]}, ensure_ascii=False) + "\n")
                    log.say(3, f"  {u['uid']} '{phrase}' ({cat})" + (f" 판례 {len(precs)}" if precs else ""))
                    counts[(corpus, phrase)] += 1
                    with_prec[(corpus, phrase)] += bool(precs)
                    n += 1
    with (od / "by_phrase.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["corpus", "phrase", "category", "occurrences", "with_precedent"])
        for (c, ph), k in counts.most_common():
            w.writerow([c, ph, cat_of[ph], k, with_prec[(c, ph)]])
    md = ["# 불확정 개념 등록부 요약", "", f"총 {n}건", ""]
    for (c, ph), k in counts.most_common(25):
        md.append(f"- [{c}] {ph} ({cat_of[ph]}): {k}건, 판례 연결 {with_prec[(c, ph)]}")
    (od / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"registry {n}건")


if __name__ == "__main__":
    main()
