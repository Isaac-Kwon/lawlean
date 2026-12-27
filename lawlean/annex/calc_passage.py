# SPDX-License-Identifier: Apache-2.0
"""Passages: where a question is answered by words, the cell, item or sentence that fits it is returned as it stands,
with its place, the items below it and the notes that name it. A passage is not a value: nothing is read from it, no
yes or no is made of it and no rule is applied to it."""
from __future__ import annotations

import re

from . import calc, calc_valid

MOST = 5                        # as many passages as are listed; more that fit are a refusal
MOST_ITEMS = 10                 # where several passages fit: the most items written out below one of them
NOTE_KEYS = ("general_rules", "notes")
TEXT_KEYS = ("general_rules", "notes", "other_text")

# (level, pattern) of the marks of an annex, the outer ones first
_MARKS = ((0, r"비\s?고(?=\s|:|$)|\[주\s?\d{0,2}\]"), (1, r"\d{1,2}\.(?!\s?\d{1,2}\.)(?=\s)"),
          (2, r"[가나다라마바사아자차카타파하]\.(?=\s)"), (3, r"\d{1,2}\)(?=\s)"),
          (4, r"[가나다라마바사아자차카타파하]\)(?=\s)"), (5, r"\(\d{1,2}\)"), (6, r"\([가나다라마바사아자차카타파하]\)"),
          (7, r"[①-⑳]"))
RE_MARK = re.compile(r"(?<![^\s])(?:" + "|".join(f"(?P<l{n}>{p})" for n, p in _MARKS) + ")")
_LETTERS = "가나다라마바사아자차카타파하"
RE_FIGURE = re.compile(r"\d[\d,.]*")
RE_SAYS = re.compile(r"[가-힣A-Za-z0-9]")
RE_NEXT_ITEM = re.compile(r"(?:\d{1,2}\.(?!\d)|[가나다라마바사아자차카타파하]\.(?:\s|$))")
# a cell of these is one sanction, however long its name
RE_SANCTION = re.compile(r"취소|말소|폐쇄|정지|제한|경고|과태료|과징금|시정|개선|주의|파면|해임|강등|감봉|견책|벌점")
RE_LISTED = re.compile(r"(?:^|\s)(?:\d{1,2}\)|\d{1,2}\.(?!\d)|[가-하]\)|[가-하]\.|\(\d{1,2}\)|[①-⑳]|[ㆍ○-](?=\s))")

DOUBT = "the words of the annex as they stand: nothing is decided from them and no rule is applied to them"
NOT_APPLIED = "the facts of the query are not applied to a passage"


def is_passage(text: str) -> bool:
    """Is the text a list or a sentence, not one name, mark or sanction?"""
    text = " ".join(str(text).split())
    if len(RE_LISTED.findall(text)) >= 2:
        return True
    if RE_SANCTION.search(text) and len(text) <= 60:
        return False
    return len(text) > 30 or text.rstrip(".").endswith("다") and len(text) > 10 or len(text) > 20 and "," in text


def _rank(level: int, mark: str) -> int:
    if level == 7:
        return ord(mark[0]) - ord("①") + 1
    core = mark.strip("()[]. ")
    if core.isdigit():
        return int(core)
    return _LETTERS.index(core) + 1 if len(core) == 1 and core in _LETTERS else 0


def segments(texts: list) -> list:
    """[{level, mark, text, path, note}] of the texts in order. A mark opens an item only where it starts a list or
    goes on from the item before it at its level, so a date or a cross reference opens none."""
    out: list = []
    last: dict = {}                                    # level -> rank of the last item at it
    path: list = []                                    # (level, mark) of the open items
    note = False
    for text in texts:
        text = str(text)
        cuts = []
        for m in RE_MARK.finditer(text):
            level = int(m.lastgroup[1:])
            mark = m[0]
            if level == 0:
                cuts.append((m.start(), 0, mark))
                last = {}
                continue
            rank = _rank(level, mark)
            if rank != 1 and last.get(level) != rank - 1:
                continue
            cuts.append((m.start(), level, mark))
            last = {k: v for k, v in last.items() if k < level}
            last[level] = rank
        if not cuts or cuts[0][0] and text[:cuts[0][0]].strip():
            cuts.insert(0, (0, None, ""))
        for n, (at, level, mark) in enumerate(cuts):
            body = text[at:cuts[n + 1][0] if n + 1 < len(cuts) else len(text)].strip()
            if not body:
                continue
            if level == 0:
                note, path = True, []
            elif level is not None:
                if note and level == 1 and not path and out and out[-1]["level"] != 0 and not out[-1]["note"]:
                    note = False
                path = [p for p in path if p[0] < level] + [(level, mark)]
            out.append({"level": level, "mark": mark, "text": " ".join(body.split()), "note": note,
                        "path": [p[1] for p in path]})
    return out


