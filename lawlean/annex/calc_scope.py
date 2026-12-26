# SPDX-License-Identifier: Apache-2.0
"""A scope that names items of the annex ("제2호의 개별기준", "제2호다목부터 사목까지") limits the rule to the rows under them.

The place of a row is its 호 (the numbered heading of the annex it stands under) and its 목 path (the marks of its row
labels). Where the place is not shown, or the words of the scope are not fully understood, the rule is neither applied
nor dropped: the scope is left open as a condition of the answer."""
from __future__ import annotations

import re

MOKS = "가나다라마바사아자차카타파하"
SCOPED_KINDS = ("reduction", "aggravation", "replacement")

_TOKEN = re.compile(r"(?:제(?P<ho>\d+)호(?:의\d+)?)?(?P<mok>[가-하](?=목))?(?:목)?(?P<subs>(?:\d+\))*)")
_JOIN = re.compile(r"\s*(ㆍ|,|및|또는|부터|까지의|까지)\s*")
_TAIL = re.compile(r"(?:의)?\s*(?:개별\s*)?(?:기준)?(?:의)?")
_ITEM = re.compile(r"제\d+호|[%s]목|\d+\)" % MOKS)
_STARTS = re.compile(r"(?:제\d+호|[%s]목)" % MOKS)
_HEADING = re.compile(r"\s*(\d{1,2})\.\s*(?!삭제)\S")
_HEADING_WORDS = re.compile(r"기준|과태료|과징금|처분|위반|수수료|금액")
_MOK_HEADING = re.compile(r"(?:^|\s)([%s])\.\s" % MOKS)


def targets(scope: str, home: int | None) -> tuple[list, bool] | None:
    """([(호, 목 path)], understood in full); None where the scope names no item of the annex. `home` is the 호 of the
    sentence that states the rule: a 목 named without a 호 is one of its siblings."""
    text = " ".join(str(scope or "").split())
    if not _STARTS.match(text):
        return None
    if "호" not in text and "개별" not in text and not (home and home >= 2):
        return None             # "나목에 따른 과징금" among the general rules: a sibling sentence, no row of a table
    out: list = []
    ho, mok, span, at = None, None, None, 0
    while at < len(text):
        m = _TOKEN.match(text, at)
        if not m or m.end() == at or not (m["ho"] or m["mok"] or m["subs"]):
            break
        if m["ho"]:
            ho, mok = int(m["ho"]), None
        mok = m["mok"] or mok
        subs = tuple(re.findall(r"\d+\)", m["subs"]))
        # a 목 without a 호 before it: a sibling of the sentence; among the general rules it names no row of a table
        of = ho if ho is not None else home if home and home >= 2 else None
        if m["subs"] and not mok:
            break
        got = (of, (mok, *subs) if mok else ())
        if span is None:
            out.append(got)
        else:
            a_ho, a_path = span
            if a_path and len(a_path) == 1 and len(got[1]) == 1 and a_ho == of:
                out += [(of, (x,)) for x in MOKS[MOKS.index(a_path[0]):MOKS.index(got[1][0]) + 1]]
            elif not a_path and not got[1] and a_ho and of and a_ho <= of:
                out += [(x, ()) for x in range(a_ho, of + 1)]
            else:
                return [(None, ())], False          # a span that is not expanded: no row is shown to be outside
            span = None
        at = m.end()
        j = _JOIN.match(text, at)
        if not j:
            break
        at = j.end()
        if j[1] == "부터":
            span = out.pop() if out else None
    if not out:
        return None
    rest = text[at:].strip()
    if span is not None or _ITEM.search(rest):          # more items than were read
        return [(None, ())], False
    return out, bool(_TAIL.fullmatch(rest))


def headings(record: dict) -> list:
    """The 호 each table of the annex stands under (None: not shown)."""
    tables = record.get("tables", [])
    before: dict = {}
    for x in record.get("other_text") or []:
        at = x.get("after_table")
        before.setdefault(0 if at is None else at + 1, []).append(str(x.get("text") or ""))
    out, ho = [], None
    for k, tb in enumerate(tables):
        for text in (*before.get(k, []), str(tb.get("section") or "")):
            if (m := _HEADING.match(text)) and _HEADING_WORDS.search(text):
                ho = int(m[1])
        out.append(ho)
    return out


def section_mok(section: str) -> tuple | None:
    """The 목 a section heading puts its rows under: ("나",)."""
    text = re.sub(r"^\s*\d{1,2}\.\s*[^.]{0,20}?기준\s*", "", " ".join(str(section or "").split()))
    m = _MOK_HEADING.match(text)
    return (m[1],) if m else None


def _one(place: tuple, target: tuple) -> bool | None:
    (ho, path), (of, under) = place, target
    if ho is None or of is None:
        return None
    if ho != of:
        return False
    if not under:
        return True
    if path is None:
        return None
    if path[:len(under)] == under:
        return True
    return None if under[:len(path)] == path else False


def covers(scope: str, home: int | None, places: list) -> bool | None:
    """Are all looked-up rows under the items the scope names (True), none (False), or is it not shown (None)? A scope
    that names no item covers every row."""
    got = targets(scope, home)
    if got is None:
        return True
    named, understood = got
    seen = set()
    for place in places:
        each = [_one(place, t) for t in named]
        seen.add(True if True in each else None if None in each else False)
    if len(seen) != 1:
        return None
    verdict = seen.pop()
    return None if verdict and not understood else verdict


def words(scope: str) -> str:
    """The condition an open scope puts on the answer."""
    return f"the looked-up row is under \"{' '.join(str(scope).split())}\" of the annex"
