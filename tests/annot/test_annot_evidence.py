# SPDX-License-Identifier: Apache-2.0
"""Evidence features: sanction links (level, wording, qualifier), stated invalidity, English wording, and the stage on a
small corpus."""
import json
import sys

import pytest

from lawlean.annot import corpus, evidence, evidence_english

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "scripts"))
import annot_evidence  # noqa: E402

BAN = "누구든지 사료를 진열하여서는 아니 된다. 다만, 허가를 받은 경우에는 진열할 수 있다."
DUTY = "판매업자는 판매 내역을 신고하여야 한다."
CANNOT = "누구든지 등록을 이중으로 할 수 없다."
VOID = "제1항을 위반한 계약은 무효로 한다."
LEAD = "누구든지 다음 각 호의 어느 하나에 해당하는 행위를 하여서는 아니 된다."


def cite(uid, surface, basis="direct"):
    return {"uid": uid, "law": "self", "surface": surface}


def sanction(unit, condition, refs, category="형벌", basis="direct"):
    return {"type": "sanction", "unit": unit, "head": unit, "category": category, "condition": condition,
            "breach": {"status": "decided", "basis": basis, "refs": refs}}


def units(**texts):
    return evidence.Units({k.replace("__", "."): [v] for k, v in texts.items()})


def links_of(uid, text, word, records, u):
    a = text.index(word)
    return evidence.SanctionIndex(records).links(uid, text, (a, a + len(word)), u)


@pytest.mark.parametrize("segment,want", [
    ("를 위반한 자", "bare_violation"),
    ("를 위반하여 사료를 진열한 자", "banned_act"),
    ("를 위반하여 신고를 하지 아니한 자", "failed_duty"),
    ("를 위반하여 확인을 하여 주지 아니한 사업소 밖 배관 보유 사업자", "failed_duty"),
    ("를 위반하여 신고를 하지 아니하거나 보험에 가입하지 아니한 사업자", "failed_duty"),
    ("를 위반하여 신고를 하지 아니하거나 거짓으로 신고한 자", "mixed"),
    ("에 따른 허가를 받지 아니하고 영업을 한 자", "act_without_step"),
    ("를 위반하여 정당한 사유 없이 수납을 중단한 자", "banned_act"),
])
def test_wording(segment, want):
    assert evidence.wording(segment) == want


def test_levels_relations_and_qualifier():
    u = units(L1__A5=BAN, L1__A6__P1=DUTY, L1__A6__P2=CANNOT)
    records = [sanction("L1.A9", "제5조 본문을 위반하여 사료를 진열한 자", [cite("L1.A5", "제5조")]),
               sanction("L1.A10", "제6조를 위반한 자", [cite("L1.A6", "제6조")], "과태료"),
               sanction("L1.A11", "법에 따른 자", [{"uid": "L2", "surface": "법"}])]
    main = links_of("L1.A5", BAN, "아니 된다", records, u)
    assert [(x["level"], x["relation"], x["basis"], x["wording"], x["qualifier_fit"]) for x in main] == \
        [("article", "exact", "direct", "banned_act", True)]
    assert main[0]["cited_sentences"] == 2 and not evidence.flags(main, [])["sanction_one_sentence"]
    proviso = links_of("L1.A5", BAN, "수 있다", records, u)
    assert proviso[0]["qualifier_fit"] is False and not evidence.flags(proviso, [])["sanction"]
    whole = links_of("L1.A6.P1", DUTY, "신고하여야 한다", records, u)
    assert (whole[0]["relation"], whole[0]["level"], whole[0]["cited_sentences"]) == ("ancestor", "article", 2)
    assert evidence.SanctionIndex(records).n_citations == 2        # a law named as a whole is no citation


def test_item_citation_reaches_the_lead_in_only():
    u = units(L1__A5=LEAD, L1__A5__I1="사료를 진열하는 행위")
    records = [sanction("L1.A9", "제5조제1호를 위반한 자", [cite("L1.A5.I1", "제5조제1호")])]
    got = links_of("L1.A5", LEAD, "아니 된다", records, u)
    assert [(x["relation"], x["level"]) for x in got] == [("lead_in", "item")]
    assert not links_of("L1.A5", BAN, "아니 된다", records, u)


def test_surcharge_is_not_a_sanction_and_under_basis():
    u = units(L1__A5=DUTY)
    records = [sanction("L1.A9", "제5조에 따른 신고를 하지 아니한 자", [cite("L1.A5", "제5조")], "과징금", "omission")]
    got = links_of("L1.A5", DUTY, "신고하여야 한다", records, u)
    assert got[0]["basis"] == "under" and got[0]["wording"] == "failed_duty"
    f = evidence.flags(got, [])
    assert f["surcharge"] and not f["sanction"]


