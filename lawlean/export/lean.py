"""Lean files of a symbol group (export.md: laws/<sym_group>/lean/), made by lawlean.leangen.emit."""
from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path

from lawlean.export.serial import ExportError, json_doc, write_bytes
from lawlean.leangen.emit import emit_group
from lawlean.leangen.source import load_units

NAMES = {"lean_pure": "pure.lean", "lean_human": "human.lean", "lean_conversion": "conversion.json",
         "lean_index": "index.json"}


@contextmanager
def _laws_file(path: Path):
    """The Lean header takes law names from LAWLEAN_LAWS; point it at this export's enumerate run."""
    old = os.environ.get("LAWLEAN_LAWS")
    os.environ["LAWLEAN_LAWS"] = str(path)
    try:
        yield
    finally:
        if old is None:
            del os.environ["LAWLEAN_LAWS"]
        else:
            os.environ["LAWLEAN_LAWS"] = old


def paths(group: str) -> dict[str, list[str]]:
    return {key: [f"laws/{group}/lean/{name}"] for key, name in NAMES.items()}


def generate(docs: dict[str, dict], laws: set[str], enum_dir: Path, autofix: bool, log) -> dict[str, dict]:
    """group -> emitter result. A group whose document the emitter rejects is logged and gets no Lean."""
    if not docs:
        return {}
    # the human version quotes a unit's text when it has one; the export carries no statute text
    units = {u: {**r, "text": ""} for u, r in load_units(sorted(laws), enum_dir / "units.jsonl").items()}
    out = {}
    with _laws_file(enum_dir / "laws.jsonl"):
        for group, doc in sorted(docs.items()):
            try:
                out[group] = emit_group(doc, units, autofix=autofix)
            except (ValueError, KeyError, TypeError) as e:
                log(f"no Lean for {group}: {type(e).__name__}: {e}")
    return out


def write(dest: Path, result: dict, max_bytes: int) -> dict[str, list[str]]:
    """Write the four files of one group and return their meta.files entries."""
    files = paths(result["group"])
    for key, (rel,) in files.items():
        value = result[key.removeprefix("lean_")]
        data = value.encode("utf-8") if rel.endswith(".lean") else json_doc(value)
        if len(data) > max_bytes:
            raise ExportError(f"{rel}: {len(data)} bytes; sharded Lean is not implemented")
        write_bytes(dest, rel, data)
    return files