def _texts(record: dict, keys: tuple) -> list:
    entries = [e for key in keys for e in record.get(key) or []]
    entries.sort(key=lambda e: (e.get("block") or 0, e.get("row") or 0) if isinstance(e, dict) else (0, 0))
    return [str(e.get("text", "")) if isinstance(e, dict) else str(e) for e in entries]


def _notes(record: dict, names: list) -> list:
    """The notes that hold one of `names` (mark references of an item, labels of a row)."""
    found = [s["text"] for s in segments(_texts(record, NOTE_KEYS))
             if any(n in calc.sq(s["text"]) for n in names)]
    return list(dict.fromkeys(found))[:MOST]


def _item_names(path: list) -> list:
    """How a note names the item at `path`: "제3호", "제3호가목", "3호가목"."""
    if not path or not path[0].rstrip(".").isdigit():
        return []
    ho = f"제{path[0].rstrip('.')}호"
    if len(path) > 1 and path[1].rstrip(".") in _LETTERS:
        return [f"{ho}{path[1].rstrip('.')}목"]
    return [ho]


def _of_items(record: dict, words: list) -> list:
    """The items and sentences of an annex without a table that fit the words."""
    items = segments(_texts(record, TEXT_KEYS))
    flat = [calc.sq(w) for w in words]
    hits, chain = [], []                                # chain: (level, squeezed text) of the items above
    for n, s in enumerate(items):
        level = s["level"] if s["level"] is not None else 99
        chain = [c for c in chain if c[0] < level]
        own = calc.sq(s["text"])
        if flat[-1] in own and all(w in own or any(w in text for _, text in chain) for w in flat[:-1]):
            hits.append(n)
        chain.append((level, own))
    if starting := [n for n in hits if calc.sq(items[n]["text"]).startswith(flat[-1])]:
        hits = starting
    title = calc.sq(record.get("title") or "")
    if hits and all(calc.sq(items[n]["text"]) in title or title and title.startswith(calc.sq(items[n]["text"]))
                    for n in hits):                     # only the title of the annex fits: its body is the passage
        body = [s["text"] for s in items[hits[-1] + 1:] if not s["text"].startswith("■")]
        if body and sum(map(len, body)) <= 2000:
            return [{"text": items[hits[-1]]["text"], "place": {"item": []}, "items": body, "notes": []}]
        return []
    out = []
    for n in hits:
        s, below = items[n], []
        if s["level"] is not None:
            for x in items[n + 1:]:
                if x["level"] is not None and x["level"] <= s["level"]:
                    break
                below.append(x["text"])
        notes = [] if s["note"] else _notes(record, _item_names(s["path"]))
        out.append({"text": s["text"], "place": {"item": s["path"]}, "items": below,
                    "notes": [x for x in notes if x != s["text"] and x not in below]})
    return out


def _labels(c: dict) -> tuple:
    return [str(x) for x in c.get("row_key") or []], [str(x) for x in c.get("columns") or []]


def _words_of(c: dict) -> str:
    return " ".join(str(c.get("literal", "")).split())


def _below(tb: dict, c: dict) -> list:
    """The cells under a cell in rows with no key of their own: a text broken over rows or pages."""
    rows: dict = {}
    for x in tb["cells"]:
        if x["role"] != "header" and x["r"] > c["r"]:
            rows.setdefault(x["r"], []).append(x)
    out = []
    for r in sorted(rows):
        if any(str(k).strip() for x in rows[r] for k in x.get("row_key") or []) \
                or any(x["role"] == "key" and _words_of(x) for x in rows[r]) \
                or any(RE_NEXT_ITEM.match(_words_of(x)) for x in rows[r]):
            break                                       # a row of its own, or the next item
        out += [_words_of(x) for x in rows[r] if x["c"] == c["c"] and _words_of(x)]
    return out


