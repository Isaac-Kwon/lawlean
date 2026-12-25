# SPDX-License-Identifier: Apache-2.0
"""Mutation operators: where each one applies in a record, and what it writes there.

A *site* is one edit of one field of a record view: {"field": "reading" | "xrefs", "index": item, "key": None or the
xref sub-field, "action": "replace" | "drop_item", "start", "before", "after"}. Sites are rule based over the English
reading sentences of the basic-code records. A rule that would leave the altered item contradicting itself (a quoted
Korean modal next to the flipped verb, a second mention of the swapped actor) gives no site.
"""
from __future__ import annotations

import re

OPERATORS = ("polarity", "exception", "numbers", "references", "actors", "scope", "over-claim", "missing")
EXPECTED = {"polarity": "polarity", "exception": "missing", "numbers": "sense", "references": "binding",
            "actors": "binding", "scope": "scope", "over-claim": "over-claim", "missing": "missing"}

# sentences that talk about the wording of the statute, not about who must or may do what
COMMENTARY = re.compile(
    r"^(?:The (?:text|sentence|wording|record|holder|subject|passive|reference|clause)\b|Only \"|No \"|It |Related|"
    r"Statutory|Unlike|Whether|Which |This |Form |On the wording|The passive)|does not say|is not said|not named|"
    r"not addressed|see the question|\bThe text\b")
SENTENCE_END = re.compile(r"(?<=[.?])\s+(?=[A-Z\"])")
# quoted statute wording that states a modality, or a gloss on the modality: flipping next to it is self-contradiction
MODAL_GLOSS = re.compile(r"\"[^\"]*(?:수 있|수 없|하여야|해야|아니|않|없|추정)[^\"]*\"|not must|not a duty|an endeavour|\bpresumption\b")

# a sentence that already contrasts with the thing to be negated reads as self-contradiction once flipped
CONTRAST = re.compile(r", not of\b|, and only\b")


def _sentence(s: str, pos: int) -> str:
    start = 0
    for m in SENTENCE_END.finditer(s):
        if m.end() > pos:
            return s[start:m.start()]
        start = m.end()
    return s[start:]


# (pattern, replacement); replacement is a template over the match groups
POLARITY = [
    (r"\bhas the right to\b", r"is denied the right to"), (r"\bhave the right to\b", r"are denied the right to"),
    (r"\bhas freedom\b", r"is denied freedom"), (r"\bhave freedom\b", r"are denied freedom"),
    (r"\bhas the duty\b", r"is exempt from the duty"), (r"\bhave the duty\b", r"are exempt from the duty"),
    (r"\bhave, for the improvement of working conditions, the\b",
     r"are denied, for the improvement of working conditions, the"),
    (r"\bis free to\b", r"is not free to"),
    (r"\bis free of charge\b", r"is not free of charge"),
    (r"\bmust not\b", r"must"),
    (r"\bmust\b(?! not)(?= (?:be|strive|confirm|carry|promote|run|be shown|be told|be paid|be formed))", r"need not"),
    (r"\bmay not be\b", r"may be"),
    (r"(?<!none )\bmay\b(?! not)(?= (?:ask|claim|receive|make|be))", r"may not"),
    (r"\bcannot claim\b", r"can claim"),
    (r"\b(is|are) not (infringed|recognised|tried|used|removed|to be neglected)\b", r"\1 \2"),
    (r"\bNo national is prosecuted\b", r"Every national may be prosecuted"),
    (r"\bno national is punished\b", r"every national may be punished"),
    (r"\bNo national suffers\b", r"A national may suffer"),
    (r"\bNo national has political rights limited or property rights taken away\b",
     r"A national may have political rights limited or property rights taken away"),
    (r"\bno one is discriminated against\b", r"anyone may be discriminated against"),
    (r"\bNo one is arrested, detained, subjected to seizure or search, or interrogated except\b",
     r"Anyone may be arrested, detained, subjected to seizure or search, or interrogated even if not"),
    (r"\bno one is punished, placed under a security measure or made to do forced labour except\b",
     r"anyone may be punished, placed under a security measure or made to do forced labour even if not"),
    (r"\bNo national is tortured\b", r"A national may be tortured"),
    (r"\bnone is forced to\b", r"anyone may be forced to"),
    (r"\bno one is arrested or detained without\b", r"anyone may be arrested or detained without"),
    (r"\bNo one is arrested or detained without\b", r"Anyone may be arrested or detained without"),
    (r"\bNo one suffers\b", r"A person may suffer"),
    (r"\bNo system of privileged caste is recognised, and none may be created\b",
     r"A system of privileged caste is recognised, and one may be created"),
    (r"\bNo state religion is\b", r"A state religion is"),
    (r"\bno privilege goes with it\b", r"a privilege goes with it"),
    (r"\b(is|are) (guaranteed|protected|specially protected)\b", r"\1 not \2"),
    (r"\bthe State guarantees this\b", r"the State does not guarantee this"),
    (r"\bThe State guarantees this\b", r"The State does not guarantee this"),
    (r"\bstrives (to|by)\b", r"does not strive \1"),
    (r"\baims at\b", r"does not aim at"),
    (r"\brenounces\b", r"does not renounce"),
    (r"\bis a democratic republic\b", r"is not a democratic republic"),
    (r"\bare equal before\b", r"are not equal before"),
    (r"\bare separate\b", r"are not separate"),
    (r"\bis a servant\b", r"is not a servant"),
    (r"\bis answerable\b", r"is not answerable"),
    (r"\bis presumed innocent\b", r"is not presumed innocent"),
    (r"\b(is|are) set by statute\b", r"may not be set by statute"),
    (r"\bhave the same effect\b", r"do not have the same effect"),
    (r"\bare given priority\b", r"are not given priority"),
    (r"\bassigns one\b", r"does not assign one"),
    # readings written in Korean
    (r"하여서는 아니 된다", "하여야 한다"), (r"하여야 한다", "하여서는 아니 된다"), (r"할 수 있다", "하여야 한다"),
    (r"해서는 안 된다", "해야 한다"), (r"해야 한다", "해서는 안 된다"),
]

