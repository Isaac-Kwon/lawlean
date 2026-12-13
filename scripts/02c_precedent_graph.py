#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 2c: precedent → statute (with the version in force) and precedent → precedent graph.

Input: docs_precedent.jsonl, parsed/J*.json (01b), laws.jsonl (01), and a bare clone of legalize-kr
       (git clone --bare https://github.com/legalize-kr/legalize-kr).
Output: edges_precedent.jsonl (J → current L… or old version L…@MST; J → J), versions/ (only the old
        versions precedents actually cite), precedent_graph_report.json
Version rule: "…개정되기 전의 것" → last version before that date; "…개정된 것" → up to that date;
no date → up to the decision date. Versions before 1970 cannot be told apart (ambiguous).
If no version is found the edge is flagged (version_note), never replaced by current text.
Usage: python scripts/02c_precedent_graph.py --out out --history-git data/legalize-kr.git

[한국어]
2c단계: 판례 → 법령(판본 포함) / 판례 → 판례 관계도.

입력: out/docs_precedent.jsonl, out/parsed/J*.json (01b), out/laws.jsonl (01),
      legalize-kr bare clone (git clone --bare https://github.com/legalize-kr/legalize-kr)
출력:
  edges_precedent.jsonl     J → L(현행) / L…@MST(옛 판본) 참조, J → J 참조판례
  versions/                 판례가 실제로 인용한 옛 판본만 꺼내 둔 것
     docs_versions.jsonl, units_versions.jsonl, parsed/L{id}@{MST}.json
  precedent_graph_report.json

판본 결정 규칙
  '(YYYY. M. D. … 개정되기 전의 것)'  → 그 날짜 '이전' 마지막 판본
  '(YYYY. M. D. … 개정된 것)' 등        → 그 날짜까지의 마지막 판본
  날짜 없음                             → 선고일까지의 마지막 판본 [추정: 재판 당시 법 적용]
  선택된 판본이 현행(HEAD)과 같으면 현행 uid(L…)를 쓴다.
  1970-01-01 이전 공포 판본은 git 날짜가 고정돼 있어 구분 불가 → ambiguous.

사용: python scripts/02c_precedent_graph.py --out out --history-git data/legalize-kr.git
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.platform import log  # noqa: E402

from lawlean.corpus.ids import label_ko, make_uid, normalize_title  # noqa: E402
from lawlean.corpus.precedent_refs import parse_ref_articles, parse_ref_cases  # noqa: E402
from lawlean.quality import dates  # noqa: E402


def walk(doc_uid: str, node: dict, parts=None):
    p = (parts or []) + [(node["kind"], node["num"], node["branch"])]
    yield make_uid(doc_uid, p), node, p
    for c in node["children"]:
        yield from walk(doc_uid, c, p)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--history-git", required=True, type=Path)
    ap.add_argument("--limit", type=int, default=0)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    out = args.out
    vdir = out / "versions"
    (vdir / "parsed").mkdir(parents=True, exist_ok=True)

    laws = [json.loads(l) for l in (out / "laws.jsonl").open(encoding="utf-8")]
    by_file = {l["file"]: l for l in laws}
    cur_index: dict[str, list[dict]] = defaultdict(list)
    for l in laws:
        cur_index[l["title_norm"]].append(l)
        if l.get("original_title"):
            cur_index[normalize_title(l["original_title"])].append(l)
    for l in laws:
        if l["kind"] == "헌법":
            cur_index["헌법"].append(l)
    cur_units: set[str] = set()
    for line in log.lines(out / "units.jsonl", "법령 단위 읽기"):
        cur_units.add(json.loads(line)["uid"])

    gpath = out / "aliases_global.json"
    global_alias = json.loads(gpath.read_text(encoding="utf-8")) if gpath.exists() else {}
    print("git 이력 색인 …", flush=True)
    hist, no_history = dates.open_history(args.history_git, out / "history_log.txt")
    if hist is None:
        print(f"{no_history} — statute references get no version or target (version_note history_unavailable)",
              file=sys.stderr)
        hist = dates.NoHistory()

    precs = [json.loads(l) for l in (out / "docs_precedent.jsonl").open(encoding="utf-8")]
    if args.limit:
        precs = precs[: args.limit]
    case_index: dict[str, list[dict]] = defaultdict(list)
    for p in precs:
        case_index[p["case_no"].replace(" ", "")].append(p)

    stats = Counter()
    unresolved_names = Counter()
    versions: dict[tuple[str, str], str | None] = {}   # (path, commit) → version uid prefix
    version_units: dict[str, set[str]] = {}
    vdocs_f = (vdir / "docs_versions.jsonl").open("w", encoding="utf-8")
    vunits_f = (vdir / "units_versions.jsonl").open("w", encoding="utf-8")
    edges_f = (out / "edges_precedent.jsonl").open("w", encoding="utf-8")

    def version_uid(path: str, commit: str) -> str | None:
        key = (path, commit)
        if key in versions:
            return versions[key]
        doc = hist.materialize(commit, path)
        if not doc:
            versions[key] = None
            return None
        m = doc["meta"]
        lid, mst = str(m.get("법령ID", "")).strip(), str(m.get("법령MST", "")).strip()
        vuid = f"L{lid}@{mst}"
        versions[key] = vuid
        units = {vuid}
        for a in doc["articles"]:
            for uid, node, parts in walk(vuid, a):
                units.add(uid)
                vunits_f.write(json.dumps({"uid": uid, "law_uid": vuid, "kind": node["kind"],
                                           "label_ko": f"{m.get('제목')}({m.get('공포일자')}) " + "".join(label_ko(*x) for x in parts),
                                           "text": node["text"], "deleted": node["deleted"]}, ensure_ascii=False) + "\n")
        version_units[vuid] = units
        vdocs_f.write(json.dumps({"uid": vuid, "law_id": lid, "mst": mst, "title": m.get("제목"), "kind": m.get("법령구분"),
                                  "promulgated": str(m.get("공포일자", "")), "effective": str(m.get("시행일자", "")),
                                  "path": path, "commit": commit}, ensure_ascii=False) + "\n")
        (vdir / "parsed" / f"{vuid}.json").write_text(json.dumps(doc, ensure_ascii=False, default=str), encoding="utf-8")
        stats["versions_materialized"] += 1
        return vuid

    def pick_path(name: str, cutoff: str) -> tuple[str | None, bool]:
        """이름 → 파일 경로. 현행 제목 색인 → 이력 제목 색인. 반환 (path, 모호여부)."""
        cands = [l["file"] for l in cur_index.get(normalize_title(name), [])]
        cands += [p for p in hist.find_paths(name) if p not in cands]
        if not cands and name.startswith("구") and len(name) > 2:   # '구민법' 처럼 붙여 쓴 경우
            return pick_path(name[1:], cutoff)
        if not cands:   # 전역 약칭표 (02a) — '보조금법' 등
            m_ = re.match(r"^(.*?)(시행령|시행규칙)?$", normalize_title(name))
            if m_.group(1) in global_alias:
                return pick_path(global_alias[m_.group(1)] + (" " + m_.group(2) if m_.group(2) else ""), cutoff)
        if not cands:
            return None, False
        # 같은 이름 후보가 여럿이면 (예: 민사소송법 = 현행 법률 / 1948 군정법령)
        # 기준일에 판본이 있는 것 → 법령구분이 '법률'·'시행령' 등 일반형 → 이력이 긴 것 순
        def score(p: str):
            alive = hist.version_at(p, cutoff, "at") is not None
            kind_ok = not any(x in p for x in ("군정", "조선총독부", "각령"))
            return (alive, kind_ok, len(hist.by_path.get(p, ())))
        cands.sort(key=score, reverse=True)
        amb = len(cands) > 1 and score(cands[0]) == score(cands[1])
        return cands[0], amb

    for n, p in enumerate(log.track(precs, desc="판례"), 1):
        log.say(2, f"[판례] {p['uid']} {p['court']} {p['decided']} {p['case_no']}")
        doc = json.loads((out / "parsed" / f"{p['uid']}.json").read_text(encoding="utf-8"))
        holdings = {h for h, _ in doc["holdings"]}
        decided = p["decided"] or "9999-12-31"
        for group, text in doc["ref_articles"]:
            for r in parse_ref_articles(text if group == 0 else f"[{group}] {text}"):
                src = f"{p['uid']}.H{r.group}" if r.group in holdings and r.group else p["uid"]
                cutoff = r.cutoff or decided
                mode = r.cutoff_mode if r.cutoff else "at"
                path, amb = pick_path(r.law_name, cutoff)
                e = {"src": src, "kind": "ref", "via": "precedent", "surface": f"{'구 ' if r.old else ''}{r.law_name} {r.surface}",
                     "law_name": r.law_name, "old": r.old, "cutoff": cutoff, "cutoff_mode": r.cutoff_mode,
                     "ambiguous": amb, "dst": None}
                if not path:
                    unresolved_names[r.law_name] += 1
                    stats["ref_unresolved_name"] += 1
                    edges_f.write(json.dumps(e, ensure_ascii=False) + "\n")
                    continue
                if not hist.by_path.get(path):
                    # git 이력에 없는 경로: 현행본으로 대신하지 않는다 (그 시점 판본을 알 수 없음 → 표시만)
                    stats["ref_no_history"] += 1
                    e["ambiguous"] = True
                    e["version_note"] = "history_unavailable" if no_history else "no_history"
                    e["version_of"] = by_file[path]["uid"] if path in by_file else None
                    edges_f.write(json.dumps(e, ensure_ascii=False) + "\n")
                    continue
                else:
                    commit = hist.version_at(path, cutoff, mode)
                    if commit is None:
                        # 인용 시점이 git 이력의 첫 판본보다 앞섬 → 체인의 가장 오래된 판본으로, 표시
                        stats["ref_no_version_before_cutoff"] += 1
                        e["ambiguous"] = True
                        e["version_note"] = "before_first_version"
                        commit = hist.by_path[path][0][1]
                    if cutoff < "1970-01-02":
                        e["ambiguous"] = True  # 1970 이전 판본은 git 날짜로 구분 불가
                        e.setdefault("version_note", "pre_1970_date")
                    if hist.is_head(path, commit) and path in by_file:
                        base = by_file[path]["uid"]
                        pool = cur_units
                        stats["ref_current"] += 1
                    else:
                        base = version_uid(path, commit)
                        if base is None:
                            stats["ref_version_missing"] += 1
                            edges_f.write(json.dumps(e, ensure_ascii=False) + "\n")
                            continue
                        pool = version_units[base]
                        stats["ref_old_version"] += 1
                        e["version_of"] = by_file[path]["uid"] if path in by_file else None
                parts = list(r.parts)
                tgt = make_uid(base, parts)
                if tgt not in pool:
                    e["dst_missing"] = tgt
                    while parts and make_uid(base, parts) not in pool:
                        parts.pop()
                    tgt = make_uid(base, parts) if parts else base
                    stats["ref_missing_unit"] += 1
                e["dst"] = tgt
                log.say(3, f"  {src} \"{e['surface']}\" → {tgt}" + (" (옛 판본)" if "@" in tgt else ""))
                stats["ref_resolved"] += 1
                edges_f.write(json.dumps(e, ensure_ascii=False) + "\n")

        for group, text in doc["ref_cases"]:
            src = f"{p['uid']}.H{group}" if group in holdings and group else p["uid"]
            for c in parse_ref_cases(text):
                cands = case_index.get(c["case_no"], [])
                exact = [x for x in cands if x["decided"] == c["date"]]
                hit = exact or (cands if len(cands) == 1 else [])
                edges_f.write(json.dumps({"src": src, "kind": "case", "surface": c["surface"], "court": c["court"],
                                          "date": c["date"], "case_no": c["case_no"],
                                          "dst": hit[0]["uid"] if hit else None,
                                          "ambiguous": len(hit) > 1}, ensure_ascii=False) + "\n")
                stats["case_" + ("resolved" if hit else "unresolved")] += 1
        if n % 10000 == 0:
            print(f"  {n}/{len(precs)} {dict(stats)}", flush=True)

    hist.close()
    edges_f.close(); vdocs_f.close(); vunits_f.close()
    stats["unresolved_name_kinds"] = len(unresolved_names)
    (out / "unresolved_names_precedent.json").write_text(
        json.dumps(unresolved_names.most_common(), ensure_ascii=False, indent=1), encoding="utf-8")
    report = {**stats, **({"history": no_history} if no_history else {})}
    (out / "precedent_graph_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
