# SPDX-License-Identifier: Apache-2.0
"""Building blocks for full-screen terminal dashboards of long-running scripts. Standard library only.

Nothing here knows a particular script: a script makes a snapshot of its state, draws it with these pieces and maps
its own keys. Every full-screen script view uses it: scripts/collect_lawgo_all.py (scripts/lawgo_dashboard.py),
lawlean/platform/tui.py (13, 14, 04), lawlean/verify/dash.py (verify_refs, extract_rules), scripts/split_export.py.

  text width    cw dw cut cut_left pad rpad clean       Korean and other wide characters count two columns
  numbers       num knum size dur age clock per_s pct_of
  drawing       Theme (glyph set + colour roles) Line bar sparkline
  tables        Col layout_cols table_line head_line     widths from content; least important columns drop first
  layout        allocate (rows per section by a priority ladder) Section Frame (boxes, titled rules, side-by-side)
  terminal      Console (alternate screen, diff drawing, keys) Dashboard (selection, help, toast, confirm) use_tui
  plain mode    Ticker (a status line every n seconds when there is no terminal)
  batch view    batch_screen (title, status lines, progress bar, tables, log) progress_line Capture
  disk          DiskScan (bytes and files of a directory, counted in the background) disk_free

Glyph sets: `unicode` (Windows Terminal, VS Code and most terminals), `basic` (block and box characters of the
classic console fonts), `ascii` (classic console with a CJK code page, which draws box characters two columns
wide). Colours only repeat what the text says; NO_COLOR or color=False turns them off.
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import threading
import time
import unicodedata
from pathlib import Path

# ── text width ───────────────────────────────────────────────────────────────────────────────────────

_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]+")


def cw(ch: str) -> int:
    if ch < " " or "\x7f" <= ch < "\xa0" or unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def dw(s: str) -> int:
    return len(s) if s.isascii() and s.isprintable() else sum(cw(c) for c in s)


def clean(s) -> str:
    """One line of printable text: no newlines, tabs or escape sequences (messages come from outside)."""
    return _CONTROL.sub(" ", str(s))


def cut(s: str, w: int, ell: str = "…") -> str:
    """At most w columns; a cut string ends with `ell` (a wide character that does not fit leaves a space)."""
    if w <= 0:
        return ""
    if dw(s) <= w:
        return s
    room = w - dw(ell)
    out, n = [], 0
    for ch in s:
        k = cw(ch)
        if n + k > room:
            break
        out.append(ch)
        n += k
    return "".join(out) + ell + " " * max(0, room - n)


def cut_left(s: str, w: int, ell: str = "…") -> str:
    """At most w columns, keeping the end (paths)."""
    if dw(s) <= w:
        return s
    out, n = [], 0
    for ch in reversed(s):
        k = cw(ch)
        if n + k > w - dw(ell):
            break
        out.append(ch)
        n += k
    return ell + "".join(reversed(out))


def pad(s: str, w: int, ell: str = "…") -> str:
    s = cut(s, w, ell)
    return s + " " * (w - dw(s))


def rpad(s: str, w: int, ell: str = "…") -> str:
    s = cut(s, w, ell)
    return " " * (w - dw(s)) + s


# ── numbers ──────────────────────────────────────────────────────────────────────────────────────────

def num(n) -> str:
    return f"{int(n):,}"


def knum(n) -> str:
    """1,234 / 12k / 1.2M."""
    n = int(n)
    if abs(n) < 10_000:
        return f"{n:,}"
    if abs(n) < 1_000_000:
        return f"{n / 1000:.0f}k"
    return f"{n / 1e6:.1f}M" if abs(n) < 100e6 else f"{n / 1e6:.0f}M"


def size(n) -> str:
    n = float(n or 0)
    for unit in ("B", "kB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" or n >= 100 else f"{n:.1f} {unit}"
        n /= 1000
    return ""


def dur(s: float | None) -> str:
    """45s, 12:34, 3:12:05, 2d 03h; '-' when unknown."""
    if s is None or s != s or s == float("inf"):
        return "-"
    s = int(max(0, s))
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}:{s % 60:02d}"
    if s < 86400:
        return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"
    if s < 100 * 86400:
        return f"{s // 86400}d {s % 86400 // 3600:02d}h"
    return f"{s // 86400}d"


def age(s: float | None) -> str:
    if s is None:
        return "-"
    return f"{s:.1f}s" if s < 10 else dur(s)


def clock(t: float, now: float) -> str:
    """Wall-clock time; with the weekday when not today, with the date when a week or more away."""
    lt, ln = time.localtime(t), time.localtime(now)
    if lt[:3] == ln[:3]:
        return time.strftime("%H:%M", lt)
    if abs(t - now) < 6 * 86400:
        return time.strftime("%a %H:%M", lt)
    return time.strftime("%m-%d %H:%M", lt)


def per_s(r: float) -> str:
    if r <= 0:
        return "0/s"
    return f"{r:.0f}/s" if r >= 100 else f"{r:.1f}/s" if r >= 10 else f"{r:.2f}/s"


def pct_of(xs: list[float], p: float) -> float:
    """Percentile of a sorted list."""
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else 0.0


# ── glyphs, colours, lines ───────────────────────────────────────────────────────────────────────────

GLYPHS = {
    "unicode": dict(tl="┌", tr="┐", bl="└", br="┘", h="─", v="│", lj="├", rj="┤", tj="┬", bj="┴", x="┼",
                    full="█", parts=" ▏▎▍▌▋▊▉", empty="░", levels=" ▁▂▃▄▅▆▇█", sel="▶", dot="·", ell="…",
                    on="■", off="□", up="↑", down="↓", fail="x"),
    "basic": dict(tl="┌", tr="┐", bl="└", br="┘", h="─", v="│", lj="├", rj="┤", tj="┬", bj="┴", x="┼",
                  full="█", parts=" ▌", empty="░", levels=" ░▒▓█", sel=">", dot="·", ell="…",
                  on="■", off="·", up="Up", down="Dn", fail="x"),
    "ascii": dict(tl="+", tr="+", bl="+", br="+", h="-", v="|", lj="+", rj="+", tj="+", bj="+", x="+",
                  full="#", parts=" ", empty=".", levels=" .:-=+*#%@", sel=">", dot=".", ell="~",
                  on="#", off=".", up="Up", down="Dn", fail="x"),
}

# role -> SGR. Badges (state words on a coloured background) are named in capitals.
ROLES = {
    "": "", "b": "1", "dim": "90", "border": "36", "title": "1;36", "ok": "32", "okb": "1;32", "warn": "33",
    "warnb": "1;33", "bad": "31", "badb": "1;31", "acc": "36", "accb": "1;36", "key": "1;36", "sel": "7",
    "bar": "36", "bar_done": "32", "bar_bad": "33", "empty": "90", "trend": "36", "toast": "30;47",
    "RUNNING": "30;42", "PAUSED": "30;43", "COOLDOWN": "30;43", "STOPPING": "97;41", "STOPPED": "97;41",
    "FINISHED": "30;46", "DONE": "30;46", "PREPARING": "30;46", "FAILED": "97;41", "QUEUED": "30;47",
    "err": "31", "muted": "90", "accent": "36",
}


def pick_glyphs(name: str = "auto") -> str:
    if name in GLYPHS:
        return name
    env = os.environ
    if os.name != "nt" or env.get("WT_SESSION") or env.get("TERM_PROGRAM") or env.get("ConEmuANSI") == "ON":
        return "unicode"
    try:                                   # a classic console window
        import ctypes
        k32 = ctypes.windll.kernel32
        if k32.GetConsoleOutputCP() in (932, 936, 949, 950) or k32.GetACP() in (932, 936, 949, 950):
            return "ascii"
    except Exception:  # noqa: BLE001
        pass
    return "basic"


class Theme:
    def __init__(self, glyphs: str = "unicode", color: bool = True):
        self.g = GLYPHS[glyphs]
        self.color = color

    def paint(self, text: str, role: str = "") -> str:
        sgr = ROLES.get(role, role) if self.color else ""
        return f"\x1b[{sgr}m{text}\x1b[0m" if sgr and text else text


class Line:
    """Coloured segments (text, role); render() fits them to a width. Optional right-aligned segments, shown
    when they fit."""

    __slots__ = ("segs", "right")

    def __init__(self, *segs, right=()):
        self.segs: list[tuple[str, str]] = []
        self.right: list[tuple[str, str]] = []
        for s in segs:
            self.add(*s) if isinstance(s, tuple) else self.add(s)
        for s in right:
            self.right.append(s if isinstance(s, tuple) else (s, ""))

    def add(self, text, role: str = "") -> "Line":
        if text != "":
            self.segs.append((clean(text), role))
        return self

    def extend(self, segs) -> "Line":
        for s in segs:
            self.add(*s)
        return self

    def plain(self) -> str:
        return "".join(t for t, _ in self.segs)

    def width(self) -> int:
        return sum(dw(t) for t, _ in self.segs)

    def fit(self, width: int, th: Theme, segs=None) -> tuple[str, int]:
        """(painted text, columns) of at most `width` columns, unpadded."""
        out, n = [], 0
        segs = self.segs if segs is None else segs
        over = sum(dw(t) for t, _ in segs) > width
        for text, role in segs:
            room = width - n
            if room <= 0:
                break
            t = cut(text, room, th.g["ell"]) if over and dw(text) > room else text
            n += dw(t)
            out.append(th.paint(t, role))
        return "".join(out), n

    def render(self, width: int, th: Theme) -> str:
        rw = sum(dw(t) for t, _ in self.right)
        if self.right and self.width() + rw + 1 <= width:
            left, n = self.fit(width - rw, th)
            right, m = self.fit(rw, th, self.right)
            return left + " " * (width - n - m) + right
        s, n = self.fit(width, th)
        return s + " " * (width - n)


def bar(frac: float, width: int, th: Theme, role: str = "bar") -> list[tuple[str, str]]:
    """A progress bar of `width` columns: full cells, one partial cell, empty cells (a different glyph, so the
    bar reads without colour)."""
    g = th.g
    if width <= 0:
        return []
    frac = min(1.0, max(0.0, frac))
    cells = frac * width
    full = int(cells)
    parts = g["parts"]
    k = int((cells - full) * len(parts))
    part = parts[k].strip() if full < width and k > 0 else ""
    rest = width - full - (1 if part else 0)
    return [(g["full"] * full + part, role), (g["empty"] * rest, "empty")]


def sparkline(cells: list[tuple[int, int]], th: Theme) -> list[tuple[str, str]]:
    """(good, bad) per cell, scaled to the largest good value. A cell with bad events and nothing good shows the
    failure mark, an empty cell a dot."""
    g, out = th.g, []
    top = max([c[0] for c in cells] + [1])
    levels = g["levels"]
    for good, bad in cells:
        if good:
            ch = levels[max(1, min(len(levels) - 1, round(good / top * (len(levels) - 1))))]
            out.append((ch, "warn" if bad else "trend"))
        else:
            out.append((g["fail"] if bad else g["dot"], "bad" if bad else "dim"))
    merged: list[tuple[str, str]] = []
    for t, r in out:
        if merged and merged[-1][1] == r:
            merged[-1] = (merged[-1][0] + t, r)
        else:
            merged.append((t, r))
    return merged


# ── tables ───────────────────────────────────────────────────────────────────────────────────────────

class Col:
    """A table column. prio 0 never drops; higher numbers drop first. flex=(min, max) columns share the width
    that is left. A column keyed "bar" draws a bar from the row's `_frac` and `_barrole`."""

    def __init__(self, key: str, head: str, align: str = "r", prio: int = 0, flex: tuple | None = None):
        self.key, self.head, self.align, self.prio, self.flex = key, head, align, prio, flex
        self.w = 0


