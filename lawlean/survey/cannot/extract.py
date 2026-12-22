# SPDX-License-Identifier: Apache-2.0
"""HS1: every "<verb> 수 없다" form in statute text, with what it attaches to.

A hit is the word before `수` (a verb in its ㄹ-form: 할, 대항할, 받을, 될, 볼 ...) followed by `수 없` and an ending
(없다, 없으며, 없고, 없는, 없을, 없음, 없도록, 없게 ...). Per hit the module records the sentence, the attached verb
(lemma, plus the noun of a noun+하다/되다 verb), its object (을/를 phrase) and subject (은/는/이/가 phrase) found by
particles, the head condition (…경우에는, …때에는), whether the verb is passive (되/받), whether the hit stands in a
proviso (다만), and whether the sentence holds 준용. Object, subject and condition are heuristics by surface
particles: review candidates for the labelling step, not parses.
"""
from __future__ import annotations

import hashlib
import re
from typing import Iterator

# the word before `수`: a Hangul word; the check that it is an ㄹ-form happens in `lform`
RE_HIT = re.compile(r"(?<![가-힣])(?P<tok>[가-힣]+)[ ]*수[ ]+없(?P<end>[가-힣]*)")
RE_SENT_SPLIT = re.compile(r"(?<=[다음함임])\.(?:\s+|$)|\n+")
RE_COND = re.compile(r"(?:경우|때|날|기간|동안|사유가 있으면|때까지)(?:에는|에도|에|라도)?(?=[ ,])|[가-힣]+(?:으)?면(?=[ ,])")
RE_COND_STRICT = re.compile(r"(?:경우|때)(?:에는|에도)(?=[ ,])|[가-힣]*하면(?=[ ,])|[가-힣]*(?:경우|때)로서(?=[ ,])")
RE_OBJ = re.compile(r"^[가-힣「」()ㆍ·0-9a-zA-Z]*[을를](?:도|만)?$")
RE_SUBJ = re.compile(r"^[가-힣「」()ㆍ·0-9a-zA-Z]+(?:은|는|이|가)(?:도|만)?$")
NOT_SUBJ_TAIL = ("하는", "되는", "있는", "없는", "같은", "다른", "에는", "에서는", "로는", "으로는", "이는", "라는", "이라는", "이란",
                 "에서도", "으로도", "에도", "로도", "아니한", "않은", "아니하는", "않는", "한", "인", "을", "를", "다는", "이가", "에가")
NOT_OBJ_WORD = ("것을", "수를", "바를")      # grammar words, not the thing acted on
ASSERT_END = ("다", "으며", "고", "음", "으나", "거나", "더라도", "다고", "다는", "으므로", "어도", "어서", "습니다", "으니")
MODIFIER_END = ("는", "을")
RESULT_END = ("도록", "게")
NEG_WORDS = {"아니할": "아니하", "않을": "않", "못할": "못하"}
BARE_PASSIVE_SUFFIX = ("되", "받", "당하")


RIEUL_STEMS = ("알", "살", "팔", "열", "놀", "돌", "걸", "늘", "물", "풀", "울", "졸", "만들", "들", "갈", "깨", "밀", "벌", "썰", "얼", "줄", "굴")
RIEUL_ONLY = {"알", "살", "팔", "열", "놀", "돌", "걸", "늘", "물", "풀", "울", "졸", "밀", "벌", "썰", "얼", "굴"}   # stems that end in ㄹ themselves


def lform(tok: str) -> str | None:
    """Verb stem when `tok` is an ㄹ-form (할 -> 하, 될 -> 되, 대항할 -> 대항하, 받을 -> 받, 알 -> 알), else None."""
    last = tok[-1]
    code = ord(last) - 0xAC00
    if not 0 <= code < 11172:
        return None
    if last == "을" and len(tok) > 1:        # 받을 있을 없을
        return tok[:-1]
    if code % 28 == 8:                       # final ㄹ: 할 볼 될 올 ... or a stem that ends in ㄹ (알 팔 열 만들)
        if last in RIEUL_ONLY or tok.endswith("만들") or (last == "들" and len(tok) == 1):
            return tok
        return tok[:-1] + chr(ord(last) - 8)
    return None


def lemma_of(stem: str) -> tuple[str, str, str]:
    """(dictionary form, noun, suffix) of a stem: 청구하 -> (청구하다, 청구, 하다); 받 -> (받다, '', ''); 하 -> (하다, '', 하다)."""
    if stem in ("하", "되") and len(stem) == 1:
        return stem + "다", "", stem + "다"
    for suf in ("하", "되", "당하"):
        if stem.endswith(suf) and len(stem) > len(suf):
            noun = stem[: -len(suf)]
            return noun + suf + "다", noun, suf + "다"
    return stem + "다", "", ""


