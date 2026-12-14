# SPDX-License-Identifier: Apache-2.0
"""~/.lawlean/settings.json: precedence, defaults, pool, hosts, validation, schema agreement, config show/init.
Every test points the settings, secrets and user-config files into tmp_path; the real home is never read or written."""
import json
from pathlib import Path

import jsonschema
import pytest

from lawlean.cli.main import main
from lawlean.llm import pool as poolmod
from lawlean.platform import config, parallel, settings

ROOT = Path(__file__).resolve().parents[2]
POOL = {"endpoints": [{"name": "a", "backend": "ollama", "base_url": "http://127.0.0.1:1", "model": "m", "max_concurrency": 2},
                      {"name": "b", "backend": "ollama", "base_url": "http://127.0.0.1:2", "model": "m", "max_concurrency": 3}]}


@pytest.fixture
def st(isolated, tmp_path, monkeypatch):
    f = tmp_path / "home" / "settings.json"
    f.parent.mkdir()
    monkeypatch.setenv("LAWLEAN_SETTINGS_FILE", str(f))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    for n in ("LAWLEAN_BACKENDS", "LAWLEAN_BACKEND", "LAWLEAN_WORKERS_MAX"):
        monkeypatch.delenv(n, raising=False)

    def write(doc):
        f.write_text(json.dumps(doc), encoding="utf-8")
        return f
    write.path = f
    return write


def test_no_file_is_empty(st):
    c = config.load()
    assert c.workers == 0 and c.pool is None and config.hosts() == {} and config.settings_workers_max() == 0


def test_precedence_all_layers(st, isolated, tmp_path, monkeypatch):
    st({"paths": {"data": "s-data", "out": "s-out"}, "corpus": {"x": "s-x", "y": "s-y"}, "presets": {"p": {"stage": "s"}}})
    c = config.load()
    assert (c.data, c.out) == ((st.path.parent / "s-data").resolve(), (st.path.parent / "s-out").resolve())
    assert c.sources["paths.data"] == str(st.path)
    (tmp_path / "user.toml").write_text('[paths]\nout = "t-out"\n[corpus]\nx = "t-x"\n', encoding="utf-8")
    c = config.load()
    assert c.out == tmp_path / "t-out" and c.corpora["x"] == tmp_path / "t-x" and c.corpora["y"] == st.path.parent / "s-y"
    assert c.data == (st.path.parent / "s-data").resolve()                       # settings still supplies data
    (isolated / "lawlean.toml").write_text('[paths]\nout = "w-out"\n[presets.p]\nstage = "w"\n', encoding="utf-8")
    c = config.load()
    assert c.out == isolated / "w-out" and c.presets["p"]["stage"] == "w"
    assert c.sources["paths.out"] == str(isolated / "lawlean.toml") and c.sources["corpus.x"] == str(tmp_path / "user.toml")
    monkeypatch.setenv("LAWLEAN_OUT", str(tmp_path / "e-out"))
    c = config.load()
    assert c.out == tmp_path / "e-out" and c.sources["paths.out"] == "env LAWLEAN_OUT"
    assert c.corpora["y"] == (st.path.parent / "s-y").resolve()


def test_workers_default_and_flag(st):
    st({"defaults": {"workers": 3, "workers_max": 12}})
    assert config.settings_workers() == 3 and config.settings_workers_max() == 12
    assert parallel.default_workers(0) == 3          # no --workers
    assert parallel.default_workers(5) == 5          # --workers wins


def test_workers_unset_falls_back_to_cpus(st):
    assert parallel.default_workers(0) == min(8, __import__("os").cpu_count() or 2)


def test_pool_inline_and_workers(st, monkeypatch):
    st({"pool": POOL})
    pool_cfg, source = config.pool_setting()
    assert pool_cfg == POOL and source == str(st.path)
    monkeypatch.setattr(poolmod.Pool, "_load_usage", lambda self: None)
    client = poolmod.make_client()
    assert isinstance(client, poolmod.Pool) and client.workers == 5          # sum of max_concurrency
    st({"pool": POOL, "defaults": {"workers": 2}})
    assert poolmod.make_client().workers == 2                                # settings workers beat the capacity sum
    assert isinstance(poolmod.make_client(backend="ollama"), poolmod.Ollama)  # an explicit --backend beats the pool


