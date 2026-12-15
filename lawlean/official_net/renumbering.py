# SPDX-License-Identifier: Apache-2.0
"""Article renumbering: references to an old article number after a move (LAWGO_ANALYSES B4).

eflaw bodies mark a moved article: `조문이동이전` holds the number the article had before ("001600" = 제16조,
"001215" = 제12조의15), `조문이동이후` the number the article that stood here went to; `조문참고자료` says it in words
("[제16조에서 이동 <2003.3.22>]"). The renumber map below is built from those marks. A reference of the pinned text that
still points at the old number is a candidate for a number that was not updated.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo

from .article_dates import C, Scope, article_uid, articles_of, body_files, emit
from .common import Board, Cache, MissingData, Result
from .versions import amended_on, digits, eflaw_versions, law_rows, read_units

CLASSES = {
    "dangling_old_number": ("the pinned text cites the old number and has no such unit now",
                            "고정 본문이 옛 번호를 인용하는데 그 번호의 조문이 없음"),
    "reused_old_number": ("the pinned text cites the old number, which a different article now holds",
                          "고정 본문이 옛 번호를 인용하는데 그 번호를 다른 조문이 쓰고 있음"),
    "pin_older_than_move": ("the pinned text is older than the move, so it may still be right",
                            "고정 본문이 이동보다 오래되어 지금도 맞을 수 있음"),
}
RE_MOVE_CODE = re.compile(r"(\d{4})(\d{2})")
RE_MOVE_NOTE = re.compile(r"이동\s*<\s*(\d{4})\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})")
RE_MARKED = re.compile(r'"조문이동(?:이전|이후)"\s*:\s*"(?!0{6}")\d{6}"')


def decode(code) -> tuple[int, int] | None:
    """"001215" -> (12, 15); empty or "000000" (no move) -> None."""
    m = RE_MOVE_CODE.fullmatch(str(code or "").strip())
    if not m or not int(m[1]):
        return None
    return int(m[1]), int(m[2])


def label(n: int, b: int) -> str:
    return f"제{n}조" + (f"의{b}" if b else "")


def read_marked(cache: Cache, path: Path):
    """The body at `path` when it marks a move. Every file is recorded in the cache snapshot, but only a body with a
    mark is parsed (most carry none)."""
    rel = path.relative_to(cache.root).as_posix()
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if cache.only is not None and cache.only.get(rel) != sha:
        cache.skipped["changed_since_snapshot"] += 1
        return None
    cache.read[rel] = (len(data), sha)
    if not RE_MARKED.search(data.decode("utf-8", "replace")):
        return None
    return cache.load(path).get("법령")          # a second read of this one file: the record above already holds it


def moves_of(uid: str, body: dict, version: dict) -> list[dict]:
    out = []
    for art in articles_of(body):
        here = (lawgo.number(art.get("조문번호")), lawgo.number(art.get("조문가지번호")))
        note = str(art.get("조문참고자료") or "")
        found = RE_MOVE_NOTE.search(note)
        moved_on = f"{found[1]}{int(found[2]):02d}{int(found[3]):02d}" if found else ""
        for field, old, new in (("조문이동이전", decode(art.get("조문이동이전")), here),
                                ("조문이동이후", here, decode(art.get("조문이동이후")))):
            if old and new and old != new and decode(art.get(field)):
                out.append({"law": uid, "old": label(*old), "new": label(*new), "old_uid": article_uid(uid, *old),
                            "new_uid": article_uid(uid, *new), "moved_on": moved_on, "version_mst": version["mst"],
                            "version_effective": version["effective"], "told_by": field, "note": note[:120]})
    return out


def renumbering(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    pin = law_rows(a.units / "laws.jsonl")
    board.step("eflawList")
    versions = eflaw_versions(cache, board)
    files = body_files(cache)
    if not files:
        raise MissingData(f"no cached eflaw bodies in {cache.root}")
    plan = []
    for uid, vs in sorted(versions.items()):
        if not scope.has(uid, *{v["name"] for v in vs[-1:]}):
            continue
        usable = [v for v in vs if f"{v['mst']}-{v['effective']}" in files and (a.versions == "all" or v["effective"] <= a.date)]
        plan += [(uid, v) for v in (usable if a.versions == "all" else usable[-1:])]
    board.step("bodies", len(plan))
    found: dict[tuple, dict] = {}
    for i, (uid, v) in enumerate(plan):
        board.tick(i + 1, len(plan))
        body = read_marked(cache, files[f"{v['mst']}-{v['effective']}"])
        for m in moves_of(uid, body, v) if body else []:
            key = (m["law"], m["old"], m["new"])
            if key not in found or (not found[key]["moved_on"] and m["moved_on"]):
                found[key] = m
        board.peek(list(found.values()), {"moves": len(found)})
    moves = sorted(found.values(), key=lambda m: (m["law"], m["old_uid"], m["new_uid"]))
    old_index: dict[str, list[dict]] = defaultdict(list)
    for m in moves:
        old_index[m["old_uid"]].append(m)

    board.step("edges")
    hits = []
    for e in lawgo.jsonl(a.graph / "edges.jsonl"):
        if e.get("kind") != "ref" or not e.get("dst"):
            continue
        target = e.get("dst_missing") or e["dst"]
        article = ".".join(target.split(".")[:2])
        for m in old_index.get(article, ()):
            hits.append((e, target, m))
    board.step("dates", len(hits))
    units = read_units(a.units / "units.jsonl", {h[0]["src"] for h in hits})
    rows = []
    for i, (e, target, m) in enumerate(hits):
        src_law = pin.get(e["src"].split(".")[0], {})
        tgt_law = pin.get(m["law"], {})
        pinned = digits(tgt_law.get("effective"))
        amended = amended_on(units, e["src"])
        if m["moved_on"] and pinned and pinned < m["moved_on"]:
            cls = "pin_older_than_move"
        else:
            cls = "dangling_old_number" if e.get("dst_missing") else "reused_old_number"
        order = "order_unknown"
        if m["moved_on"] and amended:
            order = "amended_since_move" if amended >= m["moved_on"] else "valid_when_written"
        rows.append({"uid": e["src"], "law_title": src_law.get("title", ""), "surface": e.get("surface", ""),
                     "target": target, "target_title": tgt_law.get("title", ""), "old_number": m["old"],
                     "new_number": m["new"], "new_uid": m["new_uid"], "moved_on": m["moved_on"], "citing_amended": amended,
                     "order": order, "class": cls})
        board.tick(i + 1, len(hits))
        board.peek(rows, dict(Counter(r["class"] for r in rows)))
    order_of = {c: n for n, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order_of[r["class"]], r["uid"], r["target"]))
    res = Result("official_renumbering", "Article renumbering", "조문 번호 이동", CLASSES)
    res.step("moves", "Renumber map from the move marks of the bodies", "본문의 이동 표시로 만든 번호 이동표", moves,
             {"moves": len(moves), "laws": len({m["law"] for m in moves}), "bodies": len(plan)})
    res.step("refs", "References that point at an old number", "옛 번호를 가리키는 인용",
             [{"uid": h[0]["src"], "target": h[1], "old": h[2]["old"], "new": h[2]["new"]} for h in hits],
             {"references": len(hits)})
    res.step("classify", "Classify against the pinned text and the dates", "고정 본문과 날짜로 분류", rows)
    emit(res, a, dest, cache, rows,
         [C("uid", "Citing unit", "unit_id", "인용 단위"), C("law_title", "Law", "text", "법령명"),
          C("surface", "Wording", "text", "인용 문구"), C("old_number", "Old number", "text", "옛 번호"),
          C("new_number", "New number", "text", "새 번호"), C("moved_on", "Moved on", "text", "이동일"),
          C("order", "Order", "text", "선후"), C("class", "Class", "text", "분류")],
         {"bodies_read": len(plan), "moves": len(moves), "laws_with_moves": len({m["law"] for m in moves}),
          "references_to_old_numbers": len(hits)},
         ["Moves: `조문이동이전` (the article was moved here from that number) and `조문이동이후` (the article that stood here",
          "  went to that number) of the eflaw bodies, six digits = four for the article, two for its branch.",
          "  The date comes from the `조문참고자료` note when it has one. Moves are deduplicated per law and number pair.",
          f"Bodies read: {'every cached version' if a.versions == 'all' else 'the version in force on the reference date'} "
          "of each law (`--versions`); a move mark persists in later versions of the same law.",
          "References: `ref` edges of the reference graph whose target (or missing target) is the old article.",
          "  dangling = the old number has no unit in the pinned text; reused = another article holds it now.",
          "Order compares the citing unit's latest amendment tag with the move date; amendments of a whole law are not dated here.",
          "Unmoved references that are fine because the citing text was written after the move cannot be told apart by date alone."],
         {"date": a.date, "versions": a.versions}, extra={"renumber_map": moves}, scope=scope)
