# SPDX-License-Identifier: Apache-2.0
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
  LAWLEAN_BACKEND=openai OLLAMA_HOST=http://<llm-host>:8000 LAWLEAN_MODEL=qwen4 \\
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

from lawlean.quality import evalmetrics as em  # noqa: E402
from lawlean.platform import log  # noqa: E402
from lawlean.llm import runlog  # noqa: E402
from lawlean.llmops.policy import bench_worker_spec  # noqa: E402
from lawlean.llm.ollama import Ollama, OllamaError, ctx_bucket, est_tokens, output_reserve  # noqa: E402
from lawlean.llm.pool import make_client  # noqa: E402
from lawlean.llm.store import Store  # noqa: E402

_spec = importlib.util.spec_from_file_location("batch", ROOT / "scripts" / "04_llm_batch.py")
batch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(batch)  # type: ignore[union-attr]


def pct(xs: list[float], q: float) -> float:
    if not xs:
        return 0.0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def run(client: Ollama, system: str, schema: dict, jobs: list, workers: int, think: bool,
        results: dict, metas: dict, num_ctx: int | None = None, tok_ratio: float = 1.0,
        task_name: str = "ir", store_ref=None, cold_rate: float | None = None) -> dict:
    """Send every job with `workers` concurrent requests. Throughput is reported two ways:
    overall (includes the tail where fewer than `workers` requests are left) and steady-state
    (up to the moment only `workers` requests remain), which is what a long corpus run sees."""
    from concurrent.futures import as_completed
    lat, out_tok, in_tok, think_chars, fails, retries = [], 0, 0, 0, 0, 0
    est_in, len_stops, p_sec = 0, 0, 0.0
    t0 = time.time()
    done_t: list[float] = []
    prompts_of = dict(jobs)

    def one(key: str, prompt: str):
        runlog.set_context(task=task_name, workers=workers, think=think)
        return client.chat_json(system, prompt, batch.job_schema(task_name, key, schema), 0.0, 1, think, num_ctx)

    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(one, k, p): k for k, p in jobs}
        for f in log.track(as_completed(futs), total=len(futs), desc=f"w={workers} think={'on' if think else 'off'}", unit="건"):
            key = futs[f]
            done_t.append(time.time() - t0)
            try:
                raw, meta = f.result()
                meta["schema_err_raw"] = bool(em.schema_errors(raw, schema))
                res = batch.finish_result(task_name, key, raw, store_ref, schema, prompts_of[key])
                results.setdefault(key, res)
                metas.setdefault(key, meta)
                lat.append(meta.get("elapsed") or 0)
                out_tok += meta.get("output_tokens") or 0
                in_tok += meta.get("prompt_tokens") or 0
                est_in += meta.get("est_prompt_tokens") or 0
                p_sec += meta.get("prompt_sec") or 0
                len_stops += meta.get("finish") == "length"
                think_chars += meta.get("thinking_chars") or 0
                retries += bool(meta.get("lang_retry"))
            except OllamaError as e:
                fails += 1
                log.say(2, f"  실패: {e}")
    wall = time.time() - t0
    n = len(jobs)
    k = max(1, n - workers)
    steady = k / done_t[k - 1] * 60 if len(done_t) >= k and done_t[k - 1] > 0 else None
    return {"workers": workers, "think": "on" if think else "off", "n": n, "fail": fails,
            "wall_s": round(wall, 1), "req_per_min": round(n / wall * 60, 2),
            "steady_req_per_min": round(steady, 2) if steady else None,
            "out_tok_s": round(out_tok / wall, 1), "out_tok_avg": round(out_tok / max(1, n - fails)),
            "in_tok_avg": round(in_tok / max(1, n - fails)), "think_chars_avg": round(think_chars / max(1, n - fails)),
            "lat_p50": round(pct(lat, 0.5), 1), "lat_p90": round(pct(lat, 0.9), 1), "lang_retries": retries,
            "len_stops": len_stops,
            # Ollama reports the full prompt in prompt_eval_count even when part of it came from the cache, so the
            # cached share is estimated from TIME: prompt seconds vs what the cold rate (cache probe) would need.
            # Under concurrency prompt time also includes batching, so this is a lower bound.
            "prompt_cached_pct": round(100 * max(0.0, 1 - p_sec / (in_tok / cold_rate)), 1) if cold_rate and in_tok else None}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--law", action="append", default=[], help="파일럿 법령 (기본: 개인정보 보호법)")
    ap.add_argument("--task", default="ir", choices=["classify", "ir", "refcheck", "holding"])
    ap.add_argument("--workers", help="쉼표로 여러 값 (기본: --backends JSON 의 workers, 없으면 1,2,4,8)")
    ap.add_argument("--think", default="off,on", help="off,on 중 하나 또는 둘")
    ap.add_argument("--n", type=int, default=48,
                    help="requests per setting; raised to 4× the largest worker count so the tail doesn't dominate (설정마다 요청 수)")
    ap.add_argument("--no-repeat", action="store_true",
                    help="skip re-running the first setting (the repeat measures run-to-run noise / 같은 설정 반복 일치도)")
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--host"); ap.add_argument("--model"); ap.add_argument("--backend", choices=["ollama", "openai", "openrouter", "anthropic"])
    ap.add_argument("--backends", help="여러 엔드포인트 부하분산 JSON (server/backends.example.json). 기본 LAWLEAN_BACKENDS")
    ap.add_argument("--max-tokens", type=int)
    ap.add_argument("--num-ctx", type=int, help="fixed num_ctx (default: longest sampled prompt + reserve, bucketed)")
    ap.add_argument("--gold", type=Path, help="사람이 고친 정답 jsonl (labeled=true 인 줄만 채점). 기본 gold/<task>.jsonl")
    ap.add_argument("--gold-only", action="store_true",
                    help="send exactly the gold-labeled articles (all laws in the gold file, ignores --law/--n) so gold "
                         "scores are comparable across runs / 정답지에 있는 조문만, 전부")
    ap.add_argument("--make-gold", action="store_true",
                    help="첫 설정의 결과로 정답 틀 gold/<task>.draft.jsonl 생성 (사람이 고치고 labeled=true)")
    ap.add_argument("--corpus-jobs", type=int, default=0,
                    help="전체 코퍼스 요청 수 (예상 소요 시간 계산용, 0 이면 units 에서 조 수를 셈)")
    log.add_args(ap)
    ap.add_argument("--no-log", action="store_true", help="don't write out/bench/bench_<stamp>.log (로그 파일 끄기)")
    args = ap.parse_args()
    log.setup(args)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")  # one stamp for log, raw dir, csv and md
    log_path = args.out / "bench" / f"bench_{stamp}.log"
    if not args.no_log:
        log.tee_to(log_path)
        print(f"log → {log_path}", file=sys.stderr, flush=True)
        print("command: " + " ".join(sys.argv), file=sys.stderr, flush=True)

    client = make_client(args.host, args.model, backend=args.backend, max_tokens=args.max_tokens, backends=args.backends)
    args.workers = args.workers or (str(client.workers) if getattr(client, "workers", 0) else "1,2,4,8")
    args.workers = bench_worker_spec(client, args.workers)
    runlog.start(args.out / "bench" / "runlog", "bench", client, args)   # usage log, cumulative over bench runs
    runlog.set_context(task=args.task)
    try:
        models = client.ping()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"연결 실패 {client.host} ({client.backend}): {e!r}")
    log.say(1, f"서버 {client.host} ({client.backend}) 모델 {client.model} / 목록 {models[:8]}")

    store = Store(args.out)
    gold = em.load_gold(args.gold or ROOT / "gold" / f"{args.task}.jsonl")
    if args.gold_only:
        if not gold:
            sys.exit("정답지(labeled=true) 없음 — gold/<task>.jsonl 확인")
        laws = sorted({k.split(".")[0] for k in gold if k.split(".")[0] in store.laws})
    else:
        laws = batch.resolve_laws(store, args.law or ["개인정보 보호법"])
    store.filter = set(laws)
    jobs = []
    for law in laws:
        jobs += list(batch.build_jobs(args.task, store, law, None, True))
    if args.gold_only:
        jobs = [(k, p) for k, p in jobs if k in gold]
        log.say(1, f"gold-only: {len(laws)}개 법령, {len(jobs)}건 (정답 {len(gold)}건)")
    if not jobs:
        sys.exit("프롬프트가 없음 (--law / --task 확인)")
    cap = int(__import__("os").environ.get("LAWLEAN_NUM_CTX_MAX", "65536"))
    sys_text = (batch.PROMPTS / "system_base.md").read_text(encoding="utf-8")
    long_jobs = [k for k, p in jobs if est_tokens(sys_text + p) + output_reserve(True) > cap]
    if long_jobs:
        log.say(1, f"{len(long_jobs)}건은 num_ctx 상한 {cap} 초과 추정 → 벤치에서 제외 (too long, excluded)")
        jobs = [(k, p) for k, p in jobs if k not in set(long_jobs)]
    n = len(jobs) if args.gold_only else max(args.n, 4 * max(int(x) for x in args.workers.split(",")))
    if len(jobs) > n:  # spread the sample over the whole law instead of the first n articles
        step = len(jobs) / n
        jobs = [jobs[int(i * step)] for i in range(n)]
    else:
        jobs = (jobs * (n // len(jobs) + 1))[:n]
    raw_dir = args.out / "bench" / f"raw_{stamp}"
    raw_dir.mkdir(parents=True, exist_ok=True)
    system = (batch.PROMPTS / "system_base.md").read_text(encoding="utf-8")
    schema = json.loads((batch.PROMPTS / "schemas" / f"{args.task}.json").read_text(encoding="utf-8"))

    # One fixed num_ctx for the whole bench, sized like 04 does for a document (longest sampled prompt + output reserve).
    # 벤치 전체에 고정 num_ctx (04 와 같은 방식).
    any_think = any(t.strip() == "on" for t in args.think.split(","))
    need = [est_tokens(system + p) + output_reserve(any_think) for _, p in jobs]
    bench_ctx = args.num_ctx or ctx_bucket(max(need))
    est_prompt = sorted(est_tokens(system + p) for _, p in jobs)
    log.say(1, f"num_ctx={bench_ctx} (추정 프롬프트 토큰 p50 {est_prompt[len(est_prompt) // 2]} max {est_prompt[-1]})")
    tok_ratio = 1.0
    for i in range(max(1, args.warmup)):  # 모델 적재·JIT. The first call uses a unique system prefix so nothing is cached:
        try:                              # its prompt_eval_count calibrates the token estimate. 첫 호출은 캐시 없이 → 추정 보정.
            sysw = f"[calibration {time.time_ns()}]\n" + system if i == 0 else system
            _, m = client.chat_json(sysw, jobs[0][1], schema, 0.0, 1, False, bench_ctx)
            if i == 0 and m.get("prompt_tokens") and m.get("est_prompt_tokens"):
                tok_ratio = m["prompt_tokens"] / m["est_prompt_tokens"]
                log.say(1, f"토큰 추정 보정: 실제 {m['prompt_tokens']} / 추정 {m['est_prompt_tokens']} = {tok_ratio:.2f} (calibration)")
        except OllamaError as e:
            sys.exit(f"warmup 실패: {e}")
    # Prefix-cache probe: (a) the calibration request again, identical → should be (almost) all cached;
    # (b) another article with the same system prompt + instructions → the shared prefix should be cached.
    # Compared by prompt-processing time, which does not depend on how the server counts tokens.
    # 캐시 확인: 같은 요청 재전송 / 같은 앞부분·다른 조문의 프롬프트 처리 시간.
    probe = {}
    cold_rate = None
    try:
        sysw = f"[cache probe {time.time_ns()}]\n" + system
        for tag, (k, p) in (("cold", jobs[0]), ("same", jobs[0]), ("prefix", jobs[min(1, len(jobs) - 1)])):
            _, m = client.chat_json(sysw, p, batch.job_schema(args.task, k, schema), 0.0, 1, False, bench_ctx)
            probe[tag] = (m.get("prompt_tokens"), m.get("prompt_sec"), m.get("est_prompt_tokens"))
        cold_rate = (probe["cold"][0] / probe["cold"][1]) if probe.get("cold") and probe["cold"][0] and probe["cold"][1] else None
        log.say(1, "캐시 확인 (prompt tokens, sec): " + ", ".join(f"{t}={v[0]} {v[1]}s" for t, v in probe.items()))
    except OllamaError as e:
        log.say(1, f"캐시 확인 실패: {e}")

    prompts = dict(jobs)
    rows, ref_sig, ref_res = [], None, None
    margins_first: list[float] = []
    settings = [(th, int(x)) for th in [t.strip() == "on" for t in args.think.split(",")] for x in args.workers.split(",")]
    if not args.no_repeat:
        settings.insert(1, settings[0])
    seen_settings: set = set()
    mix_examples: list[str] = []
    diffs: list[str] = []
    for think, w in settings:
            results: dict = {}
            metas: dict = {}
            r = run(client, system, schema, jobs, w, think, results, metas, bench_ctx, tok_ratio, args.task, store, cold_rate)
            r["repeat"] = (think, w) in seen_settings
            seen_settings.add((think, w))
            tag = f"w{w}_think{'on' if think else 'off'}" + ("_repeat" if r["repeat"] else "")
            with (raw_dir / f"{tag}.jsonl").open("w", encoding="utf-8") as fh:
                for k, v in results.items():
                    fh.write(json.dumps({"key": k, "result": v, "meta": metas.get(k)}, ensure_ascii=False) + "\n")
            for k, v in results.items():
                bad = em.lang_mix(v, prompts[k] + system)
                if bad and len(mix_examples) < 12:
                    mix_examples.append(f"- {tag} {k}: `{''.join(sorted(set(bad)))[:20]}` in “{em.mix_context(v, bad)[:80]}”")
            ms = [em.score_one(args.task, k, v, prompts[k], None, store) for k, v in results.items()]
            for m_, k in zip(ms, results):
                m_["schema_err"] = bool((metas.get(k) or {}).get("schema_err_raw"))
                if args.task == "ir":
                    m_["slot_ok"] = bool(v.get("slots_ok", True)) if isinstance(v := results[k], dict) else False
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
            for part, fn in em.SOFT_PARTS.get(args.task, {}).items():
                r["agree_" + part] = round(sum(fn(results[k]) == fn(ref_res[k]) for k in common) / len(common), 3) if common and ref_res else None
            if ref_res is None:
                ref_res = results
                for part in em.SOFT_PARTS.get(args.task, {}):
                    r["agree_" + part] = 1.0
            elif len(diffs) < 8:
                for k in common:
                    if sig[k] != ref_sig[k] and len(diffs) < 8:
                        diffs.append(f"- {tag} {k}: {em.short_sig(args.task, ref_res[k])} → {em.short_sig(args.task, results[k])}")
            gs = [em.score_gold(args.task, gold[k], v, k) for k, v in results.items() if k in gold]
            for gk in sorted({x for g in gs for x in g}):
                vals = [g[gk] for g in gs if gk in g]
                r["gold_" + gk] = round(sum(vals) / len(vals), 3)
            r["gold_n"] = len(gs)
            lp = [(metas.get(k) or {}).get("category_logprobs") for k in results]
            lp = [x[0][1] for x in lp if x]
            if lp:
                r["lp_p1_avg"] = round(sum(lp) / len(lp), 3)
                r["lp_ambiguous"] = round(sum(p_ < 0.7 for p_ in lp) / len(lp), 3)
            if not rows:
                margins_first = [v["category_score"].get("margin", 1.0) for v in results.values()  # only model-given scores;
                                 if isinstance(v, dict) and v.get("category_score")]       # v3 derives the category
            rows.append(r)
            log.say(1, f"  workers={w:<3} think={r['think']:<3}{' (repeat)' if r['repeat'] else ''} → {r['out_tok_s']:>7} tok/s 합계, steady {r['steady_req_per_min']} 건/분, "
                       f"{r['req_per_min']:>6} 건/분, 지연 p50 {r['lat_p50']}s p90 {r['lat_p90']}s, 실패 {r['fail']}, "
                       f"스키마오류 {r['schema_err']}, 언어섞임 {r['lang_mix']}, 기준일치 {r['agree']}")

    total = args.corpus_jobs
    if not total and (args.out / "units.jsonl").exists():
        with (args.out / "units.jsonl").open(encoding="utf-8") as fh:
            total = sum(1 for ln in fh if '"kind": "article"' in ln)
    d = args.out / "bench"
    d.mkdir(parents=True, exist_ok=True)
    with (d / f"bench_{stamp}.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=sorted({k for r in rows for k in r}, key=lambda k: list(rows[-1]).index(k) if k in rows[-1] else 99))
        wr.writeheader(); wr.writerows(rows)
    def label(r):
        return f"{r['workers']}" + (" (repeat)" if r.get("repeat") else "")

    md = [f"# LLM benchmark / 벤치마크 {stamp}", "",
          f"- server {client.host} ({client.backend}), model `{client.model}`, task `{args.task}`, {len(jobs)} requests per setting, seed {client.seed}",
          f"- statute articles in corpus (expected requests): {total:,}" if total else "",
          f"- raw outputs: `{raw_dir}`",
          f"- num_ctx {bench_ctx} (fixed for the whole bench); estimated prompt tokens p50 {est_prompt[len(est_prompt) // 2]}, "
          f"max {est_prompt[-1]}; estimate × {tok_ratio:.2f} = real (calibrated on one uncached request)", "",
          "| workers | think | tok/s | req/min | steady req/min | out tok avg | thinking chars | p50 | p90 | fail | lang retries | full-corpus ETA |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        rate = r.get("steady_req_per_min") or r["req_per_min"]
        eta = f"{total / rate / 60 / 24:.1f} d" if total and rate else "-"
        md.append(f"| {label(r)} | {r['think']} | {r['out_tok_s']} | {r['req_per_min']} | {r.get('steady_req_per_min')} | {r['out_tok_avg']} | "
                  f"{r['think_chars_avg']} | {r['lat_p50']}s | {r['lat_p90']}s | {r['fail']} | {r.get('lang_retries', 0)} | {eta} |")
    md += ["", "## Context and prompt cache / 컨텍스트·프롬프트 캐시", "",
           "| workers | think | prompt tokens evaluated (avg) | cached share of prompt | stopped at length limit |",
           "|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {label(r)} | {r['think']} | {r['in_tok_avg']} | "
                  f"{'-' if r.get('prompt_cached_pct') is None else str(r['prompt_cached_pct']) + '%'} | {r.get('len_stops', 0)} |")
    if probe:
        md += ["", "Cache probe (one request at a time, unique system prefix): "
               + "; ".join(f"{t}: {v[0]} tokens evaluated in {v[1]} s" for t, v in probe.items()),
               "- same ≪ cold → the server reuses cached prompts. prefix much faster per token than cold → the shared",
               "  system prompt + instructions are reused across articles. prefix ≈ cold per token → only exact repeats are cached."]
    md += ["", "- Ollama reuses the KV of a prompt prefix it has already seen in the same slot (system prompt + task instructions),",
           "  cached share = 1 − (prompt seconds ÷ seconds the cold rate would need); prompt_eval_count includes cached tokens.",
           "  Under concurrency prompt seconds also include waiting in the server's batch, so the share is a lower bound and",
           "  reads 0% at high workers even when the cache works; trust the probe and the low-worker rows. (동시 요청이 많으면 0% 로 보일 수 있음)",
           "- stopped at length limit: answers cut by num_predict (= num_ctx − prompt). Non-zero → raise LAWLEAN_OUT_RESERVE."]
    acols = sorted({k for r in rows for k in r if k.startswith("agree_")})
    qcols = ["schema_err", "slot_ok", "lang_mix", "bad_id", "bad_source", "ref_recall", "ref_precision", "agree"] + acols
    AMB = ("top2", "ambiguous", "margin", "_confident", "lenient")
    gall = sorted({k for r in rows for k in r if k.startswith("gold_") and k != "gold_n"})
    gcols = [k for k in gall if not any(a in k for a in AMB)]
    acols_amb = [k for k in gall if any(a in k for a in AMB)]
    md += ["", "## Accuracy / 정확도 (automatic" + (f" + gold {rows[0]['gold_n']}" if gcols else ", no gold") + ")", "",
           "| workers | think | " + " | ".join(qcols + gcols) + " |", "|---|---|" + "---|" * len(qcols + gcols)]
    for r in rows:
        md.append(f"| {label(r)} | {r['think']} | " + " | ".join("-" if r.get(c) is None else str(r.get(c)) for c in qcols + gcols) + " |")
    md += ["", "- schema_err, lang_mix, bad_id, bad_source: lower is better (share of results). lang_mix is measured after the automatic retry.",
           "- agree: same answer as the first setting (ir: category + sorted norm kinds). agree_category / agree_count / agree_kinds split it up.",
           "- The **repeat** row reruns the first setting: its agree is the run-to-run noise floor. If other rows are not lower than that,",
           "  the differences are ordinary sampling/batching noise, not an effect of concurrency.",
           "  (서버가 여러 요청을 한 배치로 계산하면 부동소수 순서가 달라져 temperature 0 이어도 답이 달라질 수 있다.)",
           "- gold_*: against human labels in gold/<task>.jsonl (gold/README.md)."]
    if acols_amb:
        md += ["", "## Ambiguity / 애매함 (model's own top-2 scores vs gold)", "",
               "| workers | think | " + " | ".join(c.replace("gold_", "") for c in acols_amb) + " |",
               "|---|---|" + "---|" * len(acols_amb)]
        for r in rows:
            md.append(f"| {label(r)} | {r['think']} | " + " | ".join("-" if r.get(c) is None else str(r.get(c)) for c in acols_amb) + " |")
        md += ["", "- ambiguous = top-1 minus top-2 score < 0.2, or top-1 < 0.5 (the model says no label fits well).",
               "- acc_lenient: when the gold label is itself ambiguous (gold has a close runner-up), either gold label counts;",
               "  strict = gold top-1 only (the main table). *_gold_ambiguous = share of gold items marked ambiguous.",
               "- If acc_ambiguous is much lower than acc_confident and top2 is high, the errors sit where the taxonomy is",
               "  unclear (two labels fit, or neither), not where the model misread the text.",
               "  애매 항목에서만 틀리고 top2 가 높으면 라벨 체계가 애매한 곳이지 모델이 잘못 읽은 게 아니다."]
        for r in rows:
            if "lp_p1_avg" in r:
                md.append(f"- {label(r)} think={r['think']}: logprob cross-check — mean p(top category token) {r['lp_p1_avg']}, "
                          f"share below 0.7: {r['lp_ambiguous']}")
        if margins_first:
            hist = [0] * 5
            for m_ in margins_first:
                hist[min(4, int(max(0.0, m_) * 5))] += 1
            md.append("- category margin distribution (first setting) 0–.2/.2–.4/.4–.6/.6–.8/.8–1: " + " / ".join(map(str, hist)))
    if diffs:
        md += ["", "## Where answers differ from the first setting / 답이 달라진 예", ""] + diffs
    if mix_examples:
        md += ["", "## Language-mixing examples (after retry) / 언어 섞임 예", ""] + mix_examples
    md.append("")
    for th in sorted({r["think"] for r in rows}):
        rs = [r for r in rows if r["think"] == th and not r.get("repeat")]
        best = max(rs, key=lambda r: (r["fail"] == 0, r.get("steady_req_per_min") or r["req_per_min"]))
        md.append(f"- think={th}: fastest workers={best['workers']} ({best.get('steady_req_per_min') or best['req_per_min']} req/min steady)")
    md += ["", "→ set `WORKERS=<that>` for run_all (and OLLAMA_NUM_PARALLEL at least as high on an Ollama server). "
               "Pick think on/off by quality, not speed: compare the raw outputs of the same articles."]
    (d / f"bench_{stamp}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nreport → {d / f'bench_{stamp}.md'}" + ("" if args.no_log else f"\nlog → {log_path}"), file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
