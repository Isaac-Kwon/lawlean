#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 4: LLM analysis per article (bulk, resumable). Ollama or an OpenAI-compatible server (vLLM/SGLang).

Tasks (--task)
  classify  article category + Lean readiness            → llm/classify/{law}.jsonl
  ir        intermediate representation of norms        → llm/ir/{law}.jsonl
  refcheck  settle ambiguous or broken references        → llm/refcheck/{law}.jsonl
  lean      IR → Lean declaration draft (needs ir)       → llm/lean/{law}.jsonl
  holding   precedent holdings → Interpretation          → llm/holding/{J}.jsonl (--corpus precedent)
  conflict  review conflict candidates (06 collect)      → llm/conflict/_conflicts.jsonl
Where the answer is a pick from a fixed list the model gives up to three choices with probabilities (docs/contracts/ranked.md);
the field keeps the first, `<field>_ranked` holds all. The probabilities are an ordering, not calibrated figures.
`--task refcheck --review-list [--sort p|margin]` lists the refcheck decisions without calling a model.
Full run: --all --corpus law (dependency order), --shard i/n to split across servers. Successful keys are
skipped on rerun; progress in llm/{task}/_progress.json.
Connection: --host or OLLAMA_HOST, --backend or LAWLEAN_BACKEND (ollama | openai).

[한국어]
4단계: Ollama 로 조문 단위 LLM 분석 (대량, 재개 가능).

작업(--task)
  classify  조문 분류 + Lean 준비도             → llm/classify/{법령uid}.jsonl
  ir        규범 중간표현(IR) 추출               → llm/ir/{법령uid}.jsonl
  refcheck  애매/깨진 참조만 골라 확정           → llm/refcheck/{법령uid}.jsonl
  lean      IR → Lean 선언 초안 (ir 선행 필요)    → llm/lean/{법령uid}.jsonl
  holding   판례 판시사항 → 해석(Interpretation)   → llm/holding/{판례uid}.jsonl  (--corpus precedent)

전체 실행 (모든 법령 Lean 분석용)
  --all --corpus law        법령 전체를 의존 순서(law_order.json: 참조 대상 먼저)로
  --shard 0/4               4대 서버/프로세스로 나눌 때 0번 몫 (문서 단위로 나눔)
  재실행하면 성공한 key 는 건너뛴다. 진행률은 llm/{task}/_progress.json

연결 설정: --host 또는 OLLAMA_HOST (예: http://ollama-box.tailnet-xxxx.ts.net:11434)
          --model 또는 LAWLEAN_MODEL (기본 qwen4:latest)

예)
  export OLLAMA_HOST=http://<llm-host>:11434
  python scripts/04_llm_batch.py --out out --ping
  python scripts/04_llm_batch.py --out out --task classify --law 개인정보보호법 --workers 4
  python scripts/04_llm_batch.py --out out --task ir --law L011357 --articles A15,A17,A22
  python scripts/04_llm_batch.py --out out --task ir --law 민법 --dry-run   # 프롬프트만 저장, 호출 안 함
  python scripts/04_llm_batch.py --out out --task classify --all --skip-deleted --workers 8
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.platform import config, log  # noqa: E402
from lawlean.platform import interrupt  # noqa: E402
from lawlean.llm import runlog  # noqa: E402
from lawlean.corpus.ids import normalize_title  # noqa: E402
from lawlean.llm import choices, irfmt, ranked  # noqa: E402
from lawlean.corpus import slots as slots_mod  # noqa: E402
from lawlean.llm.categories import CATEGORIES, convert_v1  # noqa: E402
from lawlean.llm.ollama import Ollama, OllamaError, ctx_bucket, est_tokens, output_reserve  # noqa: E402
from lawlean.llm.pool import make_client  # noqa: E402
from lawlean.llm.store import Store, precedent_packet  # noqa: E402

PROMPTS = ROOT / "prompts"


