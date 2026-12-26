#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 3b: analyses across administrative rules, ordinances and precedents (no LLM). Output: out/analysis_ext/
  delegation_chain, ordinance_coverage(+_by_gov), admrule_notice_links, stale_refs_lower, ordinance_families,
  precedent_article_citations, precedent_law_citations, precedent_hubs, precedent_open_texture (.csv), summary.md
Usage: python scripts/03b_ext_analyses.py --out out

[한국어]
3b단계: 행정규칙·자치법규·판례까지 묶은 분석 (규칙 기반, LLM 불필요).

출력: out/analysis_ext/
  delegation_chain.csv          위임 문구가 있는 법령 조문별로 시행령/시행규칙/행정규칙/자치법규 중 어디서 인용되는가
  ordinance_coverage.csv        '조례로 정한다' 조문별 — 조례를 둔 지자체 수 / 대상 지자체 수
  ordinance_coverage_by_gov.csv 지자체별 — 조례 위임 조문 중 인용한 비율
  admrule_notice_links.csv      '정하여 고시' 조문 → 그 조문을 인용하는 행정규칙
  stale_refs_lower.csv          행정규칙·자치법규가 없는/삭제된 법령 조문을 인용 (상위법 개정 미반영 후보)
  ordinance_families.csv        지자체 이름을 뗀 같은 이름 조례 묶음 (표준조례 편차 비교용)
  precedent_article_citations.csv  조문별 판례 인용 수 (현행/옛 판본 구분)
  precedent_law_citations.csv      법령별 판례 인용 수, 옛 판본 비율
  precedent_hubs.csv            많이 인용되는 판례
  precedent_open_texture.csv    판시사항에 나오는 불확정 개념 × 조문
  summary.md

사용: python scripts/03b_ext_analyses.py --out out
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.platform import log  # noqa: E402
from lawlean.corpus.parents import load_laws  # noqa: E402

OPEN_TEXTURE = ["정당한 사유", "정당한 이유", "부득이한", "상당한", "현저히", "현저한", "합리적", "사회통념",
                "신의성실", "선량한 풍속", "공공복리", "중대한 과실", "업무상", "고의", "지체 없이"]
RE_NOTICE = re.compile(r"정하여\s*고시|고시로\s*정|고시하는\s*바에\s*따라")
RE_SIDO_ONLY = re.compile(r"시ㆍ도(?:의)?\s*조례")
RE_SIGUNGU = re.compile(r"시ㆍ군ㆍ구(?:의)?\s*조례|시ㆍ군(?:의)?\s*조례")


def jl(p: Path):
    if p.exists():
        for line in log.lines(p):
            yield json.loads(line)


def art_of(uid: str) -> str:
    return ".".join(uid.split(".")[:2])


