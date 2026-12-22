# SPDX-License-Identifier: Apache-2.0
"""HS3: the clause-final predicates of statute text, classed by the harness itself (lawlean.nlp.actions).

A sentence is split into clauses by `lawlean.nlp.decompose.decompose` (the harness's own clause splitter) and every clause is
classed by `lawlean.nlp.actions.lemma`, which strips the first matching `MODAL_TAILS` pattern. Nothing is re-typed here: the
patterns, the verb lemma and the modality come from the harness, so a study of a modality is a study of what the harness
calls that modality. Hits are:
  - every clause whose own modality is one of the `MODAL_TAILS` classes (prohibition, cannot, obligation, may, negation,
    deeming, presumption), also when the clause is coordinated ("신고하여야 하며, ..."); and
  - for `declarative` (the residual class, no modal tail) only the last clause of the sentence.
A "+not" modality ("통지하지 아니할 수 있다" -> may+not) is counted in its base class and flagged `negated`.
The inherited modality of decompose (a bare verb that borrows the modality of the last clause) is NOT used: only the clause's
own ending counts. Object, subject and condition are surface-particle heuristics (HS1's), review aids rather than parses.
"""
from __future__ import annotations

import re
from typing import Iterator

from lawlean.nlp.actions import LIGHT, MODAL_TAILS, lemma
from lawlean.nlp.decompose import decompose
from lawlean.survey.cannot import extract as cx

MODALITIES = tuple(dict.fromkeys(m for _, m in MODAL_TAILS)) + ("declarative",)


def tail_of(clause: str) -> str:
    """The modal tail text that `lemma` strips from a clause (same loop as lemma), or the last word for a declarative clause."""
    c = re.sub(r"\([^()]*\)", "", clause or "")
    c = re.sub(r"[.\s]+$", "", c)
    for rx, _ in MODAL_TAILS:
        m = rx.search(c)
        if m:
            return m.group(0).strip()
    w = c.split()
    return w[-1] if w else ""


def split_modality(full: str) -> tuple[str, bool]:
    base, _, neg = full.partition("+")
    return base, bool(neg)


_JOSA_END = re.compile(r"(으로|로|으|을|를|이|가|은|는|에|의|도|만)$")
NONE = "(none)"


def classify(clause: str) -> tuple[str, str, str, str] | None:
    """(modality incl. +not, action key, verb lemma, source) of a clause. `lemma` is used first. Where it gives no result
    although a modal tail is there (사망한 것으로 본다: the verb is part of the tail, so it returns None) the modality is read with
    the same MODAL_TAILS loop and the attached word is the word before the tail without its particle (것, 대리인), source `tail`."""
    r = lemma(clause)
    if r is not None:
        return r[2], r[0], r[1], "lemma"
    c = re.sub(r"\([^()]*\)", "", clause or "")
    c = re.sub(r"[.\s]+$", "", c)
    for rx, m in MODAL_TAILS:
        if rx.search(c):
            words = rx.sub("", c).split()
            w = _JOSA_END.sub("", words[-1]) if words else ""
            return m, w or NONE, w or NONE, "tail"
    return "declarative", NONE, NONE, "none"


def noun_of(action: str, lem: str) -> str:
    for lv in LIGHT:
        if lem.endswith(lv) and action.startswith(lem[: -len(lv)]) and len(lem) > len(lv):
            return lem[: -len(lv)]
    return ""


def hits_in_unit(text: str) -> Iterator[dict]:
    """Hits of one unit text: dicts with the fields of the packet line that need only the text."""
    if not text or not text.strip():
        return
    proviso_at = None
    m0 = re.search(r"(?:^|[ .,])(?:다만|단)\s*,", text)
    if m0:
        proviso_at = m0.start()
    for off, sent in cx.split_sentences(text):
        try:
            clauses = decompose(sent)
        except Exception:  # noqa: BLE001 - a sentence the splitter cannot read yields no hit
            continue
        n = len(clauses)
        seen: set[str] = set()
        for i, c in enumerate(clauses):
            t = c["text"]
            if t in seen:                      # actor fan-out repeats the clause text
                continue
            seen.add(t)
            full, action, lem, source = classify(t)
            base, negated = split_modality(full)
            last = i == n - 1
            if base == "declarative" and not last:
                continue
            words = [w for w in re.split(r"[\s,]+", t) if w]
            body = words[:-1] if base == "declarative" else words
            cond = c.get("frame", {}).get("cond") or cx.head_condition(sent, len(sent))
            if isinstance(cond, (list, tuple)):
                cond = " ".join(map(str, cond))
            abs_start = off * 100 + i
            yield {
                "sentence": sent,
                "offset": abs_start,
                "clause": t,
                "modality": base,
                "modality_full": full,
                "negated": negated,
                "attached": lem,
                "attached_source": source,
                "action": action,
                "noun": noun_of(action, lem),
                "form": tail_of(t),
                "role": "assertion" if last else "coordinated",
                "object": cx.find_object(body),
                "subject": cx.find_subject(body),
                "condition": str(cond)[:240],
                "passive": lem.endswith(("되다", "받다", "당하다")),
                "proviso": bool(re.match(r"^(?:다만|단)\s*,", sent)) or (proviso_at is not None and off > proviso_at),
                "junyong": "준용" in sent,
            }
