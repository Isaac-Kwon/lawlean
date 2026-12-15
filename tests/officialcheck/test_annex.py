# SPDX-License-Identifier: Apache-2.0
"""F1 annex references against tiny official lists."""
import fixtures as fx
from run import analyse, rows

from lawlean.officialcheck import annex


def test_numbers():
    assert annex.number_of("000302") == (3, 2) and annex.number_of("") is None


def test_annex_refs(tmp_path):
    graph, cache, data = tmp_path / "graph", tmp_path / "cache", tmp_path / "data"
    fx.annex_workspace(graph, cache, data)
    job, dest = analyse(annex.annex_refs, tmp_path, graph, cache, data=data)
    got = {(r["uid"], r["surface"], r["class"], r["target"], r["list_version"]) for r in rows(dest)}
    assert got == {("L000001.A1", "별표 2", "deleted_annex", "L000001", "same"),
                   ("L000001.A1", "별표 3", "missing_number", "L000001", "same"),
                   ("L000001.A1", "별표 1의2", "missing_branch", "L000001", "same"),
                   ("L000002.A1", "별표 4", "missing_number", "L000001", "same"),
                   ("O9.A1", "별표 2", "missing_number", "O9", "same")}
    assert [(r["uid"], r["class"]) for r in rows(dest, "unchecked.jsonl")] == [("L000002.A1", "target_unresolved")]
    # found: 별표 1 and 별지 1 of the act, the decree's own 별표 1 (another version) and the act's 별표 1 from the ordinance
    assert job.counts["found"] == 4 and job.counts["by_corpus"]["admrule.corpus_not_given"] == 1


def test_ordinance_titles():
    t, f = annex.TABLE, annex.FORM

    def listed(*titles):
        lists = annex.Lists()
        for i, title in enumerate(titles, 1):
            lists.add_titled("O1", "1", {"별표번호": f"{i:04d}00", "별표종류": "서식", "별표명": title})
        return lists.of("O1", "1")[0]

    full = listed("[별표 1의2] 요금", "(별지 제3호서식) 대장", "별지 제5호~제7호서식", "[별표 4] 삭제 <2001.2.3.>",
                  "서식9 계약서")
    assert [annex.classify(full, *ref) for ref in ((t, 1, 2), (f, 3, 0), (f, 6, 0), (f, 9, 0), (t, 4, 0))] == \
        ["found"] * 4 + ["deleted_annex"]
    assert annex.classify(full, f, 1, 2) == "listed_as_other_kind" and annex.classify(full, t, 8, 0) == "missing_number"
    # a title without a number may be any number of its kind: nothing of that kind is then a candidate
    open_table = listed("[별표] 요금표", "[별지 제1호서식] 신청서")
    assert annex.classify(open_table, t, 1, 0) == "only_unnumbered_annex"
    assert annex.classify(open_table, f, 2, 0) == "missing_number"
    unlabelled = listed("[별지 제1호서식] 신청서", "물품 조서")
    assert annex.classify(unlabelled, f, 1, 0) == "found"
    assert annex.classify(unlabelled, f, 2, 0) == "list_not_numbered"
    assert annex.classify(unlabelled, t, 1, 0) in annex.UNCHECKED

    ranged = listed("별지 제1호서식- 제4호서식", "별표1-3")
    assert {annex.classify(ranged, f, 4, 0), annex.classify(ranged, t, 2, 0)} == {"found"}
    others = listed("[별지 제1호서식외]")
    assert annex.classify(others, f, 9, 0) == "list_not_numbered"
    assert annex.classify(listed("[별표 1 가 기준] 외"), t, 3, 0) == "list_not_numbered"


def test_qualifiers():
    laws = {u: d for u, d in ((fx.ACT, fx.law(fx.ACT, "가나다에 관한 법률")),
                              (fx.DECREE, fx.law(fx.DECREE, "가나다에 관한 법률 시행령", "대통령령", fx.ACT)))}
    t = annex.Targets(laws)

    def told(text, own=fx.DECREE):
        return [(x[0], x[4], x[6]) for x in annex.references(text, t, own, True)]

    assert told("시험령 별표 1, 별표 5의 직렬") == [("별표 1", None, None), ("별표 5", None, None)]
    assert told("「가나다에 관한 법률」 제52조부터 제55조까지 및 별표 10를 준용한다.") == [("별표 10", fx.ACT, None)]
    assert told("법 제3조에 따른 별지 제5호서식") == [("별지 제5호", fx.DECREE, fx.ACT)]
    assert told("이 영 별표 1과 법 별표 2") == [("별표 1", fx.DECREE, None), ("별표 2", fx.ACT, None)]
    assert told("영“별표 1의2” 제2호") == [("별표 1의2", fx.DECREE, None)]


def test_same_law_names_the_nearest_statute_not_an_earlier_one():
    """F1 fix: in a long rule text `같은 법` follows the statute named closest before it, never an older one."""
    other = "L000009"
    laws = {fx.ACT: fx.law(fx.ACT, "가나다에 관한 법률"), other: fx.law(other, "중소기업기본법"),
            fx.DECREE: fx.law(fx.DECREE, "가나다에 관한 법률 시행령", "대통령령", fx.ACT)}
    t = annex.Targets(laws)

    def told(text):
        return [(x[0], x[4], x[5]) for x in annex.references(text, t, "R1", False)]

    assert told("「가나다에 관한 법률」 제2조 및 같은 법 시행령 별표 3") == [("별표 3", fx.DECREE, "same")]
    # a bare statute is the nearest one: it is followed when it is a known title, otherwise the target stays open
    assert told("「가나다에 관한 법률」 제1조.\n중소기업기본법 제2조 및 같은 법 시행령[별표 3]") == [("별표 3", None, "same")]
    assert told("「가나다에 관한 법률」 제1조.\n중소기업기본법 제2조 및 같은 법[별표 3]") == [("별표 3", other, "same")]
    # too far away to be the one meant
    assert told("「가나다에 관한 법률」 제1조." + "가" * 600 + " 같은 법 별표 3") == [("별표 3", None, "same")]
    # a list continues the target only while nothing else is named in between
    assert told("「가나다에 관한 법률」 별표 1 (「중소기업기본법」 제3조) 별표 2")[1][1] != fx.ACT
