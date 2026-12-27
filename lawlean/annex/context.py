# SPDX-License-Identifier: Apache-2.0
"""What stands around a typed value in the source table, and what of it the cell holds.

A value is not used alone. `name_columns` and `name_keys` add names the typing did not take over; `check` reads the
texts above a value and to its left once more, apart from the typing, and says in `context_missing` or `context_hint` which of them the
cell holds none of. All row and column numbers are those of the block's grid."""
from __future__ import annotations

import re
from fractions import Fraction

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
RE_GRADE_NAME = re.compile(r"^\d{1,3}\s?(?:점|급|등급|호|단계)$")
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


def _other_step(a: dict, b: dict) -> bool:
    """Whether two bracket cells of a row are steps of one scale, not conditions that hold together: their columns are
    "1점" and "2점" (or one name), and no figure lies in both."""
    x, y = a.get("value") or {}, b.get("value") or {}
    if not (x.get("type") == y.get("type") == "range" and x.get("unit") == y.get("unit")):
        return False
    names = [_clean(c["columns"][-1]) if c.get("columns") else "" for c in (a, b)]
    graded = all(RE_GRADE_NAME.match(n) for n in names)     # "1점" and "0점": the cells are what earns each score
    if not (graded or names[0] == names[1] and b.get("range_as") == "condition"):
        return False
    for low, high in ((x, y), (y, x)):
        top, bottom = low.get("upper"), high.get("lower")
        if top and bottom:
            t, u = Fraction(top["value"]), Fraction(bottom["value"])
            if t < u or t == u and not (top["closed"] and bottom["closed"]):
                return True
    return False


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
        said = [b["literal"] for b in own if b is not c and b["literal"] not in keys and not _other_step(b, c)
                and (b["c"] < c["c"] or sole) and (not half or c["c"] in half.get(b["c"], ()))]
        said += [x["literal"] for x in part["cells"]
                 if x["role"] == "value" and x["r"] == c["r"] and x["c"] < c["c"] and not x.get("value")
                 and x.get("line") == c.get("line") and RE_WORDED_BRACKET.match(_clean(x["literal"]))
                 and x["literal"] not in keys and x["literal"] not in said]
        if said:
            c["row_bracket"] = said


RE_LEAD_IN = re.compile(r"다음(?:의|\s?각\s?[목호]의)?\s?어느\s?하나에\s?해당")
RE_FIRST_SUB = re.compile(r"^(\d{1,2})\)")
RE_ORDINAL_CELL = re.compile(r"^\d{1,2}\s?(?:회|차)(?:\s?위반)?$")


def _values_by_row(part: dict) -> dict[int, list[dict]]:
    out: dict[int, list[dict]] = {}
    for c in part["cells"]:
        if c["role"] == "value":
            out.setdefault(c["r"], []).append(c)
    return out


def lead_in_parents(parts: list[dict], blocks: list[dict]) -> None:
    """A row that only introduces cases ("… 다음의 어느 하나에 해당하는 경우", no value in it) is the parent of the
    "1)", "2)" rows under it: their row key starts with it."""
    for part in parts:
        rows = blocks[part["block"]].get("rows") or []
        by_row = _values_by_row(part)
        lead: tuple[str, int] | None = None                 # (the words of the row, the number due)
        for r in range(min(by_row, default=0) - 1 if by_row else 0, len(rows)):
            if r < 0:
                continue
            first = _one_line(rows[r][0])
            typed = [c for c in by_row.get(r, []) if c.get("value")]
            if m := RE_FIRST_SUB.match(first):
                if lead and int(m[1]) == lead[1]:
                    for c in by_row.get(r, []):
                        keys = c.get("row_key") or []
                        if keys and not any(_norm(lead[0]) in _norm(str(k)) for k in [*keys, *(c.get("under") or [])]):
                            c["row_key"] = [lead[0], *keys]
                    lead = (lead[0], lead[1] + 1)
                else:
                    lead = None
            elif first:
                lead = (first, 1) if RE_LEAD_IN.search(first) and not typed else None


def names_above_scores(parts: list[dict], blocks: list[dict]) -> None:
    """In a table of strips, "점수 | 0 | 5 | 12" under "사면형 | 상승사면 | 평형사면 | …": each figure also stands
    under the word of its column in the row above."""
    for part in parts:
        rows = blocks[part["block"]].get("rows") or []
        for r, cells in _values_by_row(part).items():
            if not 0 < r < len(rows) or not all(c.get("row_key") for c in cells) \
                    or _norm(str(cells[0]["row_key"][-1])) != "점수":
                continue
            for c in cells:
                name = _clean(rows[r - 1][c["c"]]) if c["c"] < len(rows[r - 1]) else ""
                if name and RE_WORD.search(name) and values.parse(name) is None and c.get("value") \
                        and c["value"]["type"] == "number" \
                        and not any(_norm(name) in _norm(str(x)) for x in [*(c.get("columns") or []), *c["row_key"]]):
                    c["columns"] = [*(c.get("columns") or []), name]


def ordinals_beside(parts: list[dict]) -> None:
    """"1회" left of a sanction and "2회" in the next row are keys of the sanction beside them, not only cells."""
    for part in parts:
        for cells in _values_by_row(part).values():
            marks = [c for c in cells if RE_ORDINAL_CELL.match(_clean(c["literal"]))]
            if len(marks) != 1:
                continue
            said = _clean(marks[0]["literal"])
            for c in cells:
                if c["c"] > marks[0]["c"] and c.get("value") and c["value"]["type"] in ("action", "suspension") \
                        and c.get("row_key") is not None and said not in c["row_key"]:
                    c["row_key"] = [*c["row_key"], said]




RE_END = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*([십백천만억조]*)\s*([^\d\s|]{0,6}?)\s?(이상|초과|이하|미만)")
SCALES = {"십": 10, "백": 100, "천": 1000, "만": 10 ** 4, "억": 10 ** 8, "조": 10 ** 12}


