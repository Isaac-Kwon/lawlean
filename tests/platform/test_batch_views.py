# SPDX-License-Identifier: Apache-2.0
"""The batch dashboards on dashkit (LLM runs, verify runs) and the collect-all stage."""
import re

import pytest

from lawlean.platform import dashkit as dk
from lawlean.platform import progress, stages, tui
from lawlean.verify import dash

SGR = re.compile(r"\x1b\[[0-9;?]*m")


def plain(lines):
    return [SGR.sub("", x) for x in lines]


@pytest.mark.parametrize("size", [(60, 12), (120, 40), (200, 9)])
def test_batch_screen_fits_the_window(size):
    th = dk.Theme("unicode", color=True)
    table = dk.table_section("t", [dk.Col("a", "이름", "l")], [{"a": "가" * 90}] * 30, th, size[0] - 5)
    out = dk.batch_screen(size, th, dk.Line(("제목", "title")), [dk.progress_line(3, 10, size[0] - 5, th, "3/10")],
                          [table], ["log line"] * 50, keys=[("q", "stop")])
    assert len(out) == size[1]
    assert all(dk.dw(x) == size[0] - 1 for x in plain(out)[:-1])
    assert any(re.search(r"\d+ more", x) for x in plain(out)) == (size[1] < 40)


def test_llm_dashboard_rows_and_log():
    class Client:
        def snapshot(self):
            return [{"name": "local", "model": "m", "state": "작동", "inflight": 2, "last_error": "boom"}]

    d = tui.Dash.__new__(tui.Dash)          # no terminal: only the drawing
    d.title, d.sub, d.intr, d.client = "13 sym_run", "out", None, Client()
    d.done = d.ok = d.fail = d.total = 0
    d.note, d.t0, d.lock, d.logs = "", 0.0, __import__("threading").RLock(), ["12:00:00 hello"]
    d.update(5, total=10, ok=4, fail=1, note="L1.A2 ok")
    d.workers = lambda: [{"name": "ThreadPoolExecutor-0_1", "phase": "req", "sec": 7, "key": "L1.A2", "attempt": 0}]
    text = "\n".join(plain(d._screen_lines((140, 30), dk.Theme("ascii", color=False))))
    for want in ("13 sym_run", "L1.A2 ok", "5/10", "local", "boom", "w0_1", "요청", "hello"):
        assert want in text, want
    assert d._head_lines(200)[2].startswith("[")


def test_verify_dashboard_and_plain_mode(capsys):
    with dash.Dash("verify_refs", tui=False, workers=2) as view:
        view.phase("samelaw", 3)
        view.rows = {0: ("L000001", 0.0, 2)}
        text = "\n".join(plain(view._screen_lines((100, 24), dk.Theme("unicode", color=False))))
    assert "L000001" in text and "samelaw" in text and "q stop" in text
    assert "samelaw (3)" in capsys.readouterr().err


def test_collect_all_stage_and_its_controls(tmp_path, monkeypatch):
    stage = stages.get("lawgo_collect_all")
    assert stage.script == "collect_lawgo_all.py" and stage.secrets == ("LAWGO_OC",)

    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
    import collect_lawgo_all as col
    from lawgo_catalog import specs

    everything = specs()
    c = col.Collector(col.Store(tmp_path / "cache", tmp_path), col.select("lsDelegated", everything),
                      {s.name: s for s in everything}, "k", lambda url: b"", workers=2, gap=1, retries=0)
    monkeypatch.setenv(progress.ENV, str(tmp_path / "progress"))
    progress.phase("collecting")
    progress.set_control(tmp_path / "progress", {"paused": True, "workers": 5, "gap": 0.5})
    c.apply_controls()
    assert c.paused and c.n_workers == 5 and c.gap == 0.5
    c.key_press("p")                        # a key by hand is not undone by the same request again
    c.apply_controls()
    assert not c.paused
    c.report()
    progress.update(force=True)
    assert progress.read(tmp_path / "progress")["controls"]["workers"] == 5
