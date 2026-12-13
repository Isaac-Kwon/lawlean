# SPDX-License-Identifier: Apache-2.0
"""Where in the statute text each symbol and text field of a sym record comes from (export.md §5, `sym.align`).

Rules only, no model call. A symbol is looked for where the item that uses it can have taken it from: the clause
of its slot, then the rest of that sentence with the sentences that belong to it (다만, 이 경우), then the units
below the item and the symbol's own source unit. What no rule finds is left out; nothing is guessed.

How a span was found (`via`), strongest first:
    phrase     the vocabulary quotes these words
    name       one word is the name (a particle may follow)
    compound   consecutive words spell the name ("개선을 권고" for 개선권고)
    inflected  the same after dropping the name's verbal ending ("동의를 받은" for 동의받음)
    parts      the name cut into pieces of two syllables or more, in order, at most two words between them
    gloss      three or more consecutive words that the explanation has in the same order, holding half of the
               name's letters
"""
from __future__ import annotations

import re
from functools import lru_cache

from lawlean.corpus.slots import sentences
from lawlean.lean.symir import SymError, tokenize

_TOKEN = re.compile(r"[0-9A-Za-z가-힣]+")
_PARTICLE = (r"(?:은|는|이|가|을|를|의|에|에게|에서|에게서|께|으로|로|와|과|도|만|란|이란|인|마다|부터|까지|별|및"
             r"|에는|에도|에의|에서의|으로서|로서|으로써|로써|으로의|로의|와의|과의)")
_VERB = r"(?:하|한|할|함|해|했|되|된|될|됨|돼|됐|받|시키|시킨|시킬|시켜|당하)[가-힣]{0,6}"
_ADNOMINAL = r"(?:은|는|을|았|었|아|어|지|게|고|기|음|으며|으면|으려|거나)[가-힣]{0,5}"
ENDING = re.compile(rf"(?:{_PARTICLE}{{0,2}}|{_VERB}|{_ADNOMINAL})\Z")
_PARTICLES = re.compile(rf"(?:{_PARTICLE}{{0,2}})\Z")
_TRIM = re.compile(r"(?:하다|한다|하기|하여|되다|함|됨|하는|한|된)\Z|(?<=[받있없얻같])음\Z")
_STEM_TAIL = re.compile(rf"(?:{_PARTICLE}|하여야|하여|하는|하고|하며|하거나|한다|한|할|함|해야|해|되는|되어|된|될|됨)\Z")
_JOINERS = re.compile(r"[\s·ㆍ‧,]*\Z")
FIELDS = {"norms": ("subject", "cond", "act", "exempt", "alt"),
          "sanctions": ("subject", "trigger"),
          "deemings": ("who",)}


@lru_cache(maxsize=65536)
def _names(formula: str) -> tuple[str, ...]:
    try:
        return tuple(tokenize(formula))
    except SymError:
        return ()


def spelled(name: str) -> str:
    """The symbol's name as the letters it would be written with."""
    return "".join(_TOKEN.findall(re.sub(r"/\d+\Z", "", name)))


