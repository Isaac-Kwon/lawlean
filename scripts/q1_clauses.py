#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Q1.2: clause split + particle role candidates.

  python scripts/q1_clauses.py --out <rule-run out dir> --law L011357 --law L000167
  python scripts/q1_clauses.py --out <rule-run out dir> --all [--jobs N] [--plain]

Writes out/runs/<id>-q1-clauses-*/: clauses.jsonl, manifest.json, and for chosen laws compare.md (the split compared
with lawlean/nlp/decompose.py). The input is units.jsonl of a stage-01 run (read-only). Rules on Kiwi morphemes, no
language model. --all splits every statute in N processes; on a terminal a progress screen is shown (q stops), with
--plain or without a terminal progress is printed as lines. The output order is that of units.jsonl either way.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import dashkit, log, progress as job_progress  # noqa: E402
from lawlean.nlp.actions import lemma  # noqa: E402
from lawlean.nlp.decompose import decompose  # noqa: E402
from lawlean.nlp.clauses import analyze  # noqa: E402
from lawlean.quality.runio import Run, workspace  # noqa: E402
from lawlean.quality.units import own_texts  # noqa: E402


def norm(s: str) -> str:
    return "".join(s.split())


def compare(rows: list[tuple[str, str, list[dict], list[dict]]]) -> tuple[Counter, dict]:
    """rows: (uid, sentence, kiwi clauses, decompose clauses). Both are rule outputs: agreement, not accuracy."""
    st: Counter = Counter()
    ex: dict[str, list[str]] = {"more_kiwi": [], "more_decompose": [], "pred": [], "actor": []}

    def note(k: str, s: str) -> None:
        if len(ex[k]) < 8:
            ex[k].append(s)

    for uid, sent, kc, dc in rows:
        st["sentences"] += 1
        st["kiwi_clauses"] += len(kc)
        st["decompose_clauses"] += len(dc)
        st["kiwi_condition_clauses"] += sum(c["kind"] == "condition" for c in kc)
        mine = [c for c in kc if c["kind"] != "condition"]
        nd = len({c["text"] for c in dc})
        if len(mine) == nd:
            st["same_clause_count"] += 1
        else:
            note("more_kiwi" if len(mine) > nd else "more_decompose",
                 f"{uid}: {sent[:110]}\n  - kiwi: {' / '.join(c['text'][:40] for c in mine)}\n"
                 f"  - decompose: {' / '.join(c['text'][:40] for c in dc)}")
        if not mine or not dc:
            continue
        a, b = mine[-1]["predicate"], lemma(dc[-1]["text"])
        if a and b:
            st["final_pred_compared"] += 1
            if norm(a["lemma"]) == norm(b[1]) or a["noun"] == b[0]:
                st["final_pred_agree"] += 1
            else:
                note("pred", f"{uid}: kiwi={a['lemma']} decompose={b[1]} | {sent[-80:]}")
        subj = [x["text"] for c in kc for x in c["candidates"] if x["role"] == "subject"]
        actor = dc[0]["frame"].get("actor")
        st["kiwi_has_subject"] += bool(subj)
        st["decompose_has_actor"] += bool(actor)
        if actor and subj:
            st["actor_compared"] += 1
            actors = actor if isinstance(actor, list) else [actor]
            if any(norm(x) in norm(y) or norm(y).rstrip("은는이가") in norm(x) for x in subj for y in actors):
                st["actor_agree"] += 1
            else:
                note("actor", f"{uid}: kiwi={subj} decompose={actor}")
        obj = any(x["role"] == "object" for c in kc for x in c["candidates"])
        st["kiwi_has_object"] += obj
        st["decompose_has_target"] += any(c["frame"].get("target") for c in dc)
        st["kiwi_has_target_cand"] += any(x["role"] == "target" for c in kc for x in c["candidates"])
    return st, ex


def _split(unit: tuple[str, str, str]) -> tuple[str, str, list[str], str]:
    """(uid, law, clause lines, error) of one unit, in a worker."""
    uid, law, text = unit
    try:
        return uid, law, [json.dumps({"uid": uid, "law": law, **c}, ensure_ascii=False) + "\n"
                          for c in analyze(text)], ""
    except Exception as e:  # noqa: BLE001 - one bad unit must not end a corpus run
        return uid, law, [], f"{type(e).__name__}: {e}"