def resolve_laws(store: Store, names: list[str]) -> list[str]:
    out = []
    for n in names:
        if n in store.laws:
            out.append(n)
            continue
        hits = [u for u, l in store.laws.items() if l.get("dir") == n or l.get("title_norm") == normalize_title(n)]
        if not hits:
            sys.exit(f"법령을 찾지 못함: {n}")
        out.extend(hits)
    return out


def load_done(path: Path) -> set[str]:
    if not path.exists():
        return set()
    done = set()
    for line in path.open(encoding="utf-8"):
        try:
            r = json.loads(line)
            if r.get("ok"):
                done.add(r["key"])
        except json.JSONDecodeError:
            pass
    return done


def ordered_docs(store: Store, corpus: str) -> list[str]:
    """corpus 전체 문서. 법령은 law_order.json(SCC, 의존 대상 먼저) 순서, 나머지는 uid 순."""
    docs = [u for u, d in store.laws.items() if d.get("corpus", "law") == corpus]
    if corpus == "law" and (store.out / "law_order.json").exists():
        order = json.loads((store.out / "law_order.json").read_text(encoding="utf-8"))["order"]
        rank = {u: i for i, comp in enumerate(order) for u, _ in comp}
        docs.sort(key=lambda u: rank.get(u, 10**9))
    else:
        docs.sort()
    return docs


SLOTS: dict[str, list] = {}  # ir: article uid → slots (to expand the compact answer)


def job_schema(task: str, key: str, schema: dict) -> dict:
    """ir: pin the norms array to the code's slots (one item per slot, in order, slot value fixed), so
    constrained decoding cannot merge, split or skip slots. Other tasks: the schema as is.
    ir 은 슬롯 수·순서를 스키마로 고정한다."""
    mode = os.environ.get("LAWLEAN_PIN_SLOTS", "tuple")  # tuple | count | 0
    if task != "ir" or key not in SLOTS or mode == "0":
        return schema
    import copy
    sch = copy.deepcopy(schema)
    item = sch["properties"]["norms"]["items"]
    ids = [x["slot"] for x in SLOTS[key]]
    arr = sch["properties"]["norms"]
    arr["minItems"] = arr["maxItems"] = len(ids)
    if ids and mode == "tuple":
        arr["prefixItems"] = [dict(copy.deepcopy(item), properties=dict(item["properties"], slot={"const": i})) for i in ids]
    return sch


def finish_result(task: str, key: str, result: dict, store, schema: dict | None = None, prompt: str = "") -> dict:
    """ir answers come back compact; expand to the full IR format (lawlean/llm/irfmt.py). Ranked choices are checked
    against `schema` and the first one put in the field (lawlean/llm/choices.py); choices.Invalid when they break the form."""
    if schema:
        law = key.split(".")[0]
        raw = json.loads(json.dumps(result))
        refused: list[dict] = []
        bad = choices.apply(task, result, schema, prompt,
                            lambda uid: uid.split(".")[0] == law and store.unit_text(uid) is not None, refused)
        if bad:
            raise choices.Invalid(bad, raw, refused)
    if task == "ir" and isinstance(result, dict):
        return irfmt.expand(key, result, SLOTS.get(key, []), store.unit_text)
    if task == "classify" and isinstance(result, dict) and result.get("category") not in CATEGORIES:
        return dict(result, category=convert_v1(result.get("category", "")), category_v1=result.get("category"))
    return result


