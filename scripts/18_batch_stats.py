#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Token / cost / usage statistics of a 13_sym_run batch run, from the raw batch results
(out/sym_run/<name>/batches/*.jsonl; fetch missing ones with 17_batch_fetch.py first).

배치 원본 결과로 토큰·비용·활용 통계: 회차별, 배치별, 법령 종류별, 비용 상위 법령, 캐시 적중률,
stop_reason 분포, 출력 길이 분포, 수락된 답 vs 버려진(실패한) 답에 쓴 토큰·비용.
→ out/sym_run/<name>/batch_stats.md (+ .json)

    python3 scripts/17_batch_fetch.py --out out --name haiku_laws     # raw results (skips existing files)
    python3 scripts/18_batch_stats.py --out out --name haiku_laws
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.llm.claude import cache_writes, cost  # noqa: E402

KEYS = ("in", "cache_read", "cache_w5m", "cache_w1h", "out", "usd", "n")


def usage_of(msg: dict) -> dict:
    u = msg.get("usage") or {}
    w5, w1 = cache_writes(u)
    return {"in": u.get("input_tokens") or 0, "cache_read": u.get("cache_read_input_tokens") or 0,
            "cache_w5m": w5, "cache_w1h": w1, "out": u.get("output_tokens") or 0,
            "usd": cost(msg.get("model") or "claude-haiku-5-5", u, batch=True), "n": 1}


def add(acc: dict, u: dict) -> None:
    for k in KEYS:
        acc[k] = acc.get(k, 0) + u.get(k, 0)


def hit(t: dict) -> float:
    tot = t.get("in", 0) + t.get("cache_read", 0) + t.get("cache_w5m", 0) + t.get("cache_w1h", 0)
    return t.get("cache_read", 0) / tot if tot else 0.0


def row(name: str, t: dict, extra: str = "") -> str:
    n = max(1, t.get("n", 0))
    return (f"| {name} | {t.get('n', 0):,} | {t.get('in', 0):,} | {t.get('cache_read', 0):,} | "
            f"{t.get('cache_w5m', 0) + t.get('cache_w1h', 0):,} | {hit(t):.0%} | {t.get('out', 0):,} | "
            f"{t.get('out', 0) / n:,.0f} | ${t.get('usd', 0):.2f} | ${t.get('usd', 0) / n:.5f} |{extra}")


HEAD = ("| | 요청 | 입력(캐시 아님) | 캐시 읽기 | 캐시 쓰기 | 캐시 적중 | 출력 | 출력/요청 | 비용(배치가) | 비용/요청 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")


def pct(xs: list, q: float) -> int:
    if not xs:
        return 0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))]


def tries_ok(answers: Path) -> dict:
    """request → accepted. The request is its bcid "<round>:<custom_id>" ("try" starts again at 1 with
    --retry-failed), or (article, try) for rows without one. A later "recheck" acceptance counts for the article's
    last numbered try."""
    ok, last = {}, {}
    for ln in answers.open(encoding="utf-8"):
        r = json.loads(ln)
        t = r.get("try")
        if t == "recheck":
            if r.get("ok") and r["key"] in last:
                ok[last[r["key"]]] = True
        elif t is not None:
            last[r["key"]] = r.get("bcid") or (r["key"], t)
            ok[last[r["key"]]] = bool(r.get("ok"))
    return ok


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--name")
    ap.add_argument("--run-dir", type=Path, help="run directory, instead of OUT/sym_run/<name>")
    ap.add_argument("--top", type=int, default=20, help="비용 상위 법령 몇 개")
    a = ap.parse_args()
    if not (a.name or a.run_dir):
        ap.error("--name or --run-dir is required")
    od = a.run_dir or a.out / "sym_run" / a.name
    a.name = od.name
    bs = json.loads((od / "batch_state.json").read_text(encoding="utf-8"))
    cid_info, bid_round = {}, {}
    for r in bs["rounds"]:
        for cid, it in r["items"].items():
            cid_info[(r["round"], cid)] = it
        for b in r["ids"]:
            bid_round[b] = r["round"]
    law_of = {}
    pp = od / "plan.tsv"
    if pp.exists():
        for ln in pp.open(encoding="utf-8").read().splitlines()[1:]:
            k, law, _ = ln.split("\t")
            law_of[k] = law
    ap_ = od / "answers.jsonl"
    ok_try = tries_ok(ap_) if ap_.exists() else {}
    kind_of = {}
    try:
        for ln in (a.out / "laws.jsonl").open(encoding="utf-8"):
            d = json.loads(ln)
            kind_of[d["uid"]] = d.get("kind") or "?"
    except OSError:
        pass

    tot, by_round, by_batch, by_kind, by_law = {}, defaultdict(dict), defaultdict(dict), defaultdict(dict), defaultdict(dict)
    acc_u, waste_u, pend_u = {}, {}, {}
    types, stops = Counter(), Counter()
    outs, missing = [], []
    kind_ok = defaultdict(Counter)
    for b, rnd in sorted(bid_round.items(), key=lambda kv: kv[1]):
        p = od / "batches" / f"{b}.jsonl"
        if not p.exists():
            missing.append(b)
            continue
        for ln in p.open(encoding="utf-8"):
            if not ln.strip():
                continue
            r = json.loads(ln)
            res = r.get("result") or {}
            types[res.get("type")] += 1
            if res.get("type") != "succeeded":
                continue
            msg = res["message"]
            stops[msg.get("stop_reason")] += 1
            u = usage_of(msg)
            outs.append(u["out"])
            it = cid_info.get((rnd, r["custom_id"]), {})
            key = it.get("key", "?")
            law = law_of.get(key, key.split(".")[0])
            kind = kind_of.get(law, "?")
            for acc in (tot, by_round[rnd], by_batch[b], by_kind[kind], by_law[law]):
                add(acc, u)
            ok = ok_try.get(f"{rnd}:{r['custom_id']}",            # None = not validated yet
                            ok_try.get((key, it.get("attempt", 0) + 1)))
            add(acc_u if ok else pend_u if ok is None else waste_u, u)
            kind_ok[kind]["ok" if ok else "pending" if ok is None else "bad"] += 1

    md = [f"# 배치 통계: {a.name}", ""]
    if missing:
        md += [f"원본 없는 배치 {len(missing)}개 (17_batch_fetch.py 로 받기): {', '.join(missing[:10])}", ""]
    md += ["## 전체", "", *HEAD, row("전체", tot), "",
           f"결과 종류: {dict(types)}  ", f"stop_reason: {dict(stops)}", "",
           "## 검사 결과별 (answers.jsonl 기준)", "", *HEAD,
           row("수락", acc_u), row("버림 (검사 실패, 다시 물은 시도 포함)", waste_u), row("아직 검사 안 함", pend_u),
           "", f"버려진 비용 비율 (검사한 것 중): "
               f"{waste_u.get('usd', 0) / max(1e-9, acc_u.get('usd', 0) + waste_u.get('usd', 0)):.0%}", "",
           "## 출력 길이 (토큰)", "",
           "| p10 | p50 | p90 | p99 | 최대 |", "|---:|---:|---:|---:|---:|",
           f"| {pct(outs, .1):,} | {pct(outs, .5):,} | {pct(outs, .9):,} | {pct(outs, .99):,} | {max(outs, default=0):,} |", ""]
    edges = [0, 250, 500, 1000, 2000, 4000, 8000, 16000, 10**9]
    hist = Counter()
    for o in outs:
        for lo, hi in zip(edges, edges[1:]):
            if lo <= o < hi:
                hist[(lo, hi)] += 1
    md += ["| 구간 | 요청 | 비율 |", "|---|---:|---:|"]
    for lo, hi in zip(edges, edges[1:]):
        if hist[(lo, hi)]:
            md.append(f"| {lo:,}–{hi:,} | {hist[(lo, hi)]:,} | {hist[(lo, hi)] / max(1, len(outs)):.1%} |")
    md += ["", "## 회차별", "", *HEAD] + [row(f"{k}회차", v) for k, v in sorted(by_round.items())]
    md += ["", "## 법령 종류별", "", HEAD[0] + " 수락률 |", HEAD[1] + "---:|"]
    md += [row(k, v, f" {kind_ok[k]['ok'] / max(1, kind_ok[k]['ok'] + kind_ok[k]['bad']):.0%} |")
           for k, v in sorted(by_kind.items(), key=lambda kv: -kv[1].get("usd", 0))]
    md += ["", f"## 비용 상위 법령 {a.top}개", "", *HEAD]
    md += [row(k, v) for k, v in sorted(by_law.items(), key=lambda kv: -kv[1].get("usd", 0))[:a.top]]
    md += ["", "## 배치별", "", *HEAD] + [row(f"{bid_round[k]}회차 …{k[-10:]}", v) for k, v in by_batch.items()]
    (od / "batch_stats.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (od / "batch_stats.json").write_text(json.dumps({
        "total": tot, "accepted": acc_u, "wasted": waste_u, "not_validated": pend_u, "result_types": types, "stop_reason": stops,
        "out_tokens": {"p10": pct(outs, .1), "p50": pct(outs, .5), "p90": pct(outs, .9), "p99": pct(outs, .99),
                       "max": max(outs, default=0)},
        "by_round": by_round, "by_kind": by_kind, "by_batch": by_batch,
        "by_law": dict(sorted(by_law.items(), key=lambda kv: -kv[1].get("usd", 0))), "missing_raw": missing},
        ensure_ascii=False, indent=1, default=dict), encoding="utf-8")
    print("\n".join(md[:20]))
    print(f"→ {od / 'batch_stats.md'}", file=sys.stderr)


if __name__ == "__main__":
    main()
