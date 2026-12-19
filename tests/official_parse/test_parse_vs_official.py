# SPDX-License-Identifier: Apache-2.0
"""I1 and I2: eflaw bodies as units, the comparison with the pinned units, the commands and the stages. Invented data."""
import json

import pytest

from lawlean.cli import pipeline, schema
from lawlean.official_parse import compare, eflaw, registry
from lawlean.officialcheck import job as jobs
from lawlean.platform import config, view

BODY = {"법령": {"기본정보": {"법령ID": "000009", "법령명_한글": "가나법", "시행일자": "20260101"},
                "조문": {"조문단위": [
                    {"조문여부": "전문", "조문번호": "0", "조문내용": "제1장 총칙"},
                    {"조문여부": "조문", "조문번호": "1", "조문내용": "제1조 (목적) 이 법은 목적을 정한다. <개정 2020.1.1>"},
                    {"조문여부": "조문", "조문번호": "2", "조문가지번호": "2", "조문내용": "제2조의2 (정의)",
                     "항": [{"항번호": "①", "항내용": "①용어의 뜻은 다음과 같다.",
                             "호": [{"호번호": "1.", "호내용": "1. 가나 다라", "목": [{"목번호": "가.", "목내용": "가. 마바"}]},
                                    {"호번호": "2.", "호내용": "2. 사아"}]},
                            {"항번호": "②", "항내용": "②삭제"}]},
                    {"조문여부": "조문", "조문번호": "3", "조문내용": "제3조 (예)", "항": {"호": [{"호번호": "1.", "호내용": "1. 자차"}]}},
                ]}}}


def law(uid, mst, effective="2026-01-01"):
    return {"uid": uid, "law_id": uid[1:], "mst": mst, "title": "가나법", "title_norm": "가나법", "effective": effective}


def unit(uid, kind, text, title="", deleted=False):
    return {"uid": uid, "law_uid": uid.split(".")[0], "kind": kind, "text": text, "title": title, "deleted": deleted}


PINNED = [unit("L000009.A1", "article", "이 법은 목적을 정한다.", "목적"),
          unit("L000009.A2_2", "article", "", "정의"),
          unit("L000009.A2_2.P1", "paragraph", "용어의 뜻은 다음과 같다."),
          unit("L000009.A2_2.P1.I1", "item", "가나다라"),                 # layout only
          unit("L000009.A2_2.P1.I1.S1", "subitem", "마바"),
          unit("L000009.A2_2.P1.I2", "item", "사 아 자"),                 # text differs
          unit("L000009.A2_2.P2", "paragraph", "삭제", deleted=True),
          unit("L000009.A3", "article", "", "예"),
          unit("L000009.A3.I1", "item", "자차"),
          unit("L000009.A3.I9", "item", "only pinned"),
          unit("L000009.B1.A1", "article", "부칙")]


def lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def setup(tmp_path, mst=77):
    graph, cache = tmp_path / "graph", tmp_path / "cache"
    lines(graph / "laws.jsonl", [law("L000009", mst)])
    lines(graph / "units.jsonl", PINNED)
    (cache / "eflaw").mkdir(parents=True)
    (cache / "eflaw" / "77-20260101.json").write_text(json.dumps(BODY, ensure_ascii=False), encoding="utf-8")
    (cache / "eflaw" / "77-20250101.json").write_text("{}", encoding="utf-8")
    return graph, cache


def test_units_of_an_eflaw_body():
    got = {u["uid"]: u for u in eflaw.units("000009", BODY)}
    assert got["L000009.A1"]["text"] == "이 법은 목적을 정한다." and got["L000009.A1"]["title"] == "목적"
    assert got["L000009.A2_2.P1"]["text"] == "용어의 뜻은 다음과 같다."
    assert got["L000009.A2_2.P1.I1.S1"]["text"] == "마바" and got["L000009.A3.I1"]["text"] == "자차"
    assert got["L000009.A2_2.P2"]["deleted"] and len(got) == 9


def run(tmp_path, func, **kw):
    graph, cache = setup(tmp_path)
    with jobs.Job(tmp_path / "out", graph, cache, tmp_path / "data", settle=0, **kw) as job:
        func(job)
    doc = view.load(tmp_path / "out")
    assert doc and not view.validate(doc)
    return job, [json.loads(x) for x in (tmp_path / "out" / "rows.jsonl").read_text(encoding="utf-8").splitlines()]


def test_parse_vs_official_classes(tmp_path):
    job, rows = run(tmp_path, compare.parse_vs_official)
    cls = {r["uid"]: r["class"] for r in rows}
    assert cls == {"L000009.A2_2.P1.I1": "layout_only", "L000009.A2_2.P1.I2": "text_differs",
                   "L000009.A3.I9": "only_in_pinned"}
    assert job.counts["laws_compared"] == 1 and job.counts["units_same"] == 7
    assert (tmp_path / "out" / "parse_laws.jsonl").is_file() and (tmp_path / "out" / "lawgo_snapshot.jsonl").is_file()


def test_unit_hashes(tmp_path):
    job, rows = run(tmp_path, compare.unit_hashes, sample=1)
    assert {r["class"] for r in rows} == {"hash_differs", "only_in_pinned"}
    h = [json.loads(x) for x in (tmp_path / "out" / "unit_hashes.jsonl").read_text(encoding="utf-8").splitlines()]
    assert sum(1 for x in h if x["agree"]) == 7 and job.counts["hash_differ"] == 2
    assert (tmp_path / "out" / "sample.jsonl").is_file()


def test_other_effective_date_and_missing_body(tmp_path):
    graph, cache = setup(tmp_path)
    lines(graph / "laws.jsonl", [law("L000009", 77, "2025-06-01")])
    with jobs.Job(tmp_path / "o", graph, cache, tmp_path / "d", settle=0) as job:
        compare.parse_vs_official(job)
    assert job.counts["laws_other_effective_date"] == 1


def test_commands_and_pipeline(tmp_path, monkeypatch):
    steps = schema.PIPELINES["official"][1]
    for item in registry.ITEMS:
        cmd = schema.find(item.group, item.command)
        assert cmd.target == item.stage and item.stage in steps and cmd.summary_ko
    ws = tmp_path / "ws"
    (ws / "data").mkdir(parents=True)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(ws))
    monkeypatch.setenv("LAWLEAN_USER_CONFIG", str(tmp_path / "u.toml"))
    monkeypatch.setenv("LAWLEAN_SECRETS_FILE", str(tmp_path / "s.json"))
    for n in ("LAWLEAN_DATA", "LAWLEAN_OUT"):
        monkeypatch.delenv(n, raising=False)
    assert "eflaw" in pipeline.skip_reason(config.load(), "official_unit_hashes", {})
