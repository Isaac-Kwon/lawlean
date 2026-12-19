# SPDX-License-Identifier: Apache-2.0
"""LG9: A5 (local coverage) and H1 (ordinance reasons) on hand-made caches with the field formats of real answers."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from lawlean.cli import schema
from lawlean.official_net import registry
from lawlean.official_net.ordinance_reasons import classify, flat, load_rules
from lawlean.platform import view
from test_official_net import law, lines, put, rows_of, script  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
IDS = ("official_local_coverage", "official_ordinance_reasons")


def rec(kind, title, serial):
    return {"위임구분": kind, "위임자치법규제목": title, "위임자치법규일련번호": str(serial)}


def lsdel(title, **by_article):
    return {"법령": {"법령정보": {"법령명": title}, "위임조문정보": [
        {"조정보": {"조문번호": art}, "위임정보": recs} for art, recs in by_article.items()]}}


def ordin_body(serial, oid, name, gov, reason, date="20230101", kind="일부개정"):
    doc = {"자치법규ID": oid, "자치법규명": name, "자치법규일련번호": serial, "지자체기관명": gov, "공포일자": date,
           "제개정정보": kind}
    svc = {"자치법규기본정보": doc, "조문": {"조": []}}
    if reason is not None:
        svc["제개정이유"] = {"제개정이유내용": reason}
    return {"LawService": svc}


@pytest.fixture
def lg9(tmp_path):
    cache, graph = tmp_path / "cache", tmp_path / "graph"
    lines(graph / "laws.jsonl", [law(1, "시험 법", 11), law(2, "다른 법", 22)])
    govs = ["갑도 가시", "갑도 나시", "을시", "병군"]                         # the last two are of the upper and basic level
    put(cache / "ordinList" / "all.json", {"OrdinSearch": {"law": [
        {"자치법규ID": str(100 + i), "자치법규일련번호": str(900 + i), "자치법규명": f"{g} 조례", "지자체기관명": g, "자치법규종류": "조례"}
        for i, g in enumerate(govs)]}})
    put(cache / "lsDelegated" / "L000001-11.json", lsdel(
        "시험 법", **{"2": [rec("위임자치법규", "시험 조례", 5)], "3": [rec("위임자치법규", "시험 조례", 5)],
                    "4": [rec("위임자치법규", "시험 조례", 5)], "5": [rec("시행령", "시험 법 시행령", 6)]}))
    link = lambda art, oid, oart="제1조": {"법령ID": "000001", "법령조번호": art, "자치법규ID": str(oid),   # noqa: E731
                                           "자치법규조번호": oart, "법령명한글": "시험 법", "자치법규명": f"조례 {oid}"}
    # article 2: all four governments (wide); 3: one (thin); 4: none; 6: linked but not listed as delegating
    put(cache / "lnkLsOrdJo" / "all.json", {"lnkOrdJoSearch": {"law": [
        link("제2조", 100), link("제2조", 101), link("제2조", 102), link("제2조", 103), link("제3조", 100),
        link("제3조", 100, "제2조"), link("제6조", 101), link("제2조", 999)]}})
    put(cache / "ordin" / "00" / "900.json", ordin_body(
        "900", "100", "갑도 가시 시험 조례", govs[0],
        "다량배출사업자의 신고 등의 절차가 상위법인 폐기물관리법과 모순되어 개선하려는 것임"))
    put(cache / "ordin" / "00" / "901.json", ordin_body(
        "901", "101", "갑도 나시 시험 조례", govs[1], [["1. 개정이유", "  「시험 법」에 따라 위임된 사항을 규정하고자 함"]], kind="제정"))
    put(cache / "ordin" / "01" / "902.json", ordin_body("902", "102", "을시 청년 지원 조례", govs[2],
                                                        "청년의 생활 안정과 지역 활성화를 위하여 지원하고자 함"))
    put(cache / "ordin" / "01" / "903.json", ordin_body("903", "103", "병군 조례", govs[3], None))
    put(cache / "ordin" / "01" / "904.json", ordin_body("904", "104", "정 조례", govs[3], "그냥 바꾼다", "20240101"))
    return tmp_path


def run(world, name, *extra):
    dest = world / "out" / name
    code = script(f"official_{name}").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                            "--dest", str(dest), "--plain", *extra])
    assert code == 0
    doc = view.load(dest)
    assert doc["title_ko"] and not view.validate(doc) and (dest / "README.md").is_file() and rows_of(dest / "snapshot.jsonl")
    assert all(c.get("title_ko") for v in doc["views"] if v["kind"] == "table" for c in v["columns"])
    return rows_of(dest / "rows.jsonl"), json.loads((dest / "summary.json").read_text(encoding="utf-8")), dest


def test_local_coverage(lg9, isolated_config):
    rows, summary, dest = run(lg9, "local_coverage", "--sample", "2")
    got = {r["uid"]: (r["class"], r["governments_linked"]) for r in rows}
    assert got["L000001.A2"] == ("wide", 4) and got["L000001.A3"] == ("partial", 1)
    assert got["L000001.A4"] == ("no_linked_government", 0)
    assert got["L000001.A6"][0] == "linked_not_listed_as_delegating" and "L000001.A5" not in got
    assert summary["coverage"]["governments_listed"] == 4 and summary["coverage"]["complete"] is False
    assert summary["coverage"]["linked_ordinances_not_in_list"] == 1 and len(rows_of(dest / "sample.jsonl")) == 2
    assert {(r["uid"], r["government"]) for r in rows_of(dest / "matrix.jsonl")} >= {("L000001.A2", "을시")}
    assert rows_of(dest / "missing.jsonl") == []          # the wide article is linked everywhere
    top = rows_of(dest / "governments.jsonl")[0]
    assert top["government"] == "갑도 가시" and top["delegating_articles_linked"] == 2
    assert "not claimed" in (dest / "README.md").read_text(encoding="utf-8")


def test_local_coverage_laws_filter(lg9, isolated_config):
    rows, _, _ = run(lg9, "local_coverage", "--laws", "다른 법")
    assert rows == []


def test_ordinance_reasons(lg9, isolated_config):
    rows, summary, dest = run(lg9, "ordinance_reasons")
    got = {r["serial"]: r["class"] for r in rows}
    assert got == {"900": "follows_statute", "901": "statute_basis", "902": "own_policy", "904": "unclassified"}
    assert summary["coverage"]["bodies_read"] == 5 and summary["coverage"]["bodies_with_reason"] == 4
    assert summary["coverage"]["ordinances_listed"] == 4 and summary["coverage"]["complete"] is False
    assert len(summary["rules_sha256"]) == 64 and summary["classes"]["follows_statute"] == 1
    assert rows_of(dest / "rules.jsonl")[0]["id"] == "UPPER_LAW" and rows_of(dest / "governments.jsonl")
    assert any(x["class"] == "no_reason" for x in rows_of(dest / "steps" / "corpus.jsonl"))
    assert "partial" in (dest / "README.md").read_text(encoding="utf-8")


def test_ordinance_reasons_laws_filter(lg9, isolated_config):
    rows, _, _ = run(lg9, "ordinance_reasons", "--laws", "시험 법")
    assert [r["serial"] for r in rows] == ["901"]


def test_rule_table_is_pinned_with_sources_and_examples():
    rules = load_rules()
    assert len(rules) >= 6 and len({r["id"] for r in rules}) == len(rules)
    for r in rules:
        assert r["source"] and r["example"] and r["class"], r["id"]
        assert classify(r["example"], rules)[1], f"{r['id']}: its own example matches no rule"     # examples are matched
    assert classify("", rules) == ("no_reason", []) and flat([["가", "나"], "다"]) == "가 나 다"


def test_missing_data_message(tmp_path, isolated_config, capsys):
    (tmp_path / "graph").mkdir()
    lines(tmp_path / "graph" / "laws.jsonl", [law(1, "시험 법", 11)])
    for name in ("local_coverage", "ordinance_reasons"):
        code = script(f"official_{name}").main(["--units", str(tmp_path / "graph"), "--cache", str(tmp_path / "none"),
                                                "--dest", str(tmp_path / "o"), "--plain"])
        assert code == 2 and "missing data" in capsys.readouterr().err


def test_commands_and_pipeline():
    steps = schema.PIPELINES["official"][1]
    for sid in IDS:
        group, name = registry.STAGE_COMMANDS[sid]
        cmd = schema.find(group, name)
        assert cmd.summary_ko and cmd.description_ko and sid in steps
        out = subprocess.run([sys.executable, "-m", "lawlean.cli", group, name, "--help"], cwd=ROOT, capture_output=True,
                             text=True, encoding="utf-8", env={**__import__("os").environ, "PYTHONUTF8": "1"})
        assert out.returncode == 0 and "--laws" in out.stdout and "--sample" in out.stdout and "--snapshot" in out.stdout


def test_pipeline_skips_without_data(tmp_path):
    class Cfg:
        data = tmp_path
    for sid in IDS:
        assert "not collected" in registry.skip_reason(Cfg, sid, {})


def test_reason_classes_follow_the_cited_basis():
    """Real reason shapes: the class depends on whether the cited basis is a statute or an ordinance."""
    rules = load_rules()
    cases = {
        # cites only ordinances: not follows_statute
        "[일괄개정] 1. 개정이유 ○ 서울특별시 「각종 위원회의 설치ㆍ운영에 관한 조례」 개정에 따라 위원회 조항을 정비": "follows_other_ordinance",
        # "법 개정에 따라" without 됨 was left statute_basis / unclassified
        "「국민체육진흥법」개정에 따라 우리 구 체육진흥협의회 조직 운영에 관련 규정을 반영하고 조례를 정비하고자 함": "follows_statute",
        "「공유재산 및 물품관리법」 및 「공유재산 및 물품관리법 시행령」(시행 2022. 4. 21.) 일부개정에 따라 개정 내용 반영": "follows_statute",
        # a statute as basis without a change
        "「서예진흥에 관한 법률」에 따라 서예진흥에 필요한 사항을 규정하고자 함": "statute_basis",
        # an ordinance as basis without a change
        "「세종특별자치시 청년기본 조례」에 따라 고립청년 지원에 필요한 사항을 규정하고자 함": "ordinance_basis",
    }
    for text, want in cases.items():
        assert classify(text, rules)[0] == want, text
    assert classify("", rules)[0] == "no_reason"
    assert classify("노후 건축물 정비 &#8231; 지원", rules)[0] == "own_policy"
    from lawlean.official_net.ordinance_reasons import basis_of
    assert basis_of(["지방자치법", "서울특별시 조례"]) == "both" and basis_of(["알기 쉬운 법령 정비기준"]) == "none"


def test_local_coverage_single_government_law(lg9, isolated_config):
    """A law whose links all go to one government is not 'thin' (the share of all governments does not apply)."""
    cache = lg9 / "cache"
    put(cache / "lsDelegated" / "L000002-22.json", lsdel("다른 법", **{"2": [rec("위임자치법규", "다른 조례", 7)]}))
    put(cache / "lnkLsOrdJo" / "all2.json", {"lnkOrdJoSearch": {"law": [
        {"법령ID": "000002", "법령조번호": "제2조", "자치법규ID": "100", "자치법규조번호": "제1조", "법령명한글": "다른 법", "자치법규명": "조례 100"}]}})
    rows, summary, _ = run(lg9, "local_coverage")
    got = {r["uid"]: r for r in rows}
    assert got["L000002.A2"]["class"] == "single_government" and got["L000002.A2"]["single_government"] is True
    assert got["L000001.A3"]["class"] != "single_government" and got["L000001.A3"]["law_governments"] == 4
    assert summary["counts"]["articles_with_links_not_delegating"] == 1          # explains articles_with_links > delegating_articles


def test_lineage_in_summary(lg9, isolated_config):
    _, summary, dest = run(lg9, "ordinance_reasons", "--sample", "1")
    lin = summary["lineage"]
    assert lin["collection"]["name"] == "cache" and lin["collection"]["files_read"] >= 5
    assert "ordin" in lin["collection"]["targets"] and len(lin["collection"]["index_sha256"]) == 64
    assert lin["corpora"] == {} and lin["params"].get("sample") == 1 and "cache" not in lin["params"]
    _, summary, _ = run(lg9, "hierarchy") if False else run(lg9, "local_coverage")
    assert list(summary["lineage"]["corpora"]) == ["legalize-kr"] and summary["lineage"]["corpora"]["legalize-kr"]["commit"]
    assert len(summary["lineage"]["graph_laws_sha256"]) == 64
