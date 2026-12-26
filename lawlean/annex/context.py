# SPDX-License-Identifier: Apache-2.0
"""What stands around a typed value in the source table, and what of it the cell holds.

A value is not used alone. `name_columns` and `name_keys` add names the typing did not take over; `check` reads the
texts above a value and to its left once more, apart from the typing, and says in `context_missing` or `context_hint` which of them the
cell holds none of. All row and column numbers are those of the block's grid."""
from __future__ import annotations

import re

from . import cells as cell_forms, values

RE_WORD = re.compile(r"[가-힣A-Za-z]")
# what is left of a text without its figures and their units; a name keeps a word of two letters
RE_FIGURE = re.compile(r"\d[\d,.]*\s?[가-힣]{0,3}")
RE_NAME = re.compile(r"[가-힣]{2,}")
# a sanction written out ("분배 업무 정지 6개월", "영업소 폐쇄"): what a table gives, not what it gives it for
RE_SANCTION = re.compile(r"(?:정지|취소|폐쇄|경고|폐기|명령)\s*(?:\(?\d+\s?(?:일|개월|년)\)?)?$")
# "3", "1급", "10점", "2 이하", "15 이상"
RE_STEP = re.compile(r"^(\d{1,3})\s?(급|점|호|차|등급|인|명|세|년|회)?(?:\s?(?:이상|이하|미만|초과))?$")
RE_BOUND = re.compile(r"이상|이하|미만|초과")
RE_RANGE_ONLY = re.compile(r"(?:[\d,.]+|이상|이하|미만|초과|부터|까지|[~∼～〜\-]|\s)+")
RE_NUMBER_ONLY = re.compile(r"\(?\d+[).]?")


def _clean(text: str) -> str:
    return " ".join(text.split())


def bare_range(text: str) -> bool:
    """A bracket that says no unit and no quantity ("70,000 초과 ～ 80,000 이하")."""
    s = _clean(text)
    return bool(RE_BOUND.search(s) and re.search(r"\d", s) and RE_RANGE_ONLY.fullmatch(s))


def _one_text(row: list[str]) -> bool:
    """A row one merged cell fills: a title or a note, which ends the table above it."""
    return len(row) > 1 and len({x for x in row if x}) == 1 and sum(1 for x in row if x) > 1


def header_row(row: list[str]) -> dict[int, str]:
    """{column: name} where the row is a header of columns that count ("14 | 13 | 12", "1급 | 2급", "10점 | 9점") or
    cut one scale ("2 이하 | 3 | 4", "10 미만 | 10 이상 20 미만"), with a label of words at its left; else {}."""
    if not row or not RE_WORD.search(row[0]):
        return {}
    start = next((j for j, x in enumerate(row) if x != row[0]), len(row))
    names: list[str] = []
    for x in row[start:]:
        if not x:
            return {}
        if not names or names[-1] != x:
            names.append(x)
    if len(names) < 3:
        return {}
    cleaned = [_clean(x) for x in names]
    if not all(RE_BOUND.search(x) and re.search(r"\d", x) and len(x) <= 30 for x in cleaned):
        steps = [RE_STEP.match(x) for x in cleaned]
        if not all(steps) or len({m[2] for m in steps if m[2]}) > 1:
            return {}
        n = [int(m[1]) for m in steps]
        by = [b - a for a, b in zip(n, n[1:])]
        if not (all(d > 0 for d in by) or all(d < 0 for d in by)) or sum(abs(d) == 1 for d in by) < 0.8 * len(by):
            return {}
    return {j: _clean(row[j]) for j in range(start, len(row))}


