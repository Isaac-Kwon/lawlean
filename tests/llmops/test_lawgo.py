# SPDX-License-Identifier: Apache-2.0
"""law.go.kr client and graph comparison against constructed responses. No network, no key."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llmops import lawgo  # noqa: E402

KEY = "secret-oc"
LAW = {"uid": "L000001", "law_id": "000001", "mst": 7, "title": "시험법", "parent_uid": None}
DECREE = {"uid": "L000002", "law_id": "000002", "mst": 8, "title": "시험법 시행령", "parent_uid": "L000001"}
OTHER = {"uid": "L000003", "law_id": "000003", "mst": 9, "title": "다른 법", "parent_uid": None}

RESPONSES = {
    "lsDelegated": {"lsDelegated": {"법령": {"위임조문정보": [
        {"조정보": {"조문번호": "2"}, "위임정보": [
            {"위임구분": "시행령", "위임법령제목": "시험법 시행령", "위임법령조문번호": "3"},
            {"위임구분": "인용법령", "위임법령제목": "다른 법"}]},
        {"조정보": {"조문번호": "4", "조문가지번호": "2"},
         "위임정보": {"위임구분": "행정규칙", "위임행정규칙제목": "시험 고시"}}]}}},
    "licbyl": {"licBylSearch": {"totalCnt": "2", "licbyl": [
        {"관련법령ID": "000001", "별표종류": "별표", "별표번호": "0001", "별표서식파일링크": f"/x?OC={KEY}&a=1"},
        {"관련법령ID": "000001", "별표종류": "서식", "별표번호": "0002"}]}},
    "lsRlt": {"lsRltSearch": {"법령": {"관련법령": [{"관련법령ID": "3"}]}}},
    "lsStmd": {"법령체계도": {"기본정보": {"법령ID": "000001"}}},
}


def write(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def setup(tmp_path):
    write(tmp_path / "out" / "laws.jsonl", [LAW, DECREE, OTHER])
    write(tmp_path / "graph" / "edges.jsonl", [
        {"src": "L000001.A2.P1", "kind": "delegation", "to": "대통령령"},
        {"src": "L000001.A5", "kind": "ref", "dst": "L000003.A1"},
        {"src": "L000001.A5", "kind": "ref", "dst": "L000001.A2"},
        {"src": "L000001.A6", "kind": "attachment", "surface": "별표 1", "table": "1"}])
    (tmp_path / "graph" / "law_edges.csv").write_text(
        "source,target,type,weight\nL000002,L000001,subordinate_of,1\nL000001,L000003,ref,1\n", encoding="utf-8")
    return ["--units", str(tmp_path / "out"), "--law", "L000001", "--cache", str(tmp_path / "cache"),
            "--runs", str(tmp_path / "runs")]


def fake(urls):
    def get(url):
        urls.append(url)
        target = url.split("target=")[1].split("&")[0]
        return json.dumps(RESPONSES[target], ensure_ascii=False)
    return get


def test_dry_run_has_no_key(tmp_path, capsys, monkeypatch):
    argv = setup(tmp_path)
    monkeypatch.setenv("LAWGO_OC", KEY)
    assert lawgo.main(["fetch", *argv, "--dry-run"]) == 0
    text = capsys.readouterr().out
    assert KEY not in text and "OC=" not in text and "target=lsDelegated&type=JSON&MST=7" in text
    assert not (tmp_path / "cache").exists()


def test_fetch_scrubs_and_caches(tmp_path, capsys):
    argv = setup(tmp_path)
    urls = []
    client = lawgo.Client(KEY, tmp_path / "cache", get=fake(urls), sleep=lambda s: None)
    assert lawgo.main(["fetch", *argv], client) == 0
    assert len(urls) == 4 and all(f"OC={KEY}" in u for u in urls)
    files = [p for p in (tmp_path / "cache").rglob("*") if p.is_file()]
    assert not any(KEY in p.read_text(encoding="utf-8") for p in files)
    m = json.loads((tmp_path / "cache" / "manifest.json").read_text(encoding="utf-8"))
    assert len(m["items"]) == 4 and all((tmp_path / "cache" / i["path"]).exists() for i in m["items"])

    again = lawgo.Client(KEY, tmp_path / "cache", get=fake(urls), sleep=lambda s: None)
    assert lawgo.main(["fetch", *argv], again) == 0
    assert len(urls) == 4 and again.cached == 4


def test_manifest_matches_the_collection_schema(tmp_path):
    jsonschema = __import__("pytest").importorskip("jsonschema")
    p = lawgo.write_collection(tmp_path / "c", lawgo.corpus_pins())
    schema = json.loads((ROOT / "schemas" / "collection.v1.json").read_text(encoding="utf-8"))
    m = json.loads(p.read_text(encoding="utf-8"))
    jsonschema.validate(m, schema)
    assert m["corpus_pins"]


def test_errors_hide_the_key_and_are_not_cached(tmp_path):
    def boom(url):
        raise OSError(f"cannot open {url}")

    for get in (boom, lambda url: '{"result": "fail", "msg": "bad OC"}', lambda url: "<html>"):
        client = lawgo.Client(KEY, tmp_path / "cache", get=get)
        try:
            client.fetch("lsRlt", LAW)
            raise AssertionError("expected an error")
        except RuntimeError as e:
            assert KEY not in str(e)
    assert not (tmp_path / "cache").exists()


def test_article_numbers():
    assert lawgo.article_no("15") == "15"
    assert lawgo.article_no("001502") == "15_2"
    assert lawgo.article_no("4", "2") == "4_2"


def test_compare(tmp_path, capsys):
    argv = setup(tmp_path)
    client = lawgo.Client(KEY, tmp_path / "cache", get=fake([]), sleep=lambda s: None)
    lawgo.main(["fetch", *argv], client)
    capsys.readouterr()
    assert lawgo.main(["compare", *argv, "--graph", str(tmp_path / "graph")]) == 0
    rd = Path(json.loads(capsys.readouterr().out)["run"])
    rows = [json.loads(x) for x in (rd / "compare.jsonl").read_text(encoding="utf-8").splitlines()]
    got = {(r["kind"], r.get("article"), r["target"], r["status"]) for r in rows}
    assert got == {
        ("delegation", "2", "law", "both"),
        ("delegation", "4_2", "rule", "api_only"),
        ("citation", "2", "L000003", "api_only"),
        ("citation", "5", "L000003", "graph_only"),
        ("table", None, "1", "both"),
        ("related", None, "L000003", "both"),
        ("related", None, "L000002", "graph_only"),
    }
    assert "review candidates" in (rd / "report.md").read_text(encoding="utf-8")
