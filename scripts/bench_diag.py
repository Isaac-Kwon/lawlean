#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Why do per-slot axis scores look low? Compare one bench raw file with the gold, slot by slot.

  python3 scripts/bench_diag.py out/bench/raw_<stamp>/w8_thinkoff.jsonl            # summary + 15 examples
  python3 scripts/bench_diag.py out/bench/raw_<stamp>/w8_thinkoff.jsonl --examples 40 --axis addressee_class

Prints, for each axis: accuracy, the most common (gold → model) confusions, how often the model left the field
empty, and side-by-side examples (subject / addressee / target names and classes). Paste the output back.
슬롯별로 정답과 모델 답을 나란히 보여준다 (축 점수가 낮은 이유 확인용).
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path

AXES = ("role", "addressee_class", "object_class", "target_class", "kind")
NAMES = ("addressee", "object", "target")


def as_list(x):
    if x is None or x == "":
        return []
    return x if isinstance(x, list) else [x]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("raw", type=Path)
    ap.add_argument("--gold", type=Path, default=Path(__file__).resolve().parents[1] / "gold" / "ir.jsonl")
    ap.add_argument("--examples", type=int, default=15)
    ap.add_argument("--axis", default="", help="examples only where this axis is wrong")
    a = ap.parse_args()
    gold = {}
    for ln in a.gold.open(encoding="utf-8"):
        r = json.loads(ln)
        if r.get("labeled"):
            gold[r["key"]] = {n["slot"]: n for n in r["gold"]["ir"]["norms"]}
    stats = {ax: [0, 0, Counter(), 0] for ax in AXES}     # ok, n, confusions, empty
    name_hit = Counter(); name_n = Counter(); name_empty = Counter()
    missing_slot = 0; rows = []
    for ln in a.raw.open(encoding="utf-8"):
        r = json.loads(ln)
        g = gold.get(r["key"])
        res = r.get("result")
        if not g or not isinstance(res, dict):
            continue
        got = {n.get("slot"): n for n in res.get("norms") or [] if isinstance(n, dict)}
        for slot, gn in g.items():
            mn = got.get(slot)
            if mn is None:
                missing_slot += 1
                continue
            wrong = []
            for ax in AXES:
                if not gn.get(ax):
                    continue
                st = stats[ax]
                st[1] += 1
                mv = mn.get(ax)
                if not mv:
                    st[3] += 1
                if mv == gn[ax]:
                    st[0] += 1
                else:
                    st[2][(gn[ax], mv)] += 1
                    wrong.append(ax)
            for nm in NAMES:
                gl = {"".join(str(x).split()) for x in as_list(gn.get(nm))}
                ml = {"".join(str(x).split()) for x in as_list(mn.get(nm))}
                if gl:
                    name_n[nm] += 1
                    name_hit[nm] += bool(gl & ml)
                    name_empty[nm] += not ml
            rows.append((r["key"], slot, gn, mn, wrong))
    print(f"file {a.raw}  slots compared {sum(1 for _ in rows)}  gold slots missing in answer {missing_slot}\n")
    for ax, (ok, n, conf, empty) in stats.items():
        if not n:
            continue
        top = ", ".join(f"{g}→{m or '∅'} {c}" for (g, m), c in conf.most_common(6))
        print(f"{ax:16} acc {ok / n:.3f}  empty {empty / n:.3f}  top confusions: {top}")
    print()
    for nm in NAMES:
        if name_n[nm]:
            print(f"{nm:10} name overlaps gold {name_hit[nm] / name_n[nm]:.3f}  empty {name_empty[nm] / name_n[nm]:.3f}")
    print("\n## examples (gold | model)")
    shown = 0
    for key, slot, gn, mn, wrong in rows:
        if a.axis and a.axis not in wrong:
            continue
        if not a.axis and not wrong:
            continue
        def f(n):
            return (f"subj={(n.get('subject') or {}).get('text', '')!s:.20} to={as_list(n.get('addressee'))} "
                    f"[{n.get('addressee_class')}] tgt={n.get('target')!s:.24} [{n.get('target_class')}] "
                    f"obj={n.get('object')!s:.20} [{n.get('object_class')}] role={n.get('role')} kind={n.get('kind')}")
        act = (mn.get("action") or {}).get("text", "")
        print(f"- {key} {slot} wrong={','.join(wrong)}\n    gold : {f(gn)}\n    model: {f(mn)}\n    model act: {act[:80]}")
        shown += 1
        if shown >= a.examples:
            break


if __name__ == "__main__":
    sys.exit(main())
