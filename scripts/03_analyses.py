#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 3: rule-based analyses on the graph (no LLM). Output: out/analysis/
  broken_refs, delegation_gaps, unanchored_subordinate, sanction_map, unsanctioned_duties, term_conflicts,
  hub_laws, open_texture, pilot_candidates, pending_changes (.csv) and summary.md. See INSTRUCTIONS §6.
Usage: python scripts/03_analyses.py --out out [--today 2026-12-09]

broken_refs.csv columns (G7.2; every row is a review candidate, not an error):
  src, law, surface, target, reason, via, start   the reference (reason: 삭제된 조문 = target exists and is deleted,
                                                  없는 단위 = no such unit; start = offset in the source text)
  kind          deleted | missing
  src_in_force  status of the citing law's pinned text on --today: in_force | pending | unavailable | repealed | unknown
  tgt_in_force  the same for the cited law (lawlean.quality.dates, Q1.1 date table)
  legacy        the citing law was promulgated before 1948-07-17
  grade, cause  confirmed | likely | candidate | withdrawn, by rule (lawlean/graph/broken.py), from the audit of
                2026-12-13: withdrawn = legacy instrument, text not in force on --today, cited law without articles,
                items held in an image or table, deliberate pre-amendment citation; confirmed = deleted target (95% of
                40 read by hand genuine) or a missing unit in a law written by name (11 of 12); likely = missing unit
                in the parent law (via 법/영/같은 법); candidate = missing unit inside one law (1 of 24 genuine before
                the G7.1 fixes). summary.md gives the counts of every split.

[한국어]
3단계: 관계도 위에서 바로 할 수 있는 규칙 기반 분석 (LLM 불필요).

출력: out/analysis/
  broken_refs.csv         삭제된 조문·존재하지 않는 단위를 가리키는 참조 (입법 오류/개정 누락 후보)
  delegation_gaps.csv     하위법령 위임 문구가 있는데 하위법령 어디서도 그 조문을 인용하지 않는 곳
  unanchored_subordinate.csv  하위법령이 인용하는 모법 조문에 위임 문구가 없는 곳 (위임 근거 확인 대상)
  sanction_map.csv        벌칙·과태료 조문 → 위반 대상 조문
  unsanctioned_duties.csv 의무/금지 문구가 있지만 같은 법 제재 조문이 가리키지 않는 조문
  term_conflicts.csv      같은 용어를 서로 다르게 정의한 법령들
  hub_laws.csv            다른 법령에서 많이 인용되는 법령 (형식화 우선순위 후보)
  open_texture.csv        불확정 개념 빈도
  pilot_candidates.csv    시범 형식화 후보 (작고, 외부 의존 적고, 정의 조문 있는 법률)
  pending_changes.csv     시행일이 기준일 이후인 법령 (개정 미시행)
  summary.md

사용: python scripts/03_analyses.py --out out [--today 2026-12-09]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.platform import runfiles  # noqa: E402
from lawlean.graph import broken as brk  # noqa: E402
from lawlean.llmops import runs  # noqa: E402
from lawlean.platform import log  # noqa: E402
from lawlean.quality import dates  # noqa: E402
from lawlean.corpus.parents import load_laws  # noqa: E402

OPEN_TEXTURE = ["정당한 사유", "정당한 이유", "부득이한", "상당한", "현저히", "현저한", "적절한", "합리적",
                "필요한 경우", "필요하다고 인정", "공익", "중대한", "선량한 풍속", "사회질서", "신의",
                "지체 없이", "즉시", "명백히", "충분한"]
RE_DUTY = re.compile(r"(?:하여야|해야)\s*한다|아니\s*된다|못한다")
RE_SANCTION_TITLE = re.compile(r"벌칙|과태료|과징금|양벌|이행강제금")


def write_csv(path: Path, header: list[str], rows) -> int:
    n = 0
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        for r in rows:
            w.writerow(r)
            n += 1
    return n


GRAPH_FILES = ["laws.jsonl", "units.jsonl", "edges.jsonl", "terms.jsonl", "term_uses.jsonl", "law_edges.csv", "law_order.json"]
BROKEN_HEADER = ["src", "law", "surface", "target", "reason", "via", "start", "kind", "src_in_force", "tgt_in_force",
                 "legacy", "grade", "cause"]