def _band(text: str) -> tuple | None:
    """(unit, lower, lower closed, upper, upper closed) of the first band a cell words; None for none."""
    unit, lower, upper = None, None, None
    for m in RE_END.finditer(text):
        number = float(m[1].replace(",", ""))
        for x in m[2]:
            number *= SCALES[x]
        word = m[3]
        if word in SAME_MEASURE:                 # "6개월 이상 1년 미만" is one measure
            word, times = SAME_MEASURE[word]
            number *= times
        if unit is None:
            unit = word
        if word and word != unit:
            break
        if m[4] in ("이상", "초과") and lower is None:
            lower = (number, m[4] == "이상")
        elif m[4] in ("이하", "미만") and upper is None:
            upper = (number, m[4] == "이하")
    if lower is None and upper is None:
        return None
    return (unit, *(lower or (float("-inf"), False)), *(upper or (float("inf"), False)))


SAME_MEASURE = {"년": ("개월", 12), "kW": ("W", 1000), "kw": ("W", 1000), "㎾": ("W", 1000)}


def _tells_rows_apart(texts: list[str]) -> bool:
    """Bands of one measure at most one of which has no upper end: the steps of a ladder. "1명 이상" and "2명 이상", or
    the scores "530점 이상" and "490점 이상", are what the rows require, not which row applies."""
    bands = [_band(t) for t in texts]
    # rows whose words differ beside their figures are named apart, whatever the figures are
    if None not in bands and len({re.sub(r"[\d,.\s]+", "", t) for t in texts}) == len(texts):
        return True
    return None not in bands and len({b[0] for b in bands}) == 1 and sum(b[3] == float("inf") for b in bands) <= 1


def _sibling(band: dict, row: dict) -> bool:
    """The band is one of the values of its row, not a label of it: a cell right of it under the same upper heading
    words a band of the same measure ("일반 응시자 625점 이상 | 청각장애 375점 이상" under "합격에 필요한 점수")."""
    mine, above = _band(band["literal"]), (band.get("columns") or [])[:-1]
    return bool(above) and any(
        j > band["c"] and (c.get("columns") or [])[:-1] == above and (other := _band(c["literal"]))
        and other[0] == mine[0] for j, c in row.items())


def bands_beside(parts: list[dict]) -> None:
    """Rows of one key that differ by a band beside it ("상시근로자 50명 이상 500명 미만" and "500명 이상 …" under one
    kind of business): the band is a key of the cells to its right that differ between those rows."""
    for part in parts:
        groups: dict[tuple, list] = {}
        for r, cells in _values_by_row(part).items():
            for key in {tuple(map(str, c["row_key"])) for c in cells if c.get("row_key")}:
                groups.setdefault(key, []).append(cells)
        for rows in groups.values():
            if len(rows) < 2:
                continue
            at = [{c["c"]: c for c in cells} for cells in rows]
            differ = (j for j in sorted(set.intersection(*map(set, at))) if len({_norm(row[j]["literal"]) for row in at}) > 1)
            band = next(differ, None)                        # the first column beside them that differs
            if band is not None and not (len({_norm(row[band]["literal"]) for row in at}) == len(at)
                                         and _tells_rows_apart([row[band]["literal"] for row in at])
                                         and not any(_sibling(row[band], row) for row in at)):
                band = None
            if band is None:
                continue
            for row in at:
                said = _clean(row[band]["literal"])
                for j, c in row.items():
                    if j > band and c.get("row_key") and said not in c["row_key"] \
                            and any(j in other and _norm(other[j]["literal"]) != _norm(c["literal"]) for other in at):
                        c["row_key"] = [*c["row_key"], said]


RE_CODE = re.compile(r"[\d,.\-~∼ ]*")
RE_NUMBERED_NAME = re.compile(r"\d{1,3}\s?[호번형종급]")


def names_beside(parts: list[dict]) -> None:
    """Lines of one cell that set several things under one key ("강선총 | 22호 30호 38호 | 100 300 300"): where the
    first column in which they differ names them apart, that name is a key of what stands right of it."""
    for part in parts:
        groups: dict[tuple, dict] = {}
        for c in part["cells"]:
            if c["role"] == "value" and c.get("part") is not None and c.get("row_key"):
                groups.setdefault((c["r"], tuple(map(str, c["row_key"]))), {}).setdefault(c["part"], {})[c["c"]] = c
        for lines in groups.values():
            at = list(lines.values())
            if len(at) < 2:
                continue
            differ = [j for j in sorted(set.intersection(*map(set, at))) if len({_norm(x[j]["literal"]) for x in at}) > 1]
            # the name stands first beside the key, and only figures and codes stand right of it: side by side lists
            # ("subjects of one major | of another | share") name nothing of each other
            first = min(j for x in at for j in x)
            if len(differ) < 2 or differ[0] != first or not all(
                    y.get("value") or RE_CODE.fullmatch(_clean(y["literal"])) for x in at for j, y in x.items()
                    if j > first):
                continue
            named = [_clean(x[differ[0]]["literal"]) for x in at]
            if len(set(named)) != len(at) or not all(
                    RE_NUMBERED_NAME.fullmatch(t) or not x[differ[0]].get("value") and len(t) <= 12
                    and re.search("[가-힣A-Za-z]", t) for t, x in zip(named, at)):
                continue
            for said, line in zip(named, at):
                for j, c in line.items():
                    if j > differ[0] and said not in c["row_key"]:
                        c["row_key"] = [*c["row_key"], said]


RE_TICK = re.compile(r"^[○●◎△×✕]$")


def ticks_beside(parts: list[dict]) -> None:
    """In a table of ticks, the rows of one key differ by what stands left of the ticks (an inner size, an outer
    container, its weight): the cells that cover the row, merged ones included, are keys of the ticks."""
    for part in parts:
        ticks = [c for c in part["cells"] if c["role"] == "value" and c.get("row_key") and RE_TICK.match(c["literal"].strip())]
        if not ticks:
            continue
        first = min(c["c"] for c in ticks)
        rows: dict[tuple, set[int]] = {}
        for c in ticks:
            rows.setdefault(tuple(map(str, c["row_key"])), set()).add(c["r"])
        left = sorted((c for c in part["cells"] if c["role"] != "header" and c["c"] < first), key=lambda c: c["c"])
        beside = [x for x in left if x["role"] == "value" and x.get("row_key")]
        for c in [*ticks, *beside]:
            if len(rows.get(tuple(map(str, c["row_key"])), ())) < 2:
                continue
            said = [_clean(x["literal"]) for x in left if x["c"] < c["c"]
                    and x["r"] <= c["r"] < x["r"] + x.get("rs", 1) and x.get("part") == c.get("part")]
            c["row_key"] = [*c["row_key"], *(x for x in dict.fromkeys(said) if x and x not in c["row_key"])]


