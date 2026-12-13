# SPDX-License-Identifier: Apache-2.0
"""The peek of the progress protocol: rate limit, caps, clearing on a new phase, and the shared loops that send it."""
import pytest

from lawlean.platform import log, progress


@pytest.fixture
def clock(tmp_path, monkeypatch):
    monkeypatch.setenv(progress.ENV, str(tmp_path / "progress"))
    monkeypatch.delenv(progress.PHASE_ENV, raising=False)
    now = [1000.0]
    monkeypatch.setattr(progress, "_now", lambda: now[0])
    monkeypatch.setattr(progress, "_peeked", 0.0)
    return now, tmp_path / "progress"


def test_peek_is_limited_to_one_every_ten_seconds(clock):
    now, channel = clock
    progress.phase("step", total=5)
    assert progress.peek_due() and progress.peek(["a"], [[1]], {"n": 1})
    now[0] += progress.PEEK_EVERY - 0.1
    assert not progress.peek_due() and not progress.peek(["a"], [[2]])
    assert progress.read(channel)["peek"]["rows"] == [[1]]               # the second call wrote nothing
    now[0] += 0.2
    assert progress.peek_due() and progress.peek(["a"], [[3]])
    assert progress.read(channel)["peek"]["rows"] == [[3]]
    assert progress.peek(["a"], [[4]], force=True) and progress.read(channel)["peek"]["rows"] == [[4]]


def test_peek_is_capped_and_numbers_stay_numbers(clock):
    now, channel = clock
    progress.phase("step")
    rows = [[i, "x" * 1000] for i in range(100)]
    progress.peek(["n", "text"], rows, {"done": 5, "label": "not a number"}, title="t" * 500)
    p = progress.read(channel)["peek"]
    assert len(p["rows"]) == progress.PEEK_ROWS and p["rows"][-1][0] == 99          # the most recent rows
    assert len(p["rows"][0][1]) == progress.PEEK_CELL and isinstance(p["rows"][0][0], int)
    assert p["counts"] == {"done": 5} and len(p["title"]) == progress.PEEK_CELL and p["step"] == "step" and p["t"] == 1000.0
    assert len(json_size(p).encode("utf-8")) <= progress.PEEK_BYTES


def json_size(doc):
    import json
    return json.dumps(doc, ensure_ascii=False)


def test_a_new_phase_clears_the_peek_and_allows_a_new_one(clock):
    now, channel = clock
    progress.phase("one")
    progress.peek(["a"], [[1]])
    progress.phase("two")
    assert "peek" not in progress.read(channel) and progress.peek_due()


def test_without_a_channel_peek_does_nothing(monkeypatch):
    monkeypatch.delenv(progress.ENV, raising=False)
    assert not progress.peek_due() and not progress.peek(["a"], [[1]])


def test_any_process_can_peek_without_a_phase_of_its_own(clock):
    now, channel = clock
    progress.phase("main phase")
    progress.peek([], [["from a worker"]], title="worker excerpt")
    assert progress.read(channel)["peek"]["title"] == "worker excerpt"


def test_track_sends_the_recent_items(clock, monkeypatch):
    now, channel = clock
    monkeypatch.setattr(log, "LEVEL", 0)
    seen = []
    for i, x in enumerate(log.track(range(30), 30, "articles")):
        now[0] += 3                                           # a peek is due every fourth item
        seen.append(progress.read(channel).get("peek"))
    p = progress.read(channel)["peek"]
    assert p["title"] == "articles" and p["columns"] == ["#", "item"] and p["counts"]["total"] == 30
    assert p["rows"][-1][0] == p["counts"]["done"] and len(p["rows"]) <= progress.PEEK_ROWS
    assert sum(1 for a, b in zip(seen, seen[1:]) if a != b) >= 5       # many peeks over the run, not one per item


def test_the_byte_cap_counts_utf8_and_trims_the_oldest_rows(clock):
    now, channel = clock
    progress.phase("단계")
    korean = "가" * progress.PEEK_CELL                      # 120 characters, 360 bytes
    rows = [[f"{i:02d}" + korean] * progress.PEEK_COLS for i in range(progress.PEEK_ROWS)]     # far over 16 KiB
    assert len(json_size(rows).encode("utf-8")) > 3 * progress.PEEK_BYTES
    progress.peek([korean] * 50, rows, {f"{i:02d}" + korean: i for i in range(50)}, title=korean * 3, note=korean * 5)
    p = progress.read(channel)["peek"]
    assert len(json_size(p).encode("utf-8")) <= progress.PEEK_BYTES
    assert 0 < len(p["rows"]) < progress.PEEK_ROWS                       # the trim ran, and the newest rows were kept
    assert p["rows"][-1][0].startswith(f"{progress.PEEK_ROWS - 1:02d}")
    assert len(p["columns"]) == progress.PEEK_COLS and all(len(c) <= progress.PEEK_NAME for c in p["columns"])
    assert len(p["counts"]) == progress.PEEK_COLS and all(len(r) == progress.PEEK_COLS for r in p["rows"])
    assert (channel / "peek.json").stat().st_size <= progress.PEEK_BYTES   # the file on disk obeys it too
