# SPDX-License-Identifier: Apache-2.0
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.gui import launcher  # noqa: E402
from lawlean.platform import config  # noqa: E402


@pytest.fixture
def ws(tmp_path, monkeypatch):
    root = tmp_path / "ws"
    (root / "data").mkdir(parents=True)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(root))
    monkeypatch.setenv("LAWLEAN_USER_CONFIG", str(tmp_path / "user.toml"))
    for name in ("LAWLEAN_DATA", "LAWLEAN_OUT", "LAWLEAN_GUI_BIN", "LAWLEAN_VIEWER", "LAWLEAN_DESKTOP"):
        monkeypatch.delenv(name, raising=False)
    # Discovery must see only this temporary layout, never the sibling checkouts or installed copies of the machine
    # running the tests: the repository root (whose parent is searched for lawlean-desktop), the home directory and
    # the per-user install locations all point into tmp_path.
    monkeypatch.setattr(config, "repo_root", lambda: tmp_path / "repo")
    home = tmp_path / "home"
    home.mkdir()
    for name in ("HOME", "USERPROFILE", "APPDATA", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(name, str(home))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "nowhere"))
    monkeypatch.setattr(launcher, "installed", lambda: [])
    return root