def cell_text(v) -> str:
    if isinstance(v, tuple):
        return v[0]
    if isinstance(v, list):
        return "".join(t for t, _ in v)
    return str(v)


def layout_cols(cols: list[Col], rows: list[dict], width: int) -> list[Col]:
    def natural(c: Col) -> int:
        return max([dw(c.head)] + [dw(clean(cell_text(r.get(c.key, "")))) for r in rows])

    for c in cols:
        c.w = c.flex[0] if c.flex else natural(c)
    keep = list(cols)

    def need() -> int:
        return sum(c.w for c in keep) + len(keep) - 1

    while need() > width and len(keep) > 1:
        worst = max(keep, key=lambda c: (c.prio, keep.index(c)))
        if worst.prio == 0:
            break
        keep.remove(worst)
    spare = width - need()
    for c in keep:
        if c.flex and spare > 0:
            want = c.flex[1] if c.key == "bar" else min(c.flex[1], natural(c))
            add = min(spare, max(0, want - c.w))
            c.w += add
            spare -= add
    for c in keep:                      # still too wide: shrink the flexible columns
        if c.flex and spare < 0:
            take = min(-spare, c.w - 3)
            c.w -= take
            spare += take
    return keep


def table_line(cols: list[Col], row: dict, th: Theme, role: str = "") -> Line:
    ln = Line()
    for i, c in enumerate(cols):
        if i:
            ln.add(" ")
        if c.key == "bar":
            ln.extend(bar(row.get("_frac", 0.0), c.w, th, row.get("_barrole", "bar")))
            continue
        v = row.get(c.key, "")
        text, r = v if isinstance(v, tuple) else (str(v), role)
        text = clean(text)
        ln.add(pad(text, c.w, th.g["ell"]) if c.align == "l" else rpad(text, c.w, th.g["ell"]), r or role)
    return ln