CURRENCIES = {"엔": "JPY", "유로": "EUR", "파운드": "GBP", "런민비": "CNY", "위안": "CNY", "크로나": "SEK"}
DOLLARS = {"미국": "USD", "미합중국": "USD", "캐나다": "CAD", "호주": "AUD", "뉴질랜드": "NZD", "대만": "TWD",
           "싱가포르": "SGD", "홍콩": "HKD"}
BY_COUNTRY = {"크로네": {"덴마크": "DKK", "노르웨이": "NOK"}, "프랑": {"스위스": "CHF"}, "달러": DOLLARS}
RE_CURRENCY_OF = re.compile(r"\(\s?([가-힣]*?)\s?(달러|유로|엔|파운드|런민비|위안|크로네|크로나|프랑)\s?\)")
RE_US_DOLLAR = re.compile(r"미합중국|미국|미\s?달러|미화")


def _named_currency(labels: list[str]) -> tuple[str, str | None] | None:
    """(the word, the code) of the currency a label gives in brackets ("영국 (파운드)", "대만 (달러)"); the code is None
    where neither the word nor a country of the label says which it is. None where no label names a currency."""
    for label in labels:
        found = RE_CURRENCY_OF.search(label)
        if not found:
            continue
        qualifier, word = found[1], found[2]
        if word in CURRENCIES:
            return word, CURRENCIES[word]
        named = qualifier + label[:found.start()]
        codes = {code for country, code in BY_COUNTRY[word].items() if country in named}
        return word, next(iter(codes)) if len(codes) == 1 else None
    return None


def currencies(parts: list[dict]) -> None:
    """Money that is not won: its currency is the one the column or the row names, else the one the declared unit
    names ("미합중국달러"). Where neither establishes it the currency stays open and the cell says so."""
    for part in parts:
        for c in part["cells"]:
            v = c.get("value")
            if c["role"] != "value" or not v:
                continue
            named = _named_currency([*map(str, c.get("columns") or [])][::-1]) \
                or _named_currency([*map(str, c.get("row_key") or [])][::-1])
            foreign = "foreign_money" in (v.get("type"), v.get("of_kind"))
            if not foreign and not (named and v.get("type") in ("number", "range")
                                    and v.get("of_kind") in (None, "number") and not v.get("unit")):
                continue
            word, code = named or ("달러", "USD" if RE_US_DOLLAR.search((v.get("unit_from") or {}).get("text", "")) else None)
            out = dict(v, unit=word)
            out["of_kind" if v.get("type") == "range" else "type"] = "foreign_money"
            out.pop("currency", None)
            if code:
                out["currency"] = code
            else:
                add_missing(c, "currency")
            c["value"] = out


RE_FORMULA = re.compile(r"=\s*\(?\s*$")
RE_PLAIN = re.compile(r"\d{1,3}(?:,\d{3})*(?:\.\d+)?")


def formula_layouts(parts: list[dict], blocks: list[dict]) -> None:
    """A formula set out as a table ("2) 미이행률 = | 실적 금액 - … | …"): its lines are neither names nor figures to
    look up, and no cell of it is answered."""
    for part in parts:
        rows = blocks[part["block"]].get("rows") or []
        anchor = blocks[part["block"]].get("anchor") or []
        # the "=" stands beside both lines of a fraction: the cell is merged down over them. Two cells that only read the
        # same ("매출액=" row after row under "계산식") are lines of a real table
        lines = {k for n, (row, below) in enumerate(zip(rows, rows[1:])) for j, c in enumerate(row)
                 if RE_FORMULA.search(c) and j < len(below) and below[j] == c and n + 1 < len(anchor) and not anchor[n + 1][j]
                 for k in (n, n + 1)}
        for c in part["cells"]:
            if c["r"] not in lines:
                continue
            c["role"], c["value"] = "value", None
            for field in ("columns", "row_key", "columns_covered", "row_keys_covered", "range_as"):
                c.pop(field, None)
            add_missing(c, "parent_label")
        part["header_rows"] = [r for r in part.get("header_rows") or [] if r not in lines]


# a footnote's number set tight against the figure: "1,9001" is 1,900 with mark 1, as no group has four digits
RE_GLUED = re.compile(r"(\d{1,3}(?:,\d{3})+)(\d)((?:,\d)*)")
RE_NOTE_NUMBER = re.compile(r"(?:^|\s)(\d{1,2})\.(?=\s)")


def footnote_marks(parts: list[dict], blocks: list[dict]) -> None:
    """Footnote marks the file sets as superscripts reach the text glued to the figures. A mark is cut only where the
    notes list its number and the figure left is one the text can have written: a grouped number with a digit too many,
    or, in an annex with such numbers that groups its thousands, four bare digits whose first three it prints elsewhere.
    What else may carry a mark there is left untyped."""
    texts = [str(b.get("text") or "") for b in blocks] \
        + [str(x) for b in blocks for row in b.get("rows") or [] for x in dict.fromkeys(row)]
    if not any("주)" in t for t in texts):
        return
    listed = {int(m[1]) for t in texts for m in RE_NOTE_NUMBER.finditer(t)}
    notes, n = set(), 1
    while n in listed:
        notes.add(str(n))
        n += 1
    cells = [c for part in parts for c in part["cells"] if c["role"] == "value"]
    glued = {id(c): (m[1], [m[2], *m[3].split(",")[1:]]) for c in cells
             if (m := RE_GLUED.fullmatch(c["literal"].strip())) and {m[2], *m[3].split(",")[1:]} <= notes}
    if not glued:
        return
    plain = {c["literal"].strip() for c in cells}
    for c in cells:
        lit = c["literal"].strip()
        if found := glued.get(id(c)):
            base, marks = found
        # "504" beside a plain "50" may be 50 with mark 4; "625" beside no "62" may not
        elif re.fullmatch(r"\d{3,4}", lit) and lit[-1] in notes and (len(lit) == 4 or lit[:-1] in plain):
            if len(lit) == 3 or lit[:-1] not in plain:
                c["value"] = None
                add_missing(c, "footnote")
                continue
            base, marks = lit[:-1], [lit[-1]]
        else:
            continue
        c["value"], c["footnotes"] = values.parse(base), marks