def grade_broken(broken: list, out: Path, laws: dict, ld, today: str) -> list:
    """Rows of broken_refs.csv: the edge columns of the first pass plus kind, in-force state of both laws on `today`,
    legacy and grade (lawlean.graph.broken holds the rules)."""
    need_src = {r[0] for r in broken}
    anc: dict[str, set] = {}
    for r in broken:
        p = r[3].split(".")
        anc[r[3]] = {".".join(p[:k]) for k in range(2, len(p))}
    need = need_src | set().union(*anc.values()) if anc else need_src
    text: dict[str, str] = {}
    for line in log.lines(out / "units.jsonl", "원문 읽기"):
        if line[9:line.index('"', 9)] in need:
            u = json.loads(line)
            text[u["uid"]] = u.get("text") or ""
    rows = []
    for src, law, surface, target, reason, via, start in broken:
        s_law, t_law = src.split(".")[0], target.split(".")[0]
        sl, tl = laws.get(s_law, {}), laws.get(t_law, {})
        kind = brk.kind_of(reason)
        s_st, t_st = ld.status_at(s_law, today), ld.status_at(t_law, today)
        legacy = brk.is_legacy(ld.promulgated(s_law), sl.get("kind"))
        cue = kind == "deleted" and start != "" and brk.has_old_cue(text.get(src, ""), int(start), surface)
        img = kind == "missing" and brk.in_image_or_table([text.get(u, "") for u in sorted(anc[target])])
        g, cause = brk.grade(kind=kind, via=via, src_status=s_st, tgt_status=t_st, legacy=legacy,
                             tgt_empty=bool(tl) and tl["n_articles"] - tl["n_deleted_articles"] <= 0,
                             tgt_in_image=img, old_cue=cue)
        rows.append([src, law, surface, target, reason, via, start, kind, s_st, t_st, str(legacy).lower(), g, cause])
    return rows


