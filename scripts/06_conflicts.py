# SPDX-License-Identifier: Apache-2.0
"""Stage 6: conflict handling after detection / 6단계: 충돌 발견 이후 처리.

  collect  Gather conflict candidates from every detector, apply rule-based resolution
           (lex superior → explicit override → lex specialis → lex posterior), attach precedents
           citing either side. → OUT/conflicts/candidates.jsonl
           후보 출처: 용어 정의 충돌(03d), 위임 근거 없음(03d), 개정 누락(03e drift),
           LLM ir 의 issues, Lean 검사(05) 의 conflict 출력(있으면)
  report   After `04_llm_batch.py --task conflict`, merge the LLM review (formalization error vs real
           conflict, resolution, counterexample facts) and write a reader-friendly list.
           → OUT/conflicts/report.md, report.csv, conflicts.json (viewer 용)
           Ranked verdicts add probability columns; `--sort p|margin` orders by them (ordering, not calibrated figures).

Lean counterpart: lean/Lawlean/Legal.lean (Resolution, Resolves, Counterexample).

Usage / 사용:
  python scripts/06_conflicts.py collect --out out
  python scripts/04_llm_batch.py --out out --task conflict --all
  python scripts/06_conflicts.py report --out out
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.export import textref  # noqa: E402
from lawlean.llm import choices, ranked  # noqa: E402
from lawlean.platform import log  # noqa: E402
from lawlean.quality import dates  # noqa: E402

TIER = {"헌법": 0, "법률": 1, "대통령령": 2, "총리령": 3, "부령": 3, "대법원규칙": 3, "국회규칙": 3,
        "헌법재판소규칙": 3, "중앙선거관리위원회규칙": 3, "감사원규칙": 3}
RE_SPECIAL_DEFER = re.compile(r"다른\s*법률에\s*특별한\s*규정이\s*있는\s*경우를?\s*제외하고(?:는)?|다른\s*법률에\s*특별한\s*규정이\s*없으면")

# what may stand between a cited provision and "…에도 불구하고" besides further citations
RE_OVERRIDE_JOIN = re.compile(r"\s*(?:,|ㆍ|및|또는|와|과|부터|까지|내지|의\s*(?:각\s*)?규정|각\s*호|본문|단서|전단|후단|\([^()]*\))")
RE_OVERRIDE = re.compile(r"\s*에(?:도)?\s*불구하고")


def overridden(text: str, edges: list[dict]) -> list[dict]:
    """The reference edges of one unit whose citation is what "…에도 불구하고" sets aside."""
    spans = textref.spans(text, edges)
    cited = {sp[0]: sp[1] for sp in spans if sp}
    out = []
    for e, sp in zip(edges, spans):
        at = sp[1] if sp else None
        while at is not None:
            if RE_OVERRIDE.match(text, at):
                out.append(e)
                break
            rest = at + len(text[at:]) - len(text[at:].lstrip())
            join = RE_OVERRIDE_JOIN.match(text, at)
            at = cited.get(rest) or (join.end() if join else None)
    return out


def tier_of(law: dict) -> int:
    k = law.get("kind", "")
    if k in TIER:
        return TIER[k]
    if k.endswith("부령") or k.endswith("령"):
        return 3
    return {"admrule": 4, "ordinance": 5}.get(law.get("corpus", ""), 3)


def art_of(uid: str) -> str:
    p = uid.split(".")
    return ".".join(p[:2]) if len(p) >= 2 else uid


def collect(args) -> None:
    out = args.out
    laws = {l["uid"]: l for l in map(json.loads, (out / "laws.jsonl").open(encoding="utf-8"))}
    ld = dates.LawDates.for_run(out, laws.values())
    cands: list[dict] = []

    def add(kind: str, a: str, b: str, why: str, **extra) -> None:
        cands.append({"id": f"C{len(cands) + 1:06d}", "kind": kind, "a": a, "b": b, "why": why, **extra})

    lg, tp = out / "legal", out / "temporal"
    if (lg / "term_scope_conflicts.csv").exists():
        for r in csv.DictReader((lg / "term_scope_conflicts.csv").open(encoding="utf-8")):
            add("term_definition", r["a"], r["b"], f"같은 용어 '{r['term']}' 를 다르게 정의 ({r['relation']})",
                term=r["term"], a_text=r["a_def"], b_text=r["b_def"])
    if (lg / "ultra_vires.csv").exists():
        for r in csv.DictReader((lg / "ultra_vires.csv").open(encoding="utf-8")):
            up = r["cited_upper"].split()[0]
            add("delegation_scope", up, r["lower"], "하위법령이 근거로 든 상위 조문에 위임 문구 없음")
    if (tp / "drift.csv").exists():
        for r in csv.DictReader((tp / "drift.csv").open(encoding="utf-8")):
            if r["verdict"].startswith("drift"):
                add("amendment_drift", r["src"], r["target_missing"],
                    f"{r['removed_by_date']} 개정({r['removed_by'][:40]})으로 대상 조문이 없어졌는데 참조가 그대로",
                    removed_by_date=r["removed_by_date"])
    ird = out / "llm" / "ir"
    if ird.exists():
        for f in sorted(ird.glob("*.jsonl")):
            for line in f.open(encoding="utf-8"):
                r = json.loads(line)
                for iss in (r.get("result") or {}).get("issues") or []:
                    if isinstance(iss, str) and re.search(r"충돌|모순|상충|conflict|contradict", iss, re.I):
                        refs = re.findall(r"[LROJ]\d+\.A\d+(?:_\d+)?", iss)
                        add("llm_issue", r["key"], refs[0] if refs else "", iss[:300])
    for f in sorted((out / "lean_check").glob("*conflict*.jsonl")) if (out / "lean_check").exists() else []:
        for line in f.open(encoding="utf-8"):
            r = json.loads(line)
            add("lean_conflict", r.get("a", ""), r.get("b", ""), r.get("why", "Lean: Conflict 증명됨"))

    # 판례 묶기 / bundle precedents citing either side
    cites: dict[str, list[str]] = defaultdict(list)
    want = {art_of(c[s]) for c in cands for s in ("a", "b") if c[s]}
    p = out / "edges_precedent.jsonl"
    if p.exists():
        for line in log.lines(p, "판례 인용"):
            e = json.loads(line)
            d = e.get("dst")
            if d:
                k = art_of(d.split("@")[0] + ("." + d.split(".", 1)[1] if "@" in d and "." in d else ""))
                if k in want and len(cites[k]) < 20:
                    cites[k].append(e["src"])
    # overrides ("…에도 불구하고"): the edges carry no unit text, so read it from the units
    refs: dict[str, list[dict]] = defaultdict(list)
    for line in log.lines(out / "edges.jsonl", "불구하고 참조"):
        e = json.loads(line)
        if e["kind"] == "ref" and art_of(e["src"]) in want:
            refs[e["src"]].append(e)
    texts: dict[str, str] = {}
    overrides: set[tuple[str, str]] = set()
    for line in log.lines(out / "units.jsonl", "조문 본문"):
        uid = line[9:line.index('"', 9)]
        if uid not in want and uid not in refs:
            continue
        text = json.loads(line).get("text") or ""
        if uid in want:
            texts[uid] = text
        if uid in refs and "불구하고" in text:
            overrides.update((art_of(uid), art_of(e["dst"])) for e in overridden(text, refs[uid]) if e.get("dst"))
    stats = Counter()
    od = out / "conflicts"
    od.mkdir(exist_ok=True)
    with (od / "candidates.jsonl").open("w", encoding="utf-8") as fh:
        for c in cands:
            A, B = laws.get(c["a"].split(".")[0], {}), laws.get(c["b"].split(".")[0], {})
            res, winner, note = "needs_interpretation", None, ""
            ta, tb = tier_of(A), tier_of(B)
            aa, bb = art_of(c["a"]), art_of(c["b"])
            pa, pb = ld.promulgated(c["a"]), ld.promulgated(c["b"])
            if c["kind"] in ("amendment_drift",):
                res, note = "not_a_norm_conflict", "참조 정비 누락: 해소 규칙 대상 아님 (개정 필요)"
            elif A and B and ta != tb:
                res, winner = "superior", (c["a"] if ta < tb else c["b"])
            elif (aa, bb) in overrides:
                res, winner, note = "explicit", c["a"], "a 가 '…에도 불구하고' 로 b 를 배제"
            elif (bb, aa) in overrides:
                res, winner, note = "explicit", c["b"], "b 가 '…에도 불구하고' 로 a 를 배제"
            elif A and B and A["uid"] != B["uid"] and (RE_SPECIAL_DEFER.search(texts.get(aa, "")) or RE_SPECIAL_DEFER.search(texts.get(bb, ""))):
                gen = c["a"] if RE_SPECIAL_DEFER.search(texts.get(aa, "")) else c["b"]
                res, winner, note = "specialis", (c["b"] if gen == c["a"] else c["a"]), "일반법 쪽이 '다른 법률에 특별한 규정이 있는 경우' 를 유보"
            elif A and B and A["uid"] != B["uid"] and ("특별법" in A.get("title", "") or "특례" in A.get("title", "")) != (
                    "특별법" in B.get("title", "") or "특례" in B.get("title", "")):
                sp = c["a"] if ("특별법" in A.get("title", "") or "특례" in A.get("title", "")) else c["b"]
                res, winner, note = "specialis", sp, "제목 기준 특별법 추정 (확인 필요)"
            elif A and B and A["uid"] != B["uid"] and pa and pb and pa != pb:
                res, winner, note = "posterior", (c["a"] if pa > pb else c["b"]), \
                    "같은 위계 → 신법 우선 (특별법 관계가 아니라는 전제)"
            c.update({"rule_resolution": res, "rule_winner": winner, "rule_note": note,
                      "a_law": A.get("title"), "b_law": B.get("title"), "a_tier": ta, "b_tier": tb,
                      "a_promulgated": pa or None, "b_promulgated": pb or None,
                      "a_text": c.get("a_text") or texts.get(aa, "")[:600], "b_text": c.get("b_text") or texts.get(bb, "")[:600],
                      "precedents": sorted(set(cites.get(aa, []) + cites.get(bb, [])))[:20]})
            stats[f"{c['kind']}:{res}"] += 1
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(json.dumps({"candidates": len(cands), **stats}, ensure_ascii=False), file=sys.stderr)


def report(args) -> None:
    od = args.out / "conflicts"
    cands = [json.loads(l) for l in (od / "candidates.jsonl").open(encoding="utf-8")]
    records = choices.last_records(args.out / "llm" / "conflict")
    llm = {k: r["result"] for k, r in records.items() if r.get("ok")}
    refused = choices.rejected_rows(records)
    rows = []
    # probability columns only when some answer has them: with old answers the files are as before
    probs = any(r.get("verdict_ranked") or r.get("resolution_ranked") for r in llm.values())
    for c in cands:
        r = llm.get(c["id"], {})
        verdict = r.get("verdict") or "not_reviewed"
        final = r.get("resolution") or c["rule_resolution"]
        bucket = ("formalization_or_extraction_error" if verdict in ("formalization_error", "extraction_error", "no_conflict")
                  else "needs_amendment" if final == "not_a_norm_conflict"
                  else "needs_interpretation" if final == "needs_interpretation"
                  else "resolved" if verdict == "real_conflict" else "rule_resolved_unreviewed")
        rows.append({"id": c["id"], "bucket": bucket, "kind": c["kind"], "a": c["a"], "a_law": c["a_law"], "b": c["b"], "b_law": c["b_law"],
                     "why": c["why"], "rule_resolution": c["rule_resolution"], "rule_winner": c["rule_winner"] or "",
                     "llm_verdict": verdict, "resolution": final, "winner": r.get("winner") or c["rule_winner"] or "",
                     "counterexample": (r.get("counterexample") or {}).get("facts", ""), "reasoning": r.get("reasoning", ""),
                     "precedents": " ".join(c.get("precedents", [])), "confidence": r.get("confidence", "")})
        if probs:
            for f in ("verdict", "resolution"):
                got = ranked.read(r, f)
                p, m = ranked.p1(got), ranked.margin(got)
                rows[-1].update({f"{f}_p_group": ranked.p_group(r, f), f"{f}_p": "" if p is None else p, f"{f}_margin": "" if m is None else m,
                                 f"{f}_others": ranked.others(got)})
    if args.sort:
        rows.sort(key=lambda row: ranked.sort_key(llm.get(row["id"], {}), "verdict", args.sort))
    with (od / "report.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["id"])
        w.writeheader(); w.writerows(rows)
    (od / "conflicts.json").write_text(json.dumps({"schema": "lawlean.conflicts/v1", "items": rows}, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    cnt = Counter(r["bucket"] for r in rows)
    md = ["# Conflicts / 충돌 목록", "", "| bucket / 분류 | n |", "|---|---|"] + [f"| {k} | {v:,} |" for k, v in cnt.most_common()]
    md += ["", "- **needs_interpretation / 해석 필요**: 상위법·명시 배제·특별법·신법 규칙으로 안 풀림 → 판례 목록과 함께 검토",
           "- **resolved / 해소됨**: LLM 검토로 실제 충돌 확인, 규칙으로 우선 조문이 정해짐",
           "- **rule_resolved_unreviewed / 규칙 해소(미검토)**: 규칙만으로 정한 상태 → `04 --task conflict` 로 검토",
           "- **needs_amendment / 정비 필요**: 개정으로 없어진 조문을 계속 참조 (규범 충돌이 아니라 입법 정비 대상)",
           "- **formalization_or_extraction_error / 형식화·추출 오류**: 원문을 보면 충돌 아님 → 해당 IR/Lean 재생성", ""]
    invalid = sum(r.get("verdict_p_group") == "p_invalid" for r in rows)
    if invalid:
        md += [f"p_invalid / 확률이 형식에 안 맞는 판정: {invalid} (a group of their own when sorted by p)", ""]
    if refused:
        md += [f"Refused targets / 거절한 대상 ID: {len(refused)}", ""]
        md += [f"- {x['article']} {x['field']}: {x['label']}" for x in refused[:50]] + [""]
    for b in ("needs_interpretation", "resolved", "rule_resolved_unreviewed", "needs_amendment"):
        sel = [r for r in rows if r["bucket"] == b][:50]
        if not sel:
            continue
        md += [f"## {b}", ""]
        for r in sel:
            md.append(f"- **{r['id']}** [{r['kind']}] {r['a_law']} `{r['a']}` ↔ {r['b_law']} `{r['b']}` — {r['why']}")
            md.append(f"  - 해소: {r['resolution']} {('→ ' + r['winner']) if r['winner'] else ''}")
            if r.get("verdict_p", "") != "":
                md.append(f"  - 판정 확률: {r['llm_verdict']} {r['verdict_p']:g}" +
                          (f" (다음: {r['verdict_others']})" if r["verdict_others"] else ""))
            if r["counterexample"]:
                md.append(f"  - 반례 사실관계: {r['counterexample']}")
            if r["precedents"]:
                md.append(f"  - 관련 판례: {r['precedents']}")
        md.append("")
    (od / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({**cnt, **({"p_invalid": invalid} if invalid else {}),
                      **({"refused_targets": len(refused)} if refused else {})}, ensure_ascii=False), file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["collect", "report"])
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--sort", choices=list(ranked.SORTS),
                    help="report: order by the model's probability of the verdict (p: highest first; margin: smallest "
                         "p1 - p2 first); answers without probabilities last")
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    {"collect": collect, "report": report}[args.cmd](args)


if __name__ == "__main__":
    main()