def test_pool_file(st, tmp_path, monkeypatch):
    pf = st.path.parent / "pool.json"
    pf.write_text(json.dumps({**POOL, "workers": 7}), encoding="utf-8")
    st({"pool": {"file": "pool.json"}})
    pool_cfg, source = config.pool_setting()
    assert pool_cfg["workers"] == 7 and source == str(pf.resolve())
    monkeypatch.setattr(poolmod.Pool, "_load_usage", lambda self: None)
    assert poolmod.make_client().workers == 7
    st({"pool": {"file": "missing.json"}})
    with pytest.raises(ValueError, match="pool.file"):
        config.pool_setting()


def test_lawlean_backends_wins(st, tmp_path, monkeypatch):
    st({"pool": POOL})
    other = tmp_path / "other.json"
    other.write_text(json.dumps({"endpoints": [{"name": "only", "backend": "ollama", "base_url": "http://127.0.0.1:3",
                                                "model": "m", "max_concurrency": 1}]}), encoding="utf-8")
    monkeypatch.setenv("LAWLEAN_BACKENDS", str(other))
    monkeypatch.setattr(poolmod.Pool, "_load_usage", lambda self: None)
    client = poolmod.make_client()
    assert [e.name for e in client.eps] == ["only"]


def test_hosts_merge(st, isolated):
    st({"hosts": {"gpu1": {"destination": "d-settings", "workspace": "/w1", "profile": "p1"},
                  "gpu2": {"destination": "d2"}}})
    assert config.hosts()["gpu1"] == {"destination": "d-settings", "workspace": "/w1", "profile": "p1"}
    (isolated / "compute-profiles.local.toml").write_text('[hosts.gpu1]\nprofile = "p-local"\n[hosts.gpu3]\ndestination = "d3"\n',
                                                          encoding="utf-8")
    (isolated / "hosts.local.toml").write_text('[hosts.gpu3]\nworkspace = "/w3"\n', encoding="utf-8")
    h = config.hosts()
    assert h["gpu1"] == {"destination": "d-settings", "workspace": "/w1", "profile": "p-local"}     # local file over settings
    assert h["gpu2"] == {"destination": "d2"}
    assert h["gpu3"] == {"destination": "d3", "workspace": "/w3"}
    assert config.hosts(with_source=True)["gpu3"]["source"] == str(isolated / "hosts.local.toml")


def test_hosts_local_top_level_tables(st, isolated):
    (isolated / "hosts.local.toml").write_text('[gpu9]\ndestination = "d9"\n', encoding="utf-8")
    assert config.hosts() == {"gpu9": {"destination": "d9"}}


@pytest.mark.parametrize("doc,key", [
    ({"paths": {"data": "x"}, "api_key": "x"}, "api_key"),
    ({"backends": {"b": {"ANTHROPIC_API_KEY": "x"}}}, "backends.b.ANTHROPIC_API_KEY"),
    ({"pool": {"endpoints": [{"name": "a", "api_key": "sk"}]}}, "pool.endpoints[0].api_key"),
    ({"hosts": {"g": {"destination": "d", "token": "t"}}}, "hosts.g.token"),
    ({"backends": {"b": {"password": "x"}}}, "backends.b.password"),
])
def test_secret_like_keys_refused(st, doc, key):
    st(doc)
    with pytest.raises(settings.SettingsError) as e:
        config.load()
    msg = str(e.value)
    assert key in msg and "secrets.json" in msg and str(st.path) in msg


def test_secret_check_allows_api_key_env_and_max_tokens(st):
    st({"pool": {"endpoints": [{"name": "a", "api_key_env": "OPENROUTER_API_KEY", "max_tokens": 100}]}})
    config.load()


