# SPDX-License-Identifier: Apache-2.0
"""Lean files of a symbol group (export.md: laws/<sym_group>/lean/), made by lawlean.leangen.emit, with the values
read from numbers in symbol names (quantities.json, sym/SPEC.md §5)."""
from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path

from lawlean.export import leansymbols
from lawlean.export.serial import json_doc, write_bytes
from lawlean.lean import quantity
from lawlean.lean.symir import Emitter
from lawlean.leangen.emit import emit_group
from lawlean.leangen.source import load_units

NAMES = {"lean_pure": "pure.lean", "lean_human": "human.lean", "lean_conversion": "conversion.json",
         "lean_index": "index.json", "lean_quantities": "quantities.json"}
_UID = re.compile(r'^\{"uid": "([^"]+)"')


class _Recorded(Counter):
    """The emitter's repair counter, also noting which item was being emitted at each repair."""

    def __init__(self, owner, start: Counter) -> None:
        super().__init__(start)
        self.owner, self.by_owner = owner, defaultdict(Counter)

    def __setitem__(self, key: str, value: int) -> None:
        owner = self.owner.owner if self.owner is not None else None
        if owner is not None:
            self.by_owner[owner][key] += value - self.get(key, 0)
        super().__setitem__(key, value)


class Tracked(Emitter):
    """Emitter that records the repairs per item (`by_owner`) and what it wrote for each symbol name whose number
    became a value (`typed`); the Lean it writes is the same."""

    def __init__(self, *args, **kwargs) -> None:
        self.typed: dict[str, set] = defaultdict(set)    # name -> {(item id, Lean expression)}
        super().__init__(*args, **kwargs)
        self.fixes = _Recorded(None, self.fixes)
        self.fixes.owner = self

    def _quantity_atom(self, name, args):
        lean = super()._quantity_atom(name, args)
        if lean is not None:
            self.typed[name].add((self.owner, lean))
        return lean

    @property
    def by_owner(self) -> dict:
        return self.fixes.by_owner


def _without_dangling(doc: dict, log) -> dict:
    """The document without the items that cite a norm or sanction it does not hold (a failed or left-out article).

    The emitter rejects a whole group over one such reference; the sym records themselves keep every item."""
    kinds = ("norms", "sanctions", "deemings")
    before = sum(len(doc.get(k) or []) for k in kinds)
    for _ in range(10):
        emitter = Emitter(doc, allow_dangling=True, autofix=True, quantities=False)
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


def _uids(units: Path) -> set[str]:
    with units.open(encoding="utf-8") as fh:
        return {m[1] for m in map(_UID.match, fh) if m}


def generate(docs: dict[str, dict], laws: set[str], enum_dir: Path, autofix: bool, log,
             max_bytes: int, sanctions: Path | None = None) -> dict[str, dict]:
    """group -> emitter result. A group whose document the emitter rejects is logged and gets no Lean."""
    if not docs:
        return {}
    # the human version quotes a unit's text when it has one; the export carries no statute text
    loaded = load_units(sorted(laws), enum_dir / "units.jsonl")
    units = {u: {**r, "text": ""} for u, r in loaded.items()}
    # the value reader checks references against every unit, and against the text that cites them
    texts = {u: r["text"] for u, r in loaded.items() if r.get("text")}
    uids = _uids(enum_dir / "units.jsonl")
    ceilings = quantity.load_ceilings(sanctions) if sanctions else {}
    out: dict[str, dict] = {}
    with _laws_file(enum_dir / "laws.jsonl"):
        for group, doc in sorted(docs.items()):
            try:
                omitted = []
                if autofix:  # model answers; a hand-written document has to be complete
                    full, doc = doc, _without_dangling(doc, log)
                    for kind in ("norms", "sanctions", "deemings"):
                        kept = {id(x) for x in doc.get(kind) or []}
                        omitted += [{"id": x.get("id"), "src": x.get("src")}
                                    for x in full.get(kind) or [] if id(x) not in kept]
                made: list[Tracked] = []

                def emitter(*args, **kwargs):
                    kwargs.update(uids=uids, texts=texts, ceilings=ceilings)
                    made.append(Tracked(*args, **kwargs))
                    return made[-1]

                result = emit_group(doc, units, autofix=autofix, emitter=emitter)
                result["omitted"] = omitted
                _add_symbols(result, doc, made[-1].typed, max_bytes, log)
            except (ValueError, KeyError, TypeError) as e:
                log(f"no Lean for {group}: {type(e).__name__}: {e}")
                continue
            if len(_data(result, "lean_quantities")) > max_bytes:
                log(f"Lean of {group}: the list of values does not fit the file limit; only its counts are written")
                result["quantities"] = {**result["quantities"], "uses": [], "sanctions": [], "omitted": True}
            size = max(len(_data(result, key)) for key in NAMES)
            if size > max_bytes:
                log(f"no Lean for {group}: {size} bytes, over the file limit (sharded Lean is not implemented)")
            else:
                out[group] = result
    return out


def _add_symbols(result: dict, doc: dict, typed: dict, max_bytes: int, log) -> None:
    """Put the symbol lines in the index; leave them out rather than lose a group's Lean to the file limit."""
    quoted = {v["phrase"]: v["name"] for v in doc.get("vocab") or [] if v.get("kind") == "ot" and v.get("phrase")}
    index = result["index"]
    result["index"] = {**index, "symbols": leansymbols.symbols(result, quoted, typed)}
    if len(_data(result, "lean_index")) > max_bytes:
        log(f"Lean of {doc['law']}: the symbol lines do not fit the file limit and are left out")
        result["index"] = index


def _data(result: dict, key: str) -> bytes:
    value = result[key.removeprefix("lean_")]
    return value.encode("utf-8") if key in ("lean_pure", "lean_human") else json_doc(value, None)


def write(dest: Path, result: dict) -> dict[str, list[str]]:
    """Write the four files of one group and return their meta.files entries."""
    files = paths(result["group"])
    for key, (rel,) in files.items():
        write_bytes(dest, rel, _data(result, key))
    return files
