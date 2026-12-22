# SPDX-License-Identifier: Apache-2.0
"""Light-weight scanner for Lean 4 source: comments, declarations, structure fields, article references.

Not a Lean parser. It is exact about comments and string literals (so `--` inside a string is not a comment),
and heuristic about declarations (a keyword at the start of a line, optional modifiers and attributes).
Article references are read from names (`art12_3`, `Art16`, `a37_2`) and from comments (`제12조제3항`,
`제12조 ③`, `12③`, `Art. 12(3)`); a number after an article number in a name is taken as the paragraph (항).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

CIRCLED = {chr(0x2460 + i): i + 1 for i in range(20)} | {chr(0x3251 + i): 21 + i for i in range(15)}
CIRCLED_CLASS = "[" + "".join(CIRCLED) + "]"


@dataclass
class Comment:
    kind: str            # doc (/-- -/), mod (/-! -/), block (/- -/), line (--)
    text: str            # without the delimiters
    line: int            # first line (1-based)
    end_line: int
    decl: str | None = None      # name of the declaration or field the comment is attached to (next one)


@dataclass
class Decl:
    kind: str            # theorem lemma def abbrev structure inductive class instance opaque axiom example field
    name: str            # as written
    full: str            # with the enclosing namespaces
    line: int
    start: int           # offset in the blanked code
    signature: str = ""  # text after the name up to `:=` / `where` at bracket depth 0
    parent: str | None = None    # structure of a field


@dataclass
class Scan:
    path: str
    text: str
    code: str                           # comments blanked, same offsets and line numbers
    comments: list[Comment] = field(default_factory=list)
    decls: list[Decl] = field(default_factory=list)
    sorries: list[int] = field(default_factory=list)   # lines with the `sorry` token in code
    imports: list[str] = field(default_factory=list)


def _blank(s: str) -> str:
    return "".join(c if c == "\n" else " " for c in s)


def split_comments(text: str) -> tuple[str, list[Comment]]:
    """Return (code with comments blanked, comments). Nested block comments and string literals are handled."""
    out: list[str] = []
    comments: list[Comment] = []
    i, n, line = 0, len(text), 1
    while i < n:
        c = text[i]
        if c == '"':                                   # string literal
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            seg = text[i:j + 1]
            out.append(seg)
            line += seg.count("\n")
            i = j + 1
        elif text.startswith("--", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            comments.append(Comment("line", text[i + 2:j].strip(), line, line))
            out.append(" " * (j - i))
            i = j
        elif text.startswith("/-", i):
            kind = "doc" if text.startswith("/--", i) and not text.startswith("/--/", i) else \
                   "mod" if text.startswith("/-!", i) else "block"
            start, depth, j = i, 1, i + 2
            while j < n and depth:
                if text.startswith("/-", j):
                    depth += 1
                    j += 2
                elif text.startswith("-/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            seg = text[start:j]
            body = seg[3:-2] if kind in ("doc", "mod") else seg[2:-2]
            comments.append(Comment(kind, body.strip(), line, line + seg.count("\n")))
            out.append(_blank(seg))
            line += seg.count("\n")
            i = j
        else:
            out.append(c)
            if c == "\n":
                line += 1
            i += 1
    return "".join(out), comments


_MODS = r"(?:(?:@\[[^\]]*\]|private|protected|noncomputable|partial|unsafe|nonrec)\s+)*"
DECL_RE = re.compile(r"^[ \t]*" + _MODS + r"(theorem|lemma|def|abbrev|structure|inductive|class|instance|opaque|axiom|"
                     r"example|namespace|section|end)\b[ \t]*([^\s:({\[⟨,]*)", re.M)
OPEN, CLOSE = "([{⟨⦃", ")]}⟩⦄"


def _line_starts(code: str) -> list[int]:
    starts = [0]
    for m in re.finditer("\n", code):
        starts.append(m.end())
    return starts


def _line_of(starts: list[int], off: int) -> int:
    lo, hi = 0, len(starts)
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if starts[mid] <= off:
            lo = mid
        else:
            hi = mid
    return lo + 1


def signature_end(code: str, i: int, stop_where: bool = True) -> int:
    """Offset of the `:=` (or `where`, or a column-0 line) that ends the signature starting at i, bracket depth 0."""
    depth, n = 0, len(code)
    j = i
    while j < n and j - i < 40000:
        c = code[j]
        if c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth = max(0, depth - 1)
        elif depth == 0:
            if code.startswith(":=", j):
                return j
            if stop_where and code.startswith("where", j) and (j == 0 or not code[j - 1].isalnum()) \
                    and not code[j + 5:j + 6].isalnum():
                return j
            if c == "\n" and j + 1 < n and code[j + 1] not in " \t\n":
                return j                                   # next top-level line
        j += 1
    return j


def scan(text: str, path: str = "") -> Scan:
    code, comments = split_comments(text)
    sc = Scan(path, text, code, comments)
    starts = _line_starts(code)
    ns: list[tuple[str, str]] = []                          # (kind, name)
    cur_struct: tuple[str, int] | None = None               # (full name, decl indent)
    positions: list[tuple[int, Decl]] = []

    def prefix() -> str:
        return ".".join(nm for k, nm in ns if k == "namespace" and nm)

    for m in DECL_RE.finditer(code):
        kw, name = m.group(1), m.group(2)
        line = _line_of(starts, m.start(1))
        if kw == "namespace":
            ns.append(("namespace", name))
            continue
        if kw == "section":
            ns.append(("section", name))
            continue
        if kw == "end":
            if ns and (not name or ns[-1][1] == name or name.endswith(ns[-1][1])):
                ns.pop()
            continue
        pre = prefix()
        if name.startswith("_root_."):
            full = name[len("_root_."):]
        else:
            full = f"{pre}.{name}" if pre and name else name
        sig_end = signature_end(code, m.end())
        d = Decl(kw, name, full, line, m.start(1), code[m.end():sig_end].strip())
        sc.decls.append(d)
        positions.append((m.start(1), d))
    # structure fields: indented `name : type` lines after `structure ... where`
    for d in [p[1] for p in positions]:
        if d.kind not in ("structure", "class"):
            continue
        i = code.find("where", d.start)
        nxt = DECL_RE.search(code, d.start + 1)
        # end of the block: next column-0 non-blank, non-continuation line after the header
        j = code.find("\n", i) if i >= 0 else -1
        if i < 0 or j < 0 or (nxt and i > nxt.start()):
            continue
        end = len(code)
        for lm in re.finditer(r"\n(?=\S)", code[j:]):
            end = j + lm.start()
            break
        block = code[j:end]
        base = j
        for fm in re.finditer(r"^[ \t]+([A-Za-z_][\w'.]*(?:[ \t]+[A-Za-z_][\w'.]*)*)[ \t]*:(?![=:])", block, re.M):
            for nm in fm.group(1).split():
                sc.decls.append(Decl("field", nm, f"{d.full}.{nm}", _line_of(starts, base + fm.start(1)),
                                     base + fm.start(1), "", d.full))
    sc.decls.sort(key=lambda x: x.start)
    for m in re.finditer(r"(?<![\w.'])sorry\b", code):
        sc.sorries.append(_line_of(starts, m.start()))
    sc.imports = [m.group(1).strip() for m in re.finditer(r"^import[ \t]+(.+)$", code, re.M)]
    sc.imports = [x for line in sc.imports for x in line.split()]
    # attach comments to the next declaration or field
    for c in sc.comments:
        if c.kind in ("mod",):
            continue
        for d in sc.decls:
            if d.line > c.end_line and d.line - c.end_line <= 1:
                c.decl = d.full
                break
            if d.line > c.end_line:
                break
    return sc


# ---------------------------------------------------------------- article references

@dataclass(frozen=True)
class Ref:
    article: int
    para: int | None = None
    item: int | None = None
    gaji: int | None = None      # 제N조의M

    def key(self) -> str:
        s = f"A{self.article}" + (f"_{self.gaji}" if self.gaji else "")
        if self.para:
            s += f".P{self.para}"
        if self.item:
            s += f".I{self.item}"
        return s


_NAME_PATS = [
    re.compile(r"(?<![A-Za-z0-9])[Aa]rt(?:icle)?_?(\d+)(?:_(?:p|para)?(\d+)(?:_(?:i|item)?(\d+))?)?(?![0-9])"),
    re.compile(r"(?<![A-Za-z0-9])a(\d+)_(\d+)(?:_(\d+))?(?![0-9])"),
    re.compile(r"(?<![A-Za-z0-9])a(\d+)p(\d+)(?:i(\d+))?(?![0-9])"),
]


def name_refs(name: str) -> list[Ref]:
    """References in an identifier: art12_3 = 제12조 3항, art12_3_2 = 제12조 3항 2호, Art16 = 제16조."""
    out: list[Ref] = []
    for pat in _NAME_PATS:
        for m in pat.finditer(name):
            a, p, i = m.group(1), m.group(2), m.group(3) if m.lastindex and m.lastindex >= 3 else None
            r = Ref(int(a), int(p) if p else None, int(i) if i else None)
            if r not in out:
                out.append(r)
    return out


_RANGE = re.compile(r"제\s*\d+\s*조[^\n]{0,4}?[–—~\-][^\n]{0,4}?제\s*\d+\s*조|Arts?\.?\s*\d+\s*[–—\-~]\s*\d+")
_KO = re.compile(r"제\s*(\d+)\s*조(?:\s*의\s*(\d+))?"
                 rf"(?:\s*제\s*(\d+)\s*항|\s*({CIRCLED_CLASS}(?:\s*[,·ㆍ~\-]?\s*{CIRCLED_CLASS})*))?"
                 r"(?:\s*제\s*(\d+)\s*호)?")
_COMPACT = re.compile(rf"(?<![\d.\w])(\d{{1,3}})\s*({CIRCLED_CLASS}(?:\s*[,·ㆍ~\-]?\s*{CIRCLED_CLASS})*)")
_EN = re.compile(r"\bArt(?:icle|s?\.)?\s*(\d+)(?:\s*\(\s*(\d+)\s*\)|\s*(?:para(?:graph)?\.?|¶|§)\s*(\d+))?")


def _circled(s: str) -> list[int]:
    return [CIRCLED[c] for c in s if c in CIRCLED]


def comment_refs(text: str) -> list[tuple[Ref, int]]:
    """References in comment text with their start offsets: 제12조제3항, 제12조 ③④, 12③, Art. 12(3). Ranges
    (`제1조 – 제9조`, `Arts. 1–39`) are chapter labels, not references, and are skipped."""
    mask = list(text)
    for m in _RANGE.finditer(text):
        for k in range(m.start(), m.end()):
            mask[k] = " "
    t = "".join(mask)
    out: list[tuple[Ref, int]] = []

    def add(r: Ref, pos: int) -> None:
        if all(o[0] != r for o in out):
            out.append((r, pos))

    for m in _KO.finditer(t):
        art, gaji, p1, circ, item = m.groups()
        paras = [int(p1)] if p1 else _circled(circ or "")
        for p in paras or [None]:
            add(Ref(int(art), p, int(item) if item else None, int(gaji) if gaji else None), m.start())
    for m in _COMPACT.finditer(t):
        for p in _circled(m.group(2)):
            add(Ref(int(m.group(1)), p), m.start())
    for m in _EN.finditer(t):
        p = m.group(2) or m.group(3)
        add(Ref(int(m.group(1)), int(p) if p else None), m.start())
    return out
