#!/usr/bin/env python3
"""Validate the contract examples against the schemas. Needs jsonschema.

    python schemas/validate.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
# file name prefix of an example -> schema file
BY_PREFIX = {"run.": "run.v1.json", "stage.": "stage.v1.json", "collection.": "collection.v1.json"}


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def check(schema: dict, doc, label: str) -> int:
    errors = sorted(Draft202012Validator(schema).iter_errors(doc), key=lambda e: list(map(str, e.path)))
    for e in errors:
        print(f"FAIL {label}: {'/'.join(map(str, e.path)) or '.'}: {e.message}")
    if not errors:
        print(f"ok   {label}")
    return len(errors)


def main() -> int:
    bad = 0
    for p in sorted(HERE.glob("*.v1.json")):
        Draft202012Validator.check_schema(load(p))
    for p in sorted(EXAMPLES.glob("*.json")):
        name = next((v for k, v in BY_PREFIX.items() if p.name.startswith(k)), None)
        if name is None:
            print(f"FAIL {p.name}: no schema for this name")
            bad += 1
            continue
        bad += check(load(HERE / name), load(p), p.name)
    print("all examples valid" if not bad else f"{bad} error(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
