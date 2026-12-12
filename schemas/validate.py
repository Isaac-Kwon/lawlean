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


def uid_key(uid: str):
    """Natural unit order (docs/contracts/export.md §3)."""
    doc, *segs = uid.split(".")
    out = []
    for s in segs:
        num, _, branch = s[1:].partition("_")
        out.append(("APISHY".index(s[0]), int(num), int(branch or 0)))
    return (doc, out)


def check_export(root: Path) -> int:
    """Schema of every record, canonical serialization, LF, size limit, sort order, listed files exist."""
    schema = load(HERE / "export.v1.json")
    bad = 0

    def one(defname, doc, label):
        e = list(Draft202012Validator({"$ref": f"#/$defs/{defname}", "$defs": schema["$defs"]}).iter_errors(doc))
        for x in e:
            print(f"FAIL {label}: {'/'.join(map(str, x.path)) or '.'}: {x.message}")
        return len(e)

    def fail(msg):
        print(f"FAIL {msg}")
        return 1

    kinds = {"export.json": "export", "meta.json": "meta", "conversion.json": "conversion", "index.json": "lean_index",
             "units": "unit", "refs_out": "ref", "refs_in": "ref", "sym": "sym", "vocab": "vocab"}
    sort_keys = {"unit": lambda r: uid_key(r["uid"]), "sym": lambda r: uid_key(r["article"]),
                 "vocab": lambda r: r["name"],
                 "ref": lambda r: (uid_key(r["src"]), r["kind"], r.get("dst") or r.get("dst_law") or "", r["surface"])}
    listed = set()
    n = 0
    for p in sorted(x for x in root.rglob("*") if x.is_file()):
        rel = p.relative_to(root).as_posix()
        raw = p.read_bytes()
        n += 1
        if len(raw) > 5_000_000 or b"\r" in raw or raw.startswith(b"\xef\xbb\xbf") or not raw.endswith(b"\n"):
            bad += fail(f"{rel}: size, line ending or BOM rule")
        text = raw.decode("utf-8")
        if p.suffix == ".json":
            doc = json.loads(text)
            bad += one(kinds[p.name], doc, rel)
            if text != json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=1) + "\n":
                bad += fail(f"{rel}: not canonical JSON")
            if p.name == "export.json":
                listed.update(x for v in doc.get("indexes", {}).values() for x in v)
            if p.name == "meta.json":
                listed.update(x for v in doc.get("files", {}).values() for x in v)
        elif p.suffix == ".jsonl":
            kind = kinds[p.name.split(".")[0]]
            rows = [json.loads(ln) for ln in text.split("\n")[:-1]]
            for i, (ln, row) in enumerate(zip(text.split("\n"), rows)):
                bad += one(kind, row, f"{rel}:{i + 1}")
                if ln != json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")):
                    bad += fail(f"{rel}:{i + 1}: not canonical")
            if rows != sorted(rows, key=sort_keys[kind]):
                bad += fail(f"{rel}: not sorted")
        elif p.suffix == ".tsv":
            lines = text.split("\n")[:-1]
            if len({ln.count("\t") for ln in lines}) != 1:
                bad += fail(f"{rel}: ragged TSV")
    bad += sum(fail(f"listed but missing: {x}") for x in sorted(listed) if not (root / x).is_file())
    if not bad:
        print(f"ok   export/ ({n} files)")
    return bad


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
    bad += check_export(EXAMPLES / "export")
    print("all examples valid" if not bad else f"{bad} error(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
