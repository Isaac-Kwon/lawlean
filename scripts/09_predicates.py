#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Frequent clause-final predicates → action keys, modality, and action families (shared Lean action symbols).

Each sentence is split into one clause per predicate (lawlean/nlp/decompose.py), the clause-final predicate is lemmatized and its
modality ending removed (lawlean/nlp/actions.py): "신고하여야 한다" → action 신고, obligation; "승인을 받아야 한다"
→ 승인받다; "처리하여서는 아니 된다" → 처리, prohibition. Actions are grouped by the editable seed families in
lawlean/nlp/actions.py (신고/보고/제출 → report …); unassigned frequent actions are listed for review, with the
family their objects most resemble as a suggestion.

  python3 scripts/09_predicates.py --out out                     # all statutes
  python3 scripts/09_predicates.py --out out --law 개인정보 보호법
Writes out/predicates/: predicates.tsv, families.md, actions_lexicon.json (family → Lean symbol, members, counts).
자주 나오는 서술어를 기본형·양태로 나누고 행위 묶음(family)을 만든다. 묶음은 lawlean/nlp/actions.py 에서 고친다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import log  # noqa: E402
from lawlean.nlp.actions import FAMILIES, JOSA_TAIL, family_of, lemma  # noqa: E402
from lawlean.nlp.decompose import decompose  # noqa: E402
from lawlean.corpus.slots import sentences  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--law", action="append", default=[], help="법령 이름 또는 L-ID (여러 번). 없으면 전부")
    ap.add_argument("--min-freq", type=int, default=3)
    ap.add_argument("--examples", type=int, default=3)
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    od = a.out / "predicates"
    od.mkdir(parents=True, exist_ok=True)
    want = set()
    if a.law:
        norm = {re.sub(r"\s", "", x) for x in a.law}
        for ln in (a.out / "laws.jsonl").open(encoding="utf-8"):
            r = json.loads(ln)
            if r.get("uid") in a.law or r.get("title") in a.law or r.get("title_norm") in norm:
                want.add(r["uid"])

    cnt: Counter = Counter()
    mods: dict[str, Counter] = defaultdict(Counter)
    lemmas: dict[str, Counter] = defaultdict(Counter)
    objs: dict[str, Counter] = defaultdict(Counter)      # word before the predicate (object / complement)
    laws: dict[str, set] = defaultdict(set)
    ex: dict[str, list] = defaultdict(list)
    added: dict[str, str] = {}
    n_cl = n_ok = 0
    for ln in log.lines(a.out / "units.jsonl", desc="units"):
        u = json.loads(ln)
        law = u.get("law_uid", "")
        if not law.startswith("L") or (want and law not in want) or u.get("deleted"):
            continue
        text = u.get("text") or ""
        par = added.get(u.get("parent") or "", "")
        added[u["uid"]] = par if text and text in par else text
        if not text or text in par:
            continue
        for s in sentences(text):
            for d in decompose(s):     # one clause per predicate (lawlean/nlp/decompose.py), modality shared
                n_cl += 1
                if not d["pred"]:
                    continue
                n_ok += 1
                key, lem, mod, c = d["pred"], d["lemma"], d["mod"], d["text"]
                cnt[key] += 1
                mods[key][mod] += 1
                lemmas[key][lem] += 1
                laws[key].add(law)
                ws = c.rstrip(" .,").split()
                if len(ws) >= 2:
                    o = JOSA_TAIL.sub("", ws[-2])
                    if len(o) >= 2:
                        objs[key][o] += 1
                if len(ex[key]) < a.examples:
                    ex[key].append(f"{u['uid']}: …{c[-50:]}")
    log.say(1, f"절 {n_cl}개 중 서술어 인식 {n_ok}개, 서로 다른 행위 {len(cnt)}개")

    keys = [k for k, c in cnt.most_common() if c >= a.min_freq]
    # suggestion for unassigned actions: the family whose members share the most objects
    fam_objs: dict[str, Counter] = defaultdict(Counter)
    for k in keys:
        f = family_of(k)
        if f:
            fam_objs[f].update(objs[k])

    def suggest(k: str) -> str:
        best, score = "", 0
        for f, oc in fam_objs.items():
            s = sum(min(oc[o], c) for o, c in objs[k].items())
            if s > score:
                best, score = f, s
        return f"{best}?" if score >= 3 else ""

    with (od / "predicates.tsv").open("w", encoding="utf-8") as fh:
        fh.write("action\tcount\tn_laws\tfamily\tsuggested\tlemmas\tmodality\ttop_objects\texample\n")
        for k in keys:
            fh.write("\t".join([k, str(cnt[k]), str(len(laws[k])), family_of(k), "" if family_of(k) else suggest(k),
                                ",".join(f"{l}:{c}" for l, c in lemmas[k].most_common(3)),
                                ",".join(f"{m}:{c}" for m, c in mods[k].most_common()),
                                ",".join(o for o, _ in objs[k].most_common(5)), ex[k][0] if ex[k] else ""]) + "\n")
    lex = {}
    for f, mem in FAMILIES.items():
        present = [m for m in mem if cnt[m]]
        lex[f] = {"lean": f"act_{f}", "members": {m: cnt[m] for m in present},
                  "total": sum(cnt[m] for m in present),
                  "modality": dict(sum((mods[m] for m in present), Counter()))}
    (od / "actions_lexicon.json").write_text(json.dumps(lex, ensure_ascii=False, indent=1), encoding="utf-8")

    covered = sum(cnt[k] for k in keys if family_of(k))
    total = sum(cnt[k] for k in keys)
    md = [f"# 서술어·행위 묶음 (절 {n_cl}, 인식 {n_ok}, 행위 {len(keys)}개 ≥ {a.min_freq}회)", "",
          f"- 묶음에 들어간 비율 (빈도 기준): {covered}/{total} = {covered / max(1, total):.1%}", "",
          "## 행위 묶음 (Lean 공용 행위 기호 후보)", "", "| family | Lean | 합계 | 구성 (빈도) | 양태 |", "|---|---|---|---|---|"]
    for f, d in sorted(lex.items(), key=lambda kv: -kv[1]["total"]):
        if not d["total"]:
            continue
        md.append(f"| {f} | `{d['lean']}` | {d['total']} | " + ", ".join(f"{m} ({c})" for m, c in
                  sorted(d["members"].items(), key=lambda kv: -kv[1])) + " | "
                  + ", ".join(f"{m} {c}" for m, c in sorted(d["modality"].items(), key=lambda kv: -kv[1])[:4]) + " |")
    md += ["", "## 아직 묶이지 않은 자주 나온 행위 (lawlean/nlp/actions.py FAMILIES 에 추가)", "",
           "| 행위 | 빈도 | 법령 수 | 제안 | 기본형 | 양태 | 자주 쓰인 목적어 | 예 |", "|---|---|---|---|---|---|---|---|"]
    for k in [k for k in keys if not family_of(k)][:150]:
        md.append(f"| {k} | {cnt[k]} | {len(laws[k])} | {suggest(k)} | {lemmas[k].most_common(1)[0][0]} | "
                  + ", ".join(f"{m} {c}" for m, c in mods[k].most_common(3)) + " | "
                  + ", ".join(o for o, _ in objs[k].most_common(4)) + f" | {ex[k][0][:70] if ex[k] else ''} |")
    (od / "families.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log.say(1, f"→ {od}/families.md, predicates.tsv, actions_lexicon.json")


if __name__ == "__main__":
    main()