RE_HEADCOUNT = re.compile(r"(\d[\d,]*)\s?[명인]\s?[(（](.+)[)）]")
# one part of a head count: a rank or a post and its number ("4급 또는 5급 1명", "연구관 33명")
RE_POST_COUNT = re.compile(r"((?:\d{1,2}(?:등?급)|[가-힣 ])+?)\s?(\d[\d,]*)\s?[명인]")
RE_NOT_A_POST = re.compile(r"이상|이하|초과|미만|경우|추가|마다|당\s|이내|포함|중\s|한정|각")


def headcounts(parts: list[dict]) -> None:
    """"8명 (4급 1명, 5급 3명, …)" is eight where the posts listed add up to eight; anything else in the brackets
    (a condition, a rule to add more) leaves the cell as words."""
    for part in parts:
        for c in part["cells"]:
            if c["role"] != "value" or c.get("value"):
                continue
            m = RE_HEADCOUNT.fullmatch(" ".join(c["literal"].split()))
            if not m or RE_NOT_A_POST.search(m[2]):
                continue
            items = [RE_POST_COUNT.fullmatch(x.strip()) for x in re.split(r"(?<!\d),|,(?!\d)", m[2])]
            total = int(m[1].replace(",", ""))
            if all(items) and sum(int(x[2].replace(",", "")) for x in items) == total:
                c["value"] = dict(values.parse(f"{total}명"), breakdown=m[2])


def spanned_keys(parts: list[dict]) -> None:
    """A heading over the first column and the one beside it ("주파수[Hz]" over "1/3옥타브 대역 | 2,500"): the second
    one tells the rows apart as well, and is a key of what stands right of it."""
    for part in parts:
        keys = [c for c in part["cells"] if c["role"] == "key" and c.get("columns")]
        beside: dict[tuple, list] = {}
        for c in part["cells"]:
            if c["role"] == "value" and c.get("columns") and any(
                    k["c"] < c["c"] and k["columns"] == c["columns"] and k["r"] <= c["r"] < k["r"] + k.get("rs", 1)
                    for k in keys):
                beside.setdefault((c["c"], tuple(map(str, c.get("row_key") or []))), []).append(c)
        for (j, _), cells in beside.items():
            said = [_norm(c["literal"]) for c in cells]
            # three or more figures that run one way are a scale; two, or "× 2" under an operator, are a formula's
            figures = [float(x.replace(",", "")) for x in said if RE_PLAIN.fullmatch(x)]
            if len(figures) < 3 or len(figures) != len(said) or len(set(figures)) != len(figures) \
                    or figures not in (sorted(figures), sorted(figures, reverse=True)) \
                    or any(k["literal"].rstrip().endswith(("×", "÷", "+", "=")) for k in keys):
                continue
            for c in cells:
                c["role"] = "key"
                for other in part["cells"]:
                    if other["r"] == c["r"] and other["c"] > j and other["role"] == "value" \
                            and other.get("part") == c.get("part"):
                        other["row_key"] = [*(other.get("row_key") or []), _clean(c["literal"])]


def nested_strip_labels(parts: list[dict], blocks: list[dict]) -> None:
    """A small table inside a cell, "설계속도 | 20 | 30" over "거리 | 20 | 40": a figure named "설계속도, 20" stands in
    the row that starts with its own label, and that label is a key of it."""
    for part in parts:
        rows = blocks[part["block"]].get("rows") or []
        for c in part["cells"]:
            names = c.get("columns") or []
            if c["role"] != "value" or len(names) != 2 or not c.get("row_key") or not c.get("value") or c["r"] >= len(rows):
                continue
            row, head, figure = rows[c["r"]], _norm(str(names[0])), _norm(str(names[1]))
            for r in range(c["r"] - 1, max(c["r"] - 4, -1), -1):
                j = next((j for j in range(c["c"]) if _norm(rows[r][j]) == head), None)
                if j is None or _norm(rows[r][c["c"]]) != figure or values.parse(rows[r][c["c"]]) is None:
                    continue
                label = _clean(row[j])
                if label and RE_WORD.search(label) and _norm(label) != head \
                        and not any(_norm(label) in _norm(str(k)) for k in c["row_key"]):
                    c["row_key"] = [*c["row_key"], label]
                break


RE_DRAWING_NOTE = re.compile(r"^(?:바탕|글씨|테두리)\s?(?:색\s?)?[:：]|^\(.*(?:인장|도장)\s?[:：].*\)$")


def drawing_notes(parts: list[dict]) -> None:
    """A colour note or a stamp caption of a drawing read as a table names no column and titles no section."""
    for part in parts:
        titled = bool(part.get("section")) and bool(RE_DRAWING_NOTE.search(part["section"]))
        if titled:
            part["section"] = None
        for c in part["cells"]:
            if c["role"] != "value":
                continue
            names = c.get("columns") or []
            kept = [x for x in names if not RE_DRAWING_NOTE.search(_clean(str(x)))]
            if len(kept) != len(names):
                c["columns"] = kept
                add_missing(c, "column")
            if titled:
                add_missing(c, "section_title")


RE_COUNT = re.compile(r"\d{1,3}|-")