def _of_tables(record: dict, query: dict) -> list:
    """The cells, or the rows where no column is asked, that fit the query."""
    words = [str(w) for w in query.get("row", [])]
    columns = [str(w) for w in query.get("column", [])]
    tables = [(ti, tb) for ti, tb in enumerate(record.get("tables", []))
              if all(calc.sq(w) in calc.sq(tb.get("section") or "") for w in query.get("section", []))
              and not set(tb.get("doubt") or []) - {"keys_unproven"}
              and not (tb.get("doubt") and calc._in_strips(tb))]
    found = []
    for ti, tb in tables:
        for c in tb["cells"]:
            if c["role"] != "value" or not RE_SAYS.search(_words_of(c)):
                continue                                # a mark (○, -) says nothing on its own
            row, col = _labels(c)
            keys = [("is", f"r{i}", x) for i, x in enumerate(row)] + [("is", "col", " / ".join(col))]
            # asked for a number: a cell of several figures, or of a row that leaves a case out, would pass one for it
            figures = len(RE_FIGURE.findall(_words_of(c)))
            if query.get("unit") != "action" and (figures > 1 or figures and any("제외" in x for x in row)):
                continue
            # under keys that are not proven the header must at least name the column
            if calc._fits(keys, query) and not (columns and tb.get("doubt") and not tb.get("header")):
                found.append((ti, tb, c))
    if not columns:                                     # no column asked: the whole row
        rows = {(ti, c["r"]): (ti, tb, c) for ti, tb, c in found}
        if not rows and words:                          # a table read without row keys: the row that begins so
            for ti, tb in tables:
                for c in tb["cells"]:
                    if c["role"] != "header" and calc.sq(_words_of(c)).startswith(calc.sq(words[-1])) \
                            and all(calc.sq(w) in calc.sq(" ".join(_labels(c)[0])) for w in words[:-1]):
                        rows.setdefault((ti, c["r"]), (ti, tb, c))
        found = list(rows.values())
    out = []
    for ti, tb, c in found:
        if calc._unproven_row(record, tb, c):
            return []                                   # which row the words belong to is not shown: stays refused
        row, col = _labels(c)
        quoted = [c] if columns else [x for x in tb["cells"] if x["role"] != "header" and x["r"] == c["r"]]
        if any("footnote" in (x.get("context_missing") or []) for x in quoted):
            return []                        # a figure with a note mark stuck to it is not quoted as its words
        calc_valid.seen(tb, c)
        if columns:
            text, below = _words_of(c), _below(tb, c)
        else:
            cells = sorted((x for x in tb["cells"] if x["role"] != "header" and x["r"] == c["r"]), key=lambda x: x["c"])
            text = " | ".join(t for x in cells if (t := _words_of(x)))
            below, col = [t for x in cells for t in _below(tb, x)], []
        names = [calc.sq(calc.RE_MARKER.sub("", x)) for x in row]
        doubts = [f"the table has a doubt about what belongs to what ({', '.join(tb['doubt'])})"] if tb.get("doubt") \
            else []
        out.append({"text": text, "items": below,
                    "place": {"table": ti, "section": str(tb.get("section") or ""), "row": row, "column": col},
                    "notes": _notes(record, [x for x in names if len(x) >= 4]), "doubts": doubts})
    return out


def find(record: dict, query: dict) -> list:
    """Every passage that fits the words of the query (`row`, `column`, `section`)."""
    words = [str(w) for w in query.get("row", [])] + [str(w) for w in query.get("column", [])]
    if not words or query.get("num"):
        return []
    if record.get("tables"):
        found = _of_tables(record, query)
    else:
        found = _of_items(record, words) if query.get("unit") == "action" else []
    seen, out = set(), []
    for p in found:
        if (key := (p["text"], str(p["place"]))) not in seen:
            seen.add(key)
            out.append(p)
    return out


def _plain(query: dict) -> bool:
    """A query for one lookup: nothing is computed from it and nothing is put together."""
    return not any(k in query for k in ("compute", "b", "c", "d", "e", "f", "g", "h", "share", "of"))


def _passage(got: dict, query: dict, passages: list, doubts: list) -> dict:
    # one passage is given in full; of several, one that heads a long list shows its place, heading and item count
    listed, cut = [], False
    for p in passages:
        long = len(passages) > 1 and len(p["items"]) > MOST_ITEMS
        cut = cut or long
        listed.append({"text": p["text"], "place": p["place"], "items": [] if long else p["items"],
                       "items_below": len(p["items"]), "notes": p["notes"]})
    doubts = [*doubts, *(d for p in passages for d in p.get("doubts") or []), *(["the items below a passage are counted and not written out: ask for one place to have them"]
                                                              if cut else []), DOUBT,
              *([NOT_APPLIED] if query.get("facts") else []),
              *([f"{len(listed)} passages fit the words of the query: which one is meant is not said"]
                if len(listed) > 1 else [])]
    return {**got, "status": "passage", "value": None, "unit": None, "reason": None, "cases": [], "otherwise": None,
            "disposition": None, "open_above": False, "open_below": False, "passages": listed,
            "doubts": list(dict.fromkeys(doubts)), "review_candidate": True}


def apply(got: dict, query: dict, record: dict | None) -> dict:
    """The answer as a passage where it is one: a text that was given as a value, or the words that fit a question no
    row of values answers. Everything else is returned as it is."""
    if record is None or not _plain(query):
        return got
    calc_valid.start()
    if got["status"] == "value" and query.get("unit") == "action" and not got.get("applied") \
            and not got.get("parts") and isinstance(got.get("value"), str) and is_passage(got["value"]):
        text = " ".join(got["value"].split())
        same = [p for p in find(record, query) if p["text"] == text]
        return _passage(got, query, same[:1] or [{"text": text, "place": {}, "items": [], "notes": []}],
                        got.get("doubts") or [])
    if got["status"] != "refused" or not str(got.get("reason")).startswith("no row fits"):
        return got
    passages = find(record, query)
    if not passages:
        return got
    if len(passages) > MOST:
        return {**got, "reason": f"{got['reason']}; {len(passages)} passages fit, more than the {MOST} that are listed"}
    return _passage(got, query, passages, [])
