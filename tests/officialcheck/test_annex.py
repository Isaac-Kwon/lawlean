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
