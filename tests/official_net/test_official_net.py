# SPDX-License-Identifier: Apache-2.0
"""The LG2 analyses on a hand-made cache and hand-made corpus tables. No network, no real answers."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.cli import schema  # noqa: E402
from lawlean.official_net import registry, versions  # noqa: E402
from lawlean.platform import config, executor, pins, view  # noqa: E402


def script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def put(path: Path, doc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def lines(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def rows_of(path: Path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def law(n, title, mst, promulgated="2020-01-01", kind="법률"):
    return {"uid": f"L00000{n}", "law_id": f"00000{n}", "mst": mst, "title": title, "kind": kind,
            "promulgated": promulgated, "effective": promulgated, "ministries": ["갑부"]}


PIN = [law(1, "시험 특별법", 11), law(2, "시험 일반법", 22), law(3, "옛 법", 33, "2010-01-01"),
       law(4, "지운 법", 44), law(5, "갑 시행령", 55, kind="대통령령")]


def ver(n, mst, date, kind="일부개정", code="현행", name="시험"):
    return {"법령ID": f"00000{n}", "법령일련번호": str(mst), "시행일자": date, "공포일자": date, "제개정구분명": kind,
            "현행연혁코드": code, "법령명한글": name}


def listed(n, name, mst, ministry):
    return {"법령ID": f"00000{n}", "법령명한글": name, "법령일련번호": str(mst), "소관부처명": ministry}


def rel(other, name, role):
    return {"관련법령ID": f"00000{other}", "관련법령명": name, "법령간관계": role}


@pytest.fixture
def world(tmp_path):
    cache, units = tmp_path / "cache", tmp_path / "graph"
    put(cache / "lawList" / "all.json", {"law": [listed(1, "시험 특별법", 11, "갑부"), listed(2, "시험 일반법", 22, "갑부"),
                                                  listed(5, "갑 시행령", 55, "갑부,을청"),
                                                  listed(6, "을 규칙", 66, "병부")]})
    put(cache / "eflawList" / "all.json", {"law": [
        ver(1, 11, "20200101"), ver(2, 22, "20200101"), ver(2, 21, "20190101", code="연혁"),
        ver(3, 32, "20100101", code="연혁", name="옛 법"), ver(3, 34, "20210301", "폐지", "연혁", "옛 법"),
        ver(4, 44, "20200101", code="연혁", name="지운 법")]})
    put(cache / "delHst" / "all-knd1.json", {"law": [{"일련번호": "44", "구분명": "법령", "삭제일자": "20250101"}]})
    put(cache / "delHst" / "all-knd2.json", {"law": [{"일련번호": "900", "구분명": "행정규칙", "삭제일자": "20240601"}]})
    put(cache / "admrulList" / "all.json", {"admrul": [
        {"행정규칙일련번호": "901", "행정규칙명": "정 고시", "소관부처명": "정부", "현행연혁구분": "현행"}]})
    put(cache / "lsDelegated" / "L000001-11.json", {"법령": {"법령정보": {"법령명": "시험 특별법"}, "위임조문정보": [
        {"조정보": {"조문번호": "2"}, "위임정보": [
            {"위임구분": "시행령", "위임법령일련번호": "55", "위임법령제목": "갑 시행령", "위임법령조문번호": "1", "조항호목": "제2조"},
            {"위임구분": "시행규칙", "위임법령일련번호": "66", "위임법령제목": "을 규칙", "위임법령조문번호": "1"},
            {"위임구분": "위임행정규칙", "위임행정규칙일련번호": "901", "위임행정규칙제목": "정 고시"},
            {"위임구분": "위임행정규칙", "위임행정규칙일련번호": "900", "위임행정규칙제목": "지운 고시",
             "위임법령조문정보": [{"조항호목": "제2조"}]},
            {"위임구분": "인용법령", "위임법령일련번호": "22", "위임법령제목": "시험 일반법"}]}]}})
    put(cache / "delHst" / "all-knd1-p2.json", {"law": [{"일련번호": "54", "구분명": "법령", "삭제일자": "20240101"}]})
    put(cache / "lsDelegated" / "L000002-22.json", {"법령": {"법령정보": {"법령명": "시험 일반법"}, "위임조문정보": [
        {"조정보": {"조문번호": "1"}, "위임정보": [
            {"위임구분": "인용법령", "위임법령일련번호": "54", "위임법령제목": "시험"}]}]}})
    put(cache / "lsRlt" / "L000001-11.json", {"관련법령": [rel(2, "시험 일반법", "1유형(일반법)"),
                                                           rel(5, "갑 시행령", "6유형(하위법)")]})
    put(cache / "lsRlt" / "L000002-22.json", {"관련법령": [rel(1, "시험 특별법", "2유형(특별법)"),
                                                           rel(9, "밖의 법", "3유형(기본법)")]})
    lines(units / "laws.jsonl", PIN)
    duty = "시험 사업자는 시험 결과를 관계 기관의 장에게 지체 없이 서면으로 알려야 하고 그 기록을 5년 동안 보존하여야 한다."

    def unit(uid, text, **kw):
        return {"uid": uid, "law_uid": uid.split(".")[0], "text": text, "deleted": False, "tags": [], **kw}

    lines(units / "units.jsonl", [
        unit("L000001.A2", "「시험 일반법」 제3조에도 불구하고 따로 정한다.", tags=["<개정 2022.2.2>"]),
        unit("L000001.A3", duty), unit("L000001.A4", "「옛 법」 제1조를 따른다.", tags=["<개정 2023.1.1>"]),
        unit("L000002.A1", "다른 법률에 특별한 규정이 있는 경우를 제외하고는 이 법에 따른다."), unit("L000002.A3", duty),
        unit("L000002.A5", "삭제 <2021.5.5>", deleted=True), unit("L000002.A6", "제5조를 따른다."),
    ])
    edges = [{"src": "L000001.A2", "kind": "ref", "dst": "L000002.A3", "surface": "「시험 일반법」 제3조"},
             {"src": "L000001.A4", "kind": "ref", "dst": "L000003.A1", "surface": "「옛 법」 제1조"},
             {"src": "L000002.A6", "kind": "ref", "dst": "L000002.A5", "surface": "제5조"}]
    lines(units / "edges.jsonl", edges)
    lines(units / "terms.jsonl", [{"law_uid": f"L00000{n}", "term": "사업자", "form": "main",
                                   "definition_text": f"\"사업자\"란 {what}"} for n, what in ((1, "갑"), (2, "을"))])
    (units / "law_edges.csv").write_text("source,target,type,weight\nL000001,L000002,ref,1\n", encoding="utf-8")
    (units / "unresolved_names.json").write_text(json.dumps([["옛 법", 4], ["모르는 법", 2]], ensure_ascii=False),
                                                 encoding="utf-8")
    lines(tmp_path / "batch.jsonl", [law(1, "시험 특별법", 11), law(2, "시험 일반법", 21, "2019-01-01"),
                                     law(3, "옛 법", 33, "2010-01-01"), law(4, "지운 법", 44)])
    return tmp_path


def analyse(world: Path, name: str, *extra):
    dest = world / "out" / name
    code = script(f"official_{name}").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                            "--dest", str(dest), "--plain", *extra])
    assert code == 0
    doc = view.load(dest)
    assert doc and doc["title_ko"] and {o["id"] for o in doc["outputs"]} >= {"rows"}
    assert all(c.get("title_ko") for v in doc["views"] if v["kind"] == "table" for c in v["columns"])
    assert (dest / "README.md").is_file() and rows_of(dest / "snapshot.jsonl")
    return rows_of(dest / "rows.jsonl"), json.loads((dest / "summary.json").read_text(encoding="utf-8")), dest


def test_batch_corpus(world, monkeypatch, isolated_config):
    rows, summary, _ = analyse(world, "batch_corpus", "--batch-laws", str(world / "batch.jsonl"))
    assert {r["law"]: r["class"] for r in rows} == {"L000002": "batch_older", "L000005": "not_in_batch_corpus"}
    assert rows[0]["batch_status"] == "연혁" and summary["counts"]["other_mst"] == 1


def test_repealed_and_deleted(world, isolated_config):
    rows, _, _ = analyse(world, "repealed")
    assert {r["law"]: r["class"] for r in rows} == {"L000003": "repealed", "L000004": "deleted_record"}
    assert rows[0]["last_effective"] == "20210301" and rows[1]["deleted_on"] == "20250101"


def test_deleted_refs(world, isolated_config):
    rows, summary, _ = analyse(world, "deleted_refs", "--graph", str(world / "graph"))
    got = {r["target_kind"]: (r["uid"], r["gone_on"], r["class"]) for r in rows}
    assert got["repealed_law"] == ("L000001.A4", "20210301", "valid_when_written")      # the law predates the repeal
    assert got["deleted_article"] == ("L000002.A6", "20210505", "valid_when_written")
    assert got["deleted_record"] == ("L000001.A2", "20240601", "valid_when_written")
    assert summary["counts"]["repealed_name_citations"] == 4
    assert summary["counts"]["superseded_records_left_out"] == 1                # "시험" is still a current title


def test_order_of_a_later_promulgated_law():
    units = {"L1.A1": {"tags": ["<개정 2022.3.3>"]}}
    later = {"promulgated": "2023-01-01"}
    assert versions.order(units, "L1.A1", later, "20210101") == "amended_since"
    assert versions.order(units, "L1.A1.P1", later, "20220601") == "valid_when_written"
    assert versions.order(units, "L1.A2", later, "20210101") == "order_unknown"


def test_cross_ministry(world, isolated_config):
    rows, summary, dest = analyse(world, "cross_ministry")
    assert {r["target_title"]: r["class"] for r in rows} == {"갑 시행령": "joint_overlap", "을 규칙": "cross",
                                                             "정 고시": "cross"}
    assert summary["counts"]["unknown_ministry"] == 1                       # the rule the list does not have
    assert rows_of(dest / "ministry_pairs.jsonl") and any(v["kind"] == "chart" for v in view.load(dest)["views"])


def test_relation_types(world, isolated_config):
    rows, summary, _ = analyse(world, "relation_types", "--graph", str(world / "graph"))
    got = {(r["law"], r["related"]): r["class"] for r in rows}
    assert got == {("L000001", "L000002"): "linked", ("L000001", "L000005"): "not_linked",
                   ("L000002", "L000001"): "linked", ("L000002", "L000009"): "not_in_corpus"}
    assert {s["relation"]: s["share_linked"] for s in summary["shares"]}["하위법"] == 0.0


def test_lex_specialis(world, isolated_config):
    rows, _, dest = analyse(world, "lex_specialis", "--graph", str(world / "graph"))
    pair = next(r for r in rows if r["family"] == "special_general")
    assert (pair["law"], pair["other"], pair["listed_by"], pair["class"]) == ("L000001", "L000002", 2, "text_supports")
    assert pair["override_uid"] == "L000001.A2" and pair["yield_clause_uid"] == "L000002.A1"
    assert pair["term_conflicts"] == 1 and pair["duplicate_duties"] == 1
    fact = next(f for f in rows_of(dest / "facts.jsonl") if f["family"] == "special_general")
    assert (fact["prevails"], fact["yields"], fact["status"]) == ("L000001", "L000002", "candidate")


def test_a_snapshot_limits_and_checks_what_is_read(world, isolated_config):
    _, first, dest = analyse(world, "repealed")
    put(world / "cache" / "eflawList" / "all-p2.json", {"law": [ver(3, 99, "20250101", "제정", name="옛 법")]})
    _, again, _ = analyse(world, "repealed", "--snapshot", str(dest))
    assert again["snapshot_sha256"] == first["snapshot_sha256"] and again["classes"] == first["classes"]
    put(world / "cache" / "delHst" / "all-knd1.json", {"law": []})
    _, changed, _ = analyse(world, "repealed", "--snapshot", str(dest))
    assert changed["cache_skipped"] == {"changed_since_snapshot": 1}


def test_missing_data_is_said_and_skips_the_pipeline_step(world, isolated_config, capsys):
    code = script("official_relation_types").main(["--units", str(world / "graph"), "--cache", str(world / "none"),
                                                   "--dest", str(world / "x"), "--plain"])
    assert code == 2 and "missing data" in capsys.readouterr().err
    assert "lsRlt" in registry.skip_reason(config.load(), "official_relation_types", {})
    assert registry.skip_reason(config.load(), "lawgo_build", {}) is None


def test_every_stage_has_a_command_and_is_in_the_official_pipeline():
    steps = schema.PIPELINES["official"][1]
    for sid, (group, name) in registry.STAGE_COMMANDS.items():
        cmd = schema.find(group, name)
        assert cmd.summary_ko and cmd.description_ko and sid in steps


def test_a_standalone_run_has_a_manifest(world, isolated_config):
    import io
    import contextlib
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert script("official_repealed").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                                 "--runs", str(world / "runs"), "--plain"]) == 0
    manifest = json.loads((Path(out.getvalue().strip()) / "manifest.json").read_text(encoding="utf-8"))
    assert {o["file"] for o in manifest["outputs"]} >= {"rows.jsonl", "view.json", "snapshot.jsonl"}


def test_the_stage_runs_on_the_platform(world, isolated_config, monkeypatch):
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]} for n in sorted(names)])
    ws = isolated_config
    d = ws / "data" / "legalize-kr" / "kr" / "시험법"
    d.mkdir(parents=True)
    (d / "법률.md").write_text("---\n제목: 시험법\n법령ID: '000001'\n법령MST: 11\n법령구분: 법률\n공포일자: 2020-01-01\n"
                               "시행일자: 2020-01-01\n상태: 시행\n---\n\n##### 제1조 (목적)\n\n이 법은 시험한다.\n",
                               encoding="utf-8")
    cache = ws / "data" / "collection" / "lawgo-api"
    for t in ("lawList", "eflawList", "delHst"):
        put(cache / t / "all.json", {"law": []})
    cfg = config.load()
    assert executor.execute(cfg, "01_enumerate").status == "succeeded"
    run = executor.execute(cfg, "official_repealed")
    assert run.status == "succeeded", run.m.get("error")
    assert view.load(run.dir)["stage"] == "official_repealed" and (run.dir / "steps" / "classify.jsonl").is_file()
    assert any(o["artifact"] == "official_repealed" for o in run.m["outputs"])


def test_reconcile_view_and_the_annex_list(world, isolated_config):
    """A1: the corpus-wide annex list gives table links, and the reconcile run describes itself."""
    from lawlean.llmops import lawgo_net
    cache, graph = world / "cache", world / "graph"
    put(cache / "licbyl" / "all.json", {"licbyl": [
        {"별표종류": "별표", "별표번호": "000403", "관련법령ID": "000001"},
        {"별표종류": "서식", "별표번호": "000100", "관련법령ID": "000001"}]})
    network = lawgo_net.build(cache, world / "runs", world / "net")
    tables = [e["dst"] for e in rows_of(network / "edges.jsonl") if e["type"] == "table"]
    assert tables == ["table:L000001#4"] and "L000002" in json.loads((network / "covered.json").read_text())["licbyl"]
    assert any(r["path"] == "licbyl/all.json" for r in rows_of(network / "snapshot.jsonl"))
    work = world / "work"
    lawgo_net.reconcile(network, graph, graph, world / "runs", to=work / "reconcile", view_path=work / "view.json")
    doc = view.load(work)
    assert doc["outputs"][0]["path"] == "reconcile/rows.jsonl" and "graph" in doc["summary"]
    rows = rows_of(work / "reconcile" / "rows.jsonl")
    assert {"law": "L000001", "type": "table", "class": "api_only", "target": "4"}.items() <= next(
        r for r in rows if r["type"] == "table").items()
    assert {r["class"] for r in rows} <= {"api_only", "graph_only"}