def names_of_strips(parts: list[dict], blocks: list[dict] | None = None) -> None:
    """A row of figures that the typing gave no column, every one of which names the column of the cells below it
    ("W(톤) | 2이하 | 3 | 4" over "Cs | 2.64 | 2.52 | 2.46"), is a header row, not a row of values."""
    for part in parts:
        rows: dict[tuple, list[dict]] = {}
        below: dict[int, list[tuple[int, str]]] = {}
        for c in part["cells"]:
            rows.setdefault((c["r"], c.get("part")), []).append(c)
            if c.get("columns"):
                below.setdefault(c["c"], []).append((c["r"], "".join(str(c["columns"][-1]).split())))
        for (r, _), cells in rows.items():
            own = [c for c in cells if c["role"] == "value"]
            if len(own) < 2 or any(c.get("columns") for c in own) or not all(
                    any(k > r and name == "".join(c["literal"].split()) for k, name in below.get(c["c"], ()))
                    for c in own):
                continue
            # "상담원 | 4 | 5 | 6" under "관리업무 책임자 | - | - | 1" is one more row of counts, not their names: what
            # took its figures as column names below is taken back
            figures = {c["c"]: _norm(c["literal"]) for c in own}
            above = [rows[k, p] for k, p in sorted(rows, key=str) if p is None and r - 4 <= k < r]
            # the rows above are those of the table, not of this part: a title or a gap may have cut the part off
            source = blocks[part["block"]].get("rows") or [] if blocks else []
            figure = lambda k, j: _clean(source[k][j]) if 0 <= k < len(source) and j < len(source[k]) else ""
            label = figure(r, 0)
            again = label and any(figure(k, 0) == label for k in range(r))  # "등 급 | 10 | 9" … "등 급 | 5 | 4"
            if not again and all(f.isdigit() for f in figures.values()) and any(
                    all(RE_COUNT.fullmatch(figure(k, j)) for j in figures) for k in range(max(r - 4, 0), r)):
                for c in part["cells"]:
                    if c["role"] == "value" and c["r"] > r and c.get("columns") \
                            and figures.get(c["c"]) == _norm(str(c["columns"][-1])):
                        c["columns"] = []
                        add_missing(c, "column")
                        add_missing(c, "parent_label")
                continue
            for c in own:
                c["role"] = "header"
                for field in ("row_key", "columns", "columns_covered", "row_keys_covered", "context_hint",
                              "context_missing", "range_as"):
                    c.pop(field, None)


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


def labels_below(parts: list[dict], blocks: list[dict]) -> None:
    """A label of the first column written low in its cell: a drawn line parts the cell from the label above, no line
    parts the rows above the label from it. Where a row there was keyed by the label above, the rows of the cell are
    keyed by the label the cell holds."""
    by_block: dict[int, list[dict]] = {}
    for part in parts:
        by_block.setdefault(part["block"], []).append(part)
    for b, pieces in by_block.items():
        block = blocks[b]
        rows, anchor = block.get("rows"), block.get("anchor")
        open_top = {(r, c) for r, c in block.get("open_top") or []}
        if not open_top:
            continue
        cells: dict[int, list[dict]] = {}
        for part in pieces:
            for c in part["cells"]:
                if c["role"] != "header" and c.get("row_key"):
                    cells.setdefault(c["r"], []).append(c)
        for low in range(1, len(rows)):
            label = _one_line(rows[low][0])
            if not label or not anchor[low][0] or (low, 0) not in open_top:
                continue
            top = low
            while top > 0 and ((top, 0) in open_top or not anchor[top][0]):
                top -= 1
            if not top or any(rows[r][0].strip() for r in range(top, low)):
                continue
            above = next((_one_line(rows[r][0]) for r in range(top - 1, -1, -1) if rows[r][0].strip()), None)
            own = next((x for r, got in cells.items() if r >= low for c in got for x in c["row_key"]
                        if _one_line(x) == label), label)
            if above is None or not any(above in map(_one_line, c["row_key"]) for r in range(top, low)
                                        for c in cells.get(r, [])):
                continue
            for r in range(top, low):
                for c in cells.get(r, []):
                    c["row_key"] = [own, *[x for x in c["row_key"] if _one_line(x) not in (above, label)]]
                    c["parent_from"] = "open_border"


# ---- a row of brackets inside a table: the header of the amounts under it ----------------------------------------
RE_AMOUNT_TEXT = re.compile(r"^`?(?:[\d,.]+|(?:[\d,.]+[십백천만억])+[\d,.]*[십백천]?)\s?(?:원|%|퍼센트)?$")


RE_COUNTED_BRACKET = re.compile(r"^(\d[\d,]*)(천|만)?\s?(이상|초과|이하|미만)$")


def _bracket(text: str) -> dict | None:
    got = values.parse(text)
    if got and got["type"] == "range":
        return got
    if not (m := RE_COUNTED_BRACKET.match(_one_line(text))):       # "1만 미만": the unit stands in the row's name
        return None
    n = int(m[1].replace(",", "")) * {"천": 1000, "만": 10000, None: 1}[m[2]]
    end = {"value": str(n), "closed": m[3] in ("이상", "이하")}
    low = m[3] in ("이상", "초과")
    return {"type": "range", "unit": None, "lower": end if low else None, "upper": None if low else end}


def _next_step(a: dict, b: dict) -> bool:
    """Does bracket b begin where a ends ("45 미만" | "45 이상 …", "800명 이하" | "801명 ∼ …")."""
    upper, lower = a.get("upper"), b.get("lower")
    if not upper or not lower:
        return False
    if upper["value"] == lower["value"]:
        return upper["closed"] != lower["closed"]
    both = upper["value"].isdigit() and lower["value"].isdigit()
    return bool(both and upper["closed"] and lower["closed"] and int(lower["value"]) - int(upper["value"]) == 1)


def _one_scale(brackets: list[dict]) -> bool:
    return all(_next_step(a, b) for a, b in zip(brackets, brackets[1:])) \
        or all(_next_step(b, a) for a, b in zip(brackets, brackets[1:]))


def _figure(text: str) -> bool:
    """A figure or a bracket of figures, not a name ("1만5천", "1만 미만")."""
    s = _one_line(text)
    return bool(_bracket(s) or RE_AMOUNT_TEXT.match(s) or re.match(r"\d.*(?:이상|이하|미만|초과)$", s))


def _names_over(cells: list[dict]) -> set[str]:
    """The column names of the cells that are words, not figures or brackets."""
    return {" ".join(names) for c in cells
            if (names := [_one_line(x) for x in c.get("columns") or []
                          if not _figure(x)])}


