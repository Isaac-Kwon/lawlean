# SPDX-License-Identifier: Apache-2.0
"""Typed tables of an annex, from the blocks `annex_text` wrote.

A source table is cut at the rows one merged cell fills (captions, general rules, group labels): each run of ordinary
rows is a part with header rows, key columns and value cells. A typed cell keeps its literal text and position
(block, row, column); a cell that is not one whole value stays untyped. 일반기준 and 비고 text is attached to the parts
with the rules it names (가중, 감경, 합산, 끝수)."""
from __future__ import annotations

import re
from fractions import Fraction

from . import cells as cell_forms
from . import context, values

HEADER_WORDS = re.compile(r"\d차|위반")
# columns whose numbers name a row or a class of goods, not a quantity
# a lone first-column cell that opens a section of the annex rather than a group of rows
SECTION = re.compile(r"^\s*(?:(?:\d+\.\s*)?(?:일반|개별)\s?기준|비\s?고|\(?\s*단위|[■□])")
RE_LETTER_TITLE = re.compile(r"^\s*[가-하]\.\s?[^.。:]{1,30}$")
RE_VIOLATION_HEAD = re.compile(r"^\s*위\s?반\s?(?:행\s?위|사\s?항|내\s?용)\s*$")
ORDINAL_HEAD = re.compile(r"번\s*호|연번|순번|코드|부호|소호|세번|^호$")
RE_SUB_ITEM = re.compile(r"^\s*(?:\d+\)|[가-하]\)|\(\d+\))")
RE_DIGITS = re.compile(r"\d+")
RE_LEADING_ZERO = re.compile(r"0\d+")
BUDGET_ITEMS = ("과목", "관", "항", "세항", "목", "세목")
TAGS = (("aggravation", re.compile("가중")), ("mitigation", re.compile("감경|감면|줄여|줄일")),
        ("aggregation", re.compile("합산|합한|더한")), ("rounding", re.compile("끝수|절사|반올림|버린다|버림")))
MAX_HEADER = 4
# a cell that is a piece of a formula laid out in cells: an operator alone, or one hanging at either end
RE_OPERATOR = re.compile(r"^[=÷+＋×∑Σ√]+$|[=÷×+＋](?<![A-Z]\+)\s*$|^\s*[=÷×]")    # "BBB+" is a grade
RE_EQUATION = re.compile(r"⟦equation:[^⟧]*⟧")
# "1회", "2차 위반", "3회 이상": the numbering of repeated violations, which names columns
RE_COUNT = re.compile(r"\s*(\d)\s?(?:차|회)(?:\s?(?:이상|적발|위반))*\s*(?:\(.*\))?")
RE_NUMBERED_TITLE = re.compile(r"\s*(?:\d{1,2}|[가-하])\.")
RE_UNIT_ONLY = re.compile(r"\(\s*단위\s*[:：][^)]*\)")
MAX_HEAD_CELL = 60          # a longer cell beside the first column is content, not a column name
# how items of a list are numbered in Korean drafting, outermost first: 1. > 가. > 1) > 가) > (1) > (가)
_LETTER = "[가나다라마바사아자차카타파하거너더러머버서어저처커터퍼허고노도로모보소오조초코토포호구누두루무부수우주추쿠투푸후]"
ITEM_LEVELS = tuple(re.compile(p) for p in (r"\d{1,2}\.(?!\s?\d)", _LETTER + r"\.", r"\d{1,2}\)", _LETTER + r"\)",
                                            r"\(\d{1,2}\)", r"\(" + _LETTER + r"\)"))
RE_SPACED_MARK = re.compile(r"^([가-하]) \.")                        # "다 . 장비기준"
RE_INSERTED = re.compile(r"^(\(?(?:\d{1,2}|[가-힣](?=의\d)))의\d{1,2}")   # an item put in between: "4의2"
RE_REMARK = re.compile(r"^(?:비\s?고|참\s?고)$")
# what a column must say before a unit declared by a caption is given to its bare numbers
UNIT_WORDS = {"money": re.compile("금액|과태료|과징금|수수료|수당|액|요금|사용료|점용료|부담금|보상|급여|연금|가격|단가|비용|벌금|료$|료[ (（]"),
              "rate": re.compile("율|률|비율|퍼센트|백분"),
              "duration": re.compile("기간|일수|월수|연수|시간")}


def _column_shows(header: str, unit: str, only_value: bool) -> bool:
    """Positive evidence that a caption unit is this column's: the header names the unit or a word of its kind, or
    the part has no other value column."""
    if only_value or unit in header:
        return True
    kind = "money" if unit in values.MONEY_SCALE else values.unit_kind(values.RATE_WORDS.get(unit, unit))
    words = UNIT_WORDS.get(kind)
    return bool(words and words.search(header))


def tags_of(text: str) -> list[str]:
    return [t for t, p in TAGS if p.search(text)]


def _title_and_unit(cells: list[str]) -> bool:
    """"1. 여객자동차운송사업" beside "(단위: 만원)": the caption of a table, not its header."""
    return len(cells) == 2 and bool(RE_NUMBERED_TITLE.match(cells[0])) and bool(RE_UNIT_ONLY.fullmatch(cells[1].strip()))


def _rows(tbl: dict):
    """(row index, spanning text or None): a row with one text, merged over several columns (blank cells aside), a
    section label standing alone in the first column ("2. 개별기준", a "■ law [별표 n]" line), a blank row, or any row
    of a one-column table."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    for i, r in enumerate(rows):
        filled = [j for j, c in enumerate(r) if c]
        if not filled:
            yield i, ""
        elif len({r[j] for j in filled}) == 1 and (len(r) == 1 or sum(anchor[i][j] for j in filled) <= 1
                                                   and (len(filled) > 1 or SECTION.match(r[filled[0]]))):
            yield i, (r[filled[0]] if any(anchor[i]) else "")
        elif _title_and_unit([c for j, c in enumerate(r) if c and anchor[i][j]]):
            yield i, " ".join(_distinct(r))
        elif filled == [0] and RE_LETTER_TITLE.match(r[0]) and i + 1 < len(rows) \
                and RE_VIOLATION_HEAD.match(rows[i + 1][0]):
            yield i, r[0]                       # "가. 비료생산업" with the other cells blank, over "위반사항 | …"
        elif r[filled[0]].startswith("■"):
            yield i, " ".join(_distinct(r))
        else:
            yield i, None


def _typed(cell: str) -> bool:
    return values.parse(cell) is not None


def _given(cell: str) -> bool:
    """A cell that is a value, or says how one is computed: such a column is what a table gives, not a row key."""
    if _typed(cell):
        return True
    got = values.parse_expression(cell)
    return bool(got) and got["type"] in ("product", "linear", "stepped", "per_unit", "alternatives", "combined", "suspension")


def _fraction_rate(cell: str, head: str) -> bool:
    """A fraction ("2/100") in a column the header calls a rate; elsewhere a fraction can be a condition of the row."""
    return "율" in head and bool(re.fullmatch(r"\d+\s?/\s?[\d,]+", cell))


def _column_brackets(tbl: dict, idx: list[int], n: int) -> bool:
    """Whether row idx[n] is a further header level of ranges ("1년 미만 | 1년 이상 3년 미만 ..." under one merged
    "피보험기간"), decided by structure: a header cell above spans the columns of the ranges, another column's header
    spans both rows, and the cells below those columns are mostly of another kind."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    i, prev = idx[n], idx[n - 1]
    own = [j for j, c in enumerate(rows[i]) if anchor[i][j] and c]
    got = {j: values.parse(rows[i][j]) for j in own}
    ranged = [j for j in own if got[j] and got[j]["type"] == "range"]
    if len(ranged) < 2 or len(ranged) != len(own) or len(idx) <= n + 1:
        return False
    spanned = all(rows[prev][j] and ((j > 0 and rows[prev][j] == rows[prev][j - 1])
                                     or (j + 1 < len(rows[prev]) and rows[prev][j] == rows[prev][j + 1])) for j in ranged)
    held = any(not anchor[i][j] and rows[i][j] and rows[i][j] == rows[prev][j] for j in range(len(rows[i])))
    below = [values.parse(rows[k][j]) for k in idx[n + 1:] for j in ranged if rows[k][j]]
    return spanned and held and bool(below) and sum(1 for v in below if v and v["type"] == "range") * 2 < len(below)


def _repeats(first: list[str], header: list[list[str]]) -> bool:
    """A row under a section title that is a header of its own: it starts like the header before, or declares a unit."""
    same_start = bool(header) and bool(first[0]) and "".join(first[0].split()) == "".join(header[0][0].split())
    return same_start or any(values.declared_unit(c) for c in first if "단위" in c)


def _two_row_head(tbl: dict, idx: list[int]) -> bool:
    """The first two rows are built as a header: the first column's cell spans both, a cell of the first row spans
    several columns, and neither row holds a value."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    a, b = rows[idx[0]], rows[idx[1]]
    return bool(a[0]) and not anchor[idx[1]][0] and b[0] == a[0] and any(x and x == y for x, y in zip(a[1:], a[2:])) \
        and not any(_typed(c) or len(c) > MAX_HEAD_CELL for c in a + b)


def _names_column(tbl: dict, idx: list[int], j: int, v: dict) -> bool:
    """A first cell that reads as a suspension while everything below it is another kind of value, or a cell of words
    across the columns "1차 | 2차 | 3차" number ("영업정지 및 등록취소")."""
    row = tbl["rows"][idx[0]]
    under = _count_header(tbl["rows"][idx[1]])
    if tbl["rows"][idx[1]][j] in under and not re.search(r"\d", row[j]) \
            and row[j] in (row[j - 1], *row[j + 1:j + 2]):
        return True
    below = [values.parse(tbl["rows"][i][j]) for i in idx[1:] if tbl["rows"][i][j]]
    return v["type"] == "suspension" and bool(below) and all(b and b["type"] == "money" for b in below)


def _count_header(row: list[str]) -> set[str]:
    """The cells of a row that number repeated violations from the first ("1회 | 2회 | 3회 이상"), else none."""
    got = {c: int(m[1]) for c in _distinct(row) if (m := RE_COUNT.fullmatch(c))}
    order = list(got.values())
    return set(got) if len(order) >= 2 and order[0] == 1 and order == sorted(set(order)) else set()


def _bracket_head(tbl: dict, idx: list[int]) -> bool:
    """A row of its own brackets ("전년도 생산량 | 15만톤 미만 | 15만톤 이상") over cells of another kind."""
    rows = tbl["rows"]
    if len(idx) < 2 or not rows[idx[0]][0] or _typed(rows[idx[0]][0]):
        return False
    first = rows[idx[0]]
    cols = [j for j, c in enumerate(first) if c and c != first[0]]
    if len({first[j] for j in cols}) < 2 or any((v := values.parse(first[j])) is None or v["type"] != "range"
                                                 for j in cols):
        return False
    below = [values.parse(rows[i][j]) for i in idx[1:] for j in cols if rows[i][j] not in ("", "-")]
    return bool(below) and not any(v and v["type"] == "range" for v in below)


def _sub_header(tbl: dict, idx: list[int], n: int) -> bool:
    """A second header level of one type ("영업정지 1개월 | 영업정지 3개월") under a cell that spans its columns, over
    cells that are never of that type."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    i, prev = idx[n], idx[n - 1]
    own = [j for j in range(len(rows[i])) if anchor[i][j] and rows[i][j]]
    kinds = {v["type"] if (v := values.parse(rows[i][j])) else None for j in own}
    if len(own) < 2 or len(kinds) != 1 or None in kinds or kinds & {"money", "number", "range"}:
        return False
    spanned = all(rows[prev][j] and (j > 0 and rows[prev][j] == rows[prev][j - 1]
                                     or j + 1 < len(rows[prev]) and rows[prev][j] == rows[prev][j + 1]) for j in own)
    below = [values.parse(rows[k][j]) for k in idx[n + 1:] for j in own if rows[k][j] not in ("", "-")]
    return spanned and bool(below) and not any(v and v["type"] in kinds for v in below)


RE_NAMED_FIGURE = re.compile(r"[가-힣]{2,}\s?\d[\d,.]*\s?\S{0,3}\s?(?:이상|이하|미만|초과)")


def _splits_heading(tbl: dict, idx: list[int], n: int) -> bool:
    """Conditions under one heading ("방사밀도" over "인화점 38℃ 미만 | 인화점 38℃ 이상"): the row holds nothing but
    two or more named bounds under one cell of the header, everything beside them is that header merged down, and the
    rows below give figures in those columns."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    i, prev = idx[n], idx[n - 1]
    own = [j for j in range(len(rows[i])) if anchor[i][j] and rows[i][j]]
    if len(own) < 2 or not all(RE_NAMED_FIGURE.fullmatch(" ".join(rows[i][j].split())) for j in own):
        return False
    if len({rows[prev][j] for j in own}) != 1 or not rows[prev][own[0]] or own[-1] - own[0] != len(own) - 1:
        return False
    beside = [j for j in range(len(rows[i])) if j not in own]
    if not beside or not all(rows[i][j] == rows[prev][j] and not anchor[i][j] for j in beside):
        return False
    below = [values.parse(rows[k][j]) for k in idx[n + 1:] for j in own if rows[k][j] not in ("", "-")]
    return bool(below) and any(below)


def _upper_ends(tbl: dict, idx: list[int], n: int) -> bool:
    """A header of brackets written on two lines: "20% 이상 | 40% 이상" over "40% 미만 | 60% 미만" in the same columns,
    with the label of the header merged down both, or nothing under it. Every cell of the second row is an upper end above the lower end of
    its column, and no row below holds a range."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    i, prev = idx[n], idx[n - 1]
    own = [j for j in range(len(rows[i])) if anchor[i][j] and rows[i][j]]
    own = [j for j in own if j]
    if len(own) < 2 or rows[i][0] and (anchor[i][0] or rows[i][0] != rows[prev][0]):
        return False
    for j in own:
        low, high = values.parse(rows[prev][j]), values.parse(rows[i][j])
        if not (low and high and low["type"] == high["type"] == "range" and high["upper"] and not high["lower"]
                and low["lower"] and not low["upper"] and low["unit"] == high["unit"]
                and Fraction(low["lower"]["value"]) < Fraction(high["upper"]["value"])):
            return False
    return not any((v := values.parse(rows[k][j])) and v["type"] == "range" for k in idx[n + 1:] for j in own)


def _asked_pair(row: list[str]) -> bool:
    """A name and what is asked of it, and nothing else in the row: a bounded amount, area or count of things (a grade is
    not one)."""
    pair = _distinct(row)
    if len(pair) != 2 or row[0] != pair[0] or pair[0].strip() == "구분":
        return False
    v = values.parse(" ".join(pair[1].split()))
    return bool(v) and v["type"] == "range" and v.get("unit") not in (None, "급")


RE_BARE_AMOUNT = re.compile(r"^(?:\d[\d,]*[만억](?:\d[\d,]*[천백]?)?|\d[\d,]*천)\s?원?$")    # "2만1천"


RE_CODE_HEAD = re.compile(r"^\d{1,4}(?:[A-Z]|명(?:\s?이상)?)?$")


def _priced_row(row: list[str], over: list[str]) -> bool:
    """Figures of money written in words of ten thousands ("2만1천"), each under a bracket of the row above: the row of
    amounts of that scale, not a further level of names."""
    got = [j for j, c in enumerate(row) if j and RE_BARE_AMOUNT.match(c.strip())]
    return len({row[j] for j in got}) >= 2 and all((v := values.parse(over[j])) and v["type"] == "range" for j in got)


def _code_heads(rows: list[list[str]], anchor: list[list[bool]], prev: int, i: int) -> bool:
    """A row of codes or angles that names the columns of a matrix: its stub is carried down from the header row above,
    one name there spans the figures, and no two of them are alike ("2급" over "1103 | 1104 | 2401")."""
    row = rows[i]
    stub = 0
    while stub < len(row) and not anchor[i][stub] and row[stub] and row[stub] == rows[prev][stub]:
        stub += 1
    if not stub:
        return False
    codes = [c for j, c in enumerate(row) if j >= stub and anchor[i][j]]
    return (len(codes) >= 3 and len(codes) == len(set(codes)) and all(RE_CODE_HEAD.match(c.strip()) for c in codes)
            and all(anchor[i][j] or row[j] == row[j - 1] for j in range(stub, len(row)))
            and len(set(rows[prev][stub:])) == 1 and bool(rows[prev][stub]))


def _page_row(first: list[str], second: list[str], head: list[str]) -> bool:
    """A row of data carried over a page, at the top of a piece: the list numbers go on ("26" over "27") under a column
    that is not headed by a number."""
    number = first[0].strip()
    return number.isdigit() and second[0].strip() == str(int(number) + 1) and not head[0].strip().isdigit()


def _bound_names(row: list[str], over: list[str]) -> bool:
    """"이상 | 미만" under one name that spans both, beside nothing but further column names: the two ends of a bracket
    column, then "1명 | 2명 | …" or "단독가구 | 홑벌이 가구"."""
    if len(row) < 2 or row[0].strip() not in ("이상", "초과") or row[1].strip() not in ("이하", "미만") \
            or over[0] != over[1] or not over[0]:
        return False
    rest = [c.strip() for k, c in enumerate(row[2:], 2) if c.strip() and c != row[k - 1]]
    return len(rest) == len(set(rest)) and all(RE_CODE_HEAD.match(c) or not any(ch.isdigit() for ch in c) for c in rest)


def _two_level_names(rows: list[list[str]], anchor: list[list[bool]], prev: int, i: int, k: int) -> bool:
    """Two rows of names without a figure under group names that span them ("남 자" over "나이 | 나이 | 기간" over
    "연 | 월 | 기간"): the second carries a name of the first down and divides another."""
    row, sub = rows[i], rows[k]
    if any(any(ch.isdigit() for ch in c) for c in (*row, *sub)) or not all(row) or not all(sub):
        return False
    spans = any(not anchor[prev][j] and rows[prev][j] and rows[prev][j] == rows[prev][j - 1]
                for j in range(1, len(rows[prev])))
    carried = [j for j in range(len(sub)) if not anchor[k][j] and sub[j] == row[j]]
    divided = [j for j in range(1, len(sub)) if anchor[k][j] and not anchor[i][j] and row[j] == row[j - 1]]
    return spans and bool(carried) and bool(divided) and max(map(len, (*row, *sub))) <= 30


def _carried_over(rows: list, anchor: list) -> bool:
    """The first row of a piece that follows another table is data carried over, not a header: a single line under
    none of the first names, the numbered items of the row below it, or the same kind of thing as that row in two
    columns or more."""
    if len(rows) < 2 or len(rows[0]) < 4 or rows[0][0].strip():
        return False
    first, second = rows[0], rows[1]
    filled = [j for j, c in enumerate(first) if c.strip() and c != first[j - 1]]
    if len(filled) == 1:
        return filled[0] > 1 and len(first[filled[0]].strip()) > 12
    alike = 0
    for j in filled:
        a, b = first[j].strip(), second[j].strip()
        x, y = values.parse(a), values.parse(b)
        m, n = _item_of(a), _item_of(b)
        if m and n and m[0] == n[0] and n[1] - m[1] in (0, 1) and re.match(r"\d{1,2}[.)]\s", a):
            return True
        u, w = (re.fullmatch(r"\d[\d,.]*\s?([가-힣]{1,4})", t) for t in (a, b))
        alike += bool(b) and anchor[1][j] and (a == b or bool(u and w and u[1] == w[1]) or bool(
            x and y and x["type"] == y["type"] != "range" and x.get("unit") == y.get("unit")))
    return alike >= 2


def _header_count(tbl: dict, idx: list[int], header: list[list[str]]) -> int:
    """Where the header before is taken to hold, a table that starts under its own unit line still has its own."""
    return _read_header_count(tbl, idx, header) or (_declared_head(tbl, idx) if header else 0)


