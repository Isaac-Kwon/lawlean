# SPDX-License-Identifier: Apache-2.0
"""Read units.jsonl of a stage-01 run."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator


def own_texts(units: Path, laws: set[str] | None = None) -> Iterator[tuple[str, str, str]]:
    """(uid, law uid, text) of every live unit's own text, skipping text already contained in the parent
    (the same rule as stages 09/10). `laws` limits the law UIDs; None means all statutes."""
    added: dict[str, str] = {}
    prefixes = tuple(f'{{"uid": "{u}.' for u in laws) if laws else None
    with units.open(encoding="utf-8") as fh:
        for line in fh:
            if prefixes and not line.startswith(prefixes):
                continue
            u = json.loads(line)
            law = u.get("law_uid", "")
            if not law.startswith("L") or u.get("deleted"):
                continue
            text = u.get("text") or ""
            par = added.get(u.get("parent") or "", "")
            added[u["uid"]] = par if text and text in par else text
            if text and text not in par:
                yield u["uid"], law, text
