# SPDX-License-Identifier: Apache-2.0
"""Stage 3d: structures specific to statutes, extracted and checked by rules (no LLM). Output: out/legal/
  mutatis.jsonl (준용 + substitutions), deeming.jsonl (간주 vs 추정), transitional.jsonl (부칙 경과규정),
  periods.jsonl (기간; deadline() computes end dates), cc_decisions.jsonl (위헌·헌법불합치),
  term_scope_conflicts.csv, ultra_vires.csv (lower rule cites an upper article without a delegation clause), summary.md
Usage: python scripts/03d_legal_checks.py --out out --repo data/legalize-kr   (INSTRUCTIONS §12.3)

[한국어]
3d단계: 법령 특유 구조 추출 + 점검 (규칙 기반, LLM 불필요). 결과: OUT/legal/

  mutatis.jsonl          준용: 어느 조문을 어떤 범위에, 어떤 치환("A"는 "B"로)으로 가져오는가 → Lean Mutatis
  deeming.jsonl          간주(본다, 반증 불가) / 추정(추정한다, 반증 가능) → Lean Deeming / Presumption
  transitional.jsonl     부칙 경과규정 ("종전의 규정에 따른다") → Lean Transitional
  periods.jsonl          기간 표현 (N일 이내, 지체 없이 …) → Lean Period / OT.timely, lawlean.graph.legal.deadline() 으로 말일 계산
  cc_decisions.jsonl     조문에 붙은 위헌·헌법불합치 표시 (+ OUT/ccourt.jsonl 외부 결정례가 있으면 병합, --cc-status 표도 병합) → Lean CCDecision
  term_scope_conflicts.csv  같은 용어·다른 정의가 서로 인용하는 법령(법-시행령 등) 사이에 있을 때만 (실제 충돌 후보)
  ultra_vires.csv        시행령·시행규칙이 "법 제N조에 따라 …령으로 정하는"이라 하는데 그 조문에 위임 문구가 없음
  summary.md

사용: python scripts/03d_legal_checks.py --out out
"""
from __future__ import annotations

import argparse
import re
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.corpus import buchik  # noqa: E402
from lawlean.graph import legal  # noqa: E402
from lawlean.platform import log  # noqa: E402
from lawlean.corpus.parents import load_laws  # noqa: E402


