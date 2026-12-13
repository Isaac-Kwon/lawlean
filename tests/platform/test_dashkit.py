# SPDX-License-Identifier: Apache-2.0
"""lawlean/platform/dashkit.py: widths (Korean counts two), bars, tables, layout, drawing, keys."""
import io
import re

import pytest

from lawlean.platform import dashkit as dk

SGR = re.compile(r"\x1b\[[0-9;?]*m")


def width(s: str) -> int:
    return dk.dw(SGR.sub("", s))


def test_wide_characters():
    assert dk.dw("가나a") == 5 and dk.dw("abc") == 3 and dk.dw("e\u0301") == 1
    assert dk.dw(dk.pad("가나다라", 5)) == 5 and dk.pad("가나다라", 5).rstrip().endswith("…")
    assert dk.dw(dk.rpad("가", 4)) == 4 and dk.rpad("가", 4) == "  가"
    assert dk.dw(dk.cut("가나다", 4)) == 4                  # a wide character that does not fit leaves a space
    assert dk.cut_left("C:/a/b/가나다", 7) == "…가나다" and dk.dw(dk.cut_left("C:/a/b/가나다", 6)) <= 6
    assert dk.clean("a\nb\x1b[31mc\t") == "a b [31mc "


@pytest.mark.parametrize("glyphs", list(dk.GLYPHS))
@pytest.mark.parametrize("frac", [0, 0.01, 0.37, 0.999, 1])
def test_bar_and_sparkline_widths(glyphs, frac):
    th = dk.Theme(glyphs, color=False)
    for w in (1, 6, 23):
        assert sum(dk.dw(t) for t, _ in dk.bar(frac, w, th)) == w
    cells = [(0, 0), (3, 0), (10, 1), (0, 2)]
    text = "".join(t for t, _ in dk.sparkline(cells, th))
    assert len(text) == 4 and text[-1] == th.g["fail"] and text[0] == th.g["dot"]


def test_numbers():
    assert dk.knum(1234) == "1,234" and dk.knum(123456) == "123k" and dk.knum(1_234_567) == "1.2M"
    assert dk.size(1500) == "1.5 kB" and dk.size(0) == "0 B"
    assert dk.dur(45) == "45s" and dk.dur(754) == "12:34" and dk.dur(3 * 86400 + 7200) == "3d 02h"
    assert dk.dur(None) == "-" and dk.pct_of([1, 2, 3, 4], 0.5) == 3


def test_columns_drop_by_priority_and_flex():
    cols = [dk.Col("a", "a", "l"), dk.Col("name", "name", "l", 0, (4, 20)), dk.Col("x", "xxxxxx", "r", 5),
            dk.Col("y", "y", "r", 1)]
    rows = [{"a": "1", "name": "가나다라마바", "x": "123456", "y": "9"}]
    keep = dk.layout_cols(cols, rows, 12)
    assert [c.key for c in keep] == ["a", "name", "y"]
    line = dk.table_line(keep, rows[0], dk.Theme("ascii", False))
    assert dk.dw(line.plain()) == sum(c.w for c in keep) + len(keep) - 1 <= 12


def test_allocate_takes_upgrades_that_fit():
    def cost(c):
        return c["a"] + max(0, c["b"]) + max(0, c["c"])
    got = dk.allocate({"a": 2, "b": -1, "c": -1}, [("b", 0), ("c", 5, 2), ("b", 10, 3)], cost, 8)
    assert got == {"a": 2, "b": 1, "c": 5} or got == {"a": 2, "b": 0, "c": 5}
    assert cost(got) <= 8


@pytest.mark.parametrize("glyphs", list(dk.GLYPHS))
def test_frame_lines_have_the_full_width(glyphs):
    th = dk.Theme(glyphs, color=True)
    for W in (40, 79, 150):
        f = dk.Frame(W, th)
        f.top(dk.Line(("제목 title", "title")), dk.Line(("right", "dim")))
        f.line(dk.Line(("가" * 100, "b")))
        f.section(dk.Section(dk.Line(("one",)), [dk.Line("x")], dk.Line(("세부", "dim"))))
        f.pair(dk.Section(dk.Line(("left",)), [dk.Line("l1"), dk.Line("l2")]),
               dk.Section(dk.Line(("오른쪽",)), [dk.Line("r1")]), 0.4)
        f.section(dk.Section(dk.Line(("after the pair",)), []))
        f.fill(9)
        f.bottom(dk.Line(("bye", "badb")))
        f.raw(dk.keys_line([("p", "pause"), ("q", "quit")], th, W, toast="hi"))
        assert all(width(x) == W for x in f.out), [width(x) for x in f.out]
        joins = [i for i, ch in enumerate(SGR.sub("", f.out[4])) if ch == th.g["tj"]]
        assert glyphs == "ascii" or joins                    # the pair's split is marked in its rule


def test_console_draws_only_changes():
    out = io.StringIO()
    con = dk.Console(out)
    con.draw(["aaa", "bbb"], (10, 2))
    first = out.getvalue()
    assert "\x1b[2J" in first and "aaa" in first
    out.truncate(0), out.seek(0)
    con.draw(["aaa", "bbb"], (10, 2))
    assert out.getvalue() == ""
    con.draw(["aaa", "ccc"], (10, 2))
    assert "ccc" in out.getvalue() and "aaa" not in out.getvalue() and "\x1b[2J" not in out.getvalue()
    out.truncate(0), out.seek(0)
    con.draw(["aaa", "ccc"], (12, 2))                         # resized: everything again
    assert "\x1b[2J" in out.getvalue() and "aaa" in out.getvalue()


def test_keys_selection_and_confirm():
    assert dk.decode_vt("a\x1b[A\x1b[6~q") == ["a", "UP", "PGDN", "q"]
    d = dk.Dashboard("ascii", False, console=dk.Console(io.StringIO()))
    assert d.handle_key("DOWN") and d.ui["sel"] == 1
    assert d.handle_key("UP") and d.handle_key("UP") and d.ui["sel"] == 0
    assert d.handle_key("?") and d.ui["help"] and d.handle_key("\x1b") and not d.ui["help"]
    assert not d.handle_key("x")
    assert dk.window(15, 0, 5, 20) == (15, 11) and dk.window(2, 11, 5, 20) == (2, 2)
    d.handle_key("s")
    assert not d.armed("t1")
    d.handle_key("s")
    assert d.armed("t1")
    d.handle_key("s")
    d.armed("t1")
    d.handle_key("x")                                          # another key disarms
    d.handle_key("s")
    assert not d.armed("t1")


def test_disk_scan_and_free(tmp_path):
    (tmp_path / "a" / "01").mkdir(parents=True)
    (tmp_path / "a" / "01" / "x.json").write_bytes(b"12345")
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "y.json").write_bytes(b"123")
    (tmp_path / "b" / "y.json.1-2.part").write_bytes(b"123456789")
    scan = dk.DiskScan(tmp_path)
    scan.poke(("mark",))
    scan.thread.join(10)
    assert scan.result[:2] == (8, 2) and scan.result[3] == ("mark",) and scan.folders == {"a": [5, 1], "b": [3, 1]}
    free = dk.disk_free(tmp_path / "not" / "yet")
    assert free and free[0] <= free[1]


def test_use_tui(monkeypatch):
    assert not dk.use_tui(stream=io.StringIO())
    monkeypatch.setenv("LAWLEAN_TUI", "0")
    assert not dk.use_tui()
    t = dk.Ticker(100)
    assert t.due() and not t.due()