def bracket_rows(parts: list[dict], blocks: list[dict]) -> None:
    """A row inside a table whose cells beside its name are all brackets of one quantity, over a row of figures in the
    same columns: it is the header of those figures, when the brackets cut one scale step by step, or when its name is
    the cell of a header row carried down. Not where the columns already have names of their own (a grade, a class):
    then the row may be what the table says of each, and stays a row of values."""
    for part in parts:
        block = blocks[part["block"]]
        rows: dict[int, list[dict]] = {}
        for c in part["cells"]:
            if c["role"] != "header" and c.get("part") is None:
                rows.setdefault(c["r"], []).append(c)
        earlier = None                  # (the last bracket, the name of the row under) of the strip before
        for r in sorted(rows):
            own = sorted(rows[r], key=lambda c: c["c"])
            brackets = [c for c in own if _bracket(c["literal"])]
            names = [c for c in own if c not in brackets]
            picked = [c for c in brackets if c["role"] == "value"]
            if len(picked) < 2 or len({_one_line(c["literal"]) for c in picked}) < 2 \
                    or any(re.match(r"\s*[`\d]", c["literal"]) for c in names) \
                    or brackets != own[len(names):]:
                continue
            found = [_bracket(c["literal"]) for c in brackets]
            if len({x.get("of_kind") for x in found}) != 1:
                continue
            carried = r - 1 in part["header_rows"] and not all(block["anchor"][r][:brackets[0]["c"]])
            over = [_one_line(block["rows"][r - 1][c["c"]]) for c in picked] if r else []
            if over and len(set(over)) == len(over) and all(x and not _bracket(x) and not RE_AMOUNT_TEXT.match(x) for x in over):
                continue                                    # a name over each: the row says what each name is
            if any(x in ("～", "~", "∼") for x in over):
                continue                                    # one end of brackets written over three rows
            if not (_one_scale(found) or carried):
                continue
            spans = {c["c"]: c["cs"] for c in brackets}
            below = []
            for k in range(r + 1, len(block["rows"])):
                under = {c["c"]: c for c in rows.get(k, [])}
                got = [under.get(j) for j in spans]
                if not all(x and x["cs"] == spans[x["c"]] and RE_AMOUNT_TEXT.match(_one_line(x["literal"]))
                           for x in got):
                    break
                below.append(got)
            values_under = [c for row in below for c in row if c["role"] == "value"]
            if not below or len(_names_over(values_under)) > 1:
                continue
            lead = brackets[0]["role"] == "key"                     # a strip: the first column is one more bracket
            label = None
            if lead and earlier and _next_step(earlier[0], found[0]):
                label = earlier[1]
            for got in below:
                for head, c in zip(brackets, got):
                    kept = c.get("columns") or []
                    kept = kept if len(kept) == 1 and _names_over([c]) else []
                    c["role"], c["columns"] = "value", [*kept, _one_line(head["literal"])]
                    c.pop("columns_covered", None)
                    c.pop("column_from", None)
                    if c.get("context_hint"):
                        c["context_hint"] = [x for x in c["context_hint"] if x != "column"]
                        if not c["context_hint"]:
                            del c["context_hint"]
                    if lead:
                        c["row_key"] = [label] if label else []
                        if not c.get("value"):
                            c["value"] = values.parse(c["literal"])
            under_name = _one_line(below[0][0]["row_key"][-1]) if below[0][0].get("row_key") else None
            earlier = found[-1], label or under_name
            for c in own:
                c["role"], c["value"] = "header", None
                for field in ("row_key", "columns", "range_as", "under", "context_hint", "context_missing",
                              "columns_covered", "row_keys_covered"):
                    c.pop(field, None)


def _loose(brackets: list[dict]) -> list[dict]:
    """"545점 ~ 568점" says neither end is left out: taken as closed for the question whether brackets follow on."""
    return [{**x, **{k: {**x[k], "closed": x[k]["closed"] is not False} for k in ("lower", "upper") if x.get(k)}}
            for x in brackets]


def unread_scale_rows(parts: list[dict], blocks: list[dict]) -> None:
    """A row that reads like a header of brackets and was not taken for one (some cells are not brackets, or they do
    not cut one scale): the figures under it may belong to its cells and do not say so, so their column is in doubt.
    Only where nothing above gives each of those columns a name of its own."""
    for part in parts:
        rows: dict[int, dict[int, dict]] = {}
        for c in part["cells"]:
            if c["role"] != "header" and c.get("part") is None:
                rows.setdefault(c["r"], {})[c["c"]] = c
        order = sorted(rows)
        for n, r in enumerate(order[:-1]):
            tail = []
            for _, c in sorted(rows[r].items(), reverse=True):
                if c["role"] == "value" and _bracket(c["literal"]):
                    tail.append(c)
                elif tail or c["role"] != "value":      # "… | 1년 미만 | 신 규 자": a word may close the scale
                    break
            tail.reverse()
            if len(tail) < 2 or len({_one_line(c["literal"]) for c in tail}) < 2 or order[n + 1] != r + 1:
                continue
            found = [_bracket(c["literal"]) for c in tail]
            over = [_one_line(blocks[part["block"]]["rows"][r - 1][c["c"]]) for c in tail] if r else []
            above = [_bracket(x) for x in over]
            if not (len(set(over)) <= 1 or all(x in ("", "～", "~", "∼") for x in over) and any(over)
                    or all(above) and _one_scale(_loose(above)) and _one_scale(_loose(found))):
                continue
            for k in order[n + 1:]:
                got = [x for x in rows[k].values() if x["c"] + x.get("cs", 1) > tail[0]["c"]]
                if not got or not all(x["role"] == "value" and RE_AMOUNT_TEXT.match(_one_line(x["literal"])) for x in got):
                    break
                for x in rows[k].values():
                    if x["role"] == "value" and RE_AMOUNT_TEXT.match(_one_line(x["literal"])) \
                            and "column" not in (x.get("context_hint") or []):
                        x["context_hint"] = sorted([*(x.get("context_hint") or []), "column"])