def build_jobs(task: str, store: Store, law: str, articles_filter: set[str] | None, skip_deleted: bool):
    """(key, user_prompt) 생성기."""
    tmpl = (PROMPTS / f"task_{task}.md").read_text(encoding="utf-8")
    if task == "conflict":
        p = store.out / "conflicts" / "candidates.jsonl"
        if not p.exists():
            print("  conflicts/candidates.jsonl 없음 → 먼저 scripts/06_conflicts.py collect", flush=True)
            return
        for line in p.open(encoding="utf-8"):
            c = json.loads(line)
            pk = [f"[후보] {c['id']} 종류={c['kind']} — {c['why']}",
                  f"[규칙 예비 판정] {c['rule_resolution']} 우선={c.get('rule_winner')} {c.get('rule_note', '')}",
                  f"[a] {c['a']} {c.get('a_law')} (위계 {c.get('a_tier')}, 공포 {c.get('a_promulgated')})\n{c.get('a_text', '')}",
                  f"[b] {c['b']} {c.get('b_law')} (위계 {c.get('b_tier')}, 공포 {c.get('b_promulgated')})\n{c.get('b_text', '')}"]
            if c.get("precedents"):
                pk.append("[관련 판례] " + " ".join(c["precedents"][:10]))
            yield c["id"], tmpl.replace("{packet}", "\n\n".join(pk))
        return
    if task == "holding":
        if law.startswith("J"):
            yield law, tmpl.replace("{packet}", precedent_packet(store, law))
        return
    if task == "lean":
        ir_path = store.out / "llm" / "ir" / f"{law}.jsonl"
        if not ir_path.exists():
            print(f"  {law}: ir 결과 없음 → 건너뜀 (먼저 --task ir)", flush=True)
            return
        names: list[str] = []
        for line in ir_path.open(encoding="utf-8"):
            r = json.loads(line)
            if not r.get("ok"):
                continue
            names.append(r["key"])
        for line in ir_path.open(encoding="utf-8"):
            r = json.loads(line)
            if r.get("ok"):
                yield r["key"], tmpl.replace("{ir}", json.dumps(r["result"], ensure_ascii=False, indent=1)) \
                                     .replace("{names}", "\n".join(names[:400]))
        return
    for art_uid, art in store.articles(law):
        short = art_uid.split(".", 1)[1]
        if articles_filter and short not in articles_filter:
            continue
        if skip_deleted and art["deleted"]:
            continue
        packet = store.article_packet(law, art_uid, art)
        if task == "ir":  # deterministic norm segmentation: the model fills one norm per slot
            sl = slots_mod.article_slots(store.base(law), art)
            SLOTS[art_uid] = sl
            packet += "\n" + slots_mod.render(sl)
        if task == "refcheck":
            targets = [e for e in store.edges_from(art_uid)
                       if e["kind"] == "ref" and (e.get("ambiguous") or e.get("dst_missing") or not e.get("dst"))]
            if not targets:
                continue
            tlist = "\n".join(f"- src={e['src']} surface=\"{e['surface']}\" 추출값={e.get('dst')} "
                              f"missing={e.get('dst_missing')}" for e in targets)
            yield art_uid, tmpl.replace("{targets}", tlist).replace("{packet}", packet)
        else:
            yield art_uid, tmpl.replace("{packet}", packet)


