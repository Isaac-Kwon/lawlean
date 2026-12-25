# SPDX-License-Identifier: Apache-2.0
"""Find the span of a labelled predicate occurrence in a unit text.

Label lines do not carry offsets into the text, and their clause text is rewritten (a connective ending "…하고" is shown as
"…한다."). A line is located by uid, then by its sentence, then by the ending of its clause: the last clause word must
share the stem of a sentence word and the words before it must be the same. When more than one place fits equally well the
result is ambiguous; the first one is never taken.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field

from lawlean.survey.cannot import extract as cx

MATCHED, AMBIGUOUS, UNMATCHED = "matched", "ambiguous", "unmatched"
_BRACKETS = re.compile(r"\([^()]*\)|\[[^\[\]]*\]")
_PUNCT = ".,;:"
_DOT = re.compile("[ㆍ·・]")
_LIGHT = re.compile("하|해|할|한|되|된|될|돼|받|시키|시켜|시킨")
_HEADING = re.compile(r"제\d+조(?:의\d+)?\s*\([^()]{1,60}\)\s*$")


@dataclass
class Word:
    text: str
    start: int      # offset in the string that was tokenised
    end: int


@dataclass
class Result:
    status: str
    reason: str = ""
    method: str = ""
    text: str = ""                       # the unit text of the span
    start: int = 0
    end: int = 0
    sentence: tuple[int, int] = (0, 0)
    candidates: list = field(default_factory=list)


def words(s: str) -> list[Word]:
    """Words of `s` without bracketed glosses and edge punctuation; offsets refer to `s`."""
    keep = list(range(len(s)))
    cur = s
    while True:
        m = _BRACKETS.search(cur)
        if not m:
            break
        cur = cur[:m.start()] + cur[m.end():]
        del keep[m.start():m.end()]
    out = []
    for m in re.finditer(r"\S+", cur):
        a, b = m.start(), m.end()
        while a < b and cur[a] in _PUNCT:
            a += 1
        while b > a and cur[b - 1] in _PUNCT:
            b -= 1
        if a < b:
            out.append(Word(cur[a:b], keep[a], keep[b - 1] + 1))
    return out


def _nfd(w: str) -> str:
    return unicodedata.normalize("NFD", w.replace("해", "하").replace("했", "하").replace("돼", "되").replace("됐", "되"))


def stem_of(last: str) -> str:
    """Jamo stem of the last word of a clause, i.e. without the ending the clause splitter may have rewritten."""
    n = _nfd(last)
    for tail in ("는다", "다"):
        t = _nfd(tail)
        if n.endswith(t) and len(n) > len(t):
            n = n[:-len(t)]
            if tail == "다" and n.endswith("\u11ab"):        # ㄴ다: 한다, 된다, 본다
                n = n[:-1]
            return n
    head = _nfd(last[:-1])
    return head + _nfd(last[-1])[:2]


def compound_members(word: str) -> list[tuple[int, str]]:
    """(offset in the word, verb word) of each member of a 'AㆍB하여야' compound, which the clause splitter writes out as
    'A하여야' and 'B하여야'; the word itself comes first."""
    out = [(0, word)]
    parts = _DOT.split(word)
    if len(parts) < 2:
        return out
    m = _LIGHT.search(parts[-1], 1)
    suffix = parts[-1][m.start():] if m else ""
    at = 0
    for i, part in enumerate(parts):
        if i == len(parts) - 1:
            out.append((at, part))
        elif part and suffix:
            out.append((at, part + suffix))
        at += len(part) + 1
    return out


def span_words(form: str) -> int:
    """Number of words of the predicate occurrence: the words of the modal tail, plus the verb word when the tail starts
    with a word of its own (수 있다, 아니 된다, 못한다)."""
    parts = (form or "").split()
    if not parts:
        return 1
    extra = 1 if parts[0] in ("수", "아니", "안") or parts[0].startswith("못") else 0
    return len(parts) + extra


_MAX_REPEAT = 100   # later hits of one uid and offset that a pid is looked up among


def sentence_occurrences(text: str, sentence: str) -> list[tuple[int, int]]:
    """(start, end) of `sentence` in `text` (any whitespace between words). Occurrences at a sentence boundary are preferred
    over ones inside a longer sentence."""
    parts = sentence.split()
    if not parts:
        return []
    found = [(m.start(1), m.end(1)) for m in re.finditer(r"(?=(" + r"\s+".join(map(re.escape, parts)) + r"))", text)]
    edge = [(a, b) for a, b in found if _at_boundary(text, a)]
    return edge or found


def _at_boundary(text: str, a: int) -> bool:
    before = text[:a].rstrip(" \t")
    return not before or before[-1] in ".\n" or bool(_HEADING.search(before)) or bool(re.search(r"[①-⑳]$", before))


def pid_offsets(pid: str, uid: str, text: str, occ: tuple[int, int]) -> bool:
    """True when the extraction pid (sha1 of uid:sentence_offset*100+clause_index) names this sentence occurrence."""
    return pid_repeat(pid, uid, text, occ) is not None


def pid_repeat(pid: str, uid: str, text: str, occ: tuple[int, int]) -> int | None:
    """Which hit of this uid and offset the pid names (None: not this occurrence). The first hit hashes "uid:offset"; the
    modal study hashes "uid:offset#n" for the n-th later one, and keeps 20 hex digits where 10 were already taken."""
    offs = [occ[0]]
    m = _HEADING.search(text[:occ[0]])
    if m:
        offs.append(m.start())
    for n in range(_MAX_REPEAT):
        for o in offs:
            for i in range(100):
                key = f"{uid}:{o * 100 + i}" + (f"#{n}" if n else "")
                digest = hashlib.sha1(key.encode("utf-8")).hexdigest()
                if len(pid) in (11, 21) and pid == "h" + digest[:len(pid) - 1]:
                    return n
    return None


def ending_candidates(sentence: str, clause: str, form: str, role: str) -> tuple[list[tuple[list[Word], int, int, int]], str]:
    """Places in the sentence where the predicate of `clause` can stand, best only: [(sentence words, index, score, offset in
    the word)] and a note. The verb word and the tail words before it must be the same. `role` is the extractor's:
    'assertion' marks the last clause of the sentence."""
    cw, sw = words(clause), words(sentence)
    if not cw or not sw:
        return [], "empty clause or sentence"
    stem, found = stem_of(cw[-1].text), []
    n = span_words(form)
    need = min(max(n - 1, 1), len(cw) - 1)
    for j, w in enumerate(sw):
        for at, variant in compound_members(w.text):
            vw = sw[:j] + [Word(variant, w.start, w.end)]
            if not _nfd(variant).startswith(stem):
                continue
            k = 0
            while k + 1 < len(cw) and j - k - 1 >= 0 and _same(vw[j - k - 1].text, cw[-k - 2].text):
                k += 1
            if k >= need:
                found.append((sw, j, k, at))
                break
    if not found:
        return [], "ending not found in the sentence"
    final = [c for c in found if c[1] == len(sw) - 1]
    inner = [c for c in found if c[1] != len(sw) - 1]
    if role == "assertion":
        pool = final or inner
    elif role and inner:
        if final and max(c[2] for c in final) > max(c[2] for c in inner):
            return [max(final, key=lambda c: c[2]), max(inner, key=lambda c: c[2])], "clause role and clause text point to different places"
        pool = inner
    else:
        pool = found
    best = max(c[2] for c in pool)
    return [c for c in pool if c[2] == best], ""


def _same(sentence_word: str, clause_word: str) -> bool:
    return any(v == clause_word for _, v in compound_members(sentence_word))


def locate_clause(texts: list[str], uid: str, sentence: str, clause: str, form: str, role: str, pid: str = "") -> Result:
    """Span of a clause-level label line (HS5): texts of the uid, the sentence and the rewritten clause."""
    if not texts:
        return Result(UNMATCHED, "unit not found in the pinned corpus")
    occ = [(t, o) for t in texts for o in sentence_occurrences(t, sentence)]
    if not occ:
        return Result(UNMATCHED, "sentence not found in the unit text")
    used_pid = False
    if len(occ) > 1 and pid:
        found = [(pid_repeat(pid, uid, t, o), t, o) for t, o in occ]
        named = [(t, o) for n, t, o in found if n is not None]
        repeat = next((n for n, _, _ in found if n is not None), 0)
        if 0 < repeat < len(named):      # texts that share the uid, in the order of the corpus walk
            named = [named[repeat]]
        if len(named) == 1:
            occ, used_pid = named, True
    spans, note, n = {}, "", span_words(form)
    for t, (a, b) in occ:
        cands, note = ending_candidates(t[a:b], clause, form, role)
        for sw, j, _, at in cands:
            first = max(0, j - n + 1)
            if 0 < j - first < len(words(clause)):   # the verb word stands before the last word: its member of a compound
                wanted = words(clause)[first - j - 1].text
                at = next((o for o, v in compound_members(sw[first].text) if v == wanted), 0)
            start, end = a + sw[first].start + at, a + sw[j].end
            spans[(t, start, end)] = (a, b)
    if not spans:
        return Result(UNMATCHED, note or "ending not found in the sentence")
    if len(spans) > 1:
        return Result(AMBIGUOUS, note or "the same ending fits several places", candidates=sorted({(s, e) for _, s, e in spans}))
    (t, start, end), sent = next(iter(spans.items()))
    return Result(MATCHED, method="sentence_ending+pid" if used_pid else "sentence_ending", text=t, start=start, end=end, sentence=sent)


def locate_hit(texts: list[str], sentence: str, word: str, offset: int | None) -> Result:
    """Span of a '<verb> 수 없…' label line (HS2, HS2c): the extraction offset when it agrees with the sentence and the text,
    else the only such form of that verb word in the sentence."""
    if not texts:
        return Result(UNMATCHED, "unit not found in the pinned corpus")
    occ = [(t, o) for t in texts for o in sentence_occurrences(t, sentence)]
    if not occ:
        return Result(UNMATCHED, "sentence not found in the unit text")
    spans, by_offset = {}, {}
    for t, (a, b) in occ:
        for m in cx.RE_HIT.finditer(t, a, b):
            if m.group("tok") != word:
                continue
            spans[(t, m.start(), m.end())] = (a, b)
            if m.start() == offset:
                by_offset[(t, m.start(), m.end())] = (a, b)
    pick, method = (by_offset, "extraction_offset") if by_offset else (spans, "sentence_ending")
    if not pick:
        return Result(UNMATCHED, "ending not found in the sentence")
    if len(pick) > 1:
        return Result(AMBIGUOUS, "the same ending fits several places", candidates=sorted({(s, e) for _, s, e in pick}))
    (t, start, end), sent = next(iter(pick.items()))
    return Result(MATCHED, method=method, text=t, start=start, end=end, sentence=sent)
