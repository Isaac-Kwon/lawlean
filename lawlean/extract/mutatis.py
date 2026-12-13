# SPDX-License-Identifier: Apache-2.0
"""준용 records: the provisions applied by analogy and the quoted substitution pairs."""
from __future__ import annotations

import re

from lawlean.corpus.slots import sentences

from . import refchain

RULE = "mutatis/1"
# "준용하고 있는" describes another provision's 준용
VERB = re.compile(r"준용(?:한다|하며|하고(?!\s*있)|하되|된다|되며|하여(?!\s*(?:오|온)))")
TOPIC = re.compile(r"(?:관하여는|대하여는|관해서는|대해서는|관하여도|대하여도|경우에는|경우에도|때에는|에는)\s*,?")
INVERTED = re.compile(r"(?:(?:의\s*)?규정은|(?:은|는)(?=[^,]{0,60}이를\s*준용))")
QUOTE = re.compile(r"[“\"]([^“”\"]{1,120})[”\"]")
_LIST = r"((?:§\d+§(?:\s*(?:및|,|ㆍ|과|와|또는|이나)\s*)?)+)"
PAIRS = re.compile(_LIST + r"\s*(?:은|는)\s*(?:각각\s*)?" + _LIST + r"\s*(?:으로|로)")


def substitutions(text: str) -> tuple[list[list[str]], bool]:
    """([[from, to]], every replaced "…" of the text was paired)."""
    quotes: list[str] = []

    def hold(m):
        quotes.append(m.group(1))
        return f"§{len(quotes) - 1}§"

    marked = QUOTE.sub(hold, text)
    out, ok, used = [], True, set()
    for m in PAIRS.finditer(marked):
        a = [int(x) for x in re.findall(r"§(\d+)§", m.group(1))]
        b = [int(x) for x in re.findall(r"§(\d+)§", m.group(2))]
        used |= set(a) | set(b)
        if len(a) == len(b):
            out += [[quotes[i], quotes[j]] for i, j in zip(a, b)]
        elif len(b) == 1:
            out += [[quotes[i], quotes[b[0]]] for i in a]
        else:
            ok = False
    # a replaced word left over in a substitution passage
    if "이 경우" in marked and any(re.search(rf"§{i}§\s*(?:은|는|을|를)", marked)
                                for i in range(len(quotes)) if i not in used):
        ok = False
    return out, ok


def extract(art, live_articles=None) -> list[dict]:
    out = []
    for u in art.live():
        ss = sentences(u.text)
        for n, s in enumerate(ss):
            if not VERB.search(s):
                continue
            plain, refs = art.refs(s, u)
            verb = VERB.search(plain)
            if not verb:
                continue
            passage = [s]
            for t in ss[n + 1:]:            # the "이 경우 …" sentences that follow read the substitutions
                if not t.startswith("이 경우") or VERB.search(t):
                    break
                passage.append(t)
            subs, subs_ok = substitutions(" ".join(passage))
            before = [i for i, x in enumerate(refs) if x[1] <= verb.start()]
            topics = list(TOPIC.finditer(plain[:verb.start()]))
            scope = plain[:topics[-1].end()].strip() if topics else ""
            found, why = [], None
            # "제3조의 규정은 제1항의 경우에 이를 준용한다": what applies is the topic, not the last citation
            inverted = INVERTED.search(plain[:verb.start()])
            if inverted:
                before = [i for i in before if refs[i][1] <= inverted.start()]
                topics, scope = [], plain[inverted.end():verb.start()].strip()
            if before:
                last = before[-1]
                run = refchain.chain(plain, refs, last)
                if topics:          # a citation before the topic marker names what the rule is about, not what applies
                    run = [x for x in run if x[0] >= topics[-1].end()]
                if run:
                    found = refchain.targets(art, plain, run, live_articles)
                    gap = plain[run[-1][1]:verb.start()]
                    if inverted:
                        gap = plain[run[-1][1]:inverted.start()]
                    if len(gap) > 80 or re.search(r"(?:에\s*따[른라]|하는|되는|하며|하고,)\s|제\d+조", gap):
                        why = "target_not_next_to_verb"
            if not found:
                why = "no_target_reference"
            elif any(t["uid"] is None for t in found):
                why = why or "cited_law_unresolved"
            if not subs_ok:
                why = why or "substitutions_not_paired"
            partial = bool(re.search(r"\([^()]*제외[^()]*\)|제외하고|만\s*준용|중\s[^.]{0,60}준용|한정하여", s))
            out.append({"type": "mutatis", "by": "rule", "rule": RULE, "law": art.law, "article": art.uid,
                        "unit": u.uid, "sentence": s, "scope": scope, "targets": found, "substitutions": subs,
                        "partial": partial, "status": "undecided" if why else "decided", "why": why})
    return out
