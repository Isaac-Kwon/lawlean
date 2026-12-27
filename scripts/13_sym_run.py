#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Time-boxed, resumable sym run over a prioritized article set (the step before the full corpus).

Article set, in priority order (validation first), cut to the time budget:
  1. gold laws: every article of 개인정보 보호법, its 시행령, 국가배상법 (gold/ir.jsonl → scored)
  2. the six base codes (헌법·민법·형법·상법·민사소송법·형사소송법): their most-cited articles (--per-base)
  3. hub laws by law-level in-citations (law_edges.csv): each law's most-cited articles (--per-hub)
Needs only 01_enumerate + 02a + 02_build_graph output (run_all.sh stages 01_law/02a_alias/02_law); the rule
decomposition runs inline and the base vocabulary ships in the repo (vocab/). Missing inputs are reported.
Input per article: the article packet + norm slots (lawlean/corpus/slots.py) + rule decomposition hints
(lawlean/nlp/decompose.py: one clause per predicate with actor/target/recipient/cond/modality, and
delegation/sanction/mutatis/definition flags → those slots are to be skipped) + a lexicon: symbols this law
(or its parent law) already has, and base-vocabulary terms (vocab/base_terms.resolved.jsonl) that occur in the text.
Each answer is parsed and emitted to Lean (lawlean/lean/symir.py); on error the model is re-asked with the error.
Laws run in parallel; a law's lexicon grows as its articles are accepted (merge under a per-law lock).

  python3 scripts/13_sym_run.py --out out --plan-only               # show the set and the expected hours
  LAWLEAN_MODEL=qwen4:35b-a3b python3 scripts/13_sym_run.py --out out --workers 8
  Claude (Message Batches, half price; results within 24 h; `ant auth login` or ANTHROPIC_API_KEY):
    LAWLEAN_BACKEND=anthropic python3 scripts/13_sym_run.py --out out --kinds 법률,헌법 --scope all
    # then everything else (시행령·시행규칙 …), reusing that run's vocabulary and skipping its articles:
    LAWLEAN_BACKEND=anthropic python3 scripts/13_sym_run.py --out out --name haiku_rest --exclude-kinds 법률,헌법 --scope all --seed-from haiku_laws
    (submits, waits, validates in plan order, re-submits the failures with their errors; Ctrl-C leaves the batch
    running — the same command with --resume collects it. --sync = direct requests, e.g. a gold smoke test.)
      --per-law: one batch per law (definition articles first, law glossary in the system block);
      --candidates: subject/tgt/obj chosen among clause candidates and defined terms (llmops/assembly.py);
      --label-hints STORE [--label-drafts]: add the annotation labels of each article as a clause table the model may
      disagree with (llmops/labelhints.py; another prompt version, one per run directory). Off by default;
      --dump-requests FILE: write the first round's requests and exit (no network).
  Runs until Ctrl-C (or --hours); in-flight requests finish, report.md is rewritten every 50 articles and at the end.
  The same command resumes: finished articles are skipped.
