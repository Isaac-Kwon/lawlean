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

MODALITIES = tuple(dict.fromkeys(m for _, m in MODAL_TAILS)) + ("declarative", "amendment", "non_predicate")
# amendment: the sentence is an instruction that rewrites another text ("제3조 중 「가」를 「나」로 한다", "다음과 같이 개정한다").
# non_predicate: a last clause with no modal tail and no verb the harness can lemmatise ("제2조 생략", table rows, "...경우" fragments).
_Q = r"[「『“\"'‘][^」』”\"'’]*[」』”\"'’]"
AMEND_RX = [re.compile(p) for p in (
    _Q + r"\s*(?:을|를)\s*" + _Q + r"\s*(?:으)?로\s*(?:한다|하고|함|하며)",              # 「A」를 「B」로 한다
    r"(?:제\d+조|제\d+항|제\d+호|별표|별지|서식)[^.]{0,60}\s중\s.+(?:을|를)\s.+(?:으)?로\s*(?:한다|하고|함)",   # 제n조 중 A를 B로 한다
    r"(?:제\d+조|제\d+항|제\d+호|별표|별지|서식)[^.]{0,60}\s중\s.+(?:을|를)\s*삭제한다",
    r"다음과\s*같이\s*(?:개정|신설|변경|한다|삭제)",
    r"(?:와|과)\s*같이\s*(?:한다|개정한다|신설한다|변경한다)",
    r"(?:을|를)\s*(?:신설|삭제)한다\.?$",
    r"(?:신설|개정)한다\.?$",
)]
_AMEND_VERBS = (("삭제", "삭제하다"), ("신설", "신설하다"), ("개정", "개정하다"), ("변경", "변경하다"))


def amendment_verb(sent: str) -> str:
    for k, v in _AMEND_VERBS:
        if k in sent:
            return v
    return "대체하다"


def is_amendment(sent: str) -> bool:
    return any(rx.search(sent) for rx in AMEND_RX)


def merge_paren_splits(parts: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """The sentence splitter also cuts inside a definition parenthetical ('(이하 "청장"이라 한다. 이하 같다)'): a piece that leaves
    a '(' open is joined to the next piece, so a closing parenthesis never starts a clause."""
    out: list[tuple[int, str]] = []
    for off, s in parts:
        if out and out[-1][1].count("(") > out[-1][1].count(")"):
            out[-1] = (out[-1][0], out[-1][1] + " " + s)
        else:
            out.append((off, s))
    return out


_COND_HEAD = re.compile(r"^(?:\S+\s+){0,7}?\S*(?:경우|때|자|것|사람|날|면)(?:에는|에도|에|는|가|이|도|를|을|로|와|과|은)?(?:\s|$)")


def cond_head(clause: str) -> bool:
    """The clause opens with a 경우/때/자/것/사람 noun phrase or a conditional ending: it states a condition, the rule follows."""
    return bool(_COND_HEAD.match(clause or ""))


_RESIDUE = re.compile(r"(?:\d|까지$|부터$|이내$|이상$|이하$|여$|에$|로$|^전$|^후$|^중$|^내$|^때$|^기간$|^없$|^있$)")


def attached_quality(att: str) -> str:
    """ok / suspicious / none. Suspicious: a light verb on a time, number or particle residue ('기간 하다', '31일까지 하다', '없 하다', '이내여')."""
    if not att or att == NONE:
        return "none"
    if " " in att:
        head = att.split()[0]
        return "suspicious" if _RESIDUE.search(head) or re.search(r"[「」『』“”\"'<>\[\]]", head) else "ok"
    if att.endswith("하다") and len(att) > 2:
        return "suspicious" if _RESIDUE.search(att[:-2]) else "ok"
    return "suspicious" if _RESIDUE.search(att) and not att.endswith("다") else "ok"


_KEOT_RX = re.compile(r"(?:하|한|된|은|인|는|ㄴ|던)$")


def verb_before_keot(word: str) -> str:
    """'받은 것으로 본다' -> 받다, '동의한 것' -> 동의하다, '사망한' -> 사망하다: the group key of deeming/presumption '것' tails."""
    w = word.strip()
    if not w:
        return ""
    if w.endswith("한"):
        return w[:-1] + "하다"
    if w.endswith("된"):
        return w[:-1] + "되다"
    if w.endswith(("은", "는", "을")) and len(w) > 1:
        return w[:-1] + "다"
    if len(w) > 1 and w[-1] in "ㄴ":
        return w[:-1] + "다"
    return w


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
            if w == "것" and len(words) > 1:           # 받은 것으로 본다: the deemed act is the verb before 것
                v = verb_before_keot(words[-2])
                if v:
                    return m, v, v, "tail_keot"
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
    for off, sent in merge_paren_splits(cx.split_sentences(text)):
        if is_amendment(sent):
            v = amendment_verb(sent)
            yield {"sentence": sent, "offset": off * 100, "clause": sent, "modality": "amendment", "modality_full": "amendment", "negated": False,
                   "attached": v, "attached_source": "amendment", "attached_quality": "ok", "action": v, "noun": "", "form": sent[-12:], "role": "assertion",
                   "object": "", "subject": "", "condition": "", "passive": False, "joiner": "",
                   "proviso": bool(re.match(r"^(?:다만|단)\s*,", sent)) or (proviso_at is not None and off > proviso_at), "junyong": "준용" in sent}
            continue
        try:
            clauses = decompose(sent)
        except Exception:  # noqa: BLE001 - a sentence the splitter cannot read yields no hit
            continue
        n = len(clauses)
        seen: set[str] = set()
        is_cond = [False] * n                   # a clause before a condition head (or before another such clause) is itself a condition
        for i in range(n - 2, -1, -1):
            is_cond[i] = cond_head(clauses[i + 1]["text"]) or is_cond[i + 1]
        for i, c in enumerate(clauses):
            t = c["text"]
            if t in seen:                      # actor fan-out repeats the clause text
                continue
            seen.add(t)
            full, action, lem, source = classify(t)
            base, negated = split_modality(full)
            last = i == n - 1
            if base == "declarative" and last and source == "none":
                base, full = "non_predicate", "non_predicate"
            if base == "declarative" and not last:
                continue
            words = [w for w in re.split(r"[\s,]+", t) if w]
            body = words[:-1] if base in ("declarative", "non_predicate") else words
            joiner = ""
            if not last:                         # the connective that followed the clause in the sentence (하여, 하며, 하거나 ...)
                stem = re.sub(r"(?:한다|하다|된다|이다)?[.\s]*$", "", t)
                at = sent.find(stem) if stem else -1
                if at >= 0:
                    joiner = (sent[at + len(stem):at + len(stem) + 8].split() or [""])[0]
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
                "attached_quality": attached_quality(lem),
                "joiner": joiner,
                "role": "assertion" if last else ("condition" if is_cond[i] else "coordinated"),
                "object": cx.find_object(body),
                "subject": cx.find_subject(body),
                "condition": str(cond)[:240],
                "passive": lem.endswith(("되다", "받다", "당하다")),
                "proviso": bool(re.match(r"^(?:다만|단)\s*,", sent)) or (proviso_at is not None and off > proviso_at),
                "junyong": "준용" in sent,
            }