def art_of(uid: str) -> str:
    p = uid.split(".")
    return ".".join(p[:2]) if len(p) >= 2 else uid


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--min-cite", type=int, default=10,
                    help="용어 충돌을 볼 '서로 인용하는 법령' 기준: 법령 간 참조 수 이상 (기본 10)")
    ap.add_argument("--cc-status", type=Path,
                    help="cc_status.jsonl (analysis cc-status, XK3): court notes of the law.go.kr cache, merged into cc_decisions.jsonl")
    ap.add_argument("--repo", type=Path, help="legalize-kr 원본 (위헌 표시는 원문 대괄호 주석에만 있어서 필요)")
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    out = args.out
    od = out / "legal"
    od.mkdir(exist_ok=True)
    laws = {l["uid"]: l for l in load_laws(out / "laws.jsonl")}
    stats = Counter()

    # 1) 단위 본문 한 번 훑기
    mut_f = (od / "mutatis.jsonl").open("w", encoding="utf-8")
    dee_f = (od / "deeming.jsonl").open("w", encoding="utf-8")
    per_f = (od / "periods.jsonl").open("w", encoding="utf-8")
    cc_f = (od / "cc_decisions.jsonl").open("w", encoding="utf-8")
    mut_units: dict[str, dict] = {}
    claims: set[str] = set()
    period_phr = Counter()
    for line in log.lines(out / "units.jsonl", "조문 훑기"):
        if not any(k in line for k in ("준용", "본다", "추정한다", "간주", "일 ", "개월", "년", "지체", "즉시", "헌법재판소", "령으로 정하는")):
            continue
        u = json.loads(line)
        t = u.get("text") or ""
        uid = u["uid"]
        if u.get("deleted"):
            continue
        if u["kind"] != "article" or not u.get("n_children"):  # 하위 단위가 있으면 본문 중복 방지: 가장 작은 단위에서만
            m = legal.mutatis(t)
            if m:
                mut_units[uid] = m
            for d in legal.deeming(t):
                dee_f.write(json.dumps({"src": uid, **d}, ensure_ascii=False) + "\n")
                stats[d["kind"]] += 1
                log.say(3, f"  {d['kind']:<12} {uid}: {d['sentence'][:60]}")
            for p in legal.periods(t):
                per_f.write(json.dumps({"src": uid, **p}, ensure_ascii=False) + "\n")
                period_phr[p["surface"] if p.get("open_texture") else f"N{p['unit']} {p['phrase']}"] += 1
            if legal.RE_CLAIMS_DELEGATION.search(t):
                claims.add(uid)
    dee_f.close(); per_f.close()
    if args.repo:  # 원문의 [… 헌법재판소에서 위헌 결정된 …] 주석 → 조 단위
        for uid, l in log.track(list(laws.items()), desc="위헌 표시"):
            f = args.repo / l["file"]
            if not f.exists():
                continue
            # target: the article, or for a 부칙 the 부칙 article (L{id}.B{공포번호}.A{조}, lawlean/corpus/buchik.py)
            for target, c in buchik.scan_annotations(f.read_text(encoding="utf-8").splitlines(), uid, legal.cc_annotations):
                cc_f.write(json.dumps({"target": target, "source": "law_text_annotation", **c}, ensure_ascii=False) + "\n")
                stats["cc_annotation"] += 1
    ext = out / "ccourt.jsonl"  # 01c_ccourt.py 로 받은 헌재 결정례 (있으면)
    if ext.exists():
        for line in ext.open(encoding="utf-8"):
            cc_f.write(line if line.endswith("\n") else line + "\n")
            stats["cc_external"] += 1
    if args.cc_status:  # XK3: 조문참고자료의 헌재 표시 (law.go.kr 캐시에서 `analysis cc-status` 로 만든 표)
        from lawlean.official_parse import ccstatus
        rows = ccstatus.read_rows(args.cc_status)
        with (od / "cc_status.jsonl").open("w", encoding="utf-8") as fh:  # kept whole: defect X3 and the Lean header read it
            fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        for r in rows:
            cc_f.write(json.dumps(ccstatus.to_decision(r), ensure_ascii=False) + "\n")
            stats["cc_status"] += 1
    cc_f.close()

    # 2) 참조 그래프: 준용 대상, 위임 문구 위치
    refs_of: dict[str, list[str]] = defaultdict(list)
    deleg_arts: set[str] = set()
    for line in log.lines(out / "edges.jsonl", "참조 그래프"):
        e = json.loads(line)
        if e["kind"] == "delegation":
            deleg_arts.add(art_of(e["src"]))
        elif e["kind"] == "ref" and e.get("dst") and (e["src"] in mut_units or e["src"] in claims):
            refs_of[e["src"]].append(e["dst"])
    for uid, m in mut_units.items():
        mut_f.write(json.dumps({"src": uid, "targets": refs_of.get(uid, []), **m}, ensure_ascii=False) + "\n")
        stats["mutatis"] += 1
        stats["mutatis_with_subst"] += bool(m["substitutions"])
        stats["mutatis_no_target"] += not refs_of.get(uid)
    mut_f.close()

    # 3) 위임 범위: 하위법령이 근거로 든 상위 조문에 위임 문구가 있는가
    uv = []
    for uid in sorted(claims):
        law = laws.get(uid.split(".")[0], {})
        parent = law.get("parent_uid")
        tg = [d for d in refs_of.get(uid, []) if parent and d.startswith(parent + ".")]
        if not tg:
            continue
        if not any(art_of(d) in deleg_arts for d in tg):
            uv.append({"lower": uid, "lower_law": law.get("title"), "cited_upper": " ".join(sorted(set(tg))),
                       "reason": "인용한 상위 조문에 위임 문구(…령으로 정한다) 없음 → 위임 근거 없음 또는 조문 번호 어긋남"})
    with (od / "ultra_vires.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["lower", "lower_law", "cited_upper", "reason"])
        w.writeheader(); w.writerows(uv)
    stats["ultra_vires_candidates"] = len(uv)

    # 4) 부칙 경과규정
    with (od / "transitional.jsonl").open("w", encoding="utf-8") as fh:
        for uid in log.track(list(laws), desc="부칙"):
            p = out / "parsed" / f"{uid}.json"
            if not p.exists():
                continue
            d = json.loads(p.read_text(encoding="utf-8"))
            for bi, b in enumerate(d.get("buchik") or []):
                for a in b.get("articles") or [{"label": "", "title": "", "text": b.get("text", "")}]:
                    tr = legal.transitional(a.get("text", ""))
                    if tr:
                        fh.write(json.dumps({"law": uid, "buchik": b.get("promulgation"), "buchik_index": bi,
                                             "label": a.get("label"), "title": a.get("title"), **tr,
                                             "text": a.get("text", "")[:400]}, ensure_ascii=False) + "\n")
                        stats["transitional"] += 1

    # 5) 같은 용어·다른 정의: 서로 인용하는 법령 사이만
    related: set[tuple[str, str]] = set()
    for l in laws.values():
        if l.get("parent_uid"):
            related.add(tuple(sorted((l["uid"], l["parent_uid"]))))
    with (out / "law_edges.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["source"] != r["target"] and int(r.get("weight") or 0) >= args.min_cite:
                related.add(tuple(sorted((r["source"], r["target"]))))
    by_term: dict[str, list[dict]] = defaultdict(list)
    for line in log.lines(out / "terms.jsonl", "정의어"):
        t = json.loads(line)
        if t.get("borrows") or re.search(r"(?:령|규칙|조례|고시)으로\s*정하는", t["term"]):
            continue  # "「X법」 제2조에 따른 Y" 처럼 빌려 쓴 정의는 충돌 아님
        dtx = t.get("definition_text") or ""
        if len(dtx) < 90 and re.search(r"(?:에\s*따른|에서\s*정한|와\s*같은)\s*[^.]{0,30}(?:을|를)\s*말한다", dtx):
            continue  # "제6조제9호에 따른 항공기를 말한다" = 같은 정의를 가리킴 (충돌 아님)
        t["scope2"] = legal.definition_scope(t.get("definition_text") or "")
        by_term[t["term"]].append(t)
    rows = []
    for term, ts in by_term.items():
        for i in range(len(ts)):
            for j in range(i + 1, len(ts)):
                a, b = ts[i], ts[j]
                if "provision" in (a["scope2"], b["scope2"]) or not (a.get("definition_text") and b.get("definition_text")):
                    continue  # 특정 조항 문구 풀이("법 제N조에서 'X'란")는 범위가 그 조항뿐, 정의문 없음은 비교 불가
                same_law = a["law_uid"] == b["law_uid"]
                if same_law and (art_of(a["defined_in"]) == art_of(b["defined_in"]) or "law" not in (a["scope2"], b["scope2"])):
                    continue  # 같은 조 안의 변형이거나, 장·절 한정 정의끼리는 범위가 다름
                if not same_law and tuple(sorted((a["law_uid"], b["law_uid"]))) not in related:
                    continue
                da, db = a.get("definition_text") or "", b.get("definition_text") or ""
                if da.replace(" ", "") == db.replace(" ", ""):
                    continue
                rows.append({"term": term, "a": a["defined_in"], "a_scope": a["scope2"], "b": b["defined_in"], "b_scope": b["scope2"],
                             "relation": "same_law" if same_law else ("parent_child" if laws.get(a["law_uid"], {}).get("parent_uid") == b["law_uid"]
                                                                      or laws.get(b["law_uid"], {}).get("parent_uid") == a["law_uid"] else "cites"),
                             "a_def": da[:200], "b_def": db[:200]})
    with (od / "term_scope_conflicts.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["term", "relation", "a", "a_scope", "b", "b_scope", "a_def", "b_def"])
        w.writeheader(); w.writerows(rows)
    stats["term_scope_conflicts"] = len(rows)
    stats.update({f"term_conflict_{k}": v for k, v in Counter(r["relation"] for r in rows).items()})

    md = ["# 법령 특유 구조 점검 (03d)", "", "| 항목 | 건수 |", "|---|---|"]
    md += [f"| {k} | {v:,} |" for k, v in sorted(stats.items())]
    md += ["", "## 자주 나오는 기간 표현", ""] + [f"- {k}: {v:,}" for k, v in period_phr.most_common(20)]
    md += ["", "## 읽는 법",
           "- mutatis_no_target: 준용 문구는 있는데 대상 조문을 규칙으로 못 찾음 (LLM refcheck 대상)",
           "- ultra_vires_candidates: 하위법령이 근거로 든 상위 조문에 위임 문구가 없음. 조문 번호 개정으로 어긋난 경우가 많다 (03e 로 시점 확인)",
           "- term_scope_conflicts: 서로 인용하거나 법-시행령 관계인 법령에서 같은 용어를 다르게 정의",
           "- cc_annotation: 법령 본문에 붙은 위헌 표시만. 헌재 결정례 전체는 01c_ccourt.py 로 받아 ccourt.jsonl 로 병합"]
    (od / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False), file=sys.stderr)


if __name__ == "__main__":
    main()
