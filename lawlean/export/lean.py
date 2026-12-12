"""Lean files of a symbol group (export.md: laws/<sym_group>/lean/), made by lawlean.leangen.emit."""
from __future__ import annotations

import json
import os
from contextlib import contextmanager
from pathlib import Path

from lawlean.export.serial import json_doc, write_bytes
from lawlean.lean.symir import Emitter
from lawlean.leangen.emit import emit_group
from lawlean.leangen.source import load_units

NAMES = {"lean_pure": "pure.lean", "lean_human": "human.lean", "lean_conversion": "conversion.json",
         "lean_index": "index.json"}


def _without_dangling(doc: dict, log) -> dict:
    """The document without the items that cite a norm or sanction it does not hold (a failed or left-out article).

    The emitter rejects a whole group over one such reference; the sym records themselves keep every item."""
    kinds = ("norms", "sanctions", "deemings")
    before = sum(len(doc.get(k) or []) for k in kinds)
    for _ in range(10):
        emitter = Emitter(doc, allow_dangling=True, autofix=True)
        emitter.emit()
        refs = [f"@{kind}[{ref}]" for kind, ref, _n in emitter.dangling.values()]
        if not refs:
            break
        doc = {**doc, **{k: [x for x in doc.get(k) or []
                             if not any(r in json.dumps(x, ensure_ascii=False) for r in refs)] for k in kinds}}
    left = before - sum(len(doc.get(k) or []) for k in kinds)
    if left:
        log(f"Lean of {doc['law']}: {left} items citing an absent norm or sanction are left out")
    return doc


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


def generate(docs: dict[str, dict], laws: set[str], enum_dir: Path, autofix: bool, log,
             max_bytes: int) -> dict[str, dict]:
    """group -> emitter result. A group whose document the emitter rejects is logged and gets no Lean."""
    if not docs:
        return {}
    # the human version quotes a unit's text when it has one; the export carries no statute text
    units = {u: {**r, "text": ""} for u, r in load_units(sorted(laws), enum_dir / "units.jsonl").items()}
    out: dict[str, dict] = {}
    with _laws_file(enum_dir / "laws.jsonl"):
        for group, doc in sorted(docs.items()):
            try:
                if autofix:  # model answers; a hand-written document has to be complete
                    doc = _without_dangling(doc, log)
                result = emit_group(doc, units, autofix=autofix)
            except (ValueError, KeyError, TypeError) as e:
                log(f"no Lean for {group}: {type(e).__name__}: {e}")
                continue
            size = max(len(_data(result, key)) for key in NAMES)
            if size > max_bytes:
                log(f"no Lean for {group}: {size} bytes, over the file limit (sharded Lean is not implemented)")
            else:
                out[group] = result
    return out


def _data(result: dict, key: str) -> bytes:
    value = result[key.removeprefix("lean_")]
    return value.encode("utf-8") if key in ("lean_pure", "lean_human") else json_doc(value, None)


def write(dest: Path, result: dict) -> dict[str, list[str]]:
    """Write the four files of one group and return their meta.files entries."""
    files = paths(result["group"])
    for key, (rel,) in files.items():
        write_bytes(dest, rel, _data(result, key))
    return files
