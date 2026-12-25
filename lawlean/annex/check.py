# SPDX-License-Identifier: Apache-2.0
"""A seeded, stratified sample of typed cells for checking (stage annex_check).

Automatic part: every sampled literal must occur in the raw paragraph text of the file, read without the table model.
The rest (is this the value of this row and column?) is judged by reading sample.jsonl beside the annex."""
from __future__ import annotations

import random
import re
import zlib
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.official_net.article_dates import C, emit
from lawlean.official_net.common import SEED, Board, Cache, Result, jsonl_write

from . import build, cfb, readers

KINDS = (("fines", "과태료|과징금"), ("sanctions", "처분|제재|정지|취소"), ("fees", "수수료|사용료|점용료|요금|부담금"),
         ("rates", "요율|세율|비율|율"), ("amounts", "금액|급여|수당|연금|보상|지급|가산|액"), ("standards", "기준|정원|규격|시설"))
CLASSES = {"found": ("the literal is in the raw text of the file", "원문 텍스트에 있음"),
           "not_found": ("the literal is not in the raw text", "원문 텍스트에 없음"),
           "no_file": ("the source file is not here", "원본 파일 없음")}


def kind_of(title: str) -> str:
    return next((k for k, p in KINDS if re.search(p, title)), "other")


def raw_text(data: bytes) -> str:
    """Every paragraph's characters, in stream order, with no knowledge of tables. HWP 5 only; else the reader's text."""
    if readers.sniff(data) != "hwp5":
        return readers.read_bytes(data, marks=True).text()
    cf = cfb.Cfb(data)
    flags = int.from_bytes(cf.stream("FileHeader")[36:40], "little")
    out = []
    for name, _ in cf.listdir(cf.find("BodyText")):
        raw = cf.stream("BodyText/" + name)
        if flags & 1:
            raw = zlib.decompressobj(-15).decompress(raw, readers.MAX_SECTION)
        out += [readers.para_text(p) for tag, _, p in readers.records(raw) if tag == readers.TAG_PARA_TEXT]
    return "".join(out)


def squash(s: str) -> str:
    return re.sub(r"\s|⟦[^⟧]*⟧", "", s)


def pick(records: list[dict], n: int, cells: int) -> list[tuple[str, dict, list]]:
    """n annexes with typed value cells, spread evenly over the title kinds; up to `cells` cells of each."""
    pools: dict[str, list] = defaultdict(list)
    for r in records:
        if r["class"] == "typed":
            pools[kind_of(r["title"])].append(r)
    rng = random.Random(SEED)
    for k in sorted(pools):
        rng.shuffle(pools[k])
    chosen: list[tuple[str, dict]] = []
    while len(chosen) < n and any(pools.values()):
        for k in sorted(pools):
            if pools[k] and len(chosen) < n:
                chosen.append((k, pools[k].pop()))
    out = []
    for k, r in chosen:
        typed = [(t, c) for t in r["tables"] for c in t["cells"] if c["role"] == "value" and c["value"]]
        out.append((k, r, rng.sample(typed, min(cells, len(typed)))))
    return out


def annex_check(a, cache: Cache, board: Board, dest: Path) -> None:
    build.unused(dest, "cells.jsonl")
    source = build.locate_input(a, build.TABLES_FILE, a.tables)
    a.extra_inputs = [Path(source).as_posix()]
    files = Path(a.files) if a.files else cache.root / "files"
    board.step("tables")
    records = [r for r in build.read_records(source) if r["class"] == "typed"]
    chosen = pick(records, a.annexes, a.cells)
    rows: list[dict] = []
    board.step("sample", len(chosen))
    for i, (kind, r, cells) in enumerate(chosen):
        path = files / r["source_file"] if r["source_file"] else None
        raw = squash(raw_text(path.read_bytes())) if path and path.is_file() else None
        for t, c in cells:
            cls = "no_file" if raw is None else "found" if squash(c["literal"]) in raw else "not_found"
            rows.append({"class": cls, "kind": kind, "id": r["id"], "title": r["title"], "source_file": r["source_file"],
                         "block": t["block"], "row": c["r"], "column": c["c"], "row_key": " / ".join(c["row_key"]),
                         "columns": " / ".join(c["columns"]), "literal": c["literal"], "value": c["value"]})
        board.tick(i + 1)
    jsonl_write(Path(dest) / "cells.jsonl", rows)
    stats = Counter(f"annexes.{k}" for k, _, _ in chosen)
    stats.update(f"cells.{r['class']}" for r in rows)
    stats["annexes"], stats["cells"] = len(chosen), len(rows)
    res = Result("annex_check", "Sampled annex cells for checking", "점검용 별표 칸 표본", CLASSES, a)
    res.step("sample", "Seeded sample, spread over title kinds", "제목 유형별 시드 표본", [], dict(stats))
    emit(res, a, dest, cache, rows,
         [C("kind", "Kind", "text", "유형"), C("title", "Annex", "text", "별표"), C("row_key", "Row", "text", "행"),
          C("columns", "Column", "text", "열"), C("literal", "Cell", "text", "원문"), C("class", "Raw text", "text", "원문 대조")],
         dict(sorted(stats.items())),
         [f"{a.annexes} annexes with typed value cells, seed {SEED}, spread over the title kinds; up to {a.cells} cells each.",
          "Automatic check: the literal occurs in the raw paragraph text of the file (read without the table model).",
          "Row and column assignment and the parsed value are for a reader to judge; no PDF rendering is read here."],
         {"input": Path(source).as_posix()})