def name_columns(part: dict, block: dict) -> None:
    """A value with no column name takes it from the nearest counting or bracket header above it in its table
    (`column_from: row_above`)."""
    rows = block["rows"]
    found: dict[int, dict[int, str]] = {}
    for c in part["cells"]:
        if c["role"] != "value" or not c.get("value") or any(x.strip() for x in c.get("columns") or []):
            continue
        if c["r"] not in found:
            found[c["r"]] = header_row(rows[c["r"]])
        if found[c["r"]]:
            continue                                        # the cell is itself in a header
        for k in range(c["r"] - 1, -1, -1):
            if _one_text(rows[k]):
                break
            if k not in found:
                found[k] = header_row(rows[k])
            if name := found[k].get(c["c"]):
                c["columns"], c["column_from"] = [name], "row_above"
                break


# "500W 이상 5kW 미만" whose unit nothing reads: a bracket of the row all the same
RE_WORDED_BRACKET = re.compile(r"^[\d,.]+\s?[^\s\d]{0,6}\s?(?:이상|초과|이하|미만)(?:\s?[\d,.]+\s?[^\s\d]{0,6}\s?(?:이하|미만))?$")


def name_keys(part: dict, block: dict) -> None:
    """`row_key_of`, beside `row_key`: what a key that is only a number or a bracket counts or measures, from the
    header over its column. `row_bracket`: the brackets that stand left of the value in its row and are not in the key
    (an in-cell numbered list puts only the number there)."""
    rows = block["rows"]
    brackets: dict[int, list[dict]] = {}
    for c in part["cells"]:
        if c["role"] == "value" and c.get("range_as") == "condition":
            brackets.setdefault(c["r"], []).append(c)
    # two columns that are the lower and the upper end of one scale: both are the bracket of the row
    found = cell_forms.bracket_columns(part)
    ends = {x["c"] for x in found["columns"]} if found and found["relation"] == "both_ends" else set()
    for c in part["cells"]:
        if c["role"] == "value" and c["c"] in ends and c.get("value") and c.get("range_as") != "condition":
            brackets.setdefault(c["r"], []).append(c)
    # a table laid out in halves: a bracket is of the columns of its own half
    half = {x["c"]: {x["c"], *x["value_columns"]} for x in found["columns"]} \
        if found and found["relation"] == "side_by_side" else {}
    typed = [c for c in part["cells"] if c["role"] == "value" and c.get("value")]
    valued = {c["c"] for c in typed}
    named: dict[tuple[int, int], str | None] = {}

    def name_of(r: int, j: int) -> str | None:
        if (r, j) not in named:
            named[r, j] = None
            own = [k for k in part["header_rows"] if k < r]
            for k in [*reversed(own), *range(r - 1, -1, -1)]:
                text = rows[k][j]
                if k not in part["header_rows"] and _one_text(rows[k]):
                    break
                if RE_WORD.search(text) and values.parse(text) is None \
                        and not any(values.parse(rows[k][v]) for v in valued if v != j):
                    named[r, j] = _clean(text)
                    break
        return named[r, j]

    for c in typed:
        row, keys = rows[c["r"]], c.get("row_key") or []
        of: list[str | None] = []
        unnamed = False
        for key in keys:
            name = None
            bare = bare_range(key)
            if bare or RE_NUMBER_ONLY.fullmatch(_clean(key)):
                j = next((j for j in range(c["c"]) if row[j] == key), None)
                name = name_of(c["r"], j) if j is not None else None
                unnamed = unnamed or bare and name is None
            of.append(name)
        if any(of):
            c["row_key_of"] = of
        if unnamed:
            add_missing(c, "row_key_of")
        # a bracket right of the value is the row's too where the key is only a number and the row has that one only:
        # two of them may be of two halves of the table, or of two cases
        counted = bool(keys) and all(RE_NUMBER_ONLY.fullmatch(_clean(k)) for k in keys)
        own = sorted(brackets.get(c["r"], []), key=lambda b: b["c"])
        sole = counted and len(own) == 1 and c.get("range_as") != "condition" and c["c"] not in ends
        said = [b["literal"] for b in own if b is not c and b["literal"] not in keys
                and (b["c"] < c["c"] or sole) and (not half or c["c"] in half.get(b["c"], ()))]
        said += [x["literal"] for x in part["cells"]
                 if x["role"] == "value" and x["r"] == c["r"] and x["c"] < c["c"] and not x.get("value")
                 and x.get("line") == c.get("line") and RE_WORDED_BRACKET.match(_clean(x["literal"]))
                 and x["literal"] not in keys and x["literal"] not in said]
        if said:
            c["row_bracket"] = said


