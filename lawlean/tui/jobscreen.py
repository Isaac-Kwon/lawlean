# SPDX-License-Identifier: Apache-2.0
"""The job view of the TUI, drawn with the shared dashboard component (lawlean/platform/dashkit.py).

``job_lines`` is a pure function: a job record of the daemon plus the log tail in, the lines of the screen out
(status, progress bar, groups, workers, recent errors, log). The scripts' own dashboards draw with the same
module, so a job looks the same in the TUI as the script does when it runs alone.
"""
from __future__ import annotations

import datetime as dt
import locale
import os
import time

from lawlean.platform import dashkit, dashview

TABS = (("state", "Dashboard"), ("io", "Live I/O"), ("progress", "Progress state view"))
TAB_KO = {"Dashboard": "대시보드", "Live I/O": "실시간 입출력", "Progress state view": "진행 상태 보기"}
INTERVALS = (0.5, 1.0, 1.5, 2.0, 3.0, 5.0)      # seconds between polls of the Live I/O tab; 1.5 is the default
DEFAULT_INTERVAL = 1.5
IO_KEYS = [(", .", "refresh rate")]
KEYS_READONLY = [("esc", "back"), ("tab", "other tab"), ("1 2 3", "tabs"), ("q", "quit")]
KEYS = [("esc", "back"), ("tab", "other tab"), ("c", "cancel"), ("p", "stop"), ("r", "resume"), ("space", "hold"), ("+ -", "workers"),
        ("[ ]", "gap"), ("v", "steps"), ("q", "detach")]


def ui_lang(env: dict | None = None) -> str:
    """"ko" or "en" for the dashboard text. LAWLEAN_LANG (ko or en) wins; else the locale (LC_ALL, LC_MESSAGES, LANG, then the
    system locale) decides: a Korean one gives "ko"; anything else gives "en"."""
    env = os.environ if env is None else env
    forced = (env.get("LAWLEAN_LANG") or "").strip().lower()
    if forced[:2] in ("ko", "en"):
        return forced[:2]
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        if env.get(name):
            return "ko" if env[name].lower().startswith("ko") else "en"
    try:
        return "ko" if (locale.getlocale()[0] or "").lower().startswith(("ko", "korean")) else "en"
    except ValueError:
        return "en"


def progress_lines(job: dict) -> list[str]:
    """Phase, counts, rate and ETA of a job that reports them (progress.py)."""
    p = job.get("progress") or {}
    if "phase" not in p:
        return []
    count = f"{p['done']:,}/{p['total']:,} ({p['done'] / p['total']:.1%})" if p.get("total") else f"{p['done']:,}"
    checked = f"  accepted {p['ok']:,}  rejected {p['failed']:,}" if p.get("ok") or p.get("failed") else ""
    eta = f"  ETA {dt.timedelta(seconds=p['eta_sec'])}" if p.get("eta_sec") is not None else ""
    rate = f"  {p['rate']:,}/min{eta}" if job.get("status") == "running" else ""
    lines = [f"{p['phase']}: {count} {p.get('unit') or ''}{checked}{rate}"]
    c = p.get("controls")
    if c:
        held = "HELD (space continues)  " if c["paused"] else ""
        latency = f"  latency {p['latency']:.2f} s" if p.get("latency") else ""
        lines.append(f"{held}workers {c['workers']}  gap {c['gap']:g} s{latency}")
    if p.get("note"):
        lines.append(p["note"])
    return lines


def tab_line(tab: str, readonly: bool = False, lang: str = "en") -> dashkit.Line:
    """The tabs of the job screen, the active one marked."""
    ln = dashkit.Line()
    for i, (key, name) in enumerate(TABS, 1):
        ln.add(f" {i} {TAB_KO.get(name, name) if lang == 'ko' else name} ", "sel" if key == tab else "dim").add(" ")
    if readonly:
        ln.add(" attached, read-only (no controls)", "warn")
    return ln


def peek_section(job: dict, th: dashkit.Theme, width: int, now: float | None = None) -> dashkit.Section:
    """The live excerpt a step sent (progress.peek): recent rows, counts, and how old it is."""
    D = dashkit
    peek = (job.get("progress") or {}).get("peek")
    if not peek:
        return D.Section(D.Line(("current step", "title")), [D.Line((
            "No excerpt yet. A step that sends one does so at most every 10 s; not every step does.", "dim"))])
    age = max(0, int((now if now is not None else time.time()) - peek.get("t", 0)))
    title = D.Line((peek.get("title") or peek.get("step") or "current step", "title"))
    lines = []
    if peek.get("counts"):
        lines.append(D.Line("  ".join(f"{k} {v:,}" if isinstance(v, int) else f"{k} {v:g}" for k, v in peek["counts"].items())))
    if peek.get("note"):
        lines.append(D.Line(peek["note"]))
    cols = [str(c) for c in peek.get("columns") or []]
    rows = peek.get("rows") or []
    if rows:
        width_of = max(len(cols), max(len(r) for r in rows))
        cols = (cols + [""] * width_of)[:width_of]
        dcols = [D.Col(f"c{i}", c, "r" if all(isinstance(r[i], (int, float)) for r in rows if i < len(r)) else "l",
                       prio=i, flex=None if i == 0 else (4, 40)) for i, c in enumerate(cols)]
        dcols[0].prio = 0
        sec = D.table_section("", dcols, [{f"c{i}": ("" if c is None else c) for i, c in enumerate(r)} for r in rows], th, width)
        lines += sec.lines
    return D.Section(title, lines, D.Line((f"updated {age} s ago", "dim")))


