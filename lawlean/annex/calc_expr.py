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
PERCENT = "percent"        # the unit of a percentage written as its bare number
RE_FRACTION = re.compile(r"(?<![\d,./])(\d[\d,]*)/(\d[\d,]*)(?![\d./]|,\d)")
NAME = re.compile(r"[a-h](?:\.(?:mo|day))?")
RE_HANGUL = re.compile(r"[가-힣]")


RE_PERCENT = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(?:%|％|퍼센트)")
MULTIPLIERS = {"십": 10, "백": 100, "천": 1000, "만": 10 ** 4, "억": 10 ** 8}


def _numeral(text: str) -> Fraction:
    """A numeral written with digits and Korean multipliers: "1천8백" is 1800, "2억5천만" is 250000000."""
    total = part = last = Fraction(0)
    for digits, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?)|([십백천만억])", text):
        if digits:
            last = Fraction(digits.replace(",", ""))
        elif MULTIPLIERS[unit] < 10 ** 4:
            part, last = part + (last or 1) * MULTIPLIERS[unit], Fraction(0)
        else:
            total, part, last = total + ((part + last) or 1) * MULTIPLIERS[unit], Fraction(0), Fraction(0)
    return total + part + last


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
    take(RE_PERCENT.pattern, lambda m: (plain(m[1]) / 100, "ratio"))

    def money(m):
        got = values.atom(" ".join(m[0].split()))
        return (number(got["value"]), "원") if got and got["type"] == "money" else None
    take(r"(?:\d[\d,]*(?:\.\d+)?\s*[십백천]?[만억]?\s*)+원", money)
    # "15/100", "1/5대": a proper fraction states its value and neither of its two numbers
    take(r"(?<![\d,./])(\d[\d,]*)/(\d[\d,]*)(?![\d./]|,\d)",       # "5 / 30" is two cells
         lambda m: (plain(m[1]) / plain(m[2]), "") if 0 < plain(m[1]) < plain(m[2]) else None)
    # "1천8백", "3만5천", "5천": one numeral, not the digits in it
    take(r"(?<![\d,.])(?:\d[\d,]*(?:\.\d+)?[십백천만억]+ ?)+(?:(?<! )\d+)?", lambda m: (_numeral(m[0]), ""))
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", rest):
        month = re.search(r"(?<!\d)1\s*(?:개월|월|달)(?:은|는|을|를)?\D{0,12}?(?<![\d,.])" + re.escape(m[0]) + r"\s*일",
                          quote)
        out.setdefault(plain(m[0]), "일/월" if month else "")
    return out


# "3. 17과목 이상": the number of a list item, which is no decimal point of the figure after it
RE_ITEM_NUMBER = re.compile(r"(?<![^\s])(?:\d{1,2})[.)]\s+(?=\d)")


def after_item_numbers(raw: str) -> list:
    """The text that follows each list number standing before a figure, squeezed: what a quote may begin with."""
    return [sq(raw[m.end():]) for m in RE_ITEM_NUMBER.finditer(raw)]


# what a number carries with it and does not say what it measures: its bound and its unit
RE_BOUNDS = re.compile(r"이상|이하|미만|초과|이내|까지|부터|정도|최소|최대|약|각")
RE_UNITS = re.compile(r"센티미터|밀리미터|킬로미터|제곱미터|세제곱미터|킬로그램|퍼센트|개월|시간|미터|센티|그램|리터|"
                      r"[원년월일주분초시명개회차점배세호건대평도층매장부톤]|[A-Za-z㎜㎝㎞㎎㎏㎖㎡㎥℃°µμℓ%％‰]")
# "B4", "A3": a label of a kind, a word and not a number with letters
RE_LABEL = re.compile(r"(?<![A-Za-z0-9])[A-Z]\d")
RE_NUMERAL = re.compile(r"(?:\d[\d,./]*\s*(?:분의\s*)?[십백천만억조]*)")


def bare(words: str) -> bool:
    """Do the words hold nothing but a number, its unit and a bound ("4mm 이상", "20만원", "100분의 10")?"""
    if RE_LABEL.search(words):
        return False
    rest = RE_UNITS.sub(" ", RE_NUMERAL.sub(" ", RE_BOUNDS.sub(" ", words)))
    return bool(re.search(r"\d", words)) and not re.search(r"[가-힣A-Za-z]", rest)


