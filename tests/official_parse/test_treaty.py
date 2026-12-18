# SPDX-License-Identifier: Apache-2.0
"""G1 and G2: treaty names in units, resolution against treaty records, the link table, the commands. Invented data."""
import json

from lawlean.cli import pipeline, schema
from lawlean.official_parse import registry, treaty
from lawlean.officialcheck import job as jobs
from lawlean.platform import config, view

TITLE = "대한민국과 가나다국 간의 자유무역협정"


def lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def unit(uid, text):
    return {"uid": uid, "law_uid": uid.split(".")[0], "kind": "article", "text": text, "title": ""}


def setup(tmp_path, with_trty=True):
    graph, cache = tmp_path / "graph", tmp_path / "cache"
    lines(graph / "laws.jsonl", [{"uid": "L000001", "law_id": "000001", "title": "자유무역협정 이행법", "title_norm": "자유무역협정이행법"},
                                 {"uid": "L000002", "law_id": "000002", "title": "다른 법", "title_norm": "다른법"}])
    lines(graph / "units.jsonl", [
        unit("L000001.A1", f"이 법은 「{TITLE}」의 이행에 필요한 사항을 정한다."),
        unit("L000001.A2", f"「{TITLE}」 제2.11조에 따른 관세를 면제한다."),
        unit("L000001.A3", f"「{TITLE}」 제9.9조에 따른다."),
        unit("L000002.A1", "「없는나라와의 투자협정」 및 「가나다국 간의 자유무역협정」을 말한다."),
        unit("L000002.A2", "「가나다 법」에 따른다.")])
    if with_trty:
        t = {"BothTrtyService": {"조약기본정보": {"조약명_한글": TITLE, "조약번호": "1999", "발효일자": "20200101", "조약일련번호": "55"},
                                 "조약내용": {"조약내용": "[본문]제1조목적제2.11조관세[/본문]"}}}
        (cache / "trty").mkdir(parents=True)
        (cache / "trty" / "55.json").write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")
        (cache / "trtyList").mkdir()
        (cache / "trtyList" / "all.json").write_text(json.dumps({"TrtySearch": {"Trty": [
            {"조약명": TITLE, "조약일련번호": "55", "조약번호": "1999", "발효일자": "20200101"},
            {"조약명": "목록에만 있는 협정", "조약일련번호": "56", "조약번호": "2000", "발효일자": ""}]}}, ensure_ascii=False), encoding="utf-8")
        (cache / "lsDelegated").mkdir()
        (cache / "lsDelegated" / "L000002-1.json").write_text(json.dumps({"x": [{"조약조문정보": {"조약일련번호": "56", "조약제목": "목록에만 있는 협정"},
                                                                       "위임구분": "조약"}]}, ensure_ascii=False), encoding="utf-8")
    return graph, cache


def run(tmp_path, func, **kw):
    graph, cache = setup(tmp_path)
    with jobs.Job(tmp_path / "out", graph, cache, tmp_path / "data", settle=0, **kw) as job:
        func(job)
    doc = view.load(tmp_path / "out")
    assert doc and not view.validate(doc)
    rd = lambda n: [json.loads(x) for x in (tmp_path / "out" / n).read_text(encoding="utf-8").splitlines()]
    return job, rd


def test_names_and_articles():
    m = [(x[2], x[3]) for x in treaty.RE_NAME.finditer("「한미 자유무역협정」 제2.11조와 「국제통상협약」제3조의2")]
    assert m == [("2.11", None), ("3", "2")]


def test_treaty_refs(tmp_path):
    job, rd = run(tmp_path, treaty.treaty_refs, sample=1)
    cls = {(r["uid"], r["name"][:4]): r["class"] for r in rd("mentions.jsonl")}
    assert cls["L000001.A1", "대한민국"] == "resolved" and cls["L000001.A3", "대한민국"] == "article_not_in_treaty"
    assert cls["L000002.A1", "없는나라"] == "unresolved" and cls["L000002.A1", "가나다국"] == "partial"
    rows = rd("rows.jsonl")
    assert {r["class"] for r in rows} >= {"unresolved", "article_not_in_treaty", "official_link_not_found"}
    assert job.counts["treaties"] == 2 and (tmp_path / "out" / "sample.jsonl").is_file()


def test_treaty_implementation(tmp_path):
    job, rd = run(tmp_path, treaty.treaty_implementation)
    links = {(r["law_uid"], r["treaty_serial"]): r for r in rd("links.jsonl")}
    assert links["L000001", "55"]["class"] == "implements" and "same title" not in links["L000001", "55"]["evidence"]
    assert links["L000002", "56"]["evidence"] == "law.go.kr link"
    assert job.counts["laws"] == 2


def test_commands_and_skip(tmp_path, monkeypatch):
    steps = schema.PIPELINES["official"][1]
    for item in registry.ITEMS:
        if item.script != "treaty_check.py":
            continue
        cmd = schema.find(item.group, item.command)
        assert cmd.target == item.stage and item.stage in steps and cmd.summary_ko
    ws = tmp_path / "ws"
    (ws / "data").mkdir(parents=True)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(ws))
    monkeypatch.setenv("LAWLEAN_USER_CONFIG", str(tmp_path / "u.toml"))
    monkeypatch.setenv("LAWLEAN_SECRETS_FILE", str(tmp_path / "s.json"))
    for n in ("LAWLEAN_DATA", "LAWLEAN_OUT"):
        monkeypatch.delenv(n, raising=False)
    assert "trty" in pipeline.skip_reason(config.load(), "official_treaty_refs", {})