def stand_under(part: dict, under: dict[int, list[str]]) -> None:
    """`under`, on a value cell: the titles and group labels above its row, outermost first, that neither the section
    of its part nor its row key holds."""
    section = _norm(part.get("section") or "")
    for c in part["cells"]:
        if c["role"] != "value" or not c.get("value"):
            continue
        keys = [_norm(x) for x in c.get("row_key") or []]
        left = [w for w in under.get(c["r"], []) if _norm(w) not in section and not any(_norm(w) in k for k in keys)]
        if left:
            c["under"] = left


# the kinds of flag that are too often raised on a cell that lost nothing to refuse on (about half, measured on annexes
# the rules were not adjusted on): they are only information, in `context_hint`
HINTS = frozenset({"column", "row_key"})


def add_missing(cell: dict, what: str) -> None:
    field = "context_hint" if what in HINTS else "context_missing"
    cell[field] = sorted({*cell.get(field, []), what})


def _norm(text: str) -> str:
    return re.sub(r"\s", "", text)


def _held(texts: list[str], keys: list[str]) -> bool:
    return any(t in k or len(k) > 1 and k in t for t in map(_norm, texts) for k in keys)


def check(part: dict, block: dict, given) -> None:
    """Mark the value cells whose key holds none of the words above them in their column ("column"), none of the words
    left of them in their row ("row_key"), or no section although a title stands over them ("section"). `given` says
    whether a text is a value: values are not names."""
    rows = block["rows"]
    typed = [c for c in part["cells"] if c["role"] == "value" and c.get("value")]
    if not typed:
        return
    valued = sorted({c["c"] for c in typed})
    words: dict[str, bool] = {}
    results = {c["literal"] for c in typed}

    def word(text: str) -> bool:
        if text not in words:
            words[text] = bool(RE_NAME.search(_norm(RE_FIGURE.sub("", text)))) and "⟦" not in text and not given(text) \
                and text not in results and not RE_SANCTION.search(_clean(text))
        return words[text]

    start, title = [0] * len(rows), [False] * len(rows)     # where the table of a row begins, and whether it is titled
    begin, titled = 0, False
    for k, row in enumerate(rows):
        if _one_text(row):
            begin = k + 1
            text = _clean(next(x for x in row if x))
            titled = titled or len(text) <= 100 and bool(re.match(r"(?:\d+\.|[가-하]\.)\s", text))
        start[k], title[k] = begin, titled
    head = [not any(given(row[v]) for v in valued if row[v]) for row in rows]
    above: dict[tuple[int, int], list[str]] = {}
    for c in typed:
        r, j = c["r"], c["c"]
        if (r, j) not in above:
            over = [*[k for k in part["header_rows"] if k < start[r]],
                    *[k for k in range(start[r], r) if head[k] or k in part["header_rows"]]]
            above[r, j] = list(dict.fromkeys(rows[k][j] for k in over if word(rows[k][j])))
        keys = [*(c.get("columns") or []), *(c.get("row_key") or []), *(c.get("row_bracket") or []),
                *[x for x in c.get("row_key_of") or [] if x], *(c.get("under") or []),
                *[x for p in [*c.get("columns_covered", []), *c.get("row_keys_covered", [])] for x in p]]
        keys = [_norm(x) for x in [*keys, part.get("section") or ""] if x.strip()]
        if above[r, j] and not _held(above[r, j], keys):
            add_missing(c, "column")
        left = [x for x in dict.fromkeys(rows[r][:j]) if x != c["literal"] and word(x)]
        if left and not _held(left, keys):
            add_missing(c, "row_key")
        if title[r] and not part.get("section"):
            add_missing(c, "section")