def end_role(end: str) -> str:
    """assertion (없다 ...), modifier (없는/없을 + noun), result (없도록/없게) or other."""
    if end in RESULT_END:
        return "result"
    if end in MODIFIER_END:
        return "modifier"
    if end in ASSERT_END or end == "":
        return "assertion"
    return "other"


def split_sentences(text: str) -> list[tuple[int, str]]:
    """(start offset, sentence) of the sentences of a unit text; a sentence ends at `다.` and at line breaks."""
    out, pos = [], 0
    for m in RE_SENT_SPLIT.finditer(text):
        seg = text[pos:m.start() + (1 if text[m.start():m.start() + 1] == "." else 0)]
        if seg.strip():
            out.append((pos + (len(seg) - len(seg.lstrip())), seg.strip()))
        pos = m.end()
    tail = text[pos:]
    if tail.strip():
        out.append((pos + (len(tail) - len(tail.lstrip())), tail.strip()))
    return out


def head_condition(sentence: str, hit_start: int) -> str:
    """The first condition clause (…경우에는, …때에는, …하면) that ends before the hit, from the sentence start; '' when none."""
    s = re.sub(r"^(?:다만|단)\s*,?\s*", "", sentence)
    shift = len(sentence) - len(s)
    for m in RE_COND_STRICT.finditer(s):
        if m.end() + shift <= hit_start:
            return s[:m.end()].strip(" ,")[:240]
        break
    return ""


def clause_words(sentence: str, hit_start: int, cond: str) -> list[str]:
    """Words of the main clause before the hit (after the head condition and after the last comma that closes a modifier)."""
    start = 0
    if cond:
        i = sentence.find(cond)
        start = (i + len(cond)) if i >= 0 else 0
    seg = sentence[start:hit_start]
    seg = re.sub(r"^(?:\s*(?:다만|단)\s*,?)", "", seg)
    return [w for w in re.split(r"[\s,]+", seg) if w]


def find_object(words: list[str]) -> str:
    for w in reversed(words):
        if RE_OBJ.match(w) and w not in NOT_OBJ_WORD:
            return w
    return ""


def find_subject(words: list[str]) -> str:
    for w in words:
        if RE_SUBJ.match(w) and not w.endswith(NOT_SUBJ_TAIL) and len(w) > 1:
            return w
    return ""


def hits_in_unit(text: str) -> Iterator[dict]:
    """Hits of one unit text, each with the fields of the packet line that need only the text."""
    if "수" not in text or "없" not in text:
        return
    sents = split_sentences(text)
    proviso_at = None
    m0 = re.search(r"(?:^|[ .,])(?:다만|단)\s*,", text)
    if m0:
        proviso_at = m0.start()
    for off, sent in sents:
        for m in RE_HIT.finditer(sent):
            tok, end = m.group("tok"), m.group("end")
            neg = NEG_WORDS.get(tok)
            stem = neg or lform(tok)
            if stem is None:
                continue
            lemma, noun, suffix = lemma_of(stem)
            # an object before 아니할/않을/못할: the verb that is negated twice sits in the word before
            hit_start = m.start()
            cond = head_condition(sent, hit_start)
            words = clause_words(sent, hit_start, cond)
            prev = words[-1] if words else ""
            attached = lemma
            double_neg = bool(neg)
            if neg and prev.endswith("지"):
                words = words[:-1]
            obj = find_object(words)
            subj = find_subject(words)
            passive = lemma.endswith(("되다", "받다", "당하다"))
            abs_start = off + hit_start
            yield {
                "sentence": sent,
                "offset": abs_start,
                "word": tok,
                "stem": stem,
                "attached": attached,
                "noun": noun,
                "suffix": suffix,
                "double_negation": double_neg,
                "form": "없" + end,
                "role": end_role(end),
                "object": obj,
                "subject": subj,
                "condition": cond,
                "passive": passive,
                "proviso": bool(re.match(r"^(?:다만|단)\s*,", sent)) or (proviso_at is not None and abs_start > proviso_at),
                "junyong": "준용" in sent,
            }


def pid_of(uid: str, offset: int) -> str:
    return "h" + hashlib.sha1(f"{uid}:{offset}".encode("utf-8")).hexdigest()[:10]