def head_line(cols: list[Col], th: Theme) -> Line:
    ln = Line()
    for i, c in enumerate(cols):
        ln.add((" " if i else "") + (pad(c.head, c.w) if c.align == "l" else rpad(c.head, c.w)), "dim")
    return ln


def window(sel: int, top: int, n: int, total: int) -> tuple[int, int]:
    """(selection, first row) of a scrolled list of `total` rows showing `n`, keeping the selection visible."""
    sel = max(0, min(sel, total - 1)) if total else 0
    top = min(top, sel)
    if sel >= top + n:
        top = sel - n + 1
    return sel, max(0, min(top, max(0, total - n)))


# ── layout ───────────────────────────────────────────────────────────────────────────────────────────

def allocate(choice: dict, ladder: list[tuple], cost, limit: int) -> dict:
    """Rows per section. `choice` maps section -> rows (-1 absent, 0 folded into a one-line summary, n rows);
    `ladder` lists upgrades (section, rows[, at least]) by priority: each is taken if cost(choice) stays within
    `limit`, with fewer rows (down to `at least`) when the full number does not fit."""
    c = dict(choice)
    for item in ladder:
        k, v = item[0], item[1]
        lo = min(v, item[2]) if len(item) > 2 else v
        for val in range(v, lo - 1, -1):
            if val <= c[k]:
                break
            if cost({**c, k: val}) <= limit:
                c[k] = val
                break
    return c


