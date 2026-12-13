#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Q1.3: legal verb lexicon candidates → vocab/legal_verbs.tsv (top 200 clause-final predicates).

  python scripts/q1_verbs.py --out <rule-run out dir> [--top 200] [--workers N]

Counts the predicates the way stage 09 does (lawlean/nlp/decompose.py over every statute unit), but keeps up to 3
example units from different laws per verb. Frequencies and the run manifest go to out/runs/<id>-q1-verbs-*/.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import log  # noqa: E402
from lawlean.nlp.decompose import decompose  # noqa: E402
from lawlean.quality import verbs  # noqa: E402
from lawlean.quality.runio import Run, workspace  # noqa: E402
from lawlean.quality.units import own_texts  # noqa: E402
from lawlean.corpus.slots import sentences  # noqa: E402

RE_LEMMA = re.compile(r"^[가-힣ㆍ· ]+다$")


def work(chunk: list[tuple[str, str, str]]) -> list[tuple[str, str, str]]:
    out = []
    for uid, law, text in chunk:
        for s in sentences(text):
            for d in decompose(s):
                lem = verbs.clean(d["lemma"]) if d["pred"] else None
                if lem and RE_LEMMA.match(lem):
                    out.append((lem, uid, law))
    return out


def chunks(it, n):
    it = iter(it)
    while chunk := list(islice(it, n)):
        yield chunk


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=workspace() / "lawlean" / "out")
    ap.add_argument("--top", type=int, default=200)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--tsv", type=Path, default=ROOT / "vocab" / "legal_verbs.tsv")
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    units = a.out / "units.jsonl"
    with Run("q1-verbs", params={"out": str(a.out), "top": a.top}, inputs=[units]) as run:
        freq: Counter = Counter()
        laws: dict[str, set] = {}
        examples: dict[str, dict[str, str]] = {}      # lemma → {law: uid}, first 3 laws
        with ProcessPoolExecutor(a.workers) as ex:
            for res in ex.map(work, chunks(own_texts(units), 4000)):
                for lem, uid, law in res:
                    freq[lem] += 1
                    laws.setdefault(lem, set()).add(law)
                    e = examples.setdefault(lem, {})
                    if len(e) < 3:
                        e.setdefault(law, uid)
        ranked = sorted(freq, key=lambda k: (-freq[k], k))
        chosen = ranked[:a.top]
        for f in verbs.FORCED:
            if f in freq and f not in chosen:
                chosen.append(f)
        lines = ["rank\tlemma\tfreq\tn_laws\texamples\tnear_synonyms\tneeds_distinction\tnotes"]
        for k in chosen:
            near, flag, note = verbs.relatives(k, set(freq))
            lines.append("\t".join([str(ranked.index(k) + 1), k, str(freq[k]), str(len(laws[k])),
                                    ",".join(examples[k].values()), ",".join(f"{n}({freq[n]})" for n in near),
                                    "yes" if flag else "no", note]))
        a.tsv.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        (run.dir / "verb_freq.jsonl").write_text("".join(
            json.dumps({"lemma": k, "freq": freq[k], "n_laws": len(laws[k]), "examples": list(examples[k].values())},
                       ensure_ascii=False) + "\n" for k in ranked), encoding="utf-8", newline="\n")
        run.stats = {"clause_predicates": sum(freq.values()), "distinct": len(freq), "rows": len(chosen),
                     "갈음하다": freq.get("갈음하다", 0)}
    print(json.dumps({"run": str(run.dir), **run.stats}, ensure_ascii=False))


if __name__ == "__main__":
    main()
