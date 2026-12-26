# SPDX-License-Identifier: Apache-2.0
"""Text and tables of annex files: hwpx (XML), HWP 5 (compound file with record streams), plain text and HTML.

A file is read into a `Doc`: `blocks` is a list of paragraphs `{"t": "p", "text": ...}` and tables
`{"t": "tbl", "rows": [[cell text, ...], ...], "anchor": [[bool, ...], ...]}` (merged cells repeat their text over the
cells they cover, so every row has the full width; `anchor` is true on the first cell of each merged cell; `paras` holds
the paragraphs of the cells that have two or more, keyed "row,column"; `lead`, on a table nested in a cell, the lines of
that cell since the nested table before it; `places` their lines with the empty ones, where
those tell which lines of a fuller neighbour they stand beside; `open_top` (HWP 5) the grid positions [row, column]
where no line is drawn between a cell and the one above, absent where the lines are not read). PDF is not read (no parser is installed): the
status says so. Files are untrusted data and are
never executed; sizes are bounded; failures return a status, they do not raise."""
from __future__ import annotations

import html
import re
import struct
import zipfile
import zlib
from dataclasses import dataclass, field
from xml.etree import ElementTree as ET

from .cfb import Cfb, CfbError

MAX_XML = 80 * 1024 * 1024
MAX_SECTION = 200 * 1024 * 1024
MAX_SECTIONS = 64
MAX_CELLS = 20000


@dataclass
class Doc:
    format: str                                   # hwpx | hwp5 | text | html | pdf | hwp3 | image | other
    status: str                                   # ok | unsupported | encrypted | error
    blocks: list[dict] = field(default_factory=list)
    why: str = ""
    objects: dict = field(default_factory=dict)   # equation / picture / ole objects whose content is not text

    @property
    def tables(self) -> list[dict]:
        return [b for b in self.blocks if b["t"] == "tbl"]

    def text(self) -> str:
        out = []
        for b in self.blocks:
            out.append(b["text"] if b["t"] == "p" else "\n".join(" | ".join(r) for r in b["rows"]))
        return "\n".join(out)


def sniff(data: bytes) -> str:
    if data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return "hwp5"
    if data[:4] == b"PK\x03\x04":
        return "hwpx"
    if data[:4] == b"%PDF":
        return "pdf"
    if data[:3] == b"HWP":
        return "hwp3"
    if data[:3] == b"GIF" or data[:2] == b"BM" or data[:3] == b"\xff\xd8\xff" or data[:4] == b"\x89PNG":
        return "image"
    head = data[:2048].lstrip().lower()
    if head.startswith((b"<!doctype html", b"<html", b"<?xml", b"<!--", b"<table", b"<div", b"<p", b"&nbsp")):
        return "html"
    sample = data[:4096]
    if sample and b"\x00" not in sample and decode_text(sample[:2000]) is not None:
        return "text"
    return "other"


