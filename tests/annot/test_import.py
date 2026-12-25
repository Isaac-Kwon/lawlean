# SPDX-License-Identifier: Apache-2.0
"""annot_import end to end on a small corpus of pinned excerpts and hand-made label runs of the same layout."""
import json
import sys

import pytest

from lawlean.annot import corpus, importers, record, store
from lawlean.survey.cannot import extract as cx

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "scripts"))
import annot_import  # noqa: E402

CANNOT = "누구든지 재외국민의 등록을 이중으로 할 수 없다."
TWICE = "신청서에 적힌 등록의무자의 표시가 등록부와 일치하지 아니하거나 신청인이 등록명의인인 경우에 그 표시가 등록부와 일치하지 아니한 경우"
FEED = "다만, 판매업자는 사료를 진열하여서는 아니 된다."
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

##### 제6조 (사유)

{TWICE}

##### 제7조 (진열)

{FEED}

##### 제8조 (같은 문장)

{CANNOT}
"""


def jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def js(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def ws(tmp_path, monkeypatch):
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(tmp_path))
    law = tmp_path / "data" / "legalize-kr" / "kr" / "시험법" / "법률.md"
    law.parent.mkdir(parents=True)
    law.write_text(LAW, encoding="utf-8")
    runs = tmp_path / "out" / "runs"
    off = CANNOT.index("할")
    rep, copy = cx.pid_of("L000001.A5", off), cx.pid_of("L000001.A8", off)
    hit = {"sentence": CANNOT, "word": "할", "offset": off}
    study = runs / annot_import.STUDY
    jsonl(study / "hits.jsonl", [{"pid": rep, "uid": "L000001.A5", **hit}, {"pid": copy, "uid": "L000001.A8", **hit}])
    (study / "pid_alias.tsv").write_text(f"pid\trepresentative\n{copy}\t{rep}\n", encoding="utf-8")
    js(study / "labels" / "p01.meta.json", {"model": "model-a", "prompt_sha256_prefix": "0000"})
    jsonl(study / "labels_merged.jsonl", [{"pid": p, "representative": rep, "label": "prohibition", "reason": "r", "packet": "p01"}
                                          for p in (rep, copy)])
    agree = runs / annot_import.AGREE
    js(agree / "manifest.json", {"model": "model-a (second)"})
    jsonl(agree / "labels" / "p01.labels.jsonl", [{"pid": rep, "label": "no_power", "reason": "r2"}, {"group": "g", "n": 1}])
    other = runs / annot_import.OTHER
    js(other / "manifest.json", {"model": "model-a"})
    jsonl(other / "labels" / "o01.labels.jsonl", [{"pid": "hmissing", "kind": "unreadable", "actor": "", "bound_on": "", "reason": ""}])

    modal = runs / annot_import.MODAL
    js(modal / "manifest.json", {"model": "model-a", "packets": "out/runs/20261222-144634-modal_study-c9a2/packets/"})
    base = {"actor": "private_person_or_business", "script_error": ["none"], "note": ""}
    lines = [
        {"pid": "h1111111111", "modality": "prohibition", "uid": "L000001.A7", "sentence": FEED, "role": "assertion",
         "clause": "다만, 판매업자는 사료를 진열하여서는 아니 된다.", "form": "서는 아니 된다", "sense": "universal_conduct_ban"},
        {"pid": "h2222222222", "modality": "negation", "uid": "L000001.A6", "sentence": TWICE, "role": "condition",
         "clause": "등록부와 일치하지 아니한다.", "form": "지 아니한다", "sense": "negative_fact_condition"},
        {"pid": "h3333333333", "modality": "negation", "uid": "L000001.A99", "sentence": TWICE, "role": "condition",
         "clause": "일치하지 아니한다.", "form": "지 아니한다", "sense": "negative_fact_condition"},
    ]
    jsonl(modal / "merged" / "labels_all.jsonl",
          [{**{k: v for k, v in o.items() if k != "sense"}, "packet": o["modality"] + "_01", "l1_sense": o["sense"],
            "l1_clause_function": "rule", **{"l1_" + k: v for k, v in base.items()}} for o in lines])
    jsonl(modal / "second" / "packets" / "prohibition_s2.jsonl", [lines[0]])
    jsonl(modal / "second" / "labels" / "prohibition_s2.labels.jsonl",
          [{"pid": "h1111111111", "sense": "status_holder_conduct_ban", "clause_function": "rule", **base}])
    return tmp_path


def test_import_counts_records_and_store(ws):
    out = ws / "trial"
    assert annot_import.main(["--out-dir", str(out), "--workers", "1", "--plain"]) == 0
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    got = {k: (v["total"], v["matched"], v["ambiguous"], v["unmatched"]) for k, v in summary["sources"].items()}
    assert got == {"hs2": (2, 2, 0, 0), "hs2-second": (2, 2, 0, 0), "hs2c": (1, 0, 0, 1), "hs2c-second": (0, 0, 0, 0),
                   "hs5": (3, 1, 1, 1), "hs5-second": (1, 1, 0, 0)}
    assert all(t == m + a + u for t, m, a, u in got.values())
    assert summary["sources"]["hs2-second"]["non_label_lines"] == 1

    s = store.AnnotStore.open(out)
    assert len(s) == 6 and all(record.validate(r) == [] and r["tier"] == "silver" for r in s)
    two = [v for v in s.by_key().values() if len(v) == 2]
    assert len(two) == 3                                                   # two labellings stay two records
    first = next(r for r in s.by_uid("L000001.A8") if r["lineage"]["source"] == "hs2")
    assert first["lineage"]["copied_from"] == first["labels"]["pid"] and first["span_text"] == "할 수 없다"
    assert first["facets"]["reading"] is None and "reading" in first["unset"]
    assert first["facets"]["sense"] == "prohibition" and first["facets"]["frame"] == ["main"]
    feed = next(r for r in s.by_uid("L000001.A7") if r["lineage"]["source"] == "hs5")
    assert feed["facets"]["bearer"] == {"type": "private_person_or_business", "span": None}
    assert feed["facets"]["function"] == "rule" and feed["facets"]["frame"] == ["proviso"]
    assert feed["labels"]["sense"] == "universal_conduct_ban" and feed["lineage"]["extraction_run"].endswith("c9a2")

    texts = corpus.unit_texts(ws / "data" / "legalize-kr", {r["uid"] for r in s})
    assert all(corpus.text_of(r, texts)[r["start"]:r["end"]] == r["span_text"] for r in s)
    missed = [json.loads(x) for x in (out / "unmatched.jsonl").read_text(encoding="utf-8").splitlines()]
    assert sorted(m["status"] for m in missed) == ["ambiguous", "unmatched", "unmatched"] and all(m["reason"] for m in missed)


def test_validator_rejects(ws):
    out = ws / "trial"
    annot_import.main(["--out-dir", str(out), "--workers", "1", "--plain"])
    rec = next(iter(store.read_records(out)))
    assert record.validate({**rec, "tier": "consensus"})
    assert record.validate({**rec, "unset": {}})
    assert record.validate({**rec, "labels": {**rec["labels"], "label": "nonsense", "sense": "nonsense", "kind": "x"}})
    with pytest.raises(ValueError):
        store.write_records(ws / "x.jsonl", [rec, rec])


def test_every_codebook_value_is_a_sense_of_one_modality():
    books = record.codebooks()
    assert set(importers.SOURCES) and all(b["values"] and b["modality"] for b in books.values())