class Section:
    def __init__(self, title: Line | None, lines: list[Line], rtitle: Line | None = None):
        self.title, self.lines, self.rtitle = title, lines, rtitle


class Frame:
    """A box of W columns: a titled top border, sections under titled rules (one, or two side by side), a bottom
    border, and lines outside the box (a key line)."""

    def __init__(self, W: int, th: Theme):
        self.W, self.th, self.g = W, th, th.g
        self.IW = W - 4
        self.out: list[str] = []
        self.joins: list[int] = []          # columns where the section above was split

    def __len__(self) -> int:
        return len(self.out)

    def _b(self, t: str) -> str:
        return self.th.paint(t, "border")

    def _rule(self, left: str, right: str, labels: list[tuple], joins: list[tuple[int, str]]) -> str:
        W, g = self.W, self.g
        chars = [g["h"]] * W
        chars[0], chars[-1] = left, right
        for pos, ch in joins:
            if 0 < pos < W - 1:
                chars[pos] = ch
        pieces, i = [], 0
        for start, title, rtitle, end in labels:          # each label sits between columns start and end
            if title is None and rtitle is None:
                continue
            pieces.append(self._b("".join(chars[i:start + 2])) + " ")
            avail = end - start - 5                        # "─ " title " " ... at least one "─"
            t, tw = title.fit(max(0, avail), self.th) if title is not None else ("", 0)
            rt, rw = "", 0
            if rtitle is not None and avail - tw - 3 >= min(10, rtitle.width()):
                rt, rw = rtitle.fit(avail - tw - 3, self.th)
            pieces.append(t + " ")
            a = start + 4 + tw
            b = end - (rw + 2 if rw else 0)
            pieces.append(self._b("".join(chars[a:b])))
            if rw:
                pieces.append(" " + rt + " ")
            i = end
        pieces.append(self._b("".join(chars[i:])))
        return "".join(pieces)

    def top(self, title: Line | None, rtitle: Line | None = None) -> None:
        self.out.append(self._rule(self.g["tl"], self.g["tr"], [(0, title, rtitle, self.W - 1)], []))

    def line(self, ln: Line | None = None) -> None:
        v = self._b(self.g["v"])
        self.out.append(v + " " + (ln or Line()).render(self.IW, self.th) + " " + v)

    def rule(self, title: Line | None, rtitle: Line | None = None, split: int | None = None,
             title2: Line | None = None, rtitle2: Line | None = None) -> None:
        g = self.g
        joins = [(p, g["bj"]) for p in self.joins]
        if split is not None:
            joins = [(p, g["x"] if p == split else ch) for p, ch in joins]
            if split not in self.joins:
                joins.append((split, g["tj"]))
            labels = [(0, title, rtitle, split), (split, title2, rtitle2, self.W - 1)]
        else:
            labels = [(0, title, rtitle, self.W - 1)]
        self.joins = [split] if split is not None else []
        self.out.append(self._rule(g["lj"], g["rj"], labels, joins))

    def section(self, sec: Section) -> None:
        self.rule(sec.title, sec.rtitle)
        for ln in sec.lines:
            self.line(ln)

    def split_widths(self, share: float) -> tuple[int, int]:
        wa = int((self.IW - 3) * share)
        return wa, self.IW - 3 - wa

    def pair(self, a: Section, b: Section, share: float = 0.5) -> None:
        """Two sections side by side; the left one gets `share` of the inner width (see split_widths)."""
        wa, wb = self.split_widths(share)
        self.rule(a.title, a.rtitle, 3 + wa, b.title, b.rtitle)
        v = self._b(self.g["v"])
        for i in range(max(len(a.lines), len(b.lines))):
            la = a.lines[i] if i < len(a.lines) else Line()
            lb = b.lines[i] if i < len(b.lines) else Line()
            self.out.append(v + " " + la.render(wa, self.th) + " " + v + " " + lb.render(wb, self.th) + " " + v)

    def fill(self, rows: int) -> None:
        """Empty box lines until the frame holds `rows` lines."""
        while len(self.out) < rows:
            self.line()

    def bottom(self, title: Line | None = None) -> None:
        joins = [(p, self.g["bj"]) for p in self.joins]
        self.joins = []
        self.out.append(self._rule(self.g["bl"], self.g["br"], [(0, title, None, self.W - 1)], joins))

    def raw(self, ln: Line) -> None:
        self.out.append(ln.render(self.W, self.th))