def broken_summary(rows: list, today: str) -> list[str]:
    """summary.md section: counts of broken_refs.csv per kind, in-force state of both laws, legacy and grade."""
    h = {k: i for i, k in enumerate(BROKEN_HEADER)}
    key = lambda r: (r[h["kind"]], r[h["src_in_force"]], r[h["tgt_in_force"]], r[h["legacy"]], r[h["grade"]])  # noqa: E731
    split = Counter(key(r) for r in rows)
    both = [r for r in rows if r[h["src_in_force"]] == r[h["tgt_in_force"]] == "in_force" and r[h["legacy"]] == "false"]
    out = ["", "## References to deleted or non-existent units (broken_refs.csv)", "",
           f"Every row is a review candidate, not an error. Reference date {today}. {len(rows)} rows.",
           "The rules for the columns and the grades are in lawlean/graph/broken.py and the docstring of this script.",
           "", "Rows by kind and grade:", "", "| kind | confirmed | likely | candidate | withdrawn | all |", "|---|---|---|---|---|---|"]
    for kind in ("deleted", "missing"):
        n = Counter(r[h["grade"]] for r in rows if r[h["kind"]] == kind)
        out.append(f"| {kind} | " + " | ".join(str(n[g]) for g in brk.GRADES) + f" | {sum(n.values())} |")
    out += ["", f"Both laws in force on the reference date and not legacy: {len(both)} rows "
            + ", ".join(f"{g} {n}" for g, n in sorted(Counter(r[h['grade']] for r in both).items())) + ".",
            "", "Every split (kind, src_in_force, tgt_in_force, legacy, grade):", "",
            "| kind | src_in_force | tgt_in_force | legacy | grade | rows |", "|---|---|---|---|---|---|"]
    out += [f"| {' | '.join(k)} | {n} |" for k, n in sorted(split.items())]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--today", default=dt.date.today().isoformat())
    ap.add_argument("--graph", type=Path, help="stage 02 run directory: its laws, units, edges, terms, term_uses, "
                    "law_edges.csv and law_order.json are copied into --out first (their hashes go in the manifest)")
    ap.add_argument("--note", default="", help="free text for the manifest")
    ap.add_argument("--supersedes", default="", help="run id this run replaces, for the manifest")
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    out = args.out
    inputs: list[dict] = []
    if args.graph:
        out.mkdir(parents=True, exist_ok=True)
        for name in GRAPH_FILES:
            src = runfiles.locate(args.graph.resolve(), name, parents=True) or args.graph / name
            shutil.copyfile(src, out / name)
            inputs.append({"type": "run", "run_id": runfiles.run_id_of(src) or args.graph.name, "file": name, "copied_to": name,
                           "sha256": runs.sha256(out / name)})
    ad = out / "analysis"
    ad.mkdir(exist_ok=True)

    laws = {l["uid"]: l for l in load_laws(out / "laws.jsonl")}
    ld = dates.LawDates.for_run(out, laws.values())
    title = lambda u: laws.get(u.split(".")[0], {}).get("title", "?")  # noqa: E731

    # --- 단위 정보 (삭제 여부, 조 제목, 의무 문구, 불확정 개념) ---
    deleted: set[str] = set()
    art_title: dict[str, str] = {}
    duty_arts: set[str] = set()
    art_text: dict[str, list[str]] = defaultdict(list)
    ot_total: Counter = Counter()
    ot_law: dict[str, Counter] = defaultdict(Counter)
    for line in log.lines(out / "units.jsonl", "단위"):
        u = json.loads(line)
        if u["deleted"]:
            deleted.add(u["uid"])
        art = ".".join(u["uid"].split(".")[:2])
        if u["kind"] == "article":
            art_title[art] = u["title"]
        if RE_DUTY.search(u["text"]):
            duty_arts.add(art)
        for p in OPEN_TEXTURE:
            if p in u["text"]:
                ot_total[p] += 1
                ot_law[u["law_uid"]][p] += 1

    # --- 간선 한 번 훑기 ---
    broken, deleg_by_art, sanction_rows = [], defaultdict(set), []
    cited_from_sub: dict[str, set] = defaultdict(set)   # 모법 조 → 인용하는 하위법령 단위
    sanctioned: set[str] = set()
    law_in = Counter()
    mutatis_law = Counter()
    for line in log.lines(out / "edges.jsonl", "참조"):
        e = json.loads(line)
        src_law = e["src"].split(".")[0]
        src_art = ".".join(e["src"].split(".")[:2])
        if e["kind"] == "delegation":
            deleg_by_art[src_art].add(e.get("dst_law") or "")
            continue
        if e["kind"] == "mutatis":
            mutatis_law[src_law] += 1
            continue
        if e["kind"] != "ref" or not e.get("dst"):
            continue
        dst = e["dst"]
        dst_law = dst.split(".")[0]
        dst_art = ".".join(dst.split(".")[:2])
        reason = brk.is_broken(e, deleted)
        if reason:
            broken.append([e["src"], title(e["src"]), e["surface"], e.get("dst_missing") or dst, reason, e["via"],
                           e.get("start", "")])
        if dst_law != src_law:
            law_in[dst_law] += 1
            if laws.get(src_law, {}).get("parent_uid") == dst_law or laws.get(src_law, {}).get("law_uid_root") == dst_law:
                cited_from_sub[dst_art].add(e["src"])
        if RE_SANCTION_TITLE.search(art_title.get(src_art, "")) and dst_law == src_law and dst_art != src_art:
            sanction_rows.append([e["src"], title(e["src"]), art_title.get(src_art, ""), dst, e["surface"]])
            sanctioned.add(dst_art)

    stats = {}
    broken_rows = grade_broken(broken, out, laws, ld, args.today)
    stats["broken_refs"] = write_csv(ad / "broken_refs.csv", BROKEN_HEADER, broken_rows)
    stats.update({"broken_refs_" + g: n for g, n in Counter(r[BROKEN_HEADER.index("grade")] for r in broken_rows).items()})
    # 위임 공백: 위임 문구가 있는 조문인데 하위법령에서 인용 없음
    gaps = []
    for art, subs in deleg_by_art.items():
        if not any(subs):
            continue  # 하위법령이 저장소에 없는 경우는 따로 셈
        if art not in cited_from_sub:
            gaps.append([art, title(art), art_title.get(art, ""), ";".join(sorted(s for s in subs if s))])
    stats["delegation_gaps"] = write_csv(ad / "delegation_gaps.csv", ["article", "law", "title", "subordinate"], gaps)
    stats["delegating_articles"] = len(deleg_by_art)
    unanch = [[art, title(art), art_title.get(art, ""), len(srcs), ";".join(sorted(srcs)[:5])]
              for art, srcs in cited_from_sub.items() if "." in art and art not in deleg_by_art and art not in deleted]
    stats["unanchored_subordinate"] = write_csv(ad / "unanchored_subordinate.csv",
                                                ["parent_article", "law", "title", "n_citing", "citing_examples"], unanch)
    stats["sanction_edges"] = write_csv(ad / "sanction_map.csv", ["sanction_unit", "law", "sanction_title", "violated", "surface"], sanction_rows)
    uns = [[a, title(a), art_title.get(a, "")] for a in sorted(duty_arts)
           if a not in sanctioned and a not in deleted and not RE_SANCTION_TITLE.search(art_title.get(a, ""))
           and laws.get(a.split(".")[0], {}).get("kind") == "법률"]
    stats["unsanctioned_duties_in_statutes"] = write_csv(ad / "unsanctioned_duties.csv", ["article", "law", "title"], uns)

    # 정의어 충돌
    defs: dict[str, dict[str, str]] = defaultdict(dict)
    for line in log.lines(out / "terms.jsonl", "정의어"):
        t = json.loads(line)
        if t["form"] == "main" and t.get("definition_text"):  # delegation_fill 은 제외
            body = re.sub(r"^.*?(?:이)?란\s*", "", t["definition_text"])
            defs[t["term"]][t["law_uid"]] = body
    conf = []
    for term, m in defs.items():
        variants = Counter(m.values())
        if len(variants) > 1:
            conf.append([term, len(m), len(variants), " | ".join(f"{title(u)}: {b[:80]}" for u, b in list(m.items())[:4])])
    conf.sort(key=lambda r: -r[2])
    stats["term_conflicts"] = write_csv(ad / "term_conflicts.csv", ["term", "n_laws", "n_variants", "examples"], conf)

    stats["hub_laws"] = write_csv(ad / "hub_laws.csv", ["law", "title", "kind", "in_refs_from_other_laws"],
                                  [[u, laws[u]["title"], laws[u]["kind"], c] for u, c in law_in.most_common(300) if u in laws])
    stats["open_texture_kinds"] = write_csv(ad / "open_texture.csv", ["phrase", "units"], ot_total.most_common())

    # 시범 후보: 법률, 조문 10~40개, 정의 조문 보유, 외부 참조 적음, 시행 중
    ext_out = Counter()
    for line in (out / "law_edges.csv").open(encoding="utf-8"):
        s, t_, typ, w = line.rstrip("\n").split(",")[:4]
        if typ == "ref":
            ext_out[s] += int(w)
    has_def = {t.split("#")[0] for t in (json.loads(l)["id"] for l in (out / "terms.jsonl").open(encoding="utf-8"))}
    pilots = []
    for u, l in laws.items():
        n = l["n_articles"] - l["n_deleted_articles"]
        if l["kind"] == "법률" and 10 <= n <= 40 and u in has_def and l["status"] == "시행":
            pilots.append([u, l["title"], n, ext_out[u], law_in[u], mutatis_law[u]])
    pilots.sort(key=lambda r: (r[3], -r[4]))
    stats["pilot_candidates"] = write_csv(ad / "pilot_candidates.csv",
                                          ["law", "title", "articles", "out_refs_to_other_laws", "in_refs", "mutatis"], pilots[:200])
    pend = [[u, l["title"], ld.effective(u), ld.promulgated(u)] for u, l in laws.items() if ld.effective(u) > args.today]
    stats["pending_changes"] = write_csv(ad / "pending_changes.csv", ["law", "title", "effective", "promulgated"], sorted(pend, key=lambda r: r[2]))

    md = ["# 규칙 기반 분석 요약", "", f"기준일 {args.today}, 법령 {len(laws)}건", ""]
    md += [f"- {k}: {v}" for k, v in stats.items()]
    md += broken_summary(broken_rows, args.today)
    md += ["", "## 많이 인용되는 법령 (상위 15)"] + [f"- {laws[u]['title']}: {c}" for u, c in law_in.most_common(15) if u in laws]
    md += ["", "## 불확정 개념 (상위 10)"] + [f"- {p}: {c}" for p, c in ot_total.most_common(10)]
    md += ["", "## 시범 형식화 후보 (외부 의존 적은 순 상위 15)"] + [f"- {r[1]} ({r[2]}개 조, 외부참조 {r[3]})" for r in pilots[:15]]
    (ad / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    outputs = sorted(p for p in ad.iterdir() if p.is_file())
    runs.write_manifest(out, "analyses", params={"command": " ".join(sys.argv), "today": args.today, "note": args.note,
                                                 "supersedes": args.supersedes, "stats": stats},
                        inputs=inputs, outputs=outputs)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