def decode_text(data: bytes) -> str | None:
    for enc in ("utf-8-sig", "cp949"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return None


MARK = {"equation": "⟦equation: %s⟧", "picture": "⟦picture⟧", "ole": "⟦ole⟧"}


class _Marks:
    """Counts the objects of a document; with `on`, the text of the paragraph or cell that holds one says so."""

    def __init__(self, on: bool) -> None:
        self.on, self.count = on, {}

    def __call__(self, kind: str, script: str = "") -> str:
        self.count[kind] = self.count.get(kind, 0) + 1
        if not self.on:
            return ""
        return MARK[kind] % " ".join(script.split()) if kind == "equation" else MARK[kind]


# ---- hwpx -----------------------------------------------------------------------------------------------------
def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _para_text(p: ET.Element, marks: _Marks | None = None) -> str:
    """Text of a paragraph element without the text of the tables inside it."""
    out: list[str] = []

    def walk(e: ET.Element) -> None:
        for c in e:
            n = _local(c.tag)
            if n == "t":
                out.append(c.text or "")
                for g in c:
                    gn = _local(g.tag)
                    out.append("\t" if gn == "tab" else "\n" if gn == "lineBreak" else " " if gn == "fwSpace" else "")
                    out.append(g.tail or "")
            elif n == "equation" and marks:
                out.append(marks("equation", next((g.text or "" for g in c if _local(g.tag) == "script"), "")))
            elif n in ("pic", "ole") and marks:
                out.append(marks("picture" if n == "pic" else "ole"))
            elif n in ("tbl", "pic", "equation", "ole", "container", "rect", "ellipse", "line", "polygon", "curve"):
                continue
            elif n == "tab":
                out.append("\t")
            elif n == "lineBreak":
                out.append("\n")
            else:
                walk(c)

    walk(p)
    return "".join(out)


def _lines(parts: list[str]) -> list[str]:
    """The paragraphs and forced lines of a cell; a table block keeps them beside the joined text when there are two or
    more (`paras`, keyed "row,column" of the cell's first position)."""
    return [x.strip() for p in parts for x in p.split("\n") if x.strip()]


def _paras(cells: list[tuple[int, int, list[str]]], rows: list[list[str]]) -> dict[str, list[str]]:
    out = {}
    for r, c, parts in cells:
        lines = _lines(parts)
        if len(lines) > 1 and r < len(rows) and c < len(rows[r]):
            out[f"{r},{c}"] = lines
    return out


def _places(cells: list[tuple[int, int, list[str]]], rows: list[list[str]]) -> dict[str, list[str]]:
    """The lines of a cell with its empty ones ("" holds the place of a bracket that has no charge), kept only where
    they say which lines of a fuller cell of the row its own lines stand beside: an empty line before or between its
    text, and another cell of the row with more lines of text over the same number of lines."""
    full = []
    for r, c, parts in cells:
        lines = [x.strip() for p in parts for x in p.split("\n")]
        while lines and not lines[-1]:
            lines.pop()
        full.append((r, c, lines))
    most: dict[tuple[int, int], int] = {}                # (row, lines) -> the most lines of text among its cells
    for r, _, lines in full:
        most[r, len(lines)] = max(most.get((r, len(lines)), 0), sum(map(bool, lines)))
    return {f"{r},{c}": lines for r, c, lines in full
            if r < len(rows) and c < len(rows[r]) and 0 < sum(map(bool, lines)) < most[r, len(lines)]
            and "" in lines}


def _tbl(rows, anchor, paras, inner: bool, places: dict | None = None, lead: list | None = None) -> dict:
    return {"t": "tbl", "rows": rows, "anchor": anchor, **({"paras": paras} if paras else {}),
            **({"places": places} if places else {}), **({"nested": True} if inner else {}),
            **({"lead": lead} if lead else {})}


def _cell_parts(tc: ET.Element, marks: _Marks | None = None) -> list[str]:
    """The text of a cell; tables nested in it are read as tables of their own, not as text."""
    parts: list[str] = []

    def walk(e: ET.Element) -> None:
        for c in e:
            n = _local(c.tag)
            if n == "p":
                parts.append(_para_text(c, marks).strip())
            elif n != "tbl":
                walk(c)

    walk(tc)
    return parts


def _grid(cells: list[tuple[int, int, int, int, str]]) -> tuple[list[list[str]], list[list[bool]]]:
    """(row, col, rowspan, colspan, text) -> a rectangular grid in which a merged cell fills the cells it covers, and
    the same grid of flags that are true on the first (top left) cell of every merged cell."""
    if not cells or len(cells) > MAX_CELLS:
        return [], []
    nr = min(max(r + max(rs, 1) for r, _, rs, _, _ in cells), 2000)
    nc = min(max(c + max(cs, 1) for _, c, _, cs, _ in cells), 200)
    grid = [["" for _ in range(nc)] for _ in range(nr)]
    anchor = [[False] * nc for _ in range(nr)]
    for r, c, rs, cs, text in cells:
        if r < nr and c < nc:
            anchor[r][c] = True
        for i in range(r, min(r + max(rs, 1), nr)):
            for j in range(c, min(c + max(cs, 1), nc)):
                if not grid[i][j]:
                    grid[i][j] = text
    return grid, anchor


def _own_cells(e: ET.Element):
    for c in e:
        if _local(c.tag) == "tc":
            yield c
        else:
            yield from _own_cells(c)


def _hwpx_leads(tc: ET.Element, marks: _Marks | None = None) -> list[tuple[ET.Element, list[str]]]:
    """The tables nested in a cell, each with the lines of the cell between it and the table before it: the titles that
    say which table is which."""
    out: list[tuple[ET.Element, list[str]]] = []
    lines: list[str] = []

    def walk(e: ET.Element) -> None:
        nonlocal lines
        for c in e:
            n = _local(c.tag)
            if n == "p":
                text = _para_text(c, marks if marks is None else _Marks(marks.on)).strip()
                lines += _lines([text])
                for t in _top_tables(c):
                    out.append((t, lines))
                    lines = []
            elif n == "tbl":
                out.append((c, lines))
                lines = []
            else:
                walk(c)

    walk(tc)
    return out


def _hwpx_table(tbl: ET.Element, nested: list, marks: _Marks | None = None) -> tuple[list, list, dict]:
    cells, lines = [], []
    for tc in _own_cells(tbl):
        nested.extend(_hwpx_leads(tc, marks))
        r = c = 0
        rs = cs = 1
        for ch in tc:
            n = _local(ch.tag)
            if n == "cellAddr":
                c, r = int(ch.get("colAddr", 0)), int(ch.get("rowAddr", 0))
            elif n == "cellSpan":
                cs, rs = int(ch.get("colSpan", 1)), int(ch.get("rowSpan", 1))
        parts = _cell_parts(tc, marks)
        cells.append((r, c, rs, cs, " ".join(x for x in parts if x)))
        lines.append((r, c, parts))
    rows, anchor = _grid(cells)
    return rows, anchor, _paras(lines, rows), _places(lines, rows)


def _top_tables(e: ET.Element):
    """The tables below `e` that are not inside another table."""
    for c in e:
        if _local(c.tag) == "tbl":
            yield c
        else:
            yield from _top_tables(c)


def _hwpx_blocks(root: ET.Element, marks: _Marks | None = None) -> list[dict]:
    blocks: list[dict] = []

    def visit(p: ET.Element) -> None:
        text = _para_text(p, marks).strip()
        if text:
            blocks.append({"t": "p", "text": text})
        todo = [(e, False, []) for e in _top_tables(p)]
        while todo:
            e, inner, lead = todo.pop(0)
            nested: list = []
            rows, anchor, paras, places = _hwpx_table(e, nested, marks)
            if rows:
                blocks.append(_tbl(rows, anchor, paras, inner, places, lead))
            todo[:0] = [(n, True, x) for n, x in nested]

    for p in root:
        if _local(p.tag) == "p":
            visit(p)
    return blocks


def read_hwpx(data: bytes, marks: bool = False) -> Doc:
    try:
        z = zipfile.ZipFile(__import__("io").BytesIO(data))
        names = sorted((n for n in z.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n)),
                       key=lambda n: int(re.findall(r"\d+", n)[0]))
        if not names:
            return Doc("hwpx", "unsupported", why="no Contents/section*.xml (not a hwpx document)")
        blocks: list[dict] = []
        found = _Marks(marks)
        for n in names[:MAX_SECTIONS]:
            if z.getinfo(n).file_size > MAX_XML:
                return Doc("hwpx", "error", why="section too large")
            raw = z.read(n)
            if b"<!ENTITY" in raw[:4096] or b"<!DOCTYPE" in raw[:512]:
                return Doc("hwpx", "error", why="DTD in section xml")
            blocks += _hwpx_blocks(ET.fromstring(raw), found)
        return Doc("hwpx", "ok", blocks, objects=found.count)
    except (zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, RuntimeError, NotImplementedError) as e:
        return Doc("hwpx", "error", why=f"{type(e).__name__}: {e}"[:200])


