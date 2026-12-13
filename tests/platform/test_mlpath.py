# SPDX-License-Identifier: Apache-2.0
"""lawlean-ml lives in ml/ of this repository; the former sibling checkout is only a fallback."""
import os
import sys

from lawlean.cli import providers
from lawlean.platform import config, mlpath


def test_ml_dir_is_the_one_in_this_repository(monkeypatch, tmp_path):
    monkeypatch.delenv("LAWLEAN_ML_PATH", raising=False)
    found = mlpath.ml_dir()
    assert found == (config.repo_root() / "ml").resolve()
    assert (found / "lawlean_ml" / "__main__.py").is_file()


def test_ml_in_the_repo_wins_then_environment_then_sibling(monkeypatch, tmp_path):
    other = tmp_path / "elsewhere"
    (other / "lawlean_ml").mkdir(parents=True)
    monkeypatch.setenv("LAWLEAN_ML_PATH", str(other))
    assert mlpath.ml_dir() == (config.repo_root() / "ml").resolve()   # ml/ of the repository comes first
    monkeypatch.setenv("LAWLEAN_REPO", str(tmp_path / "repo"))        # a checkout without ml/
    assert mlpath.ml_dir() == other.resolve()
    monkeypatch.delenv("LAWLEAN_ML_PATH")
    ws = tmp_path / "ws"
    (ws / "lawlean-ml" / "lawlean_ml").mkdir(parents=True)
    assert mlpath.ml_dir(ws) == (ws / "lawlean-ml").resolve()
    assert mlpath.ml_dir() is None


def test_core_install_does_not_package_ml():
    text = (config.repo_root() / "pyproject.toml").read_text(encoding="utf-8")
    assert "lawlean_ml" in text and "exclude" in text
    assert "lawlean-ml" not in text.split("dependencies = [")[1].split("]")[0]


def test_profiles_provider_finds_ml_without_a_sibling(monkeypatch, tmp_path):
    monkeypatch.delenv("LAWLEAN_ML_PATH", raising=False)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(tmp_path))
    (tmp_path / "data").mkdir()
    for name in [m for m in sys.modules if m == "lawlean_ml" or m.startswith("lawlean_ml.")]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.setattr(sys, "path", list(sys.path))
    cfg = config.load()
    names = [i["value"] for i in providers.p_profiles(cfg)]
    assert names, "the profiles of ml/ must be listed"
