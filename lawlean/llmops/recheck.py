# SPDX-License-Identifier: Apache-2.0
"""13_sym_run --recheck: re-validate the last answer of every article that ended failed, in parallel by law group.

A law group's lexicon grows only within the group, so groups are independent: each one is validated in plan
order by one process, which gets only that group's state and reads its own answers from answers.jsonl by byte
offset. Works with spawn (Windows) as well as fork. The parent writes a group's accepted rows when it finishes.
법령 그룹 단위 병렬 재검사. 그룹 안의 순서는 순차 실행과 같다.
"""
from __future__ import annotations

import json
import os
import signal
import sys
import time
from pathlib import Path

from lawlean.corpus import slots as slots_mod
from lawlean.llm.store import Store
from lawlean.platform import log, progress

FIELDS = ("vocab", "norms", "sanctions", "deemings")
_W: dict = {}       # per worker process: the 13_sym_run module, the pipeline out dir, the base vocabulary


def recorded_models(ans_p: Path) -> list[str]:
    """Models the answers in answers.jsonl say they came from (the batch response's model, written by
    lawlean.llmops.recover and by 13_sym_run), sorted. A --recheck asks no model, so the report must name these
    and not the default client's model. Empty when the file has none."""
    found: set[str] = set()
    if ans_p.is_file():
        with ans_p.open("rb") as fh:
            for ln in fh:
                if b'"model"' in ln:
                    try:
                        m = json.loads(ln).get("model")
                    except ValueError:      # a truncated last line (crashed run) must not abort the recheck
                        continue
                    if isinstance(m, str) and m:
                        found.add(m)
    return sorted(found)


def candidates(ans_p: Path) -> list[tuple[str, str, int]]:
    """[(article, law, byte offset of its last answered row)] for articles with no accepted row, in the order
    of their first answer. Streams the file: answers are not kept in memory."""
    last: dict[str, tuple[str, int]] = {}
    okk: set[str] = set()
    pos = 0
    with ans_p.open("rb") as fh:
        for ln in fh:
            r = json.loads(ln)
            if r.get("answer") is not None:
                last[r["key"]] = (r["law"], pos)
            if r.get("ok"):
                okk.add(r["key"])
            pos += len(ln)
    return [(k, law, off) for k, (law, off) in last.items() if k not in okk]


def recheck_group(sym, store: Store, base_vocab: list, state: dict, items: list, ans_p: Path,
                  context=None, name: str = "main", group: str = "") -> list[str]:
    """Validate one group's candidates in order. state is not modified. → accepted rows as JSON lines.
    name/group: the progress worker entry, left idle on return (the caller then counts the group)."""
    trial = sym.trial
    st = {f: list(state[f]) for f in FIELDS}
    out: list[str] = []
    arts: dict = {}
    rejected: list[str] = []
    n_rejected = 0
    with ans_p.open("rb") as src:
        for i, (key, law, off) in enumerate(items):
            progress.worker(name, group, done=i, total=len(items), ok=len(out), failed=n_rejected, errors=rejected)
            rejected = []
            if law not in arts:
                arts[law] = dict(store.articles(law))
            art = arts[law].get(key)
            if not art:
                continue
            src.seek(off)
            r = json.loads(src.readline())
            ans = r["answer"]
            sl = slots_mod.article_slots(store.base(law), art, slots_mod.split_for(
                n.get("slot") for n in ans.get("norms") or [] if isinstance(n, dict)))
            known = {v["name"] for v in st["vocab"]}
            ans["vocab"] = [v for v in ans.get("vocab") or [] if isinstance(v, dict) and v.get("name") not in known]
            text = art.get("text", "") + json.dumps(art.get("children", []), ensure_ascii=False)
            used_base = [b for b in sym.lexicon_for(st["vocab"], base_vocab, text)
                         if b.get("_base") and b["name"] not in known]
            vocab_now = st["vocab"] + [{k: v for k, v in b.items() if not k.startswith("_")} for b in used_base]
            try:
                ctx_ = context(key, law, art) if context else None
                errs = ctx_.resolve(ans) if ctx_ else []
                if not errs:
                    doc, errs = trial.check(ans, key, sl, vocab_now, law, {"norms": st["norms"],
                                            "sanctions": st["sanctions"], "deemings": st["deemings"]},
                                            require_axes=False)
            except Exception as e:  # noqa: BLE001
                errs = [repr(e)]
            if errs:
                n_rejected += 1
                rejected = [f"{key}: {errs[0]}"]
                continue
            ns, nd = len(st["sanctions"]), len(st["deemings"])
            part = {"vocab": [{k: v for k, v in b.items() if not k.startswith("_")} for b in used_base
                              if b["name"] in json.dumps(ans, ensure_ascii=False)] + doc["_new_vocab"],
                    "norms": doc["_norms"], "sanctions": doc["sanctions"][ns:], "deemings": doc["deemings"][nd:]}
            for f in FIELDS:
                st[f] += part[f]
            out.append(json.dumps({"key": key, "law": law, "group": r.get("group"), "try": "recheck", "ok": True,
                                   "errors": [], "answer": ans, "part": part, "final": True}, ensure_ascii=False))
    progress.worker(name, errors=rejected, force=True)
    return out


