#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 1b: enumerate the sibling repositories: administrative rules (admrule-kr),
local ordinances (ordinance-kr), precedents (precedent-kr).

Output (--out; may be the same directory as stage 01):
  docs_{corpus}.jsonl, units_{corpus}.jsonl (precedents: holdings H{n} / summaries Y{n}),
  parsed/{uid}.json, enumerate_{corpus}_report.json
Usage:
  python scripts/01b_enumerate_ext.py --corpus admrule|ordinance|precedent --repo data/<corpus>-kr --out out [--limit N]

[한국어]
1b단계: 자매 저장소 열거 — 행정규칙(admrule-kr) · 자치법규(ordinance-kr) · 판례(precedent-kr).

출력 (--out, 법령용 01 과 같은 디렉터리를 써도 된다):
  docs_{corpus}.jsonl     문서 1건당 1줄
  units_{corpus}.jsonl    조/항/호/목 (판례는 판시사항 H{n} / 판결요지 Y{n})
  parsed/{uid}.json       문서별 파싱 트리
  enumerate_{corpus}_report.json

사용:
  python scripts/01b_enumerate_ext.py --corpus admrule   --repo data/admrule-kr   --out out
  python scripts/01b_enumerate_ext.py --corpus ordinance --repo data/ordinance-kr --out out
  python scripts/01b_enumerate_ext.py --corpus precedent --repo data/precedent-kr --out out
  --limit N  (앞 N 건만, 시험용)
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.platform import log  # noqa: E402

from lawlean.corpus.corpora import ADAPTERS  # noqa: E402
from lawlean.corpus.ids import label_ko, make_uid  # noqa: E402


def walk_units(doc_id: str, title: str, article: dict, out: list[dict]) -> None:
    def rec(node, parts, parent_uid, ko):
        p = parts + [(node["kind"], node["num"], node["branch"])]
        uid = make_uid(doc_id, p)
        label = ko + label_ko(node["kind"], node["num"], node["branch"]) if node["num"] else ko + "본문"
        out.append({"uid": uid, "parent": parent_uid, "law_uid": doc_id, "kind": node["kind"],
                    "label_ko": f"{title} {label}", "title": node.get("title", ""), "text": node["text"],
                    "deleted": node["deleted"], "tags": node["tags"],
                    "path": node.get("path", {}) if node["kind"] == "article" else None,
                    "n_children": len(node["children"])})
        for c in node["children"]:
            rec(c, p, uid, label)
    rec(article, [], doc_id, "")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", required=True, choices=sorted(ADAPTERS))
    ap.add_argument("--repo", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--limit", type=int, default=0)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    out = args.out
    (out / "parsed").mkdir(parents=True, exist_ok=True)
    docs_f = (out / f"docs_{args.corpus}.jsonl").open("w", encoding="utf-8")
    units_f = (out / f"units_{args.corpus}.jsonl").open("w", encoding="utf-8")
    rep = Counter()
    seen: Counter = Counter()
    errors = []
    total = log.count_files(args.repo, "*.md" if args.corpus == "precedent" else "본문.md")
    if args.limit:
        total = min(total, args.limit)
    for i, it in enumerate(log.track(ADAPTERS[args.corpus](args.repo), total=total, desc=args.corpus, unit="문서")):
        if args.limit and i >= args.limit:
            break
        try:
            info, doc = it
        except Exception as e:  # noqa: BLE001
            errors.append(repr(e))
            continue
        uid = info["uid"]
        log.say(2, f"[열거] {uid} {info.get('title')}")
        seen[uid] += 1
        if seen[uid] > 1:  # 같은 ID 중복 (원천 문제) → 접미로 구분
            uid = info["uid"] = f"{uid}_{seen[uid]}"
        units: list[dict] = []
        if args.corpus == "precedent":
            for kind, key, pre in (("holding", "holdings", "H"), ("summary", "summaries", "Y")):
                for n, text in doc[key]:
                    units.append({"uid": f"{uid}.{pre}{n}", "parent": uid, "law_uid": uid, "kind": kind,
                                  "label_ko": f"{info['court']} {info['decided']} {info['case_no']} {'판시사항' if pre == 'H' else '판결요지'} [{n}]",
                                  "title": "", "text": text, "deleted": False, "tags": [], "path": None, "n_children": 0})
            rep["with_ref_articles"] += info["has_ref_articles"]
            rep["with_ref_cases"] += info["has_ref_cases"]
        else:
            if not doc["articles"] and doc.get("preamble"):
                # 조문 없는 고시·공고: 본문 전체를 A0 하나로
                doc["articles"] = [{"kind": "article", "num": 0, "branch": 0, "label": "본문", "title": "",
                                    "text": doc["preamble"], "raw": doc["preamble"], "deleted": False,
                                    "tags": [], "children": [], "path": {}}]
                rep["no_article_docs"] += 1
            for a in doc["articles"]:
                walk_units(uid, info["title"], a, units)
            info["n_articles"] = len(doc["articles"])
            info["n_deleted_articles"] = sum(a["deleted"] for a in doc["articles"])
        info["n_units"] = len(units)
        for u in units:
            units_f.write(json.dumps(u, ensure_ascii=False) + "\n")
            rep["unit_" + u["kind"]] += 1
        docs_f.write(json.dumps(info, ensure_ascii=False, default=str) + "\n")
        doc["uid"] = uid
        (out / "parsed" / f"{uid}.json").write_text(json.dumps(doc, ensure_ascii=False, default=str), encoding="utf-8")
        rep["docs"] += 1
        if rep["docs"] % 20000 == 0:
            print(f"  {rep['docs']}", flush=True)
    docs_f.close(); units_f.close()
    rep_d = dict(rep)
    rep_d["duplicate_ids"] = sum(1 for v in seen.values() if v > 1)
    rep_d["errors"] = errors[:50]
    (out / f"enumerate_{args.corpus}_report.json").write_text(json.dumps(rep_d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep_d.items() if k != "errors"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