def keys_line(keys: list[tuple[str, str]], th: Theme, width: int, toast: str = "",
              keep: tuple[str, ...] = ("?", "q")) -> Line:
    """`key label` pairs that fit, after a toast; keys in `keep` stay longest."""
    ln = Line()
    if toast:
        ln.add(f" {toast} ", "toast").add(" ")
    parts = list(keys)
    while parts and ln.width() + sum(dw(k) + dw(lb) + 3 for k, lb in parts) > width:
        drop = next((p for p in reversed(parts) if p[0] not in keep), None)
        if drop is None:
            break
        parts.remove(drop)
    for k, label in parts:
        ln.add(" " + k, "key").add(" " + label + " ", "dim")
    return ln


def help_section(entries: list[tuple[str, str]], n: int, keyw: int = 30) -> Section:
    """(key or heading, text) lines; a heading has an empty text."""
    lines = [Line((k, "title")) if not v else Line((pad(k, keyw), "key"), (v, "")) for k, v in entries]
    if len(lines) > n:
        lines = lines[:max(0, n - 1)] + [Line((f"… {len(lines) - n + 1} more lines: make the window taller", "dim"))]
    return Section(Line(("help", "title")), lines, Line(("? or Esc closes", "dim")))


# ── terminal ─────────────────────────────────────────────────────────────────────────────────────────

def use_tui(plain: bool = False, stream=None) -> bool:
    """A dashboard only on a real terminal, not with --plain, LAWLEAN_TUI=0 or TERM=dumb."""
    stream = stream or sys.__stdout__
    return (not plain and stream is not None and hasattr(stream, "isatty") and stream.isatty()
            and os.environ.get("LAWLEAN_TUI", "1") != "0" and os.environ.get("TERM") != "dumb")


