# SPDX-License-Identifier: Apache-2.0
"""A stage must not change the files of other runs through the hard links in its work directory (incident 2026-12-19:
a stage wrote its own `laws.jsonl`; the write went through the link and replaced the laws of the enumerate run)."""
import os

import pytest

from lawlean.official_net.common import jsonl_write
from lawlean.officialcheck import job as ocjob
from lawlean.platform import executor, iosafe, runs
from tests.platform.test_overlay_stage import chain  # noqa: F401  (fixture: a pinned enumerate and graph run)


def linked(tmp_path):
    src = tmp_path / "run" / "laws.jsonl"
    src.parent.mkdir(parents=True)
    src.write_text('{"uid": "L1", "title_norm": "a"}\n', encoding="utf-8")
    dst = tmp_path / "work" / "laws.jsonl"
    dst.parent.mkdir(parents=True)
    os.link(src, dst)
    return src, dst


def test_plain_open_for_write_reaches_the_source(tmp_path):
    """The hazard itself: opening the linked path for writing rewrites the file of the source run."""
    src, dst = linked(tmp_path)
    dst.write_text("overwritten\n", encoding="utf-8")
    assert src.read_text(encoding="utf-8") == "overwritten\n"


def test_iosafe_writes_leave_the_other_links_alone(tmp_path):
    src, dst = linked(tmp_path)
    before = src.read_bytes()
    iosafe.write_text(dst, "new\n")
    assert src.read_bytes() == before and dst.read_text(encoding="utf-8") == "new\n"
    with iosafe.fresh_open(src.parent / "other.jsonl") as fh:
        fh.write("x\n")
    src2, dst2 = linked(tmp_path / "again")
    with iosafe.fresh_open(dst2) as fh:
        fh.write("new\n")
    assert src2.read_text(encoding="utf-8").startswith('{"uid"')
    src3, dst3 = linked(tmp_path / "third")
    with pytest.raises(RuntimeError):
        with iosafe.fresh_open(dst3) as fh:
            fh.write("half")
            raise RuntimeError("stop")
    assert src3.read_text(encoding="utf-8").startswith('{"uid"') and dst3.read_text(encoding="utf-8").startswith('{"uid"')
    assert not [p for p in dst3.parent.iterdir() if p.suffix == ".tmp"]


def test_shared_writers_break_the_link_and_refuse_input_names(tmp_path):
    src, dst = linked(tmp_path)
    before = src.read_bytes()
    with pytest.raises(ValueError, match="input artifact"):
        jsonl_write(dst, [{"a": 1}])                # the incident: the name of an input
    with pytest.raises(ValueError, match="input artifact"):
        ocjob.write_jsonl(tmp_path / "work" / "terms.jsonl", [])
    assert src.read_bytes() == before
    mine = tmp_path / "work" / "rows.jsonl"
    os.link(src, mine)                              # a free name that happens to be linked: the write is private
    jsonl_write(mine, [{"a": 1}])
    ocjob.write_json(mine, {"a": 1})
    assert src.read_bytes() == before


def test_verify_inputs_reports_a_changed_link(tmp_path):
    src, dst = linked(tmp_path)
    sha = runs.sha256_file(src)
    item = [(src, sha, "run/laws.jsonl")]
    assert executor.verify_inputs(item) == []
    dst.write_text("overwritten\n", encoding="utf-8")
    assert executor.verify_inputs(item) == ["run/laws.jsonl"]
    src.unlink()
    assert executor.verify_inputs(item) == ["run/laws.jsonl"]


def test_run_fails_when_a_stage_writes_through_an_input_link(chain, monkeypatch):  # noqa: F811
    """A stage that opens the linked laws.jsonl for writing fails with a clear message (layer 2), and the same stage
    writing through the safe helper succeeds and leaves the enumerate run unchanged (layer 1)."""
    cfg, over, enum, graph = chain
    laws = enum.dir / "laws.jsonl"
    before = laws.read_bytes()

    def bad(stage, argv, env, work, log_path, echo):
        (work / "laws.jsonl").write_text("{}\n", encoding="utf-8")
        return 0

    monkeypatch.setattr(executor, "_spawn", bad)
    got = executor.execute(cfg, "01c_ccourt")
    assert got.status == "failed"
    assert "hard links" in got.m["error"]["message"] and "laws.jsonl" in got.m["error"]["message"]
    laws.write_bytes(before)                          # the test's own repair of the damage it simulated

    def good(stage, argv, env, work, log_path, echo):
        iosafe.write_text(work / "laws.jsonl", "{}\n")
        return 0

    monkeypatch.setattr(executor, "_spawn", good)
    got = executor.execute(cfg, "01c_ccourt")
    assert "hard links" not in str(got.m.get("error", ""))
    assert laws.read_bytes() == before