@pytest.mark.parametrize("doc,key", [
    ({"nonsense": 1}, "nonsense"),
    ({"defaults": {"workers": "many"}}, "defaults.workers"),
    ({"defaults": {"workers": True}}, "defaults.workers"),
    ({"defaults": {"workers_max": 0}}, "defaults.workers_max"),
    ({"defaults": {"speed": 1}}, "defaults.speed"),
    ({"paths": {"data": 1}}, "paths.data"),
    ({"corpus": []}, "corpus"),
    ({"pool": {"endpoints": []}}, "pool.endpoints"),
    ({"pool": {"file": "x", "workers": 1}}, "pool"),
    ({"hosts": {"g": {"workspace": "/w"}}}, "hosts.g"),
    ({"hosts": {"g": {"destination": "d", "port": 22}}}, "hosts.g.port"),
    ([], "JSON object"),
])
def test_unknown_key_or_wrong_type_names_key_and_file(st, doc, key):
    st(doc)
    with pytest.raises(settings.SettingsError) as e:
        config.load()
    assert key in str(e.value) and str(st.path) in str(e.value)


def test_bad_json_does_not_echo(st):
    st.path.write_text('{"paths": "sk-secret-value",,}', encoding="utf-8")
    with pytest.raises(settings.SettingsError) as e:
        config.load()
    assert "sk-secret-value" not in str(e.value) and "not valid JSON" in str(e.value)


def test_doc_keys_and_schema_key_allowed(st):
    st({"_doc": "n", "_doc_paths": "n", "$schema": "x", "paths": {}})
    config.load()


# ---- the loader and the schema agree ----

CASES = [
    {}, {"_doc": "x", "paths": {"data": "d", "out": "o"}}, {"defaults": {"workers": 0, "workers_max": 4}},
    {"pool": POOL}, {"pool": {"file": "p.json"}}, {"pool": {"endpoints": [{"name": "a"}], "workers": 3, "defaults": {"k": 1}}},
    {"hosts": {"gpu1": {"destination": "d", "workspace": "/w", "profile": "p"}}},
    {"backends": {"b": {"backend": "ollama"}}, "presets": {"p": {"stage": "s"}}, "daemon": {"port": 1}, "corpus": {"a": "b"},
     "collection": {"c": "d"}},
    {"nonsense": 1}, {"defaults": {"workers": "many"}}, {"defaults": {"workers": -1}}, {"defaults": {"workers_max": 0}},
    {"defaults": {"workers": 1.5}}, {"defaults": {"workers": True}}, {"defaults": {"x": 1}}, {"paths": {"data": 1}},
    {"paths": {"other": "x"}}, {"corpus": {"a": 1}}, {"corpus": []}, {"backends": {"b": 1}}, {"pool": {"endpoints": []}},
    {"pool": {"endpoints": [{"backend": "x"}]}}, {"pool": {"file": "x", "workers": 1}}, {"pool": {"workers": 1}}, {"pool": 3},
    {"hosts": {"g": {"workspace": "/w"}}}, {"hosts": {"g": {"destination": "d", "x": "y"}}}, {"hosts": {"g": {"destination": 1}}},
    {"_doc": 1}, {"daemon": []},
]


@pytest.mark.parametrize("doc", CASES, ids=[json.dumps(c)[:60] for c in CASES])
def test_loader_and_schema_agree(doc):
    schema = json.loads((ROOT / "docs" / "contracts" / "settings.schema.json").read_text(encoding="utf-8"))
    by_schema = not list(jsonschema.Draft202012Validator(schema).iter_errors(doc))
    try:
        settings.validate(doc, Path("settings.json"))
        by_loader = True
    except settings.SettingsError:
        by_loader = False
    assert by_loader == by_schema


def test_schema_file_is_generated_from_code():
    on_disk = json.loads((ROOT / "docs" / "contracts" / "settings.schema.json").read_text(encoding="utf-8"))
    assert on_disk == settings.json_schema(), "regenerate: write json.dumps(settings.json_schema(), indent=2) to the file"
    jsonschema.Draft202012Validator.check_schema(on_disk)