KEYS_WIN = {"H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT", "I": "PGUP", "Q": "PGDN", "G": "HOME", "O": "END"}
KEYS_VT = {"\x1b[A": "UP", "\x1b[B": "DOWN", "\x1b[D": "LEFT", "\x1b[C": "RIGHT", "\x1b[5~": "PGUP",
           "\x1b[6~": "PGDN", "\x1b[H": "HOME", "\x1b[F": "END", "\x1b[1~": "HOME", "\x1b[4~": "END"}


def decode_vt(data: str) -> list[str]:
    out, i = [], 0
    while i < len(data):
        for seq, name in KEYS_VT.items():
            if data.startswith(seq, i):
                out.append(name)
                i += len(seq)
                break
        else:
            out.append(data[i])
            i += 1
    return out


class Console:
    """Alternate screen, hidden cursor, no line wrap, escape sequences on in the Windows console, keys without
    Enter. draw() writes only the lines that changed, in one write inside a synchronized update: no flicker in
    Windows Terminal or the classic console; a size change clears once."""

    def __init__(self, out=None):
        self.out = out or sys.__stdout__
        self._mode = None
        self._posix = None
        self.prev: list[str] | None = None
        self.shape: tuple = ()

    def enter(self) -> None:
        if os.name == "nt":
            try:
                import ctypes
                k32 = ctypes.windll.kernel32
                try:
                    err = self.out.fileno() == 2
                except (OSError, ValueError, AttributeError):
                    err = False
                h = k32.GetStdHandle(-12 if err else -11)
                mode = ctypes.c_uint32()
                if k32.GetConsoleMode(h, ctypes.byref(mode)):
                    self._mode = (h, mode.value)
                    k32.SetConsoleMode(h, mode.value | 0x0001 | 0x0004)    # processed output, VT sequences
            except Exception:  # noqa: BLE001
                pass
        elif sys.stdin.isatty():
            try:
                import termios
                import tty
                fd = sys.stdin.fileno()
                self._posix = (fd, termios.tcgetattr(fd))
                tty.setcbreak(fd)
            except Exception:  # noqa: BLE001
                self._posix = None
        self.out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J\x1b[H")
        self.out.flush()

    def leave(self) -> None:
        try:
            self.out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
            self.out.flush()
        except Exception:  # noqa: BLE001
            pass
        if self._mode:
            try:
                import ctypes
                ctypes.windll.kernel32.SetConsoleMode(*self._mode)
            except Exception:  # noqa: BLE001
                pass
            self._mode = None
        if self._posix:
            try:
                import termios
                termios.tcsetattr(self._posix[0], termios.TCSADRAIN, self._posix[1])
            except Exception:  # noqa: BLE001
                pass
            self._posix = None

    def size(self) -> tuple[int, int]:
        try:
            s = os.get_terminal_size(self.out.fileno())
            return s.columns, s.lines
        except (OSError, ValueError, AttributeError):
            s = shutil.get_terminal_size((120, 40))
            return s.columns, s.lines

    def draw(self, lines: list[str], shape: tuple = ()) -> None:
        buf = ["\x1b[?2026h"]
        if self.prev is None or shape != self.shape or len(lines) != len(self.prev):
            buf.append("\x1b[0m\x1b[2J")
            self.prev = None
            self.shape = shape
        for i, ln in enumerate(lines):
            if self.prev is None or self.prev[i] != ln:
                buf.append(f"\x1b[{i + 1};1H{ln}\x1b[0m\x1b[K")
        buf.append("\x1b[?2026l")
        self.prev = list(lines)
        if len(buf) > 2:
            self.out.write("".join(buf))
            self.out.flush()

    def keys(self) -> list[str]:
        """Pressed keys: characters, or UP DOWN LEFT RIGHT PGUP PGDN HOME END."""
        out: list[str] = []
        if os.name == "nt":
            try:
                import msvcrt
            except ImportError:
                return out
            while msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in ("\x00", "\xe0"):
                    out.append(KEYS_WIN.get(msvcrt.getwch(), ""))
                else:
                    out.append(ch)
        elif self._posix:
            import select
            data = ""
            while select.select([sys.stdin], [], [], 0)[0]:
                chunk = os.read(self._posix[0], 64).decode("utf-8", "replace")
                if not chunk:
                    break
                data += chunk
            out = decode_vt(data)
        return out


class Dashboard:
    """A Console plus the viewer's choices: selected row and scroll (`sel`, `top`), help on or off, a toast
    message and a two-press confirmation. Scripts subclass it and handle their own keys after
    handle_key() returns False."""

    def __init__(self, glyphs: str = "auto", color: bool | None = None, console: Console | None = None):
        self.console = console or Console()
        self.ui = {"sel": 0, "top": 0, "help": False, "confirm": "", "toast": "", "toast_at": 0.0,
                   "glyphs": pick_glyphs(glyphs),
                   "color": (not os.environ.get("NO_COLOR")) if color is None else color}

    def enter(self) -> None:
        self.console.enter()

    def leave(self) -> None:
        self.console.leave()

    def size(self) -> tuple[int, int]:
        return self.console.size()

    def keys(self) -> list[str]:
        return self.console.keys()

    def draw(self, lines: list[str]) -> None:
        self.console.draw(lines, self.size())

    def theme(self) -> Theme:
        return Theme(self.ui["glyphs"], self.ui["color"])

    def say(self, text: str) -> None:
        self.ui["toast"], self.ui["toast_at"] = text, time.monotonic()

    def toast(self, now: float | None = None, keep: float = 6.0) -> str:
        now = time.monotonic() if now is None else now
        return self.ui["toast"] if now - self.ui["toast_at"] < keep else ""

    def armed(self, token: str) -> bool:
        """True on the second press for the same token; the first press arms it (any other key disarms)."""
        if self.ui.get("_was") == token:
            return True
        self.ui["confirm"] = token
        return False

    def handle_key(self, k: str) -> bool:
        ui = self.ui
        ui["_was"], ui["confirm"] = ui.get("confirm", ""), ""
        moves = {"UP": -1, "DOWN": 1, "PGUP": -10, "PGDN": 10, "HOME": -10 ** 9, "END": 10 ** 9}
        if k in moves:
            ui["sel"] = max(0, ui["sel"] + moves[k])
        elif k in ("?", "h", "H"):
            ui["help"] = not ui["help"]
        elif k == "\x1b":
            ui["help"] = False
        else:
            return False
        return True


class Ticker:
    """Plain mode: True from due() at most every `every` seconds (status lines in a log instead of a screen)."""

    def __init__(self, every: float = 15.0):
        self.every, self.last = every, 0.0

    def due(self) -> bool:
        now = time.monotonic()
        if now - self.last >= self.every:
            self.last = now
            return True
        return False


# ── batch view ───────────────────────────────────────────────────────────────────────────────────────

def progress_line(done: int, total: int, width: int, th: Theme, text: str = "", barw: int = 0) -> Line:
    """A progress bar followed by `text` (counts, rate, ETA); the bar gets what the text leaves, 10 to 50."""
    barw = barw or max(10, min(50, width - dw(text) - 1))
    frac = done / total if total else 0.0
    ln = Line().extend(bar(frac, barw, th))
    if text:
        ln.add(" " + text)
    return ln


def table_section(title: str, cols: list[Col], rows: list[dict], th: Theme, width: int,
                  roles: list[str] | None = None) -> Section:
    """A headed table as a section; `roles` colours whole rows."""
    keep = layout_cols(cols, rows, width)
    roles = roles or [""] * len(rows)
    lines = [head_line(keep, th)] + [table_line(keep, r, th, role) for r, role in zip(rows, roles)]
    return Section(Line((title, "title")), lines)


def batch_screen(size: tuple[int, int], th: Theme, title: Line, head: list[Line], tables: list[Section] = (),
                 log: list[str] = (), rtitle: Line | None = None, keys: list[tuple[str, str]] = ()) -> list[str]:
    """The view of a batch run for a terminal of (columns, rows): status lines, tables (cut to "n more" when
    the window is short), the newest log lines in the rest, and a key line."""
    cols, rows = size
    W, H = max(20, cols - 1), max(6, rows - (1 if keys else 0))
    f = Frame(W, th)
    f.top(title, rtitle)
    for ln in head:
        f.line(ln)
    log_min = (4 if H >= 14 else 2) if log else 0      # a short window keeps room for the tables
    for sec in tables:
        room = H - len(f) - 2 - log_min          # the section's rule and the bottom border
        if room < 1:
            break
        lines = sec.lines
        if len(lines) > room:
            lines = lines[:room - 1] + [Line((f"{len(lines) - room + 1} more", "dim"))]
        f.section(Section(sec.title, lines, sec.rtitle))
    room = H - len(f) - 2
    if log and room > 0:
        f.section(Section(Line(("log", "title")), [Line(x) for x in list(log)[-room:]]))
    del f.out[H - 1:]
    f.fill(H - 1)
    f.bottom()
    if keys:
        f.raw(keys_line(list(keys), th, W, keep=("q",)))
    return f.out


_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class Capture:
    """Stands in for sys.stdout or sys.stderr while a screen is up: finished lines go to `sink` instead of the
    screen and, when the stream under it keeps a log file (log.tee_to), into that file."""

    def __init__(self, under, sink) -> None:
        self._u, self._sink, self._line = under, sink, ""

    def write(self, text: str) -> int:
        for ch in _ANSI.sub("", text):
            if ch == "\r":
                self._line = ""
            elif ch == "\n":
                self._emit()
            else:
                self._line += ch
        return len(text)

    def _emit(self) -> None:
        line, self._line = self._line.rstrip(), ""
        if not line:
            return
        self._sink(line)
        fh = getattr(self._u, "_fh", None)
        if fh is not None and not fh.closed:
            fh.write(line + "\n")
            fh.flush()

    def flush(self) -> None:
        pass

    def isatty(self) -> bool:
        return False            # keeps other progress bars from drawing over the screen

    def __getattr__(self, name):
        return getattr(self._u, name)


# ── disk ─────────────────────────────────────────────────────────────────────────────────────────────

class DiskScan:
    """Bytes and files under a directory, counted in a background thread (a walk over a million files takes
    minutes) and again every `every` seconds. `folders` holds the counts per top-level folder; `partial` the
    running count. Bytes written after a count started are the caller's to add (see `started`)."""

    def __init__(self, root: Path, every: float = 1800.0):
        self.root, self.every = Path(root), every
        self.result: tuple | None = None        # bytes, files, monotonic start of that count, the caller's mark
        self.folders: dict[str, list[int]] = {}
        self.partial = [0, 0]
        self.thread: threading.Thread | None = None
        self.started = 0.0
        self.mark = None                        # what the caller passed to poke() when the count started

    def poke(self, mark=None) -> None:
        if self.scanning:
            return
        if self.result is None or time.monotonic() - self.result[2] > self.every:
            self.started, self.mark = time.monotonic(), mark
            self.thread = threading.Thread(target=self._walk, daemon=True, name="disk-scan")
            self.thread.start()

    @property
    def scanning(self) -> bool:
        return bool(self.thread and self.thread.is_alive())

    def _walk(self) -> None:
        total, files, folders = 0, 0, {}
        self.partial = [0, 0]
        try:
            top = sorted(e.name for e in os.scandir(self.root) if e.is_dir()) if self.root.is_dir() else []
        except OSError:
            top = []
        for name in top:
            fb = [0, 0]
            stack = [self.root / name]
            while stack:
                d = stack.pop()
                try:
                    with os.scandir(d) as it:
                        for e in it:
                            try:
                                if e.is_dir(follow_symlinks=False):
                                    stack.append(Path(e.path))
                                elif not e.name.endswith(".part"):
                                    fb[0] += e.stat(follow_symlinks=False).st_size
                                    fb[1] += 1
                            except OSError:
                                continue
                except OSError:
                    continue
                self.partial = [total + fb[0], files + fb[1]]
            folders[name] = fb
            total += fb[0]
            files += fb[1]
        self.folders = folders
        self.result = (total, files, self.started, self.mark)


def disk_free(path: Path) -> tuple[int, int] | None:
    """(free, total) bytes of the disk holding `path` (or its nearest existing parent)."""
    p = Path(path)
    while not p.exists() and p.parent != p:
        p = p.parent
    try:
        u = shutil.disk_usage(p)
        return u.free, u.total
    except OSError:
        return None
