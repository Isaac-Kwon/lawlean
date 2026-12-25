# SPDX-License-Identifier: Apache-2.0
"""The calculator benchmark: the fixture's queries against an annex_tables run (and an annex_rules run).

    python tests/annex/calc_bench.py <annex_tables.jsonl> [<annex_rules.jsonl> [<annex_ceilings.jsonl>]] [--no-ceiling]

Without rules the fixture's "compute" states the general rules by hand. With rules, the keys under "e2e" replace them
and the rules are read from the annex_rules records; --no-ceiling also drops the statute ceilings given as facts.

A conditional answer is read with the case's "decides": conditions the case text answers, each with its sentence. The
outcomes that agree with them are kept: one value equal to the expected one is "conditional_right", another single
value is "wrong", and several values are "undecided". "decides" is never given to the calculator."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.annex.calc import sq  # noqa: E402
from lawlean.annex.calc_run import ceiling_rows, records_of, safe_answer  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "calc_bench.jsonl"


def cases() -> list[dict]:
    return [json.loads(x) for x in FIXTURE.read_text(encoding="utf-8").splitlines() if x]


VERDICTS = ("right", "conditional_right", "undecided", "refused", "wrong")


def verdict_of(case: dict, a: dict) -> str:
    if a["status"] == "refused":
        return "refused"
    if a["status"] != "conditional":
        return "right" if sq(a["value"]) == sq(case["expect"]) else "wrong"
    said = {sq(d["condition"]): d["holds"] for d in case.get("decides", [])}
    values = {sq(o["value"]) for o in a["cases"]
              if all(said.get(sq(x["condition"]), x["holds"]) == x["holds"] for x in o["assume"])}
    if len(values) != 1:
        return "undecided"
    return "conditional_right" if values == {sq(case["expect"])} else "wrong"


def run(tables: Path, rules: Path | None = None, ceiling: bool = True,
        looked_up: Path | None = None) -> list[tuple]:
    """[(case, answer, one of VERDICTS)]"""
    got = cases()
    wanted = {c["annex"] for c in got}
    records = records_of(tables, wanted)
    rule_records = records_of(rules, wanted) if rules else {}
    maxima = ceiling_rows(looked_up, wanted) if looked_up else None
    out = []
    for c in got:
        q = {"id": c["id"], "annex": c["annex"], **c["query"], **(c.get("e2e", {}) if rules else {})}
        if not ceiling:
            q["facts"] = {k: v for k, v in q.get("facts", {}).items() if k != "ceiling"}
        a = safe_answer(q, records.get(c["annex"]), rule_records.get(c["annex"]), rules is not None,
                        None if maxima is None else maxima.get(c["annex"], {}))
        out.append((c, a, verdict_of(c, a)))
    return out


def table(results: list[tuple]) -> dict[str, Counter]:
    """{"bench": the 71 cases, "blind": the 14} -> verdict counts"""
    out: dict[str, Counter] = {"bench": Counter(), "blind": Counter()}
    for c, _, verdict in results:
        out["blind" if c["set"] == "blind" else "bench"][verdict] += 1
    return out


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    paths = [Path(x) for x in argv if not x.startswith("--")]
    results = run(paths[0], paths[1] if len(paths) > 1 else None, "--no-ceiling" not in argv,
                  paths[2] if len(paths) > 2 else None)
    for c, a, verdict in results:
        said = a["reason"] if verdict == "refused" else a["value"] if a["status"] != "conditional" else \
            [([(x["condition"][:40], x["holds"]) for x in o["assume"]], o["value"]) for o in a["cases"]]
        print(c["set"], c["id"], c["annex"], verdict, said, sep="\t")
    for name, n in table(results).items():
        print(name, *(f"{k}={n[k]}" for k in VERDICTS), sep="\t")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