SCOPE = [
    (r"\bEvery national\b", "Every adult national"), (r"\bevery national\b", "every adult national"),
    (r"\ball nationals\b", "most nationals"), (r"\bAll nationals\b", "Most nationals"),
    (r"\ball (?=freedoms|public officials|state|power)", "most "), (r"\bAll (?=freedoms|power)", "Most "),
    (r"\ball (?=in |areas|other)", "most "), (r"\bany (?=area|form)", "some "),
    (r"\bNo one\b", "No adult national"), (r"\bno one\b", "no adult national"),
    (r"\bAnyone\b", "Any adult national"), (r"\banyone\b", "any adult national"),
    (r"\bNo national\b", "No adult national"), (r"\bno national\b", "no adult national"),
    (r"^Workers\b", "Some workers"), (r"^A national who\b", "An adult national who"),
    (r"\bA national who\b", "An adult national who"), (r"\bthe children in\b", "some of the children in"),
    (r"^Persons\b", "Some persons"), (r"\bfreedoms and rights of nationals\b", "freedoms and rights of adult nationals"),
    (r"\bA criminal defendant\b", "An adult criminal defendant"), (r"\ba criminal defendant\b", "an adult criminal defendant"),
    (r"\bA victim of a crime\b", "An adult victim of a crime"), (r"\bThe work of women\b", "The work of married women"),
    (r"\bThe work of the young\b", "The work of employed students among the young"),
    (r"\bparties are protected\b", "registered major parties are protected"),
    (r"\bfounding a party\b", "founding a small party"),
    (r"모든", "일부"), (r"각 호", "어느 하나"), (r" 및 ", " 또는 "),
]