# ---- HWP 5 ----------------------------------------------------------------------------------------------------
TAG_PARA_HEADER, TAG_PARA_TEXT, TAG_CTRL_HEADER, TAG_LIST_HEADER, TAG_TABLE = 0x42, 0x43, 0x47, 0x48, 0x4D
TAG_BORDER_FILL = 0x14                                  # DocInfo: the lines and fill of a cell, numbered from 1
_INLINE_EXT = set(range(1, 4)) | set(range(4, 10)) | {11, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23}


def records(stream: bytes):
    """(tag, level, payload) of the records of one decompressed stream."""
    pos, n = 0, len(stream)
    while pos + 4 <= n:
        h, = struct.unpack_from("<I", stream, pos)
        pos += 4
        tag, level, size = h & 0x3FF, (h >> 10) & 0x3FF, h >> 20
        if size == 0xFFF:
            if pos + 4 > n:
                return
            size, = struct.unpack_from("<I", stream, pos)
            pos += 4
        if pos + size > n:
            return
        yield tag, level, stream[pos:pos + size]
        pos += size


def para_text(payload: bytes) -> str:
    """The characters of a PARA_TEXT record: control characters are dropped, a tab and a line break are kept."""
    out, i, n = [], 0, len(payload) - len(payload) % 2
    while i < n:
        c, = struct.unpack_from("<H", payload, i)
        if c >= 32:
            out.append(chr(c))
            i += 2
        elif c in _INLINE_EXT:
            if c == 9:
                out.append("\t")
            i += 16
        else:
            if c == 10:
                out.append("\n")
            elif c == 24 or c == 30 or c == 31:
                out.append("-" if c == 24 else " ")
            i += 2
    text = "".join(out)
    if any("\ud800" <= c <= "\udfff" for c in text):     # code units of characters beyond U+FFFF: join each pair
        text = text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")
    return text


