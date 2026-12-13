# SPDX-License-Identifier: Apache-2.0
"""The guard itself, and a scan of every tracked file. Planted strings are assembled at run time, so that this
file holds none of them."""
from __future__ import annotations

import pytest

from lawlean_ml import privacy

PLANTED = {
    "windows user path": "C:" + "\\Users\\" + "someone\\data",
    "home path": "/ho" + "me/someone/run",
    "email": "someone" + "@" + "mail.example.org",
    "ip address": ".".join(["192", "168", "7", "31"]),
    "remote url": "ss" + "h://somebox/repo",
}


@pytest.mark.parametrize("kind", PLANTED)
def test_guard_fails_on_planted_string(tmp_path, kind):
    f = tmp_path / "planted.txt"
    f.write_text("value: " + PLANTED[kind] + "\n", encoding="utf-8")
    assert privacy.scan_files([f], deny=[], root=tmp_path) == [f"planted.txt:1: {kind}"]


def test_denylist_from_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("LAWLEAN_ML_DENYLIST", "zzbox-7,other")
    deny = privacy.denylist()
    assert ("denylisted name", "zzbox-7") in privacy.scan_text("ran on ZZBOX-7 today", deny)
    assert not privacy.scan_text("ran on zzbox-70 today", ["zzbox-7"])


def test_ordinary_text_passes():
    assert not privacy.scan_text("version 0.0.1, Lean v4.36.0, L011357.A23.P1, 127.0.0.1, <out>/runs/x", [])


def test_tracked_files_are_clean():
    assert privacy.scan_files(privacy.tracked_files()) == []
