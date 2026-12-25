# SPDX-License-Identifier: Apache-2.0
"""Does the output of annex_rules still give the records the source text states?

    python tests/annex/rules_lookup.py pick  ANNEXES_JSONL --seed N [--count 10]     source text to write questions from
    python tests/annex/rules_lookup.py check ANNEX_RULES_JSONL QUESTIONS_JSON        found / absent

`pick` prints general rules of seeded annexes from `annex_text` output, without any parser output. A question is
{"id", "kind", "params": {...}}: the annex has a record of that kind with at least these parameters. The questions in
rules_questions.json were written from the source sentences while the parser was developed, so they guard against
regressions; they are not a blind test."""
import argparse
import json
import random
import re


def records(path):
    with open(path, encoding="utf-8") as f:
        yield from map(json.loads, f)


def pick(path, seed, count):
    pool = [r for r in records(path) if re.search("과태료|과징금|처분", r.get("title", ""))]
    for r in random.Random(seed).sample(sorted(pool, key=lambda r: r["id"]), min(count, len(pool))):
        cells = [line for b in r.get("blocks", []) for lines in (b.get("paras") or {}).values() for line in lines]
        print(f"## {r['id']} {r['title'][:60]}")
        print("\n".join(dict.fromkeys(cells or [b["text"] for b in r.get("blocks", []) if b["t"] == "p"])))


def check(rules_path, questions_path):
    with open(questions_path, encoding="utf-8") as f:
        questions = json.load(f)
    wanted = {q["id"] for q in questions}
    found = {r["id"]: r["rules"] for r in records(rules_path) if r["id"] in wanted}
    absent = [q for q in questions if not any(
        x["kind"] == q["kind"] and all(x["params"].get(k) == v for k, v in q["params"].items())
        for x in found.get(q["id"], []))]
    for q in absent:
        print("absent", q["id"], q["kind"], q["params"])
    print(f"questions {len(questions)}: found {len(questions) - len(absent)}, absent {len(absent)}")
    return 1 if absent else 0


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("pick")
    a.add_argument("annexes")
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--count", type=int, default=10)
    b = sub.add_parser("check")
    b.add_argument("rules")
    b.add_argument("questions")
    args = p.parse_args()
    if args.command == "check":
        return check(args.rules, args.questions)
    return pick(args.annexes, args.seed, args.count)


if __name__ == "__main__":
    raise SystemExit(main())
