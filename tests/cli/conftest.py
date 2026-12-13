# SPDX-License-Identifier: Apache-2.0
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def ws(tmp_path, monkeypatch):
    """A temporary workspace: no user config, no secrets, an empty out/."""
    w = tmp_path / "ws"
    (w / "data").mkdir(parents=True)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(w))
    monkeypatch.setenv("LAWLEAN_USER_CONFIG", str(tmp_path / "user.toml"))
    monkeypatch.setenv("LAWLEAN_SECRETS_FILE", str(tmp_path / "secrets.json"))
    for name in ("LAWLEAN_DATA", "LAWLEAN_OUT", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    return w
