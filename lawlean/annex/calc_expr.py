# SPDX-License-Identifier: Apache-2.0
"""The `compute` expression of a query: its shape, and where its constants come from. No model is called.

A node is a number, a name ("a", "b", "a.mo", "a.day"), `[operator, argument, ...]`, a fact of the question
`{"given": number or list of numbers, "unit": "원" | "일" | "개월" | ""}`, or a number of the annex quoted from it
`{"quote": words of the annex, "value": number}`. A quote is checked: the words are in the annex text and state the
value. A formula with no table lookup takes no bare number."""
from __future__ import annotations

import re
from fractions import Fraction

from . import values
from .calc import Refuse, number, show, sq

SIGNS = {"+": "add", "-": "sub", "*": "mul", "×": "mul", "/": "div", "÷": "div", "<": "lt", "<=": "le", "==": "is"}
# operator -> (fewest, most) arguments; None: any number, taken two at a time from the left
ARITY = {"avg": (2, None), "add": (2, None), "sub": (2, 2), "mul": (2, None), "div": (2, 2), "min": (2, None), "max": (2, None),
         "choose": (2, 2), "round_down": (2, 2), "ite": (3, 3), "is": (2, 2), "lt": (2, 2), "le": (2, 2),
         "text": (1, 1), "missing": (1, 1), "month_days": (0, 0), "unstated": (1, 1)}
NAME = re.compile(r"[a-h](?:\.(?:mo|day))?")
RE_HANGUL = re.compile(r"[가-힣]")


def stated(quote: str) -> dict:
    """{number: unit} of what the words of a quote state."""
    out: dict = {}
    rest = quote

    def take(pattern: str, read) -> None:
        nonlocal rest
        for m in re.finditer(pattern, rest):
            got = read(m)
            if got:
                out.setdefault(*got)
        rest = re.sub(pattern, lambda m: " " if read(m) else m[0], rest)

    def plain(text: str) -> Fraction:
        return Fraction(text.replace(",", ""))
    def over(m) -> Fraction:                          # "1천분의", "6천분의", "100분의"
        return plain(m[1]) * {"십": 10, "백": 100, "천": 1000, "만": 10000, "": 1}[m[2]]
    take(r"(\d[\d,]*)([십백천만]?)\s*분의\s*(\d[\d,]*(?:\.\d+)?)",
         lambda m: (plain(m[3]) / over(m), "ratio") if plain(m[1]) else None)
    take(r"(\d[\d,]*(?:\.\d+)?)\s*(?:%|％|퍼센트)", lambda m: (plain(m[1]) / 100, "ratio"))

    def money(m):
        got = values.atom(" ".join(m[0].split()))
        return (number(got["value"]), "원") if got and got["type"] == "money" else None
    take(r"(?:\d[\d,]*(?:\.\d+)?\s*[십백천]?[만억]?\s*)+원", money)
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", rest):
        month = re.search(r"(?<!\d)1\s*(?:개월|월|달)(?:은|는|을|를)?\D{0,12}?(?<![\d,.])" + re.escape(m[0]) + r"\s*일",
                          quote)
        out.setdefault(plain(m[0]), "일/월" if month else "")
    return out


def quoted(node: dict, texts: list) -> tuple:
    """(value, unit, quote) of a quoted constant; refused unless the annex text holds the words and they state it."""
    quote, value = node.get("quote"), node.get("value")
    if not isinstance(quote, str) or value is None:
        raise Refuse('a quoted constant is {"quote": "words of the annex", "value": number}')
    flat = sq(quote)
    if len(RE_HANGUL.findall(flat)) < 2:
        raise Refuse(f"the quote \"{quote}\" is too short: quote the number with the annex words around it")
    # a comma or point before the first digit is punctuation unless a digit stands before it ("..., 700메가바이트")
    edge = (r"(?<!\d)(?<!\d[,.])" if flat[0].isdigit() else "") + re.escape(flat) + (r"(?![\d,]|\.\d)" if flat[-1].isdigit()
                                                                             else "")
    # "연간 매출액 / × / 0.07": the words of cells that follow one another, the breaks between them written as " / "
    broken = "\0".join(sq(p) for p in re.split(r"\s+/\s+", quote))
    if not any(re.search(edge, t) for t in texts) and not ("\0" in broken and any(broken in t for t in texts)):
        raise Refuse(f"the quote \"{quote[:80]}\" is not in the text of the annex")
    x, found = number(value), stated(quote)
    if x not in found:
        raise Refuse(f"the quote \"{quote[:80]}\" does not state {value}; it states "
                     + (", ".join(show(v) for v in found) or "no number"))
    return x, found[x], quote


