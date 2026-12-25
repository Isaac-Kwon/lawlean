# SPDX-License-Identifier: Apache-2.0
"""Typed tables of an annex, from the blocks `annex_text` wrote.

A source table is cut at the rows one merged cell fills (captions, general rules, group labels): each run of ordinary
rows is a part with header rows, key columns and value cells. A typed cell keeps its literal text and position
(block, row, column); a cell that is not one whole value stays untyped. 일반기준 and 비고 text is attached to the parts
with the rules it names (가중, 감경, 합산, 끝수)."""
from __future__ import annotations

import re

from . import values

HEADER_WORDS = re.compile(r"\d차|위반")
# columns whose numbers name a row or a class of goods, not a quantity
# a lone first-column cell that opens a section of the annex rather than a group of rows
SECTION = re.compile(r"^\s*(?:(?:\d+\.\s*)?(?:일반|개별)\s?기준|비\s?고|\(?\s*단위|[■□])")
ORDINAL_HEAD = re.compile(r"번\s*호|연번|순번|코드|부호|소호|세번|^호$")
TAGS = (("aggravation", re.compile("가중")), ("mitigation", re.compile("감경|감면|줄여|줄일")),
        ("aggregation", re.compile("합산|합한|더한")), ("rounding", re.compile("끝수|절사|반올림|버린다|버림")))
MAX_HEADER = 4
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
        elif r[filled[0]].startswith("■"):
            yield i, " ".join(_distinct(r))
        else:
            yield i, None


def _typed(cell: str) -> bool:
    return values.parse(cell) is not None


def _header_count(tbl: dict, idx: list[int], inherited: bool) -> int:
    rows, anchor = tbl["rows"], tbl["anchor"]
    if len(idx) < 2:
        return 0
    first = rows[idx[0]]
    # after a label row the header above still holds, unless this row looks like a new header (short labels only)
    if inherited and (any(_typed(c) for c in first) or any(len(c) > 15 for c in first)):
        return 0
    # "총계 | 67" is a row of data, "대지전압 | 150V 미만" a header of conditions
    if any(j and (v := values.parse(c)) and v["type"] != "range" for j, c in enumerate(first)):
        return 0
    n = 1
    while n < min(len(idx), MAX_HEADER):
        i, prev = idx[n], idx[n - 1]
        down = any(not anchor[i][j] and rows[i][j] and rows[i][j] == rows[prev][j] and (j == 0 or anchor[i][j - 1] is False
                   or rows[i][j - 1] != rows[i][j]) for j in range(len(rows[i])))
        words = n < len(idx) - 1 and all(HEADER_WORDS.search(c) for c in rows[i] if c)      # never the last row
        if any(_typed(c) for c in rows[i]) or not (down or words):
            break
        n += 1
    return n


def _distinct(cells) -> list[str]:
    out: list[str] = []
    for c in cells:
        if c and (not out or out[-1] != c):
            out.append(c)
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