# ---- config show / init ----

def run(capsys, *argv):
    code = main(list(argv))
    out = capsys.readouterr()
    return code, out.out, out.err


def test_config_show_sources(st, isolated, tmp_path, monkeypatch, capsys):
    st({"paths": {"data": "s-data"}, "defaults": {"workers": 3}, "pool": POOL,
        "hosts": {"gpu1": {"destination": "d"}}})
    (tmp_path / "secrets.json").write_text(json.dumps({"ANTHROPIC_API_KEY": "sk-must-not-print"}), encoding="utf-8")
    monkeypatch.setenv("LAWLEAN_OUT", str(tmp_path / "e-out"))
    code, out, _ = run(capsys, "config", "show", "--json")
    assert code == 0 and "sk-must-not-print" not in out
    doc = json.loads(out)
    by = {r["key"]: r for r in doc["values"]}
    assert by["paths.data"]["source"] == str(st.path)
    assert by["paths.out"]["source"] == "env LAWLEAN_OUT"
    assert by["defaults.workers"]["value"] == 3 and by["defaults.workers"]["source"] == str(st.path)
    assert by["pool"]["value"]["endpoints"] == ["a", "b"]
    assert by["hosts.gpu1"]["source"] == str(st.path)
    assert by["secrets.ANTHROPIC_API_KEY"]["value"] == "set in secrets.json"
    assert by["secrets.OPENAI_API_KEY"]["value"] == "not set"
    assert doc["settings_file"] == str(st.path) and "secrets_set" in doc
    monkeypatch.setenv("LAWLEAN_BACKENDS", "x.json")
    assert {r["key"]: r for r in json.loads(run(capsys, "config", "show", "--json")[1])["values"]}["pool"]["source"] == "env LAWLEAN_BACKENDS"


def test_config_show_plain_and_bare(st, capsys):
    for argv in (("config",), ("config", "show")):
        code, out, _ = run(capsys, *argv)
        assert code == 0 and "<- built-in default" in out and "secrets.LAWGO_OC" in out


def test_config_show_bad_file_is_an_error(st, capsys):
    st({"bogus": 1})
    code, _, err = run(capsys, "config", "show")
    assert code == 1 and "bogus" in err and str(st.path) in err


def test_config_init_writes_and_never_overwrites(st, capsys):
    code, out, _ = run(capsys, "config", "init")
    assert code == 0 and st.path.is_file() and str(st.path) in out
    text = st.path.read_text(encoding="utf-8")
    assert not text.startswith("﻿")
    doc = json.loads(text)
    assert "_doc" in doc and "defaults" in doc
    settings.validate(doc, st.path)
    config.load()                                      # the example loads and changes nothing
    assert config.settings_workers() == 0
    st.path.write_text('{"defaults": {"workers": 9}}', encoding="utf-8")
    code, _, err = run(capsys, "config", "init")
    assert code == 0 and "not overwritten" in err
    assert json.loads(st.path.read_text(encoding="utf-8")) == {"defaults": {"workers": 9}}
    code, out, _ = run(capsys, "config", "init", "--json")
    assert json.loads(out)["created"] is False


def test_env_single_backend_beats_settings_pool(st, monkeypatch, capsys):
    st({"pool": POOL})
    monkeypatch.setattr(poolmod.Pool, "_load_usage", lambda self: None)
    monkeypatch.setenv("LAWLEAN_BACKEND", "ollama")
    assert isinstance(poolmod.make_client(), poolmod.Ollama)
    by = {r["key"]: r for r in json.loads(run(capsys, "config", "show", "--json")[1])["values"]}
    assert by["pool"]["source"] == str(st.path) + " (overridden by LAWLEAN_BACKEND)"
    monkeypatch.delenv("LAWLEAN_BACKEND")
    assert isinstance(poolmod.make_client(), poolmod.Pool)