def summarize(task: str, rec: dict) -> str:
    """-vv 용 한 줄 요약: 결과 하나가 어떻게 해석됐는지."""
    key = rec["key"]
    if not rec.get("ok"):
        return f"✗ {key}: {rec.get('error', '')[:120]}"
    r = rec.get("result") or {}
    meta = rec.get("meta") or {}
    sec = meta.get("elapsed")
    t = f" ({sec:.1f}s)" if sec else ""
    if task == "classify":
        return f"✓ {key}: {r.get('category')}{t}"
    if task == "ir":
        norms = r.get("norms") or []
        kinds = [n.get("kind", "?") for n in norms if isinstance(n, dict)]
        ot = len(r.get("open_texture") or [])
        parts = r.get("category_parts") or []
        pc = (" parts " + "/".join(f"{','.join(u.rsplit('.', 1)[-1] for u in p['units'])}:{p['category']}" for p in parts)) if parts else ""
        return f"✓ {key}: [{r.get('category')}{pc}] 규범 {len(norms)}개 {kinds}" + (f", 불확정개념 {ot}" if ot else "") + t
    if task == "refcheck":
        ds = r.get("decisions") or []
        bad = [f"{x.get('surface')}→{x.get('target')}" for x in ds if isinstance(x, dict) and x.get("broken")]
        return f"✓ {key}: 참조 {len(ds)}개, 깨짐 {len(bad)}개 {bad[:3]}{t}"
    if task == "lean":
        code = r.get("lean_code") or ""
        names = [ln.split()[1] for ln in code.splitlines() if ln.startswith(("def ", "theorem ", "structure "))][:4]
        return f"✓ {key}: Lean {len(code.splitlines())}줄 {names}{t}"
    if task == "conflict":
        return f"✓ {key}: {r.get('verdict')} / {r.get('resolution')} → {r.get('winner')}{t}"
    if task == "holding":
        hs = r.get("holdings") or []
        cs = [h.get("concept", "") for h in hs if isinstance(h, dict)][:3]
        return f"✓ {key}: 판시 {len(hs)}개 {cs}{t}"
    return f"✓ {key}{t}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--task", choices=["classify", "ir", "refcheck", "lean", "holding", "conflict"])
    ap.add_argument("--corpus", default="law", choices=["law", "admrule", "ordinance", "precedent"],
                    help="--all 과 함께: 어느 코퍼스 전체인지")
    ap.add_argument("--shard", help="i/n — 문서 목록을 n 등분한 i 번째만 (병렬 서버용)")
    ap.add_argument("--law", action="append", default=[], help="법령 uid / kr 디렉터리명 / 법령명 (반복 가능)")
    ap.add_argument("--all", action="store_true", help="전체 법령")
    ap.add_argument("--articles", help="A15,A17_2 처럼 조 단위 필터")
    ap.add_argument("--skip-deleted", action="store_true")
    ap.add_argument("--host"); ap.add_argument("--model")
    ap.add_argument("--num-ctx", type=int,
                    help="fixed num_ctx for every request. Default: per document, the largest prompt in that document + "
                         "output reserve, rounded up to 16k/32k/64k (LAWLEAN_NUM_CTX_MIN/MAX) / "
                         "기본: 문서(법령)마다 가장 긴 프롬프트 + 출력 몫을 16k/32k/64k 로 올림")
    ap.add_argument("--backend", choices=["ollama", "openai", "openrouter", "anthropic"], help="기본 LAWLEAN_BACKEND 또는 ollama. openai = vLLM/SGLang")
    ap.add_argument("--backends", help="여러 엔드포인트 부하분산 JSON (server/backends.example.json). 기본 LAWLEAN_BACKENDS")
    ap.add_argument("--max-tokens", type=int, help="응답 최대 토큰 (thinking 폭주 방지)")
    ap.add_argument("--workers", type=int, help="동시 요청 수 (기본: --backends JSON 의 workers, 없으면 2)")
    ap.add_argument("--think", choices=["on", "off"],
                    help="thinking 켜기/끄기. 기본: classify=off(속도), refcheck/ir/lean=on(정확도), haiku 는 설정을 보내지 않음")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true", help="호출 없이 프롬프트를 llm/_dry/ 에 저장")
    ap.add_argument("--ping", action="store_true", help="서버 연결과 모델 목록만 확인")
    ap.add_argument("--review-list", action="store_true",
                    help="refcheck: write llm/refcheck/review_list.csv from the stored answers, without calling a model / "
                         "저장된 답에서 검토 후보 목록만 씀")
    ap.add_argument("--sort", choices=list(ranked.SORTS),
                    help="with --review-list: p = highest probability of the first choice first, margin = smallest p1 - p2 first")
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    if args.review_list:
        if args.task != "refcheck":
            ap.error("--review-list 는 --task refcheck 와 함께 (only with --task refcheck)")
        path, n, extra = choices.write_refcheck_list(args.out / "llm" / "refcheck", args.sort)
        print(f"검토 후보 {n}건 → {path} (p_invalid {extra['p_invalid']}, refused targets {extra['rejected_targets']} → "
              f"{choices.REJECTED_NAME})", file=sys.stderr)
        return

    client = make_client(args.host, args.model, args.num_ctx, backend=args.backend, max_tokens=args.max_tokens, backends=args.backends)
    args.workers = args.workers or getattr(client, "workers", 0) or config.settings_workers() or 2
    if not args.ping and not args.dry_run:   # usage log: out/llm/runlog/<task>_*.json, <task>_summary.md
        runlog.start(args.out / "llm" / "runlog", args.task or "batch", client, args)
    if args.ping:
        try:
            models = client.ping()
        except Exception as e:  # noqa: BLE001
            sys.exit(f"연결 실패 {client.host}: {e!r}\n  Tailscale 연결(tailscale status)과 Ollama 의 OLLAMA_HOST=0.0.0.0 설정을 확인")
        print(f"OK {client.host}\n모델: {models}")
        if client.model not in models and not any(m.split(':')[0] == client.model for m in models):
            print(f"경고: '{client.model}' 이 목록에 없음. --model 로 정확한 이름 지정")
        return
    if not args.task:
        ap.error("--task 필요")

    store = Store(args.out)
    if args.task == "conflict":
        laws = ["_conflicts"]  # 후보 파일 하나 = 문서 하나
    else:
        laws = ordered_docs(store, args.corpus) if args.all else resolve_laws(store, args.law)
    if args.shard:
        i, n = map(int, args.shard.split("/"))
        laws = laws[i::n]
    if not laws:
        ap.error("--law 또는 --all 필요")
    store.filter = set(laws) if len(laws) < 2000 else None
    system = (PROMPTS / "system_base.md").read_text(encoding="utf-8")
    schema = json.loads((PROMPTS / "schemas" / f"{args.task}.json").read_text(encoding="utf-8"))
    art_filter = set(args.articles.split(",")) if args.articles else None
    # haiku keeps its own default: no thinking setting is sent unless --think asks for one
    think = None if args.think is None and "haiku" in str(getattr(client, "model", "") or "") else \
        (args.task != "classify") if args.think is None else args.think == "on"

    outdir = args.out / "llm" / ("_dry" if args.dry_run else args.task)
    outdir.mkdir(parents=True, exist_ok=True)
    total = 0
    progress = {"task": args.task, "docs_total": len(laws), "docs_done": 0, "jobs_run": 0,
                "shard": args.shard, "model": client.model}
    many = len(laws) > 1
    intr = interrupt.install()
    from lawlean.platform import tui
    dash = tui.Null() if args.dry_run else tui.start(f"04 {args.task}", len(laws), client, intr, sub=str(outdir), unit="문서")
    jc = {"ok": 0, "fail": 0, "rejected": 0}
    for di, law in enumerate(log.track(laws, desc=f"{args.task} 문서", unit="문서") if many and not dash.active else laws):
        dash.update(di, ok=jc["ok"], fail=jc["fail"], note=law)
        path = outdir / f"{law}.{'md' if args.dry_run else 'jsonl'}"
        jobs = list(build_jobs(args.task, store, law, art_filter, args.skip_deleted))
        if args.limit:
            jobs = jobs[: args.limit]
        if args.dry_run:
            with path.open("w", encoding="utf-8") as fh:
                fh.write(f"<!-- SYSTEM -->\n{system}\n")
                for key, prompt in jobs:
                    fh.write(f"\n\n<!-- ===== {key} ===== -->\n{prompt}\n")
            log.say(2, f"[dry] {law}: {len(jobs)}건 → {path}")
            continue
        done = load_done(path)
        jobs = [(k, p) for k, p in jobs if k not in done]
        title = (store.laws.get(law) or {}).get("title", "")
        # One num_ctx per document, sized to its longest prompt: constant within the document so the
        # model is not reloaded and the shared prompt prefix stays cached. 문서마다 하나의 num_ctx.
        ctx_cap = int(os.environ.get("LAWLEAN_NUM_CTX_MAX", "65536"))
        reserve = output_reserve(think)
        need = {k: est_tokens(system + p) + reserve for k, p in jobs}
        too_long = [k for k in need if need[k] > ctx_cap and not args.num_ctx]
        if too_long:
            log.say(1, f"  {law}: {len(too_long)}건은 추정 {max(need[k] for k in too_long)} 토큰 > 상한 {ctx_cap} → 건너뜀 "
                       f"(LAWLEAN_NUM_CTX_MAX 를 올리면 다음 실행에서 처리). too long, skipped")
            with path.open("a", encoding="utf-8") as fh:
                for k in too_long:
                    fh.write(json.dumps({"key": k, "ok": False, "error": "too_long", "est_tokens": need[k]}, ensure_ascii=False) + "\n")
            jobs = [(k, p) for k, p in jobs if k not in set(too_long)]
        doc_ctx = args.num_ctx or ctx_bucket(max([need[k] for k, _ in jobs], default=0))
        log.say(2, f"[{args.task}] {law} {title}: {len(jobs)}건 (완료 {len(done)}) num_ctx={doc_ctx}")
        lock = threading.Lock()
        if intr.stop.is_set():
            break
        with path.open("a", encoding="utf-8") as fh:
            ex = ThreadPoolExecutor(args.workers)
            futs = {ex.submit(runlog.call_with, {"law": law, "task": args.task}, client.chat_json, system, p,
                              job_schema(args.task, k, schema), 0.0, 3, think, doc_ctx): k for k, p in jobs}
            prompts = dict(jobs)
            it = interrupt.completed(futs, intr)
            if not many and not dash.active:
                it = log.track(it, total=len(jobs), desc=f"{args.task} {law}", unit="건")
            for ji, f in enumerate(it, 1):
                key = futs[f]
                try:
                    result, meta = f.result()
                    raw = json.loads(json.dumps(result))
                    if meta.get("finish") in choices.CUT:      # cut off: not an answer, asked again on the next run
                        rec = {"key": key, "ok": False, "error": "cut: the answer reached max_tokens", "raw": raw, "meta": meta}
                    else:
                        rec = {"key": key, "ok": True, "meta": meta,
                               "result": finish_result(args.task, key, result, store, schema, prompts[key])}
                        if args.task in choices.TASKS:
                            rec["raw"] = raw
                except choices.Invalid as e:
                    rec = {"key": key, "ok": False, "error": str(e), "raw": e.raw, "meta": meta}
                    if e.rejected:
                        rec["rejected_targets"] = e.rejected
                        jc["rejected"] += len(e.rejected)
                except OllamaError as e:
                    rec = {"key": key, "ok": False, "error": str(e)}
                with lock:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    fh.flush()
                jc["ok" if rec["ok"] else "fail"] += 1
                dash.update(ok=jc["ok"], fail=jc["fail"], note=f"{law} {ji}/{len(jobs)}건")
                log.say(3, "  " + summarize(args.task, rec))
                if log.LEVEL >= 4:
                    log.say(4, f"----- 프롬프트 {key} -----\n{prompts[key]}")
                    log.say(4, f"----- 결과 {key} -----\n" + json.dumps(rec, ensure_ascii=False, indent=1))
            interrupt.shutdown(ex, intr)
        total += len(jobs)
        progress["docs_done"] += 1
        progress["jobs_run"] += len(jobs)
        progress["last_doc"] = law
        if progress["docs_done"] % 10 == 0 or progress["docs_done"] == len(laws):
            (outdir / "_progress.json").write_text(json.dumps(progress, ensure_ascii=False), encoding="utf-8")
    dash.update(len(laws))
    dash.stop()
    if log.LEVEL >= 0:
        print(f"끝: {total}건" + (" (Ctrl-C 로 중단 — 같은 명령으로 이어서)" if intr.stop.is_set() else ""), file=sys.stderr)
    if jc["rejected"]:
        print(f"refused targets (not in the input or the document): {jc['rejected']} / 거절한 대상 ID", file=sys.stderr)
    runlog.finish_current()
    interrupt.exit_if_abandoned(intr)


if __name__ == "__main__":
    main()