class _Node:
    __slots__ = ("tag", "payload", "kids")

    def __init__(self, tag: int, payload: bytes) -> None:
        self.tag, self.payload, self.kids = tag, payload, []


def _tree(stream: bytes) -> list[_Node]:
    root: list[_Node] = []
    stack: list[tuple[int, _Node]] = []
    for tag, level, payload in records(stream):
        node = _Node(tag, payload)
        while stack and stack[-1][0] >= level:
            stack.pop()
        (stack[-1][1].kids if stack else root).append(node)
        stack.append((level, node))
    return root


TAG_OLE, TAG_PICTURE, TAG_EQEDIT = 0x54, 0x55, 0x58


def _descendants(node: _Node):
    for k in node.kids:
        yield k
        yield from _descendants(k)


def _objects(p: _Node, marks: _Marks) -> str:
    """Marks of the equation and drawing objects of a paragraph, and the text of its text boxes (marks on only)."""
    out = []
    for k in p.kids:
        if k.tag != TAG_CTRL_HEADER or k.payload[:4] not in (b"deqe", b" osg"):
            continue
        for d in [k, *_descendants(k)]:
            if d.tag == TAG_EQEDIT and len(d.payload) >= 6:
                n, = struct.unpack_from("<H", d.payload, 4)
                out.append(marks("equation", d.payload[6:6 + 2 * n].decode("utf-16-le", "replace")))
            elif d.tag == TAG_PICTURE:
                out.append(marks("picture"))
            elif d.tag == TAG_OLE:
                out.append(marks("ole"))
            elif d.tag == TAG_PARA_HEADER and marks.on:
                out.append(" " + "".join(para_text(x.payload) for x in d.kids if x.tag == TAG_PARA_TEXT).strip())
    return "".join(out)