def write_csv(path: Path, header, rows) -> int:
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        n = 0
        for r in rows:
            w.writerow(r)
            n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    out = args.out
    ad = out / "analysis_ext"
    ad.mkdir(exist_ok=True)
    stats: dict[str, int | float] = {}

    laws = {l["uid"]: l for l in load_laws(out / "laws.jsonl")}
    ords = {d["uid"]: d for d in jl(out / "docs_ordinance.jsonl")}
    adms = {d["uid"]: d for d in jl(out / "docs_admrule.jsonl")}
    precs = {d["uid"]: d for d in jl(out / "docs_precedent.jsonl")}
    title = lambda u: (laws.get(u.split(".")[0].split("@")[0]) or {}).get("title", "?")  # noqa: E731

    # --- 법령 조문 텍스트 정보 ---
    art_title, deleted, notice_arts, ord_level = {}, set(), set(), {}
    for u in jl(out / "units.jsonl"):
        a = art_of(u["uid"])
        if u["kind"] == "article":
            art_title[a] = u["title"]
        if u["deleted"]:
            deleted.add(u["uid"])
        if RE_NOTICE.search(u["text"]):
            notice_arts.add(a)
        if "조례" in u["text"]:
            if RE_SIGUNGU.search(u["text"]):
                ord_level[a] = "기초"
            elif RE_SIDO_ONLY.search(u["text"]) and a not in ord_level:
                ord_level[a] = "광역"

    # --- 위임 ---
    deleg: dict[str, set[str]] = defaultdict(set)   # art → {대통령령, 조례 …}
    for e in jl(out / "edges.jsonl"):
        if e["kind"] == "delegation":
            deleg[art_of(e["src"])].add("조례" if e["to"] == "조례" else ("고시" if e["to"] == "고시" else "하위법령"))
    for a in notice_arts:
        deleg[a].add("고시")

    # --- 인용 수집 ---
    cited_by: dict[str, Counter] = defaultdict(Counter)  # 법령 조 → {시행령, 행정규칙, 자치법규, 판례}
    ord_citers: dict[str, set] = defaultdict(set)         # 법령 조 → {(광역,기초)}
    adm_citers: dict[str, set] = defaultdict(set)
    for e in jl(out / "edges.jsonl"):
        if e["kind"] == "ref" and e.get("dst", "") and e["dst"].split(".")[0] != e["src"].split(".")[0]:
            src_law = laws.get(e["src"].split(".")[0], {})
            if src_law.get("parent_uid") == e["dst"].split(".")[0] or src_law.get("law_uid_root") == e["dst"].split(".")[0]:
                cited_by[art_of(e["dst"])]["하위법령"] += 1
    stale = []
    for corpus, docs, citers in (("admrule", adms, adm_citers), ("ordinance", ords, ord_citers)):
        for e in jl(out / f"edges_{corpus}.jsonl"):
            if e["kind"] != "ref" or not e.get("dst") or not e["dst"].startswith("L"):
                continue
            a = art_of(e["dst"])
            d = docs.get(e["src"].split(".")[0], {})
            cited_by[a]["행정규칙" if corpus == "admrule" else "자치법규"] += 1
            citers[a].add((d.get("region"), d.get("local")) if corpus == "ordinance" else e["src"].split(".")[0])
            if e.get("dst_missing") or e["dst"] in deleted or a in deleted:
                stale.append([e["src"], d.get("title"), d.get("issuer"), e["surface"], e.get("dst_missing") or e["dst"],
                              "삭제된 조문" if (e["dst"] in deleted or a in deleted) else "없는 단위"])
    stats["stale_refs_lower"] = write_csv(ad / "stale_refs_lower.csv",
                                          ["src", "doc", "issuer", "surface", "target", "reason"], stale)

    chain = []
    for a, kinds in deleg.items():
        c = cited_by.get(a, Counter())
        chain.append([a, title(a), art_title.get(a, ""), "+".join(sorted(kinds)), c["하위법령"], c["행정규칙"], c["자치법규"],
                      "미인용" if not (c["하위법령"] or c["행정규칙"] or c["자치법규"]) else ""])
    stats["delegating_articles"] = write_csv(ad / "delegation_chain.csv",
                                             ["article", "law", "title", "delegates_to", "cited_by_subordinate",
                                              "cited_by_admrule", "cited_by_ordinance", "flag"], chain)
    stats["delegating_articles_uncited"] = sum(1 for r in chain if r[-1])

    # --- 조례 위임 커버리지 ---
    govs_all = {(d["region"], d["local"]) for d in ords.values() if d["kind"] == "조례" and d.get("local") != "_교육청"}
    govs_sido = {g for g in govs_all if g[1] == "_본청"}
    govs_sigungu = govs_all - govs_sido
    cov, by_gov = [], defaultdict(lambda: [0, 0])
    for a, kinds in deleg.items():
        if "조례" not in kinds or not a.startswith("L"):
            continue
        level = ord_level.get(a, "전체")
        target = govs_sido if level == "광역" else govs_sigungu if level == "기초" else govs_all
        have = ord_citers.get(a, set()) & target
        cov.append([a, title(a), art_title.get(a, ""), level, len(have), len(target),
                    round(len(have) / len(target), 3) if target else ""])
        for g in target:
            by_gov[g][1] += 1
            by_gov[g][0] += g in have
    cov.sort(key=lambda r: (r[6] if r[6] != "" else 1))
    stats["ordinance_delegations"] = write_csv(ad / "ordinance_coverage.csv",
                                               ["article", "law", "title", "level", "govs_citing", "govs_target", "ratio"], cov)
    write_csv(ad / "ordinance_coverage_by_gov.csv", ["region", "local", "cited", "delegations", "ratio"],
              sorted(([g[0], g[1], v[0], v[1], round(v[0] / v[1], 3) if v[1] else ""] for g, v in by_gov.items()),
                     key=lambda r: r[4] if r[4] != "" else 1))
    stats["governments"] = len(govs_all)

    # --- 고시 위임 → 행정규칙 ---
    rows = [[a, title(a), art_title.get(a, ""), len(adm_citers.get(a, ())),
             ";".join(sorted(adm_citers.get(a, ()))[:5])] for a in sorted(notice_arts)]
    stats["notice_delegations"] = write_csv(ad / "admrule_notice_links.csv",
                                            ["article", "law", "title", "n_admrules", "admrules"], rows)
    stats["notice_delegations_without_admrule"] = sum(1 for r in rows if r[3] == 0)

    # --- 같은 이름 조례 묶음 ---
    fam: dict[str, list] = defaultdict(list)
    for d in ords.values():
        t = d["title"]
        for pre in filter(None, [d.get("issuer"), d.get("region"), d.get("local") if d.get("local", "").startswith("_") is False else None]):
            if t.startswith(pre):
                t = t[len(pre):].strip()
                break
        fam[(d["kind"], re.sub(r"\s+", "", t))].append(d)
    rows = []
    for (kind, t), ds in fam.items():
        if len(ds) >= 5:
            n = [x.get("n_articles", 0) for x in ds]
            rows.append([kind, t, len(ds), min(n), statistics.median(n), max(n)])
    rows.sort(key=lambda r: -r[2])
    stats["ordinance_families_5plus"] = write_csv(ad / "ordinance_families.csv",
                                                  ["kind", "name_without_gov", "n_govs", "min_articles", "median_articles", "max_articles"], rows)

    # --- 판례 ---
    art_cit: dict[str, Counter] = defaultdict(Counter)
    law_cit: dict[str, Counter] = defaultdict(Counter)
    hub = Counter()
    ot_rows = Counter()
    holding_text = {}
    for u in jl(out / "units_precedent.jsonl"):
        if u["kind"] == "holding":
            holding_text[u["uid"]] = u["text"]
    n_ref = n_old = 0
    for e in jl(out / "edges_precedent.jsonl"):
        if e["kind"] == "case":
            if e.get("dst"):
                hub[e["dst"]] += 1
            continue
        if not e.get("dst"):
            continue
        n_ref += 1
        old = "@" in e["dst"].split(".")[0]
        n_old += old
        cur_law = e.get("version_of") or e["dst"].split(".")[0]
        key = (cur_law + "." + ".".join(e["dst"].split(".")[1:2])) if "." in e["dst"] else cur_law
        art_cit[key]["old" if old else "current"] += 1
        law_cit[cur_law]["old" if old else "current"] += 1
        h = holding_text.get(e["src"], "")
        for p in OPEN_TEXTURE:
            if p in h:
                ot_rows[(p, key)] += 1
    stats["precedent_refs_resolved"] = n_ref
    stats["precedent_refs_old_version_ratio"] = round(n_old / n_ref, 3) if n_ref else 0
    stats["precedent_article_rows"] = write_csv(
        ad / "precedent_article_citations.csv", ["article", "law", "title", "current_version", "old_versions", "total"],
        sorted(([a, title(a), art_title.get(a, ""), c["current"], c["old"], c["current"] + c["old"]] for a, c in art_cit.items()),
               key=lambda r: -r[5])[:5000])
    write_csv(ad / "precedent_law_citations.csv", ["law", "title", "current_version", "old_versions", "old_ratio"],
              sorted(([u, title(u), c["current"], c["old"], round(c["old"] / (c["current"] + c["old"]), 3)] for u, c in law_cit.items()),
                     key=lambda r: -(r[2] + r[3])))
    write_csv(ad / "precedent_hubs.csv", ["precedent", "court", "decided", "case_no", "title", "cited_by"],
              [[u, precs.get(u, {}).get("court"), precs.get(u, {}).get("decided"), precs.get(u, {}).get("case_no"),
                precs.get(u, {}).get("title"), c] for u, c in hub.most_common(1000)])
    write_csv(ad / "precedent_open_texture.csv", ["phrase", "article", "law", "n_holdings"],
              sorted(([p, a, title(a), c] for (p, a), c in ot_rows.items()), key=lambda r: -r[3]))

    md = ["# 확장 분석 요약 (행정규칙·자치법규·판례)", ""] + [f"- {k}: {v}" for k, v in stats.items()]
    md += ["", "## 판례가 가장 많이 인용한 조문 (상위 15)"]
    for a, c in sorted(art_cit.items(), key=lambda kv: -sum(kv[1].values()))[:15]:
        md.append(f"- {title(a)} {art_title.get(a, a)} ({a}): {sum(c.values())} (옛 판본 {c['old']})")
    md += ["", "## 조례 위임 이행률이 낮은 조문 (대상 지자체 대비, 하위 10)"]
    for r in cov[:10]:
        md.append(f"- {r[1]} {r[2]} ({r[0]}, {r[3]}): {r[4]}/{r[5]}")
    md += ["", "## 많이 쓰이는 표준형 조례 (지자체 수 상위 10)"] + [f"- {r[1]} ({r[0]}): {r[2]}곳, 조문 {r[3]}~{r[5]}개" for r in rows[:10]]
    (ad / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
