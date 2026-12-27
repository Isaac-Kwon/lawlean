# SPDX-License-Identifier: Apache-2.0
"""The batch step runs a prompt version only with the code it was checked with."""
import hashlib
import json
from pathlib import Path

import pytest

from lawlean.llmops import irbatch as IB
from lawlean.llmops import penalty_read

ROOT = Path(__file__).resolve().parents[2]
CHECKED = json.loads((ROOT / "configs" / "ir_batch_checked.json").read_text(encoding="utf-8"))


def make(tmp_path, reader):
    (tmp_path / "code.py").write_bytes(b"x = 1\r\n")
    checked = {"sym/x": {"code_commit": "abc", "reader": reader, "prompts": ["a.md"], "alts": False, "effect_marks": True,
                         "penalty_read": True, "sha256": {"code.py": hashlib.sha256(b"x = 1\n").hexdigest()}}}
    cfg = {"prompt_version": "sym/x", "code_commit": "abc", "prompts": ["a.md"], "alts": False, "effect_marks": True,
           "penalty_read": True}
    return cfg, checked


def test_matching_code_and_settings_pass(tmp_path):
    cfg, checked = make(tmp_path, getattr(penalty_read, "VERSION", "penalty/1"))
    assert IB.version_problems(cfg, tmp_path, checked) == []


def test_each_mismatch_is_refused(tmp_path):
    cfg, checked = make(tmp_path, getattr(penalty_read, "VERSION", "penalty/1"))
    assert "names no" in IB.version_problems(dict(cfg, code_commit=None), tmp_path, checked)[0]
    assert "has not been checked" in IB.version_problems(dict(cfg, prompt_version="sym/y"), tmp_path, checked)[0]
    assert "code_commit" in IB.version_problems(dict(cfg, code_commit="def"), tmp_path, checked)[0]
    assert "penalty_read" in IB.version_problems(dict(cfg, penalty_read=False), tmp_path, checked)[0]
    checked["sym/x"]["reader"] = "penalty/0"
    assert "reader" in IB.version_problems(cfg, tmp_path, checked)[0]
    (tmp_path / "code.py").write_bytes(b"x = 2\n")
    assert any("files differ" in p for p in IB.version_problems(cfg, tmp_path, checked))


def test_the_configuration_on_disk_is_refused():
    cfg = json.loads((ROOT / "configs" / "ir_batch.json").read_text(encoding="utf-8"))
    with pytest.raises(IB.Stop, match="prompt_version"):
        IB.require_version(cfg, ROOT)


def test_p6_does_not_run_with_a_later_reader():
    want = CHECKED["sym/p6"]
    cfg = dict({k: want[k] for k in ("code_commit", "prompts", "alts", "effect_marks", "penalty_read")}, prompt_version="sym/p6")
    if getattr(penalty_read, "VERSION", "penalty/1") != want["reader"]:
        assert any("reader" in p for p in IB.version_problems(cfg, ROOT, CHECKED))
    assert "sym/p7" not in CHECKED
