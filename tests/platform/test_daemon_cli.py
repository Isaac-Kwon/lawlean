# SPDX-License-Identifier: Apache-2.0
"""GET /v1/cli/schema and /v1/cli/choices: what the GUI run forms read."""
import json

import pytest

from daemon_util import Daemon, make_corpus
from lawlean.cli import groups, schema
from lawlean.daemon import client as daemon_client
from lawlean.platform import config

SECRET = "sk-test-SENTINEL-do-not-leak"


@pytest.fixture
def client(isolated, monkeypatch):
    make_corpus(isolated)
    monkeypatch.setenv("LAWGO_OC", SECRET)
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    d = Daemon()
    yield d.start()
    d.stop()


def test_schema_is_the_cli_schema_document_and_holds_no_secret_value(client):
    raw = client.http.get("/v1/cli/schema")
    assert raw.status_code == 200 and raw.headers["Lawlean-Api-Version"] == "1"
    doc = raw.json()
    assert doc["schema"] == "lawlean.cli-schema/v1"
    assert doc == json.loads(json.dumps(schema.document(), ensure_ascii=False))     # the same bytes as `lawlean-cli schema --json`
    secrets = [e for e in doc["env"] if e["secret"]]
    assert secrets and all(not e.get("default") for e in secrets)
    assert SECRET not in raw.text


def test_choices_by_provider_match_the_cli(client):
    got = client.get("/v1/cli/choices?provider=corpus_kinds")
    assert [i["value"] for i in got["items"]] == ["law", "admrule", "ordinance", "precedent"] and got["total"] == 4
    assert got["provider"] == "corpus_kinds" and got["where"]
    cfg = config.load()
    for name in ("run_stages", "models", "profiles", "batches", "lawgo_targets", "presets", "runs", "laws", "data_dirs"):
        res = client.get(f"/v1/cli/choices?provider={name}&limit=1000")
        from lawlean.cli import providers
        assert res["items"] == providers.choices(cfg, name)[:1000], name
        assert all(set(i) == {"value", "label"} for i in res["items"])
    runs = client.get("/v1/cli/choices?provider=runs&artifact=laws&status=succeeded")
    assert runs["total"] == len(runs["items"]) and SECRET not in json.dumps(runs)


def test_choices_by_option_filter_and_limit(client):
    by_option = client.get("/v1/cli/choices?group=collection&command=enumerate-ext&option=corpus")
    assert [i["value"] for i in by_option["items"]] == ["admrule", "ordinance", "precedent"]
    assert by_option["option"] == "corpus" and by_option["provider"] == "enum"
    expect = groups.resolve_choices(config.load(), "collection", "enumerate-ext", "corpus")
    assert by_option["items"] == expect["items"]
    one = client.get("/v1/cli/choices?provider=corpus_kinds&filter=ORD&limit=1")
    assert [i["value"] for i in one["items"]] == ["ordinance"] and one["total"] == 1
    assert client.get("/v1/cli/choices?provider=corpus_kinds&limit=2")["total"] == 4


def test_choices_refuse_bad_requests(client):
    for query, code in (("provider=nope", "not_found"), ("", "bad_request"), ("group=graph&command=build", "bad_request"),
                        ("group=graph&command=nope&option=x", "not_found"), ("provider=runs&limit=0", "bad_request"),
                        ("provider=runs&limit=1001", "bad_request"), ("provider=runs&Bad-Arg=1", "bad_request"),
                        (f"provider=runs&artifact={'x' * 201}", "bad_request")):
        with pytest.raises(daemon_client.DaemonError) as e:
            client.get("/v1/cli/choices?" + query)
        assert e.value.code == code, (query, e.value)


def test_the_loopback_rules_apply_and_no_secret_leaks(client):
    for path in ("/v1/cli/schema", "/v1/cli/choices?provider=models", "/v1/cli/choices?provider=backend_profiles"):
        assert SECRET not in client.http.get(path).text
        assert client.http.get(path, headers={"Origin": "http://evil.example"}).status_code == 403
        assert client.http.get(path, headers={"Host": "evil.example"}).status_code in (400, 403)