def _init(out: str, base_vocab: list) -> None:
    """Worker start: no output (the parent reports progress) and no Ctrl-C (the parent terminates the pool)."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
    log.TUI = False
    from lawlean.llmops import recover
    _W.update(sym=recover.sym_run_module(), out=Path(out), base_vocab=base_vocab)


def _group_job(job):
    gk, state, items, docs, ans_p = job
    store = Store(_W["out"], docs=docs)
    return gk, len(items), recheck_group(_W["sym"], store, _W["base_vocab"], state, items, Path(ans_p),
                                         name=f"w{os.getpid()}", group=gk)


def run(sym, store: Store, state: dict, group_of, base_vocab: list, ans_p: Path, workers: int = 0,
        context=None, min_parallel: int = 200, say=print) -> tuple[int, int]:
    """Recheck every failed article; append accepted rows to ans_p group by group and add them to state.
    workers: processes (0 = CPU count). → (candidates, accepted). context (--candidates) needs the loaded
    graph, so it runs in this process."""
    t0 = time.time()
    cand = candidates(ans_p)
    groups: dict[str, list] = {}
    for key, law, off in cand:
        groups.setdefault(group_of(law), []).append((key, law, off))
    order = sorted(groups.items(), key=lambda kv: -len(kv[1]))          # biggest groups first
    procs = min(workers or os.cpu_count() or 1, len(groups) or 1, 61)     # 61: Windows wait-handle limit
    if context or len(cand) <= min_parallel:
        procs = 1
    say(f"재검사 시작: 실패 조문 {len(cand):,}개, 법령 그룹 {len(groups):,}개, 프로세스 {procs}개 "
        f"(가장 큰 그룹 {len(order[0][1]) if order else 0:,}개)")

    progress.phase("recheck", total=len(cand), unit="article")
    pool = it = None
    if procs > 1:
        import multiprocessing as mp

        def job(gk, items):
            docs = {law: store.laws[law] for _, law, _ in items if law in store.laws}
            return gk, {f: state[gk][f] for f in FIELDS}, items, docs, str(ans_p)

        pool = mp.get_context("spawn").Pool(procs, initializer=_init, initargs=(str(store.out), base_vocab))
        it = pool.imap_unordered(_group_job, (job(*g) for g in order))
    else:
        it = ((gk, len(items), recheck_group(sym, store, base_vocab, state[gk], items, ans_p, context, group=gk))
              for gk, items in order)

    n_ok = n_done = n_groups = 0
    recent: list = []
    shown = time.time()
    try:
        with ans_p.open("a", encoding="utf-8") as fh:
            while n_groups < len(order):
                if pool:
                    try:
                        gk, n, lines = it.next(timeout=1)      # a timeout keeps Ctrl-C responsive on Windows
                    except mp.TimeoutError:
                        continue
                else:
                    gk, n, lines = next(it)
                for line in lines:
                    fh.write(line + "\n")
                    part = json.loads(line)["part"]
                    for f in FIELDS:
                        state[gk][f] += part[f]
                fh.flush()
                n_ok += len(lines)
                n_done += n
                n_groups += 1
                progress.update(done=n_done, ok=n_ok, failed=n_done - n_ok, force=n_groups == len(order),
                                note=f"{n_groups:,}/{len(order):,} law groups, {procs} processes")
                recent = [*recent[-(progress.PEEK_ROWS - 1):], [gk, n, len(lines)]]
                if progress.peek_due():            # the progress state view: the law groups just rechecked
                    progress.peek(["law group", "articles", "passed"], list(recent),
                                  {"groups": n_groups, "of groups": len(order), "articles": n_done, "passed": n_ok},
                                  title="recheck")
                if time.time() - shown >= 5 or n_groups == len(order):
                    shown = time.time()
                    say(f"  재검사 그룹 {n_groups:,}/{len(order):,}, 조문 {n_done:,}/{len(cand):,}, "
                        f"통과 {n_ok:,}, {shown - t0:.0f}초")
    finally:
        if pool:
            pool.terminate()
            pool.join()
    return len(cand), n_ok
