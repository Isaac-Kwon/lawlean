# SPDX-License-Identifier: Apache-2.0
import pytest


@pytest.fixture(autouse=True)
def _no_user_settings_file(tmp_path_factory, monkeypatch):
    """Point ~/.lawlean/settings.json at a file that does not exist, so a real user file never leaks into a test
    (tests of the file itself set LAWLEAN_SETTINGS_FILE again)."""
    monkeypatch.setenv("LAWLEAN_SETTINGS_FILE", str(tmp_path_factory.mktemp("nosettings") / "settings.json"))
