# SPDX-License-Identifier: Apache-2.0
import pytest


@pytest.fixture
def isolated_config(tmp_path, monkeypatch):
    """A temporary workspace with no user config or secrets leaking in."""
    ws = tmp_path / "ws"
    (ws / "data").mkdir(parents=True)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(ws))
    monkeypatch.setenv("LAWLEAN_USER_CONFIG", str(tmp_path / "user.toml"))
    monkeypatch.setenv("LAWLEAN_SECRETS_FILE", str(tmp_path / "secrets.json"))
    for name in ("LAWLEAN_DATA", "LAWLEAN_OUT", "LAWLEAN_PROGRESS"):
        monkeypatch.delenv(name, raising=False)
    return ws
