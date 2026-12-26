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
    return out
