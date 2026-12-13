# SPDX-License-Identifier: Apache-2.0
import pytest

from lawlean.platform import config


def test_defaults(isolated):
    c = config.load()
    assert (c.workspace, c.data, c.out) == (isolated, isolated / "data", isolated / "out")


def test_precedence_and_relative_paths(isolated, tmp_path, monkeypatch):
    (tmp_path / "user.toml").write_text('[paths]\nout = "userout"\ndata = "userdata"\n', encoding="utf-8")
    (isolated / "lawlean.toml").write_text('[paths]\nout = "wsout"\n[presets.p]\nstage = "01_enumerate"\n', encoding="utf-8")
    c = config.load()
    assert c.out == isolated / "wsout"
    assert c.data == tmp_path / "userdata"
    assert c.presets["p"]["stage"] == "01_enumerate"
    monkeypatch.setenv("LAWLEAN_OUT", str(tmp_path / "envout"))
    assert config.load().out == tmp_path / "envout"


def test_corpus_lookup_order(isolated):
    c = config.load()
    with pytest.raises(FileNotFoundError):
        c.corpus("legalize-kr")
    (isolated / "data" / "legalize-kr").mkdir()
    assert c.corpus("legalize-kr") == isolated / "data" / "legalize-kr"
    (isolated / "data" / "corpus" / "legalize-kr").mkdir(parents=True)
    assert c.corpus("legalize-kr") == isolated / "data" / "corpus" / "legalize-kr"


def test_secrets(isolated, tmp_path, monkeypatch):
    assert config.get_secret("ANTHROPIC_API_KEY") is None
    (tmp_path / "secrets.json").write_text('{"ANTHROPIC_API_KEY": "from-file"}', encoding="utf-8")
    assert config.get_secret("ANTHROPIC_API_KEY") == "from-file"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "from-env")
    assert config.get_secret("ANTHROPIC_API_KEY") == "from-env"


def test_bad_secrets_file_does_not_leak(isolated, tmp_path):
    (tmp_path / "secrets.json").write_text('{"ANTHROPIC_API_KEY": "sk-zzz",}', encoding="utf-8")
    with pytest.raises(ValueError) as e:
        config.get_secret("ANTHROPIC_API_KEY")
    assert "sk-zzz" not in str(e.value)
