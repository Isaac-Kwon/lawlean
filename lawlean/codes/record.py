# SPDX-License-Identifier: Apache-2.0
"""Per-unit interpretation record of the basic codes: schema validation and the checks a schema cannot say (F6.2).

The schema is `schemas/codes_unit.v1.json` (`lawlean.codes-unit/v1`, one record per 조 with lineage). `validate(record)`
returns a list of problems, empty when the record is valid. Beyond the schema:
  - candidates have kinds tension / gap / drafting / other only; there is no "error" kind (review candidates, rule 7)
  - `unit_id` belongs to `code`'s law id when `law_ids` is given
  - every xref target other than a pending one must exist in `known_ids` when that is given (the corpus check of F6.3)
  - assumption names are unique inside a record
  - a `lean_name` goes with a `lean_hash` (both or neither)
`validate_file` reads a units.jsonl and prints one line per problem; exit code 1 when any record is invalid.

[한국어]
조문 해석 기록(JSON 스키마 + 검증기). 출처 기록 필드는 PLAN_F6 §5의 것이고, 기록되지 않은 단계는 "not recorded"로 적는다.
"""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Iterable

SCHEMA_FILE = Path(__file__).resolve().parents[2] / "schemas" / "codes_unit.v1.json"
SCHEMA_ID = "lawlean.codes-unit/v1"
NOT_RECORDED = "not recorded"


@lru_cache(maxsize=1)
def schema() -> dict:
    return json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))


def _path(err) -> str:
    return "/".join(str(p) for p in err.absolute_path) or "(record)"


def validate(record: dict, known_ids: Iterable[str] | None = None, law_ids: dict[str, str] | None = None) -> list[str]:
    """Problems of one record, as short strings; [] when valid."""
    from jsonschema import Draft202012Validator
    errs = sorted(Draft202012Validator(schema()).iter_errors(record), key=lambda e: list(e.absolute_path))
    out = [f"{_path(e)}: {e.message[:160]}" for e in errs]
    if out:
        return out
    uid = record["unit_id"]
    if law_ids and law_ids.get(record["code"]) and uid.partition(".")[0] != law_ids[record["code"]]:
        out.append(f"unit_id: {uid} is not a unit of {record['code']} ({law_ids[record['code']]})")
    names = [a["name"] for a in record["assumptions"]]
    if len(names) != len(set(names)):
        out.append("assumptions: a name is used twice")
    if (record["lean_name"] is None) != (record["lean_hash"] is None):
        out.append("lean_name/lean_hash: both or neither")
    if known_ids is not None:
        known = known_ids if isinstance(known_ids, (set, frozenset)) else set(known_ids)
        for i, x in enumerate(record["xrefs"]):
            if not x.get("pending") and x["target"] not in known:
                out.append(f"xrefs/{i}: target {x['target']} is not in the corpus")
    return out


def validate_file(path: Path, known_ids: Iterable[str] | None = None, law_ids: dict[str, str] | None = None) -> dict[str, list[str]]:
    """{unit_id or line number: problems} for the invalid records of a jsonl file."""
    bad: dict[str, list[str]] = {}
    known = set(known_ids) if known_ids is not None else None
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError as e:
            bad[f"line {n}"] = [f"not JSON: {e}"]
            continue
        p = validate(rec, known, law_ids) if isinstance(rec, dict) else ["record is not an object"]
        if p:
            bad[str(rec.get("unit_id", f"line {n}")) if isinstance(rec, dict) else f"line {n}"] = p
    return bad


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Validate interpretation records (units.jsonl) against schemas/codes_unit.v1.json")
    ap.add_argument("files", nargs="+", type=Path, help="interpretation record files (units.jsonl) to validate")
    ap.add_argument("--quiet", action="store_true", help="print only the result line of each file, not each problem")
    a = ap.parse_args(argv)
    code = 0
    for f in a.files:
        bad = validate_file(f)
        for k, ps in bad.items():
            for p in ([] if a.quiet else ps):
                print(f"{f}: {k}: {p}")
        print(f"{f}: {'ok' if not bad else str(len(bad)) + ' invalid'}")
        code |= bool(bad)
    return code


if __name__ == "__main__":
    sys.exit(main())
