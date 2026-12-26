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


# ---- rows that have no key: a table broken over pages, a row that goes on under a numbered one ----------------------
# The styles a row numbers itself in. A mark counts only with its punctuation or its word, so a bare figure is none;
# a code of four digits or a pair "01-02" counts as a code.
HANGUL = "가나다라마바사아자차카타파하거너더러머버서어저처커터퍼허"
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
SERIES = (
    (re.compile(rf"(?<!\S)([{HANGUL}])\. "), HANGUL.index),
    (re.compile(rf"(?<!\S)([{HANGUL}])\) "), HANGUL.index),
    (re.compile(rf"(?<!\S)\(([{HANGUL}])\) "), HANGUL.index),
    (re.compile(r"(?<!\S)(\d{1,2})\. (?!\d)"), int),
    (re.compile(r"(?<!\S)(\d{1,2})\) "), int),
    (re.compile(r"(?<!\S)\((\d{1,2})\) "), int),
    (re.compile(rf"(?<!\S)([{CIRCLED}])"), CIRCLED.index),
    (re.compile(r"(?<!\S)(\d{1,2})호(?!\S)"), int),
    (re.compile(r"^(\d{4})$"), int),
    (re.compile(r"^\d\d-(\d\d)(?!\S)"), int),
)
RE_ANNOUNCED = re.compile(r"다음\s?각\s?[목호]")
RE_CHAPTER_CODE = re.compile(r"^(\d\d)(?:\d\d)?\.\d\d(?!\d)")


def _one_line(text: str) -> str:
    return " ".join(str(text).split())


def _leading(text: str) -> tuple[int, int] | None:
    """(the style, the number) of the mark a cell starts with."""
    for style, (pattern, number) in enumerate(SERIES):
        if m := pattern.match(text):
            return style, number(m[1])
    return None


def _ends_at(text: str, style: int) -> int | None:
    """The last number of the series a cell starts: "1. a 2. b" ends at 2."""
    first = _leading(text)
    if not first or first[0] != style:
        return None
    pattern, number = SERIES[style]
    last = first[1]
    for m in pattern.finditer(text):
        if number(m[1]) == last + 1:
            last += 1
    return last


def _continued(r: int, k: int, block: dict, keys: list[str], grounded: set[int]) -> tuple[str, list[str]] | None:
    """Where the source shows that row r, which has no key, goes on from a keyed row: (what shows it, the keys).
    `k` is the keyed row above, `grounded` the rows from it on that are known to belong to it. Position alone shows
    nothing."""
    rows, anchor = block["rows"], block["anchor"]
    j = next((j for j, x in enumerate(rows[r]) if x.strip()), None)
    if j is None:
        return None
    text = _one_line(rows[r][j])
    left = {_one_line(x) for x in rows[k][:j] if x.strip()}
    above = [w for w in keys if any(_one_line(w) in x for x in left)]
    mark = _leading(text)
    if mark:
        for q in range(r - 1, k - 1, -1):
            other = _one_line(rows[q][j])
            if not other or other == text:
                continue
            if q in grounded and _ends_at(other, mark[0]) == mark[1] - 1 and above:
                return "series", above
            if q == k and mark[1] == (1 if SERIES[mark[0]][1] is int else 0) and RE_ANNOUNCED.search(other) and above:
                return "announced", above
            break
    m = RE_CHAPTER_CODE.match(text)
    if m and keys and _one_line(keys[0]) == m[1]:
        return "chapter_code", keys
    return None


# numbers a row may stand under as an item of its own, beside those of a series: a bare figure, a grade "7급"
ITEM_NUMBERS = tuple(pattern for pattern, _ in SERIES) + (re.compile(r"^(\d{1,3})$"), re.compile(r"^(\d{1,2})급(?!\S)"),
                                                        re.compile(r"^(\d{3})\. (?!\d)"))


