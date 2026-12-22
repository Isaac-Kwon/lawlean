# SPDX-License-Identifier: Apache-2.0
"""Read statute files of the pinned corpus into flat units (article, paragraph, item, subitem) with ids.

The corpus is read-only; a file is parsed with the shared parser (`lawlean.corpus.parse`) and every node is
returned with its uid, its own text (children excluded) and the article it belongs to.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

from lawlean.corpus import ids
from lawlean.corpus.parse import parse_file

PIN_DATE = "2026-12-09"                    # reference date of the corpus pins
KINDS = ("법률", "시행령", "시행규칙")


@dataclass
class Unit:
    uid: str
    law: str                                # law title, e.g. 소득세법
    kind: str                               # 법률 | 시행령 | 시행규칙
    article: str                            # article uid (L….A55)
    label: str                              # 제55조제1항제2호
    heading: str                            # article heading
    text: str                               # own text, children excluded
    raw: str                                # own raw text (tables kept)
    level: str                              # article | paragraph | item | subitem
    status: str                             # in_force | not_yet_effective
    effective: str


@dataclass
class LawFile:
    law: str
    kind: str
    path: Path
    law_id: str
    mst: str
    effective: str
    status: str                             # in_force | not_yet_effective | future_only (text held back, see `future`)
    units: list[Unit] = field(default_factory=list)
    basis: str = "pinned"                   # pinned | inforce_overlay | future_only
    future: dict | None = None              # the version listed apart: effective, mst, units, sha256, overlay


def status_of(effective: str, pin: str = PIN_DATE) -> str:
    return "in_force" if effective <= pin else "not_yet_effective"


def corpus_file(root: Path, law: str, kind: str) -> Path:
    return root / "legalize-kr" / "kr" / law / f"{kind}.md"


def load(root: Path, law: str, kind: str, pin: str = PIN_DATE, path: Path | None = None) -> LawFile | None:
    """Read one statute file; `path` overrides the pinned location (an in-force overlay file of the same layout)."""
    p = path if path is not None else corpus_file(root, law, kind)
    if not p.exists():
        return None
    d = parse_file(p)
    meta = d["meta"]
    eff = meta.get("시행일자")
    eff = eff.isoformat() if isinstance(eff, (dt.date, dt.datetime)) else str(eff or "")
    lf = LawFile(law, kind, p, str(meta.get("법령ID", "")), str(meta.get("법령MST", "")), eff, status_of(eff, pin))
    lid = lf.law_id

    def walk(node, parts, art_uid, art_label, heading):
        for ch in node.get("children", []):
            k = ch["kind"]
            if k not in ("paragraph", "item", "subitem"):
                continue
            p2 = parts + [(k, ch["num"], ch["branch"])]
            label = art_label + "".join(ids.label_ko(*x) for x in p2)
            if not ch.get("deleted"):
                uid = ".".join([art_uid] + [ids.seg(*x) for x in p2])
                lf.units.append(Unit(uid, law, kind, art_uid, label, heading, ch["text"], ch["raw"], k, lf.status, eff))
            walk(ch, p2, art_uid, art_label, heading)

    for a in d["articles"]:
        if a.get("kind") != "article" or a.get("deleted"):
            continue
        auid = ids.make_uid(lid, [("article", a["num"], a["branch"])])
        lf.units.append(Unit(auid, law, kind, auid, a["label"], a["title"], a["text"], a["raw"], "article", lf.status, eff))
        walk(a, [], auid, a["label"], a["title"])
    return lf