def edged(words: str) -> str:
    """A pattern for the words in squeezed text that does not take them out of a longer number."""
    flat = sq(words)
    return (r"(?<!\d)(?<!\d[,.])" if flat[:1].isdigit() else "") + re.escape(flat) \
        + (r"(?![\d,]|\.\d)" if flat[-1:].isdigit() else "")


def holding(quote: str, lines: list) -> list:
    """The lines and cells of the annex that the words of a quote stand in, each once."""
    edge = edged(re.split(r"\s+/\s+", quote)[0])
    return sorted(dict.fromkeys(" ".join(x.split()) for x in lines if re.search(edge, sq(x))), key=len)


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
    if x not in found and x in {Fraction(n.replace(",", "")) for n in RE_PERCENT.findall(quote)}:
        return x, PERCENT, quote                    # "60퍼센트" as 60
    for n, m in ((Fraction(a.replace(",", "")), Fraction(b.replace(",", ""))) for a, b in RE_FRACTION.findall(quote)):
        if x not in found and x in (n, m) and 0 < n < m:          # a half of "13/1,000": only to be divided again
            return x, f"{'num' if x == n else 'den'} {n}/{m}", quote
    if x not in found:
        raise Refuse(f"the quote \"{quote[:80]}\" does not state {value}; it states "
                     + (", ".join(show(v) for v in found) or "no number"))
    return x, found[x], quote


def prepare(expr, texts: list, strict: bool) -> tuple:
    """(expression with every quoted or given constant named "k0", "k1", ..., {name: (number, unit)}, [constants]).

    `strict`: a formula without a lookup, where a bare number is refused."""
    consts: dict = {}
    listed: list = []

    def _given(name: str) -> bool:
        return listed[int(name[1:])].get("from") == "the question"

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
                named = {k: e[k] for k in ("row", "column") if k in e}
                if not all(isinstance(v, list) and all(isinstance(w, str) for w in v) for v in named.values()):
                    raise Refuse('the "row" and "column" of a quoted constant are lists of words')
                return const(x, unit, **{"from": "quoted from the annex", "quote": quote}, **named)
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
        if op == "div" and all(isinstance(x, str) and x in consts for x in done):
            top, bottom = (consts[x][1] for x in done)
            if top.startswith("num ") and bottom == "den " + top[4:]:
                for x in done:
                    consts[x] = (consts[x][0], "")
                    listed[int(x[1:])]["unit"] = ""
        if op in ("lt", "le"):
            for i, other in ((0, 1), (1, 0)):
                mine, theirs = (consts.get(done[k]) if isinstance(done[k], str) else None for k in (i, other))
                if mine and mine[1] == PERCENT and theirs and theirs[1] == "" and _given(done[other]):
                    consts[done[i]] = (mine[0], "")
                    listed[int(done[i][1:])]["unit"] = ""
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
    out = walk(expr)

    def results(e) -> list:                     # what the expression can come to
        return [x for y in e[2:] for x in results(y)] if isinstance(e, list) and e[0] == "ite" else [e]
    ends = results(out)
    stated_as = [e for e in ends if isinstance(e, str) and e in consts and consts[e][1] == PERCENT]
    if stated_as and all(e in stated_as or isinstance(e, list) and e[0] in ("text", "missing") for e in ends):
        for e in stated_as:                     # the value asked is the percentage itself
            consts[e] = (consts[e][0], "%")
            listed[int(e[1:])]["unit"] = "%"
    for c in listed:
        if c["unit"] == PERCENT:
            raise Refuse(f"the quote \"{c['quote'][:80]}\" states a percentage: written as {c['value']} it is only compared "
                         "with a percentage the question states (\"given\") or given as the value; elsewhere write it as "
                         "a share")
        if c["unit"].startswith(("num ", "den ")):
            raise Refuse(f"the quote \"{c['quote'][:80]}\" states the fraction {c['unit'][4:]}, not {c['value']}: write "
                         "the fraction, or divide the two numbers of the same fraction")
    return out, consts, listed
