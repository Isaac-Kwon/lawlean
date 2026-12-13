# SPDX-License-Identifier: Apache-2.0
"""Resolver conventions that choose among readings of a reference once the units of the law are known (G7.1).

The extractor writes the reading the wording gives first. When that names no unit, the drafting conventions below
offer another reading, and the first that names a unit is taken and recorded (edge extra "repair"):

  item_of_named_paragraph   "제8항에 따라 인수한 서류 중 제4호": the items of the paragraph named just before
  paragraph_omitted         "제2조제3호" where the items stand under 제1항 and it is the only paragraph holding it
  single_paragraph          "제1항" of an article whose one paragraph has no number

When no reading names a unit the first one stays and the reference is a broken-reference candidate.
"""
from __future__ import annotations

from lawlean.corpus.ids import make_uid

MAX_PARAGRAPH = 60


def _convention(law_id: str, parts: list, exists) -> tuple[list | None, str]:
    for i, p in enumerate(parts):
        if p == ("paragraph", 1, 0):
            cand = parts[:i] + parts[i + 1:]
            if cand and exists(make_uid(law_id, cand)):
                return cand, "single_paragraph"
    if len(parts) >= 2 and parts[0][0] == "article" and parts[1][0] == "item":
        hits = [parts[:1] + [("paragraph", k, 0)] + parts[1:] for k in range(1, MAX_PARAGRAPH)]
        hits = [c for c in hits if exists(make_uid(law_id, c))]
        if len(hits) == 1:
            return hits[0], "paragraph_omitted"
    return None, ""


def repair(law_id: str, parts: list, alts: list, exists, deleted=lambda uid: False) -> tuple[str, list, str, str | None]:
    """(law id, parts, repair name or "", law name of an alternative law or None). `alts` are the reader's other
    readings (law id, parts, law name, label); `exists(uid)` says whether the unit is in the corpus, `deleted(uid)` whether it is a deleted one."""
    if not parts:
        return law_id, parts, "", None
    if exists(make_uid(law_id, parts)):
        if deleted(make_uid(law_id, parts)):
            # a number the sentence ties to no law, deleted here and alive in the law named before it
            for alt_law, cand, name, label in alts:
                if label == "earlier_named_law" and exists(make_uid(alt_law, cand)) and not deleted(make_uid(alt_law, cand)):
                    return alt_law, cand, label, name
        return law_id, parts, "", None
    for alt_law, cand, name, label in alts:
        if exists(make_uid(alt_law, cand)):
            return alt_law, cand, label, name
    for alt_law, cand, name, label in [(law_id, parts, None, "")] + alts:
        fixed, how = _convention(alt_law, cand, exists)
        if fixed:
            return alt_law, fixed, (label + "+" + how if label else how), name
    return law_id, parts, "", None