def _text_of(p: _Node, marks: _Marks | None = None) -> str:
    text = "".join(para_text(k.payload) for k in p.kids if k.tag == TAG_PARA_TEXT)
    return text + _objects(p, marks) if marks else text


def _hwp_lines(doc_info: bytes) -> list[tuple[int, int]]:
    """(top, bottom) line type of every border fill, in the order cells name them; 0 is no line. A fill is two bytes of
    flags and then type, width and colour of the left, right, top and bottom line."""
    return [(p[14], p[20]) for tag, _, p in records(doc_info) if tag == TAG_BORDER_FILL and len(p) >= 26]


def _open_tops(cells: list[list], fills: list[int], lines: list[tuple[int, int]]) -> list[list[int]] | None:
    """The grid positions (row, column) where no line is drawn between a cell and the cell above it: neither of the two
    draws one. None where the file does not say for some cell."""
    if not fills or any(not 0 < f <= len(lines) for f in fills):
        return None
    at = {}
    for n, (r, c, rs, cs, _) in enumerate(cells):
        if r + max(rs, 1) > 2000 or c + max(cs, 1) > 200:
            return None
        for i in range(r, r + max(rs, 1)):
            for j in range(c, c + max(cs, 1)):
                at.setdefault((i, j), n)
    return [[r, c] for (r, c), n in sorted(at.items())
            if (up := at.get((r - 1, c))) is not None and up != n
            and not lines[fills[n] - 1][0] and not lines[fills[up] - 1][1]]


def _hwp_table(ctrl: _Node, nested: list, marks: _Marks | None = None,
               lines_of: list | None = None) -> tuple[list, list, dict, list | None]:
    cells, cur, fills = [], None, []
    for k in ctrl.kids:
        if k.tag == TAG_LIST_HEADER and len(k.payload) >= 16:
            col, row, cs, rs = struct.unpack_from("<HHHH", k.payload, 8)
            cur = [row, col, rs, cs, []]
            cells.append(cur)
            fills.append(struct.unpack_from("<H", k.payload, 32)[0] if len(k.payload) >= 34 else 0)
            lead: list[str] = []                            # lines since the last table nested in this cell
        elif k.tag == TAG_PARA_HEADER and cur is not None:
            cur[4].append(_text_of(k, marks))
            lead += _lines([cur[4][-1]])
            for c in k.kids:
                if c.tag == TAG_CTRL_HEADER and c.payload[:4] == b" lbt":
                    nested.append((c, lead))
                    lead = []
    rows, anchor = _grid([(r, c, rs, cs, " ".join(x.strip() for x in parts if x.strip())) for r, c, rs, cs, parts in cells])
    lines = [(r, c, parts) for r, c, _, _, parts in cells]
    return rows, anchor, _paras(lines, rows), _places(lines, rows), _open_tops(cells, fills, lines_of or [])


def _hwp_blocks(nodes: list[_Node], marks: _Marks | None = None, lines_of: list | None = None) -> list[dict]:
    blocks: list[dict] = []
    for p in nodes:
        if p.tag != TAG_PARA_HEADER:
            continue
        text = _text_of(p, marks).strip()
        if text:
            blocks.append({"t": "p", "text": text})
        for k in p.kids:
            if k.tag == TAG_CTRL_HEADER and k.payload[:4] == b" lbt":
                todo = [(k, False, [])]
                while todo:
                    e, inner, lead = todo.pop(0)
                    nested: list = []
                    rows, anchor, paras, places, open_top = _hwp_table(e, nested, marks, lines_of)
                    if rows:
                        blocks.append(_tbl(rows, anchor, paras, inner, places, lead))
                        if open_top is not None:
                            blocks[-1]["open_top"] = open_top
                    todo[:0] = [(n, True, x) for n, x in nested]
    return blocks


