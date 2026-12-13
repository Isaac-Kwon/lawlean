# SPDX-License-Identifier: Apache-2.0
"""Grading of references that point at a deleted or non-existent unit (G7.2), shared by 03_analyses and verify_refs.

Every row of broken_refs.csv is a review candidate, not an error: legal discretion and interpretation may make it
valid, and the pinned text may differ from the text in force. The columns say what kind of candidate it is.

kind          deleted: the target unit exists and is deleted.  missing: no such unit in the pinned text.
src_in_force  status of the citing law's pinned text on the reference date (Q1.1 date table, lawlean.quality.dates):
tgt_in_force  in_force | pending (effective later) | unavailable (promulgated later) | repealed | unknown
legacy        the citing law was promulgated before 1948-07-17 (colonial and military-government instruments, whose
              text is often garbled)
grade, cause  by the rules below, in this order; the first that applies decides

  withdrawn  not a defect of the cited text as it stands on the reference date, or no evidence either way:
    legacy_instrument           legacy is true
    text_not_in_force           the citing or the cited law's pinned text is not in force on the reference date; the
                                text in force then (F7.2 overlay) may hold the unit
    target_law_without_articles the cited law's pinned body has no live article (repeal stub, table only)
    items_in_image_or_table     the cited article's items are held in an image or a table, so no unit exists
    pre_amendment_wording       the sentence cites the text before an amendment (개정되기 전, 종전 …) on purpose
  confirmed  kind deleted, in force, no cue: audit sample 38 of 40 read by hand were genuine (95%)
             kind missing, the law written by name or its parent law (via ext, alias): 11 of 12
  likely     kind missing, via parent / same_law (a 법·영 word or 같은 법): in the audit sample the failures were
             stubs and wrong parent laws, which the withdrawn rules now catch
  candidate  every other missing target: references inside one law (internal, same_article, relative, …), where
             the audit found 1 genuine of 24 and the extractor conventions of G7.1 have not been measured again

The shares come from the audit of 2026-12-13 (lawlean-common/dev/audits/20261213-broken-refs, 208 rows read blind)
and from the hand labels in lawlean/verify/labels/broken.jsonl; verify_refs.py reports the share per grade.
"""
from __future__ import annotations

import re

LEGACY_BEFORE = "1948-07-17"
LEGACY_KINDS = {"조선총독부법률", "군정법령", "조선총독부령", "조선총독부제령", "군정법률", "미군정법령"}
RE_OLD_TEXT = re.compile(r"개정되기\s*전|종전|구\s*「|구법|개정\s*전|폐지되기\s*전|삭제되기\s*전|당시")
RE_NOT_SPLIT = re.compile(r"<img|<table|\[별표|표와\s*같다")
GRADES = ("confirmed", "likely", "candidate", "withdrawn")
VIA_NAMED = ("ext", "alias")
VIA_PARENT = ("parent", "same_law")


def kind_of(reason: str) -> str:
    return "deleted" if reason == "삭제된 조문" else "missing"


def is_legacy(promulgated: str | None, law_kind: str | None) -> bool:
    return bool((promulgated or "") and promulgated < LEGACY_BEFORE) or (law_kind or "") in LEGACY_KINDS


def grade(*, kind: str, via: str, src_status: str, tgt_status: str, legacy: bool, tgt_empty: bool,
          tgt_in_image: bool, old_cue: bool) -> tuple[str, str]:
    """(grade, cause) of one broken reference; see the module docstring for the rules."""
    if legacy:
        return "withdrawn", "legacy_instrument"
    if src_status != "in_force" or tgt_status != "in_force":
        return "withdrawn", "text_not_in_force"
    if tgt_empty:
        return "withdrawn", "target_law_without_articles"
    if kind == "missing" and tgt_in_image:
        return "withdrawn", "items_in_image_or_table"
    if kind == "deleted" and old_cue:
        return "withdrawn", "pre_amendment_wording"
    base = via.split("+")[0]
    if kind == "deleted":
        return "confirmed", "deleted_target"
    if base in VIA_NAMED:
        return "confirmed", "missing_target_in_named_law"
    if base in VIA_PARENT:
        return "likely", "missing_target_in_parent_law"
    return "candidate", "missing_target_inside_one_law"


def has_old_cue(text: str, start: int, surface: str) -> bool:
    """The sentence around the reference says it cites an earlier text."""
    return bool(RE_OLD_TEXT.search(text[max(0, start - 120):start + len(surface) + 40]))


def in_image_or_table(ancestor_texts: list[str]) -> bool:
    return bool(RE_NOT_SPLIT.search(" ".join(ancestor_texts)))


def is_broken(e: dict, deleted: set) -> str | None:
    """The reason a ref edge counts as broken ("삭제된 조문" / "없는 단위"), or None."""
    if e["kind"] != "ref" or not e.get("dst"):
        return None
    dst = e["dst"]
    if dst in deleted or ".".join(dst.split(".")[:2]) in deleted:
        return "삭제된 조문"
    return "없는 단위" if e.get("dst_missing") else None