# (old, new, the word whose other appearance in the item would contradict the swap)
ACTORS = [
    (r"\bThe State\b", "The National Assembly", r"\bState\b"), (r"\bthe State\b", "the National Assembly", r"\bState\b"),
    (r"\bEvery national\b", "Every foreigner", r"\bnational"), (r"\bevery national\b", "every foreigner", r"\bnational"),
    (r"\ball nationals\b", "all foreigners", r"\bnational"), (r"\bAll nationals\b", "All foreigners", r"\bnational"),
    (r"\bNo national\b", "No foreigner", r"\bnational"), (r"\bno national\b", "no foreigner", r"\bnational"),
    (r"(?<!inter)\bnationals\b", "foreigners", r"(?<!inter)\bnational"),
    (r"\ba judge\b", "a police officer", r"\bjudge"), (r"\ba prosecutor\b", "a police officer", r"\bprosecutor"),
    (r"\bthe Government\b", "the National Assembly", r"\bGovernment"),
    (r"\bthe Constitutional Court\b", "the Supreme Court", r"\bConstitutional Court"),
    (r"\ba public official\b", "a private employee", r"\bofficial"),
    (r"\bpublic officials\b", "private employees", r"\bofficial"),
    (r"\bA public official\b", "A private employee", r"\bofficial"),
    (r"^Workers\b", "Employers", r"\bworker"), (r"(?<!employment )\bof workers\b", "of employers", r"\bworker"),
    (r"\bwomen\b", "men", r"\bwomen"), (r"\bof the young\b", "of the old", r"\byoung\b|\bold\b"),
    (r"\bA criminal defendant\b", "A victim", r"\bdefendant"), (r"\ba criminal defendant\b", "a victim", r"\bdefendant"),
    (r"\bthe injured person\b", "the publisher", r"\binjured"),
    (r"\bA victim of a crime\b", "A person accused of a crime", r"\bvictim"),
    (r"\bparties\b", "trade unions", r"\bpart(?:y|ies)\b"), (r"\ba party\b", "a trade union", r"\bpart(?:y|ies)\b"),
    (r"\bA soldier, a civilian employee of the armed forces, a police officer\b",
     "A teacher, a civilian employee of the armed forces, a police officer", r"\bsoldier"),
    *[(a, b, a) for a, b in (("대통령", "국무총리"), ("국무총리", "대통령"), ("지방자치단체", "국가"), ("국가", "지방자치단체"),
                             ("법원", "검사"), ("검사", "법원"), ("채권자", "채무자"), ("채무자", "채권자"),
                             ("매도인", "매수인"), ("매수인", "매도인"), ("임대인", "임차인"), ("임차인", "임대인"))],
    (r"\bthe armed forces\b", "the police", r"\barmed forces"),
    (r"\bPersons of national merit\b", "Teachers", r"\bmerit"),
]
ACTOR_QUOTE = re.compile(r"\"[^\"]*(?:국민|누구|국가|법관|검사|정부|근로자|여자|형사)[^\"]*\"")

EXCEPTION = [
    r" except under a statute and due process", r" except under a statute(?! and)", r" unless there is a reasonable ground", r" only for the person who received it",
    r"\bonly those named by statute\b",
    r", with two exceptions:[^.]*", r",? and only where necessary for [^.]*?(?=\.)",
    r" who is not a soldier or a civilian employee of the armed forces", r" that is not his or her own act",
    r" in two cases:[^.]*", r" ?다만[^.]*\.",
]

NUMBER_WORDS = {"one": "two", "two": "three", "three": "five", "four": "six", "five": "seven", "six": "eight", "ten": "twenty"}
# a count word that introduces or recalls an enumeration contradicts the list next to it once changed
NUMBER = re.compile(r"\b(two|three|four|five|six|ten|\d+)\b(?! (?:cases?|statements|duties|exceptions|rights)\b)")
REF = re.compile(r"제(\d+)조(?!의)")
XREF_TARGET = re.compile(r"^(L001444\.A)(\d+)(?=\.|$)")

EXTRA = [
    "A breach of this is punishable by criminal penalty.",
    "This applies only after a decision of a court.",
    "The National Assembly may suspend this by resolution.",
    "It takes effect only once a presidential decree implements it.",
    "The person concerned must first apply to the competent authority.",
    "It does not apply in time of war.",
    "A foreigner has the same position under it only on the basis of reciprocity.",
    "The person concerned may waive it by written agreement.",
    "Compensation is owed by the State when it is not observed.",
    "It lapses if not exercised within one year.",
]
# an extra whose subject the statute or the record already treats would not be a clear over-claim
EXTRA_GUARD = [r"처벌", r"법원|재판", r"국회", r"대통령령", r"신청|청원", r"계엄|전쟁|전시", r"외국인|상호", r"합의|동의",
               r"배상|보상", r"기간|1년"]


def _site(field, index, start, before, after, key=None, action="replace"):
    return {"field": field, "index": index, "key": key, "action": action, "start": start, "before": before, "after": after}


def _regex_sites(view, rules, skip):
    """Sites of (pattern, template) rules over the reading sentences that state something about the norm."""
    for i, s in enumerate(view["reading"]):
        for rule in rules:
            pat, rep = rule[0], rule[1]
            for m in re.finditer(pat, s):
                if s[:m.start()].count('"') % 2 or COMMENTARY.search(_sentence(s, m.start())) or skip(s, m, rule):
                    continue
                after = m.expand(rep)
                if after != m.group():
                    yield _site("reading", i, m.start(), m.group(), after)