RE_PRICE_LABEL = re.compile(r"^금액\s?\(원\)$")


def priced_strips(parts: list[dict], blocks: list[dict]) -> None:
    """Two rows written as a pair, "배의 길이(m) | 45 미만 | …" over "금액(원) | 2만1천 | …": the figures are money in won,
    under the quantity and its bracket. Only where both names say so and every bracket reads as one."""
    for part in parts:
        rows = blocks[part["block"]]["rows"]
        for label in [c for c in part["cells"] if c["role"] != "header" and c.get("part") is None
                      and RE_PRICE_LABEL.match(_one_line(c["literal"])) and c["r"]]:
            r, k = label["r"], label["c"]
            quantity = _one_line(rows[r - 1][k])
            got = [c for c in part["cells"] if c["r"] == r and c["c"] > k and c["role"] == "value"]
            if not (re.search(r"\)$", quantity) and got):
                continue
            over = [_one_line(rows[r - 1][c["c"]]) for c in got]
            if not all(_bracket(x) for x in over):
                continue
            for c, bracket in zip(got, over):
                c["columns"] = [quantity, bracket]
                figure = _one_line(c["literal"])
                if RE_AMOUNT_TEXT.match(figure) and figure[0] != "`" and (money := values.parse(figure.rstrip("원") + "원")):
                    c["value"] = money
                    c.pop("context_hint", None)
            label["role"], label["value"] = "header", None
            for field in ("row_key", "columns", "under", "context_hint", "context_missing"):
                label.pop(field, None)


RE_SPEED_LABEL = re.compile(r"속도\s?\((?:㎞|km|Km)/h\)$")                        # "설계속도 (㎞/h)"


def speed_strips(parts: list[dict]) -> None:
    """"설계속도 (㎞/h) | 20 | 30 | 40" inside a larger table: the speeds head the row below that stands in the same
    columns. They are conditions, not values of the table's own columns."""
    for part in parts:
        rows: dict[int, list[dict]] = {}
        for c in part["cells"]:
            if c["role"] != "header" and c.get("part") is None:
                rows.setdefault(c["r"], []).append(c)
        for r, cells in rows.items():
            for label in [c for c in cells if RE_SPEED_LABEL.search(_one_line(c["literal"]))]:
                scale = sorted((c for c in cells if c["c"] > label["c"] and c["role"] == "value"), key=lambda c: c["c"])
                said = [_one_line(c["literal"]) for c in scale]
                if len(said) < 3 or not all(x.isdigit() for x in said) \
                        or any(int(a) >= int(b) for a, b in zip(said, said[1:])):
                    continue
                at = {(c["c"], c.get("cs", 1)): x for c, x in zip(scale, said)}
                below = [c for c in rows.get(r + 1, []) if c["role"] == "value" and c["c"] > label["c"]]
                for c in scale:
                    c["role"], c["value"] = "header", None
                    for field in ("row_key", "row_key_of", "columns", "columns_covered", "under", "context_hint",
                                  "context_missing"):
                        c.pop(field, None)
                if {(c["c"], c.get("cs", 1)) for c in below} == set(at):
                    for c in below:
                        c["columns"] = [_one_line(label["literal"]), at[c["c"], c.get("cs", 1)]]
                        c.pop("columns_covered", None)


RE_HS_CODE = re.compile(r"\d{4}\.\d{2}")                                         # "6402.91"
RE_HS_TABLE = re.compile(r"품목\s?번호|원산지")


def item_codes(parts: list[dict]) -> None:
    """A six-figure commodity number in a table of origin or item numbers is a code, not a figure: left untyped."""
    for part in parts:
        said = " ".join([str(part.get("section") or "")] + [c["literal"] for c in part["cells"] if c["role"] == "header"]
                        + [x for c in part["cells"] for x in (c.get("columns") or []) + (c.get("under") or [])])
        if RE_HS_TABLE.search(said):
            for c in part["cells"]:
                if c["role"] == "value" and RE_HS_CODE.fullmatch(c["literal"].strip()):
                    c["value"] = None


