# SPDX-License-Identifier: Apache-2.0
"""Sanction-standard tables of an annex (과태료·과징금 부과기준, 행정처분기준): one record per violation row.

A row has the violation (first column), the cited provision ("근거 법조문" column) and the amounts of the later columns
(per repeat: 1차, 2차, 3차 위반 ...). Amounts are read where a cell states a sum in won, or where it holds only a number
and a caption or header names the unit ("단위: 만원"). Heuristics, not a layout model: a table whose header has no
citation column yields amount rows without citations when its title or caption speaks of a fine or a surcharge."""
from __future__ import annotations

import re

from . import amounts, citations

CITE_HEAD = re.compile(r"근거\s*(?:법조문|법령|조문|규정|법규)|관련\s*(?:법조문|조문)|해당\s*(?:법조문|조문)|위반\s*조문|법\s*조문|근거")
SKIP_COL = re.compile(r"가감|비고|감경|가중|조정|사유|위반행위|위반\s*내용|정의")
FINE, SURCHARGE, DISPOSITION = "과태료", "과징금", "처분"
KIND_PATTERNS = ((FINE, re.compile("과태료")), (SURCHARGE, re.compile("과징금|부과금|가산금")),
                 (DISPOSITION, re.compile("처분|정지|취소|영업정지")))
MAX_CELL = 60
COLON = re.compile(r"[:：]")
LIMIT = re.compile(r"^[\s을를은는]*(?:상한|한도|이내에서|한도로)")
BOUNDS = ("초과", "이하", "미만", "이상", "이내")


THRESHOLD_WORDS = re.compile(r"금액|가액|매출|수입|거래|이익|소득|가격|자산|재산|취득|보증|출자|자본")
TRAILER = re.compile(r"\s*(?:의\s*)?(?:과태료|과징금)?\s*")


def cell_amounts(text: str) -> list[amounts.Amount]:
    """The fine amounts of a table cell. A condition ("수입금액이 100억원 초과인 경우: 500만원") gives its sum after the colon;
    a threshold (a sum with 초과, 이하 ... that measures something else) and a limit ("1억원을 한도로") are not fines."""
    parts = COLON.split(text)
    tail = parts[-1] if len(parts) > 1 and amounts.parse_won(parts[-1]) else text
    out = []
    for a in amounts.parse_won(tail):
        rest = tail[a.end:]
        if LIMIT.match(rest):
            continue
        if a.bound in BOUNDS:
            after = rest.lstrip()[len(a.bound):]
            if not TRAILER.fullmatch(after) or THRESHOLD_WORDS.search(tail[:a.start]):
                continue
        out.append(a)
    return out


def kind_of(text: str) -> str | None:
    return next((k for k, p in KIND_PATTERNS if p.search(text or "")), None)


def _uniq(cells: list[str]) -> str:
    seen, out = set(), []
    for c in cells:
        if c and c not in seen:
            seen.add(c)
            out.append(c)
    return " ".join(out)


def _span(row: list[str], c: int) -> list[int]:
    lo = hi = c
    while lo > 0 and row[lo - 1] == row[c]:
        lo -= 1
    while hi + 1 < len(row) and row[hi + 1] == row[c]:
        hi += 1
    return list(range(lo, hi + 1))


def analyse_table(tbl: dict, context: str, title: str) -> dict:
    """{"rows": [...], "kind": ..., "cite_column": bool} for one table block."""
    rows, anchor = tbl["rows"], tbl.get("anchor") or [[True] * len(r) for r in tbl["rows"]]
    head = next(((i, j) for i in range(min(len(rows), 10)) for j in range(len(rows[i])) if CITE_HEAD.search(rows[i][j])
                 and len(rows[i][j]) <= 20), None)
    table_kind = kind_of(title) or kind_of(context)
    if head is None and not table_kind:
        return {"rows": [], "kind": None, "cite_column": False}
    cite_cols: list[int] = _span(rows[head[0]], head[1]) if head else []
    first_amount = (max(cite_cols) + 1) if cite_cols else 1
    top = head[0] if head else 0
    caption = _uniq([c for r in rows[:top + 1] for c in r]) + " " + context + " " + title
    unit = amounts.unit_of(caption)

    def is_data(i: int) -> bool:
        r = rows[i]
        if cite_cols and citations.parse(" ".join(r[j] for j in cite_cols if j < len(r))):
            return True
        return any(cell_amounts(c) for j, c in enumerate(r) if j >= first_amount and anchor[i][j] and len(c) <= MAX_CELL)

    k = top + 1 if head else 0
    while head and k < len(rows) and k <= top + 3 and not is_data(k):
        k += 1
    header = [_uniq([rows[i][j] for i in range(top, k)]) for j in range(len(rows[0]))] if head else [""] * len(rows[0])
    out, last_cites, last_violation = [], [], ""
    for i in range(k, len(rows)):
        r = rows[i]
        cite_text = " ".join(dict.fromkeys(r[j] for j in cite_cols if j < len(r))).strip()
        cites = citations.parse(cite_text)
        violation = r[0] if r and (not cite_cols or cite_cols[0] > 0) else ""
        if violation and violation != last_violation:
            last_violation = violation
        found = []
        for j in range(first_amount, len(r)):
            if not anchor[i][j] or not r[j] or len(r[j]) > MAX_CELL or SKIP_COL.search(header[j] if j < len(header) else ""):
                continue
            col = header[j] if j < len(header) else ""
            got = cell_amounts(r[j])
            for a in got:
                found.append({"column": col, "won": a.won, "surface": a.surface, "numerals": a.numerals, "bound": a.bound,
                              "kind": kind_of(col) or table_kind})
            if not amounts.parse_won(r[j]) and unit and re.search(r"금액|과태료|과징금|부과|\d\s*[차회]|횟수|위반", col):
                for w in amounts.plain(r[j], unit):
                    found.append({"column": col, "won": w, "surface": r[j].strip(), "numerals": "plain", "bound": None,
                                  "kind": kind_of(col) or table_kind})
        if cites:
            last_cites = cites
        elif found and not cite_text:
            cites = last_cites
        if found or cites:
            out.append({"row": i, "violation": last_violation[:300], "cite_text": cite_text[:200],
                        "cites": cites, "amounts": found, "inherited_cite": bool(cites) and not cite_text})
    return {"rows": out, "kind": table_kind, "cite_column": head is not None, "unit": unit}


def analyse(doc, title: str) -> dict:
    """All tables of a read document: {"records": [...], "tables": n, "sanction_tables": n}."""
    records, n_tables, n_hit = [], 0, 0
    context = ""
    t_index = 0
    for b in doc.blocks:
        if b["t"] == "p":
            context = (context + " " + b["text"])[-400:]
            continue
        n_tables += 1
        res = analyse_table(b, context, title)
        if res["rows"] and any(r["amounts"] for r in res["rows"]):
            n_hit += 1
        for r in res["rows"]:
            r.update(table=t_index, table_kind=res["kind"], cite_column=res["cite_column"])
            records.append(r)
        t_index += 1
    return {"records": records, "tables": n_tables, "sanction_tables": n_hit}