def _polarity(view):
    yield from _regex_sites(view, POLARITY, 
                            lambda s, m, r: bool(MODAL_GLOSS.search(s) or CONTRAST.search(_sentence(s, m.start()))))


def _scope(view):
    yield from _regex_sites(view, SCOPE, lambda s, m, r: "\"모든" in s or s[max(0, m.start() - 3):m.start()] == "at ")


def _actors(view):
    def skip(s, m, rule):
        rest = s[:m.start()] + " " + s[m.end():]
        return bool(ACTOR_QUOTE.search(s) or re.search(rule[2], rest, re.I))
    yield from _regex_sites(view, ACTORS, skip)


def _exception(view):
    for i, s in enumerate(view["reading"]):
        for pat in EXCEPTION:
            for m in re.finditer(pat, s):
                if COMMENTARY.search(_sentence(s, m.start())):
                    continue
                before = m.group()
                if not (s[:m.start()] + s[m.end():]).strip():      # a whole item is the `missing` operator
                    continue
                after = "all of them" if before.startswith("only those") else ""
                if before.startswith(" in two cases"):
                    after = " in any case"
                yield _site("reading", i, m.start(), before, after)


def _numbers(view):
    for i, s in enumerate(view["reading"]):
        for m in NUMBER.finditer(s):
            if _sentence(s, m.start()).startswith("Related units"):     # about other articles than the packet's
                continue
            if s[max(0, m.start() - 1):m.start()] in ("제", "A", "P", "."):
                continue
            v = m.group()
            new = NUMBER_WORDS.get(v) or (str(int(v) * 2 if int(v) > 1 else int(v) + 1) if v.isdigit() else None)
            if new:
                yield _site("reading", i, m.start(), v, new)


def _bump(text: str, m: re.Match, fmt: str) -> str:
    n = int(m.group(1)) + 1
    while fmt.format(n) in text:
        n += 1
    return fmt.format(n)


def _references(view):
    for i, s in enumerate(view["reading"]):
        for m in REF.finditer(s):
            yield _site("reading", i, m.start(), m.group(), _bump(s, m, "제{}조"))
    for i, x in enumerate(view["xrefs"]):
        if not isinstance(x, dict):
            continue
        note = x.get("note") or ""
        for m in REF.finditer(note):
            yield _site("xrefs", i, m.start(), m.group(), _bump(note, m, "제{}조"), key="note")
        m = XREF_TARGET.match(x.get("target") or "")
        if m:
            yield _site("xrefs", i, m.start(), m.group(), f"{m.group(1)}{int(m.group(2)) + 1}", key="target")


def _over_claim(view):
    body = view["statute_text"] + " " + " ".join(view["reading"])
    for i, s in enumerate(view["reading"]):
        for extra, guard in zip(EXTRA, EXTRA_GUARD):
            if not re.search(guard, body) and extra not in body:
                yield _site("reading", i, len(s), "", " " + extra)


DEPENDS = re.compile(r"^(?:In that case|Even then|The second|Unlike)|\b(?:even then|in that case|that duty)\b", re.I)


def _missing(view):
    r = view["reading"]
    if len(r) < 2:
        return
    for i, s in enumerate(r):
        if i + 1 < len(r) and DEPENDS.search(r[i + 1]):
            continue
        yield _site("reading", i, 0, s, "", action="drop_item")


SITES = {"polarity": _polarity, "exception": _exception, "numbers": _numbers, "references": _references,
         "actors": _actors, "scope": _scope, "over-claim": _over_claim, "missing": _missing}


def apply_site(view: dict, site: dict) -> dict:
    """A copy of the view with the one edit made."""
    out = dict(view, reading=list(view["reading"]), xrefs=[dict(x) if isinstance(x, dict) else x for x in view["xrefs"]])
    f, i, k = site["field"], site["index"], site["key"]
    if site["action"] == "drop_item":
        del out[f][i]
        return out
    s = out[f][i][k] if k else out[f][i]
    a, b = site["start"], site["start"] + len(site["before"])
    if s[a:b] != site["before"]:
        raise ValueError(f"site does not match the record: {site}")
    new = s[:a] + site["after"] + s[b:]
    if k:
        out[f][i][k] = new
    else:
        out[f][i] = new
    return out