def split_all(units: Path, jobs: int, plain: bool) -> None:
    todo = list(own_texts(units))
    total = len(todo)
    board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
    ticker = dashkit.Ticker(0.3 if board else 15.0)
    start = time.monotonic()
    params = {"all": True, "jobs": jobs, "out": str(units.parent)}
    with Run("q1-clauses", params=params, inputs=[units]) as run, multiprocessing.Pool(jobs) as pool, \
            (run.dir / "clauses.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        n, failed, law_count, last = 0, [], set(), ""
        if board:
            board.enter()
        try:
            for done, (uid, law, lines, error) in enumerate(pool.imap(_split, todo, chunksize=100), 1):
                fh.writelines(lines)
                n += len(lines)
                law_count.add(law)
                if error:
                    failed.append(f"{uid}: {error}")
                if done < total and not ticker.due():
                    continue
                job_progress.step("clauses", done, total, unit="unit", failed=len(failed))
                spent = time.monotonic() - start
                left = spent / done * (total - done)
                status = f"{done}/{total} units, {n} clauses, {len(failed)} failed, {jobs} workers"
                if not board:
                    print(f"{status}, {dashkit.dur(spent)} spent, {dashkit.dur(left)} left", file=sys.stderr,
                          flush=True)
                    continue
                if "q" in board.keys():
                    raise KeyboardInterrupt
                width = board.size()[0]
                cells = max(10, min(50, width - 30))
                filled = cells * done // max(1, total)
                board.draw([dashkit.cut(s, width) for s in (
                    "Splitting every statute into clauses (q stops)", "",
                    f"[{'#' * filled}{'.' * (cells - filled)}] {100 * done // max(1, total)}%", status,
                    f"{dashkit.dur(spent)} spent, {dashkit.dur(left)} left", uid,
                    failed[-1] if failed else "")])
        finally:
            if board:
                board.leave()
        run.stats = {"units": total, "laws": len(law_count), "units_clauses": n, "failed_units": len(failed),
                     "failures": failed[:50]}
    print(json.dumps({"run": str(run.dir), **run.stats}, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=workspace() / "lawlean" / "out")
    ap.add_argument("--law", action="append", default=[], help="L-ID (repeat)")
    ap.add_argument("--all", action="store_true", help="every statute (no comparison)")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--plain", action="store_true", help="status lines instead of the progress screen")
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    laws = a.law or ["L011357", "L000167"]
    units = a.out / "units.jsonl"
    if a.all:
        split_all(units, a.jobs, a.plain or a.no_tui)
        return
    with Run("q1-clauses", params={"laws": laws, "out": str(a.out)}, inputs=[units]) as run:
        rows = []
        n = 0
        with (run.dir / "clauses.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
            for uid, law, text in own_texts(units, set(laws)):
                clauses = analyze(text)
                for c in clauses:
                    fh.write(json.dumps({"uid": uid, "law": law, **c}, ensure_ascii=False) + "\n")
                    n += 1
                from lawlean.corpus.slots import sentences
                for i, sent in enumerate(sentences(text)):
                    rows.append((uid, sent, [c for c in clauses if c["s"] == i], decompose(sent)))
        st, ex = compare(rows)
        pct = lambda x, y: f"{x}/{y} ({x / max(1, y):.0%})"  # noqa: E731
        md = [f"# Clause split: Kiwi (lawlean/nlp) vs lawlean/nlp/decompose.py — {', '.join(laws)}", "",
              "Both are rule outputs without gold labels: the numbers are agreement, not accuracy. Differences are "
              "review candidates.", "",
              f"- sentences {st['sentences']}; clauses: kiwi {st['kiwi_clauses']} (of which condition clauses "
              f"{st['kiwi_condition_clauses']}), decompose {st['decompose_clauses']}",
              f"- same clause count (condition clauses not counted): {pct(st['same_clause_count'], st['sentences'])}",
              f"- final-clause predicate agrees: {pct(st['final_pred_agree'], st['final_pred_compared'])}",
              f"- subject candidate present: {pct(st['kiwi_has_subject'], st['sentences'])}; decompose actor: "
              f"{pct(st['decompose_has_actor'], st['sentences'])}; agree when both: "
              f"{pct(st['actor_agree'], st['actor_compared'])}",
              f"- object candidate present: {pct(st['kiwi_has_object'], st['sentences'])}; decompose target: "
              f"{pct(st['decompose_has_target'], st['sentences'])}",
              f"- sentences with a target (에게/에/으로) candidate: {pct(st['kiwi_has_target_cand'], st['sentences'])}",
              "", "Known differences by design: decompose does not split off condition clauses, repeats a clause per "
              "listed actor, and expands coordinated action nouns (수집 또는 이용); the Kiwi split does not."]
        for k, title in (("more_kiwi", "Kiwi splits more"), ("more_decompose", "decompose splits more"),
                         ("pred", "Final predicate differs"), ("actor", "Subject differs")):
            md += ["", f"## {title} (samples)", ""] + [f"- {x}" for x in ex[k]]
        (run.dir / "compare.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
        run.stats = {"units_clauses": n, **st}
    print(json.dumps({"run": str(run.dir), **run.stats}, ensure_ascii=False))


if __name__ == "__main__":
    main()
