# SPDX-License-Identifier: Apache-2.0
"""Implicit cross-law term links: terms a provision uses without defining or citing them, but that another
law defines or regulates (e.g. 친족 → 민법 제767조·제777조). These are candidates with a confidence, never
explicit references: the ir task confirms or rejects them (defs.borrowed_from, or issues "암묵정의 거부: …").

Candidate sources, strongest first:
  definition   an article titled "X의 정의 / X의 범위 / X의 의의 / X의 개념 / X의 뜻 / X의 종류" in a general law
  defined      a formal definition ("X"란 …을 말한다) in a general law, or in a law the target law cites
  institution  an article titled exactly "X" or "X인 …", "X의무", "X거부권" … in a general law: X is regulated
               there (procedure, duties) but not defined
General laws: 민법, 형법, 민사소송법, 형사소송법, 행정기본법, 행정절차법, 민사집행법, 가사소송법, 국가공무원법,
지방공무원법, 상법, 변호사법 (only the current 법률, not 군정법령).

Output: OUT/implicit_terms.jsonl  {unit, article, term, candidates:[{target, law, law_title, title, kind, conf}]}
        OUT/implicit_terms_report.md
The packet builder (lawlean/llm/store.py) adds them to the ir prompt as "[다른 법령의 정의 후보]".

[한국어]
정의도 인용도 없이 쓰였지만 다른 법령(주로 일반법)에 정의·규율이 있는 용어를 후보로 잇는다 (친족 → 민법 제777조).
명시 참조가 아니라 후보 + 신뢰도이며, LLM(ir 작업)·정답지가 채택/기각한다.

예)
  python scripts/03g_implicit_terms.py --out out                 # 전체 법령
  python scripts/03g_implicit_terms.py --out out --law L011357   # 한 법령
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.platform import log  # noqa: E402

GENERAL = ["민법", "형법", "민사소송법", "형사소송법", "행정기본법", "행정절차법", "민사집행법", "가사소송법",
           "국가공무원법", "지방공무원법", "상법", "변호사법"]
RE_DEF_TITLE = re.compile(r"^(?P<t>[가-힣]{2,10})의\s?(정의|범위|의의|개념|뜻|종류)$")
RE_INST_PREFIX = re.compile(r"^(?P<t>[가-힣]{2,6})(?:인(?:의|에|신문)|의무$|거부|진술|보고$|에 필요한|증인$|유치)")
CODES = ["민법", "형법", "민사소송법", "형사소송법", "행정기본법", "행정절차법"]  # institution links only from these
# "제7조의7의 결격사유", "같은 법 제2조에 따른 친족": the term is tied to an explicit reference → not implicit
RE_AFTER_REF = re.compile(r"(제\d+조(의\d+)?(제\d+[항호](의\d+)?)*|같은 (법|조|항)|이 법|[」])\s*(의|에 따른|에서 정한|에서 정하는|에 규정된|에 해당하는)?\s*$")
STOP = {"법원", "업무", "관계", "관리", "사용", "검사", "명칭", "고시", "임기", "이사회", "심사", "감독", "의결", "신청",
        "효력", "기간", "비용", "대표자", "이 법", "법률", "대통령령", "다음", "경우", "사항", "기간", "목적", "정의", "적용", "시행일", "벌칙", "과태료",
        "준용", "특례", "위원", "위원회", "보고", "통지", "신고", "허가", "등록", "처분", "명령"}


def boundary_rx(terms: list[str]) -> re.Pattern | None:
    terms = sorted({t for t in terms if t and t not in STOP}, key=len, reverse=True)
    if not terms:
        return None
    alt = "|".join(map(re.escape, terms))
    # a whole word: not glued to Hangul before; after it a particle, space, punctuation or 하다/되다 form
    return re.compile(r"(?<![가-힣])(" + alt + r")(?=$|[^가-힣]|[을를이가의에과와은는도로만및하되인])")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--law", action="append", default=[], help="target law uid(s); default all statutes")
    ap.add_argument("--max-cand", type=int, default=4)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    o = args.out

    laws = {}
    for line in (o / "laws.jsonl").open(encoding="utf-8"):
        d = json.loads(line)
        laws[d["uid"]] = d
    general = {u for u, d in laws.items() if d["title"] in GENERAL and d.get("kind") == "법률"}
    log.say(1, f"일반법 {len(general)}개: {sorted(laws[u]['title'] for u in general)}")

    # 1) vocabulary from general laws: article titles
    vocab: dict[str, list[dict]] = defaultdict(list)
    prefix_hits: dict[tuple, list[dict]] = defaultdict(list)  # (term, law) → titles "감정인의 지정", "증언거부권" …
    units_by_law: dict[str, list[dict]] = defaultdict(list)
    targets = set(args.law) if args.law else {u for u, d in laws.items() if d.get("corpus", "law") == "law"}
    for d in log.lines(o / "units.jsonl", desc="units"):
        u = json.loads(d)
        lu = u.get("law_uid") or u["uid"].split(".")[0]
        if lu in general and u.get("kind") == "article" and u.get("title"):
            t = u["title"].strip()
            m = RE_DEF_TITLE.match(t)
            code = laws[lu]["title"] in CODES
            if m:
                vocab[m.group("t")].append({"target": u["uid"], "law": lu, "title": t, "kind": "definition", "conf": 0.8})
            elif code and (m := RE_INST_PREFIX.match(t)):
                prefix_hits[(m.group("t"), lu)].append({"target": u["uid"], "law": lu, "title": t,
                                                        "kind": "institution", "conf": 0.35})
            elif code and re.fullmatch(r"[가-힣]{2,8}", t):
                vocab[t].append({"target": u["uid"], "law": lu, "title": t, "kind": "institution", "conf": 0.5})
        if lu in targets and u.get("text"):
            units_by_law[lu].append({"uid": u["uid"], "text": u["text"]})

    for (term, lu), hs in prefix_hits.items():  # a headword of ≥3 article titles in a code = an institution there
        if len(hs) >= 3:
            vocab[term].extend(hs)
    for term in list(vocab):
        if term in STOP:
            del vocab[term]

    # 2) formal definitions: general laws (global) and per defining law (for cited laws)
    local_terms: dict[str, set] = defaultdict(set)
    defs_by_law: dict[str, list[dict]] = defaultdict(list)
    for line in log.lines(o / "terms.jsonl", desc="terms"):
        t = json.loads(line)
        local_terms[t["law_uid"]].add(t["term"])
        if not t.get("definition_text") or t.get("borrows"):
            continue
        c = {"target": t["defined_in"], "law": t["law_uid"], "title": (t.get("definition_text") or "")[:60],
             "kind": "defined", "conf": 0.6}
        if t["law_uid"] in general:
            vocab[t["term"]].append(c)
        else:
            defs_by_law[t["law_uid"]].append({**c, "term": t["term"], "conf": 0.45})
    cites: dict[str, set] = defaultdict(set)
    with (o / "law_edges.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            cites[r["source"]].add(r["target"])

    gen_rx = boundary_rx(list(vocab))
    out_rows, per_term = [], defaultdict(int)
    for law in log.track(sorted(units_by_law), desc="laws", unit="법령"):
        mine = local_terms.get(law, set())
        cited_defs: dict[str, list[dict]] = defaultdict(list)
        for tgt in cites.get(law, ()):
            if tgt not in general:
                for c in defs_by_law.get(tgt, []):
                    cited_defs[c["term"]].append({k: v for k, v in c.items() if k != "term"})
        rxs = [(gen_rx, vocab)] + ([(boundary_rx(list(cited_defs)), cited_defs)] if cited_defs else [])
        for u in units_by_law[law]:
            found: dict[str, list[dict]] = {}
            for rx, src in rxs:
                if rx is None:
                    continue
                for m in rx.finditer(u["text"]):
                    term = m.group(1)
                    if term in mine or term in found:
                        continue
                    if RE_AFTER_REF.search(u["text"][max(0, m.start() - 25):m.start()]):
                        continue  # explicitly referenced: "제7조의7의 결격사유"
                    cands = [c for c in src.get(term, []) if c["law"] != law]
                    if cands:
                        found[term] = sorted(cands, key=lambda c: -c["conf"])[: args.max_cand]
            for term, cands in found.items():
                for c in cands:
                    c["law_title"] = laws.get(c["law"], {}).get("title", "")
                out_rows.append({"unit": u["uid"], "article": ".".join(u["uid"].split(".")[:2]),
                                 "term": term, "candidates": cands})
                per_term[term] += 1

    with (o / "implicit_terms.jsonl").open("w", encoding="utf-8") as fh:
        for r in out_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    top = sorted(per_term.items(), key=lambda x: -x[1])[:60]
    md = ["# Implicit cross-law term candidates / 다른 법령의 정의 후보", "",
          f"- {len(out_rows):,} (unit, term) pairs over {len(units_by_law):,} laws; vocabulary {len(vocab):,} terms from "
          f"{len(general)} general laws + definitions in cited laws", "",
          "| term | uses | best candidate |", "|---|---|---|"]
    best = {}
    for r in out_rows:
        best.setdefault(r["term"], r["candidates"][0])
    for t, n in top:
        c = best[t]
        md.append(f"| {t} | {n} | {c['law_title']} {c['target']} ({c['kind']}, {c['title'][:30]}) |")
    (o / "implicit_terms_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log.say(0, f"{len(out_rows):,} 후보 → {o / 'implicit_terms.jsonl'}")


if __name__ == "__main__":
    main()
