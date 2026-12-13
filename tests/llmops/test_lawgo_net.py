# SPDX-License-Identifier: Apache-2.0
"""Full-corpus collection, the API-only network and its reconciliation, on hand-made responses. No network."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llmops import lawgo, lawgo_net  # noqa: E402

KEY = "secret-oc"


def law(n, title, kind):
    return {"uid": f"L00000{n}", "law_id": f"00000{n}", "mst": 10 + n, "title": title, "kind": kind}


LAWS = [law(1, "시험법", "법률"), law(2, "시험법 시행령", "대통령령"), law(3, "다른 법", "법률"),
        law(4, "옛 법", "법률")]


def answer(url: str) -> dict:
    q = dict(x.split("=", 1) for x in url.split("?")[1].split("&"))
    target, mst = q["target"], q.get("MST")
    if target == "law":
        rows = [{"법령ID": str(n), "법령명한글": t, "법령일련번호": str(m), "법령구분명": "법률"}
                for n, t, m in ((1, "시험법", 11), (2, "시험법 시행령", 12), (3, "다른 법률", 99), (5, "새 법", 15))]
        return {"LawSearch": {"totalCnt": "101", "law": rows if q["page"] == "1" else []}}
    if target == "lsDelegated" and mst == "11":
        return {"lsDelegated": {"법령": {"법령ID": "1", "법령명": "시험법", "위임조문정보": [
            {"조정보": {"조문번호": "2"}, "위임정보": [
                {"위임구분": "시행령", "위임법령일련번호": "12", "위임법령제목": "시험법 시행령",
                 "위임법령조문정보": [{"위임법령조문번호": "3", "조항호목": "제2조제1항", "링크텍스트": "대통령령"}]},
                {"위임구분": "인용법령", "위임법령제목": "다른 법률", "위임법령조문번호": "7"}]}]}}}
    if target == "thdCmp" and mst == "11" and q["knd"] == "2":
        return {"ThdCmp": {"기본정보": {"법령ID": "1", "시행령ID": "2", "시행령명": "시험법 시행령"},
                           "위임조문삼단비교": {"법률조문": [
                               {"조번호": "0002", "조가지번호": "00", "시행령조문": {"조번호": "0003"}}]}}}
    if target == "lsStmd" and mst == "11":
        return {"법령체계도": {"기본정보": {"법령ID": "1"}, "상하위법": {"법률": {
            "기본정보": {"법령ID": "1", "법령명": "시험법"},
            "시행령": [{"기본정보": {"법령ID": "2", "법령명": "시험법 시행령"}}]}}}}
    if target == "lsRlt" and q["ID"] == "000001":
        return {"lsRltSearch": {"기준법령ID": "1", "관련법령": [{"관련법령ID": "3", "법령간관계": "준용"}]}}
    if target == "licbyl":
        return {"licBylSearch": {"totalCnt": "0"}}
    return {"Law": "일치하는 법령이 없습니다. 법령명을 확인하여 주십시오."}


def get(url):
    assert f"OC={KEY}" in url
    return json.dumps(answer(url), ensure_ascii=False)


def units(tmp_path) -> Path:
    d = tmp_path / "graph"
    d.mkdir(exist_ok=True)
    (d / "laws.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in LAWS), encoding="utf-8")
    edges = [{"src": "L000001.A2.P1", "kind": "delegation", "to": "대통령령", "dst_law": "L000002"},
             {"src": "L000001.A2", "kind": "ref", "dst": "L000003.A8", "start": 0},
             {"src": "L000001.A9", "kind": "ref", "dst": "L000003"},
             {"src": "L000004.A1", "kind": "ref", "dst": "L000003"}]
    (d / "edges.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in edges), encoding="utf-8")
    (d / "law_edges.csv").write_text(
        "source,target,type,weight\nL000002,L000001,subordinate_of,1\nL000001,L000003,ref,2\n", encoding="utf-8")
    return d


def client(tmp_path, fetch=get):
    return lawgo.Client(KEY, tmp_path / "cache", get=fetch, sleep=lambda s: None)


def jobs():
    return lawgo.plan({x["uid"]: x for x in LAWS}, list(lawgo.COLLECT))


def test_dry_run_counts_requests(tmp_path, capsys):
    argv = ["collect", "--units", str(units(tmp_path)), "--cache", str(tmp_path / "cache"), "--dry-run",
            "--gap", "2", "--latency", "0", "--daily-limit", "10"]
    assert lawgo.main(argv) == 0
    text = capsys.readouterr().out
    got = json.loads(text)
    assert got["requests_left"] == 1 + 4 * 4 + 3 * 2 and got["by_target"]["thdCmpCite"] == 3
    assert got["days"] == 3 and "OC=" not in text and not (tmp_path / "cache").exists()


def test_collect_resumes_within_the_daily_limit(tmp_path):
    total = 2 + 4 * 4 + 3 * 2  # two pages of the law list
    said = []
    first = lawgo.collect(client(tmp_path), jobs(), daily=5, say=said.append)
    assert first["fetched"] == 5 and "daily limit" in first["stopped"]
    again = lawgo.collect(client(tmp_path), jobs(), daily=5, say=said.append)
    assert again["fetched"] == 0 and again["today"] == 5
    rest = lawgo.collect(client(tmp_path), jobs(), limit=4, say=said.append)
    assert rest["fetched"] == 4 and "--limit" in rest["stopped"]
    done = lawgo.collect(client(tmp_path), jobs(), say=said.append)
    assert done["fetched"] == total - 9 and not done["stopped"] and not done["failed"]
    assert lawgo.estimate(jobs(), tmp_path / "cache", 4, 1, 0, 0)["requests_left"] == 0
    assert not any(KEY in p.read_text(encoding="utf-8") for p in (tmp_path / "cache").rglob("*.json"))
    assert KEY not in "".join(said)


def test_collect_stops_after_repeated_failures(tmp_path):
    def boom(url):
        raise OSError(f"cannot open {url}")

    said = []
    r = lawgo.collect(client(tmp_path, boom), jobs(), say=said.append)
    assert r["failed"] == lawgo.MAX_FAILURES and "in a row" in r["stopped"]
    assert KEY not in "".join(said) + (tmp_path / "cache" / "failed.json").read_text(encoding="utf-8")


def test_network_and_reconcile(tmp_path, capsys):
    graph = units(tmp_path)
    lawgo.collect(client(tmp_path), jobs(), say=lambda s: None)
    common = ["--cache", str(tmp_path / "cache"), "--runs", str(tmp_path / "runs")]
    capsys.readouterr()
    assert lawgo.main(["build", *common]) == 0
    net = Path(json.loads(capsys.readouterr().out)["run"])
    edges = {(e["type"], e["source"], e["src"], e["src_article"], e["dst"], e["dst_article"])
             for e in lawgo.jsonl(net / "edges.jsonl")}
    assert edges == {
        ("delegation", "lsDelegated", "L000001", "2", "L000002", "3"),
        ("citation", "lsDelegated", "L000001", "2", "L000003", "7"),
        ("delegation", "thdCmpDeleg", "L000001", "2", "L000002", "3"),
        ("hierarchy", "lsStmd", "L000001", "", "L000002", ""),
        ("related:준용", "lsRlt", "L000001", "", "L000003", ""),
    }
    assert lawgo.main(["reconcile", "--graph", str(graph), *common]) == 0
    rd = Path(json.loads(capsys.readouterr().out)["run"])
    counts = json.loads((rd / "counts.json").read_text(encoding="utf-8"))
    assert counts["laws"] == {"both": 3, "api_only": 1, "graph_only": 1, "name_differs": 1, "version_differs": 1}
    n = {(c["type"], c["level"], c["status"]): c["n"] for c in counts["links"]}
    assert n == {
        ("citation", "law", "both"): 1, ("citation", "law", "graph_only"): 1,
        ("citation", "article", "both"): 1, ("citation", "article", "graph_only"): 2,
        ("citation", "article_pair", "api_only"): 1, ("citation", "article_pair", "graph_only"): 1,
        ("delegation", "law", "both"): 1, ("delegation", "article", "both"): 1,
        ("delegation", "article_pair", "api_only"): 1,
        ("hierarchy", "law", "both"): 1, ("related", "law", "both"): 1, ("related", "law", "graph_only"): 1,
    }
    assert counts["target_articles"] == {"graph_delegations": 1, "same_unit": 1,
                                         "of_which_same_unit_single_article": 1}
    filled = list(lawgo.jsonl(rd / "target_articles.jsonl"))
    assert filled == [{"src": "L000001.A2.P1", "match": "unit", "targets": {"L000002": ["3"]}}]
    diff = list(lawgo.jsonl(rd / "edges_diff.jsonl"))
    pair = next(r for r in diff if r["type"] == "delegation" and r["level"] == "article_pair")
    assert pair["api_positions"] == [["L000001.A2.P1", "대통령령"]]
    report = (rd / "report.md").read_text(encoding="utf-8")
    assert "review candidates" in report and "다른 법" in report


def test_parallel_titles_and_nested_rules():
    """The layouts of live answers: parallel title lists over one article list, ranges, rules one level down."""
    doc = {"lsDelegated": {"법령": {"위임조문정보": [{"조정보": {"조문번호": "3", "조문가지번호": "2"}, "위임정보": [
        {"위임구분": ["인용법령", "인용법령"], "위임법령제목": ["가법", "가법 시행령"], "위임법령일련번호": ["1", "2"],
         "위임법령조문정보": [
             {"링크텍스트": "「가법」", "라인텍스트": "「가법」 제127조", "위임법령조문번호": "0"},
             {"링크텍스트": "제127조", "라인텍스트": "「가법」 제127조", "위임법령조문번호": "127"},
             {"링크텍스트": "「가법 시행령」", "라인텍스트": "「가법 시행령」", "위임법령조문번호": "0"},
             {"링크텍스트": "제2조부터", "위임법령조문번호": "2,3", "위임법령조문가지번호": "0,2"},
             {"링크텍스트": "「목록에 없는 법」", "위임법령조문번호": "0"},
             {"링크텍스트": "제9조", "위임법령조문번호": "9"}]},
        {"위임구분": "위임행정규칙", "위임행정규칙조문정보": [{"위임행정규칙제목": "시험 고시",
                                                            "위임행정규칙일련번호": "9"}]}]}]}}}
    got = {(x["article"], x["kind"], x["title"], x["type"], x["serial"], x["target_article"])
           for x in lawgo.delegated_links(doc)}
    assert got == {("3_2", "law", "가법", "인용법령", "1", "127"),
                   ("3_2", "law", "가법 시행령", "인용법령", "2", "2"),
                   ("3_2", "law", "가법 시행령", "인용법령", "2", "3_2"),
                   ("3_2", "admrule", "시험 고시", "위임행정규칙", "9", "")}


def test_short_words_name_the_parent_and_table_links_are_no_articles():
    doc = {"법령": {"법령정보": {"법령명": "가법 시행령"}, "위임조문정보": [{"조정보": {"조문번호": "4"}, "위임정보": {
        "위임구분": ["인용법령", "인용법령"], "위임법령제목": ["가법", "나법"], "위임법령조문정보": [
            {"링크텍스트": "법", "라인텍스트": "법 제5조", "위임법령조문번호": "0"},
            {"링크텍스트": "제5조", "라인텍스트": "법 제5조", "위임법령조문번호": "5"},
            {"링크텍스트": "별표 3", "라인텍스트": "별표 3", "위임법령조문번호": "3"},
            {"링크텍스트": "「나법」", "라인텍스트": "「나법」", "위임법령조문번호": "0"}]}}]}}
    got = {(x["title"], x["target_article"]) for x in lawgo.delegated_links(doc)}
    assert got == {("가법", "5"), ("나법", "")}


def test_position_becomes_a_unit_id():
    assert lawgo_net.unit_id("L011357", "제2조의2제3항제1호의2다목") == "L011357.A2_2.P3.I1_2.S3"
    assert lawgo_net.unit_id("L011357", "제2조제1호") == "L011357.A2.I1"
    assert lawgo_net.unit_id("L011357", "제6조제2항제3호거목") == "L011357.A6.P2.I3"
    assert lawgo_net.unit_id("L011357", "") == ""


def test_three_way_delegation_names_the_lower_law_only():
    from lawlean.llmops import lawgo_net
    net = lawgo_net.Network()
    net.by_title[lawgo_net.lawgo.norm_title("시험법 시행령")] = "L000002"
    doc = {"T": {"위임조문삼단비교": {"법률조문": [
        {"조번호": "0002", "조가지번호": "00",
         "시행령조문": {"법령명": "시험법 시행령", "조번호": "0003", "조가지번호": "00"}}]}}}
    lawgo_net.from_three_way(net, "L000001", doc, "thdCmpDeleg")
    assert [(e["type"], e["src_article"], e["dst"], e["dst_article"]) for e in net.edges.values()] == [
        ("delegation", "2", "L000002", "3")]


def test_serial_number_picks_the_law_and_the_newest_of_a_shared_title():
    from lawlean.llmops import lawgo_net
    net = lawgo_net.Network()
    title = lawgo_net.lawgo.norm_title("시험법 시행규칙")
    net.titled[title] = {"L000006", "L000007"}
    net.by_title[title] = "L000006"                      # the old law was read first
    net.version("L000006", 100)
    net.version("L000007", 900)
    assert net.law_by_name("시험법 시행규칙", "100") == "L000006"
    assert net.law_by_name("시험법 시행규칙", "555") == "L000007"    # unknown serial: the newest of the title


def test_every_delegation_edge_is_counted_once(tmp_path):
    from lawlean.llmops import lawgo_net
    edges = [{"src": "L000001.A1", "kind": "delegation", "to": to, **more} for to, more in (
        ("대통령령", {"dst_law": "L000002"}), ("대통령령", {}), ("조례", {}), ("취업규칙", {}), ("정관", {}),
        ("국회규칙", {}))]
    edges.append({"src": "L000009.A1", "kind": "delegation", "to": "대통령령"})
    (tmp_path / "edges.jsonl").write_text("".join(json.dumps(e) + "\n" for e in edges), encoding="utf-8")
    _, count = lawgo_net.graph_targets([], tmp_path, {"lsDelegated": ["L000001"]})
    assert sum(count[k] for k in lawgo_net.TARGET_ROWS) == count["graph_delegations"] == len(edges)
    assert count["not_compared_rule"] == 1 and count["no_target_law"] == 2


def test_only_statute_rules_are_laws():
    assert lawgo.delegation_class("대법원규칙") == lawgo.delegation_class("총리령") == "law"
    assert lawgo.delegation_class("취업규칙") == lawgo.delegation_class("위원회규칙") == "rule"
    assert lawgo.delegation_class("교육규칙") == "ordinance"