def read_hwp5(data: bytes, marks: bool = False) -> Doc:
    try:
        cf = Cfb(data)
        head = cf.stream("FileHeader")
        if not head.startswith(b"HWP Document File") or len(head) < 40:
            return Doc("hwp5", "unsupported", why="no HWP 5 file header")
        flags, = struct.unpack_from("<I", head, 36)
        if flags & 2 or flags & 4:
            return Doc("hwp5", "encrypted", why="password or distribution document")
        sections = sorted((n for n, _ in cf.listdir(cf.find("BodyText"))) if cf.find("BodyText") is not None else [],
                          key=lambda n: int(re.findall(r"\d+", n)[0]) if re.findall(r"\d+", n) else 0)
        if not sections:
            return Doc("hwp5", "unsupported", why="no BodyText streams")
        blocks: list[dict] = []
        found = _Marks(marks)
        info = cf.stream("DocInfo")
        if flags & 1:
            info = zlib.decompressobj(-15).decompress(info, MAX_SECTION)
        lines_of = _hwp_lines(info)
        for name in sections[:MAX_SECTIONS]:
            raw = cf.stream("BodyText/" + name)
            if flags & 1:
                d = zlib.decompressobj(-15)
                raw = d.decompress(raw, MAX_SECTION)
            blocks += _hwp_blocks(_tree(raw), found, lines_of)
        return Doc("hwp5", "ok", blocks, objects=found.count)
    except (CfbError, zlib.error, struct.error, IndexError, ValueError, RecursionError) as e:
        return Doc("hwp5", "error", why=f"{type(e).__name__}: {e}"[:200])


# ---- text and html ----------------------------------------------------------------------------------------------
_TAG = re.compile(r"<[^>]+>")
_ROW = re.compile(r"<tr\b.*?</tr\s*>", re.I | re.S)
_CELL = re.compile(r"<t[dh]\b[^>]*>(.*?)</t[dh]\s*>", re.I | re.S)


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", s))).strip()


def read_text(data: bytes) -> Doc:
    text = decode_text(data)
    if text is None:
        return Doc("text", "error", why="not decodable as utf-8 or cp949")
    return Doc("text", "ok", [{"t": "p", "text": ln.strip()} for ln in text.splitlines() if ln.strip()])


def read_html(data: bytes) -> Doc:
    text = decode_text(data)
    if text is None:
        return Doc("html", "error", why="not decodable as utf-8 or cp949")
    blocks: list[dict] = []
    pos = 0
    for m in re.finditer(r"<table\b.*?</table\s*>", text, re.I | re.S):
        blocks += [{"t": "p", "text": ln} for ln in (_clean(x) for x in re.split(r"<br\s*/?>|</p>|</div>", text[pos:m.start()], flags=re.I)) if ln]
        rows = [[_clean(c) for c in _CELL.findall(r)] for r in _ROW.findall(m.group(0))]
        rows = [r for r in rows if r]
        if rows:
            w = max(len(r) for r in rows)
            blocks.append({"t": "tbl", "rows": [r + [""] * (w - len(r)) for r in rows],
                           "anchor": [[True] * w for _ in rows]})
        pos = m.end()
    blocks += [{"t": "p", "text": ln} for ln in (_clean(x) for x in re.split(r"<br\s*/?>|</p>|</div>", text[pos:], flags=re.I)) if ln]
    return Doc("html", "ok", blocks)


def read_bytes(data: bytes, hint: str = "", marks: bool = False) -> Doc:
    """Read a file's content; the format comes from the leading bytes, `hint` (the extension) only breaks ties.
    With `marks`, equations, pictures and OLE objects are marked in the text and text boxes are read."""
    kind = sniff(data)
    if kind == "hwp5":
        return read_hwp5(data, marks)
    if kind == "hwpx":
        return read_hwpx(data, marks)
    if kind == "text":
        return read_text(data)
    if kind == "html":
        return read_html(data)
    return Doc(kind, "unsupported", why={"pdf": "no PDF parser installed", "hwp3": "HWP 3 is not read",
                                         "image": "image, no text"}.get(kind, "unknown format"))