class Text:
    """One unit's text cut into words."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.words = [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(text)]

    def within(self, a: int, b: int) -> list[tuple[str, int, int]]:
        return [w for w in self.words if w[1] >= a and w[2] <= b]


def _compose(text: Text, words: list, name: str, particles_only: bool) -> list[tuple[int, int, int]]:
    """(start, end, words used) where consecutive words spell `name`, each but the last whole but for its ending."""
    rule = _PARTICLES if particles_only else ENDING
    out = []

    def step(i: int, at: int, start: int, n: int):
        word, a, _ = words[i]
        rest = name[at:]
        if word.startswith(rest) and rule.match(word[len(rest):]):
            return start, a + len(rest), n
        for k in range(min(len(word), len(rest) - 1), 0, -1):
            if (word.startswith(rest[:k]) and ENDING.match(word[k:]) and i + 1 < len(words)
                    and _JOINERS.match(text.text[words[i][2]:words[i + 1][1]])):
                found = step(i + 1, at + k, start, n + 1)
                if found:
                    return found
        return None

    last = -1
    for i, (word, a, _) in enumerate(words):
        if a < last or word[0] != name[0]:
            continue
        found = step(i, 0, a, 1)
        if found:
            out.append(found)
            last = found[1]
    return out


def exact(text: Text, region: tuple[int, int], name: str, phrase: str) -> list[tuple[int, int, str]]:
    """Occurrences by the strongest rule that finds any: phrase, name / compound, inflected."""
    a, b = region
    if phrase:
        squeezed = [(c, i) for i, c in enumerate(text.text[a:b], a) if not c.isspace()]
        hay, needle = "".join(c for c, _ in squeezed), "".join(phrase.split())
        at = hay.find(needle) if len(needle) > 1 else -1
        if at >= 0:
            return [(squeezed[at][1], squeezed[at + len(needle) - 1][1] + 1, "phrase")]
    letters = spelled(name)
    if not letters:
        return []
    words = text.within(a, b)
    found = _compose(text, words, letters, particles_only=len(letters) < 2)
    if found:
        return [(x, y, "name" if n == 1 else "compound") for x, y, n in found]
    core = _TRIM.sub("", letters)
    if core != letters and len(core) >= 2:
        return [(x, y, "inflected") for x, y, _ in _compose(text, words, core, particles_only=False)]
    return []


def _cuts(name: str):
    """The ways to cut `name` into pieces of two syllables or more, at least two pieces."""
    for k in range(2, len(name) - 1):
        yield [name[:k], name[k:]]
        for rest in _cuts(name[k:]):
            yield [name[:k], *rest]


def parts(text: Text, region: tuple[int, int], name: str) -> list[tuple[int, int, str]]:
    letters = spelled(name)
    letters = _TRIM.sub("", letters) or letters
    if not 4 <= len(letters) <= 24:
        return []
    words = text.within(*region)
    best = None
    for pieces in _cuts(letters):
        for i, (word, a, _) in enumerate(words):
            if not (word.startswith(pieces[0]) and ENDING.match(word[len(pieces[0]):])):
                continue
            j, end, k = i, a + len(pieces[0]), 1
            while k < len(pieces):
                for m in range(j + 1, min(j + 4, len(words))):
                    w, at, _ = words[m]
                    if (w.startswith(pieces[k]) and ENDING.match(w[len(pieces[k]):])
                            and "." not in text.text[words[j][2]:at]):
                        j, end, k = m, at + len(pieces[k]), k + 1
                        break
                else:
                    break
            if k == len(pieces) and (best is None or (end - a, a) < (best[1] - best[0], best[0])):
                best = (a, end)
    return [(*best, "parts")] if best else []


@lru_cache(maxsize=65536)
def _stems(gloss: str) -> tuple[str, ...]:
    return tuple(_stem(w) for w in _TOKEN.findall(gloss))


@lru_cache(maxsize=65536)
def _stem(word: str) -> str:
    cut = _STEM_TAIL.sub("", word)
    return cut if cut else word


def gloss(text: Text, region: tuple[int, int], name: str, explanation: str) -> list[tuple[int, int, str]]:
    said = _stems(explanation)
    words = text.within(*region)
    if len(said) < 3 or len(words) < 3:
        return []
    mine = [_stem(w[0]) for w in words]
    at: dict[str, list[int]] = {}
    for j, s in enumerate(said):
        at.setdefault(s, []).append(j)
    letters, best = spelled(name), None
    for i, s in enumerate(mine):
        for j in at.get(s, ()):
            n = 1
            while i + n < len(mine) and j + n < len(said) and mine[i + n] == said[j + n]:
                n += 1
            if n >= 3 and (best is None or n > best[1]) and \
                    2 * sum(len(x) for x in set(mine[i:i + n]) if len(x) > 1 and x in letters) >= len(letters):
                best = (i, n)
    if not best:
        return []
    i, n = best
    return [(words[i][1], words[i + n - 1][1] + len(mine[i + n - 1]), "gloss")]


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    out, pos = [], 0
    for s in sentences(text):
        at = text.find(s, pos)
        if at >= 0:
            out.append((at, at + len(s)))
            pos = at + len(s)
    return out


def _sentence_with_followers(text: str, span: tuple[int, int]) -> tuple[int, int]:
    sents = _sentence_spans(text)
    for i, (a, b) in enumerate(sents):
        if a <= span[0] < b:
            while i + 1 < len(sents) and text.startswith(("다만", "이 경우"), sents[i + 1][0]):
                i += 1
                b = sents[i][1]
            return a, b
    return 0, len(text)


def _below(texts: dict[str, str], uid: str) -> list[str]:
    return [u for u in texts if u.startswith(uid + ".")]


def align(record: dict, texts: dict[str, str], vocab: dict[str, dict]) -> list[list]:
    """[unit, start, end, symbol name, via, uses] rows, sorted. `uses` are "<item id>.<field>"; a row of a text
    field (tgt, obj) has an empty name. `texts` holds the units of the record's article."""
    cache = {u: Text(t) for u, t in texts.items() if t}
    slots = {s["slot"]: s for s in record["slots"]}
    rows: dict[tuple, set] = {}
    located: set[str] = set()

    def regions(src: str, slot: dict | None):
        unit = slot["unit"] if slot and slot["unit"] in cache else src
        tiers = []
        if unit in cache:
            whole = (0, len(cache[unit].text))
            if slot and slot.get("span"):
                span = tuple(slot["span"])
                tiers += [[(unit, span)], [(unit, _sentence_with_followers(cache[unit].text, span))]]
            else:
                tiers.append([(unit, whole)])
        below = [(u, (0, len(cache[u].text))) for u in _below(texts, unit) if u in cache]
        return tiers + ([below] if below else [])

    def find(tiers, name: str, symbol: dict) -> list[tuple[str, int, int, str]]:
        phrase = symbol.get("phrase") or ""
        for rule in (lambda t, r: exact(t, r, name, phrase), lambda t, r: parts(t, r, name),
                     lambda t, r: gloss(t, r, name, symbol.get("gloss") or "")):
            for tier in tiers:
                found = [(u, a, b, via) for u, r in tier for a, b, via in rule(cache[u], r)]
                if found:
                    return found
        return []

    def add(found, name: str, use: str | None) -> None:
        for unit, a, b, via in found:
            uses = rows.setdefault((unit, a, b, name, via), set())
            if use:
                uses.add(use)

    def formulas(kind: str, item: dict):
        for f in FIELDS[kind]:
            yield f, item.get(f)
        if kind == "sanctions":
            for c in item.get("cap") or []:
                yield "cap", c.get("when")
                yield "cap", c.get("of")
        if kind == "deemings":
            yield "as", item.get("as")

    for kind in FIELDS:
        for item in record[kind]:
            src = str(item.get("src") or "")
            tiers = regions(src, slots.get(item.get("slot")) if kind == "norms" else None)
            done: dict[str, list] = {}
            for field, formula in formulas(kind, item):
                if not isinstance(formula, str):
                    continue
                for name in dict.fromkeys(_names(formula)):
                    symbol = vocab.get(name)
                    if not symbol:
                        continue
                    if name not in done:
                        own = symbol.get("src") or ""
                        extra = [[(own, (0, len(cache[own].text)))]] if own in cache else []
                        done[name] = find(tiers + extra, name, symbol)
                    if done[name]:
                        located.add(name)
                        add(done[name], name, f"{item.get('id')}.{field}")
            for field in ("tgt", "obj"):
                value = item.get(field)
                if isinstance(value, str) and value:
                    for tier in tiers:
                        found = [(u, a, b, via) for u, r in tier for a, b, via in exact(cache[u], r, value, "")]
                        if found:
                            add(found, "", f"{item.get('id')}.{field}")
                            break
    # symbols this article declares that no item here places: looked for in their own unit
    for name, symbol in vocab.items():
        own = symbol.get("src") or ""
        if own in cache and name not in located:
            add(find([[(own, (0, len(cache[own].text)))]], name, symbol), name, None)
    return [[u, a, b, name, via, sorted(uses)] for (u, a, b, name, via), uses in sorted(rows.items())]