def type_part(tbl: dict, idx: list[int], header: list[list[str]], caption_unit: tuple[str, str] | None,
              standalone: bool = False) -> dict:
    """One run of ordinary rows. `header` is the header inherited from the run before, and is replaced when the run has
    its own header rows."""
    rows, anchor = tbl["rows"], tbl["anchor"]
    nh = _header_count(tbl, idx, bool(header))
    own = [rows[i] for i in idx[:nh]]
    head = own or header
    width = len(rows[idx[0]])
    col_head = [" ".join(_distinct(h[j] for h in head if j < len(h))) for j in range(width)]
    body = idx[nh:]
    ordinal = [bool(ORDINAL_HEAD.search(h.replace(" ", ""))) for h in col_head]
    value_col = next((j for j in range(1, width) if not ordinal[j]
                      and any(anchor[i][j] and _typed(rows[i][j]) for i in body)), None)
    n_key = value_col or 1
    value_cols = {j for j in range(n_key, width) if not ordinal[j]
                  and any(anchor[i][j] and _typed(rows[i][j]) for i in body)}
    # does a value column show the caption's unit, or the table declare another one? If not, the caption speaks for the
    # whole block of values
    shown = bool(caption_unit) and (any(_column_shows(col_head[k], caption_unit[0], False) for k in value_cols)
                                    or _declares_another(tbl, caption_unit[0]))
    cells = []
    for i in idx:
        role_row = "header" if i in idx[:nh] else "body"
        for j in range(width):
            if not anchor[i][j] or not rows[i][j]:
                continue
            literal = rows[i][j]
            role = "header" if role_row == "header" else "key" if j < n_key else "value"
            rs, cs = _span(rows, anchor, i, j)
            cell = {"r": i, "c": j, "rs": rs, "cs": cs, "role": role, "literal": literal, "value": None}
            if role != "header":
                cell["row_key"] = _distinct(rows[i][k] for k in range(n_key))
                cell["columns"] = _distinct(h[j] for h in head if j < len(h))
            if not (ordinal[j] and role != "header"):
                v = values.parse(literal)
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
                if v and role != "header" and unit:
                    if v["type"] == "number":
                        got = values.apply_unit(v, unit[0], col_head[j])
                        if got:
                            v = dict(got, unit_from={"source": source, "text": unit[1]})
                    elif v["type"] == "range" and v["unit"] is None:
                        v = dict(values.apply_to_range(v, unit[0]), unit_from={"source": source, "text": unit[1]})
                cell["value"] = v
            cells.append(cell)
    return {"header_rows": idx[:nh], "header_inherited": bool(header) and not own, "header": head,
            "rows": [idx[0], idx[-1]], "width": width, "key_columns": list(range(n_key)), "cells": cells}


RE_GENERAL = re.compile(r"일반\s?기준")
RE_SPECIFIC = re.compile(r"개별\s?기준")
RE_NOTE = re.compile(r"^\s*[※*]?\s*[\[〈<(]?\s*(?:비\s?고|주\s?[:：)])")


def type_annex(blocks: list[dict]) -> dict:
    """{"tables": [...], "general_rules": [...], "notes": [...]} of one annex."""
    parts: list[dict] = []
    general: list[dict] = []
    notes: list[dict] = []
    mode = None                                    # None | "general" | "note"
    unit: tuple[str, str] | None = None
    unit_age = 0
    alone = False                                  # the unit was declared outside the header cells of a table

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
        elif RE_SPECIFIC.search(s[:30]):
            mode = None
        entry = {"block": block, "row": row, "text": s, "rules": tags_of(s)}
        if mode == "general":
            general.append(entry)
            if RE_SPECIFIC.search(s[30:]):          # the general rules and "2. 개별기준" in one cell
                mode = None
        elif mode == "note":
            notes.append(dict(entry, after_table=len(parts) - 1 if parts else None))

    for b, block in enumerate(blocks):
        if block["t"] == "p":
            text(b, None, block["text"])
            unit_age += 1
            if unit_age > 3:
                unit = None
            continue
        run: list[int] = []
        header: list[list[str]] = []

        def flush() -> None:
            nonlocal run, header, mode
            if not run:
                return
            flat = " ".join(c for i in run for c in block["rows"][i])
            first = block["rows"][run[0]][0]
            if RE_NOTE.match(first) or (len(run) == 1 and not any(_typed(c) for c in block["rows"][run[0]])):
                for i in run:
                    text(b, i, " | ".join(_distinct(block["rows"][i])))
            else:
                mode = None
                part = type_part(block, run, header, unit or values.declared_unit(flat[:300] if "단위" in flat[:300] else ""),
                                 standalone=bool(unit) and alone)
                part.update(block=b, part=len(parts))
                header = part["header"]
                parts.append(part)
            run = []

        for i, spanning in _rows(block):
            if spanning is None:
                run.append(i)
            else:
                flush()
                text(b, i, spanning)
        flush()
        unit = None
    return {"tables": parts, "general_rules": general, "notes": notes}


def summary_of(typed: dict) -> dict:
    """Counts of one annex: value cells (not header, not key) and how many are typed."""
    cells = [c for t in typed["tables"] for c in t["cells"] if c["role"] == "value"]
    conditions = sum(1 for t in typed["tables"] for c in t["cells"] if c["value"] and c["value"]["type"] == "range")
    return {"tables": len(typed["tables"]), "value_cells": len(cells), "typed_value_cells": sum(c["value"] is not None
            for c in cells), "range_cells": conditions}
