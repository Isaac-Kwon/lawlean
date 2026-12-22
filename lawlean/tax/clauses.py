# SPDX-License-Identifier: Apache-2.0
"""TX11: clause-level rules of the tax chain. They narrow a statute sentence to the part that computes an amount.

  mask_parens       blank out parentheticals and brackets (aside from `(이하 "X"이라 한다)` definitions), so amounts named
                    in an aside are not operands of the computing clause.
  sum_clauses       `A, B 및 C의 합계액(이하 "X"이라 한다)에서 …`: the sum is its own step that defines X; the rest of the
                    sentence then computes from X, not from A, B and C.
  operand_window    for a plain minus / plus sentence only the minuend, written just before the operation phrase, and the
                    amounts inside the phrase are operands.
  pay_result        `…에서 …을 공제한 금액을 … 납부하여야 한다`: the difference is the amount to pay.
  list_clause       `다음 각 호의 세액을 공제하여 납부한다` with the items below the paragraph.
  cited_definition  `제N조에 따른 <amount>` / `제N호에 따라 계산한 <amount>`: the cited unit is where the amount comes from.
  credit_from_tax   in a credit or reduction article, `… 산출세액에서 공제한다/감면한다`.
Rule-based only; every rule is tested on a short excerpt in tests/tax/test_tax_clauses.py.
"""
from __future__ import annotations

import re

OPEN, CLOSE = "([", ")]"
_KEEP = re.compile(r"^.?\s*이하")
DEF_PAREN = re.compile(r"\(이하\s*(?:[^()\"“]{0,20}?)[\"“]([^\"”]{1,30})[\"”]\s*(?:이?라|라고)\s*(?:한다|함)\)")
SUM_BEFORE = re.compile(r"(?:합계액|합계금액|합산액|합산한\s*금액|합한\s*금액)\s*$")
_PARTICLE = re.compile(r"^\s*(?:은|는)\s*")


def mask_parens(s: str) -> str:
    """Same length as `s`; asides in ( ) and [ ] become spaces. Groups that open with `이하` (definitions) stay."""
    out = list(s)
    i, n = 0, len(s)
    while i < n:
        if s[i] in OPEN:
            depth, j = 0, i
            while j < n:
                if s[j] in OPEN:
                    depth += 1
                elif s[j] in CLOSE:
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if j >= n:
                break
            if not _KEEP.match(s[i + 1:i + 5]):
                for k in range(i, j + 1):
                    out[k] = " "
                i = j + 1
                continue
        i += 1
    return "".join(out)


def sum_clauses(sent: str, mention_fn) -> tuple[list[dict], str]:
    """Split `A, B 및 C의 합계액(이하 "X"이라 한다)` out of a sentence.

    `mention_fn(text) -> [{"node", "surface", "pos", "end", "weak"}]`. Returns the sum clauses
    ({"result", "operands", "text"}) and the sentence with each clause replaced by the surface of its result."""
    clauses, out, last, prev_end = [], [], 0, 0
    for m in DEF_PAREN.finditer(sent):
        head = sent[prev_end:m.start()]
        if SUM_BEFORE.search(head):
            lead = _PARTICLE.match(head)
            start = prev_end + (lead.end() if lead else 0)
            region = mask_parens(sent[start:m.start()])
            res = [x for x in mention_fn(m.group(1)) if x["pos"] == 0]
            ops = [x for x in mention_fn(region)]
            seen, operands = set(), []
            for x in ops:
                if res and x["node"] == res[0]["node"] or x["node"] in seen:
                    continue
                seen.add(x["node"])
                operands.append(x)
            if res and len(operands) >= 2:
                clauses.append({"result": res[0]["node"], "operands": operands, "text": sent[start:m.end()].strip()})
                out.append(sent[last:start])
                out.append(m.group(1))
                last = m.end()
        prev_end = m.end()
    out.append(sent[last:])
    return clauses, "".join(out)


def operand_window(sent: str, ms: list[dict], spans: list[tuple[int, int]], gap: int = 24) -> list[dict]:
    """Keep the mentions inside the operation phrases and, for each phrase, the nearest mention just before it."""
    keep = []
    for m in ms:
        if any(a <= m["pos"] < b for a, b in spans):
            keep.append(m)
    for a, _ in spans:
        before = [m for m in ms if m["end"] <= a]
        if before and a - before[-1]["end"] <= gap:
            keep.append(before[-1])
    return sorted({m["pos"]: m for m in keep}.values(), key=lambda m: m["pos"])


PAY = re.compile(r"(?:공제한|뺀|차감한)\s*금액을[^.]{0,200}?납부(?:하여야|하여|한다|하는)")


def pay_result(sent: str) -> bool:
    return bool(PAY.search(sent))


LIST_PAY = re.compile(r"다음\s*각\s*호의\s*(?:세액|금액)[^.]{0,20}?(?:공제|차감)하여\s*(?:납부|징수)")


def list_clause(text: str) -> bool:
    return bool(LIST_PAY.search(text))


CITED = re.compile(r"제(\d+)조(?:의(\d+))?(?:제(\d+)항)?(?:제(\d+)호)?(?:에\s*따른|에\s*따라\s*(?:계산|산출|결정)한)\s*(?:각\s*)?$")
CITED_ITEM = re.compile(r"제(\d+)호에\s*따라\s*(?:계산|산출|결정)한\s*(?:각\s*)?$")


def cited_target(before: str, article: str) -> dict | None:
    """What a cite directly before an amount points at. `before` is the text ending where the amount starts.
    `article` is the uid of the article the sentence is in (for a bare `제N호`)."""
    m = CITED.search(before)
    if m:
        art = m.group(1) + (f"_{m.group(2)}" if m.group(2) else "")
        return {"article": art, "paragraph": m.group(3), "item": m.group(4), "same_article": False}
    m = CITED_ITEM.search(before)
    if m:
        return {"article": None, "paragraph": None, "item": m.group(1), "same_article": True}
    return None


CREDIT_HEAD = re.compile(r"세액공제|세액의\s*감면|세액감면|감면세액")
CREDIT_FROM = re.compile(r"산출세액에서[^.]*?(공제|감면)(?:한다|할\s*수|하며|하되|하고|상당액)")


def credit_from_tax(heading: str, sent: str) -> str | None:
    """"credit" or "reduction" when a credit/reduction article deducts the amount from the computed tax."""
    if not CREDIT_HEAD.search(heading.replace(" ", "")) and not CREDIT_HEAD.search(heading):
        return None
    m = CREDIT_FROM.search(sent)
    return {"공제": "credit", "감면": "reduction"}[m.group(1)] if m else None