def _begins_an_item(r: int, k: int, block: dict) -> bool:
    """Row r begins an item of its own: its first cell has the next number after that of the nearest row above numbered
    the same way in that column, and that row's cell holds one number only. A list inside a cell, carried on in the next
    row, is no new item."""
    rows = block["rows"]
    j = next((j for j, x in enumerate(rows[r]) if x.strip()), None)
    if j is None:
        return False
    text = _one_line(rows[r][j])
    for style, pattern in enumerate(ITEM_NUMBERS):
        if not (m := pattern.match(text)):
            continue
        number = SERIES[style][1] if style < len(SERIES) else int
        mine = number(m[1])
        for q in range(r - 1, -1, -1):
            other = _one_line(rows[q][j])
            if other != text and (found := pattern.match(other)):
                one = style >= len(SERIES) or _ends_at(other, style) == number(found[1])
                return one and number(found[1]) == mine - 1
        return False
    return False


def numbered_on(cells: list[str]) -> bool:
    """Do the cells start with numbers of one style, each the next after the one before ("2. …", "3. …", "4. …")."""
    cells = [_one_line(x) for x in cells]
    for style, pattern in enumerate(ITEM_NUMBERS):
        if not (m := pattern.match(cells[0])):
            continue
        number = SERIES[style][1] if style < len(SERIES) else int
        last, before = number(m[1]), cells[0]
        for cell in cells[1:]:
            n = pattern.match(cell)
            if cell == before or not n \
                    or number(n[1]) != (_ends_at(before, style) if style < len(SERIES) else last) + 1:
                break
            last, before = number(n[1]), cell
        else:
            return True
    return False


def heads_rows_below(rows: list[list[str]], r: int) -> bool:
    """Does the next row start a list of its own under row r: it begins at the first number of a series that the label
    of row r does not use ("하. … 위반한 경우" over "1) …"; not "… 5. …" over "1. …")."""
    j = next((j for j, x in enumerate(rows[r]) if x.strip()), None)
    if j is None or r + 1 >= len(rows):
        return False
    label, below = _one_line(rows[r][j]), _one_line(rows[r + 1][j])
    if not (n := _leading(below)) or n[1] != (1 if SERIES[n[0]][1] is int else 0):
        return False
    return not SERIES[n[0]][0].search(label)


def _merged_with(r: int, block: dict, keyed: dict[int, list[str]]) -> list[str] | None:
    """The keys of the keyed row the first cell of row r is merged with, over one border or several."""
    rows, anchor = block["rows"], block["anchor"]
    j = next((j for j, x in enumerate(rows[r]) if x.strip()), None)
    if j is None:
        return None
    top = r
    while top and not anchor[top][j]:
        top -= 1
    end = r + 1
    while end < len(rows) and not anchor[end][j] and rows[end][j] == rows[r][j]:
        end += 1
    found = [keyed[q] for q in range(top, end) if q in keyed]
    if not found:
        return None
    shared = [x for x in found[0] if all(x in other for other in found)]
    return shared or None


def continued_rows(parts: list[dict], blocks: list[dict]) -> None:
    """A value row with no key under a keyed one. It gets the key of the row it goes on from where the source shows
    that (`row_key_from`, and `continued_by` says what shows it); otherwise it says `row_key_above` in
    `context_missing`, and the row above it, which may be only the first part, says `row_runs_on`."""
    by_block: dict[int, list[dict]] = {}
    for part in parts:
        by_block.setdefault(part["block"], []).append(part)
    for b, pieces in by_block.items():
        block = blocks[b]
        rows: dict[int, list[dict]] = {}
        drawn: set[int] = set()             # rows of a drawing or form: its merged cells are its layout, not rows
        section: dict[int, str | None] = {}
        for part in pieces:
            for c in part["cells"]:
                if c["role"] == "value":
                    rows.setdefault(c["r"], []).append(c)
                    section[c["r"]] = part.get("section")
                    if "drawing_or_form" in (part.get("doubt") or []):
                        drawn.add(c["r"])
        keyed: dict[int, list[str]] = {}
        for r, cells in rows.items():
            if found := next((c["row_key"] for c in cells if any(str(x).strip() for x in c.get("row_key") or [])), None):
                keyed[r] = found
        k, grounded = None, set()
        for r in sorted(rows):
            if r in keyed:
                k, grounded = r, {r}
                continue
            if r not in drawn and (merged := _merged_with(r, block, keyed)):
                got = "merged_cell", merged
            elif k is None:
                continue
            else:
                got = _continued(r, k, block, keyed[k], grounded) if section[r] == section[k] else None
            if got:
                grounded.add(r)
                for c in rows[r]:
                    c.update(row_key=list(got[1]), row_key_from="the_row_it_continues", continued_by=got[0])
                continue
            for c in rows[r]:
                add_missing(c, "row_key_above")
            if _begins_an_item(r, k, block):
                grounded = set()                    # the rows above are complete; what follows belongs to this one
                continue
            for q in grounded:
                for c in rows[q]:
                    add_missing(c, "row_runs_on")