def prepare(expr, texts: list, strict: bool) -> tuple:
    """(expression with every quoted or given constant named "k0", "k1", ..., {name: (number, unit)}, [constants]).

    `strict`: a formula without a lookup, where a bare number is refused."""
    consts: dict = {}
    listed: list = []

    def const(x: Fraction, unit: str, **source) -> str:
        name = f"k{len(consts)}"
        consts[name] = (x, unit)
        listed.append({"value": show(x), "unit": unit, **source})
        return name

    def walk(e):
        if isinstance(e, bool) or e is None:
            raise Refuse(f"compute: {e!r} is not a number, a name or an operation")
        if isinstance(e, (int, float)) or isinstance(e, str) and not NAME.fullmatch(e):
            x = number(e)
            if strict:
                raise Refuse(f"compute: the bare number {e} of a formula is a {{\"given\": ...}} fact of the question "
                             "or a {\"quote\": ..., \"value\": ...} of the annex")
            listed.append({"value": show(x), "unit": "", "from": "query, not checked"})
            return str(e)
        if isinstance(e, str):
            if strict:
                raise Refuse(f"compute: \"{e}\" is a looked-up value and the query names no row or column")
            return e
        if isinstance(e, dict):
            if "given" in e:
                got = e["given"] if isinstance(e["given"], list) else [e["given"]]
                unit = e.get("unit", "")
                unit = "" if unit in ("건", "회", "명") else unit          # a count of things is a bare number
                if unit not in ("", "원", "일", "개월") or not got:
                    raise Refuse('compute: a given fact is {"given": number, "unit": "원", "일", "개월" or ""}')
                return const(sum((number(x) for x in got), Fraction(0)), unit, **{"from": "the question"})
            if "quote" in e:
                x, unit, quote = quoted(e, texts)
                return const(x, unit, **{"from": "quoted from the annex", "quote": quote})
            raise Refuse(f"compute: an object is {{\"given\": ...}} or {{\"quote\": ..., \"value\": ...}}, not {e}")
        if not isinstance(e, list) or not e or not isinstance(e[0], str):
            raise Refuse(f"compute: an operation is [operator, argument, ...], not {e!r}")
        op = SIGNS.get(e[0], e[0])
        args = e[1:]
        if op not in ARITY:
            raise Refuse(f"compute: unknown operator \"{e[0]}\"; use one of " + ", ".join(ARITY) + " or + - * /")
        low, high = ARITY[op]
        if len(args) < low or high is not None and len(args) > high:
            raise Refuse(f"compute: \"{e[0]}\" takes {low if high == low else f'at least {low}'} arguments")
        if op in ("text", "missing", "unstated"):
            if not isinstance(args[0], str):
                raise Refuse(f"compute: \"{op}\" takes words")
            return [op, args[0]]
        if op == "is" and isinstance(args[1], str) and not NAME.fullmatch(args[1]):     # words a cell may say
            return [op, walk(args[0]), args[1]]
        done = [walk(x) for x in args]
        if op == "avg":                                     # the mean: the sum over the number of arguments
            out = done[0]
            for x in done[1:]:
                out = ["add", out, x]
            return ["div", out, str(len(done))]
        if high is not None:
            return [op, *done]
        out = done[0]
        for x in done[1:]:
            out = [op, out, x]
        return out
    return walk(expr), consts, listed