def _read_header_count(tbl: dict, idx: list[int], header: list[list[str]]) -> int:
    rows, anchor = tbl["rows"], tbl["anchor"]
    if len(idx) < 2 or tbl.get("continued") and idx[0] == 0:
        return 0
    first = rows[idx[0]]
    if header and len(header) == 1 and _all_strips(rows) and _strip_names(header[0]) and _strip_names(first) and _strip_values(rows[idx[1]]):
        return 1                                    # the next strip of names over values
    if not header and _asked_pair(first) and (_asked_pair(rows[idx[1]]) or max(map(len, rows[idx[1]][1:]), default=0) > 20):
        return 0                                    # "자본금 | 5천만원 이상" over "창고면적 | 22㎡ 이상": no header
    if not header and idx[0] == 0 and len(idx) >= 3 and _numbers_scale(first):
        return 1                                    # "등급 | 10 | 9 | ... | 2": the figures name the columns
    # "1) 40명 이상 | 감차명령 (10대 감차)" under a header is a row of its list, not a new header
    if header and RE_SUB_ITEM.match(first[0]) and not RE_SUB_ITEM.match(header[0][0]):
        return 0
    if _page_row(first, rows[idx[1]], header[0] if header else [""]):
        return 0
    # under a label merged down from a row of values ("원양수역" beside many engine sizes) a row is one more of its rows
    if header and first[0] and not anchor[idx[0]][0] and first[0] != header[-1][0] and first[0] != header[0][0]:
        return 0
    counts = _count_header(first) | _scores(first)
    # a cell merged over several grades below would be taken for their label: such a table keeps the row as it was
    if any(c.endswith("급") for c in _scores(first)) and any(
            rows[i][j] and rows[i][j] == rows[i][j + 1] and first[j] != first[j + 1]
            for i in idx[1:] for j in range(1, len(first) - 1)):
        counts = _count_header(first)
    if any(j and len(c) > MAX_HEAD_CELL for j, c in enumerate(first)):
        return 0
    # after a label row the header above still holds, unless this row looks like a new header (short labels only,
    # the same first label again, or a declared unit)
    brackets = _bracket_head(tbl, idx)
    if header and not brackets and (any(_typed(c) and c not in counts for c in first) or any(len(c) > 15 for c in first)
                                    and not _repeats(first, header) and not _two_row_head(tbl, idx)):
        return 0
    # "총계 | 67" is a row of data, "대지전압 | 150V 미만" a header of conditions
    if any(j and (v := values.parse(c)) and v["type"] != "range" and c not in counts
           and not _names_column(tbl, idx, j, v) for j, c in enumerate(first)):
        return 0
    n = 1
    while n < min(len(idx), MAX_HEADER):
        i, prev = idx[n], idx[n - 1]
        down = any(not anchor[i][j] and rows[i][j] and rows[i][j] == rows[prev][j] and (j == 0 or anchor[i][j - 1] is False
                   or rows[i][j - 1] != rows[i][j]) for j in range(len(rows[i])))
        words = n < len(idx) - 1 and all(HEADER_WORDS.search(c) for c in rows[i] if c)      # never the last row
        counts = _count_header(rows[i])
        if n < len(idx) - 1 and _code_heads(rows, anchor, prev, i):
            n += 1
            continue
        if n < len(idx) - 1 and _bound_names(rows[i], rows[prev]):
            n += 1
            continue
        if n < len(idx) - 2 and _two_level_names(rows, anchor, prev, i, idx[n + 1]):
            n += 2
            continue
        if n < len(idx) - 1 and _scale_below(rows, anchor, prev, i):
            n += 1
            continue
        if n < len(idx) - 1 and _subdivides(rows, anchor, prev, i):
            n += 1
            continue
        if _priced_row(rows[i], rows[prev]):
            break
        if _upper_ends(tbl, idx, n) or _splits_heading(tbl, idx, n):
            n += 1
            continue
        if (any(_typed(c) and c not in counts for c in rows[i]) or not (down or words or counts)) \
                and not _column_brackets(tbl, idx, n) and not (down and _sub_header(tbl, idx, n)):
            break
        n += 1
    return n


def _scores(row: list[str]) -> set[str]:
    """"등급구분요소 | 1점 | 2점 | 3점": the points name the columns."""
    # "계급 | 1급 | 2급 | 3급": grades name the columns too, where the first cell says they are ranks
    mark = "[점급]" if row and "계급" in "".join(row[0].split()) else "점"
    got = [(c, int(m[1])) for c in _distinct(row[1:]) if (m := re.fullmatch(rf"(\d{{1,2}})\s?{mark}", c))]
    ran = [n for _, n in got]
    steps = {b - a for a, b in zip(ran, ran[1:])}             # "7점 | 6점 | … | 0점" counts down
    if len(got) < 3 or not row[0] or _typed(row[0]) or steps not in ({1}, {-1}):
        return set()
    return {c for c, _ in got}


def _scale_below(rows: list, anchor: list, prev: int, i: int) -> bool:
    """"8 | 10 | 12 | … | 30 이상" under one name across those columns, beside a first cell that runs down into the row."""
    row, above = rows[i], rows[prev]
    if anchor[i][0] or row[0] != above[0] or len(row) < 4 or len(set(above[1:])) != 1 or _typed(above[1]):
        return False
    got = [re.fullmatch(r"(\d+)(?:\s?(?:이상|이하))?", c) for c in _distinct(row[1:])]
    return len(got) >= 3 and all(got) and all(int(a[1]) < int(b[1]) for a, b in zip(got, got[1:]))


def _subdivides(rows: list, anchor: list, prev: int, i: int) -> bool:
    """A further level of names: every cell of the row above that spans columns is split into two or more names that span
    columns themselves or head one, and nothing in the row is a value ("운반 용기" over "내장 용기 | 외장 용기")."""
    above, row = rows[prev], rows[i]
    if any(_typed(c) or len(c) > 12 or not c for c in row):
        return False
    spans, start = [], 0
    for j in range(1, len(above) + 1):
        if j == len(above) or above[j] != above[start]:
            spans.append((start, j))
            start = j
    wide = [(a, b) for a, b in spans if b - a >= 2]
    if not wide or len(wide) != len(spans) or len(row) != len(above):
        return False
    for a, b in wide:
        if len(_distinct(row[a:b])) < 2 or (a and row[a] == row[a - 1]) or (b < len(row) and row[b - 1] == row[b]):
            return False
    return any(row[j] == row[j - 1] and anchor[i][j - 1] for j in range(1, len(row)))


def _distinct(cells) -> list[str]:
    out: list[str] = []
    for c in cells:
        if c and (not out or out[-1] != c):
            out.append(c)
    return out


def _unique(paths) -> list[list[str]]:
    out: list[list[str]] = []
    for p in paths:
        if p not in out:
            out.append(p)
    return out


def _span(grid: list[list[str]], anchor: list[list[bool]], i: int, j: int) -> tuple[int, int]:
    """(rows, columns) a merged cell covers from its first position."""
    cs = 1
    while j + cs < len(grid[i]) and not anchor[i][j + cs] and grid[i][j + cs] == grid[i][j]:
        cs += 1
    rs = 1
    while i + rs < len(grid) and not anchor[i + rs][j] and grid[i + rs][j] == grid[i][j]:
        rs += 1
    return rs, cs


# a number that states a condition or an order ("5년 이상", "1일당", "2차", "1등급"): it does not say what the cell measures
RE_CONDITION = re.compile(r"\d[\d,.]*\s?(?:[가-힣㎡㎥㎏㎞A-Za-z%]{0,4}?\s?(?:이상|초과|이하|미만|이내|부터|까지|당|[~∼～])"
                          r"|차|회(?!수)|등급|급|종|호|류|단계)")
OTHER_KIND = re.compile(r"인원|정원|사람|수량|개수|건수|대수|횟수|회수|점수|배점|평점|면적|넓이|중량|무게|거리|길이|높이|용량|부피|용적"
                        r"|연도|년도|기간|일수|개월수|연수|시간|연령|나이|번호|순위|등급|호수|세대수|학점|마력|출력|전압|㎡|㎥|㎏|㎞"
                        r"|[가-힣]\s수$|^수$|^\(?(?:명|점|회|개|대|건|세|년|개월|월|일|호|층)\)?$"
                        r"|\((?:명|점|회|개|대|건|세|년|개월|일|톤|kg|km|m)\)")
NOT_AN_AMOUNT = re.compile("율|률|비율|퍼센트|%|계수|지수|배수|배율")
MAX_LABEL = 25                      # a longer row key is prose about the case, not the name of a quantity


def _names_other(labels: list[str], unit: str) -> bool:
    """Whether a header or row key of a cell names another unit or another kind of quantity than the caption's."""
    kind = "money" if unit in values.MONEY_SCALE else values.unit_kind(values.RATE_WORDS.get(unit, unit))
    other = NOT_AN_AMOUNT if kind == "money" else UNIT_WORDS["money"]
    for label in labels:
        s = " ".join(RE_CONDITION.sub(" ", label).split())
        declared = values.declared_unit(s)
        if declared and declared[0] != unit:
            return True
        if len(s) > MAX_LABEL:
            continue
        if kind in UNIT_WORDS:
            s = UNIT_WORDS[kind].sub(" ", s).strip()
        if OTHER_KIND.search(s) or other.search(s):
            return True
    return False


def _declares_another(tbl: dict, unit: str) -> bool:
    """Whether a cell of the table declares another unit ("(단위: 원)" beside a "(단위: 백만원)"): the caption then does
    not speak for the whole table, and which column it speaks for is not known."""
    return any(m[1].strip() != unit for c in {c for r in tbl["rows"] for c in r if "단위" in c}
               for m in values.RE_DECLARED.finditer(c))


# one column holds both: "경고, 영업정지 1월"; "4만원, ... 수수료액의 50퍼센트"
SAME_COLUMN = {"suspension": "action", "stepped": "money", "product": "money"}


def _alike(lines: list[str]) -> bool:
    """Every paragraph is a value of one type, a dash standing for none."""
    got = [values.parse(x) or values.parse_measured(x) or _computed(x) for x in lines if x not in ("", "-", "－", "·", "ㆍ")]
    return bool(got) and all(got) and len({SAME_COLUMN.get(v["type"], v["type"]) for v in got}) == 1


def _computed(line: str) -> dict | None:
    got = values.parse_expression(line)
    return got if got and got["type"] in ("stepped", "product") else None


RE_HEAD_WORD = re.compile("영업|사업|업무|조업|직무|지정|허가|등록|면허|인증|승인|자격")
RE_TAIL_WORD = re.compile("(?:정지|취소|폐쇄|말소)(?:$|\\s)")


def _rejoined(lines: list[str]) -> list[str]:
    """Lines of a cell with a sanction and its period, broken apart by wrapping ("영업정지" / "180일"), put together,
    when that leaves lines which are all values; otherwise the lines as they are."""
    out: list[str] = []
    for x in lines:
        if out and RE_HEAD_WORD.fullmatch(out[-1]) and RE_TAIL_WORD.match(x):       # "영업" / "정지" in a narrow cell
            out[-1] += " " + x
        elif out and re.fullmatch(r"\d+\s?(?:일|개월|월|년)", x) and re.search(rf"(?:{values.LASTING})$", out[-1]):
            out[-1] += " " + x
        else:
            out.append(x)
    return out if _alike(out) else lines


def _per_unit(lines: list[str]) -> bool:
    return all((v := values.parse(x)) and v.get("per") for x in lines if x not in ("", "-", "－", "·", "ㆍ"))


def _beside(multi: dict[int, list[str]], places: dict[int, list[str]]) -> dict[int, list[str]]:
    """A column of values with fewer lines than a fuller one, laid beside it by the empty lines the file keeps: every
    line of its own stands on a line of the other, over the same number of lines. It gets "" where it has none."""
    out = dict(multi)
    for j, own in places.items():
        at = {p for p, x in enumerate(own) if x}
        if not _alike([x for x in own if x]):
            continue
        for k, ls in sorted(multi.items()):
            full = places.get(k, ls)
            beside = [p for p, x in enumerate(full) if x]
            if k != j and len(full) == len(own) and at < set(beside) and _alike(ls):
                out[j] = [own[p] for p in beside]
                break
    return out


def _open_ended(multi: dict) -> dict:
    """Upper ends written one line short, the last bracket having none ("50 이하 … 9,000 이하" beside "(empty) | 50 초과
    … 9,000 초과"): a dash closes the column, only where every upper end meets the lower end on the line after it."""
    for low, ls in multi.items():
        lows = [values.parse(x) for x in ls[1:]]
        if ls[:1] != [""] or not all(v and v["type"] == "range" and v["lower"] and not v["upper"] for v in lows):
            continue
        for up, own in multi.items():
            ups = [values.parse(x) for x in own]
            if len(own) == len(lows) >= 2 and all(
                    a and a["type"] == "range" and a["upper"] and not a["lower"] and a["unit"] == b["unit"]
                    and a["upper"]["value"] == b["lower"]["value"] and a["upper"]["closed"] != b["lower"]["closed"]
                    for a, b in zip(ups, lows)):
                return {**multi, up: [*own, "-"]}
    return multi


# how a list inside one cell numbers its items
ITEM_MARKS = (r"\d+\)", r"\d+\.", r"[가-하]\)", r"[가-하]\.", r"\(\d+\)")


def _leaf_items(lines: list[str], n: int) -> list[str] | None:
    """The n leaves of a list with sub-items in one cell ("4. …", "가. …", "나. …", "1) …", "2) …"), each with the
    items it stands under, when the values are as many as the leaves. Every line must be a numbered item, and an item
    with items under it has no value of its own."""
    levels = [_level(x) for x in lines]
    if None in levels or len(set(levels)) < 2:
        return None
    stack: list[tuple[int, str]] = []
    out = []
    for i, (level, line) in enumerate(zip(levels, lines)):
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, line))
        if (i + 1 == len(lines) or levels[i + 1] <= level) and not re.match(r"\S+\s*삭제", line):
            out.append(" ".join(x for _, x in stack))
    return out if len(out) == n else None


def _nested_leaves(lines: list[str], n: int) -> list[str] | None:
    """As `_leaf_items`, where the depth of a mark is told by where its count starts, not by its style: "1)" under
    "나)" under "2)". Every line must be numbered and go on from a list in force or start one."""
    stack: list[tuple] = []                         # (style, number, line)
    deeper, paths = [], []
    for line in lines:
        m, item = RE_MARK.match(line), _item_of(line)
        if not m or not item:
            return None
        style, number = _mark_of(m), item[1]
        at = next((k for k in range(len(stack) - 1, -1, -1) if stack[k][0] == style), None)
        if number > 1 and at is not None and number - stack[at][1] in (0, 1):
            del stack[at:]
        elif number != 1 and stack:
            return None
        deeper.append(len(stack))
        stack.append((style, number, line))
        paths.append(" ".join(x[2] for x in stack))
    out = [p for i, p in enumerate(paths) if i + 1 == len(paths) or deeper[i + 1] <= deeper[i]]
    return out if len(out) == n else None


RE_LONG_NUMBER = re.compile(r"(\d{3,4})\.\s")                          # "118. 결절성 홍반"


def _mark_at(line: str) -> tuple[int, int] | None:
    """(level, number) of a line that begins with a list mark, items numbered in the hundreds included."""
    if m := RE_LONG_NUMBER.match(line):
        return (0, int(m[1]))
    return _item_of(line) if _level(line) is not None else None


def _under_titles(lines: list[str], at: list[int]) -> list[str] | None:
    """Each item of a numbered list (the lines at `at`) with the outer titles it stands under: an outer mark ("나.")
    ends the title before it and heads the items that follow. None where the marks do not say whose item a line is:
    outer numbers that skip, or items that count from one again with no outer title between."""
    level = _level(lines[at[0]])
    heads = {j for j, x in enumerate(lines)
             if j not in at and level is not None and (got := _mark_at(x)) and got[0] < level}
    preamble: list[str] = []
    stack: list[list] = []                          # [level, number, lines] of the titles in force
    item: list[str] | None = None
    out: list[list[str]] = []
    last = None
    for j, line in enumerate(lines):
        if j in heads:
            own = _mark_at(line)
            ended = None
            while stack and stack[-1][0] >= own[0]:
                ended = stack.pop()
            if ended and ended[0] == own[0] and own[1] != ended[1] + 1:
                return None
            stack.append([own[0], own[1], [line]])
            item, last = None, 0
        elif j in at:
            own = _item_of(line)
            if own and last is not None and (own[1] <= last or not last and own[1] != 1):
                return None
            last = own[1] if own else None
            item = [line]
            out.append([*preamble, *(x for t in stack for x in t[2]), item])
        elif item is not None:
            item.append(line)
        else:
            (stack[-1][2] if stack else preamble).append(line)
    return [" ".join(x if isinstance(x, str) else " ".join(x) for x in parts) for parts in out]


def _label_parts(lines: list[str], n: int) -> list[str] | None:
    """The n items of a cell of words that stands beside n values, or None when it is one label.

    A numbered list is cut at its numbers (text before the first one belongs to every item; a deleted item has no
    value). Without numbers the lines are the items, unless they are one label wrapped or written downwards."""
    for mark in ITEM_MARKS:
        at = [i for i, x in enumerate(lines) if re.match(mark, x)]
        if len(at) < 2:
            continue
        kept = [i for i in at if not re.match(mark + r"\s*삭제", lines[i])]
        if len(kept) != n:
            return _leaf_items(lines, n)
        whole = _under_titles(lines, at)
        if whole:
            return [x for i, x in zip(at, whole) if i in kept]
        # numbers that repeat under other marks ("2)" … "가)" "1)" "2)"): the leaves of the list, if as many as values
        joined: list[str] = []
        for x in lines:                                 # "(Grade Ⅲ+)" closes the line before it
            if joined and x.startswith("(") and _level(x) is None:
                joined[-1] += " " + x
            else:
                joined.append(x)
        return _nested_leaves(joined, n) or False
    letters = lines == list("가나다라마바사아자차카타파하"[:len(lines)])       # grades, not one word written downwards
    wrapped = not letters and all(len(x) <= 2 for x in lines) or any(re.match(r"\(|제\s?\d", x) for x in lines[1:])
    levels = [_level(x) for x in lines]
    chain = None not in levels and len(levels) > 1 and all(a < b for a, b in zip(levels, levels[1:]))
    return lines if len(lines) == n and not wrapped and not chain and not _one_name(lines) else None


# a line that stops in the middle of a phrase ("무기성분 및" / "유해물질"), and a last line that names no item by itself
RE_UNFINISHED = re.compile(r"(?:(?:^|\s)(?:및|또는|혹은)|장애물의|성과)$")
RE_HEAD_NOUN = re.compile(r"형태|면허|표지|거리|규모")


def _one_name(lines: list[str]) -> bool:
    """The lines of one name wrapped in a narrow cell, not as many names."""
    return any(RE_UNFINISHED.search(x) for x in lines[:-1]) or bool(RE_HEAD_NOUN.fullmatch(lines[-1]))


def _name_beside_lists(same: dict, by_lines: list[int]) -> list[int]:
    """Unmarked words cut by their lines where every other cut column is a numbered list of words: the requirements
    "가. … 나. …" of one business do not prove that "전문 소방시설" / "설계업" are two businesses."""
    others = [parts for j, parts in same.items() if j not in by_lines and len(set(parts)) > 1]
    if not others or not all(RE_ITEM_MARK.match(x) for parts in others for x in parts if x):
        return []
    return [j for j in by_lines if len(set(same[j])) > 1 and not all(re.search(r"\d", x) for x in same[j])]


def _shared_by_items(row: list[str], multi: dict, same: dict, whole: list[int]) -> bool:
    """Beside a numbered list and as many amounts, a cell that says one quantity ("1점", "1kg 이상") speaks of every
    item: it does not stand for one row only."""
    numbered = any(sum(bool(re.match(mark, x)) for x in multi[j]) == len(same[j])
                   for j in same for mark in ITEM_MARKS[:1])
    amounts_only = all(all((v := values.parse(x)) and v["type"] == "number" for x in ls)
                       for ls in same.values() if _alike(ls))
    return numbered and amounts_only and all(
        (v := values.parse(row[j]))["type"] == "quantity" or v["type"] == "range" and v["of_kind"] == "quantity"
        for j in whole)