def wrap(text: str, width: int, lines: int) -> list[str]:
    """`text` (white space made single) in at most `lines` lines of `width` columns; wide characters count two columns
    (dashkit.dw), a word is broken only when it is longer than a line, and the last line ends with an ellipsis when
    something is left."""
    words, out, cur = " ".join(text.split()).split(" "), [], ""
    width = max(4, width)
    for word in words:
        while dashkit.dw(word) > width:                          # a word longer than a line: break it by columns
            room, k = width - (dashkit.dw(cur) + (1 if cur else 0)), 0
            if room < 2:
                out.append(cur)
                cur = ""
                continue
            while k < len(word) and dashkit.dw(word[:k + 1]) <= room:
                k += 1
            cur = (cur + " " if cur else "") + word[:k]
            out.append(cur)
            cur, word = "", word[k:]
        if not word:
            continue
        if cur and dashkit.dw(cur) + 1 + dashkit.dw(word) > width:
            out.append(cur)
            cur = word
        else:
            cur = (cur + " " if cur else "") + word
    if cur or not out:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = dashkit.cut(out[-1] + " " * 2, width - 1).rstrip() + dashkit.GLYPHS["unicode"]["ell"]
    return out


def io_section(samples: dict | None, width: int, room: int, now: float | None = None, interval: float = DEFAULT_INTERVAL,
               lang: str = "en") -> list[dashkit.Section]:
    """The Live I/O tab: the newest items with their input and output excerpts, item id, worker and time."""
    D = dashkit
    now = time.time() if now is None else now
    title = D.Line((TAB_KO["Live I/O"] if lang == "ko" else "live input / output", "title"))
    right = D.Line((f"every {interval:g} s", "dim"))
    items = (samples or {}).get("items") or []
    if not items:
        say = "No samples yet. A stage that sends them does so while it works; not every stage does."
        return [D.Section(title, [D.Line((say, "dim"))], right)]
    avail = max(3, room - 1)
    shown = items[:max(1, min(5, avail // 3))]
    per = max(3, avail // len(shown))
    each = max(1, (per - 2) // 2)                                  # lines of input and of output per item
    body = max(8, width - 6)
    lines: list[D.Line] = []
    for it in shown:
        t = it.get("t") or 0
        age = max(0, int(now - t))
        head = D.Line((str(it.get("item", "")), "b"))
        if it.get("worker"):
            head.add("  " + str(it["worker"]), "acc")
        head.add("  " + time.strftime("%H:%M:%S", time.localtime(t)) + f" ({age} s ago)", "dim")
        if it.get("note"):
            head.add("  " + str(it["note"]), "dim")
        lines.append(head)
        for label, key, role in (("in ", "input", "acc"), ("out", "output", "ok")):
            text = str(it.get(key) or "")
            for k, part in enumerate(wrap(text, body, each) if text else ["-"]):
                lines.append(D.Line(("  " + (label if k == 0 else "   ") + " ", role), part))
        lines.append(D.Line())
    return [D.Section(title, lines[:max(1, avail)], right)]


def job_lines(job: dict, log: list[str], size: tuple[int, int], glyphs: str = "unicode", color: bool = True,
              tab: str = "state", now: float | None = None, keys: list | None = None, readonly: bool = False,
              samples: dict | None = None, interval: float = DEFAULT_INTERVAL, lang: str = "en") -> list[str]:
    """The job screen: the shared dashboard (lawlean/platform/dashview.py), the same drawing a script makes alone. The
    Live I/O tab shows samples of what the job reads and writes; the progress tab shows only the status and the live
    excerpt of the current step."""
    th = dashkit.Theme(glyphs, color)
    tabs = tab_line(tab, readonly, lang)
    keys = list(KEYS if keys is None else keys)
    if tab == "progress":
        return dashview.screen(job, log, size, th, now, lang, keys, tabs, extra=[peek_section(job, th, size[0] - 4, now)],
                               only=("overall",))
    if tab == "io":
        return dashview.screen(job, [], size, th, now, lang, keys + IO_KEYS, tabs, only=("overall",),
                               extra_fn=lambda room, width: io_section(samples, width, room, now, interval, lang))
    return dashview.screen(job, log, size, th, now, lang, keys, tabs)
