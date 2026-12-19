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


def records(*titles):
    return {str(i): {"serial": str(i), "title": t, "number": "", "effective": "", "articles": None} for i, t in enumerate(titles, 1)}


def test_variants_resolve_to_the_record():
    """Name variants seen in the statutes against the titles of the records (real shapes of the judged sample)."""
    idx = treaty.Index(records("생물다양성에 관한 협약", "세계무역기구 설립을 위한 마라케쉬 협정(WTO)",
                               "국제상거래에 있어서 외국공무원에 대한 뇌물제공방지를 위한 협약"))
    assert idx.resolve("생물다양성 협약") == ("resolved_variant", ["1"])
    assert idx.resolve("세계무역기구 설립을 위한 마라케시 협정") == ("resolved_variant", ["2"])
    assert idx.resolve("국제상거래에 있어서 외국공무원에 대한 뇌물 제공행위 방지를 위한 협약") == ("resolved_variant", ["3"])
    assert idx.resolve("WTO")[1] == ["2"]
    assert idx.resolve("없는나라와의 투자협정") == ("unresolved", [])


def test_base_treaty_preferred_over_amendment_protocol():
    idx = treaty.Index(records("무역관련 지적재산권에 관한 협정의 개정을 위한 의정서", "해양법에 관한 국제연합협약",
                               "해양법에 관한 국제연합협약 제11부의 이행에 관한 협정", "해양법에 관한 국제연합협약 개정 의정서"))
    assert idx.resolve("무역관련 지적재산권에 관한 협정") == ("unresolved", [])           # only the amendment protocol exists
    assert idx.resolve("해양법에 관한 국제연합 협약") == ("resolved", ["2"])
    assert idx.resolve("무역관련 지적재산권에 관한 협정의 개정을 위한 의정서") == ("resolved", ["1"])


def test_implementing_wording_not_for_plain_reference():
    assert not treaty.RE_IMPLEMENT.search("1953년 체결된 「군사정전에관한협정」에 따라 설치된 비무장지대")
    assert treaty.RE_IMPLEMENT.search("「생물다양성 협약」의 이행에 관한 주요 사항")


def test_law_title_never_empty():
    assert treaty.law_title({"L000001": {"title": "", "title_norm": "가"}}, "L000001") == "가"
    assert "L000009" in treaty.law_title({}, "L000009")


def test_treaty_implementation(tmp_path):
    job, rd = run(tmp_path, treaty.treaty_implementation)
    links = {(r["law_uid"], r["treaty_serial"]): r for r in rd("links.jsonl")}
    assert links["L000001", "55"]["class"] == "implements" and "same title" not in links["L000001", "55"]["evidence"]
    assert links["L000002", "56"]["evidence"] == "law.go.kr link"
    assert job.counts["laws"] == 2


def test_implementing_decree_and_not_classified(tmp_path):
    """An FTA implementing decree is found by its title; a plain quotation stays not_classified (and keeps a title)."""
    graph, cache = setup(tmp_path)
    laws = [json.loads(x) for x in (graph / "laws.jsonl").read_text(encoding="utf-8").splitlines()]
    laws.append({"uid": "L000003", "law_id": "000003", "title": "자유무역협정의 이행을 위한 관세법의 특례에 관한 법률 시행령",
                 "title_norm": "x"})
    lines(graph / "laws.jsonl", laws)
    with (graph / "units.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(unit("L000003.A1", f"「{TITLE}」 제2.11조에 따른 세율"), ensure_ascii=False) + "\n")
    with jobs.Job(tmp_path / "out", graph, cache, tmp_path / "data", settle=0) as job:
        treaty.treaty_implementation(job)
    links = {(r["law_uid"], r["treaty_serial"]): r for r in map(json.loads, (tmp_path / "out" / "links.jsonl").read_text(encoding="utf-8").splitlines())}
    r = links["L000003", "55"]
    assert r["class"] == "implements" and "title names implementation" in r["evidence"]
    assert links["L000002", "56"]["class"] == "not_classified" and links["L000002", "56"]["law_title"]
    assert not any(v["class"] == "mentions_only" for v in links.values())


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
