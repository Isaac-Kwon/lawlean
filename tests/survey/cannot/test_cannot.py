# SPDX-License-Identifier: Apache-2.0
"""HS1: extraction of "<verb> 수 없다" forms on short excerpts of the pinned text (민법, 상법 and decree/rule style wording)."""
from lawlean.survey.cannot import extract, groups, run


def one(text: str) -> dict:
    hs = list(extract.hits_in_unit(text))
    assert len(hs) == 1, hs
    return hs[0]


def test_lform_stems():
    assert extract.lform("할") == "하"
    assert extract.lform("대항할") == "대항하"
    assert extract.lform("받을") == "받"
    assert extract.lform("될") == "되"
    assert extract.lform("알") == "알"
    assert extract.lform("그") is None
    assert extract.lemma_of("대항하") == ("대항하다", "대항", "하다")
    assert extract.lemma_of("되") == ("되다", "", "되다")


def test_claim_against_third_party():
    h = one("등기하지 아니하면 제3자에게 대항할 수 없다.")
    assert h["attached"] == "대항하다" and h["role"] == "assertion" and h["form"] == "없다"
    assert groups.stem_class(h["attached"], h["noun"], h["double_negation"]) == "claim_defence"


def test_object_subject_condition():
    h = one("채무자는 변제기에 이르기 전에는 채권자의 동의 없이 그 채권을 양도할 수 없다.")
    assert h["subject"] == "채무자는" and h["object"] == "채권을" and h["attached"] == "양도하다"
    h = one("제1항의 경우에는 법인은 이사를 겸할 수 없다.")
    assert h["condition"] == "제1항의 경우에는"


def test_proviso_and_junyong():
    hs = list(extract.hits_in_unit("누구든지 이를 할 수 없다. 다만, 대통령령으로 정하는 경우에는 이를 준용하여 취임할 수 없다."))
    assert not hs[0]["proviso"] and not hs[0]["junyong"]
    h = hs[1]
    assert h["attached"] == "취임하다" and h["proviso"] and h["junyong"]


def test_forms_and_roles():
    assert one("직무를 수행할 수 없는 경우")["role"] == "modifier"
    assert one("직무를 수행할 수 없을 때")["form"] == "없을"
    assert one("이를 알 수 없도록 한다.")["role"] == "result"
    assert one("그 사실을 알 수 없으며 이의하지 아니한다.")["attached"] == "알다"
    assert one("보수를 받을 수 없고 해임된다.")["attached"] == "받다"
    assert one("보수를 받을 수 없고 해임된다.")["passive"]


def test_no_hit_for_possible_or_nonverbal():
    assert list(extract.hits_in_unit("이를 할 수 있다.")) == []
    assert list(extract.hits_in_unit("그 수 없이 계산한다.")) == []


def test_passive_and_double_negation():
    h = one("위원으로 선정될 수 없다.")
    assert h["passive"] and h["attached"] == "선정되다"
    h = one("이를 거부하지 아니할 수 없다.")
    assert h["double_negation"]


def test_packets_keep_groups_together_and_dedupe():
    def mk(i, g, force="in_force", s=None):
        return {"pid": f"p{i}", "uid": f"L{i}", "law": "x", "kind": "법률", "article": "제1조", "sentence": s or f"문장 {i}", "attached": "하다", "object": "",
                "subject": "", "condition": "", "proviso": False, "group": g, "role": "assertion", "form": "없다", "force": force,
                "law_uid": f"L{i}", "offset": 0}
    hits = [mk(i, "a") for i in range(650)] + [mk(1000 + i, "b") for i in range(40)] + [mk(2000 + i, "c") for i in range(50)] \
        + [mk(3000, "d", s="문장 1"), mk(3001, "a", s="문장 1")]
    reps, alias = run.dedupe(hits)
    assert len(reps) == len(hits) - 2 + 1 and "p3001" in alias or "p3000" in alias
    packets = run.build_packets(reps)
    sizes = [len(l) for _, l in packets]
    assert all(n <= run.PACKET_MAX for n in sizes)
    names_by_group = {}
    for name, lines in packets:
        for l in lines:
            names_by_group.setdefault(l["group"], set()).add(name)
    assert len(names_by_group["b"]) == 1 and len(names_by_group["c"]) == 1       # small groups are not split
    assert len(names_by_group["a"]) == 3                                           # 650 lines -> 3 balanced chunks
    assert sum(sizes) == len(reps)


def test_scan_doc_uid_and_force():
    doc = {"meta": {"법령ID": "001706", "제목": "민법", "법령구분": "법률", "시행일자": "2027-03-01"},
           "articles": [{"kind": "article", "num": 5, "branch": 0, "text": "", "deleted": False, "children": [
               {"kind": "paragraph", "num": 1, "branch": 0, "text": "제3자에게 대항할 수 없다.", "deleted": False, "children": []}]}],
           "buchik": []}
    rows = list(run.scan_doc(doc, "법률", "2026-12-09"))
    assert rows[0]["uid"] == "L001706.A5.P1" and rows[0]["force"] == "not_yet_in_force" and rows[0]["unit_label"] == "제5조제1항"
