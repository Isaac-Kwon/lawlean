# SPDX-License-Identifier: Apache-2.0
"""Exceptions and limits a row states about itself: a bracket or a proviso in its row label, column header or section
title ("(제36조제6항에 해당하는 경우는 제외한다)", "... 경우만 해당한다", "다만, ..."). The calculator does not pass one
over: it is settled by the facts or the row, or the answer is conditional on it."""
from __future__ import annotations

import re

RE_BRACKET = re.compile(r"\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)|\[(?:[^\[\]]|\[[^\[\]]*\])*\]|［[^［］]*］|（[^（）]*）")
_EXCEPT = r"제외(?:한다|하며|하고(?!는)|함|합니다|됨|된다)?"
_LIMIT = r"(?:한정(?:한다|하며|하고|함)?|(?<![가-힣])한(?:한다|하며|함)|만 ?해당(?:한다|하며|하고|함|된다)?)"
# what makes a bracket an exception: the verb, not the word inside a noun ("제외기간", "제외하고는")
RE_STATES = re.compile(rf"{_EXCEPT}(?=$|[\s.,;)\]］）])|{_LIMIT}(?=$|[\s.,;)\]］）])|^\s*다만")
RE_ONLY_EXCEPT = re.compile(rf"^(?P<x>.*?)(?:은|는|을|를)? ?(?:각각 )?{_EXCEPT}\.?$")
RE_ONLY_LIMIT = re.compile(rf"^(?P<x>.*?)(?:으로|로|에)? ?{_LIMIT}\.?$")
RE_SENTENCE = re.compile(r"(?<=[다요])\. +|(?<=\.) +(?=다만)")   # "... 신고. 다만, ..." after a noun too


# the markers of the levels of a row label: "가.", "가)", "1)", "(1)"
_GANADA = "가나다라마바사아자차카타파하"
_SERIES = [rf"([{_GANADA}])\. ", rf"([{_GANADA}])\) ", r"(\d{1,2})\) ", r"\((\d{1,2})\) "]


def _place(mark: str) -> int:
    return int(mark) if mark.isdigit() else _GANADA.index(mark)


def own(labels: list) -> list:
    """The labels of a row, outermost first, without the words of a sister item: a merged heading may carry the whole
    of item "가." while the row stands under "나.", and what "가." says about itself holds for no row of "나."."""
    out = [" ".join(str(x).split()) for x in labels]
    for n, label in enumerate(out):
        for series in _SERIES:
            if not (mine := re.match(series, label)):
                continue
            for above in range(n):
                for m in re.finditer(r"(?<= )" + series, out[above]):
                    if _place(m[1]) < _place(mine[1]):
                        out[above] = out[above][:m.start()].rstrip()
                        break
    return out


# one provision named with the law, article, paragraph and item it may carry
_PROVISION = re.compile(r"(?P<law>「[^」]+」|(?<![가-힣])(?:법|영|이 규칙|이 영))? ?(?:(?P<back>같은 [조항호])|"
                        r"(?P<article>제\d+조(?:의\d+)?))? ?(?P<para>제\d+항)? ?(?P<item>제\d+호(?:의\d+)?)?")
_BARE = re.compile(r"(?P<first>제\d+호(?:의\d+)?|[가-하]목)(?P<rest>(?: ?(?:및|ㆍ|,|또는) ?(?:제\d+호|[가-하]목))*)")


def _spoken(condition: str, before: str) -> str:
    """"나목" alone says nothing to a reader: the provision it belongs to, as the words before the bracket name it."""
    m = _BARE.fullmatch(condition)
    if not m:
        return condition
    law = article = para = item = ""
    for x in _PROVISION.finditer(before):
        if not (x["back"] or x["article"] or x["para"] or x["item"]):
            law = x["law"] or law
            continue
        law = x["law"] or law
        if x["article"]:
            article, para, item = x["article"], "", ""
        elif x["back"] == "같은 조":
            para = item = ""
        elif x["back"] == "같은 항":
            item = ""
        para, item = (x["para"], "") if x["para"] else (para, item)
        item = x["item"] or item
    if not article:
        return condition
    provision = f"{law} {article}{para}".strip()
    provision += m["first"] if m["first"].startswith("제") else item + m["first"]
    if m["first"].endswith("목") and not item:
        return condition
    return f"{provision}{m['rest']}에 해당하는 경우"


def clauses(text: str) -> list[dict]:
    """The exceptions written in one label: {"clause": as written, "condition": the case it is about, "applies": what
    that case has to be (True / False) for the row to apply}."""
    text = " ".join(str(text).split())
    found = [m[0][1:-1] for m in RE_BRACKET.finditer(text)]
    for sentence in RE_SENTENCE.split(RE_BRACKET.sub("", text)):
        s = sentence.strip().rstrip(".")
        if s.startswith("다만") or RE_ONLY_EXCEPT.match(s) or RE_ONLY_LIMIT.match(s):
            found.append(s)
    out = []
    for clause in found:
        body = clause.strip().rstrip(".")
        if not RE_STATES.search(body):
            continue
        body = re.sub(r"^다만,? ?", "", body)
        one = len(RE_SENTENCE.split(body)) == 1 and len(RE_STATES.findall(body)) == 1
        if one and (m := RE_ONLY_EXCEPT.match(body)) and m["x"].strip():
            out.append({"clause": clause, "condition": m["x"].strip(" ,"), "applies": False})
        elif one and (m := RE_ONLY_LIMIT.match(body)) and m["x"].strip():
            out.append({"clause": clause, "condition": m["x"].strip(" ,"), "applies": True})
        else:                                   # a proviso that says something else about some case
            out.append({"clause": clause, "condition": f"the case of the proviso \"{body}\"", "applies": False})
    for c in out:
        at = text.find(c["clause"])
        c["shown"] = _spoken(c["condition"], text[:at]) if at > 0 else c["condition"]
    return out


MOST_NAMED = 6


def _flat(text) -> str:
    return "".join(str(text).split())


def around(record: dict, rule_record: dict | None, tables: set, quotes: list) -> list[tuple[str, str]]:
    """[(where, clause)] of the exceptions written beside what an answer rests on and in no row of it: the annex title,
    the notes below the looked-up tables, and, for a number quoted from the text, the passage that holds the quote. A
    sentence the general rules were read from is left to them."""
    read = [_flat(s.get("text", "")) for s in (rule_record or {}).get("segments", [])]
    blocks = {record["tables"][n].get("block") for n in tables}
    found = [("the annex title", record.get("title") or "")]
    for key in ("notes", "other_text"):
        for entry in record.get(key) or []:
            if isinstance(entry, str):
                found.append(("a note of the annex", entry))
            elif entry.get("block") in blocks and (key == "notes" or entry.get("after_table") is not None):
                found.append(("a note below the table", entry.get("text", "")))
    if quotes:
        passages = [str(c.get("literal", "")) for tb in record.get("tables", []) for c in tb.get("cells", [])]
        passages += [str(e.get("text", "") if isinstance(e, dict) else e)
                     for key in ("notes", "other_text", "general_rules") for e in record.get(key) or []]
        wanted = [_flat(q) for q in quotes]
        found += [("the passage quoted", t) for t in passages if any(w and w in _flat(t) for w in wanted)]
    out = [(where, c["clause"]) for where, text in found for c in clauses(text)
           if not any(_flat(c["clause"]).rstrip(".") in r for r in read)]
    return list({clause: (where, clause) for where, clause in out}.values())
