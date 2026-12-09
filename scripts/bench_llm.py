"""LLM server benchmark: throughput and accuracy for each concurrency × thinking setting.
Sends the same real prompts (pilot law articles) with each setting and reports total tok/s, requests/min,
latency p50/p90, schema errors, language mixing, invented IDs, agreement with the rule-based graph, agreement
across settings and gold-label scores. Output: OUT/bench/bench_<time>.csv and .md (with ETA for the full corpus).

[한국어]
LLM 서버 처리량 벤치마크: 동시 요청 수 × thinking 조합별 tok/s.

같은 실제 프롬프트(파일럿 법령의 조문들)를 여러 설정으로 보내서
  - 합계 출력 tok/s (서버 전체 처리량 = 전체 코퍼스 소요 시간을 좌우)
  - 요청당 지연 p50/p90, JSON 실패율, 평균 출력 토큰(thinking 포함)
을 잰다. 결과: OUT/bench/bench_<시각>.csv 와 .md (+ 전체 코퍼스 예상 소요 시간)

예)
  # Ollama: 서버를 OLLAMA_NUM_PARALLEL=8 로 띄운 뒤
  python scripts/bench_llm.py --out out --law 개인정보 보호법 --task ir --workers 1,2,4,8 --think off,on --n 16
  # vLLM/SGLang (OpenAI 호환)
  LAWLEAN_BACKEND=openai OLLAMA_HOST=http://spark:8000 LAWLEAN_MODEL=qwen4 \\
    python scripts/bench_llm.py --out out --law 개인정보 보호법 --task classify --workers 1,4,8,16,32
  # 두 서버 비교: --host 를 바꿔 두 번 돌리고 md 를 나란히 보면 됨
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import json
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean import evalmetrics as em  # noqa: E402
from lawlean import log  # noqa: E402
from lawlean.ollama import Ollama, OllamaError  # noqa: E402
from lawlean.store import Store  # noqa: E402

_spec = importlib.util.spec_from_file_location("batch", ROOT / "scripts" / "04_llm_batch.py")
batch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(batch)  # type: ignore[union-attr]


def pct(xs: list[float], q: float) -> float:
    if not xs:
        return 0.0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def run(client: Ollama, system: str, schema: dict, jobs: list, workers: int, think: bool,
        results: dict) -> dict:
    lat, out_tok, in_tok, think_chars, fails = [], 0, 0, 0, 0
    t0 = time.time()

    def one(prompt: str):
        return client.chat_json(system, prompt, schema, 0.0, 1, think)

    with ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(one, p) for _, p in jobs]
        for (key, _), f in zip(jobs, log.track(futs, desc=f"w={workers} think={'on' if think else 'off'}", unit="건")):
            try:
                res, meta = f.result()
                results.setdefault(key, res)
                lat.append(meta.get("elapsed") or 0)
                out_tok += meta.get("output_tokens") or 0
                in_tok += meta.get("prompt_tokens") or 0
                think_chars += meta.get("thinking_chars") or 0
            except OllamaError as e:
                fails += 1
                log.say(2, f"  실패: {e}")
    wall = time.time() - t0
    n = len(jobs)
    return {"workers": workers, "think": "on" if think else "off", "n": n, "fail": fails,
            "wall_s": round(wall, 1), "req_per_min": round(n / wall * 60, 2),
            "out_tok_s": round(out_tok / wall, 1), "out_tok_avg": round(out_tok / max(1, n - fails)),
            "in_tok_avg": round(in_tok / max(1, n - fails)), "think_chars_avg": round(think_chars / max(1, n - fails)),
            "lat_p50": round(pct(lat, 0.5), 1), "lat_p90": round(pct(lat, 0.9), 1)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--law", action="append", default=[], help="파일럿 법령 (기본: 개인정보 보호법)")
    ap.add_argument("--task", default="ir", choices=["classify", "ir", "refcheck", "holding"])
    ap.add_argument("--workers", default="1,2,4,8", help="쉼표로 여러 값")
    ap.add_argument("--think", default="off,on", help="off,on 중 하나 또는 둘")
    ap.add_argument("--n", type=int, default=16, help="설정마다 보낼 요청 수 (workers 최댓값 이상 권장)")
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--host"); ap.add_argument("--model"); ap.add_argument("--backend", choices=["ollama", "openai"])
    ap.add_argument("--max-tokens", type=int)
    ap.add_argument("--gold", type=Path, help="사람이 고친 정답 jsonl (labeled=true 인 줄만 채점). 기본 gold/<task>.jsonl")
    ap.add_argument("--make-gold", action="store_true",
                    help="첫 설정의 결과로 정답 틀 gold/<task>.draft.jsonl 생성 (사람이 고치고 labeled=true)")
    ap.add_argument("--corpus-jobs", type=int, default=0,
                    help="전체 코퍼스 요청 수 (예상 소요 시간 계산용, 0 이면 units 에서 조 수를 셈)")
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)

    client = Ollama(args.host, args.model, backend=args.backend, max_tokens=args.max_tokens)
    try:
        models = client.ping()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"연결 실패 {client.host} ({client.backend}): {e!r}")
    log.say(1, f"서버 {client.host} ({client.backend}) 모델 {client.model} / 목록 {models[:8]}")

    store = Store(args.out)
    laws = batch.resolve_laws(store, args.law or ["개인정보 보호법"])
    store.filter = set(laws)
    jobs = []
    for law in laws:
        jobs += list(batch.build_jobs(args.task, store, law, None, True))
    if not jobs:
        sys.exit("프롬프트가 없음 (--law / --task 확인)")
    jobs = (jobs * (args.n // len(jobs) + 1))[: args.n]
    system = (batch.PROMPTS / "system_base.md").read_text(encoding="utf-8")
    schema = json.loads((batch.PROMPTS / "schemas" / f"{args.task}.json").read_text(encoding="utf-8"))

    for _ in range(args.warmup):  # 모델 적재·JIT
        try:
            client.chat_json(system, jobs[0][1], schema, 0.0, 1, False)
        except OllamaError as e:
            sys.exit(f"warmup 실패: {e}")

    gold = em.load_gold(args.gold or ROOT / "gold" / f"{args.task}.jsonl")
    prompts = dict(jobs)
    rows, ref_sig = [], None
    for think in [t.strip() == "on" for t in args.think.split(",")]:
        for w in [int(x) for x in args.workers.split(",")]:
            results: dict = {}
            r = run(client, system, schema, jobs, w, think, results)
            ms = [em.score_one(args.task, k, v, prompts[k], schema, store) for k, v in results.items()]
            r.update(em.mean_metrics(ms))
            sig = {k: em.signature(args.task, v) for k, v in results.items()}
            if ref_sig is None:
                ref_sig = sig
                if args.make_gold:
                    gp = ROOT / "gold" / f"{args.task}.draft.jsonl"
                    gp.parent.mkdir(exist_ok=True)
                    with gp.open("w", encoding="utf-8") as fh:
                        for k, v in results.items():
                            fh.write(json.dumps(em.gold_template(args.task, k, v), ensure_ascii=False) + "\n")
                    log.say(1, f"정답 틀 → {gp} (고친 뒤 labeled=true, 파일명을 {args.task}.jsonl 로)")
            common = [k for k in sig if k in ref_sig]
            r["agree"] = round(sum(sig[k] == ref_sig[k] for k in common) / len(common), 3) if common else None
            gs = [em.score_gold(args.task, gold[k], v) for k, v in results.items() if k in gold]
            for gk in sorted({x for g in gs for x in g}):
                vals = [g[gk] for g in gs if gk in g]
                r["gold_" + gk] = round(sum(vals) / len(vals), 3)
            r["gold_n"] = len(gs)
            rows.append(r)
            log.say(1, f"  workers={w:<3} think={r['think']:<3} → {r['out_tok_s']:>7} tok/s 합계, "
                       f"{r['req_per_min']:>6} 건/분, 지연 p50 {r['lat_p50']}s p90 {r['lat_p90']}s, 실패 {r['fail']}, "
                       f"스키마오류 {r['schema_err']}, 언어섞임 {r['lang_mix']}, 기준일치 {r['agree']}")

    total = args.corpus_jobs
    if not total and (args.out / "units.jsonl").exists():
        with (args.out / "units.jsonl").open(encoding="utf-8") as fh:
            total = sum(1 for ln in fh if '"kind": "article"' in ln)
    d = args.out / "bench"
    d.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    with (d / f"bench_{stamp}.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=sorted({k for r in rows for k in r}, key=lambda k: list(rows[-1]).index(k) if k in rows[-1] else 99))
        wr.writeheader(); wr.writerows(rows)
    md = [f"# LLM 벤치마크 {stamp}", "",
          f"- 서버 {client.host} ({client.backend}), 모델 `{client.model}`, 작업 `{args.task}`, 요청 {len(jobs)}건/설정",
          f"- 전체 법령 조문 수(예상 요청 수): {total:,}" if total else "", "",
          "| workers | think | 합계 tok/s | 건/분 | 출력 토큰 평균 | thinking 글자 평균 | 지연 p50 | p90 | 실패 | 전체 법령 예상 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        eta = f"{total / r['req_per_min'] / 60 / 24:.1f}일" if total and r["req_per_min"] else "-"
        md.append(f"| {r['workers']} | {r['think']} | {r['out_tok_s']} | {r['req_per_min']} | {r['out_tok_avg']} | "
                  f"{r['think_chars_avg']} | {r['lat_p50']}s | {r['lat_p90']}s | {r['fail']} | {eta} |")
    qcols = ["schema_err", "lang_mix", "bad_id", "bad_source", "ref_recall", "ref_precision", "agree"]
    gcols = sorted({k for r in rows for k in r if k.startswith("gold_") and k != "gold_n"})
    md += ["", "## 정확도 (자동 지표" + (f" + gold {rows[0]['gold_n']}건" if gcols else ", gold 없음") + ")", "",
           "| workers | think | " + " | ".join(qcols + gcols) + " |", "|---|---|" + "---|" * len(qcols + gcols)]
    for r in rows:
        md.append(f"| {r['workers']} | {r['think']} | " + " | ".join("-" if r.get(c) is None else str(r.get(c)) for c in qcols + gcols) + " |")
    md += ["", "- schema_err·lang_mix·bad_id·bad_source: 낮을수록 좋음 (0~1 비율). ref_recall/precision: 규칙 기반 참조와의 일치도.",
           "- agree: 첫 설정과 같은 답 비율. 같은 think 끼리 다르면 동시 처리 수가 결과를 흔든다는 뜻 (보통 1.0 근처).",
           "- gold_*: gold/<task>.jsonl 의 사람 정답 대비. 만들려면 --make-gold 로 틀을 뽑아 고친다 (gold/README.md)."]
    md.append("")
    for th in sorted({r["think"] for r in rows}):
        rs = [r for r in rows if r["think"] == th]
        best = max(rs, key=lambda r: (r["fail"] == 0, r["req_per_min"]))
        md.append(f"- think={th}: 가장 빠른 workers={best['workers']} ({best['req_per_min']} 건/분)")
    md += ["", "→ run_all 에서 `WORKERS=<위 값>` (Ollama 면 서버 OLLAMA_NUM_PARALLEL 도 같은 값 이상). "
               "think on/off 는 속도가 아니라 품질 선택: 같은 조문 결과를 비교해 보고 정한다."]
    (d / f"bench_{stamp}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
