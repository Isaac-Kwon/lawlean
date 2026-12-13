#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Split multi-predicate sentences into one clause per predicate and slot each clause (lawlean/nlp/decompose.py).

  python3 scripts/10_decompose.py --out out                       # all statutes
  python3 scripts/10_decompose.py --out out --law 개인정보 보호법
Writes out/decomp/:
  clauses.jsonl   one row per clause: unit, sentence no., clause no., text, pred, mod, conj, shared, frame, residual
  report.md       how many sentences were split, share still holding several predicates (residual), any_of actors
                  for review, slot fill rates, and samples of residual sentences to improve the rules
  residual.tsv    every clause still flagged as multi-predicate (to tune the split rules)
여러 술어가 있는 문장을 술어마다 절로 깨고(주체·목적어·조건·양태 공유), 절마다 규칙으로 슬롯을 채운다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import log  # noqa: E402
from lawlean.nlp.decompose import decompose  # noqa: E402
from lawlean.corpus.slots import sentences  # noqa: E402


def iter_texts(out: Path, want: set):
    """(unit uid, law uid, own text) for every unit, skipping text already contained in the parent."""
    added: dict[str, str] = {}
    for ln in log.lines(out / "units.jsonl", desc="units"):
        u = json.loads(ln)
        law = u.get("law_uid", "")
        if not law.startswith("L") or (want and law not in want) or u.get("deleted"):
            continue
        text = u.get("text") or ""
        par = added.get(u.get("parent") or "", "")
        added[u["uid"]] = par if text and text in par else text
        if text and text not in par:
            yield u["uid"], law, text


def want_laws(out: Path, names: list[str]) -> set:
    want = set()
    if names:
        norm = {re.sub(r"\s", "", x) for x in names}
        for ln in (out / "laws.jsonl").open(encoding="utf-8"):
            r = json.loads(ln)
            if r.get("uid") in names or r.get("title") in names or r.get("title_norm") in norm:
                want.add(r["uid"])
    return want


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--law", action="append", default=[], help="법령 이름 또는 L-ID (여러 번). 없으면 전부")
    ap.add_argument("--samples", type=int, default=40)
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    od = a.out / "decomp"
    od.mkdir(parents=True, exist_ok=True)
    want = want_laws(a.out, a.law)

    n_sent = n_split = n_cl = n_res_sent = n_res_cl = n_actor_fan = 0
    n_any = Counter()
    nclauses = Counter()
    fill = Counter()
    conj = Counter()
    res_samples, any_samples = [], []
    with (od / "clauses.jsonl").open("w", encoding="utf-8") as fo, (od / "residual.tsv").open("w", encoding="utf-8") as fr:
        fr.write("unit\tsentence\tclause\n")
        for uid, law, text in iter_texts(a.out, want):
            for si, s in enumerate(sentences(text)):
                cs = decompose(s)
                if not cs:
                    continue
                n_sent += 1
                distinct = len({c["text"] for c in cs})
                nclauses[min(distinct, 6)] += 1
                if distinct > 1:
                    n_split += 1
                if any("actor_list" in c["shared"] for c in cs):
                    n_actor_fan += 1
                res = False
                for ci, c in enumerate(cs):
                    n_cl += 1
                    conj[c["conj"]] += 1
                    for k in c["frame"]:
                        fill[k] += 1
                    if c["pred"]:
                        fill["pred"] += 1
                    if c.get("review"):
                        n_any[c["review"]] += 1
                        if len(any_samples) < a.samples // 2:
                            any_samples.append(f"{uid}: {s[:120]}")
                    if c["residual"]:
                        res = True
                        n_res_cl += 1
                        fr.write(f"{uid}\t{s}\t{c['text']}\n")
                    fo.write(json.dumps({"unit": uid, "law": law, "s": si, "c": ci, **c}, ensure_ascii=False) + "\n")
                if res:
                    n_res_sent += 1
                    if len(res_samples) < a.samples:
                        res_samples.append(f"{uid}: {s[:160]}")
    pct = lambda x, n: f"{x} ({x / max(1, n):.1%})"  # noqa: E731
    md = ["# 다술어 문장 분해 보고", "",
          f"- 문장 {n_sent}, 절 {n_cl}",
          f"- 둘 이상으로 깬 문장: {pct(n_split, n_sent)}",
          f"- 주어 나열로 펼친 문장 (A와 C는 …): {n_actor_fan}",
          f"- **아직 술어가 여럿 남은 문장 (못 깬 것): {pct(n_res_sent, n_sent)}**, 절 기준 {pct(n_res_cl, n_cl)}",
          "- 절 수 분포: " + ", ".join(f"{k}{'+' if k == 6 else ''}:{v}" for k, v in sorted(nclauses.items())),
          "- 연결: " + ", ".join(f"{k} {v}" for k, v in conj.most_common()),
          "- 선택 주어 any_of (검토 필요; 의무면 한 명 이행으로 모두 면하는지 불분명): "
          + (", ".join(f"{k} {v}" for k, v in n_any.most_common()) or "0"), "",
          "## 슬롯 채움 비율 (절 기준)", "", "| 슬롯 | 절 수 | 비율 |", "|---|---|---|"]
    for k, v in fill.most_common():
        md.append(f"| {k} | {v} | {v / max(1, n_cl):.1%} |")
    md += ["", "## 못 깬 문장 예 (규칙 보강용; 전체는 residual.tsv)", ""] + [f"- {x}" for x in res_samples]
    md += ["", "## 선택 주어 예 (A나 C가 …)", ""] + [f"- {x}" for x in any_samples]
    (od / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log.say(1, f"문장 {n_sent}, 분해 {n_split}, 미분해 {n_res_sent} ({n_res_sent / max(1, n_sent):.1%}) → {od}/report.md")


if __name__ == "__main__":
    main()
