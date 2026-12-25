# SPDX-License-Identifier: Apache-2.0
"""Writer's notes that are not part of a reading, removed from every packet (unaltered and altered alike).

A reading item often starts with a position and class label ("Second sentence (stateDuty): ...") and may name a
hand-written Lean declaration. Both would sit next to an altered sentence and contradict it (a "(right)" label on a
sentence that now denies the right) or show a gap (a "Second" item whose "First" was dropped), so a judge could find
a mutant without reading the statute. The same removal is applied to unaltered records, so it tells nothing apart.
"""
from __future__ import annotations

import re

LABEL = re.compile(
    r"^(?:(?:First|Second|Third) (?:sentence|clause|half)(?:, (?:first|second) half)?|Main clause|Proviso)"
    r"(?:\s*\((?P<note>[^()]*(?:\([^()]*\)[^()]*)*)\))?:\s*")
HAND = re.compile(r"\s*(?:\([^()]*\bHand-written[^()]*\)|Hand-written(?: record| as)?:? Lawlean(?:\.\w+)+\.?)")


def strip_notes(item: str) -> str:
    s = HAND.sub("", item).strip()
    m = LABEL.match(s)
    if not m:
        return s
    note, body = m.group("note") or "", s[m.end():]
    body = body[:1].upper() + body[1:]
    if "statute" in note and "statute" not in body:
        body = body.rstrip(". ") + " (as statute provides)."
    return body
