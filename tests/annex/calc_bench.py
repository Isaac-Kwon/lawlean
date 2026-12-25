# SPDX-License-Identifier: Apache-2.0
"""The calculator benchmark: the fixture's queries against an annex_tables run (and an annex_rules run).

    python tests/annex/calc_bench.py <annex_tables.jsonl> [<annex_rules.jsonl>] [--no-ceiling]

Without rules the fixture's "compute" states the general rules by hand. With rules, the keys under "e2e" replace them
and the rules are read from the annex_rules records; --no-ceiling also drops the statute ceilings given as facts."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.annex.calc import sq  # noqa: E402
from lawlean.annex.calc_run import records_of, safe_answer  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "calc_bench.jsonl"


def cases() -> list[dict]:
    return [json.loads(x) for x in FIXTURE.read_text(encoding="utf-8").splitlines() if x]


def run(tables: Path, rules: Path | None = None, ceiling: bool = True) -> list[tuple]:
    """[(case, answer, "right" | "refused" | "wrong")]"""
    got = cases()
    wanted = {c["annex"] for c in got}
    records = records_of(tables, wanted)
    rule_records = records_of(rules, wanted) if rules else {}
    out = []
    for c in got:
        q = {"id": c["id"], "annex": c["annex"], **c["query"], **(c.get("e2e", {}) if rules else {})}
        if not ceiling:
            q["facts"] = {k: v for k, v in q.get("facts", {}).items() if k != "ceiling"}
        a = safe_answer(q, records.get(c["annex"]), rule_records.get(c["annex"]), rules is not None)
        verdict = "refused" if a["status"] == "refused" else "right" if sq(a["value"]) == sq(c["expect"]) else "wrong"
        out.append((c, a, verdict))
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
    results = run(paths[0], paths[1] if len(paths) > 1 else None, "--no-ceiling" not in argv)
    for c, a, verdict in results:
        print(c["set"], c["id"], c["annex"], verdict, a["value"] if verdict != "refused" else a["reason"], sep="\t")
    for name, n in table(results).items():
        print(name, *(f"{k}={n[k]}" for k in ("right", "refused", "wrong")), sep="\t")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