# ---- a label of the first column that a row has lost ---------------------------------------------------------------
def _goes_down(block: dict, k: int, r: int, open_top: set) -> bool:
    """Do the lines of the first column show that the label in row k reaches row r: every border between them is merged
    away or not drawn while another column of the row draws one, and a drawn line (or the end of the table) closes the
    cell before the next label."""
    rows, anchor = block["rows"], block["anchor"]
    for q in range(k + 1, r + 1):
        if (q, 0) in open_top:
            if not any(anchor[q][c] and (q, c) not in open_top for c in range(1, len(rows[q]))):
                return False
        elif anchor[q][0] or rows[q][0] != rows[q - 1][0]:
            return False
    for q in range(r + 1, len(rows)):
        if anchor[q][0] and (q, 0) not in open_top:
            return True
        if rows[q][0].strip():                  # the next label stands in the same open cell: whose row is r?
            return False
    return True


def parent_labels(parts: list[dict], blocks: list[dict]) -> None:
    """A row whose key starts in the second column although the rows above it are keyed by a label of the first column
    too. It gets that label where the lines of the first column or the row's own numbering show that it stands under
    it; otherwise its cells say `parent_label` in `context_missing`."""
    by_block: dict[int, list[dict]] = {}
    for part in parts:
        by_block.setdefault(part["block"], []).append(part)
    for b, pieces in by_block.items():
        block = blocks[b]
        rows = block["rows"]
        open_top = {(r, c) for r, c in block.get("open_top") or []}
        cells: dict[int, list[dict]] = {}
        section: dict[int, str | None] = {}
        for part in pieces:
            for c in part["cells"]:
                if c["role"] == "value":
                    cells.setdefault(c["r"], []).append(c)
                    section[c["r"]] = part.get("section")
        parent: tuple[int, str, str] | None = None          # (row, the label as the key has it, as the source has it)
        for r in sorted(cells):
            keys = next((c["row_key"] for c in cells[r] if c.get("row_key")), None)
            if not keys or len(rows[r]) < 2:
                continue
            first, second = _one_line(rows[r][0]), _one_line(rows[r][1])
            said = [_one_line(x) for x in keys]
            if first:
                parent = (r, keys[said.index(first)], first) if first in said else None
                continue
            if not parent or not second or second not in said or parent[2] in said or section[r] != section[parent[0]]:
                continue
            k, label, _ = parent
            shown = "open_border" if _goes_down(block, k, r, open_top) else None
            mark = _leading(second)
            if not shown and mark:
                for q in range(r - 1, k - 1, -1):
                    other = _one_line(rows[q][1])
                    if other and other != second:
                        shown = "series" if _ends_at(other, mark[0]) == mark[1] - 1 else None
                        break
            for c in cells[r]:
                if not c.get("row_key"):
                    continue
                if shown:
                    c.update(row_key=[label, *c["row_key"]], row_key_from="the_row_it_continues", parent_from=shown)
                else:
                    add_missing(c, "parent_label")