Writes out/sym_run/<timestamp or --name>/ (--resume continues the latest run): plan.tsv, answers.jsonl (every try), lean/<law group>.lean + .json, report.md
(accept rate, tries, tokens, throughput, gold scores: slot alignment, norm kind, skip kind), run_<stamp>.log.
  cd lean && for f in ../out/sym_run/<name>/lean/*.lean; do lake env lean $f; done
시간 예산 안에서 우선순위 조문 집합에 기호 IR 을 돌린다. 같은 명령으로 이어서 실행된다.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import json
import os
import re
import sys
import threading
import time
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import config, log  # noqa: E402
from lawlean.platform import interrupt  # noqa: E402
from lawlean.platform import progress as job_progress  # noqa: E402
from lawlean.llm import runlog  # noqa: E402
from lawlean.llmops import perlaw  # noqa: E402
from lawlean.llmops.policy import batch_upload_workers  # noqa: E402
from lawlean.corpus import slots as slots_mod  # noqa: E402
from lawlean.nlp.decompose import decompose  # noqa: E402
from lawlean.llm.store import Store  # noqa: E402
from lawlean.lean.symir import CORE_ROLES, SymError, to_lean  # noqa: E402

_spec = importlib.util.spec_from_file_location("sym_trial", ROOT / "scripts" / "sym_trial.py")
trial = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(trial)  # type: ignore[union-attr]

GOLD_LAWS = ["L011357", "L011468", "L001242"]
BASE_CODES = ["L001444", "L001706", "L001692", "L001702", "L001700", "L001671"]
PIPA_LEX = ROOT / "sym" / "examples" / "L011357.sym.json"
BASE_VOCAB = ROOT / "vocab" / "base_terms.resolved.jsonl"
SKIP_FLAGS = {"delegation": "delegation", "sanction": "sanction", "mutatis": "mutatis", "definition": "definition",
              "deeming": "deeming"}


# ---------------------------------------------------------------- plan
def article_citations(out: Path) -> tuple[Counter, dict]:
    """(article uid → number of distinct other laws citing it, law → set of its cited articles)."""
    by_art: dict[str, set] = defaultdict(set)
    for ln in log.lines(out / "edges.jsonl", desc="edges"):
        e = json.loads(ln)
        if e.get("kind") != "ref" or not e.get("dst"):
            continue
        m = re.match(r"(L\d+\.A\d+(?:_\d+)?)", e["dst"])
        if m and not e["src"].startswith(e["dst"].split(".")[0] + "."):
            by_art[m.group(1)].add(e["src"].split(".")[0])
    c = Counter({k: len(v) for k, v in by_art.items()})
    per_law: dict[str, list] = defaultdict(list)
    for k, n in c.most_common():
        per_law[k.split(".")[0]].append(k)
    return c, per_law


def law_ranking(out: Path) -> list[str]:
    citing: dict[str, set] = defaultdict(set)
    with (out / "law_edges.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["type"] == "ref" and r["source"] != r["target"]:
                citing[r["target"]].add(r["source"])
    return sorted(citing, key=lambda x: -len(citing[x]))


def make_plan(store: Store, out: Path, n_max: int, per_base: int, per_hub: int,
              kinds: set | None = None, scope: str = "cited", exclude: set | None = None) -> list[tuple[str, str, str]]:
    """[(article uid, law uid, group)] in priority order. kinds: only laws of these kinds (법률, 헌법 …).
    scope "cited": the most-cited articles per base code / hub law; "all": every article of every selected law
    (gold → base codes → laws by law-level citations → uncited laws; inside a law most-cited articles first)."""
    _, per_law = article_citations(out)
    plan, seen = [], set()
    ok_kind = (lambda law: (not kinds or store.laws[law].get("kind") in kinds)
               and (not exclude or store.laws[law].get("kind") not in exclude))

    def add(k, law, g):
        if k not in seen:
            seen.add(k)
            plan.append((k, law, g))

    def law_articles(law, limit=None):
        try:
            arts = dict(store.articles(law))
        except FileNotFoundError:
            return []
        live = [k for k in arts if not arts[k].get("deleted")]
        cited = [k for k in per_law.get(law, []) if k in arts and not arts[k].get("deleted")]
        if scope == "all":
            return cited + [k for k in live if k not in set(cited)]
        return cited[:limit]
    for law in GOLD_LAWS:
        if law in store.laws and ok_kind(law):
            for k in law_articles(law, None) if scope == "all" else [k for k, a in store.articles(law) if not a.get("deleted")]:
                add(k, law, "gold")
    for law in BASE_CODES:
        if law in store.laws and ok_kind(law):
            for k in law_articles(law, per_base):
                add(k, law, "base")
    ranked = law_ranking(out)
    rest = [u for u, d in store.laws.items() if d.get("corpus", "law") == "law" and u not in set(ranked)] if scope == "all" else []
    for law in ranked + rest:
        if len(plan) >= n_max:
            break
        if law in GOLD_LAWS or law in BASE_CODES or law not in store.laws or not ok_kind(law):
            continue
        for k in law_articles(law, per_hub):
            add(k, law, "hub" if scope == "cited" else "law")
    return plan[:n_max]


PLAN_FLAGS = ("kinds", "exclude_kinds", "scope", "per_base", "per_hub", "per_law")


def resolve_plan(a, ap, od: Path, store: Store, n_max: int, old: list) -> list:
    """The plan of this invocation, written to plan.tsv when it changes. A run that has submitted or answered
    something keeps its plan: flags left at their default come from plan_args.json, other values are refused, and
    a larger --max-articles/--hours only appends. Before that the plan is rebuilt from the flags."""
    plan_p, args_p, ans = od / "plan.tsv", od / "plan_args.json", od / "answers.jsonl"
    started = bool(old) and ((od / "batch_state.json").exists() or (ans.exists() and ans.stat().st_size > 0))
    stored = json.loads(args_p.read_text(encoding="utf-8")) if started and args_p.exists() else {}
    if stored:
        other = [k for k in PLAN_FLAGS if getattr(a, k) not in (ap.get_default(k), stored[k])]
        if other:
            sys.exit(f"{', '.join('--' + k.replace('_', '-') for k in other)}: not the flags of this run's plan "
                     f"({plan_p}). Leave them out to continue it, or use another --name for a new plan.")
        for k in PLAN_FLAGS:
            setattr(a, k, stored[k])

    def build():
        plan = make_plan(store, a.out, n_max, a.per_base, a.per_hub,
                         {k.strip() for k in a.kinds.split(",") if k.strip()} or None, a.scope,
                         {k.strip() for k in a.exclude_kinds.split(",") if k.strip()} or None)
        return order(plan)

    def order(plan):
        if a.per_law and plan:
            store.filter = {law for _, law, _ in plan}     # the graph loads once, for the plan's laws only
            plan = perlaw.order_per_law(plan, perlaw.definition_articles(store, plan))
        return plan

    if a.plan_file:
        plan = order([tuple(ln.rstrip("\n").split("\t")) for ln in a.plan_file.open(encoding="utf-8")][1:])
        sp = od / "batch_state.json"
        if sp.exists():
            have = {k for k, _, _ in plan}
            rounds = json.loads(sp.read_text(encoding="utf-8"))["rounds"]
            if any(it["key"] not in have for r in rounds if not r["collected"] for it in r["items"].values()):
                sys.exit(f"--plan-file {a.plan_file}: a submitted batch holds articles that are not in this plan")
    elif not started:
        plan = build()
    elif (a.max_articles or a.hours) and n_max > len(old):
        have = {k for k, _, _ in old}
        plan = old + [row for row in build() if row[0] not in have][:n_max - len(old)]
    else:
        plan = old
    if plan != old:
        with plan_p.open("w", encoding="utf-8") as fh:
            fh.write("article\tlaw\tgroup\n")
            for row in plan:
                fh.write("\t".join(row) + "\n")
    if stored or not started:
        args_p.write_text(json.dumps({k: getattr(a, k) for k in PLAN_FLAGS}, ensure_ascii=False), encoding="utf-8")
    return plan


# ---------------------------------------------------------------- lexicon
def load_base_vocab() -> list[dict]:
    if not BASE_VOCAB.exists():
        return []
    out = []
    for ln in BASE_VOCAB.open(encoding="utf-8"):
        r = json.loads(ln)
        out.append({"name": r["name"], "arity": 1 if r.get("sig") == "P" else 2, "kind": "prim",
                    "src": r.get("src") or "", "gloss": r.get("gloss") or r.get("surface", ""),
                    "_surface": (r.get("surface") or r["name"]).replace(" ", ""), "_base": True})
    return out


def hints(art: dict) -> tuple[str, set]:
    """Rule decomposition of every unit of the article → text block, and the units whose slots should be skipped."""
    lines, skip_units = [], set()
    def texts(n):
        yield n.get("text") or ""
        for c in n.get("children") or []:
            yield from texts(c)
    for t in texts(art):
        for s in slots_mod.sentences(t):
            for c in decompose(s):
                f = c["frame"]
                flags = [SKIP_FLAGS[k] for k in SKIP_FLAGS if f.get(k)]
                bits = [f"술어={c['pred'] or '?'}", f"양태={c['mod']}"]
                for k, lab in (("actor", "주체"), ("target", "대상"), ("recipient", "상대"), ("means", "수단"),
                               ("cond", "조건"), ("exc", "예외"), ("deadline", "기한"), ("threshold", "수량"),
                               ("refs", "참조")):
                    v = f.get(k)
                    if v:
                        bits.append(f"{lab}={v if isinstance(v, str) else '/'.join(map(str, v))}"[:80])
                if f.get("actor_kind") == "any_of":
                    bits.append("주체=선택적(any_of): 각자 또는 한 명? note 에 적을 것")
                if flags:
                    bits.append("규칙판정=" + ",".join(flags))
                lines.append(f"- {c['text'][:90]} :: " + "; ".join(bits))
    return "\n".join(lines[:40]), skip_units


def lexicon_for(vocab: list[dict], base: list[dict], text: str, limit: int = 220) -> list[dict]:
    """Symbols to show: the law's own (all if few; else those named in the text + most recent) + base terms in the text."""
    t = re.sub(r"\s", "", text)
    own = vocab if len(vocab) <= limit else (
        [v for v in vocab if v["name"] in t] + [v for v in vocab[-(limit // 2):] if v["name"] not in t])
    names = {v["name"] for v in own}
    extra = [b for b in base if b["_surface"] in t and b["name"] not in names][:60]
    return own + extra


# ---------------------------------------------------------------- gold scoring
SKIPS = {"delegation", "sanction", "deeming", "definition", "mutatis"}


def load_axes(od: Path) -> dict:
    """Backfilled tgt/obj per (article, slot) from 14_sym_axes.py (answers_axes.jsonl), if any."""
    p = od / "answers_axes.jsonl"
    ax = {}
    if p.exists():
        for ln in p.open(encoding="utf-8"):
            r = json.loads(ln)
            for n in r.get("norms") or []:
                ax[(r["key"], n.get("slot"))] = n
    return ax


def with_axes(norm: dict, key: str, ax: dict) -> dict:
    b = ax.get((key, norm.get("slot")))
    return {**{k: b[k] for k in ("tgt", "tgt_class", "obj", "obj_class") if b and b.get(k)}, **{k: v for k, v in norm.items() if v}} if b else norm


def gold_scores(gold: dict, accepted_rows: list[dict], ax: dict | None = None) -> dict:
    ax = ax or {}
    n = slot_ok = kind_ok = skip_ok = skip_n = norm_n = 0
    tc = oc = has_t = has_o = 0
    for r in accepted_rows:
        g = gold.get(r["key"])
        if not g:
            continue
        n += 1
        gn = {x["slot"]: x for x in (g.get("ir") or {}).get("norms", [])}
        an = {x.get("slot"): with_axes(x, r["key"], ax) for x in r["answer"].get("norms", []) if isinstance(x, dict)}
        slot_ok += int(set(gn) == set(an))
        for s, x in gn.items():
            a = an.get(s)
            if not a:
                continue
            gk = x.get("kind", "")
            if gk in SKIPS or a.get("skip"):
                skip_n += 1
                skip_ok += int(a.get("skip") == gk)
            else:
                norm_n += 1
                kind_ok += int(a.get("kind") == gk)
                has_t += int(bool(a.get("tgt_class")))
                has_o += int(bool(a.get("obj_class")))
                tc += int(bool(a.get("tgt_class")) and a.get("tgt_class") == x.get("target_class"))
                oc += int(bool(a.get("obj_class")) and a.get("obj_class") == x.get("object_class"))
    return {"articles": n, "slots_aligned": slot_ok / max(1, n), "norm_kind": kind_ok / max(1, norm_n),
            "skip_kind": skip_ok / max(1, skip_n), "norms": norm_n, "skips": skip_n,
            "tgt_class": tc / max(1, has_t), "obj_class": oc / max(1, has_o), "tgt_n": has_t, "obj_n": has_o}


def recheck(a, od: Path, store: Store, state: dict, group_of, base_vocab: list, ans_p: Path, context=None) -> None:
    """Re-validate the last answer of every article that ended failed, with the current parser (autofix);
    passing ones are appended as accepted rows (try = "recheck"). No LLM. Law groups run in parallel
    (--judge-workers); see lawlean/llmops/recheck.py."""
    from lawlean.llmops import recheck as recheck_mod
    n_cand, n_ok = recheck_mod.run(sys.modules[__name__], store, state, group_of, base_vocab, ans_p,
                                   workers=a.prep_procs, context=context, say=lambda m: log.say(1, m))
    print(f"재검사: 실패 조문 {n_cand}개 중 {n_ok}개 통과 → {ans_p} 에 추가 (tgt/obj 는 14_sym_axes.py 로 보충)")


# ---------------------------------------------------------------- Anthropic Message Batches
_PREP_JOB: list = [None]
_CAPTURE: list = [None]       # set in forked validation workers: write() collects rows instead of writing


def _judge_group(job):
    """Forked worker: validate one law group's answers in plan order (the lexicon grows within a group only, so
    groups are independent). → (group, [(key, ok, note)], rows, final group state)."""
    gk, entries = job
    _CAPTURE[0] = []
    out = []
    for key, law, g, attempt, parsed, meta, last in entries:
        try:
            art, sl, packet = _PREP_JOB[1](key, law)
            user, lex = _PREP_JOB[2](art, law, packet)
            ok, note = _PREP_JOB[3](key, law, g, sl, lex, parsed, meta, attempt, time.time(), last)
        except Exception as e:  # noqa: BLE001 — one bad article never kills the group or the pool
            err = f"검사 중 예외 {type(e).__name__}: {str(e)[:160]}"
            _CAPTURE[0].append({"key": key, "law": law, "group": g, "try": attempt + 1, "ok": False, "errors": [err],
                                "answer": parsed, "final": last, "endpoint": meta.get("endpoint"), "model": meta.get("model")})
            ok, note = False, f"\n\n[이전 답의 오류 — 스키마대로 전체를 다시 답할 것]\n- {err}"
        out.append((key, ok, note))
    rows, _CAPTURE[0] = _CAPTURE[0], None
    return gk, out, rows, _PREP_JOB[4][gk]


def _child_init():
    """Forked prep workers: no output (the TUI owns the terminal and its lock may have been held at fork time)
    and no Ctrl-C (the parent handles it and terminates the pool)."""
    import signal
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
    log.TUI = False


def _prep_job(job):
    """Top-level so forked pool workers can call it; the real builder is set in _PREP_JOB before the fork."""
    return _PREP_JOB[0](job)


def run_batch(a, od: Path, client, system: str, todo, plan, prep, make_user, judge, write, intr, rl, vctx=None) -> None:
    """Rounds of Message Batches: round 0 = every remaining article; each later round = the articles whose
    answer failed validation, re-asked with the errors (up to --retries). State in batch_state.json, so the same
    command (--resume) picks up a submitted batch after a restart. Results are validated in plan order.
    배치 제출 → 대기 → 결과 검사 → 실패분은 오류를 붙여 다음 배치. 같은 명령(--resume)으로 이어짐."""
    from lawlean.llm.claude import cost as claude_cost
    from lawlean.llm.ollama import est_tokens
    sp = od / "batch_state.json"
    bs = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {"rounds": [], "spent_usd": 0.0}
    order = {k: i for i, (k, _, _) in enumerate(plan)}
    info = {k: (law, g) for k, law, g in plan}
    think = a.think == "on"

    def save():
        tmp = sp.with_suffix(".tmp")
        tmp.write_text(json.dumps(bs, ensure_ascii=False), encoding="utf-8")
        tmp.replace(sp)

    def _one_req(job, rnd):
        i, key, attempt, note, carries = job
        law, g = info[key]
        art, sl, packet = prep(key, law)
        if not sl:
            return i, key, attempt, carries, None, None, 0, ""
        user, _ = make_user(art, law, packet, note)
        cid = f"r{rnd}_{i}"
        gl = vctx["glossary"](law)                                      # "" unless --per-law
        params = client.build_params((system, gl) if gl else system, user, think, ttl="1h")  # batches run long: 1 h cache
        return (i, key, attempt, carries, cid, params, est_tokens(user[1] if isinstance(user, tuple) else user),
                gl + (user[0] if isinstance(user, tuple) else ""))

    sys_tok = est_tokens(system)

    def chunk_cost(n, est_in, prefixes):
        nl = max(1, len(prefixes))
        P = sum(est_tokens(p) for p in prefixes) / nl              # a law's lexicon block, written once per law
        return n * claude_cost(client.model, {"input_tokens": est_in / n,
                                              "cache_read_input_tokens": (sys_tok + P) * max(0, n - nl) / n,
                                              "cache_creation": {"ephemeral_1h_input_tokens": (sys_tok + nl * P) / n},
                                              "output_tokens": a.est_out}, batch=True)

    class View:          # what the TUI shows: one row per batch of the current round
        model = client.model
        rows: list = []

        def snapshot(self):     # newest batch on top, finished ones below
            rs = [dict(r, _i=i) for i, r in enumerate(self.rows)]
            rs.sort(key=lambda r: (r.get("state") == "끝", -r["_i"]))
            return rs
    view = View()
    from lawlean.platform import tui
    dash = tui.start("13 sym_run · 배치", 0, view, intr, sub=str(od))

    upload_errors: list[str] = []
    retry_of: dict = {}                       # key → (retry note, carries), to send an article that did not go up

    def submit(items, rnd):
        """items = [(key, attempt, note, carries)]. Requests are built in parallel processes and uploaded as
        soon as a chunk is ready (an upload thread, so building goes on meanwhile); the server starts on each
        chunk right away. The round records only uploaded requests, saved after every upload, so Ctrl-C at any
        point leaves a consistent state (what was not uploaded is picked up by the next --resume)."""
        from concurrent.futures import ThreadPoolExecutor
        t0 = time.time()
        jobs = [(i, key, attempt, note, carries)
                for i, (key, attempt, note, carries) in enumerate(sorted(items, key=lambda t: order.get(t[0], 0)))]
        if not jobs:
            return False
        _PREP_JOB[0] = lambda job: _one_req(job, rnd)
        procs = a.prep_procs or os.cpu_count() or 1
        ctx = None
        if procs > 1 and len(jobs) > 200:
            import multiprocessing as mp
            if "fork" in mp.get_all_start_methods():
                ctx = mp.get_context("fork")     # children inherit the loaded store/state: nothing to pickle in
        cur = {"round": rnd, "ids": [], "items": {}, "submitted": time.strftime("%Y-%m-%d %H:%M:%S"),
               "collected": False, "est_usd": 0.0}
        bs["rounds"].append(cur)
        save()
        log.say(1, f"배치 {rnd}회차: {len(jobs):,}건 준비 시작 (" + (f"프로세스 {procs}개" if ctx else "단일 프로세스") +
                   f"), {a.batch_chunk:,}건 또는 180 MB마다 바로 업로드")
        slock = threading.Lock()
        up = ThreadPoolExecutor(max_workers=batch_upload_workers("anthropic", True, a.upload_workers))
        futs = []
        stats = {"up": 0, "built": 0, "empty": 0}
        planned = {key: attempt for _, key, attempt, _, _ in jobs}
        retry_of.update({key: (note, carries) for _, key, _, note, carries in jobs})
        cur["planned"] = planned                                     # what is not in items afterwards is sent later

        def upload(chunk, cmeta, est):
            bid = client.submit(chunk)
            with slock:
                cur["ids"].append(bid)
                view.rows = view.rows + [{"name": "…" + bid[-10:], "model": client.model, "state": "제출됨",
                                          "inflight": len(chunk), "ok": 0, "fail": 0, "daily": f"{rnd}회차",
                                          "last_error": f"올림 {time.strftime('%H:%M:%S')}"}]
                cur["items"].update(cmeta)
                cur["est_usd"] = round(cur["est_usd"] + est, 4)
                stats["up"] += len(chunk)
                save()
            log.say(1, f"  업로드 {len(chunk):,}건 → {bid} (추정 ${est:.2f}, 이번 회차 누적 ${cur['est_usd']:.2f})")

        chunk, cmeta, size, est_in, prefixes = [], {}, 0, 0, {}
        chunk_law = ""

        committed = 0.0                        # estimate of the chunks handed to the upload thread, done or not

        def over_budget():
            return a.budget_usd and bs["spent_usd"] + committed + chunk_cost(len(chunk), est_in, prefixes) > a.budget_usd

        def flush():
            nonlocal chunk, cmeta, size, est_in, prefixes, committed
            est = chunk_cost(len(chunk), est_in, prefixes)
            committed += est
            futs.append(up.submit(upload, chunk, cmeta, est))
            chunk, cmeta, size, est_in, prefixes = [], {}, 0, 0, {}

        pool = ctx.Pool(procs, initializer=_child_init) if ctx else None
        it = pool.imap(_prep_job, jobs, chunksize=16) if pool else map(_prep_job, jobs)
        stopped = budget_hit = False
        try:
            for n_done, (i, key, attempt, carries, cid, params, tok, prefix) in enumerate(it, 1):
                if intr.stop.is_set():
                    stopped = True
                    break
                stats["built"] = n_done
                if n_done % 200 == 0 or n_done == len(jobs):
                    el = time.time() - t0
                    dash.update(n_done, total=len(jobs), ok=stats["up"], fail=stats["empty"],
                                note=f"{rnd}회차 요청 준비 {n_done:,}/{len(jobs):,} · 업로드 {stats['up']:,}건 · "
                                     f"배치 {len(cur['ids'])}개 · 남은 준비 약 {el / n_done * (len(jobs) - n_done) / 60:.0f}분")
                if a.per_law and chunk and info[key][0] != chunk_law and len(chunk) >= a.batch_min:
                    if over_budget():
                        budget_hit = True
                        break
                    flush()
                chunk_law = info[key][0]
                if params is None:
                    bs.setdefault("empty", []).append(key)
                    stats["empty"] += 1
                    write({"key": key, "law": info[key][0], "final": True, "ok": False, "empty": True})
                    continue
                sz = len(json.dumps(params, ensure_ascii=False).encode("utf-8"))
                if chunk and (len(chunk) >= a.batch_chunk or size + sz > 180_000_000):
                    if over_budget():
                        budget_hit = True
                        break
                    flush()
                chunk.append((cid, params))
                cmeta[cid] = {"key": key, "attempt": attempt, "carries": carries}
                size += sz
                est_in += tok
                prefixes.setdefault(prefix, 1)
            if chunk and not stopped and not budget_hit:
                if over_budget():
                    budget_hit = True
                else:
                    flush()
        finally:
            if pool:
                pool.terminate()
            for f in futs:
                try:
                    f.result()
                except Exception as e:  # noqa: BLE001 — the round keeps what went up; the rest goes with the next one
                    upload_errors.append(str(e))
                    log.say(1, f"  업로드 실패: {e}")
            up.shutdown()
        if stopped:
            log.say(1, f"중단: 요청 준비 중 Ctrl-C → 업로드된 {stats['up']:,}건만 처리 (나머지는 --resume 때)")
        if budget_hit:
            log.say(1, f"--budget-usd {a.budget_usd} 에 닿아 제출 멈춤 (업로드 {stats['up']:,}건)")
        log.say(1, f"배치 {rnd}회차 제출 끝: {stats['up']:,}건, 배치 {len(cur['ids'])}개, 추정 ${cur['est_usd']:.2f} "
                   f"(배치 반값, 지금까지 실제 ${bs['spent_usd']:.2f}), {time.time() - t0:.0f}초  (상태: {sp})")
        if not cur["ids"]:
            bs["rounds"].remove(cur)
            save()
            return False
        return True

    def fail_if_unsent():
        """An upload failed and its articles never went up in a later round either: not a successful run."""
        if not upload_errors:
            return
        sent_ = {it["key"] for r in bs["rounds"] for it in r["items"].values()} | set(bs.get("empty", []))
        left = [k for k in retry_of if k not in sent_]
        if left or not bs["rounds"]:
            sys.exit(f"업로드 실패로 보내지 못한 조문 {len(left)}개 ({upload_errors[-1][:200]}) — 같은 명령에 --resume 으로 다시")

    try:
        if not any(not r["collected"] for r in bs["rounds"]):
            first = [t for t in todo if t[0] in vctx["defs"]] or todo      # --per-law: definition articles first
            if not submit([(k, 0, "", 0) for k, _, _ in first], len(bs["rounds"])):
                log.say(1, "제출한 요청 없음")
                vctx["finish"]()
                fail_if_unsent()
                return
        _rounds(a, od, client, bs, save, submit, retry_of, order, info, prep, make_user, judge, write, intr, rl, view,
                dash, vctx)
        dash.update(note="Lean 파일과 보고서 쓰는 중 (법령 그룹별 .lean/.json, report.md)")
        t0 = time.time()
        vctx["finish"]()
        log.say(1, f"Lean·보고서 끝 ({time.time() - t0:.0f}초)")
        fail_if_unsent()
    finally:
        dash.stop()


def _rounds(a, od, client, bs, save, submit, retry_of, order, info, prep, make_user, judge, write, intr, rl, view, dash, vctx) -> None:
    while True:
        cur = next((r for r in bs["rounds"] if not r["collected"]), None)
        if cur is None:
            return
        # wait for every batch of the round
        while True:
            sts = [client.status(b) for b in cur["ids"]]
            view.rows = [{"name": "…" + x["id"][-10:], "model": client.model,
                          "state": {"in_progress": "처리 중", "ended": "끝", "canceling": "취소 중"}.get(x["status"], x["status"]),
                          "inflight": x["processing"], "ok": x["succeeded"], "fail": x["errored"] + x["expired"] + x["canceled"],
                          "daily": f"{cur['round']}회차", "last_error": f"제출 {cur['submitted']}"} for x in sts]
            fin = sum(x["succeeded"] + x["errored"] + x["expired"] + x["canceled"] for x in sts)
            dash.update(fin, total=len(cur["items"]), ok=sum(x["succeeded"] for x in sts),
                        fail=sum(x["errored"] + x["expired"] for x in sts),
                        note=f"{cur['round']}회차 서버 처리 중 · {a.batch_poll}초마다 확인 · 누적 ${bs['spent_usd']:.2f}")
            if all(x["status"] == "ended" for x in sts):
                break
            tot = {k: sum(x[k] for x in sts) for k in ("processing", "succeeded", "errored", "expired")}
            log.say(1, f"  [{time.strftime('%H:%M')}] 배치 {cur['round']}회차 대기: 처리 중 {tot['processing']}, "
                       f"완료 {tot['succeeded']}, 오류 {tot['errored']}, 만료 {tot['expired']} — Ctrl-C 로 나가도 "
                       f"--resume 으로 이어서 받음")
            if intr.stop.wait(a.batch_poll):
                log.say(1, f"중단: 배치는 서버에서 계속 처리됨. 받으려면 같은 명령에 --resume --name {od.name}")
                return
        got = {}
        for bi, b in enumerate(cur["ids"], 1):
            for cid, parsed, meta, err in client.results(b, raw_dir=od / "batches"):   # raw kept: batches/<id>.jsonl
                got[cid] = (parsed, meta, err)
                if len(got) % 500 == 0:
                    dash.update(len(got), total=len(cur["items"]), ok=0, fail=0,
                                note=f"{cur['round']}회차 결과 내려받는 중 · 배치 {bi}/{len(cur['ids'])}")
        nxt, spent = [], 0.0
        items = sorted(cur["items"].items(), key=lambda kv: order.get(kv[1]["key"], 0))
        n_ok = n_bad = 0
        # rows already written for this round (a restart in the middle of validation): not judged twice
        # rows carry bcid "<round>:<custom_id>"; rows from before that field only exist for round 0 (key, try 1)
        seen = {}
        ans_p = od / "answers.jsonl"
        if ans_p.exists():
            for ln in ans_p.open(encoding="utf-8"):
                r = json.loads(ln)
                if r.get("bcid"):
                    seen[r["bcid"]] = r
                elif cur["round"] == 0 and r.get("try") == 1:
                    seen.setdefault(f"0:legacy:{r['key']}", r)
        bc = {it["key"]: f"{cur['round']}:{cid}" for cid, it in items}
        state, group_of = vctx["state"], vctx["group_of"]
        groups: dict = {}
        for cid, it in items:
            key, attempt = it["key"], it["attempt"]
            law, g = info[key]
            parsed, meta, err = got.get(cid, (None, {}, "missing"))
            spent += meta.get("cost") or 0.0       # every result of the round, also those judged before a restart
            last = attempt >= a.retries
            old = seen.get(bc[key]) or (seen.get(f"0:legacy:{key}") if cur["round"] == 0 and attempt == 0 else None)
            if old is not None and "요청 실패" not in " ".join(old.get("errors") or []):
                if not old.get("ok") and not old.get("final"):
                    nxt.append((key, attempt + 1, "\n\n[이전 답의 오류 — 고쳐서 전체를 다시 답할 것]\n- " +
                                "\n- ".join((old.get("errors") or [])[:12]), it["carries"]))
                n_ok += bool(old.get("ok"))
                n_bad += not old.get("ok")
                continue
            runlog.set_context(law=law, group=g, task="sym")
            runlog.record(meta, parsed is not None, attempt + 1, err)
            if parsed is not None:
                groups.setdefault(group_of(law), []).append((key, law, g, attempt, parsed, meta, last))
            elif err.startswith(("errored", "expired", "canceled", "missing")):
                # request-level failure (overload, credit, expiry): never counts as a try and never final, so a
                # later --resume picks it up again even after the 2 in-run resubmits
                write({"key": key, "law": law, "try": attempt + 1, "errors": [f"요청 실패: {err}"], "final": False,
                       "bcid": bc[key]})
                if it["carries"] < 2:
                    nxt.append((key, attempt, "", it["carries"] + 1))
            else:
                # refusal, truncated or non-JSON answer: counts as a failed try
                fin = last or err.startswith("refusal")
                write({"key": key, "law": law, "group": g, "try": attempt + 1, "ok": False, "errors": [err],
                       "final": fin, "endpoint": meta.get("endpoint"), "model": meta.get("model"), "bcid": bc[key]})
                if not fin:
                    nxt.append((key, attempt + 1, f"\n\n[이전 답의 오류 — JSON 하나만, 끝까지 답할 것]\n- {err[:300]}",
                                it["carries"]))
        carry = {key: c["carries"] for c in cur["items"].values() for key in [c["key"]]}
        total = sum(len(v) for v in groups.values())
        _PREP_JOB[1:] = [prep, make_user, judge, state]
        procs = a.prep_procs or os.cpu_count() or 1
        ctx = None
        if procs > 1 and total > 200 and len(groups) > 1:
            import multiprocessing as mp
            if "fork" in mp.get_all_start_methods():
                ctx = mp.get_context("fork")
        log.say(1, f"{cur['round']}회차 답 검사: {total:,}건, 법령 그룹 {len(groups):,}개, " +
                   (f"프로세스 {procs}개" if ctx else "단일 프로세스") + " (Ctrl-C 해도 쓴 결과는 남고 --resume 이 이어서 검사)")
        jobs = sorted(groups.items(), key=lambda kv: -len(kv[1]))           # biggest groups first
        pool = ctx.Pool(procs, initializer=_child_init) if ctx else None
        it_ = pool.imap_unordered(_judge_group, jobs) if pool else map(_judge_group, jobs)
        done_n, t0 = 0, time.time()
        try:
            for gk, res, rows, st in it_:
                for r in rows:
                    r["bcid"] = bc.get(r["key"])
                    write(r)
                    if r.get("ok"):
                        vctx["rows_ok"].append(r)
                state[gk] = st
                rmap = {r["key"]: r for r in rows}
                for key, ok, note in res:
                    n_ok += ok
                    n_bad += not ok
                    r = rmap.get(key)
                    if not ok and r is not None and not r.get("final"):
                        nxt.append((key, r["try"], note, carry.get(key, 0)))
                done_n += len(res)
                el = time.time() - t0
                dash.update(done_n, total=total, ok=n_ok, fail=n_bad,
                            note=f"{cur['round']}회차 결과 검사 중 · 남은 약 {el / max(1, done_n) * (total - done_n) / 60:.0f}분 · ${spent:.2f}")
                if intr.stop.is_set():
                    log.say(1, "중단: 검사 중 Ctrl-C → 여기까지 쓴 결과는 남음. --resume 이 나머지를 검사")
                    return
        finally:
            if pool:
                pool.terminate()
        dash.update(len(items), total=len(items), ok=n_ok, fail=n_bad, note=f"{cur['round']}회차 검사 끝 · ${spent:.2f}")
        cur["collected"] = True
        cur["spent_usd"] = round(spent, 4)
        bs["spent_usd"] = round(bs["spent_usd"] + spent, 4)
        save()
        ok_n = sum(1 for cid, _ in items if got.get(cid, (None,))[0] is not None)
        log.say(1, f"배치 {cur['round']}회차 결과: 응답 {ok_n}/{len(items)}, 실제 비용 ${spent:.2f} (누적 ${bs['spent_usd']:.2f}), "
                   f"다음 회차 {len(nxt)}건")
        rl.write()
        sent = {it["key"] for r in bs["rounds"] for it in r["items"].values()} | set(bs.get("empty", []))
        queued = {t[0] for t in nxt}
        items_of = {it["key"] for it in cur["items"].values()} | set(bs.get("empty", []))
        for k, attempt in (cur.get("planned") or {}).items():     # upload failed, budget or Ctrl-C: not sent yet
            if k not in items_of and k not in queued:
                note, carries = retry_of.get(k, ("", 0))
                nxt.append((k, attempt, note, carries))
                queued.add(k)
        if a.per_law:           # the articles held back while the definition articles ran
            nxt += [(k, 0, "", 0) for k in vctx["todo"] if k not in sent and k not in queued]
        if nxt and not intr.stop.is_set():
            dash.update(0, total=len(nxt), ok=0, fail=0, note=f"{len(bs['rounds'])}회차 재시도 요청 만드는 중 ({len(nxt):,}건)")
            submit(nxt, len(bs["rounds"]))


def dump_requests(a, client, system: str, todo: list, prep, make_user, glossary) -> None:
    """--dump-requests: the first round's requests as JSONL {custom_id, key, law, params | system+user}."""
    from lawlean.llm.claude import Claude
    shim = SimpleNamespace(model=client.model, max_tokens=int(os.environ.get("LAWLEAN_MAX_TOKENS") or 16000),
                           effort=os.environ.get("LAWLEAN_EFFORT") or None)
    a.dump_requests.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with a.dump_requests.open("w", encoding="utf-8", newline="\n") as out:
        for i, (key, law, _) in enumerate(todo):
            art, sl, packet = prep(key, law)
            if not sl:
                continue
            user, _ = make_user(art, law, packet)
            gl = glossary(law)
            row = {"custom_id": f"r0_{i}", "key": key, "law": law}
            if client.backend == "anthropic":
                row["params"] = Claude.build_params(shim, (system, gl) if gl else system, user, a.think == "on", "1h")
            else:
                row.update(model=client.model, system=system + ("\n\n" + gl if gl else ""), user=user)
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    print(f"dry run: {n} requests → {a.dump_requests}")


def write_history(od: Path, entry: dict) -> None:
    """Append one invocation to history.jsonl and rebuild history.md (every run of this directory: resume,
    retry-failed, recheck, seed-from …), with the batch rounds and a link to batch_stats.md."""
    hp = od / "history.jsonl"
    with hp.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    hs = [json.loads(ln) for ln in hp.open(encoding="utf-8") if ln.strip()]
    md = [f"# 실행 이력: {od.name}", "",
          "한 줄 = 이 디렉터리에서 13_sym_run 을 한 번 실행한 것. 누적 수락은 그 실행이 끝났을 때의 answers.jsonl 기준. "
          "새 수락은 LLM 답(새 요청·재시도)과 recheck(코드 변경으로 기존 답이 통과)로 나눔.", "",
          "| 시각 | 코드 | 모드 | 옵션 | 시도한 조문 | 새 수락 (LLM / recheck) | 누적 수락 | 수락률 | 요청 | 입력 토큰 (캐시) | 출력 토큰 | 비용 | 누적 비용 |",
          "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    cum = 0.0
    for h in hs:
        cum += h.get("cost_usd") or 0
        md.append(f"| {h['stamp']} | {h.get('commit', '')} | {h.get('mode')} | {' '.join(h.get('flags') or []) or '-'} | "
                  f"{h.get('tried', 0):,} | {h.get('new_accepted', 0):,} ({h.get('new_by_llm', 0):,} / {h.get('new_by_recheck', 0):,}) | "
                  f"{h.get('accepted', 0):,}/{h.get('finals', 0):,} | {h.get('accepted', 0) / max(1, h.get('finals', 0)):.1%} | "
                  f"{h.get('requests', 0):,} | {h.get('prompt_tokens', 0):,} ({h.get('cached_tokens', 0):,}) | "
                  f"{h.get('output_tokens', 0):,} | ${h.get('cost_usd', 0):.2f} | ${cum:.2f} |")
    sp = od / "batch_state.json"
    if sp.exists():
        bs = json.loads(sp.read_text(encoding="utf-8"))
        md += ["", "## 배치 회차", "", "| 회차 | 제출 | 요청 | 배치 수 | 추정 비용 | 실제 비용 | 결과 받음 |", "|---:|---|---:|---:|---:|---:|---|"]
        for r in bs["rounds"]:
            md.append(f"| {r['round']} | {r.get('submitted', '')} | {len(r.get('items', {})):,} | {len(r.get('ids', []))} | "
                      f"${r.get('est_usd', 0):.2f} | " + (f"${r['spent_usd']:.2f}" if "spent_usd" in r else "-") +
                      f" | {'예' if r.get('collected') else '아니오'} |")
    md += ["", "토큰·캐시·stop_reason 세부 통계: [batch_stats.md](batch_stats.md) (`scripts/18_batch_stats.py`), "
               "각 실행의 보고서: `reports/report_<시각>.md`, 요청 로그: `runlog/`"]
    (od / "history.md").write_text("\n".join(md) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- run
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--name", help="출력 디렉터리 별칭 (있으면 이어서). 없으면 새 시각 디렉터리 out/sym_run/YYYYMMDD_HHMMSS")
    ap.add_argument("--run-dir", type=Path, help="출력 디렉터리를 직접 지정 (OUT/sym_run/<name> 대신; batch_recover 용)")
    ap.add_argument("--upload-workers", type=int, help="배치 업로드 동시 수 (Anthropic 은 항상 1)")
    ap.add_argument("--resume", action="store_true", help="가장 최근 실행을 이어서 (= --name latest)")
    ap.add_argument("--retry-failed", action="store_true", help="이어서 할 때 실패로 끝난 조문도 다시 (계획 순서대로, 새 조문과 함께)")
    ap.add_argument("--only-failed", action="store_true", help="실패로 끝난 조문만 다시 돌리고 멈춤")
    ap.add_argument("--recheck", action="store_true",
                    help="LLM 없이: 실패한 조문의 마지막 답을 지금 파서(자동 보정 포함)로 다시 검사해 통과하면 수락 (tgt/obj 는 14 로 보충)")
    ap.add_argument("--num-ctx", type=int, default=int(__import__("os").environ.get("LAWLEAN_NUM_CTX_FIXED", "32768")),
                    help="Ollama num_ctx, 실행 내내 고정 (기본 32768). 요청마다 값이 바뀌면 Ollama 가 모델을 다시 올리려고 "
                         "동시 요청을 붙잡은 채 멈출 수 있음 (2026-12-10). 넘는 조문은 too_long 으로 기록")
    ap.add_argument("--sync", action="store_true",
                    help="anthropic 백엔드: 배치 대신 바로 요청 (기본은 Message Batches — 반값, 결과는 24시간 안)")
    ap.add_argument("--batch-poll", type=int, default=60, help="배치 상태 확인 간격 (초)")
    ap.add_argument("--est-out", type=int, default=1700, help="비용 추정용 조문당 출력 토큰")
    ap.add_argument("--budget-usd", type=float, default=0, help="배치 제출 전 추정 비용 상한 (0 = 없음; 넘으면 계획 순서대로 자름)")
    ap.add_argument("--hours", type=float, default=0, help="이 시간이 지나면 새 조문을 시작하지 않음 (0 = 제한 없음, Ctrl-C 로 멈춤)")
    ap.add_argument("--rate", type=float, default=2.5, help="계획용 처리량 가정 (조문/분, 재시도 포함)")
    ap.add_argument("--max-articles", type=int, default=0, help="계획 조문 수. 0 이면 hours×60×rate, 시간 제한도 없으면 20000")
    ap.add_argument("--per-base", type=int, default=60, help="기본 6법 각각에서 가져올 피인용 상위 조문 수")
    ap.add_argument("--per-hub", type=int, default=8, help="허브 법령 각각에서 가져올 피인용 상위 조문 수")
    ap.add_argument("--kinds", default="", help="이 종류의 법령만 (쉼표: 법률,헌법). 시행령·시행규칙·규칙 제외할 때")
    ap.add_argument("--exclude-kinds", default="", help="이 종류의 법령은 빼고 (쉼표: 법률,헌법 → 시행령·시행규칙 등 나머지)")
    ap.add_argument("--seed-from", default="",
                    help="다른 실행 이름(쉼표): 거기서 끝난 조문은 건너뛰고, 수락된 어휘를 법령 그룹에 미리 넣음 (예: haiku_laws)")
    ap.add_argument("--scope", choices=["cited", "all"], default="cited",
                    help="cited: 법령마다 피인용 상위 조문 / all: 고른 법령의 모든 조문 (피인용 많은 법령·조문 먼저)")
    ap.add_argument("--batch-chunk", type=int, default=2000,
                    help="배치 하나에 넣을 요청 수 (준비되는 대로 이만큼씩 바로 업로드; 기본 2000)")
    ap.add_argument("--prep-procs", "--judge-workers", type=int, default=0,
                    help="배치 요청 준비·답 검사·--recheck 프로세스 수 (0 = CPU 코어 수). 배치 쪽은 fork 가능한 OS에서만 병렬, "
                         "--recheck 는 Windows 에서도 병렬")
    ap.add_argument("--workers", type=int, help="동시 요청 수"+" (기본: --backends JSON 의 workers, 없으면 8)")
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--think", choices=["on", "off"], default="off")
    ap.add_argument("--plan-only", action="store_true")
    ap.add_argument("--host"); ap.add_argument("--model"); ap.add_argument("--backend", choices=["ollama", "openai", "openrouter", "anthropic"])
    ap.add_argument("--backends", help="여러 엔드포인트 부하분산 JSON (server/backends.example.json). 기본 LAWLEAN_BACKENDS")
    ap.add_argument("--per-law", action="store_true",
                    help="법령 단위 배치: 정의 조문 먼저, 법령 정의어를 system 블록에 (법령마다 배치 하나)")
    ap.add_argument("--batch-min", type=int, default=1,
                    help="--per-law 에서 작은 법령을 묶기: 요청이 이만큼 모이기 전에는 법령이 바뀌어도 업로드하지 않음")
    ap.add_argument("--candidates", action="store_true",
                    help="후보 제한 조립: 절·조사 후보를 packet 에 넣고 subject/tgt/obj 는 후보 id 에서만")
    ap.add_argument("--label-hints", type=Path, help="주석 저장소(annot_import 실행 또는 records.jsonl): 조문의 절 라벨 표를 "
                    "프롬프트에 더함 (모델은 이유를 적고 달리 답할 수 있음; 기본 꺼짐)")
    ap.add_argument("--label-table", type=Path, help="--label-hints 의 읽기 표 (기본 vocab/readings.tsv)")
    ap.add_argument("--label-drafts", action="store_true", help="--label-hints 에서 초안(draft) 읽기 행도 사용")
    ap.add_argument("--plan-file", type=Path, help="계획을 만들지 않고 이 plan.tsv 를 씀 (article, law, group)")
    ap.add_argument("--dump-requests", type=Path,
                    help="첫 회차 요청을 이 JSONL 에 쓰고 끝냄. 네트워크·API 키 없음 (드라이런)")
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    if a.candidates:
        global assembly
        from lawlean.llmops import assembly      # needs kiwipiepy
    if a.only_failed:
        a.retry_failed = True
    od = a.run_dir or runlog.sym_run_dir(a.out, "latest" if a.resume else a.name, new=not a.resume)
    a.name = od.name
    print(f"출력 → {od}", file=sys.stderr, flush=True)
    od.mkdir(parents=True, exist_ok=True)
    from lawlean.llmops import labelhints
    label_hints = None
    if a.label_hints:
        try:
            label_hints = labelhints.Hints.load(a.label_hints, a.label_table, a.label_drafts)
        except (OSError, ValueError) as e:
            sys.exit(f"--label-hints: {e}")
    elif a.label_drafts or a.label_table:
        sys.exit("--label-drafts and --label-table are for --label-hints")
    if not a.plan_only:
        why = labelhints.check_resume(od, label_hints.info if label_hints else None)
        if why:
            sys.exit(why)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    if not a.plan_only:
        log.tee_to(od / f"run_{stamp}.log")
    need = [("laws.jsonl", "01_enumerate.py"), ("parsed", "01_enumerate.py"), ("edges.jsonl", "02_build_graph.py"),
            ("law_edges.csv", "02_build_graph.py"), ("law_nodes.csv", "02_build_graph.py")]
    miss = [(f, step) for f, step in need if not (a.out / f).exists()]
    if miss:
        sys.exit("입력 없음: " + ", ".join(f"{a.out / f} ← scripts/{step}" for f, step in miss)
                 + "\n먼저: python3 scripts/01_enumerate.py --repo data/legalize-kr --out OUT && "
                   "python3 scripts/02a_alias_table.py --out OUT && python3 scripts/02_build_graph.py --out OUT")
    store = Store(a.out)
    n_max = a.max_articles or (int(a.hours * 60 * a.rate) if a.hours else (10 ** 7 if a.scope == "all" else 20000))
    plan_p = od / "plan.tsv"
    plan = [tuple(ln.rstrip("\n").split("\t")) for ln in plan_p.open(encoding="utf-8")][1:] if plan_p.exists() else []
    plan = resolve_plan(a, ap, od, store, n_max, plan)
    store.filter = {law for _, law, _ in plan}
    grp = Counter(g for _, _, g in plan)
    msg = (f"계획 {len(plan)}조문 ({', '.join(f'{k} {v}' for k, v in grp.items())}), 법령 {len({l for _, l, _ in plan})}개; "
           f"{a.rate}조문/분이면 {len(plan) / a.rate / 60:.1f}시간 "
           + (f"(상한 {a.hours}시간에서 멈춤)" if a.hours else "(시간 제한 없음 — Ctrl-C 로 멈추면 진행 중 요청을 마치고 보고서를 씀)"))
    log.say(1, msg)
    if a.plan_only:
        print(msg)
        return

    # requests wait in the server queue when workers > the server's parallel slots; 600 s timed out (2026-12-10)
    os.environ.setdefault("LAWLEAN_TIMEOUT", "1800")
    from lawlean.llm.ollama import AnswerError, Ollama, OllamaError, ctx_bucket, est_tokens
    from lawlean.llm.pool import make_client
    if a.dump_requests:     # no client is constructed: no SDK, key or server needed
        be = (a.backend or os.environ.get("LAWLEAN_BACKEND") or "ollama").lower()
        model = a.model or os.environ.get("LAWLEAN_MODEL") or ("claude-haiku-5-5" if be == "anthropic" else "qwen4:latest")
        client = SimpleNamespace(backend=be, model=model, host="dry-run", workers=1)
    else:
        client = make_client(a.host, a.model, backend=a.backend, backends=a.backends)
    if a.recheck and not a.model and not os.environ.get("LAWLEAN_MODEL"):
        # --recheck asks no model: the default client's model (qwen4:latest) is not the one that answered.
        # Name the models recorded on the answers (batch response metadata), as report.json/runlog/history use client.model.
        from lawlean.llmops import recheck as recheck_models
        said = recheck_models.recorded_models(od / "answers.jsonl")
        if said:
            client.model = ", ".join(said)
    a.workers = a.workers or getattr(client, "workers", 0) or config.settings_workers() or 8
    try:
        if not a.recheck and not a.dump_requests:
            client.ping()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"연결 실패 {client.host}: {e!r}")
    rl = None if a.dump_requests else runlog.start(od / "runlog", "sym", client, a)   # usage: od/runlog/sym_<stamp>.json, sym_summary.{json,md}
    if rl is not None:                  # which prompt wording produced these answers (rerun manifests read it)
        rl.record_prompts([ROOT / "prompts" / n for n in ("system_base.md", "task_sym.md")]
                          + ([ROOT / "prompts" / "task_sym_candidates.md"] if a.candidates else [])
                          + ([ROOT / "prompts" / labelhints.FRAGMENT] if label_hints else []), ROOT)
    gold = {}
    gp = ROOT / "gold" / "ir.jsonl"
    if gp.exists():
        for ln in gp.open(encoding="utf-8"):
            r = json.loads(ln)
            gold[r["key"]] = r.get("gold") or {}

    # law → lexicon group (시행령 shares its parent law's lexicon)
    parent = {}
    with (a.out / "law_nodes.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            parent[r["id"]] = r.get("parent") or ""
    group_of = lambda law: parent.get(law) or law  # noqa: E731
    base_vocab = load_base_vocab()
    pipa = json.loads(PIPA_LEX.read_text(encoding="utf-8")) if PIPA_LEX.exists() else {"vocab": []}
    state: dict[str, dict] = defaultdict(lambda: {"vocab": [], "norms": [], "sanctions": [], "deemings": [], "laws": set()})
    state["L011357"]["vocab"] = list(pipa["vocab"])
    locks: dict[str, threading.Lock] = defaultdict(threading.Lock)
    done: set = set()
    rows_ok: list[dict] = []
    ans_p = od / "answers.jsonl"
    if ans_p.exists():                       # resume: replay accepted answers into the lexicon state
        for ln in ans_p.open(encoding="utf-8"):
            r = json.loads(ln)
            if r.get("final") and (r.get("ok") or not a.retry_failed):
                done.add(r["key"])
            if r.get("ok"):
                st = state[group_of(r["law"])]
                part = r["part"]
                st["vocab"] += part["vocab"]
                st["norms"] += part["norms"]
                st["sanctions"] += part["sanctions"]
                st["deemings"] += part["deemings"]
                st["laws"].add(r["law"])
                rows_ok.append(r)
        log.say(1, f"이어서: 끝난 조문 {len(done)}개 (수락 {len(rows_ok)})")
    hist0 = {"acc": {r["key"] for r in rows_ok}, "rows": sum(1 for _ in ans_p.open(encoding="utf-8")) if ans_p.exists() else 0,
             "written": False}
    for nm in [x.strip() for x in a.seed_from.split(",") if x.strip()]:
        # another run (e.g. the 법률 run): its finished articles are skipped here and its accepted vocabulary seeds
        # the law groups, so a 시행령 sees its parent law's predicates (its norms stay in that run's output)
        sp_ = a.out / "sym_run" / nm / "answers.jsonl"
        if not sp_.exists():
            sys.exit(f"--seed-from {nm}: {sp_} 없음")
        n_skip = n_voc = 0
        for ln in sp_.open(encoding="utf-8"):
            r = json.loads(ln)
            if r.get("final") and r["key"] not in done:
                done.add(r["key"])
                n_skip += 1
            if r.get("ok"):
                st = state[group_of(r["law"])]
                have = {v["name"] for v in st["vocab"]}
                new_v = [v for v in r["part"]["vocab"] if v["name"] not in have]
                st["vocab"] += new_v
                n_voc += len(new_v)
        log.say(1, f"--seed-from {nm}: 그 실행에서 끝난 조문 {n_skip:,}개 건너뜀, 어휘 {n_voc:,}개 가져옴")
    if a.recheck:     # no LLM: re-validate failed answers, then fall through to the report/Lean with no new work
        recheck_ctx = None
        if a.candidates:
            tc = assembly.Terms(store)

            def recheck_ctx(key, law, art):
                return assembly.Context(tc, law, parent.get(law, ""), key, art)
        recheck(a, od, store, state, group_of, base_vocab, ans_p, recheck_ctx)
    todo = [] if a.recheck else [(k, law, g) for k, law, g in plan if k not in done]
    if a.only_failed:
        started = {json.loads(ln)["key"] for ln in ans_p.open(encoding="utf-8")} if ans_p.exists() else set()
        todo = [t for t in todo if t[0] in started]
    system = (trial.batch.PROMPTS / "system_base.md").read_text(encoding="utf-8")
    tmpl = labelhints.build_template(trial.batch.PROMPTS, a.candidates, label_hints is not None)
    deadline = time.time() + a.hours * 3600 if a.hours else float("inf")
    stop = threading.Event()
    wlock = threading.Lock()
    fh = ans_p.open("a", encoding="utf-8")
    arts_cache: dict[str, dict] = {}
    t_start = time.time()
    counts = Counter()

    def arts_of(law):
        with wlock:
            if law not in arts_cache:
                arts_cache[law] = dict(store.articles(law))
            return arts_cache[law]

    def write(row):
        if _CAPTURE[0] is not None:      # forked validation worker: rows go back to the parent
            _CAPTURE[0].append(row)
            return
        with wlock:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()

    if getattr(client, "backend", "") == "anthropic":
        # cacheable prefix: the task instructions go into the system block (cache_control), the per-article
        # lexicon + packet stay in the user message
        cut = tmpl.index("### 어휘 목록")
        system, tmpl = system + "\n\n" + tmpl[:cut].rstrip() + "\n", tmpl[cut:]

    from lawlean.platform import watchdog
    phases = watchdog.Phases()

    contexts: dict = {}
    shown: dict = {}             # --label-hints: record ids shown per article (lineage of the answer row)
    terms_cache: list = []

    def context(key, law, art):
        """--candidates: the choices of one article (assembly.Context), else None."""
        if not a.candidates:
            return None
        if key not in contexts:
            with wlock:
                if not terms_cache:
                    terms_cache.append(assembly.Terms(store))
            contexts[key] = assembly.Context(terms_cache[0], law, parent.get(law, ""), key, art)
        return contexts[key]

    def prep(key, law):
        art = arts_of(law)[key]
        sl = slots_mod.article_slots(store.base(law), art, split=True)    # new requests: every predicate has a slot
        hint, _ = hints(art)
        packet = store.article_packet(law, key, art) + "\n" + slots_mod.render(sl) + \
            "\n[규칙 분해 힌트 — 술어마다 한 절. 규칙판정이 붙은 슬롯은 skip 으로]\n" + hint
        ctx_ = context(key, law, art)
        if ctx_:
            packet += "\n" + ctx_.block()
        if label_hints:
            block, shown[key] = label_hints.block(store.base(law), art, split=True)
            if block:
                packet += "\n" + block
        return art, sl, packet

    claude_cache = getattr(client, "backend", "") == "anthropic"

    def make_user(art, law, packet, note=""):
        """→ (user, lex). For the anthropic backend user is (prefix, rest): the prefix holds the law's whole
        lexicon (same bytes for every article of the law while its vocabulary does not change, e.g. within one
        batch round) and gets its own cache breakpoint; base terms found in this article, the packet and the
        retry note follow uncached."""
        st = state[group_of(law)]
        text = art.get("text", "") + json.dumps(art.get("children", []), ensure_ascii=False)
        with locks[group_of(law)]:
            if not claude_cache:
                lex = lexicon_for(st["vocab"], base_vocab, text)
                return tmpl.replace("{lexicon}", trial.lexicon_text(lex)).replace("{packet}", packet) + note, lex
            own = list(st["vocab"][-600:])
        t = re.sub(r"\s", "", text)
        names = {v["name"] for v in own}
        extra = [b for b in base_vocab if b["_surface"] in t and b["name"] not in names][:60]
        head, tail = tmpl.split("{lexicon}", 1)
        prefix = head + trial.lexicon_text(own) + "\n"
        base_lines = trial.lexicon_text(extra).split("\n")[len(trial.CORE_ROLES):] if extra else []
        rest = (("### 이 조문에 나오는 기본 어휘 (이미 선언됨)\n" + "\n".join(base_lines) + "\n") if base_lines else "") + \
            tail.replace("{packet}", packet) + note
        return (prefix, rest), own + extra

    glossaries: dict[str, str] = {}

    def glossary(law):
        if not a.per_law:
            return ""
        if law not in glossaries:
            glossaries[law] = perlaw.law_glossary(store, law, parent.get(law, ""))
        return glossaries[law]

    def judge(key, law, g, sl, lex, ans, meta, attempt, t0, last_try):
        """Validate one answer, merge it into the law's lexicon state if accepted, write the row.
        Returns (ok, retry note)."""
        gk = group_of(law)
        st = state[gk]
        with locks[gk]:
            known = {v["name"]: v["arity"] for v in st["vocab"]}
            for b in lex:
                known.setdefault(b["name"], b["arity"])
            # a name already in the lexicon (declared meanwhile, or a base term) → reuse it; a different arity
            # then shows up as an arity error in the formulas, which is the useful message
            ans["vocab"] = [v for v in ans.get("vocab") or [] if not (isinstance(v, dict) and v.get("name") in known)]
            used_base = [b for b in lex if b.get("_base") and b["name"] not in {v["name"] for v in st["vocab"]}]
            vocab_now = st["vocab"] + [{k: v for k, v in b.items() if not k.startswith("_")} for b in used_base]
            try:
                ctx_ = context(key, law, arts_of(law)[key]) if a.candidates else None
                errs = ctx_.resolve(ans) if ctx_ else []
                if errs:
                    doc = None
                else:
                    doc, errs = trial.check(ans, key, sl, vocab_now, law, {"norms": st["norms"],
                                            "sanctions": st["sanctions"], "deemings": st["deemings"]})
            except Exception as e:  # noqa: BLE001 — a malformed answer is a failed try, never a crash
                doc, errs = None, [f"답 형식 오류 ({type(e).__name__}: {str(e)[:120]}) — 스키마대로 전체를 다시 답할 것"]
            ok = not errs
            part = None
            if ok:
                ns, nd = len(st["sanctions"]), len(st["deemings"])
                part = {"vocab": [{k: v for k, v in b.items() if not k.startswith("_")} for b in used_base
                                  if b["name"] in json.dumps(ans, ensure_ascii=False)] + doc["_new_vocab"],
                        "norms": doc["_norms"], "sanctions": doc["sanctions"][ns:], "deemings": doc["deemings"][nd:]}
                st["vocab"] += part["vocab"]
                st["norms"] += part["norms"]
                st["sanctions"] += part["sanctions"]
                st["deemings"] += part["deemings"]
                st["laws"].add(law)
        row = {"key": key, "law": law, "group": g, "try": attempt + 1, "ok": ok, "errors": errs, "answer": ans,
               "part": part, "sec": round(time.time() - t0, 1), "out_tok": meta.get("output_tokens"),
               "endpoint": meta.get("endpoint"), "model": meta.get("model"), "final": ok or last_try}
        if label_hints:
            row["label_hints"] = {**label_hints.info, "records": shown.get(key, [])}
        write(row)
        if ok:
            with wlock:
                rows_ok.append(row)
            return True, ""
        return False, ("\n\n[이전 답의 오류 — 고쳐서 전체를 다시 답할 것]\n- " + "\n- ".join(errs[:12]) +
                       "\n[이전 답]\n" + json.dumps(ans, ensure_ascii=False)[:6000])

    def one(key, law, g):
        if time.time() > deadline or stop.is_set():
            return "late"
        phases.job(key)
        with phases.on("prep"):
            art, sl, packet = prep(key, law)
        if not sl:
            write({"key": key, "law": law, "final": True, "ok": False, "empty": True})
            return "empty"
        runlog.set_context(law=law, group=g, task="sym")
        note = ""
        attempt, net_fail = -1, 0
        while attempt < a.retries:
            attempt += 1
            phases.job(key, attempt)
            with phases.on("lex"):
                user, lex = make_user(art, law, packet, note)
            utext = user if isinstance(user, str) else "".join(user)
            ctx = a.num_ctx            # one value for the whole run: a num_ctx change makes Ollama reload the model
            if not claude_cache and est_tokens(system + glossary(law) + utext) + 4000 > ctx:
                write({"key": key, "law": law, "group": g, "try": attempt + 1, "ok": False, "final": True,
                       "errors": [f"too_long: 추정 {est_tokens(system + utext)} 토큰 + 출력 4000 > --num-ctx {ctx}"]})
                return "too_long"
            t0 = time.time()
            phases.job(key, attempt, f"~{est_tokens(system + utext):,} 토큰" + ("" if claude_cache else f", ctx {ctx}"))
            try:
                gl = glossary(law)
                with phases.on("req"):
                    sys_ = system if not gl else (system, gl) if claude_cache else system + "\n\n" + gl
                    ans, meta = client.chat_json(sys_, user, None, 0.0, 1, a.think == "on", ctx)
                job_progress.sample(key, utext, json.dumps(ans, ensure_ascii=False), threading.current_thread().name.replace(
                    "ThreadPoolExecutor-", "w"), f"try {attempt + 1}")          # the Live I/O tab (capped, secrets removed)
            except AnswerError as e:       # refusal, cut off, not JSON: paid for, so it counts as a try
                fin = attempt == a.retries or "refusal" in str(e)
                write({"key": key, "law": law, "group": g, "try": attempt + 1, "ok": False, "errors": [str(e)],
                       "final": fin, "model": client.model})
                if fin:
                    return "fail"
                note = f"\n\n[이전 답의 오류 — JSON 하나만, 끝까지 답할 것]\n- {str(e)[:300]}"
                continue
            except OllamaError as e:
                # timeouts / connection errors do not use up the parser-retry budget and never finalize the
                # article (a resumed run tries it again); give up on it for this run after 3
                net_fail += 1
                write({"key": key, "law": law, "try": attempt + 1, "errors": [f"요청 실패: {e}"], "final": False})
                if net_fail >= 3:
                    return "net_fail"
                attempt -= 1
                continue
            with phases.on("judge"):
                ok, note = judge(key, law, g, sl, lex, ans, meta, attempt, t0, attempt == a.retries)
            if ok:
                return "ok"
        return "fail"

    if not a.recheck:     # --recheck asks nothing, so it needs no graph (--candidates loads it itself)
        store._load_graph()   # noqa: SLF001 — load once before the threads (lazy load is not thread-safe)
    log.say(1, f"모델 {client.model}, 동시 {a.workers}, 남은 조문 {len(todo)}")
    if getattr(client, "capacity", 0) and client.capacity < a.workers:
        log.say(1, f"주의: 엔드포인트 max_concurrency 합 {client.capacity} < workers {a.workers} → 동시 요청은 {client.capacity}개까지만")
    if getattr(client, "capacity", 0) > a.workers:
        log.say(1, f"참고: 엔드포인트 동시 용량 합 {client.capacity} > --workers {a.workers}; 다 쓰려면 --workers {client.capacity}")
    if a.dump_requests:
        dump_requests(a, client, system, todo, prep, make_user, glossary)
        fh.close()
        return

    def write_report(lean: bool = True, quiet: bool = False):
        ld = od / "lean"
        ld.mkdir(exist_ok=True)
        lean_ok, lean_err, mods = 0, [], []
        fixes: Counter = Counter()
        for gk, st in (sorted(state.items()) if lean else []):
            if not st["norms"] and not st["sanctions"]:
                continue
            doc = {"law": gk, "name": f"sym run {a.name}", "vocab": st["vocab"], "norms": st["norms"],
                   "sanctions": st["sanctions"], "deemings": st["deemings"]}
            try:
                text, lst = to_lean(doc, allow_dangling=True, autofix=True)
                fixes.update(lst.get("autofix") or {})
                text = text.replace("namespace Lawlean.Sym.", "namespace Lawlean.SymRun.").replace("end Lawlean.Sym.", "end Lawlean.SymRun.")
                (ld / f"{gk}.lean").write_text(text, encoding="utf-8")
                (ld / f"{gk}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
                mods.append(gk)
                lean_ok += 1
            except (SymError, KeyError, TypeError, ValueError) as e:
                lean_err.append(f"{gk}: {e}")
        with wlock:
            fh.flush()
            allrows = [json.loads(ln) for ln in ans_p.open(encoding="utf-8")]
        last: dict[str, dict] = {}            # one final row per article (a retried article: the ok one, else the latest)
        for r in allrows:
            if r.get("final") and not r.get("empty") and (r.get("ok") or not last.get(r["key"], {}).get("ok")):
                last[r["key"]] = r
        finals = list(last.values())
        acc = [r for r in finals if r.get("ok")]
        tries = Counter(r["try"] for r in acc)
        if a.candidates and terms_cache:
            pool_rows = assembly.merge_pool(assembly.pool_entries(acc), terms_cache[0].definitions())
            (od / "newdefs.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in pool_rows),
                                              encoding="utf-8", newline="\n")
        axes = load_axes(od)
        gs = gold_scores(gold, acc, axes)
        nn = [with_axes(x, r["key"], axes) for r in acc for x in r["answer"].get("norms", []) if isinstance(x, dict) and not x.get("skip")]
        fill_t = sum(1 for x in nn if x.get("tgt")) / max(1, len(nn))
        fill_o = sum(1 for x in nn if x.get("obj")) / max(1, len(nn))
        by_g = defaultdict(lambda: [0, 0])
        for r in finals:
            by_g[r.get("group", "?")][0] += 1
            by_g[r.get("group", "?")][1] += int(bool(r.get("ok")))
        el = (time.time() - t_start) / 3600
        md = [f"# sym run {a.name} ({stamp})", "",
              f"- model `{client.model}`, think {a.think}, workers {a.workers}, 계획 {len(plan)}, 이번 실행 {sum(counts.values())} ({dict(counts)}), {el:.2f}시간",
              f"- 수락 **{len(acc)}/{len(finals)}** ({len(acc) / max(1, len(finals)):.1%}); 시도별 " + ", ".join(f"{k}회 {v}" for k, v in sorted(tries.items(), key=lambda kv: str(kv[0]))),
              "- 묶음별 수락: " + ", ".join(f"{g} {o}/{n}" for g, (n, o) in by_g.items()),
              f"- 정답지 비교 ({gs['articles']}조문): 슬롯 정렬 {gs['slots_aligned']:.2f}, 규범 kind {gs['norm_kind']:.2f} (n={gs['norms']}), "
              f"skip 종류 {gs['skip_kind']:.2f} (n={gs['skips']}), tgt_class {gs['tgt_class']:.2f} (n={gs['tgt_n']}), obj_class {gs['obj_class']:.2f} (n={gs['obj_n']})",
              f"- tgt·obj 채움 (규범 {len(nn)}개, 14_sym_axes 보충 포함): tgt {fill_t:.0%}, obj {fill_o:.0%}",
              f"- 평균 출력 토큰 {sum((r.get('out_tok') or 0) for r in allrows) / max(1, len(allrows)):.0f}, 평균 {sum((r.get('sec') or 0) for r in allrows) / max(1, len(allrows)):.0f}초/요청",
              "- 기계적 보정 (자동 선언 술어·상수 인자→∃·변수 가림): " + (", ".join(f"{k} {v}" for k, v in fixes.items()) or "없음"),
              f"- Lean: 법령 묶음 {lean_ok}개 → `{ld}` (`cd lean && lake env lean {ld.resolve()}/<법령>.lean`); 생성 실패 {len(lean_err)}",
              ""] + [f"  - {x}" for x in lean_err[:20]] + ["", "## 실패 조문의 마지막 오류 (상위 40)", ""]
        for r in [r for r in finals if not r.get("ok")][:40]:
            md.append(f"- {r['key']}: " + "; ".join(r.get("errors") or [])[:160])
        (od / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        (od / "report.json").write_text(json.dumps({          # for scripts/16_sym_compare.py
            "name": a.name, "model": client.model, "think": a.think, "plan": len(plan), "finals": len(finals),
            "accepted": len(acc), "tries": {str(k): v for k, v in tries.items()}, "gold": gs,
            "fill_tgt": fill_t, "fill_obj": fill_o, "requests": len(allrows),
            "avg_out_tok": sum((r.get("out_tok") or 0) for r in allrows) / max(1, len(allrows)),
            "avg_sec": sum((r.get("sec") or 0) for r in allrows) / max(1, len(allrows)), "autofix": dict(fixes)},
            ensure_ascii=False, indent=1), encoding="utf-8")
        # report.md/json are rebuilt from the whole answers.jsonl (every round, batch and resume), so they are
        # cumulative; each version is also kept under reports/ with its time
        if not quiet:
            hd = od / "reports"
            hd.mkdir(exist_ok=True)
            stamp_ = time.strftime("%Y%m%d_%H%M%S")
            for nm_ in ("report.md", "report.json"):
                (hd / nm_.replace("report", f"report_{stamp_}")).write_bytes((od / nm_).read_bytes())
            if not hist0["written"]:          # one history entry per invocation
                hist0["written"] = True
                new_rows = allrows[hist0["rows"]:]
                acc_keys = {r["key"] for r in acc}
                new_acc = acc_keys - hist0["acc"]
                by_rc = {r["key"] for r in new_rows if r.get("ok") and r.get("try") == "recheck"}
                st_ = rl.stats()
                write_history(od, {
                    "stamp": rl.stamp, "start": rl.info["start"], "end": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                    "commit": rl.info["git"].get("commit", "") + ("+" if rl.info["git"].get("dirty") else ""),
                    "model": client.model, "mode": ("recheck" if a.recheck else "batch" if is_batch else "sync"),
                    "flags": [f for f, on in (("resume", a.resume), ("retry-failed", a.retry_failed),
                                              ("only-failed", a.only_failed), (f"seed-from {a.seed_from}", a.seed_from),
                                              ("per-law", a.per_law), ("candidates", a.candidates)) if on],
                    "plan": len(plan), "rows_written": len(new_rows),
                    "tried": len({r["key"] for r in new_rows if isinstance(r.get("try"), int)}),
                    "new_accepted": len(new_acc), "new_by_recheck": len(new_acc & by_rc), "new_by_llm": len(new_acc - by_rc),
                    "accepted": len(acc), "finals": len(finals),
                    "requests": st_["requests"], "prompt_tokens": st_["prompt_tokens"],
                    "cached_tokens": st_["cached_prompt_tokens"], "output_tokens": st_["output_tokens"],
                    "cost_usd": st_["cost_usd"]})
            print("\n".join(md[:8]))
            print(f"report → {od / 'report.md'}", file=sys.stderr)

    intr = interrupt.install()
    is_batch = getattr(client, "backend", "") == "anthropic" and not a.sync
    log.say(1, f"모드: {'Message Batches (병렬로 만들어 준비되는 대로 나눠 업로드)' if is_batch else f'동기 요청, 동시 {a.workers}개'} · "
               f"클라이언트 {type(client).__name__} {getattr(client, 'backend', '')} {client.model}")
    if not is_batch and os.environ.get("LAWLEAN_BACKENDS") and not a.backends:
        log.say(1, "  참고: LAWLEAN_BACKENDS 환경변수의 풀로 돌고 있음. Haiku 배치는 --backend anthropic (또는 unset LAWLEAN_BACKENDS)")
    if is_batch:
        run_batch(a, od, client, system, todo, plan, prep, make_user, judge, write, intr, rl,
                  vctx={"state": state, "group_of": group_of, "rows_ok": rows_ok, "glossary": glossary,
                        "todo": [k for k, _, _ in todo],
                        "defs": perlaw.definition_articles(store, todo) if a.per_law else set(),
                        "finish": lambda: write_report(lean=True)})
        rl.finish()
        fh.close()
        return
    stop = intr.stop                       # one() checks it: no new articles after the 1st Ctrl-C
    from lawlean.platform import tui
    dash = tui.start("13 sym_run", len(todo), client, intr, sub=f"{od}  workers {a.workers}")
    dash.extra = lambda: "작업자: " + phases.text()
    dash.workers = phases.workers
    dash.out_dir = od

    def run_one(*t):
        r = one(*t)
        phases.done(f"{t[0]} {r}")           # the worker's last result, shown in the dashboard
        return r
    tr = watchdog.arm(od, 300)        # stacks → stall_traces.txt after 5 min without progress; kill -USR1 <pid> = now
    log.say(1, f"멈춤 진단: 5분간 진행이 없으면 스택을 {tr} 에 남김. 즉시: kill -USR1 {__import__('os').getpid()}")
    wd = None
    try:
        ex = ThreadPoolExecutor(a.workers)
        recent: deque = deque(maxlen=6)
        futs = {ex.submit(run_one, *t): t for t in todo}
        i = 0
        wd = watchdog.start(od, client, phases, pending=lambda: len(todo) - i)
        for f in interrupt.completed(futs, intr):
            i += 1
            try:
                r = f.result()
            except Exception as e:  # noqa: BLE001
                r = "error"
                log.say(1, f"  {futs[f][0]}: 예외 {e!r}")
            counts[r] += 1
            watchdog.kick()
            dash.update(i, ok=counts["ok"], fail=counts["fail"], note=f"{futs[f][0]} {r}")
            recent.append([futs[f][0], futs[f][1], r])
            job_progress.panel("sym-run", {f"{k}": v for k, v in counts.items() if v} | {"lexicon lock waiting": phases.snapshot().get("lex", 0)},
                               [f"now: {futs[f][0]}  last result: {r}"], ["article", "law", "result"], list(recent))   # the stage region
            if i % 20 == 0 or i == len(todo):
                el = (time.time() - t_start) / 60
                n = counts["ok"] + counts["fail"]
                rate = n / max(el, 1e-6)
                log.say(1, f"  [조문 {i}/{len(todo)} (남은 계획)] 수락 {counts['ok']} 실패 {counts['fail']} · "
                           f"{rate:.2f}조문/분 · {el:.0f}분 경과 · 남은 예상 {(len(todo) - i) / max(rate, 1e-6) / 60:.0f}시간")
            if i % 50 == 0 and not intr.stop.is_set():
                write_report(lean=(i % 200 == 0), quiet=True)   # keep report.md current while running
        interrupt.shutdown(ex, intr)
    finally:                                # also when the loop raised
        if wd is not None:
            wd.stop()
        watchdog.disarm()
    dash.stop()
    write_report(lean=True)
    rl.finish()
    fh.close()
    interrupt.exit_if_abandoned(intr)


if __name__ == "__main__":
    main()
