#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""T0 prefilter (PLAN_ML M5.0): rule routes over the pinned corpora, with counts and a seeded hand-check sample.

  python scripts/t0_prefilter.py [--corpus legalize-kr ...] [--workers N] [--sample 100] [--seed 20261212]

Writes routes.jsonl (rule-routed units only; every other unit goes to the model), counts.json and sample.md
into a new run directory under <workspace>/out/runs/. No model calls.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.platform import log                                   # noqa: E402
from lawlean.quality import runio, stagerun                        # noqa: E402
from lawlean.route import corpus as rc, rules                      # noqa: E402

DATA: Path


def init(data: str) -> None:
    global DATA
    DATA = Path(data)


def work(item: tuple[str, str]):
    """(corpus, relative path) -> (corpus, path, document id, [(uid, section, route, detail, text)], error)."""
    name, rel = item
    try:
        did, units = rc.units(name, rc.read(DATA / name / rel))
    except Exception as e:  # noqa: BLE001  (broken front matter is reported, as in stage 01b)
        return name, rel, "", [], f"{type(e).__name__}: {e}"[:300]
    rows = []
    for u in units:
        hit = rules.route(u["article"], u["section"], u["heading_rest"])
        text = ""
        if hit:
            a = u["article"]
            head = a.get("label", "") + (f"({a['title']})" if a.get("title") else "") + u["heading_rest"]
            text = "\n".join([head, *rules.node_texts(a)]).strip()
        rows.append((u["uid"], u["section"], *(hit or ("model", "")), text))
    return name, rel, did, rows, None


def sample_rows(pool: dict[tuple, list], n: int, rng: random.Random) -> list:
    """n rows, shared evenly over the routes (then drawn uniformly within a route)."""
    by_route: dict[str, list] = defaultdict(list)
    for (route, *_), rows in sorted(pool.items()):
        by_route[route] += rows
    out, left = [], n
    for k, (route, rows) in enumerate(sorted(by_route.items(), key=lambda x: (len(x[1]), x[0]))):
        take = min(len(rows), left // (len(by_route) - k))
        out += rng.sample(rows, take)
        left -= take
    return sorted(out, key=lambda r: (r["route"], r["uid"]))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", action="append", choices=sorted(rc.CORPORA), help="default: all three")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--sample", type=int, default=100)
    ap.add_argument("--seed", type=int, default=20261212)
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    names = tuple(a.corpus or rc.CORPORA)
    ws = runio.workspace()
    data = ws / "data"
    params = {"corpora": list(names), "sample": a.sample, "seed": a.seed}
    with stagerun.stage_run(ws, "t0_prefilter", params, [], runio.pins(data, names)) as sr:
        items = [(c, f.relative_to(data / c).as_posix()) for c, f in rc.iter_files(data, names)]
        counts: dict[str, Counter] = defaultdict(Counter)     # "corpus/section" -> route[:detail] -> n
        pool: dict[tuple, list] = defaultdict(list)
        seen: Counter = Counter()
        docs: Counter = Counter()
        errors = []
        with Pool(a.workers, initializer=init, initargs=(str(data),)) as mp, \
                sr.output("routes.jsonl", "t0_routes").open("w", encoding="utf-8", newline="\n") as out:
            results = mp.imap(work, items, chunksize=50)
            for name, rel, did, rows, err in log.track(results, total=len(items), desc="t0", unit="files"):
                if err:
                    errors.append({"corpus": name, "file": rel, "error": err})
                    continue
                docs[name] += 1
                seen[did] += 1
                dup = f"_{seen[did]}" if seen[did] > 1 else ""      # duplicate source IDs, as in stage 01b
                uids: Counter = Counter()
                for uid, section, route, detail, text in rows:
                    uid = did + dup + uid[len(did):]
                    uids[uid] += 1
                    if uids[uid] > 1:                                # repeated article numbers in one file
                        uid += f"~{uids[uid]}"
                    c = counts[f"{name}/{section}"]
                    c["units"] += 1
                    c[route] += 1
                    if route == "model":
                        continue
                    c[f"{route}:{detail}"] += 1
                    row = {"uid": uid, "corpus": name, "section": section, "route": route, "detail": detail,
                           "file": rel}
                    out.write(json.dumps(row, ensure_ascii=False) + "\n")
                    pool[(route, name, section)].append({**row, "text": text})
        total: Counter = Counter()
        for c in counts.values():
            total.update(c)
        report = {"documents": dict(docs), "total": dict(sorted(total.items())),
                  "by_corpus_section": {k: dict(sorted(v.items())) for k, v in sorted(counts.items())},
                  "errors": len(errors), "error_examples": errors[:50]}
        sr.output("counts.json", "t0_counts").write_text(
            json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        lines = [f"# T0 hand-check sample (seed {a.seed})", ""]
        for i, r in enumerate(sample_rows(pool, a.sample, random.Random(a.seed)), 1):
            lines += [f"## {i}. {r['route']}:{r['detail']} {r['corpus']}/{r['section']} {r['uid']}", "",
                      r["file"], "", "```", r["text"][:3000], "```", ""]
        stagerun.write_text(sr.output("sample.md", "t0_sample"), lines)
        sr.counts = {"unit": "article", "total": total["units"], "ok": total["units"] - total["model"],
                     "skipped": total["model"]}
    print(sr.dir)
    print(json.dumps({k: v for k, v in report.items() if k != "error_examples"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
