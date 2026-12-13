# SPDX-License-Identifier: Apache-2.0
"""Kiwi-based clause split and particle-based role candidates for statute sentences (PLAN Q1.2).

analyze(text) → one dict per clause:
  s, c            sentence index in the unit, clause index in the sentence
  start, end      character offsets into `text` (the unit text), clause = text[start:end]
  kind            main (sentence-final) | connective (-고/-며/-거나/-아서/-ㄴ 후 …) | condition (… 경우/때/-면)
  conj            how it joins the next clause: and | or | seq | if | last
  proviso         the sentence starts with 다만
  predicate       {lemma, noun, start, end} of the clause's main verb, or None
  modality        obligation | prohibition | may | may+not | cannot | negation | deeming | presumption | declarative
  mod_shared      modality taken over from the following coordinated clause
  candidates      [{role, particle, start, head_start, end, text}], role = subject (은/는/이/가), object (을/를),
                  target (에게/에/으로/로/한테/께). Candidates, not parses: a later step chooses among them.
Text inside ( ) 「 」 “ ” is never split and yields no candidates.
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

from lawlean.corpus.slots import sentences

_OPEN, _CLOSE = "(「“[", ")」”]"
_PREDICATE_TAGS = ("VV", "VA", "VX", "XSV", "XSA", "VCN")
_NOUN_TAGS = ("NNG", "NNP", "NNB", "NR", "NP", "SN", "SL", "SH", "XSN", "XPN", "XR", "W_SERIAL")
# verbs that work as postpositions or fixed connectives: never a split point
_FIXED = ("위하", "대하", "관하", "의하", "인하", "통하", "따르", "제외", "포함", "비롯", "고려", "감안", "참작",
          "갈음", "한하", "한정", "준하", "걸치", "대신", "말미암", "대비", "응하", "관련", "기초", "근거", "이용하여", "나아가")
_SKIP_HEAD = {"경우", "때", "바", "수", "것", "후", "뒤", "다음", "시", "각", "등"}
_BOUNDARY = {"후", "뒤", "다음", "때", "경우"}       # a phrase never starts before these
_TARGET_JKB = {"에게", "에", "으로", "로", "한테", "께", "에게서"}
_MODALITY = [
    ("prohibition", re.compile(r"(아니|안)\s*(된다|되며|되고|됨|되나|되는|됩니다)")),
    ("may+not", re.compile(r"(아니|않)(할|을)\s*수\s*있")),
    ("cannot", re.compile(r"수\s*없|못\s?(한다|하며|하고|함)")),
    ("may", re.compile(r"수\s*있")),
    ("obligation", re.compile(r"(야|어야|여야)\s*(한다|하며|하고|함|하나|하되|할|된다|되며|합니다)")),
    ("negation", re.compile(r"지\s*(아니|않)")),
    ("deeming", re.compile(r"(으로|로)\s*(본다|보며|보고|보되)|간주")),
    ("presumption", re.compile(r"추정(한다|하며|하고|된다)")),
]


@lru_cache(maxsize=1)
def kiwi():
    from kiwipiepy import Kiwi
    return Kiwi()


def depths(s: str) -> list[int]:
    d, out = 0, []
    for ch in s:
        if ch in _OPEN:
            d += 1
        out.append(d)
        if ch in _CLOSE:
            d = max(0, d - 1)
    return out


def _tag(t) -> str:
    return t.tag.split("-")[0]


def _is_pred(t) -> bool:
    return _tag(t) in _PREDICATE_TAGS


def _lemma(toks, i) -> tuple[str, str, int]:
    """(lemma, noun, first token index) of the predicate at toks[i]."""
    t = toks[i]
    if _tag(t) in ("XSV", "XSA") and i and _tag(toks[i - 1]) in ("NNG", "NNP", "XR", "NNB"):
        j = i - 1
        while j and (_tag(toks[j - 1]) in ("NNG", "NNP", "XPN", "XR") or toks[j - 1].form in ("ㆍ", "·")) \
                and toks[j - 1].start + toks[j - 1].len == toks[j].start:
            j -= 1
        noun = "".join(x.form for x in toks[j:i])
        return noun + t.form + "다", noun, j
    return t.form + "다", "", i


def _main_predicate(toks, lo: int, hi: int):
    """Index of the last content predicate in toks[lo:hi] (auxiliaries, '수 있', '아니 되' are modality)."""
    for i in range(hi - 1, lo - 1, -1):
        t = toks[i]
        if not _is_pred(t) or _tag(t) == "VX":
            continue
        if t.form in ("있", "없") and i and toks[i - 1].form == "수":
            continue
        if t.form in ("되", "아니하", "않") and i and toks[i - 1].form in ("아니", "안", "지"):
            continue
        if t.form == "아니" or (t.form == "하" and i and toks[i - 1].form in ("어야", "아야")):
            continue
        return i
    return None


def _continues_as_modifier(toks, k: int) -> bool:
    """True when the next predicate after token k modifies a noun directly ('수집하거나 이용하는 개인정보')."""
    args = False
    for i in range(k + 1, len(toks)):
        t = toks[i]
        if _tag(t) in ("JKO", "JKB", "JKS"):
            args = True
        if not _is_pred(t):
            continue
        for j in range(i + 1, min(i + 4, len(toks))):
            if toks[j].tag == "ETM":
                nxt = toks[j + 1].form if j + 1 < len(toks) else ""
                return not args and nxt not in ("수", "때", "경우", "후", "뒤", "다음", "것")
            if toks[j].tag in ("EC", "EF"):
                return False
        return False
    return False


def split_points(sent: str, toks, dep: list[int]) -> list[tuple[int, str, str]]:
    """[(token index after which the clause ends, kind, conj)]"""
    pts: list[tuple[int, str, str]] = []
    n = len(toks)
    last_pred = max((i for i, t in enumerate(toks) if _is_pred(t) and not dep[t.start]), default=-1)
    i = 0
    while i < n:
        t = toks[i]
        if dep[t.start]:
            i += 1
            continue
        prev = toks[i - 1] if i else None
        nxt = toks[i + 1] if i + 1 < n else None
        # condition: … -ㄴ/는/ㄹ 경우(에는) | 때(에는)
        if t.form in ("경우", "때") and prev is not None and prev.tag == "ETM":
            j = i
            while j + 1 < n and toks[j + 1].tag in ("JKB", "JX"):
                j += 1
            if j > i or (j + 1 < n and toks[j + 1].form == ","):
                if j + 1 < n and toks[j + 1].form == ",":
                    j += 1
                if j < last_pred:
                    pts.append((j, "condition", "if"))
                i = j + 1
                continue
        # -ㄴ 후 / 뒤 / 다음
        if t.form in ("후", "뒤", "다음") and prev is not None and prev.tag == "ETM" and prev.form in ("ᆫ", "은", "ㄴ"):
            j = i
            while j + 1 < n and toks[j + 1].tag in ("JKB", "JX", "SP"):
                j += 1
            if j < last_pred:
                pts.append((j, "connective", "seq"))
            i = j + 1
            continue
        if t.tag == "EC" and prev is not None and _is_pred(prev):
            conj = None
            if t.form in ("고", "며", "으며", "면서", "으면서", "되", "으나", "지만"):
                conj = "and"
            elif t.form == "거나":
                conj = "or"
            elif t.form in ("어", "아", "어서", "아서"):
                conj = "seq"
            elif t.form in ("면", "으면", "다면"):
                conj = "if"
            if conj:
                word = sent[: t.start + t.len].split()[-1] if sent[: t.start + t.len].split() else ""
                base = _lemma(toks, i - 1)[0][:-1]
                aux = nxt is not None and (_tag(nxt) == "VX" or (nxt.form == "있" and t.form == "고"))
                fixed = base.startswith(_FIXED) or (conj == "seq" and any(word.startswith(f) for f in _FIXED))
                sika = conj == "seq" and nxt is not None and nxt.form in ("야", "서", "는")
                if not aux and not fixed and not sika and i < last_pred and not _continues_as_modifier(toks, i):
                    j = i + 1 if nxt is not None and nxt.form == "," else i
                    pts.append((j, "condition" if conj == "if" else "connective", conj))
        i += 1
    return pts


def _noun_span(sent: str, toks, k: int) -> tuple[int, int] | None:
    """(first token of the head compound, first token of the extended phrase) for the particle at toks[k]."""
    def step_back(i: int) -> int:
        """Skip one trailing parenthetical: '개인정보처리자(… 한다)는'."""
        if i >= 0 and toks[i].form == ")":
            depth = 0
            while i >= 0:
                depth += {")": 1, "(": -1}.get(toks[i].form, 0)
                i -= 1
                if not depth:
                    break
        return i

    def nounish(t) -> bool:
        return _tag(t) in _NOUN_TAGS or t.form in ("ㆍ", "·") or t.tag == "SW"

    i = step_back(k - 1)
    if i < 0 or not (nounish(toks[i]) or toks[i].form in ("」", "”")):
        return None
    if toks[i].form in ("」", "”"):
        opener = "「" if toks[i].form == "」" else "“"
        while i > 0 and toks[i].form != opener:
            i -= 1
    else:
        while i > 0 and nounish(toks[i - 1]) and toks[i - 1].form not in _BOUNDARY:
            i -= 1
    head = ext = i
    while ext > 0:
        p = toks[ext - 1]
        if p.tag == "MM":
            ext -= 1
        elif p.tag in ("JKG", "JC") or p.form in ("및", "또는") or (p.form == "," and ext > 1 and nounish(toks[ext - 2])):
            j = step_back(ext - 2)
            if j < 0 or not nounish(toks[j]):
                break
            if toks[j].form in _BOUNDARY:
                break
            while j > 0 and nounish(toks[j - 1]) and toks[j - 1].form not in _BOUNDARY:
                j -= 1
            ext = j
        else:
            break
    return head, ext


def candidates(sent: str, toks, dep: list[int], lo: int, hi: int) -> list[dict[str, Any]]:
    out = []
    for k in range(lo, hi):
        t = toks[k]
        if dep[t.start]:
            continue
        role, particle, at = None, t.form, k
        if t.tag == "JKS" and t.form in ("이", "가", "께서"):
            role = "subject"
        elif t.tag == "JKO":
            role = "object"
        elif t.tag == "JKB" and t.form in _TARGET_JKB:
            nxt = toks[k + 1].form if k + 1 < len(toks) else ""
            if nxt in ("따르", "의하", "관하", "인하", "위하"):
                continue
            role = "target"
        elif t.tag == "JX" and t.form in ("은", "는"):
            if k and toks[k - 1].tag == "JKB":
                continue                       # 에게는 / 에는: already a target candidate
            role = "subject"
        if not role:
            continue
        span = _noun_span(sent, toks, at)
        if not span:
            continue
        head, ext = span
        head_word = sent[toks[head].start: t.start]
        if head_word.strip() in _SKIP_HEAD or (head == k - 1 and toks[head].form in _SKIP_HEAD):
            continue
        end = t.start
        out.append({"role": role, "particle": particle, "start": toks[ext].start, "head_start": toks[head].start,
                    "end": end, "text": sent[toks[ext].start:end].strip()})
    return out


def modality(clause: str) -> str:
    c = re.sub(r"\([^()]*\)", "", clause)
    found = [(m.end(), -i, name) for i, (name, rx) in enumerate(_MODALITY) for m in rx.finditer(c)]
    return max(found)[2] if found else "declarative"      # the ending nearest the clause end decides


def analyze_sentence(sent: str, tokens=None) -> list[dict[str, Any]]:
    toks = tokens if tokens is not None else kiwi().tokenize(sent)
    if not toks:
        return []
    dep = depths(sent)
    bounds = []
    start = 0
    for j, kind, conj in split_points(sent, toks, dep):
        if j + 1 > start:
            bounds.append((start, j + 1, kind, conj))
            start = j + 1
    if start < len(toks):
        bounds.append((start, len(toks), "main", "last"))
    out = []
    for c, (lo, hi, kind, conj) in enumerate(bounds):
        a, b = toks[lo].start, max(t.start + t.len for t in toks[lo:hi])
        pi = _main_predicate(toks, lo, hi)
        pred = None
        if pi is not None:
            lem, noun, first = _lemma(toks, pi)
            pred = {"lemma": lem, "noun": noun, "start": toks[first].start, "end": toks[pi].start + toks[pi].len}
        out.append({"c": c, "start": a, "end": b, "text": sent[a:b], "kind": kind, "conj": conj,
                    "proviso": sent.startswith("다만"), "predicate": pred, "modality": modality(sent[a:b]),
                    "mod_shared": False, "candidates": candidates(sent, toks, dep, lo, hi)})
    # a coordinated clause without its own modality ending takes the one of the clause it is coordinated with
    for i in range(len(out) - 2, -1, -1):
        cl = out[i]
        nxt = next((x for x in out[i + 1:] if x["kind"] != "condition"), out[i + 1])
        contrast = cl["text"].rstrip(" ,").endswith(("되", "으나", "지만"))
        exempt = (nxt["predicate"] or {}).get("lemma") == "그러하다"
        if cl["modality"] == "declarative" and cl["conj"] in ("and", "or", "seq") and cl["kind"] == "connective" \
                and nxt["modality"] != "declarative" and not contrast and not exempt:
            cl["modality"], cl["mod_shared"] = nxt["modality"], True
    return out


def analyze(text: str) -> list[dict[str, Any]]:
    """All clauses of a unit text, with offsets into `text`."""
    out, pos = [], 0
    for s, sent in enumerate(sentences(text)):
        base = text.find(sent, pos)
        base = pos if base < 0 else base
        pos = base + len(sent)
        for cl in analyze_sentence(sent):
            cl["s"] = s
            for k in ("start", "end"):
                cl[k] += base
            if cl["predicate"]:
                cl["predicate"]["start"] += base
                cl["predicate"]["end"] += base
            for cand in cl["candidates"]:
                for k in ("start", "head_start", "end"):
                    cand[k] += base
            out.append(cl)
    return out
