# SPDX-License-Identifier: Apache-2.0
"""Q5 item 4: sentence patterns over every statute unit of a stage-01 run, and how much of it a small set of
templates covers.

  python scripts/q5_corpus.py --out <stage 01 output dir>

Writes stats.json, endings.tsv, tails.tsv, skeletons.tsv and samples.md (random template matches and random
unmatched sentences, for hand checking). No model calls.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from itertools import islice
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.corpus.slots import sentences                         # noqa: E402
from lawlean.quality import q5nlp, runio                           # noqa: E402
from lawlean.quality.units import own_texts                        # noqa: E402

SEED = 20261212
PROSE = ("fragment", "nominal")      # list items and the like: no predicate of their own


def do_batch(batch):
    out = []
    for uid, law, text in batch:
        for i, s in enumerate(sentences(text)):
            end = q5nlp.ending(s)
            words = q5nlp.strip_parens(s).rstrip(". ").split()
            out.append((uid, law, i, end, q5nlp.template(s), q5nlp.mask(s),
                        " ".join(words[-2:]) if end not in PROSE else "", tuple(sorted(q5nlp.signals(s))), len(s)))
    return out


def batches(it, n=2000):
    while b := list(islice(it, n)):
        yield b


def pct(a, b):
    return round(100 * a / b, 1) if b else 0.0


class Reservoir:
    def __init__(self, k: int, rng: random.Random):
        self.k, self.n, self.rng, self.items = k, 0, rng, []

    def add(self, x):
        self.n += 1
        if len(self.items) < self.k:
            self.items.append(x)
        else:
            j = self.rng.randrange(self.n)
            if j < self.k:
                self.items[j] = x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--sample", type=int, default=100)
    a = ap.parse_args()
    kinds = {}
    with (a.out / "laws.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            kinds[r["uid"]] = r["kind"]
    data = runio.workspace() / "data"
    with runio.Run("q5-corpus", params={"out": str(a.out), "seed": SEED, "sample": a.sample},
                   inputs=[a.out / "laws.jsonl", a.out / "units.jsonl"], corpora=runio.pins(data)) as run:
        rng = random.Random(SEED)
        endings, tmpl, skel, tails, sig = Counter(), Counter(), Counter(), Counter(), Counter()
        by_kind = defaultdict(Counter)
        matched, unmatched = Reservoir(a.sample, rng), Reservoir(a.sample, rng)
        per_template = defaultdict(lambda: Reservoir(5, rng))
        end_sample = Reservoir(a.sample, rng)
        chars = tchars = 0
        with Pool(a.workers) as pool:
            for res in pool.imap(do_batch, batches(own_texts(a.out / "units.jsonl")), chunksize=1):
                for uid, law, i, end, t, m, tail, signals, n in res:
                    kind = kinds.get(law, "?")
                    endings[end] += 1
                    by_kind[kind]["sentences"] += 1
                    by_kind[kind]["end:" + end] += 1
                    chars += n
                    if end in PROSE and not t:
                        continue
                    by_kind[kind]["predicate"] += 1
                    skel[m] += 1
                    tails[tail] += 1
                    sig.update(signals or ("plain",))
                    row = (uid, i, end, t, m)
                    end_sample.add(row)
                    if t:
                        tmpl[t] += 1
                        by_kind[kind]["template"] += 1
                        tchars += n
                        matched.add(row)
                        per_template[t].add(row)
                    else:
                        unmatched.add(row)
        total = sum(endings.values())
        pred = sum(skel.values())
        ranked = skel.most_common()

        def cover(k):
            return pct(sum(c for _, c in ranked[:k]), pred)

        stats = {
            "laws": len(kinds), "sentences": total, "predicate_sentences": pred,
            "fragments": total - pred,
            "template_sentences": sum(tmpl.values()), "template_pct": pct(sum(tmpl.values()), pred),
            "template_char_pct": pct(tchars, chars), "templates": dict(tmpl.most_common()),
            "endings": dict(endings.most_common()),
            "distinct_skeletons": len(skel),
            "skeleton_top": {str(k): cover(k) for k in (10, 100, 1000, 10000)},
            "skeleton_repeated_pct": {str(k): pct(sum(c for _, c in ranked if c >= k), pred) for k in (2, 5, 20)},
            "tail_top": {str(k): pct(sum(c for _, c in tails.most_common(k)), pred) for k in (10, 50, 200)},
            "signals": {k: pct(v, pred) for k, v in sig.most_common()},
            "by_law_kind": {k: {"sentences": c["sentences"], "predicate": c["predicate"],
                                "template_pct": pct(c["template"], c["predicate"]),
                                "top_endings": {e[4:]: v for e, v in c.most_common()
                                                if e.startswith("end:") and v * 20 >= c["sentences"]}}
                            for k, c in sorted(by_kind.items(), key=lambda x: -x[1]["sentences"])},
        }
        run.stats = {k: v for k, v in stats.items() if k not in ("by_law_kind",)}
        (run.dir / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
        for name, counter, n in (("endings", endings, None), ("tails", tails, 500), ("skeletons", skel, 2000)):
            (run.dir / f"{name}.tsv").write_text(
                "".join(f"{c}\t{k}\n" for k, c in counter.most_common(n)), encoding="utf-8")
        lines = []
        for title, rows in (("template matches", matched.items), ("unmatched", unmatched.items),
                            ("ending labels", end_sample.items),
                            ("per template", [r for t in sorted(per_template) for r in per_template[t].items])):
            lines.append(f"\n## {title} (seed {SEED})\n")
            lines += [f"{n}. {u}#{i} end={e} t={t}: {m}" for n, (u, i, e, t, m) in enumerate(rows, 1)]
        (run.dir / "samples.md").write_text("\n".join(lines), encoding="utf-8")
    print(run.dir)
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