def test_voidness_in_the_sentence_and_from_another_paragraph():
    u = units(L1__A5__P1=BAN, L1__A5__P2=VOID)
    voids = evidence.VoidIndex(u)
    own = voids.features("L1.A5.P2", VOID, (VOID.index("무효로"), VOID.index("한다.")))
    assert [(v["form"], v["relation"], v["same_clause"]) for v in own] == [("void", "same_sentence", True)]
    other = voids.features("L1.A5.P1", BAN, (0, 3))
    assert [(v["relation"], v["unit"]) for v in other] == [("cited", "L1.A5.P2")]
    assert evidence.void_markers("무효의 심판은 청구할 수 없다.") == []
    assert evidence.void_markers("그 약정은 효력이 없다.")[0]["form"] == "no_effect"


def test_english_wording_and_paragraph_level():
    text = "Article 5 (Ban) (1) No person shall display feed. (2) A seller may not sell it and cannot keep it."
    art = {"L1.A5": {"text": text, "mst": "7", "announced": "20200101"}}
    one = evidence_english.feature("L1.A5.P1", art)
    assert (one["level"], one["counts"]) == ("paragraph", {"shall_not": 1})
    two = evidence_english.feature("L1.A5.P2.I1", art)
    assert two["counts"] == {"may_not": 1, "cannot": 1}
    assert evidence_english.feature("L1.A5", art)["level"] == "article"
    assert evidence_english.feature("L1.A6", art) is None


def test_english_cache_absent_and_read(tmp_path):
    assert evidence_english.load(tmp_path, {"L000001"})[1]["state"] == "absent"
    (tmp_path / "elawList").mkdir()
    (tmp_path / "elaw").mkdir()
    (tmp_path / "elawList" / "all1.json").write_text(json.dumps(
        {"LawSearch": {"law": [{"법령ID": "1", "법령일련번호": "7", "공포일자": "20200101"}]}}, ensure_ascii=False),
        encoding="utf-8")
    (tmp_path / "elaw" / "7.json").write_text(json.dumps({"Law": {"InfSection": {"ancYd": "20200101"}, "JoSection": {
        "Jo": [{"joNo": "0005", "joBrNo": "00", "joCts": "Article 5 (Ban) No person shall display feed."}]}}}),
        encoding="utf-8")
    articles, status = evidence_english.load(tmp_path, {"L000001"})
    assert status["state"] == "read" and len(status["files"]) == 2
    assert evidence_english.feature("L000001.A5", articles)["counts"] == {"shall_not": 1}


LAW = f"""---
제목: 시험법
법령ID: '000001'
법령MST: 1
법령구분: 법률
시행일자: 2020-01-01
---

# 시험법

##### 제5조 (등록)

{CANNOT}

##### 제9조 (벌칙)

제5조를 위반한 자는 1년 이하의 징역에 처한다.
"""


def test_stage_drafting_flag_is_off_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(tmp_path))
    law = tmp_path / "data" / "legalize-kr" / "kr" / "시험법" / "법률.md"
    law.parent.mkdir(parents=True)
    law.write_text(LAW, encoding="utf-8")
    a = CANNOT.index("할 수 없다")
    record = {"id": "hs2:p:x", "uid": "L000001.A5", "start": a, "end": a + 6, "text_sha256": corpus.text_sha256(CANNOT),
              "modality": "cannot", "codebook": "hs2-cannot", "labels": {"label": "prohibition"},
              "facets": {"sense": "prohibition"}, "lineage": {"source": "hs2", "copied_from": None}}
    store_file = tmp_path / "records.jsonl"
    store_file.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
    sanctions = tmp_path / "rules"
    sanctions.mkdir()
    (sanctions / "sanctions.jsonl").write_text(json.dumps(
        sanction("L000001.A9", "제5조를 위반한 자", [cite("L000001.A5", "제5조")]), ensure_ascii=False) + "\n",
        encoding="utf-8")

    def run(name, *extra):
        out = tmp_path / name
        assert annot_evidence.main(["--annot", str(store_file), "--sanctions", str(sanctions), "--out-dir", str(out),
                                    "--english-cache", str(tmp_path / "none"), "--workers", "1", "--plain", *extra]) == 0
        row = json.loads((out / "evidence.jsonl").read_text(encoding="utf-8"))
        return row, json.loads((out / "summary.json").read_text(encoding="utf-8"))

    row, summary = run("plain")
    assert "drafting_candidate" not in row and summary["drafting_candidates"] is None
    assert row["flags"]["sanction_one_sentence"] and row["english"] is None and "labels" not in row
    assert summary["cannot_labels"]["prohibition"]["sanction"]["k"] == 1
    assert summary["english"]["state"] == "absent"
    row, summary = run("flagged", "--drafting-candidates")
    assert row["drafting_candidate"] is True and summary["drafting_candidates"] == 1
