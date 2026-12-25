# SPDX-License-Identifier: Apache-2.0
"""Can a question written from an annex's source text be answered by exactly one typed cell?

    python tests/annex/lookup.py pick  ANNEXES_JSONL --seed N [--skip QUESTIONS_JSON]   source rows to ask about
    python tests/annex/lookup.py check ANNEX_TABLES_JSONL QUESTIONS_JSON               answered / none / many / wrong

`pick` reads `annex_text` output only, so a question is written before any typed output is seen: ten annexes each of
fines (과태료), surcharges (과징금), fees (수수료) and benefits (급여, 수당, 일수), one table row each. A question is
{"id", "row": [labels], "column": [labels], "section": text or null, "answer": cell text}. A label matches a key or
header that starts with it, blanks aside; "section" may be left out."""
import argparse
import collections
import json
import random
import re

GROUPS = ("과태료", "과징금", "수수료", "급여|수당|일수")


def squeeze(text):
    return "".join(text.split())


def records(path):
    with open(path, encoding="utf-8") as f:
        yield from map(json.loads, f)


def data_tables(record):
    return [b for b in record.get("blocks", []) if b["t"] == "tbl" and len(b["rows"]) >= 3 and len(b["rows"][0]) >= 2]


def pick(path, seed, skip):
    rng = random.Random(seed)
    pools = [[] for _ in GROUPS]
    for r in records(path):
        group = next((i for i, g in enumerate(GROUPS) if re.search(g, r.get("title", ""))), None)
        if group is not None and r["id"] not in skip and data_tables(r):
            pools[group].append(r)
    for pool in pools:
        for r in rng.sample(sorted(pool, key=lambda r: r["id"]), min(10, len(pool))):
            rows = max(data_tables(r), key=lambda b: len(b["rows"]))["rows"]
            at = rng.choice([i for i in range(1, len(rows)) if len(set(rows[i]) - {""}) >= 2] or [len(rows) - 1])
            print(f"## {r['id']} {r['title'][:50]}")
            for i in sorted({0, 1, 2, *range(max(0, at - 4), min(at + 4, len(rows)))}):
                cells = [f"c{j}={' '.join(c.split())[:50]}" for j, c in enumerate(rows[i]) if not j or rows[i][j - 1] != c]
                print(f"  {'>' if i == at else ' '} r{i}: " + " | ".join(cells))


def named(path, labels):
    """Each label is, or starts, one of the path's names; a bare number must be the whole name."""
    return all(any(squeeze(k) == squeeze(q) if q.isdigit() else squeeze(k).startswith(squeeze(q)) for k in path)
               for q in labels)


def answers(tables, question):
    hits = []
    for part in tables:
        if question.get("section") and squeeze(question["section"]) not in squeeze(part.get("section") or ""):
            continue
        for c in part["cells"]:
            if c["role"] != "value":
                continue
            if any(named(path, question["row"]) for path in c.get("row_keys_covered") or [c["row_key"]]) and \
                    any(named(path, question["column"]) for path in c.get("columns_covered") or [c["columns"]]):
                hits.append(c)
    return hits


def same(literal, answer):
    """The answer itself; an answer ending with "…" quotes the start of a long cell."""
    if answer.endswith("…"):
        return squeeze(literal).startswith(squeeze(answer[:-1]))
    return squeeze(literal) == squeeze(answer)


def check(tables_path, questions_path):
    with open(questions_path, encoding="utf-8") as f:
        questions = json.load(f)
    wanted = {q["id"] for q in questions}
    tables = {r["id"]: r["tables"] for r in records(tables_path) if r["id"] in wanted}
    count = collections.Counter()
    for q in questions:
        hits = answers(tables.get(q["id"], []), q)
        got = "none" if not hits else "many" if len(hits) > 1 else \
            "one" if same(hits[0]["literal"], q["answer"]) else "wrong"
        count[got] += 1
        if got != "one":
            print(got, q["id"], len(hits), [c["literal"][:30] for c in hits[:3]])
    typed = sum(1 for q in questions for h in [answers(tables.get(q["id"], []), q)]
                if len(h) == 1 and h[0]["value"] and same(h[0]["literal"], q["answer"]))
    print(f"questions {len(questions)}: one {count['one']} (typed {typed}), none {count['none']}, "
          f"many {count['many']}, wrong {count['wrong']}")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("pick")
    a.add_argument("annexes")
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--skip", help="questions file whose annexes are left out")
    b = sub.add_parser("check")
    b.add_argument("tables")
    b.add_argument("questions")
    args = p.parse_args()
    if args.command == "check":
        return check(args.tables, args.questions)
    skip = set()
    if args.skip:
        with open(args.skip, encoding="utf-8") as f:
            skip = {q["id"] for q in json.load(f)}
    pick(args.annexes, args.seed, skip)


if __name__ == "__main__":
    main()