def _halves(multi: dict[int, list[str]]) -> list[tuple[int, int]] | None:
    """(left column, right column) pairs of of a table laid out in two halves ("매출액 | 기준금액 | 매출액 | 기준금액") whose
    halves hold different numbers of lines. Proved by the figures: each half starts with a column of brackets and holds
    another column, all of a half have one number of lines, and the scale of the right half begins where the left one
    ends."""
    cols = sorted(multi)
    if len(cols) < 4 or len(cols) % 2 or not all(_alike(multi[j]) for j in cols):
        return None
    left, right = cols[:len(cols) // 2], cols[len(cols) // 2:]
    n, m = len(multi[left[0]]), len(multi[right[0]])
    if n == m or any(len(multi[j]) != n for j in left) or any(len(multi[j]) != m for j in right):
        return None
    before, after = values.parse(multi[left[0]][-1]), values.parse(multi[right[0]][0])
    if not (before and after and before["type"] == after["type"] == "range" and before["upper"] and after["lower"]
            and before["upper"]["value"] == after["lower"]["value"] and m < n):
        return None
    return list(zip(left, right))


def unstack(block: dict) -> tuple[dict, list[tuple[int, int | None]], dict[int, int]]:
    """A row whose cells hold parallel paragraphs (26 grades beside 26 brackets beside 26 amounts) as that many rows.

    Only when the columns of values have the same number (two or more) of paragraphs, each column's parts type alike,
    at least two cells have that number, and no other cell of the row is a single value (whose row it would be is not
    known). A cell that is one value as a whole ("10만원 이상 / 50만원 미만" on two lines) is not cut. Returns the block
    with those rows expanded, (source row, part or None) per row, and source row -> number of parts."""
    rows, anchor, paras = block["rows"], block["anchor"], block.get("paras") or {}
    places = block.get("places") or {}
    out_rows, out_anchor, origin, done = [], [], [], {}
    split: dict[str, list[str]] = {}                # a split label -> its lines, so an item below it can name it
    moved: dict[tuple[int, int], int] = {}          # (row, column) laid out elsewhere -> the column it stands in
    for i, row in enumerate(rows):
        cells = [j for j in range(len(row)) if anchor[i][j] and row[j]]
        multi = {j: _rejoined(paras[f"{i},{j}"]) for j in cells if f"{i},{j}" in paras and values.parse(row[j]) is None}
        multi = _beside(multi, {j: places[f"{i},{j}"] for j in cells if f"{i},{j}" in places})
        multi = _open_ended(_staggered(multi))
        counts = {len(ls) for ls in multi.values() if _alike(ls)}
        if len(counts) > 1:         # a column of charges per unit need not have a line for every bracket
            counts = {len(ls) for ls in multi.values() if _alike(ls) and not _per_unit(ls)}
        halves = _halves(multi) if len(counts) == 2 else None
        if halves:
            counts = {max(counts)}
        n = counts.pop() if len(counts) == 1 else 0
        same = {}                                   # column -> its n parts
        unsure = False                              # a list whose items cannot be told apart
        by_lines = []                               # columns of words cut at their lines, no marks to go by
        named = 0                                   # cells whose lines proved to be one name, not parts
        for j, ls in multi.items() if n else []:
            if _alike(ls):                          # the shorter half stands on rows of its own below
                got = ls if len(ls) == n or halves and j in dict((r, l) for l, r in halves) else None
            elif any(values.parse(x) for x in ls) and len(ls) == n:
                got = ls                            # values with words among them: refused below
            else:
                got = _label_parts(ls, n)
                named += got is None and len(ls) == n and _one_name(ls)
                unsure = unsure or got is False
                if got is ls:
                    by_lines.append(j)
            if got:
                same[j] = got
                if got is not ls:
                    for part in got:
                        at = [a for a, x in enumerate(ls) if _level(x) is not None and part.endswith(x)]
                        first = next((a for a, x in enumerate(ls) if a and _level(x) == _level(ls[at[0]])), 0) \
                            if at else 0
                        if first:
                            split[f"split {len(split)}"] = [*ls[:first], ls[at[0]]]
        for j in _name_beside_lists(same, by_lines):
            del same[j]
            named += 1
        # a column is values of one type or labels; values with labels among them are not parallel lines
        mixed = any(not _alike(parts) and any(values.parse(x) for x in parts) for parts in same.values())
        # beside empty lines, a cell left whole that lists more lines of figures says there are more brackets than n
        short = any(f"{i},{j}" in places for j in cells) and any(
            len(ls := paras.get(f"{i},{j}", [])) > n and all(re.search(r"\d", x) for x in ls) for j in cells if j not in same)
        whole = [j for j in cells if j not in same and values.parse(row[j]) is not None]
        if whole and _shared_by_items(row, multi, same, whole):
            whole = []
        # a name set aside still counts towards the two cells that show the row to be several
        if not same or len(same) + named < 2 or mixed or short or whole or unsure:
            out_rows.append(row)
            out_anchor.append(anchor[i])
            origin.append((i, None))
            continue
        owner, last = [], 0
        for j in range(len(row)):
            last = j if anchor[i][j] or j == 0 or row[j] != row[j - 1] else last
            owner.append(last)
        rights = {right for _, right in halves or []}
        short_n = len(same[halves[0][1]]) if halves else 0
        for k in range(n):
            out_rows.append([same[owner[j]][k] if owner[j] in same and owner[j] not in rights \
                else "" if owner[j] in rights else row[j] for j in range(len(row))])
            out_anchor.append([anchor[i][j] and (owner[j] in same or k == 0) for j in range(len(row))])
            if halves:                              # the columns of the right half are empty beside the left one
                for _, right in halves:
                    out_anchor[-1][right] = False
            origin.append((i, k))
        for k in range(short_n):                    # then the right half, in the columns of the left one
            line = ["" for _ in row]
            first = [False for _ in row]
            for left, right in halves:
                for j in range(len(row)):
                    if owner[j] == left:
                        line[j], first[j] = same[right][k], anchor[i][j]
                moved[len(out_rows), left] = right
            out_rows.append(line)
            out_anchor.append(first)
            origin.append((i, n + k))
        done[i] = n + short_n
    return {**block, "rows": out_rows, "anchor": out_anchor, **({"paras": {**paras, **split}} if split else {}),
            **({"moved": moved} if moved else {})}, \
        origin, done


def _staggered(multi: dict) -> dict:
    """Brackets written as a column of lower ends beside a column of upper ends, where the first or the last bracket has
    one end only and the lower ends are therefore fewer lines. Each lower end is put on the line whose predecessor ends
    where it begins (the first line if it begins below the first upper end), a dash on the others. Only when every
    lower end finds its line this way; otherwise the columns as they are."""
    got = {j: [values.parse(x) or values.parse_measured(x) for x in ls] for j, ls in multi.items()}
    ends = {j: vs for j, vs in got.items() if len(vs) > 1 and all(v and v["type"] == "range" for v in vs)}
    lows = [j for j, vs in ends.items() if all(v["lower"] and not v["upper"] for v in vs)]
    ups = [j for j, vs in ends.items() if all(v["upper"] and not v["lower"] for v in vs[:-1])]
    if len(lows) != 1 or len(ups) != 1:
        return multi
    low, up = ends[lows[0]], ends[ups[0]]
    n = len(up)
    if not len(low) < n <= len(low) + 2 or len({v["unit"] for v in low + up}) != 1:
        return multi

    def follows(k: int, v: dict) -> bool:
        a, b = up[k - 1]["upper"], v["lower"]
        return bool(a) and a["value"] == b["value"] and a["closed"] != b["closed"]

    start = 1 if follows(1, low[0]) else 0
    if not start and not (up[0]["upper"] and Fraction(low[0]["lower"]["value"]) < Fraction(up[0]["upper"]["value"])):
        return multi
    if start + len(low) > n or not all(follows(start + k, v) for k, v in enumerate(low) if start + k):
        return multi
    if up[-1]["lower"] and (start + len(low) == n or not follows(n - 1, up[-1])):
        return multi
    lines = ["-"] * start + multi[lows[0]] + ["-"] * (n - start - len(low))
    return {**multi, lows[0]: lines}


def _key_span(head: list[list[str]], width: int, body: list[list[str]]) -> int:
    """How many first columns one header cell covers ("구분" over two columns): they are all row keys, unless a column
    after the first holds numbers or amounts under it (then the cell groups value columns: "남자" over age and factor)."""
    n = 1
    while n < width and head and all(n < len(h) and h[n] and h[n] == h[0] for h in head):
        n += 1
    # "시설기준 | 시설기준 | 비고": with only remarks beside it, the cell heads the content itself
    if n > 1 and n < width and all(RE_REMARK.match(head[-1][j].strip()) for j in range(n, width)):
        return 1
    # one header row with a second group further right: these cells group values, the first is not a stub
    grouped = len(head) == 1 and any(head[0][j] and head[0][j] == head[0][j - 1] for j in range(n + 1, width))
    held = any((v := values.parse(r[j])) and v["type"] != "range" for r in body for j in range(1, n))
    # "22㎡ 이상" running on past the cell's columns is content, not a second row key
    runs_on = n < width and any(j and _typed(r[j]) and r[j] == r[n] for r in body for j in range(1, n))
    return n if n < width and not held and not grouped and not runs_on else 1


# "기준금액 (원/일)", "기준가격 (원/톤)": the money and what it is the price of
RE_WON_PER = re.compile(r"[(（]\s?((?:천|만|십만|백만|천만|억)?원)\s?/\s?([^)）/]{1,12}?)\s?[)）]")
RE_AMOUNT_HEAD = re.compile("금액|과징금|과태료|수수료|부담금")


def _priced(v: dict, col_head: str, labels: list[str]) -> dict | None:
    """A bare number as money per unit, where the column header or the row's labels name exactly one "(원/…)"."""
    found = {(m[1], m[2], m[0], source) for source, text in (("header", col_head), ("row", " ".join(labels)))
             for m in RE_WON_PER.finditer(text)}
    if len({f[:2] for f in found}) != 1:
        return None
    unit, per, words, source = sorted(found)[0]
    scale = values.MONEY_SCALE[unit]
    return {"type": "money", "value": values.fmt(Fraction(v["value"]) * scale), "unit": "원", "scale": scale,
            "per": per, "unit_from": {"source": source, "text": words}}


def _amounts_first(tbl: dict, body: list[int], col_head: list[str], caption: tuple[str, str] | None = None) -> int:
    """How many first columns give the amount of a table that lists its brackets after it ("업무정지 1일에 해당하는
    과징금의 금액(단위: 만원) | 총매출금액: 20 이상 | 50 미만"), else 0. Proved by the header naming an amount of money
    in a declared unit (the header's, else the
    caption's) over numbers only, and every later column sharing one name over ranges only, in every row."""
    rows, width = tbl["rows"], len(col_head)
    got = [[values.parse(rows[i][j]) if rows[i][j] else None for j in range(width)] for i in body]
    n = 0
    while n < width - 1:
        unit = values.declared_unit(col_head[n]) or caption
        if not (unit and unit[0] in values.MONEY_SCALE and RE_AMOUNT_HEAD.search(col_head[n])
                and all(row[n] and row[n]["type"] in ("number", "money") for row in got)):
            break
        n += 1
    if not n or len(body) < 3 or len(set(col_head[n:])) != 1 or not col_head[n]:
        return 0
    for i, row in zip(body, got):
        if not any(row[n:]) or any(rows[i][j] and (not row[j] or row[j]["type"] != "range") for j in range(n, width)):
            return 0
    return n


def _group_after_stubs(head: list[list[str]], width: int) -> tuple[int, int] | None:
    """(first, past last) of the first column group with names of its own under it, when every column before it has
    one header cell down all header rows ("시·도 | 시·군 | 지역 및 등급: 가 나 다"): the group holds what is given."""
    if len(head) < 2:
        return None
    top = head[0]
    for g in range(1, width - 1):
        if any(h[g - 1] != top[g - 1] for h in head):
            return None
        end = g + 1
        while end < width and top[end] == top[g]:
            end += 1
        if top[g] and end - g > 1 and top[g] != top[g - 1] and len({head[-1][j] for j in range(g, end)}) > 1:
            return g, end
    return None


def _level(label: str) -> int | None:
    return next((n for n, mark in enumerate(ITEM_LEVELS) if mark.match(label)), None)


def _nested_items(tbl: dict, body: list[int], k: int) -> bool:
    """Whether every cell of column k is an item of one level below the items every cell of column k - 1 is: the
    numbering then shows that column k names rows too."""
    got = [{_level(tbl["rows"][i][j]) for i in body if tbl["anchor"][i][j] and tbl["rows"][i][j]} for j in (k - 1, k)]
    count = sum(1 for i in body if tbl["anchor"][i][k] and tbl["rows"][i][k])
    return count > 1 and len(got[1]) == 1 and None not in got[0] | got[1] and bool(got[0]) and max(got[0]) < min(got[1])


def _goes_on(label: str) -> bool:
    """An item that is not the first of its list ("9)", "나.")."""
    level = _level(label)
    if level is None:
        return False
    mark = ITEM_LEVELS[level].match(label)[0].strip("().")
    return int(mark) > 1 if mark.isdigit() else mark != "가"


def _filled(tbl: dict, body: list[int], n_key: int, carry: dict[int, str]) -> dict[int, list[str]]:
    """Row -> its key cells, a blank one (a merged label broken off at a page) taking the label above it when the
    list to its right goes on. `carry` holds the labels in force and is kept for the next run under the same header."""
    out = {}
    for i in body:
        row = list(tbl["rows"][i][:n_key])
        for k in range(n_key):
            if row[k]:
                if carry.get(k) != row[k]:
                    for j in [j for j in carry if j >= k]:
                        del carry[j]
                    carry[k] = row[k]
            elif k in carry and _goes_on(next((c for c in row[k + 1:] if c), "")):
                row[k] = carry[k]
        out[i] = row
    return out


def _name_starts(header: list[list[str]]) -> list[int]:
    """The columns at which the name a header gives changes."""
    names = list(zip(*header))
    return [k for k in range(len(names)) if k == 0 or names[k] != names[k - 1]]


def _placed(tbl: dict, idx: list[int], header: list[list[str]]) -> dict[int, int] | None:
    """Name -> the most cells a row puts under it, or None when a cell lies across the border of a name: it begins or
    ends inside one name and reaches into another."""
    starts = _name_starts(header)
    borders = {*starts, len(header[-1])}
    most: dict[int, int] = {}
    for i in idx:
        here: dict[int, int] = {}
        for j, c in enumerate(tbl["rows"][i]):
            if not tbl["anchor"][i][j] or not c:
                continue
            end = j + _span(tbl["rows"], tbl["anchor"], i, j)[1]
            if any(j < k < end for k in starts) and not {j, end} <= borders:
                return None
            name = max(k for k in starts if k <= j)
            here[name] = here.get(name, 0) + 1
        for k, n in here.items():
            most[k] = max(most.get(k, 0), n)
    return most


def _kinds(tbl: dict, body: list[int]) -> dict[int, set[bool]]:
    """Column -> whether its cells hold values, words or both."""
    out: dict[int, set[bool]] = {}
    for i in body:
        for j, c in enumerate(tbl["rows"][i]):
            if tbl["anchor"][i][j] and c not in ("", "-"):
                out.setdefault(j, set()).add(values.parse(c) is not None)
    return out


def _fits(tbl: dict, idx: list[int], header: list[list[str]], layout: dict | None) -> bool:
    """Whether an earlier table's header can name these columns: as wide, no cell across the border of two names or
    more cells under one name than the header has named there, and columns of the same kind (the first column, and at
    least half of them all; code numbers aside)."""
    if len(header[-1]) != len(tbl["rows"][idx[0]]):
        return False
    if layout is None:                              # a header standing alone: it has named no rows yet
        return True
    placed = _placed(tbl, idx, header)
    if placed is None or any(n > max(1, layout["placed"].get(k, 0)) for k, n in placed.items()):
        return False
    kinds = _kinds(tbl, idx)
    shared = [j for j in kinds.keys() & layout["kinds"].keys()
              if not ORDINAL_HEAD.search("".join(h[j] for h in header).replace(" ", ""))]
    other = [j for j in shared if not kinds[j] & layout["kinds"][j]]
    return 0 not in other and len(other) * 2 <= len(shared)


def _path(parents: dict[int, list[str]], row: list[str], n_key: int) -> list[str]:
    """The row key from the outermost name in: each key column after the items above its own."""
    return _distinct(x for k in range(n_key) for x in [*parents.get(k, []), row[k]])


def _before_items(label: str, lines: dict[str, list[str]], level: int | None) -> str:
    """A parent's label without the items of its own that stand in its cell: "바. ... 때 / 1) ... 때" heads "4) ..." of a
    later row as "바. ... 때" only, for "1)" is that item's sibling."""
    got = lines.get(" ".join(label.split()))
    if level is None or not got:
        return label
    at = next((n for n, x in enumerate(got[1:], 1) if _level(x) == level), None)
    return label if at is None else " ".join(" ".join(got[:at]).split())


def _parents(tbl: dict, body: list[int], n_key: int) -> dict[int, dict[int, list[str]]]:
    """Row -> the items above it in the list its own item belongs to: "1) ..." under "가. ..." in an earlier row."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    lines = {" ".join(" ".join(x).split()): x for x in (tbl.get("paras") or {}).values()}
    stack: list[tuple[int, int, str]] = []                     # (column, level, label)
    out: dict[int, dict[int, list[str]]] = {}
    for i in body:
        for k in [j for j in range(n_key) if anchor[i][j] and rows[i][j]]:
            label = rows[i][k]
            level = next((n for n, mark in enumerate(ITEM_LEVELS) if mark.match(label)), None)
            stack = [s for s in stack if s[0] < k or s[0] == k and level is not None and s[1] < level]
            # each item above is read without the sisters of the item that follows it in the chain: "20. … 가. …" in one
            # cell heads "나. …" of a later row, and what stands under that, as "20. …" only
            chain = [(s[1], s[2]) for s in stack if s[0] == k] + [(level, label)]
            out.setdefault(i, {})[k] = [_before_items(above, lines, below if below is not None and _goes_on(item)
                                                      else None)
                                        for (_, above), (below, item) in zip(chain, chain[1:])]
            if level is not None:
                stack.append((k, level, label))
    # a row that only continues a merged label keeps that label's parents
    for a, i in zip(body, body[1:]):
        if i not in out and a in out:
            out[i] = out[a]
    return out


def _formula_rows(tbl: dict) -> dict[int, str]:
    """Row -> why its numbers cannot be read alone: it holds an operator of a formula drawn in cells. A table of
    marks has no operators: "×" beside "○", or "×" in three or more cells of a table without "="."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    cells = [c.strip() for r, a in zip(rows, anchor) for c, first in zip(r, a) if first]
    marks = any(c in ("○", "◯") for c in cells) or cells.count("×") >= 3 and not any("=" in c for c in cells)
    return {i: DOUBT_FORMULA for i, r in enumerate(rows)
            if any(len(c) <= 40 and RE_OPERATOR.search(c) and not (marks and c.strip() == "×") for c in r)}


def _beside_equation(row: list[str], j: int, cs: int) -> bool:
    """The cell next to one that is an equation object and hardly anything else."""
    near = [row[k] for k in (j - 1, j + cs) if 0 <= k < len(row)]
    return any("⟦equation" in c and len(RE_EQUATION.sub("", c).strip()) <= 10 for c in near)


RE_PERIOD_ALONE = re.compile(r"^\(\s?(\d+)\s?(개월|일|년)\s?\)$")
RE_SANCTION_NAME = re.compile(rf"^(?:[가-힣]{{1,8}}\s?){{0,3}}?(?:{values.LASTING})$")


def _named_above(cells: list[dict]) -> None:
    """"(90일)" under an item whose cell in the same column names the sanction ("다. … 사업일부정지", "1) … (180일)"):
    the sanction of the parent item for that period. Only with the parent among the row's own labels and nothing but
    such periods between the two."""
    columns: dict[int, list[dict]] = {}
    for c in cells:
        if c["role"] == "value":
            columns.setdefault(c["c"], []).append(c)
    for column in columns.values():
        above: tuple[str, list[str], int] | None = None         # name, labels of its row, last row of the run
        for c in sorted(column, key=lambda c: c["r"]):
            flat = " ".join(c["literal"].split())
            m = RE_PERIOD_ALONE.match(flat)
            if m and above and c["value"] is None and not c.get("doubt") and c["r"] == above[2] + 1 \
                    and above[1][0] in c.get("row_key", [])[:-1]:
                c["value"] = {"type": "suspension", "action": above[0].replace(" ", ""),
                              "period": [{"value": m[1], "unit": m[2]}], "action_from": "parent item"}
                above = (above[0], above[1], c["r"] + c["rs"] - 1)
            elif RE_SANCTION_NAME.match(flat) and c.get("row_key"):
                above = (flat, c["row_key"], c["r"] + c["rs"] - 1)
            else:
                above = None


def _untype_digit_strings(cells: list[dict]) -> None:
    """Bare digits that write a code, not a quantity, are left untyped: the item numbers of a budget classification
    ("과목" over 관, 항, 목), and every run of digits in a column that writes some with a leading zero ("06", "051"; a
    rate written without its point, "500" beside "024")."""
    zeros = {c["c"] for c in cells if c["role"] != "header" and RE_LEADING_ZERO.fullmatch(c["literal"].strip())}
    for c in cells:
        if c["value"] and c["value"]["type"] in ("number", "quantity", "money", "rate", "foreign_money") \
                and RE_DIGITS.fullmatch(c["literal"].strip()):
            names = ["".join(x.split()) for x in c.get("columns") or []]
            if c["c"] in zeros or "과목" in names and names[-1] in BUDGET_ITEMS:
                c["value"] = None


def _band_heads(cells: list[dict]) -> None:
    """Column headers "1개월 이하 | 2개월 이하 | 3개월 이하 | 3개월 초과": the last, open one begins where the one before
    it ends, so the columns cut one scale and each upper end after the first begins where the previous one ends. The
    begin is written into the range (word "implied"); without that open last column nothing is added."""
    rows: dict[int, list[dict]] = {}
    for c in cells:
        if c["role"] == "header" and (c["value"] or {}).get("type") == "range":
            rows.setdefault(c["r"], []).append(c)
    for row in rows.values():
        got = [c["value"] for c in sorted(row, key=lambda c: c["c"])]
        *ups, last = got
        if len(ups) < 2 or len({v.get("unit") for v in got}) != 1 or len({v.get("of") for v in got}) != 1 \
                or not all(v["upper"] and not v["lower"] for v in ups) or not last["lower"] or last["upper"]:
            continue
        ends = [Fraction(v["upper"]["value"]) for v in ups]
        if ends != sorted(set(ends)) or last["lower"]["value"] != ups[-1]["upper"]["value"] \
                or last["lower"]["closed"] == ups[-1]["upper"]["closed"]:
            continue
        for before, v in zip(ups, ups[1:]):
            v["lower"] = {"value": before["upper"]["value"], "closed": not before["upper"]["closed"], "word": "implied"}


def _mark_ranges(cells: list[dict]) -> None:
    """Say of every range whether it picks the row ("condition") or is what the row gives ("answer").

    Keys and headers pick. In a value column it picks when the column cuts a scale at both ends and another value
    column holds something that is not a range; otherwise the range is the answer ("부과기준율 1% ~ 2%")."""
    columns: dict[int, list[dict]] = {}
    for c in cells:
        if c["role"] == "value" and c["value"]:
            columns.setdefault(c["c"], []).append(c["value"])
    plain = {j for j, vs in columns.items() if any(v["type"] != "range" for v in vs)}
    scales = {j for j, vs in columns.items() if j not in plain
              and all(any(v.get(end) is not None for v in vs) for end in ("lower", "upper"))}
    for c in cells:
        if c["value"] and c["value"]["type"] == "range":
            picks = c["role"] != "value" or c["c"] in scales and bool(plain - {c["c"]})
            c["range_as"] = "condition" if picks else "answer"


def _by_order(tbl: dict, idx: list[int], header: list[list[str]], layout: dict | None,
              counts_only: bool = False) -> tuple[dict, dict] | None:
    """A run whose merged cells are cut at other grid columns than the header's, matched to its names by order: every
    row has one cell for each name from the first value column on, all rows are cut alike, and each cell lies mostly
    inside its own name. Returns the run redrawn on the header's columns and (row, column) -> (source column, span);
    None when any of this fails."""
    if not layout or not header or len(header[-1]) != len(tbl["rows"][idx[0]]):
        return None
    width = len(header[-1])
    starts = _name_starts(header)
    spans = list(zip(starts, starts[1:] + [width]))
    seen = layout.get("seen") or layout.get("kinds", {})
    valued = [k for k, (a, b) in enumerate(spans) if any(True in seen.get(j, ()) for j in range(a, b))]
    if not valued:
        return None
    names = spans[valued[0]:]
    first = names[0][0]
    if len(names) < 2 or first == 0 or counts_only and not all(RE_COUNT.fullmatch(header[-1][a]) for a, _ in names):
        return None
    cuts, got = None, []
    for i in idx:
        row, anchor = tbl["rows"][i], tbl["anchor"][i]
        if not anchor[first]:
            return None
        at = [j for j in range(first, width) if anchor[j]] + [width]
        cells = list(zip(at, at[1:]))
        if len(cells) != len(names) or cuts not in (None, cells):
            return None
        cuts = cells
        if any(2 * max(0, min(b, y) - max(a, x)) <= b - a for (a, b), (x, y) in zip(cells, names)):
            return None
        got += [row[a].strip() for a, _ in cells]
    if cuts == names or 2 * sum(c in ("", "-") or values.parse(c) is not None for c in got) < len(got):
        return None
    rows, anchors = [list(r) for r in tbl["rows"]], [list(a) for a in tbl["anchor"]]
    back = {}
    for i in idx:
        for (a, b), (x, y) in zip(cuts, names):
            rows[i][x:y] = [tbl["rows"][i][a]] * (y - x)
            anchors[i][x:y] = [True] + [False] * (y - x - 1)
            back[i, x] = (a, b - a)
    return {**tbl, "rows": rows, "anchor": anchors}, back


RE_GRADED = re.compile(r"^\s*(?:\d+\)|[가-하]\)|\(\d+\)).*\d[^)]{0,12}?(?:이상|초과|이하|미만|이내)")


def _one_amount(tbl: dict, cells: list[dict], col_head: list[str], head: list[list[str]]) -> None:
    """Items graded by a measure ("2) 지연신고기간이 3개월 이상 6개월 미만") in a table whose columns count violations:
    when each of them prints one amount, under the first violation, and leaves the other violation columns empty, that
    amount answers for every count. The cell says so (`one_amount_for_all_counts`) and covers those columns."""
    counts = [j for j, h in enumerate(col_head) if head and RE_COUNT.fullmatch(head[-1][j])]
    if len(counts) < 2 or counts != list(range(counts[0], counts[0] + len(counts))):
        return
    firsts, others = counts[0], counts[1:]
    by_row: dict[int, dict[int, dict]] = {}
    for c in cells:
        if c["role"] == "value" and c["c"] in counts:
            by_row.setdefault(c["r"], {})[c["c"]] = c
    if not any(len(v) > 1 for v in by_row.values()):        # the columns are shown to differ elsewhere
        return
    families: dict[tuple, list] = {}
    for r, got in by_row.items():
        any_cell = next(iter(got.values()))
        key = any_cell.get("row_key") or []
        if len(key) > 1 and RE_GRADED.match(key[-1]):
            families.setdefault(tuple(key[:-1]), []).append((r, got))
    for members in families.values():
        if len(members) < 2 or not all(
                set(got) == {firsts} and (got[firsts]["value"] or {}).get("type") == "money" and got[firsts]["cs"] == 1
                and got[firsts]["rs"] == 1 and all(tbl["anchor"][r][j] and not tbl["rows"][r][j] for j in others)
                for r, got in members):
            continue
        for r, got in members:
            cell = got[firsts]
            cell["columns_covered"] = _unique(_distinct(h[j] for h in head) for j in counts)
            cell["one_amount_for_all_counts"] = True


# a column that says what one fee is charged for ("기준: 5수", "단위: 1점", "중량: 20㎏")
RE_BASIS_HEAD = re.compile(r"(?:단\s?위|기\s?준|수\s?량|중\s?량)$")
RE_BASIS = re.compile(r"^\d[\d,]*\s?[가-힣A-Za-z㎏㎖ℓ㎡㎥]{1,4}당?(?:\s?/\s?\d*\s?[가-힣]{1,4})?$")
# words of a cell that is no name of a column: a sanction, a formula, a mark
RE_NOT_A_NAME = re.compile(r"정지|취소|경고|명령|폐쇄|파면|해임|강등|정직|감봉|견책|면제|해당|없음|삭제|[○×△=+:：⟦]|\d\s?(?:천|만|십만|백만|천만|억)?원")
MAX_NAME = 60
FIGURES = ("number", "money", "percent")


def _column_name(rows: list[list[str]], k: int, j: int, columns: list[int]) -> str | None:
    """The name row k gives column j, where row k is a header inside the table: it has a label of its own at the left,
    words and no value over every value column, not all alike, and the row below it holds figures there."""
    def name(x: str) -> str | None:
        x = " ".join(x.split())
        if not 2 <= len(x) <= MAX_NAME or not re.match(r"[가-힣A-Za-z]", x) or RE_NOT_A_NAME.search(x) or _given(x):
            return None
        return x

    def figure(x: str) -> bool:
        return bool(got := values.parse(x)) and got["type"] in FIGURES
    row = rows[k]
    if k + 1 >= len(rows) or any(_given(c) for c in row if c) or not any(c.strip() for c in row[:columns[0]]) \
            or not all(figure(rows[k + 1][c]) for c in columns):
        return None
    names = [name(row[c]) for c in columns]
    return name(row[j]) if all(names) and len(set(names)) >= 2 else None


def _restore_context(part: dict, block: dict) -> None:
    """What a value cell lost of its place is read again from the table. A cell of a table with several value columns
    that nothing names gets "context_hint": ["column"]. Row and column numbers are those of `block`."""
    rows = block["rows"]
    typed = [c for c in part["cells"] if c["role"] == "value" and c.get("value")]
    if not typed:
        return
    columns = sorted({c["c"] for c in typed})
    basis: dict[int, list[dict]] = {}
    for c in part["cells"]:
        if c["role"] != "header" and c.get("columns") and RE_BASIS_HEAD.search(c["columns"][-1].strip()) \
                and RE_BASIS.match(" ".join(c["literal"].split())):
            basis.setdefault(c["r"], []).append(c)
    first = part["rows"][0]
    body = [k for k in range(first, part["rows"][1] + 1) if k not in part["header_rows"]]
    names: dict[tuple[int, int], str] = {}
    for j in columns:
        current = None
        for k in body:
            current = _column_name(rows, k, j, columns) or current
            if current:
                names[k, j] = current
    for c in typed:
        v = c["value"]
        given = [b for b in basis.get(c["r"], []) if b["c"] < c["c"]]
        if v["type"] == "money" and not v.get("per") and given:
            c["value"] = dict(v, per=" ".join(" ".join(b["literal"].split()) for b in sorted(given, key=lambda b: b["c"])))
        if not any(x.strip() for x in c.get("row_key") or []) and not _all_strips(rows):
            left = [x for x in _distinct(rows[c["r"]][:c["c"]]) if re.search(r"\w", x) and x != c["literal"]
                    and not ((got := values.parse(x)) and got["type"] not in ("range",))]
            if not left:                        # only figures there: the columns before every value are keys
                left = [x for x in _distinct(rows[c["r"]][:columns[0]]) if re.search(r"\w", x)]
            if left:
                c["row_key"], c["row_key_from"] = left, "cells_to_the_left"
        name = names.get((c["r"], c["c"]))
        if name and name not in c.get("columns", []):
            c["columns"], c["column_from"] = [*[x for x in c.get("columns", []) if x], name], "row_inside_table"
    context.name_columns(part, block)
    context.name_keys(part, block)
    for c in typed:
        if len(columns) > 1 and not any(x.strip() for x in c.get("columns") or []) and not context.header_row(rows[c["r"]]) \
                and any(rows[k][c["c"]].strip() for k in range(c["r"])):
            context.add_missing(c, "column")


def type_part(tbl: dict, idx: list[int], header: list[list[str]], caption_unit: tuple[str, str] | None,
              standalone: bool = False, layout: dict | None = None, carry: dict[int, str] | None = None,
              earlier: list | None = None) -> dict:
    """One run of ordinary rows. `header` is the header inherited from the run before, and is replaced when the run has
    its own header rows."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    nh = _header_count(tbl, idx, header)
    own = [rows[i] for i in idx[:nh]]
    misfit = not own and bool(header) and not _fits(tbl, idx, header, layout)
    # the header in force, else an earlier one of the table that numbers violations: a sub-table with a header of its
    # own stood between ("벌점기준") and the list goes on after it
    for n, (other, its) in enumerate([(header, layout), *reversed(earlier or [])] if misfit else []):
        if redrawn := _by_order(tbl, idx, other, its, counts_only=n > 0):
            carry = {} if carry is None else carry
            if n:
                carry.clear()
            part = type_part(redrawn[0], idx, other, caption_unit, standalone, {**its, "trusted": True}, carry)
            for c in part["cells"]:
                if (c["r"], c["c"]) in redrawn[1]:
                    c["c"], c["cs"] = redrawn[1][c["r"], c["c"]]
                    c.pop("columns_covered", None)
            part["realigned_by_order"] = True
            return part
    if layout and layout.get("trusted"):
        misfit, layout = False, {k: v for k, v in layout.items() if k != "trusted"}
    head = own or ([] if misfit else header)
    carry = {} if carry is None else carry
    if own or misfit:
        carry.clear()
    width = len(rows[idx[0]])
    col_head = [" ".join(_distinct(h[j] for h in head if j < len(h))) for j in range(width)]
    body = idx[nh:]
    ordinal = [bool(ORDINAL_HEAD.search(h.replace(" ", ""))) for h in col_head]
    span = _key_span(head, width, [rows[i] for i in body])
    value_col = next((j for j in range(span, width) if not ordinal[j]
                      and any(anchor[i][j] and (_given(rows[i][j]) or _fraction_rate(rows[i][j], col_head[j]))
                              for i in body)), None)
    if value_col:
        value_col = next((j for j in range(span, value_col) if _measure_column(tbl, body, j, col_head[j])), value_col)
    n_key = value_col or span
    # brackets under the same header cell as the key column before them ("구분": business | number of workers)
    while value_col and n_key < width - 1 and head \
            and all(n_key < len(h) and h[n_key] and h[n_key] == h[n_key - 1] for h in head) \
            and any(any(h[j] != h[n_key] for h in head) for j in range(n_key + 1, width)):
        got = [values.parse(rows[i][n_key]) for i in body if rows[i][n_key]]
        # size brackets cut a scale at both ends ("10명 미만" ... "1,000명 이상"); limits ("21명 이내") run one way
        if any(v and v["type"] != "range" for v in got) or not all(any(v and v.get(end) is not None for v in got)
                                                                  for end in ("lower", "upper")):
            break
        n_key += 1
    group = _group_after_stubs(head, width)
    # a column of the group before the first typed one is given too only if it holds figures ("1/3"), not names
    if group and group[0] >= span and (value_col is None or group[0] <= value_col < group[1] and all(
            re.search(r"\d", rows[i][j]) for i in body for j in range(group[0], value_col) if rows[i][j])):
        n_key = group[0]
    while value_col is None and n_key < width - 1 and _nested_items(tbl, body, n_key):
        n_key += 1
    firsts = [rows[i][0] for i in body if rows[i][0]]
    if n_key == 1 and width > 1 and firsts and all((v := values.parse_expression(c)) and v["type"] in ("product", "linear")
                                                   for c in firsts):
        n_key = 0                                   # "매각금액 x 2.6% | 30만원": nothing names the row
    if _all_strips(rows):
        n_key = 0
    value_cols = {j for j in range(n_key, width) if not ordinal[j]
                  and any(anchor[i][j] and _given(rows[i][j]) for i in body)}
    # does a value column show the caption's unit, or the table declare another one? If not, the caption speaks for the
    # whole block of values
    shown = bool(caption_unit) and (any(_column_shows(col_head[k], caption_unit[0], False) for k in value_cols)
                                    or _declares_another(tbl, caption_unit[0]))
    parents = _parents(tbl, body, n_key)
    formula = _formula_rows(tbl)
    keys = _filled(tbl, body, n_key, carry)
    given = _amounts_first(tbl, body, col_head, caption_unit)
    if given:
        value_cols = set(range(given))
    cells = []
    for i in idx:
        role_row = "header" if i in idx[:nh] else "body"
        for j in range(width):
            if not anchor[i][j] or not rows[i][j]:
                continue
            literal = rows[i][j]
            keyed = j >= given if given else j < n_key
            role = "header" if role_row == "header" else "key" if keyed else "value"
            rs, cs = _span(rows, anchor, i, j)
            cell = {"r": i, "c": j, "rs": rs, "cs": cs, "role": role, "literal": literal, "value": None}
            if role != "header":
                cell["row_key"] = [x for x in _distinct(rows[i][given:]) if x] if given else \
                    _split_counts(_path(parents.get(i, {}), keys[i], n_key))
                cell["columns"] = _names_of(head, j)
            if role == "value" and (rs > 1 or cs > 1):          # a merged cell answers for all it covers
                if cs > 1:
                    cell["columns_covered"] = _unique(_names_of(head, k) for k in range(j, j + cs))
                if rs > 1:
                    cell["row_keys_covered"] = _unique(_path(parents.get(k, {}), keys[k], n_key)
                                                       for k in range(i, i + rs) if k in keys)
            if not (ordinal[j] and role != "header"):
                v = values.parse(literal)
                if v is None and (keyed or role == "header"):          # a label that brackets rows or columns
                    v = values.sentence_range(literal) or values.parse_measured(literal, label=True)
                unit, source = values.declared_unit(col_head[j]), "header"
                if unit is None and role == "value":
                    unit, source = values.declared_unit(" ".join(cell["row_key"])), "row"
                if unit is None:
                    unit, source = caption_unit, "caption"
                    if unit and not _column_shows(col_head[j], unit[0], value_cols == {j}):
                        labels = [h[j] for h in head if j < len(h)] + cell.get("row_key", [])
                        if role == "value" and standalone and not shown and not _names_other(labels, unit[0]) \
                                and not (v or {}).get("of"):            # "시력 0.7 미만인 사람" is prose, not a value
                            source = "caption_uniform"                  # weaker evidence than "caption"
                        else:
                            unit = None
                if v and v["type"] == "number" and role == "value" and (got := _priced(v, col_head[j], cell["row_key"])):
                    v = got
                if v and role != "header" and unit:
                    if v["type"] == "number":
                        got = values.apply_unit(v, unit[0], col_head[j])
                        if got:
                            v = dict(got, unit_from={"source": source, "text": unit[1]})
                    elif v["type"] == "range" and v["unit"] is None:
                        v = dict(values.apply_to_range(v, unit[0]), unit_from={"source": source, "text": unit[1]})
                if v is None and role != "header" and unit and unit[0] == "원" and (got := values.range_in_won(literal)):
                    v = dict(got, unit_from={"source": source, "text": unit[1]})
                if v is None and role == "value":
                    flat = " ".join(literal.split())
                    v = values.parse_expression(literal) or cell_forms.parse(flat) \
                        or cell_forms.proviso(flat, unit[0] if unit else None, col_head[j]) \
                        or cell_forms.for_persons(flat, unit[0] if unit else None, col_head[j]) \
                        or cell_forms.sum_capped(flat, unit[0] if unit else None, col_head[j]) \
                        or values.parse_measured(literal) or _measure_words(flat, col_head[j]) \
                        or _by_items(flat, cell["row_key"]) \
                        or _conditioned(flat, unit[0] if unit else None, col_head[j])
                cell["value"] = v
                if v and role != "header":
                    why = next((formula[r] for r in range(i, i + rs) if r in formula), None)
                    if not why and _beside_equation(rows[i], j, cs):
                        why = DOUBT_EQUATION
                    if why:
                        cell["value"], cell["doubt"] = None, why
            cells.append(cell)
    _priced_by_area(cells)
    _name_rows(tbl, cells, col_head, n_key)
    _one_amount(tbl, cells, col_head, head)
    _named_above(cells)
    _untype_digit_strings(cells)
    _band_heads(cells)
    _mark_ranges(cells)
    found = sorted({c["doubt"] for c in cells if "doubt" in c}) + [DOUBT_SPARSE] * _sparse(tbl, idx) + [DOUBT_KEYS] * (value_col is None and width > 2 and not _numbered_keys(cells)) + [DOUBT_HEADER] * misfit
    doubt = {"doubt": found} if found else {}
    if own:
        layout = {"placed": _placed(tbl, body, own) or {}, "kinds": _kinds(tbl, body)}
    if head and not misfit and layout is not None:      # what the columns have held under any run of this header
        held = layout.get("seen") or layout["kinds"]
        layout = {**layout, "seen": {j: held.get(j, set()) | k for j, k in {**held, **_kinds(tbl, body)}.items()}}
    return {**doubt, "layout": layout, "header_rows": idx[:nh], "header_inherited": bool(head) and not own,
            "header": head,
            "rows": [idx[0], idx[-1]], "width": width,
            "key_columns": list(range(given, width)) if given else list(range(n_key)), "cells": cells}


RE_PROVISO_NAME = re.compile(r"^[(（]\s?(?:다만|단\s?,)")


def _names_of(head: list[list[str]], j: int) -> list[str]:
    """The names over a column. A proviso written beside a header ("(다만, 15초 이상이어야 한다)") is not one."""
    return [x for x in _distinct(h[j] for h in head if j < len(h)) if not RE_PROVISO_NAME.match(x)]


RE_MEASURE_HEAD = re.compile(r"처분|[1-5]\s?차|지급\s?제한\s?기준|조\s?치")
RE_MEASURE = re.compile(r"(?:미지급|지급\s?제한|정지|취소|폐쇄|명령|경고|환수|중지|금지|사용\s?제한|말소|철회|해지|박탈|삭감|감액)"
                        r"(?:\s?\([^()]{0,30}\))?$")
RE_RUN_TOGETHER = re.compile(r"(?:폐쇄|취소|정지) (?:시정|개선)|(\S{3,}) \1(?:$| )")     # two cells' words in one
RE_CUT_RATE = re.compile(r"(\d{1,3})\s?(?:퍼센트|%)\s?(?:를\s?)?(?:미지급|감액|삭감)$")


def _measure_words(flat: str, head: str) -> dict | None:
    """A cell of a column of dispositions that names one: kept as its words ("준공검사 이행명령"), a share that is
    withheld as a rate ("... 50퍼센트 미지급")."""
    if not RE_MEASURE_HEAD.search(head) or cell_forms.RE_BARE.match(flat) or len(flat) > 80 or "⟦" in flat or re.search(r"경우|다만|때에", flat):
        return None
    if m := RE_CUT_RATE.search(flat):
        got = values.parse(f"{m[1]}%")
        return got if len(re.findall(r"\d+\s?(?:퍼센트|%)", flat)) == 1 else None
    if not RE_MEASURE.search(flat) or re.search(r"\d", flat) or RE_RUN_TOGETHER.search(flat):
        return None
    return {"type": "action", "value": flat}


def _measure_column(tbl: dict, body: list[int], j: int, head: str) -> bool:
    """A column whose every cell names a disposition, under a header that says so, holds values, not row keys."""
    cells = [" ".join(tbl["rows"][i][j].split()) for i in body if tbl["anchor"][i][j] and tbl["rows"][i][j]]
    return len(cells) >= 3 and bool(RE_MEASURE_HEAD.search(head)) \
        and all(RE_MEASURE.search(c) or c == "-" for c in cells)


RE_PER_PRICE = re.compile(r"^(?P<per>[가-힣 ]{0,14}(?:제곱미터|㎡)\s?당)\s+(?P<n>\d[\d,]*)$")
RE_DITTO_PRICE = re.compile(r"^[\"〃″”]\s*(?P<n>\d[\d,]*)$")


def _priced_by_area(cells: list[dict]) -> None:
    """"연면적 제곱미터당 4,000", and under it '" 1,300' at the same basis: money per that area, in a column that
    holds amounts of money."""
    money = {c["c"] for c in cells if c["role"] == "value" and (c.get("value") or {}).get("type") == "money"}
    basis: dict[int, str] = {}
    for c in cells:
        if c["role"] != "value":
            continue
        flat = " ".join(c["literal"].split())
        priced = RE_PER_PRICE.match(flat)
        m = priced or RE_DITTO_PRICE.match(flat)
        if c["c"] not in money or not m or c.get("value"):
            if c["c"] in money and not m:
                basis.pop(c["c"], None)                    # an amount of its own: the ditto no longer reaches back
            continue
        if priced:
            basis[c["c"]] = priced["per"]
        if per := basis.get(c["c"]):
            c["value"] = {"type": "money", "value": m["n"].replace(",", ""), "unit": "원", "per": per}


def _by_items(flat: str, labels: list[str]) -> dict | None:
    """"- 5만원 - 3만원" beside a label that numbers two conditions: one value for each."""
    if not flat.startswith("- ") or not labels:
        return None
    got = [values.parse(x.strip()) for x in flat[2:].split(" - ")]
    items = re.split(r"\s(?=\d\.\s)", " ".join(labels[-1].split()))[1:]
    if len(got) < 2 or len(got) != len(items) or not all(got) \
            or [x[0] for x in items] != [str(n + 1) for n in range(len(items))]:
        return None
    return {"type": "by_case", "value": flat,
            "cases": [{"case": x[2:].strip().rstrip(")") if x.count(")") > x.count("(") else x[2:].strip(), "result": v}
                      for x, v in zip(items, got)]}


RE_NAME_HEAD = re.compile(r"^(?:품\s?명|명\s?칭|물\s?질\s?명|품\s?목\s?명?|성\s?분\s?명)$")


def _numbered_keys(cells: list[dict]) -> bool:
    """The first column numbers its rows with a name each (1. 2. 3. … in turn) and no column beside it lists items of
    its own: the number and name are the key of the row, with no typed column to show it."""
    first = [re.match(r"(\d{1,3})\.\s?\D", c["literal"].strip()) for c in cells if c["c"] == 0 and c["role"] == "key"]
    if len(first) < 2 or not all(first) or [int(m[1]) for m in first] != list(range(int(first[0][1]), int(first[0][1]) + len(first))):
        return False
    return not any(c["c"] == 1 and c["role"] == "value" and RE_SUB_ITEM.match(c["literal"]) for c in cells)


def _name_rows(tbl: dict, cells: list[dict], col_head: list[str], n_key: int) -> None:
    """A list that numbers its rows and names them in the next column: the name is a key of the row too."""
    if n_key != 1 or len(col_head) < 2 or not RE_NAME_HEAD.match(col_head[1].strip()):
        return
    for c in cells:
        key = c.get("row_key") or []
        if c["role"] == "value" and len(key) == 1 and re.fullmatch(r"\(?\d+[).]?", key[0].strip()):
            name = " ".join(tbl["rows"][c["r"]][1].split())
            if name and len(name) <= 2 * MAX_NAME:
                c["row_key"] = [key[0], name]


# "… 3개월 이하인 경우 25": one condition and its amount; "100분의 70 (4년분부터 9년분까지)": an amount and its limit
RE_WHEN = re.compile(r"^(?P<cond>.{2,90}?(?:경우|때))\s?[:：]?\s?(?P<amount>\d[\d,]*(?:\.\d+)?\s?(?:[만억천백]*\s?원|퍼센트|일|개월)?)"
                     r"\.?$")
RE_BRACKETED = re.compile(r"^(?P<amount>[^()（）]{1,40}?)\s?[(（](?P<cond>[^()（）]{2,80})[)）]$")
RE_HOLDS_ONLY = re.compile(r"(?:부터|까지|한정|한정한다|한정함|한함|경우에만(?: [가-힣]+)?|경우만 해당한다|경우에 한[가-힣]+)$")
RE_EACH = re.compile(r"^(?:매\s?)?(?P<per>[^,.]{1,30}?)(?:당|마다)$")
RE_OTHERWISE = re.compile(r"가산|추가|감경|경우(?:에)?[는은]")


def _conditioned(flat: str, unit: str | None, header: str) -> dict | None:
    """The amount of a cell that states beside it when it holds, kept in `condition` (or `per`). None where the words
    give a second amount, or a bare figure has no unit to be read in."""
    when = RE_WHEN.match(flat)
    m = when or RE_BRACKETED.match(flat)
    if not m or when and len(re.findall(r"경우|때", flat)) != 1 or RE_OTHERWISE.search(m["cond"]):
        return None
    each = None if when else RE_EACH.match(m["cond"].strip())
    if not when and not each and not RE_HOLDS_ONLY.search(m["cond"].strip()):
        return None
    v = values.parse(m["amount"].strip())
    if v and v["type"] == "number" and unit:
        v = values.apply_unit(v, unit, header)
    if not v or v["type"] not in ("money", "rate", "suspension", "duration", "quantity", "action", "number", "foreign_money") \
            or when and v["type"] == "number":
        return None
    if each:
        return dict(v, per=each["per"].strip()) if v["type"] == "money" and not v.get("per") else None
    return dict(v, condition=m["cond"].strip())


# a heading that says its column holds a condition of the amount beside it; a period or a time of any other kind
# (of an assessment, of a training, a time limit that is itself the value) is left as the column it is
RE_CONDITION_HEAD = re.compile(r"(?:(?:이행|감면|지급|적용|부과)조건|(?:감면|적용|면제)기간|위반[^/]{0,12}기간(?:또는위반횟수)?)$")
AMOUNTS = ("money", "rate", "suspension", "duration", "quantity", "action", "number", "foreign_money")


def _condition_column(part: dict) -> None:
    """A column of words under such a heading states when the value of its row holds: the value keeps it in
    `condition`. Nothing is taken where a row has two such cells that differ."""
    said: dict[int, set] = {}
    for c in part["cells"]:
        head = (c.get("columns") or [""])[-1].replace(" ", "")
        text = " ".join(c.get("literal", "").split())
        if c["role"] == "value" and not c.get("value") and len(text) > 1 and RE_CONDITION_HEAD.search(head):
            for r in range(c["r"], c["r"] + c.get("rs", 1)):
                said.setdefault(r, set()).add(text)
    for c in part["cells"]:
        v = c.get("value")
        if c["role"] != "value" or not v or v["type"] not in AMOUNTS:
            continue
        found = [said.get(r, set()) for r in range(c["r"], c["r"] + c.get("rs", 1))]
        texts = set().union(*found)
        if len(texts) == 1 and all(found):              # a merged value is conditioned only where every row says it
            # a limit the value states itself ("4년분부터 9년분까지") stays beside what the column says
            c["value"] = dict(v, condition="; ".join(x for x in (v.get("condition"), texts.pop()) if x))


def _state_conditions(part: dict) -> None:
    """A value that holds under a condition names it among its column words too, where a reader of the row sees it.
    Where the cells of one row state the steps of one quantity ("1개월 이하인 경우", "3개월 이하인 경우", "6개월 초과인
    경우"), each step begins where the one before ends, and the words are typed as the range that selects it."""
    steps: dict[tuple, list] = {}
    for c in part["cells"]:
        v = c.get("value")
        if c["role"] == "value" and v and v.get("condition"):
            c["columns"] = [*c.get("columns", []), v["condition"]]
            if c.get("columns_covered"):               # a merged cell is read through what it covers
                c["columns_covered"] = [[*x, v["condition"]] for x in c["columns_covered"]]
            got = values.sentence_range(v["condition"])
            if got:
                steps.setdefault((c["r"], got["unit"], got.get("of")), []).append((c, got))
    for found in steps.values():
        if len(found) < 2:
            continue
        below = None
        for c, got in found:
            if below and not got["lower"]:
                got = dict(got, lower=dict(below, closed=False, word="implied"))
            below = got["upper"]
            part["cells"].append({"r": c["r"], "c": c["c"], "rs": 1, "cs": 1, "role": "header",
                                  "literal": c["value"]["condition"], "value": got})


def _band_row(part: dict) -> None:
    """The row under a title that spans every value column, when it holds one bracket per column and the rows below
    hold only figures: the brackets name the columns, as a second header row."""
    by_row: dict[int, list] = {}
    for c in part["cells"]:
        if c["role"] == "value" and c.get("value"):
            by_row.setdefault(c["r"], []).append(c)
    if len(by_row) < 3:
        return
    top, *rest = [by_row[r] for r in sorted(by_row)]
    below = [c for row in rest for c in row]
    if len(top) < 3 or len(below) < 2 * len(top) or len({c["literal"] for c in top}) != len(top) \
            or any(c["value"]["type"] != "range" for c in top) or len({c["value"].get("unit") for c in top}) != 1 \
            or len({tuple(c.get("columns") or []) for c in top}) != 1 or not top[0].get("columns") \
            or any(c["value"]["type"] not in ("number", "money", "duration", "suspension") for c in below):
        return
    bands = {c["c"]: c["literal"] for c in top}
    for c in top:
        c["role"] = "header"
        for key in ("row_key", "columns"):
            c.pop(key, None)
    for c in part["cells"]:
        if c["role"] == "value" and c["r"] > top[0]["r"] and c["c"] in bands:
            c["columns"] = [*c.get("columns", []), bands[c["c"]]]


DOUBT_FORMULA = "formula_fragment"    # numbers of a formula laid out in cells are left untyped
DOUBT_EQUATION = "equation_object"    # a number beside a cell that is an equation object
DOUBT_SPARSE = "drawing_or_form"      # pictures or mostly blank cells: keys and values are not reliable
DOUBT_KEYS = "keys_unproven"          # no typed column shows where the keys of a text table end
DOUBT_JOINED = "lines_left_joined"    # a split row has a cell whose lines could not be paired
DOUBT_HEADER = "header_mismatch"      # the header above is of another shape: the columns are left unnamed


def _sparse(tbl: dict, idx: list[int]) -> bool:
    cells = [tbl["rows"][i][j] for i in idx for j in range(len(tbl["rows"][i])) if tbl["anchor"][i][j]]
    return any("⟦picture" in c for c in cells) or len(cells) >= 4 and sum(not c.strip() for c in cells) * 2 >= len(cells)


RE_GENERAL = re.compile(r"일반\s?기준")
RE_SPECIFIC = re.compile(r"개별\s?기준")
RE_NOTE = re.compile(r"^\s*[※*]?\s*[\[〈<(]?\s*(?:비\s?고|주\s?[:：)])")
# a paragraph that opens a section inside one long cell: "1. 일반기준", "2. 과징금 기준", "비고"
RE_HEADING = re.compile(r"^\s*(?:\d+\.\s*[^.。:]{0,30}기준\s*(?:\(.*\))?$|(?:\d+\.\s*)?(?:일반|개별)\s?기준|비\s?고"
                        r"|[가-하]\.\s*(?:일반|개별)\s?기준\s*$)")
RE_TITLE_LINE = re.compile(r"^[가-하]\.\s?(?![^.。:]*(?:삭제|경우|것|다)$)[^.。:(]{1,30}$")
# "1. 사업 수탁수수료의 요율 기준표" as the last line of the cell that also holds the heading of the annex
RE_TABLE_TITLE = re.compile(r"^\d{1,2}\.\s?[^.。:()]{2,50}(?:기준표|요율표|금액표)$")
# a long cell that opens a later item ("나. ...", "8. ...") ends the title an earlier cell closed on
RE_SHORT_ITEM = re.compile(r"^\d{1,2}\.\s?[^.。:()]{2,20}$")             # "1. 숙박업" under "개별기준"
RE_LATER_ITEM = re.compile(r"^(?:\d+|[나-하])\.\s")
RE_NUMBERED = re.compile(r"^\s*\d+\.\s*[^.。:]{0,30}기준")
MAX_TITLE = 100


def _is_title(line: str) -> bool:
    s = " ".join(line.split())
    return _level(s) is not None and len(s) <= MAX_TITLE and not s.endswith((".", "다")) and "삭제" not in s


def _nested_titles(blocks: list[dict]) -> dict[int, str]:
    """Block number -> the titles above a table nested in a cell, outermost first ("라. 가축사육업 2) 돼지 사육업").
    Only when every table of the cell has a numbered title of its own just above it: a cell that anchors its tables
    elsewhere would give one table the title of another."""
    out: dict[int, str] = {}
    group: list[int] = []

    def close() -> None:
        leads = [[x for x in blocks[b].get("lead", []) if not RE_UNIT_ONLY.fullmatch(x.strip())] for b in group]
        if group and all(x and _is_title(x[-1]) for x in leads):
            stack: list[tuple[int, str]] = []
            for b, lines in zip(group, leads):
                for line in lines:
                    s = " ".join(line.split())
                    if (level := _level(s)) is not None:    # a numbered sentence ends the titles at its level
                        stack = [x for x in stack if x[0] < level] + ([(level, s)] if _is_title(line) else [])
                out[b] = " ".join(s for _, s in stack)
        group.clear()

    for b, block in enumerate(blocks):
        if block["t"] == "tbl" and block.get("nested"):
            group.append(b)
        else:
            close()
    close()
    return out


def _segments(lines: list[str]) -> list[str]:
    """The paragraphs of a long cell joined again, cut at the section headings."""
    out: list[list[str]] = []
    for ln in lines:
        if not out or RE_HEADING.match(ln):
            out.append([])
        out[-1].append(ln)
    return [" ".join(x) for x in out]


# whether a rate (or a charge per unit) of a bracket is taken on the part inside each bracket or on the whole amount
# a bracket of an amount of money or of a quantity, not of years or grades
RE_BRACKET_LABEL = re.compile(r"\d[\d,.]*\s?(?:[십백천만억조]*\s?원|[KMGT]B|톤|㎏|kg|㎡|㎥|kWh|kW)\s?(?:[을를]\s?)?(?:이상|초과|이하|미만)")
RE_PROGRESSIVE = re.compile(r"누진|구간\s?별|각\s?구간|구간마다")
RE_ON_EXCESS = re.compile(r"초과\s?(?:분|액)|초과하는\s?(?:금액|부분|분|용량|물량|면적|수량)")
RE_ON_WHOLE = re.compile(r"누진[^.。]{0,10}?(?:않|아니)|전체\s?(?:금액|용량|물량|수량|면적|거래\s?금액)에[^.。]{0,20}?(?:적용|곱)")


def _rated(value: dict | None, labels: list[str]) -> bool:
    """A rate, a share of an amount, or a charge per unit of the quantity the row is bracketed in ("1GB당 20원" beside
    "100GB 이상"); a fee per vehicle beside a weight bracket is none."""
    if not value or value["type"] not in ("rate", "product") and "per" not in value:
        return False
    unit = re.sub(r"^.*\d\s*", "", value.get("per") or "").strip()
    if "per" not in value:
        return True
    # KB, MB, GB and TB measure the same quantity; "원" or a count word alone is matched as written
    family = "[KMGT]B" if re.fullmatch(r"[KMGT]B", unit) else re.escape(unit)
    return bool(unit) and any(re.search(rf"\d\s*{family}", x) for x in labels)


def _basis(texts: list[str], pattern_for_excess: list) -> tuple[str, str] | None:
    """(basis, the sentence that says it) of the first of the texts that says either; "unknown" when they differ."""
    said: dict[str, str] = {}
    for text in texts:
        for s in re.split(r"(?<=다\.)\s+|(?=※)", " ".join(text.split())):
            if RE_ON_WHOLE.search(s):
                said.setdefault("whole", s)
            elif any(p.search(s) for p in pattern_for_excess):
                said.setdefault("excess", s)
    if not said:
        return None
    if len(said) > 1:
        return "unknown", " / ".join(s[:150] for s in said.values())
    basis, words = next(iter(said.items()))
    return basis, words[:300]


def _mark_bands(parts: list[dict], after: dict[int, list[str]], rules: list[str]) -> None:
    """Every rate of a bracketed row says what the annex says it is taken on (`band`): "excess" (the part inside the
    bracket: "누진 적용", "초과하는 금액의"), "whole", or "unknown" when no words say. Asked in turn: the cell, its
    column and row names, the text that follows the table, and, when only one table has such rates, the general rules
    and notes, which must then speak of brackets as such."""
    found = []
    for n, part in enumerate(parts):
        rows: dict[int, list[dict]] = {}
        for c in part["cells"]:
            rows.setdefault(c["r"], []).append(c)
        cells = [c for c in part["cells"] if c["role"] == "value"
                 and _rated(c["value"], [*c.get("row_key", []), *(x["literal"] for x in rows[c["r"]] if x is not c)]) and (
            any((v := x["value"] or {}).get("type") == "range" and v.get("of_kind") in ("money", "quantity", "foreign_money")
                or RE_BRACKET_LABEL.search(x["literal"])
                for x in rows[c["r"]] if x is not c)
            or any(RE_BRACKET_LABEL.search(k) for k in c.get("row_key", [])))]
        if cells:
            found.append((n, part, cells))
    for n, part, cells in found:
        near = _basis(after.get(n, []), [RE_PROGRESSIVE, RE_ON_EXCESS])
        far = _basis(rules, [RE_PROGRESSIVE]) if len(found) == 1 else None
        for c in cells:
            got = _basis([c["literal"]], [RE_ON_EXCESS]) \
                or _basis([*c.get("columns", []), *c.get("row_key", [])], [RE_PROGRESSIVE, RE_ON_EXCESS]) or near or far
            c["band"] = {"basis": got[0], "words": got[1]} if got else {"basis": "unknown", "words": None}


# a sentence that says how the amounts or measures of the tables are changed or bounded, wherever it stands
RE_GROUP_AMOUNT = re.compile(r"^(?:\d[\d,.]*\s?(?:[십백천만억]*\s?원|일|개월|년|점|퍼센트|%)?|\d+분의\s?\d+)$")
# "38×13", "30×18㎜", "76.5×90×3": a size, kept as the words of the cell
RE_SIZE = re.compile(r"^\d+(?:\.\d+)?\s?(?:㎜|mm|㎝|cm)?\s?[×xX*]\s?\d+(?:\.\d+)?(?:\s?[×xX*]\s?\d+(?:\.\d+)?)?\s?(?:㎜|mm|㎝|cm|m)?$")
RE_LIMIT = re.compile(r"초과할\s?수\s?없|넘을\s?수\s?없|넘지\s?(?:못|아니)|초과(?:하는|한)\s?경우.{0,40}?로\s?한다")
RE_SENTENCE = re.compile(r"(?:다|함|음)\.|(?:한다|없다|있다)$")


def _is_clause(s: str) -> bool:
    return bool(RE_SENTENCE.search(s) and (tags_of(s) or RE_LIMIT.search(s)))


# ---- lines that are not drawn: a cell that is blank only because no line parts it from the value above or below ----
def _linked(block: dict, r: int, j: int, open_top: set) -> bool:
    """Is cell (r, j) visibly one with the cell above: merged with it, or no line drawn between them."""
    return (r, j) in open_top or not block["anchor"][r][j]


def _open_groups(block: dict, j: int, open_top: set) -> list[list[int]]:
    """The rows of column j, parted where a line is drawn."""
    groups = [[0]]
    for r in range(1, len(block["rows"])):
        if _linked(block, r, j, open_top):
            groups[-1].append(r)
        else:
            groups.append([r])
    return groups


def _one_in_group(block: dict, g: list[int], j: int, open_top: set) -> str | None:
    """The one text of a group that also has blank cells, where another column draws a line at each of its borders."""
    rows, anchor = block["rows"], block["anchor"]
    starts = [r for r in g if anchor[r][j] or r == g[0]]
    full = [r for r in starts if rows[r][j].strip()]
    if len(full) != 1 or len(starts) < 2 or g[0] == 0 or not all(
            any(c != j and anchor[r][c] and (r, c) not in open_top for c in range(len(rows[r]))) for r in starts[1:]):
        return None
    return rows[full[0]][j]


def joined_by_borders(block: dict) -> tuple[dict, list[tuple[int, int]]]:
    """A blank cell that no line parts from an amount, where the other columns of its rows do draw lines: the amount
    covers the group, which is read as one merged cell, and so is a label of those rows that is written the same way.
    Returns the block so read and the (row, column) of each amount it merged. Where the file does not say what lines
    are drawn, or no other column draws one, nothing is joined."""
    open_top = {(r, c) for r, c in block.get("open_top") or []}
    if not open_top:
        return block, []
    rows = block["rows"]
    merges: list[tuple[list[int], int, str]] = []
    found = []
    for j in range(1, len(rows[0])):
        for g in _open_groups(block, j, open_top):
            text = _one_in_group(block, g, j, open_top)
            if text is None or not RE_GROUP_AMOUNT.match(text.strip()) or len(re.sub(r"\D", "", text)) < 2:
                continue
            if not all(any(rows[r][c].strip() for c in range(j)) for r in g):
                if not all(rows[r][j - 1].strip() for r in g):
                    continue
            merges.append((g, j, text))
            found.append((g[0], j))
    if not found:
        return block, []
    # "4급" written beside the fifth of its rows: the rows above it are not the grade before
    for j in range(min(j for _, j, _ in merges)):
        for g in _open_groups(block, j, open_top):
            text = _one_in_group(block, g, j, open_top)
            if text is not None and any(set(g) & set(amounts) for amounts, _, _ in merges):
                merges.append((g, j, text))
    new_rows, new_anchor = [list(x) for x in rows], [list(x) for x in block["anchor"]]
    for g, j, text in merges:
        for r in g:
            new_rows[r][j], new_anchor[r][j] = text, r == g[0]
    return dict(block, rows=new_rows, anchor=new_anchor), found


def _money_or_figure(text: str) -> bool:
    text = text.strip()
    return bool(RE_GROUP_AMOUNT.match(text)) and ("원" in text or len(re.sub(r"\D", "", text)) >= 2)


def printed_once(block: dict) -> list[tuple[list[int], int]]:
    """(rows, column) of each group whose amount is printed once, at its top, in a table that draws lines only where the
    amount changes: the group is a run of rows with no drawn line between them; its first row holds the amount and the
    others are blank and numbered on from it in one label column; and from the first amount of the column to the end of
    the table the drawn lines part two or more groups, each with one amount in its first row, no two neighbours the same,
    with no line drawn in any column inside a group."""
    open_top = {(r, c) for r, c in block.get("open_top") or []}
    if not open_top:
        return []
    rows, anchor = block["rows"], block["anchor"]
    found = []
    for j in range(1, len(rows[0])):
        groups = _open_groups(block, j, open_top)
        first = next((n for n, g in enumerate(groups) if any(_money_or_figure(rows[r][j]) for r in g)), None)
        if first is None or len(groups) - first < 2:
            continue
        body = groups[first:]
        tops = [rows[g[0]][j] for g in body]
        if not all(_money_or_figure(x) for x in tops) \
                or any(" ".join(a.split()) == " ".join(b.split()) for a, b in zip(tops, tops[1:])) \
                or any(anchor[r][j] and rows[r][j].strip() for g in body for r in g[1:]) \
                or any(anchor[r][c] and (r, c) not in open_top for g in body for r in g[1:] for c in range(len(rows[r]))):
            continue
        found += [(g, j) for g in body if any(anchor[r][j] for r in g[1:])
                  and any(context.numbered_on([rows[r][c] for r in g]) for c in range(j))]
    return found


def _mark_unpaired(parts: list[dict], blocks: list[dict]) -> None:
    """A cell that still lists several values, in a row where another cell has as many lines: the lines were not paired
    (nothing showed which stands beside which), and the cell says so with `unpaired_lines`."""
    for part in parts:
        paras = blocks[part["block"]].get("paras") or {}
        for c in part["cells"]:
            if c["role"] != "value" or c.get("part") is not None:
                continue
            lines = _rejoined(paras.get(f"{c['r']},{c['c']}", []))
            if len(lines) >= 2 and _alike(lines) and any(
                    k != f"{c['r']},{c['c']}" and k.split(",")[0] == str(c["r"]) and len(v) == len(lines)
                    for k, v in paras.items()):
                c["unpaired_lines"] = len(lines)


def _not_printed(parts: list[dict], blocks: list[dict]) -> None:
    """A blank cell of a value column that no line parts from the cell above or below, and that nothing joins to an
    amount: the row says that no amount is printed in it, so that no neighbour's amount is taken for it."""
    for part in parts:
        block = blocks[part["block"]]
        open_top = {(r, c) for r, c in block.get("open_top") or []}
        if not open_top or "drawing_or_form" in (part.get("doubt") or []) or block.get("moved"):
            continue
        rows, anchor = block["rows"], block["anchor"]
        columns: dict[int, list] = {}
        keys: dict[int, list] = {}
        taken: set[tuple[int, int]] = set()
        for c in part["cells"]:
            if c["role"] == "header":
                continue
            for r in range(c["r"], c["r"] + c.get("rs", 1)):
                taken.update((r, j) for j in range(c["c"], c["c"] + c.get("cs", 1)))
            if any(str(x).strip() for x in c.get("row_key") or []):
                keys.setdefault(c["r"], c["row_key"])
            if c["role"] == "value" and (c.get("value") or {}).get("type") in ("money", "rate"):
                columns.setdefault(c["c"], c.get("columns") or [])
        for r, key in sorted(keys.items()):
            if r < len(rows) and not any(rows[r][j].strip() for j in columns if j < len(rows[r])) \
                    and context.heads_rows_below(rows, r):
                continue                    # no amount of its own: the rows under it, numbered afresh, have them
            label = " ".join(str(key[-1]).split())
            if RE_SENTENCE.search(label) or any(len(other) > len(key) and other[:len(key)] == key
                                               for other in keys.values()):
                continue                    # a sentence of the table, or a row that only heads the rows below it
            for j, head in sorted(columns.items()):
                if r >= len(rows) or j >= len(rows[r]) or (r, j) in taken or rows[r][j].strip() or not anchor[r][j] \
                        or not ((r, j) in open_top or (r + 1, j) in open_top):
                    continue
                part["cells"].append({"r": r, "c": j, "rs": 1, "cs": 1, "role": "value", "literal": "",
                                      "value": {"type": "not_printed"}, "row_key": list(key), "columns": list(head)})


RE_BARE_BOUND = re.compile(r"\d[\d,.]*\s?(?:미만|이하|이상|초과)")


def _bare_bound(text: str) -> str | None:
    """The cell that is a number and its bound and nothing else: "30 미만"."""
    s = " ".join(text.split())
    return s if RE_BARE_BOUND.fullmatch(s) else None


def _column_and_figure(block: dict, i: int) -> bool:
    """Row i is one of two rows across the whole width, the second a bare bound: the name of a column and its value,
    not two titles."""
    rows = block["rows"]

    def whole(k: int) -> bool:
        return 0 <= k < len(rows) and len(rows[k]) > 1 and len(set(rows[k])) == 1

    if not whole(i):
        return False
    if _bare_bound(rows[i][0]):
        return whole(i - 1) and len(rows[i - 1][0]) <= MAX_TITLE
    return whole(i + 1) and bool(_bare_bound(rows[i + 1][0])) and len(rows[i][0]) <= MAX_TITLE


# ---- a unit that stands outside the cell --------------------------------------------------------------------------
# A column name, the title of the table or the line above it declares the unit of bare numbers that the typing left
# without one. The unit goes onto the cell only where one unit governs it; else the cell is marked "unit".
UNIT_ALIASES = {"월": "개월", "미터": "m", "센티미터": "cm", "밀리미터": "mm", "CM": "cm", "제곱미터": "㎡", "헥타르": "ha",
                "100만원": "백만원", "10만원": "십만원", "1,000원": "천원", "미합중국달러": "달러", "미달러": "달러",
                "미달러화": "달러", "미합중국화폐달러": "달러"}
_ONE = "|".join(sorted({re.escape(u) for u in (
    *values.MONEY_SCALE, *values.DURATION, *values.QUANTITY, *values.RATE_WORDS, "㎜", "㎝", "㎎", "cd", "ha", "g",
    "kN", "μg", "GWh", "초", "도", "달러", "개", "명")}, key=len, reverse=True))
RE_UNIT_NAME = re.compile(rf"^(?:{_ONE})(?:/(?:{_ONE}|h|s|sec|m2|㎡분|인·h|kWh))?(?:\(A\))?$")
RE_UNIT_PAREN = re.compile(r"[(（]\s?([^()（）\s]{1,10}(?:\(A\))?)(?:\s?(?:이상|이하|미만|초과))?\s?[)）]")
RE_UNIT_SAID = re.compile(r"단위\s?[:：]\s?")
MEASURES = ((("m", "cm", "mm", "km", "㎜", "㎝", "㎞"), re.compile("면적|넓이|중량|무게|용량|부피|용적")),
            (("㎡", "㎢", "ha"), re.compile("길이|거리|높이|중량|무게|용량|부피|용적")),
            (("kg", "g", "mg", "㎏", "㎎", "톤", "t"), re.compile("길이|거리|높이|면적|넓이")))
RE_SYMBOL_UNIT = re.compile("전류|전압|전원|두께|중량|무게")
RE_PLAIN_FIGURE = re.compile(r"호봉|계수|지수|비율|율|배수|배율|번호|순위|등급|연도|년도|점수|개수|수량|횟수|대수|인원|정원|건수")
RE_MONEY_SAID = re.compile("금|액|료|비|가격|단가|봉급|보수|급여|수당|연금|보상|자본|자산|매출|대금|예산|한도|원")
RE_FIGURE_NAME = re.compile(r"^\d[\d,.]*\s?[^\s\d]{0,5}$")
RE_SCALE_NAME = re.compile(r"(?:\d|[십백천만억])[^()]{0,8}?(?:이상|이하|미만|초과)|^[\d,.\s~∼～%]+$")
RE_TIME_SAID = re.compile("기간|일|월|년|정지|처분|연수|수명|제한|시간|연한")


# a quantity without a unit, whatever the table declares
RE_NO_UNIT = re.compile(r"수소이온|(?<![A-Za-z])pH(?![A-Za-z])")
# a bare point of an axis as a column name ("24㎞/h", "10U", "0")
RE_AXIS_POINT = re.compile(r"[+-]?\d[\d,.]*\s?[A-Za-z㎜㎝㎞/°]{0,5}")


def _unit_word(word: str) -> str | None:
    w = re.sub(r"\s|\(\$\)|\(US\$\)", "", word)
    w = UNIT_ALIASES.get(w, w)
    return w if RE_UNIT_NAME.match(w) else None


def _units_said(text: str, parens: bool = False) -> dict[str, str]:
    """{unit: the words that declare it} of a text; the key "?" stands for a declaration that names no single unit."""
    out: dict[str, str] = {}
    for m in RE_UNIT_SAID.finditer(text):
        if values.in_legend(text, m.start()):
            continue
        depth, end = 0, m.end()
        while end < len(text) and text[end] not in "\n|]〉>":
            depth += {"(": 1, "（": 1, ")": -1, "）": -1}.get(text[end], 0)
            if depth < 0:
                break
            end += 1
        start = m.start()
        if text[:start].rstrip().endswith("금액"):        # "금액단위: 원" speaks of the amounts only
            start = len(text[:start].rstrip()) - 2
        out[_unit_word(text[m.end():end].strip()) or "?"] = text[start:end].strip()
    if parens and not out:
        for m in RE_UNIT_PAREN.finditer(text):
            unit = _unit_word(m[1])
            if unit and (unit not in ("A", "V", "t") or RE_SYMBOL_UNIT.search(text)):
                out[unit] = m[0]
    return out


def _kind_of(unit: str) -> str:
    return values.unit_kind(values.RATE_WORDS.get(unit, unit))


def _other_measure(labels: list[str], unit: str) -> bool:
    """Whether the labels of a figure name something the unit cannot measure. Money and time go by `_names_other`; a
    measure fits its own words ("길이" for m) and not money or another measure ("면적" for m)."""
    if unit in values.MONEY_SCALE or unit == "달러":
        return unit != "달러" and _names_other(labels, unit)
    if unit in values.DURATION:
        return _names_other(labels, unit)
    foreign = next((words for units, words in MEASURES if unit in units), None)
    return any(UNIT_WORDS["money"].search(x) or foreign and foreign.search(x)
               for x in (" ".join(RE_CONDITION.sub(" ", x).split()) for x in labels) if len(x) <= MAX_LABEL)


def _lead_units(part: dict, blocks: list[dict]) -> dict[str, str]:
    """The units declared by the lines above the part's table: up to three paragraphs back to the table before."""
    b = part["block"]
    texts = [str(x) for x in blocks[b].get("lead", [])]
    for block in reversed(blocks[max(0, b - 3):b]):
        if block["t"] != "p":
            break
        texts.append(block["text"])
        if RE_UNIT_SAID.search(block["text"]):
            break
    return _units_said("\n".join(texts))


# a figure, or a figure with its own length unit: what a line of dimensions holds
RE_DIMENSION = re.compile(r"[\d,.\s]*(?:㎜|㎝|mm|cm)?")


def _figures_only(block: dict, r: int) -> bool:
    """A drawing set in a grid: a line that holds nothing but figures is a line of its dimensions; one that also holds
    letters or signs ("M B | - | 0") spells what is drawn, and its figures measure nothing."""
    rows = block.get("rows") or []
    return r < len(rows) and all(RE_DIMENSION.fullmatch(str(x).strip()) for x in rows[r])


def _declared_head(tbl: dict, idx: list[int]) -> int:
    """The header of a table that starts right under its own unit declaration ("(금액단위: 원)"), whatever header stood
    before: a line of names, or two where a second line of names and bounds divides names of the first and the rest is
    the first merged down."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    if len(idx) < 2 or not idx[0]:
        return 0
    above = _distinct(x.strip() for x in rows[idx[0] - 1])
    if len(above) != 1 or len(above[0]) > 40 or not RE_UNIT_SAID.search(above[0]):
        return 0
    first = rows[idx[0]]
    names = _distinct(x.strip() for x in first)
    if len(names) < 2 or any(_typed(x) or len(x) > MAX_HEAD_CELL for x in names):
        return 0
    i = idx[1]
    own = [j for j in range(len(rows[i])) if anchor[i][j] and rows[i][j].strip()]
    rest = [j for j in range(len(rows[i])) if j not in own]
    spanned = all(0 < j and (first[j] == first[j - 1] or j + 1 < len(first) and first[j] == first[j + 1]) for j in own)
    held = all(not rows[i][j].strip() or rows[i][j] == first[j] or rows[i][j] == rows[i][j - 1] for j in rest)
    merged = any(first[j].strip() and not anchor[i][j] and rows[i][j] == first[j] for j in rest)
    if len(own) >= 2 and spanned and held and merged \
            and all((v := values.parse(rows[i][j])) is None or v["type"] == "range" for j in own):
        return 2
    below = [values.parse(x) for k in idx[1:] for x in rows[k]]
    return 1 if any(below) else 0


def _outer_units(parts: list[dict], blocks: list[dict]) -> None:
    for part in parts:
        cells = part["cells"]
        explicit = {_kind_of(v["unit"]) for c in cells if c["role"] == "value" and (v := c.get("value"))
                    and v.get("type") in ("money", "rate", "duration", "quantity", "foreign_money") and v.get("unit")
                    and not v.get("unit_from")}
        per_row = any(re.fullmatch(r"단\s?위", str(x).strip()) for c in cells for x in c.get("columns") or []) \
            or any(_unit_word(str(x).strip(" ()（）")) not in (None, "개", "명") for c in cells for x in c.get("row_key") or []
                   if not str(x).strip().isdigit() and len(str(x)) < 9)
        above = None
        for c in cells:
            v = c.get("value")
            if c["role"] != "value" or not v or v.get("unit") \
                    or not (v["type"] == "number" or v["type"] == "range" and v.get("of_kind") == "number"):
                continue
            names = [" ".join(str(x).split()) for x in c.get("columns") or []]
            said: dict[str, str] = {}
            for name in names:
                said.update(_units_said(name, parens=True))
            source = "column"
            # "제동초속도(㎞/h)" over "24㎞/h": the upper heading's unit is the axis's, not the values' below
            if said and RE_AXIS_POINT.fullmatch(names[-1]) and not _units_said(names[-1], parens=True):
                said = {}
            # under "총매출액(억원)" the names "20 미만" cut a scale: the unit is the scale's, not the figure's
            if said and any(not _units_said(n, parens=True) and (values.parse(n) or values.sentence_range(n))
                            and not RE_NAMED_FIGURE.fullmatch(n) for n in names):
                said = {}
            # over figures the innermost name may only cut a scale: the names then say nothing about the figure
            scale = bool(names) and bool(RE_SCALE_NAME.search(names[-1]) or RE_FIGURE_NAME.match(names[-1]))
            if scale:
                names = []
            if not said:
                source, said = "title", _units_said(part.get("section") or "")
            if not said:
                if above is None:
                    above = _lead_units(part, blocks)
                source, said = "caption", above
            if not said:
                continue
            if len(said) != 1 or "?" in said:
                context.add_missing(c, "unit")
                continue
            (unit, words), = said.items()
            keys = [" ".join(str(x).split()) for x in c.get("row_key") or []]
            kind = "money" if unit == "달러" else _kind_of(unit)
            keys = [k for k in keys if not RE_SCALE_NAME.search(k)]
            doubt = any(set(_units_said(k, parens=True)) - {unit} for k in keys) \
                or source != "column" and any(RE_NO_UNIT.search(x) for x in (*names, *keys)) \
                or source != "column" and words.startswith("금액") \
                and not any(UNIT_WORDS["money"].search(x) for x in (*names, *keys)) \
                or source != "column" and not c.get("columns") \
                and not any(re.search("[가-힣A-Za-z]", str(x)) for x in c.get("row_key") or []) \
                and not _figures_only(blocks[part["block"]], c["r"]) \
                or kind == "money" and bool(re.search("[십백천만억조]", c["literal"]))
            if not doubt and source != "column":
                told = [n for n in names if not (values.parse(n) or values.sentence_range(n))]
                around = " ".join([*names, *keys, part.get("section") or "", words])
                doubt = per_row or bool(explicit - {kind, _kind_of(unit)}) or _other_measure(names + keys, unit) \
                    or unit not in ("개", "명", "회", "대") and any(RE_PLAIN_FIGURE.search(n) for n in told) \
                    or kind == "money" and not scale and not RE_MONEY_SAID.search(around.replace(words, "")) \
                    or kind == "duration" and not scale and not RE_TIME_SAID.search(around.replace(words, ""))
            # where one column shows the unit, the unit is that column's: the others get it only if they show it too
            if not doubt and source != "column" and kind == "money" \
                    and not UNIT_WORDS["money"].search(" ".join(c.get("columns") or [])):
                doubt = any(o.get("columns") != c.get("columns") and (w := o.get("value") or {}).get("unit_from")
                            and w["unit_from"]["source"] == "caption" and w.get("unit") == "원"
                            and UNIT_WORDS["money"].search(" ".join(o.get("columns") or [])) for o in cells)
            got = None
            if not doubt:
                if v["type"] == "number":
                    got = values.apply_unit(v, unit, " ".join(names))
                else:
                    got = values.apply_to_range(v, unit)
            if got:
                c["value"] = dict(got, unit_from={"source": source, "text": words})
            else:
                context.add_missing(c, "unit")


def type_annex(blocks: list[dict]) -> dict:
    """{"tables": [...], "general_rules": [...], "notes": [...], "other_text": [...] if any} of one annex. Text outside the
    tables' cells stands under 일반기준 or 비고; a sentence elsewhere that changes or bounds the amounts is a general rule
    too (`unheaded`); the rest is kept in `other_text` with its place, so none is dropped silently."""
    parts: list[dict] = []
    general: list[dict] = []
    notes: list[dict] = []
    other: list[dict] = []
    mode = None                                    # None | "general" | "note"
    unit: tuple[str, str] | None = None
    unit_age = 0
    alone = False                                  # the unit was declared outside the header cells of a table
    carried: list[list[str]] = []                  # header of the table just before, nothing but blanks since
    layout: dict | None = None                     # the columns the header in force has named
    carry: dict[int, str] = {}                     # key labels in force under it
    after: dict[int, list[str]] = {}               # table -> the text between it and the next one
    joined: set[tuple[int, int, int]] = set()      # (block, row, column) of a cell merged because no line parts it
    blocks = list(blocks)
    once: dict[tuple[int, int, int], list[int]] = {}   # the same, for an amount printed once for numbered rows
    for n, block in enumerate(blocks):
        if block.get("open_top"):
            groups = printed_once(block)
            blocks[n], found = joined_by_borders(block)
            joined.update((n, r, j) for r, j in found)
            if groups:
                rows, anchor = [list(x) for x in blocks[n]["rows"]], [list(x) for x in blocks[n]["anchor"]]
                for g, j in groups:
                    for r in g[1:]:
                        rows[r][j], anchor[r][j] = rows[g[0]][j], False
                    once[n, g[0], j] = [g[0], g[-1]]
                blocks[n] = dict(blocks[n], rows=rows, anchor=anchor)
    titles = _nested_titles(blocks)
    by_width: dict[int, list[list[str]]] = {}      # the last header of each width since the last paragraph
    earlier: list = []                             # (header, layout) of the runs of the table with headers of their own

    def text(block: int, row: int | None, s: str) -> None:
        nonlocal mode, unit, unit_age, alone
        if not s:
            return
        # a long cell of general rules ends with the unit of the table below it: "... 2. 개별기준 (단위: 만원)"
        got = values.declared_unit(s if len(s) < 200 else s[-30:]) if "단위" in s else None
        if got:
            unit, unit_age, alone = got, 0, " | " not in s
        if RE_NOTE.match(s):
            mode = "note"
        elif RE_GENERAL.search(s[:30]):
            mode = "general"
        elif RE_SPECIFIC.search(s[:30]) or mode == "general" and RE_NUMBERED.match(s):
            mode = None
        if parts:
            after.setdefault(len(parts) - 1, []).append(s)
        entry = {"block": block, "row": row, "text": s, "rules": tags_of(s)}
        if mode == "general":
            general.append(entry)
            if RE_SPECIFIC.search(s[30:]):          # the general rules and "2. 개별기준" in one cell
                mode = None
        elif mode == "note":
            notes.append(dict(entry, after_table=len(parts) - 1 if parts else None))
        elif _is_clause(s):
            general.append(dict(entry, after_table=len(parts) - 1 if parts else None, unheaded=True))
        else:
            other.append(dict(entry, after_table=len(parts) - 1 if parts else None))

    for b, block in enumerate(blocks):
        if block["t"] == "p":
            if block["text"].strip():
                carried = []
                by_width.clear()
            text(b, None, block["text"])
            unit_age += 1
            if unit_age > 3:
                unit = None
            continue
        block, origin, stacked = unstack(block)
        source = blocks[b]
        earlier.clear()
        run: list[int] = []
        header: list[list[str]] = carried if _continues(block, carried) else []
        if not header and block["rows"]:
            kept = by_width.get(len(first_row := block["rows"][0]), [])
            # a table of another width stood between two pieces of this one: its first row, empty under the first
            # two names, goes on the list above and is no header of its own
            if kept and len(first_row) > 4 and not any(first_row[:2]) and any(kept[-1][:2]):
                header, block = kept, dict(block, continued=True)
        if not header and b and blocks[b - 1]["t"] != "p" and not block.get("continued") and _carried_over(block["rows"], block["anchor"]):
            block = dict(block, continued=True)
        section: str | None = None
        title = titles.get(b)
        if title:
            carried, header, layout = [], [], None      # another table of its own: nothing is taken over
        from_note = False                          # the section is the last line of a long note
        titles_open = _Titles()                     # the titles the rows now stand under
        at_row: dict[int, str | None] = {}          # row -> its section, where it is not the run's
        under: dict[int, list[str]] = {}            # row -> the titles and group labels it stands under

        noted = False                               # a note stands between the title and the rows that follow
        tabled = False                              # rows of a table stand under the title already
        aside: list[str] = []                       # the paragraphs of the note and what has followed it
        unsure = ""                                 # a title that may not reach past a note

        def flush(cut: bool = False) -> None:
            nonlocal run, header, mode, layout, section, noted, tabled, unsure
            if not run:
                return
            if cut and len(run) == 1 and _head_alone(block["rows"][run[0]]) \
                    and (not header or _repeats(block["rows"][run[0]], header)):
                header = [block["rows"][run[0]]]        # "용도 | 기준" above the first group label
                layout = None
                carry.clear()
                run = []
                return
            flat = " ".join(c for i in run for c in block["rows"][i])
            first = block["rows"][run[0]][0]
            if RE_NOTE.match(first) or (len(run) == 1 and not any(_typed(c) for c in block["rows"][run[0]])):
                aside.extend(" ".join(_distinct(block["rows"][i])) for i in run)
                for i in run:
                    text(b, origin[i][0], " | ".join(_distinct(block["rows"][i])))
            else:
                mode = None
                part = type_part(block, run, header, unit or values.declared_unit(flat[:300] if "단위" in flat[:300] else ""),
                                 standalone=bool(unit) and alone, layout=layout, carry=carry, earlier=earlier)
                got = part.pop("layout")
                if noted and tabled and part["header_rows"] and not part.get("header_inherited") \
                        and not (header and _repeats(block["rows"][part["header_rows"][0]], header)):
                    noted = False
                    if section and not _heads_annex(section):
                        # new columns after a note: the title is let go only where a title of the new table shows
                        if _new_table(aside, [block["rows"][run[0]][0]], section):
                            section, unsure = None, ""
                            titles_open.clear()
                            for i in run:
                                at_row[i], under[i] = None, []
                        else:
                            unsure = section
                tabled = True
                if DOUBT_HEADER not in part.get("doubt", []):
                    header, layout = part["header"], got
                    if header and got and not part.get("header_inherited"):
                        earlier.append((header, got))
                part["section"] = None
                _restore_context(part, block)
                _band_row(part)
                _condition_column(part)
                _state_conditions(part)
                sections = {i: " ".join(x for x in (title, at_row.get(i, section)) if x) or None for i in run}
                for piece in _by_section(part, sections):
                    context.stand_under(piece, under)
                    context.check(piece, block, _given)
                    for c in piece["cells"]:
                        if unsure and c["role"] == "value" \
                                and sections.get(c["r"]) == " ".join(x for x in (title, unsure) if x):
                            c["section_unsure"] = True
                    _to_source(piece, block, origin, stacked, source, block.get("moved"))
                    piece.update(block=b, part=len(parts))
                    parts.append(piece)
            run = []

        for i, spanning in _rows(block):
            if spanning and origin[i][1] is not None:  # a part of a split row is a row, never a title
                spanning = None
            if spanning and _column_and_figure(block, i):  # "편도 4차로 이상" over "30 미만": a table of one column
                if _bare_bound(block["rows"][i][0]) is None:
                    flush()
                spanning = None
            if spanning is None:
                if run and (_header_again(block, run, header, i) or _next_strip(block, run, header, i)):
                    flush()
                elif _next_band(block, run, header, i):
                    flush()
                    header, layout = [], None           # nothing of the band above reaches under these names
                    carry.clear()
                run.append(i)
                ended = False
                if block["anchor"][i][0] and (item := _item_of(block["rows"][i][0])) and titles_open.row(item):
                    ended = True
                    for k in run[:-1]:
                        at_row.setdefault(k, section)
                    if not any(x.strip() for x in block["rows"][i][1:]):    # the row is the next title itself
                        titles_open.open(item, " ".join(block["rows"][i][0].split()))
                    section = titles_open.current()
                at_row[i], under[i] = section, titles_open.chain()
                if not ended and _group_label(block, i):    # a list item alone in its row heads the rows below it
                    label = " ".join(block["rows"][i][0].split())
                    titles_open.open(_item_of(label), label, title=False)
                continue
            if _spacer_in_header(spanning, block, run):
                continue
            flush(cut=bool(spanning))
            if not spanning:
                continue
            row = origin[i][0]
            j = next((j for j, c in enumerate(block["rows"][i]) if c), 0)
            lines = (source.get("paras") or {}).get(f"{row},{j}")
            segments = _segments(lines) if lines else [spanning]
            for s in segments:
                text(b, row, s)
            last = " ".join(segments[-1].split())
            if any(RE_NOTE.match(x) for x in segments):
                noted = True
                aside.clear()
            aside.extend(" ".join(x.split()) for x in (lines or segments))
            if len(segments) == 1 and (passed := _item_of(last)):
                titles_open.passed(passed)      # also an item too long to be a title ends the items named before it
            if len(last) <= MAX_TITLE and not RE_NOTE.match(last) and not last.startswith("■") \
                    and not RE_DELETED.match(last) and not last.startswith("※"):       # a remark is no title
                section, from_note, noted, tabled = last, False, False, False
                titles_open.open(_item_of(last), last)
            elif len(segments) == 1 and len(last) <= MAX_HEADING and (opened := _item_of(last)) \
                    and _heads_list(block, i, opened):
                # a long heading of the list below it: it heads those rows and leaves the titles around it open
                if titles_open.row(opened):
                    section, from_note = titles_open.current(), False
                titles_open.open(opened, last, title=False)
            # a long note that ends on the title of the table below it: "... 다음 각 목과 같다. / 가. 돼지"
            elif lines and len(lines) > 1 and (RE_TITLE_LINE.match(lines[-1].strip())
                                               or RE_TABLE_TITLE.match(lines[-1].strip())
                                               or RE_SPECIFIC.search(lines[-2]) and RE_SHORT_ITEM.match(lines[-1].strip())):
                section, from_note, noted, unsure = lines[-1].strip(), True, False, ""    # the title of what follows
                titles_open.restart(_item_of(section), section)
            # "나. 2016년 1월 1일부터 …까지" over the sentences of its rule: the first line is the title of the rows below
            elif lines and len(lines) > 1 and len(first := lines[0].strip()) <= MAX_TITLE and not first.endswith(".") \
                    and (item := _item_of(first)) and item[0] <= 1 and titles_open.below(item) and _item_of(lines[1].strip()):
                section, from_note, noted, tabled = first, False, False, False
                titles_open.open(item, first)
            # "나. … 과징금을 부과하는 경우", too long for a title, over one more table with the same column names
            elif len(segments) <= 2 and last.endswith("경우") and (named := _item_of(last)) \
                    and _names_again(block["rows"], i + 1):
                section, from_note, noted, tabled = last, False, False, False
                head = " ".join(segments[0].split())        # "2. 과징금 기준" over "가. … 경우" in one cell
                if len(segments) == 2 and len(head) <= MAX_TITLE and (first_item := _item_of(head)):
                    titles_open.open(first_item, head)
                titles_open.open(named, last)
            elif from_note and RE_LATER_ITEM.match((lines or [spanning])[0]):
                section, from_note = None, False
                titles_open = _Titles()
        flush()
        unit = None
        carried = header
        if header:
            by_width[len(header[-1])] = header
    context.continued_rows(parts, blocks)
    context.parent_labels(parts, blocks)
    context.labels_below(parts, blocks)
    context.bracket_rows(parts, blocks)
    context.priced_strips(parts, blocks)
    context.speed_strips(parts)
    context.item_codes(parts)
    context.neighbour_columns(parts)
    context.picture_titles(parts)
    context.names_of_one_group(parts)
    context.side_halves(parts)
    context.parallel_bounds(parts)
    context.unread_scale_rows(parts, blocks)
    context.names_of_strips(parts, blocks)
    context.nested_strip_labels(parts, blocks)
    context.drawing_notes(parts)
    context.lead_in_parents(parts, blocks)
    context.names_above_scores(parts, blocks)
    context.ordinals_beside(parts)
    context.bands_beside(parts)
    context.names_beside(parts)
    context.ticks_beside(parts)
    context.spanned_keys(parts)
    context.footnote_marks(parts, blocks)
    context.headcounts(parts)
    _outer_units(parts, blocks)
    _past_a_band(parts, blocks)
    context.currencies(parts)
    context.formula_layouts(parts, blocks)
    _mark_unpaired(parts, blocks)
    for part in parts:
        for c in part["cells"]:
            if (part["block"], c["r"], c["c"]) in joined and c["role"] == "value":
                c["joined_by"] = "open_border"
            elif (part["block"], c["r"], c["c"]) in once and c["role"] == "value":
                c.update(joined_by="printed_once", covers_rows=once[part["block"], c["r"], c["c"]])
            elif c["role"] == "value" and not c.get("value") and RE_SIZE.match(c["literal"].strip()):
                c["kind"] = "size"
    _not_printed(parts, blocks)
    for part in parts:
        if part.get("header"):
            continue                    # no header over this table: nothing says what its values are
        for c in part["cells"]:
            if c["role"] == "value" and c.get("value") and c.get("range_as") != "condition" \
                    and not any(str(x).strip() for x in c.get("columns") or []):
                context.add_missing(c, "column")
    _mark_bands(parts, after, [x["text"] for x in general + notes])
    named = [" ".join(p["section"].split()) for p in parts if p["section"]]       # a title that names a table is its
    other = [x for x in other if not any(n.endswith(" ".join(x["text"].split())) for n in named)]
    if not parts:                       # no table to apply a clause to: the text is kept, not handed on as a rule
        other += [x for x in general if x.get("unheaded")]
        general = [x for x in general if not x.get("unheaded")]
    for p in parts:
        if brackets := cell_forms.bracket_columns(p):
            p["bracket_columns"] = brackets
    beyond = cell_forms.beyond_table([x["text"] for x in general + notes + other])
    return {"tables": parts, "general_rules": general, "notes": notes, **({"other_text": other} if other else {}),
            **({"beyond_table": beyond} if beyond else {})}


def _names_with_units(row: list[str]) -> bool:
    """A row of names that give their units ("윗몸말아올리기 (회) | 악력 (kg)"): two or more beside the first cell, and
    most of what stands there."""
    cells = [" ".join(c.split()) for c in _distinct(row[1:]) if c.strip()]
    named = [c for c in cells if len(c) < 40 and not c[0].isdigit() and c[0] not in "(（" and _units_said(c, parens=True)
             and values.parse(c) is None]
    return len(named) >= 2 and 3 * len(named) >= 2 * len(cells)


def _figures_between(rows: list, start: int, end: int) -> bool:
    """Whether rows of data stand from `start` to `end`: names that follow names are one header of several rows."""
    return any(sum(values.parse(c) is not None for c in _distinct(rows[r][1:])) >= 2 for r in range(start, end))


def _same_names_again(row: list[str], above: list[str]) -> bool:
    """"6급 | 66개월 이내 | 66개월 초과" under "5급 | 72개월 이내 | 72개월 초과": the names again with other figures."""
    mine, theirs = [_distinct(r[1:]) for r in (row, above)]
    shape = lambda c: re.sub(r"\d[\d,.]*", "#", " ".join(c.split()))
    kind = lambda c: re.sub(r"\s", "", shape(c))[:2]                 # "6급" and "7급 이하" are one kind
    return len(mine) >= 2 and len(mine) == len(theirs) and mine != theirs and kind(row[0]) == kind(above[0]) \
        and all("#" in shape(c) and shape(c) == shape(d) and len(shape(c)) > 6 and values.parse(c) is None \
        and " " in shape(c) and not re.search(r"#\s?[십백천만억]*(?:원|달러)", shape(c))    # names, not prices of another row
                for c, d in zip(mine, theirs))


def _next_band(block: dict, run: list[int], header: list[list[str]], i: int) -> bool:
    """A second header band inside a table: names with their units again, over rows of their own. What the first band
    names and measures ends here."""
    rows = block["rows"]
    if not run or i + 1 >= len(rows) or not _figures_between(rows, run[0], i):
        return False
    if any(_same_names_again(rows[i], rows[k]) for k in run[:2]):
        return True
    if not _names_with_units(rows[i]):
        return False
    above = header or [rows[k] for k in run[:4]]
    return any(_units_said(c, parens=True) for row in above for c in row if len(c) < 40)


def _past_a_band(parts: list[dict], blocks: list[dict]) -> None:
    """Where a row of names stands between the header of a part and a cell, or the column of the cell says another
    unit further down, the names and the unit from above are not the cell's: they are taken back and the cell says so."""
    for part in parts:
        rows = blocks[part["block"]].get("rows") or []
        top = max(part.get("header_rows") or [-1], default=-1)
        bands = [r for r in range(top + 2, len(rows)) if _names_with_units(rows[r]) and _figures_between(rows, top + 1, r)] \
            if top >= 0 else []
        for c in part["cells"]:
            v = c.get("value")
            if c["role"] != "value" or not v or c["r"] >= len(rows):
                continue
            frm = v.get("unit_from") or {}          # the words that declared it, not the unit after scaling
            own = set(_units_said(frm.get("text", ""), parens=True)) if frm.get("source") in ("column", "header") else set()
            lost = any(top < r < c["r"] for r in bands)
            other = own and any(
                set(_units_said(" ".join(rows[r][c["c"]].split()), parens=True)) - own - {"?"}
                for r in range(top + 1, c["r"]) if c["c"] < len(rows[r]) and len(rows[r][c["c"]]) < 40
                and values.parse(rows[r][c["c"]]) is None)
            if not (lost or other):
                continue
            if v.get("unit_from"):
                bare = values.parse(c["literal"])
                c["value"] = bare if bare and not bare.get("unit") else None
            if lost:
                c["columns"] = []
                context.add_missing(c, "column")
            context.add_missing(c, "unit")


def _header_again(block: dict, run: list[int], header: list[list[str]], i: int) -> bool:
    """A second header inside a run: it starts with the label the header above starts with ("계급 | 중령 | 대령"), holds
    short names only, and values follow it."""
    rows, anchor = block["rows"], block["anchor"]
    head = header[0] if header else rows[run[0]]
    first = "".join(rows[i][0].split())
    if not first or first != "".join(head[0].split()) or not anchor[i][0] or i + 1 >= len(rows) \
            or not any(_typed(c) for k in run for c in rows[k][1:]):
        return False
    names = _distinct(rows[i])[1:]
    return len(names) >= 2 and not any(_typed(c) or len(c) > MAX_HEAD_CELL for c in names) \
        and rows[i] != head and any(_typed(c) for c in rows[i + 1][1:])


def _numbers_scale(row: list[str]) -> bool:
    """A label and then whole numbers that count up or down one by one ("등급 | 10 | 9 | ... | 2")."""
    rest = row[1:]
    if len(rest) < 3 or not row[0] or _typed(row[0]) or not all(re.fullmatch(r"\d{1,2}", c) for c in rest):
        return False
    steps = {int(b) - int(a) for a, b in zip(rest, rest[1:])}
    return steps in ({1}, {-1})


def _strip_names(row: list[str]) -> bool:
    """A row of names in a table written as strips: four or more, all different, none a value."""
    cells = [c for c in row if c]
    return len(cells) >= 4 and len(set(cells)) == len(cells) \
        and not any(_typed(c) or len(c) > 2 * MAX_HEAD_CELL or c in ("-", "불검출") for c in cells)


def _strip_values(row: list[str]) -> bool:
    cells = [c for c in row if c]
    return len(cells) >= 4 and 2 * sum(1 for c in cells if _typed(c) or c in ("-", "불검출")) > len(cells)


def _all_strips(rows: list[list[str]]) -> bool:
    """The whole table is strips: then its first column is one more of them, not a column of row keys."""
    return len(rows) >= 4 and not len(rows) % 2 and all(_strip_names(rows[k]) and _strip_values(rows[k + 1])
                                                        for k in range(0, len(rows), 2))


def _next_strip(block: dict, run: list[int], header: list[list[str]], i: int) -> bool:
    """A table written as strips, a row of names over a row of values, again and again: the next row of names."""
    rows = block["rows"]
    return i + 1 < len(rows) and len(run) >= 2 and _all_strips(rows) and _strip_names(rows[run[0]]) and _strip_names(rows[i]) \
        and _strip_values(rows[i + 1]) and _strip_values(rows[run[-1]])


def _continues(block: dict, header: list[list[str]]) -> bool:
    """The first row is already data of the same columns: as wide as the header, with a value beside the first cell."""
    rows = block["rows"]
    return bool(header and rows) and len(rows[0]) == len(header[-1]) and len(rows[0]) > 1 \
        and any((v := values.parse(c)) and v["type"] != "range" for c in rows[0][1:])


def _to_source(part: dict, block: dict, origin: list, stacked: dict[int, int], source: dict,
               moved: dict | None = None) -> None:
    """Rows of a part back to the source table's numbers; cells of an unstacked row say which part they are."""
    for c in part["cells"]:
        if moved and (c["r"], c["c"]) in moved:
            c["c"] = moved[c["r"], c["c"]]
        i, k = origin[c["r"]]
        c["rs"] = origin[c["r"] + c["rs"] - 1][0] - i + 1
        c["r"] = i
        if k is not None:
            c["part"] = k
    used = sorted({origin[i][0] for i in range(part["rows"][0], part["rows"][1] + 1) if origin[i][0] in stacked})
    if used:
        part["unstacked"] = [{"row": i, "parts": stacked[i], "original": _distinct(source["rows"][i])} for i in used]
        paras = source.get("paras") or {}
        joined = {i: [c["c"] for c in part["cells"] if c["r"] == i and c.get("part") == 0 and f"{i},{c['c']}" in paras
                      and c["literal"] == source["rows"][i][c["c"]]] for i in used}
        for u in part["unstacked"]:
            if joined[u["row"]]:
                u["joined"] = joined[u["row"]]
                part["doubt"] = sorted(set(part.get("doubt", []) + [DOUBT_JOINED]))
                _untype_unpaired(part, u["row"], joined[u["row"]])
    part["header_rows"] = [origin[i][0] for i in part["header_rows"]]
    part["rows"] = [origin[i][0] for i in part["rows"]]


RE_ITEM_MARK = re.compile(r"(?:^|(?<=\s))(?:\d{1,3}(?:의\d+)?[.)]|[가-하][.)])\s")


def _untype_unpaired(part: dict, row: int, joined: list[int]) -> None:
    """A split row whose label cell lists several items and stayed whole: which of the split values belongs to which
    item is not known. Where the parts of a column differ, and no other key column tells the parts apart, its values are
    left untyped."""
    cells = [c for c in part["cells"] if c["r"] == row and c.get("part") is not None]
    keys = set(part["key_columns"])
    if not any(c["c"] in keys & set(joined) and c["role"] == "key" and len(RE_ITEM_MARK.findall(c["literal"])) > 1
               for c in cells):
        return
    if any(len({c["literal"] for c in cells if c["c"] == j}) > 1 for j in keys - set(joined)):
        return
    columns: dict[int, list[dict]] = {}
    for c in cells:
        if c["role"] == "value":
            columns.setdefault(c["c"], []).append(c)
    for column in columns.values():
        if len({c["literal"] for c in column}) > 1:
            for c in column:
                if c["value"]:
                    c["value"], c["doubt"] = None, DOUBT_JOINED


RE_COUNT_ITEM = re.compile(r"(?<=\S) (?=(?:\d{1,2}|[가-하])\) ?\d+차)")


def _split_counts(labels: list[str]) -> list[str]:
    # a label that names several counts is several items run together: splitting it would let each of them find the row
    return [x for label in labels
            for x in (RE_COUNT_ITEM.split(label) if len(re.findall(r"\d+차", label)) == 1 else [label])]


def _head_alone(row: list[str]) -> bool:
    """A row of two or more short names and no value: the header of the groups below."""
    cells = _distinct(row)
    return len(cells) >= 2 and all(row) and not any(_typed(c) or len(c) > MAX_HEAD_CELL or RE_NOTE.match(c)
                                                   for c in cells)


def _item_of(label: str) -> tuple[int, int] | None:
    """(level, number) of a list item: "7) …" -> (2, 7), "나. …" -> (1, 2). "(4의2) …" is at the level and number of
    "(4)": it ends that item and the next number ends it."""
    s = RE_INSERTED.sub(r"\1", RE_SPACED_MARK.sub(r"\1.", label.strip()), count=1)
    level = _level(s)
    if level is None:
        return None
    mark = re.match(r"\(?(\d+|[가-힣])", s)[1]
    return level, int(mark) if mark.isdigit() else _LETTER[1:-1].find(mark) + 1


def _before_inner(words: str, item: tuple[int, int]) -> str:
    """A title may name a list item of its own inside it: "2. 개별기준 (1) 설치자". The item "(2) …" ends the "(1) 설치자"
    of it, and what stands before is still in force."""
    for m in re.finditer(r"(?<=\s)(?<!\d\.\s)", words):
        inner = _item_of(words[m.start():])
        if inner and inner[0] == item[0] and inner[1] < item[1]:
            return words[:m.start()].rstrip()
    return words


class _Titles:
    """The section titles the rows of a table stand under, outermost first. A title with a number is an item of a list:
    it is over when the list goes on in the rows below it, and the title above it is in force again."""

    def __init__(self) -> None:
        # (item, words, items listed before it, levels counted anew under it, a title of its own or a group label)
        self._open: list[tuple] = []
        self._listed: set[tuple[int, int]] = set()

    def below(self, item: tuple[int, int]) -> bool:
        """The title in force is numbered under an earlier item of the level of `item`: that item ends it."""
        top = self._open[-1][0] if self._open else None
        return bool(top) and top[0] >= item[0] + 2 and any(t[0] and t[0][0] < item[0] for t in self._open)

    def clear(self) -> None:
        self._open, self._listed = [], set()

    def current(self) -> str | None:
        return next((t[1] for t in reversed(self._open) if t[4]), None)

    def chain(self) -> list[str]:
        """Every title and group label the next row stands under, outermost first."""
        return [t[1] for t in self._open if not t[1].startswith(("※", "⟦")) and not RE_UNIT_ONLY.fullmatch(t[1])]

    def _list(self, item: tuple[int, int]) -> None:
        self._listed = {x for x in self._listed if x[0] <= item[0]} | {item}

    def passed(self, item: tuple[int, int]) -> None:
        """An item of this number stands here: the items of its level named inside a title above are over."""
        self._open = [(t[0], _before_inner(t[1], item), *t[2:]) for t in self._open]

    def open(self, item: tuple[int, int] | None, words: str, title: bool = True) -> None:
        if item is None:
            self._open = [(None, words, frozenset(self._listed), set(), title)]  # no number says what it stands under
            return
        # A group label never ends a title, and a list that counts from one is inside a title numbered further on
        # at its level ("1." under "2. 개별기준"), not after it.
        self._open = [t for t in self._open if t[0] is None or t[0][0] < item[0] or t[4] and not title
                      or item[1] == 1 and t[0][0] == item[0] and t[0][1] > 1]
        # "4." after "3." and a heading with no number: the list begun above that heading goes on, so it is over
        if title:
            self._open = [t for t in self._open if t[0] is not None or (item[0], item[1] - 1) not in t[2]]
            # "2." where no "1." stood: the heading with no number above it was the first of this list, and is over
            if item[1] == 2 and not any(x[0] == item[0] for x in self._listed):
                last = next((n for n in reversed(range(len(self._open))) if self._open[n][4]), None)
                if last is not None and self._open[last][0] is None and len(self._open[last][1]) <= 20 \
                        and self._open[last][1][-2:] == words.rstrip()[-2:]:    # "근해어업", "2. 연안어업"
                    del self._open[last]
        self.passed(item)
        self._open.append((item, words, frozenset(self._listed), set(), title))
        self._list(item)

    def restart(self, item: tuple[int, int] | None, words: str) -> None:
        """A title a note ends on: nothing above it is carried over, and its own number says when it is over."""
        self._open = []
        self.open(item, words)

    def row(self, item: tuple[int, int]) -> bool:
        """A row numbered `item`. True where it ends the title in force: it is the next of the title's own number, or
        continues a list of an outer level begun before the title. A group label is over at a row of its level or of
        an outer one, and its end is not the end of a title."""
        ended = False
        if item[1] == 1:
            for t in self._open:
                t[3].add(item[0])                   # these rows count from one: they are under the titles
        while self._open and (top := self._open[-1])[0]:
            level, number = top[0]
            over = item[0] not in top[3] and (item == (level, number + 1)
                                              or item[0] < level and (item[0], item[1] - 1) in top[2])
            if not (over or not top[4] and item[0] <= level):
                break
            self._open.pop()                        # the list it stands in goes on: it is over
            ended = ended or top[4]
        self._list(item)
        return ended


def _by_section(part: dict, sections: dict[int, str | None]) -> list[dict]:
    """The part cut where the section of its rows changes; each piece keeps the header cells."""
    head = [c for c in part["cells"] if c["role"] == "header"]
    groups: list[tuple[str | None, list[dict]]] = []
    for c in part["cells"]:
        if c["role"] != "header":
            s = sections[c["r"]]
            if not groups or groups[-1][0] != s:
                groups.append((s, []))
            groups[-1][1].append(c)
    if len({s for s, _ in groups}) < 2:
        return [dict(part, section=groups[0][0] if groups else part["section"])]
    out = []
    for n, (s, cells) in enumerate(groups):
        span = [part["rows"][0] if n == 0 else cells[0]["r"],
                part["rows"][1] if n == len(groups) - 1 else max(c["r"] for c in cells)]
        out.append(dict(part, section=s, rows=span, cells=[dict(c) for c in head] + cells,
                        header_rows=list(part["header_rows"])))
    return out


MAX_HEADING = 250


RE_AFTER_SENTENCE = re.compile(r"(?<=[다음함]\.)\s+(?=(?:\d{1,2}|[가-하])[.)]\s)")
RE_DELETED = re.compile(r"^(?:\S{1,4}\s)?\s*삭제(?:\s*<[^>]*>)?$")         # "22. 삭제 <2026. 5. 6.>"
RE_NOTE_HEAD = re.compile(r"^\s*[※*]?\s*[\[〈<(]?\s*(?:비\s?고|주)\s?[:：)\]〉>]?\s*")
RE_MARK = re.compile(r"^(?:(\d{1,2})([.)])|([가-하])([.)])|(\(\d{1,2}\))|([①-⑳]))\s?")


def _mark_of(m: re.Match) -> str:
    """The style of a list mark: "1.", "1)", "가.", "가)", "(1)", "①"."""
    return "1" + m[2] if m[1] else "가" + m[4] if m[3] else "(1)" if m[5] else "①"


def _new_table(aside: list[str], firsts: list[str], section: str) -> bool:
    """Whether the source shows that what follows a note has a title of its own, so the one above does not reach it: a
    numbered line after the note that is not one more item of the note, or a "title" that is a sentence."""
    if _is_sentence(section):
        return True
    style = None                                    # the style the note numbers its own items in
    for x in aside:
        head = RE_NOTE_HEAD.match(x)
        if m := RE_MARK.match(x[head.end():] if head else x):
            style = _mark_of(m)
            break
    # a paragraph can end on the heading of what follows ("... 적용하지 아니한다. 3. 통신장")
    lines = [" ".join(y.split()) for x in aside for y in RE_AFTER_SENTENCE.split(x)]
    lines = [x for x in lines if x and not RE_UNIT_ONLY.fullmatch(x)]
    tail = len(lines) - 1                           # from here on a line stands right before the new columns
    lines += [" ".join(x.split()) for x in firsts if x.strip()]
    for n, line in enumerate(lines):
        if RE_NOTE.match(line) or "삭제" in line or not (m := RE_MARK.match(line)):
            continue
        if re.match(r"[^.。:]{0,30}?(?:기준|계수|방법)(?:\s|\(|$)", line[m.end():]):
            return True                             # "3. 과징금 부과기준 ..."
        # the line right before the new columns: of another list than the note's, or a short title
        if n >= tail and (_mark_of(m) != style or len(line) <= MAX_NAME and not _is_sentence(line)):
            return True
    return False


def _is_sentence(text: str) -> bool:
    text = " ".join(text.split())
    m = RE_MARK.match(text)
    return bool(re.search(r"(?:다\.?|[함음]\.)$", text[m.end():] if m else text))


def _heads_annex(section: str | None) -> bool:
    """The heading of the whole annex ("... (제3조 관련)"): it is over every table in it."""
    return bool(section) and section.rstrip().endswith("관련)") and _item_of(section) is None


def _heads_list(block: dict, i: int, item: tuple[int, int]) -> bool:
    """The rows below row `i` begin a list one level or more under its item."""
    for row in block["rows"][i + 1:i + 4]:
        if row and row[0].strip() and len({x for x in row if x}) > 1:
            below = _item_of(row[0])
            return bool(below) and below[0] > item[0] and below[1] == 1
    return False


def _group_label(block: dict, i: int) -> bool:
    """A numbered label alone in its row, with a row of values under it."""
    rows = block["rows"]
    row = rows[i]
    if len(row) < 2 or not block["anchor"][i][0] or any(x.strip() for x in row[1:]) or i + 1 >= len(rows):
        return False
    label = " ".join(row[0].split())
    return len(label) <= MAX_NAME and _item_of(label) is not None and not _given(label) and "삭제" not in label \
        and any(_given(x) for x in rows[i + 1][1:] if x)


def _names_again(rows: list, i: int) -> bool:
    """Row i is a row of column names that stands again further down the grid."""
    row = rows[i] if i < len(rows) else []
    return len({c for c in row if c}) > 1 and not any(_typed(c) for c in row) and row in rows[i + 2:]


def _spacer_in_header(spanning: str, block: dict, run: list[int]) -> bool:
    """A blank spacer row does not cut a header off the rows it heads."""
    rows, anchor = block["rows"], block["anchor"]
    return not spanning and (_header_levels(rows, anchor, run) or not any(_typed(c) for k in run for c in rows[k]))


def _header_levels(rows: list[list[str]], anchor: list[list[bool]], run: list[int]) -> bool:
    """The rows so far are levels of one header: words, then sanctions that name the columns, beside first cells
    merged down from the top ("위반행위 | 영업정지 1개월 | 영업정지 2개월")."""
    if len(run) < 2 or any(_typed(c) for c in rows[run[0]]):
        return False
    return all(not anchor[k][0] and rows[k][0] == rows[run[0]][0] for k in run[1:]) \
        and all((v := values.parse(c)) is None or v["type"] == "suspension" for k in run[1:] for c in rows[k]) \
        and any(_typed(c) for c in rows[run[-1]])


def type_bare_cancels(typed: dict, title: str) -> None:
    """A cell that says only "취소" takes its object from a column header or the annex title that names one."""
    for p in typed["tables"]:
        for c in p["cells"]:
            if c["role"] == "value" and c["value"] is None and not c.get("doubt") \
                    and cell_forms.RE_BARE.match(" ".join(c["literal"].split())):
                c["value"] = cell_forms.object_of_cancel(c.get("columns", []), title)


def summary_of(typed: dict) -> dict:
    """Counts of one annex: value cells (not header, not key) and how many are typed."""
    cells = [c for t in typed["tables"] for c in t["cells"] if c["role"] == "value"]
    conditions = sum(1 for t in typed["tables"] for c in t["cells"] if c["value"] and c["value"]["type"] == "range")
    return {"tables": len(typed["tables"]), "value_cells": len(cells), "typed_value_cells": sum(c["value"] is not None
            for c in cells), "range_cells": conditions,
            "clauses_without_heading": sum(bool(x.get("unheaded")) for x in typed.get("general_rules", [])),
            "texts_unassigned": len(typed.get("other_text", []))}
