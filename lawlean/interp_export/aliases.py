# SPDX-License-Identifier: Apache-2.0
"""Law uid of each code slug (constitution, civil, ...) from the pinned corpus, for `aliases` of interp/index.json.

The runs of the six basic codes and the constitution are filed under ASCII slugs (`lawlean.codes.units.ASCII`: Korean name to
slug). The viewer shows them on the law page of the law, so the index says which uid a slug stands for. The uid is read from the
corpus file of the code (`units.CODES`, 법령ID of its front matter, `corpus.ids.law_uid`); nothing is hard-coded.
"""
from __future__ import annotations

from pathlib import Path

from lawlean.codes import units
from lawlean.corpus import ids, parse


def code_aliases(repo: Path | None) -> dict[str, str]:
    """{slug: law uid} for the codes whose corpus file is in `repo` (a legalize-kr checkout); {} without a repo."""
    out: dict[str, str] = {}
    if repo is None:
        return out
    for name, slug in units.ASCII.items():
        f = repo / "kr" / units.CODES[name]
        if not f.is_file():
            continue
        doc = parse.parse_text(f.read_text(encoding="utf-8"))
        out[slug] = ids.law_uid(str(doc["meta"]["법령ID"]))
    return dict(sorted(out.items()))