def _units(cells: list[dict]) -> tuple[int, list[int]] | None:
    """(columns of one unit, columns) where the column names repeat in units, "G | K | G | K"."""
    path: dict[int, str] = {}
    for c in cells:
        if c["role"] != "header":
            path.setdefault(c["c"], _norm((c.get("columns") or [""])[-1]))
    cols = sorted(path)
    while cols and path[cols[-1]] == "비고":       # one column of remarks beside both halves
        cols.pop()
    for k in range(2, len(cols) // 2 + 1):
        names = [tuple(path[c] for c in cols[i:i + k]) for i in range(0, len(cols), k)]
        if not len(cols) % k and len(set(names)) == 1 and len(set(names[0])) >= 2 and all(names[0]):
            return k, cols
    return None


def parallel_bounds(parts: list[dict]) -> None:
    """One row of bare bounds ("21 미만 | 15 미만") under its column names, with no column that names the row: all are
    values, none the key of another. Also where the names are the row above and the header of the table before them was
    taken over."""
    for part in parts:
        rows: dict[int, list[dict]] = {}
        for c in part["cells"]:
            rows.setdefault(c["r"], []).append(c)
        body = sorted(r for r, cs in rows.items() if any(c["role"] != "header" for c in cs))
        if not 1 <= len(body) <= 2:
            continue
        last = rows[body[-1]]
        got = [re.fullmatch(r"\d[\d,.]*\s?(미만|이하|이상|초과)", _one_line(c["literal"])) for c in last]
        if not all(got) or len({m[1] in ("미만", "이하") for m in got}) != 1:
            continue
        if len(body) == 2:
            names = {c["c"]: _one_line(c["literal"]) for c in rows[body[0]]}
            if len(last) < 2 or len(set(names.values())) != len(last) or set(names) != {c["c"] for c in last} \
                    or any(re.search(r"\d", x) or not x for x in names.values()):
                continue
            for c in rows[body[0]]:
                c.update(role="header", row_key=None, columns=None)
            for c in last:
                c["columns"] = [names[c["c"]]]
        elif not all(c.get("columns") for c in last):
            continue
        for c in last:
            c.update(role="value", row_key=[])
            c.pop("context_hint", None)


RE_OF_NEIGHBOUR = re.compile(r"(?:배점(?:비율)?|점수|의미)(?:\([%％점]\))?")


def neighbour_columns(parts: list[dict]) -> None:
    """"법원사무 | 배점비율 | 등기사무 | 배점비율": the columns of one name each say something of the column to their left,
    and are named after it."""
    for part in parts:
        cells = [c for c in part["cells"] if c["role"] != "header" and c.get("columns")]
        paths = {c["c"]: tuple(c["columns"]) for c in cells}
        runs: list[tuple[tuple, list[int]]] = []
        for j in sorted(paths):
            key = tuple(map(_norm, paths[j]))
            if runs and runs[-1][0] == key:
                runs[-1][1].append(j)
            else:
                runs.append((key, [j]))
        seen = [key for key, _ in runs]
        named: dict[int, str] = {}
        for key in set(seen):
            at = [n for n, k in enumerate(seen) if k == key]
            if len(at) < 2 or at[0] == 0 or not RE_OF_NEIGHBOUR.fullmatch(key[-1]):
                continue
            left = [seen[n - 1] for n in at]
            if len(set(left)) < len(left) or any(seen.count(x) > 1 for x in left):
                continue
            named.update({j: paths[runs[n - 1][1][0]][-1] for n in at for j in runs[n][1]})
        for c in cells:
            if c["c"] in named:
                c["columns"] = [*c["columns"][:-1], named[c["c"]], c["columns"][-1]]


def picture_titles(parts: list[dict]) -> None:
    """A section whose title is a picture: the values under it say that the title is not read."""
    for part in parts:
        if re.fullmatch(r"(\s*⟦[^⟧]*⟧)+\s*", part.get("section") or ""):
            for c in part["cells"]:
                if c["role"] == "value":
                    add_missing(c, "section_title")
                    add_missing(c, "parent_label")                  # what the rows are of is not known: refuse


def names_of_one_group(parts: list[dict]) -> None:
    """"모암 | 퇴적암 | 화성암 …" names the columns of the rows of 모암 only: under "경사위치" the same columns are not
    those rocks. A column name taken from a row of the table is dropped where the first row key is another."""
    for part in parts:
        named: dict[tuple[int, str], tuple[str, int]] = {}      # (column, words) -> (first row key, row) of the names
        for c in part["cells"]:
            if c["role"] == "value" and len(c.get("row_key") or []) == 1 and c.get("value") is None:
                named.setdefault((c["c"], _norm(c["literal"])), (c["row_key"][0], c["r"]))
        # a group with names of its own: its label stands alone on a row
        own = {c["row_key"][0] for c in part["cells"] if c["role"] == "value" and len(c.get("row_key") or []) == 1}
        for c in part["cells"]:
            if c["role"] != "value" or len(c.get("row_key") or []) < 1 or len(c.get("columns") or []) < 3:
                continue
            got = named.get((c["c"], _norm(c["columns"][-1])))
            if got and c["r"] > got[1] and c["row_key"][0] != got[0] and c["row_key"][0] in own \
                    and len(own) >= 3:
                c["columns"] = c["columns"][:-1]


def side_halves(parts: list[dict]) -> None:
    """A table laid out side by side ("유량 | K수치 | 유량 | K수치"): each unit of columns is keyed by its own key
    columns, not by those of the leftmost one. Where a row does not show which key a unit has, its values are left
    untyped and without a key. "연 | 월" under one name are both keys."""
    for part in parts:
        cells = [c for c in part["cells"] if c["role"] != "header"]
        found = _units(cells)
        if not found:
            continue
        k, cols = found
        roles = [{c["role"] for c in cells if c["c"] == j} for j in cols[:k]]
        keys = 0
        while keys < k and roles[keys] == {"key"}:
            keys += 1
        if not keys:
            continue
        leaf = {c["c"]: _norm((c.get("columns") or [""])[-1]) for c in cells}
        compound = keys < k and leaf[cols[keys - 1]] in ("연", "년") and leaf[cols[keys]] == "월"
        keys += compound
        rows: dict[tuple, dict[int, dict]] = {}
        for c in cells:
            rows.setdefault((c["r"], c.get("part")), {})[c["c"]] = c
        for row in rows.values():
            for u in range(0, len(cols), k):
                own = [row.get(j) for j in cols[u:u + keys]]
                rest = [row[j] for j in cols[u + keys:u + k] if j in row]
                lits = [_one_line(c["literal"]) for c in own if c]
                said = len(lits) == keys and all(lits)
                if u == 0:
                    r = next(iter(row.values()))["r"]
                    if not any(j in row for j in cols[:k]) \
                            and any(c["c"] == cols[0] and c["role"] == "key" and c["r"] <= r for c in cells):
                        continue                # the left half's key stands on a line above, or ran out
                    if not said or any((c.get("row_key") or [])[-1:] == [] for c in own):
                        break                   # the leftmost unit is read as it was
                    if not compound:
                        continue
                if not any(_one_line(c["literal"]) for c in (*rest, *filter(None, own))):
                    continue
                whole = (row.get(cols[0]) or {}).get("row_key") or []
                sure = said and (u == 0 or len(whole) <= keys or compound)
                for c in (*filter(None, own), *rest):
                    for field in ("row_bracket", "row_key_of", "row_key_from"):
                        c.pop(field, None)
                    c["row_key"] = list(lits) if sure else []
                    # a key that is only a number or a bracket is again named by the header over its own column
                    of = [((x.get("columns") or [None])[-1] if bare_range(t) or RE_NUMBER_ONLY.fullmatch(_clean(t))
                           else None) for x, t in zip(own, lits)] if u and sure else []
                    if any(of) and c["c"] not in cols[u:u + keys] and c.get("value"):      # typed values, not the keys
                        c["row_key_of"] = of
                for c in filter(None, own):
                    c["role"] = "key"
                    c.pop("context_hint", None)
                if not sure:
                    for c in rest:
                        c["value"] = None
                        add_missing(c, "halves")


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
