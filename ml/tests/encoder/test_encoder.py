# SPDX-License-Identifier: Apache-2.0
"""Invented article text and answers; no statute text and no model output. No torch needed."""
from __future__ import annotations

from lawlean_ml.encoder import data, labels, metrics

ANSWER = {
    "vocab": [],
    "norms": [{"slot": "N1", "kind": "obligation"}, {"slot": "N2", "skip": "delegation"},
              {"slot": "N3", "skip": "sanction"}],
    "sanctions": [], "deemings": [{"id": "A1.P1"}],
}


def test_kinds_and_needs_sym():
    kinds = labels.kinds_of_answer(ANSWER)
    assert kinds == {"obligation", "delegation", "sanction", "deeming"}
    assert labels.needs_sym(kinds)
    assert not labels.needs_sym({"declaration", "constitutive", "delegation"})
    assert labels.kinds_of_answer({"norms": "x", "sanctions": None}) == set()


def test_weak_category_order_and_mask():
    assert labels.weak_category("목적", "", set()) == "purpose"
    assert labels.weak_category("과태료", "제5장 벌칙", set()) == "sanction_admin"
    assert labels.weak_category("예제 행위의 처벌", "제5장 벌칙", set()) == "sanction_criminal"
    assert labels.weak_category("예제위원회의 구성", "", {"obligation"}) == "organization"
    assert labels.weak_category("예제 물건의 보관", "", {"obligation"}) == "substantive"
    assert labels.weak_category("예제 사항", "", {"delegation"}) is None


def test_score_counts_missing_answers():
    rows = [{"category": "purpose", "kinds": ["declaration"], "needs_sym": False},
            {"category": "procedure", "category_alt": "substantive", "kinds": ["obligation"], "needs_sym": True},
            {"category": None, "kinds": ["right"], "needs_sym": True}]
    preds = [{"category": "purpose", "kinds": {"declaration"}, "needs_sym": True},
             {"category": "substantive", "kinds": {"obligation"}, "needs_sym": True}, {}]
    s = metrics.score(rows, preds)
    assert s["category"]["n"] == 2 and s["category"]["accuracy"] == 0.5 and s["category"]["accuracy_lenient"] == 1.0
    assert s["kinds"]["labels"]["right"]["recall"] == 0.0
    assert s["needs_sym"]["needs_sym"] == {"precision": 0.6667, "recall": 1.0, "f1": 0.8, "support": 2}
    assert s["needs_sym"]["no_sym"]["recall"] == 0.0


def test_render_and_pin_differences(tmp_path):
    article = {"kind": "article", "num": 1, "branch": 0, "label": "제1조", "title": "예제", "text": "",
               "path": {"chapter": "제1장 총칙"},
               "children": [{"kind": "paragraph", "num": 1, "branch": 0, "text": "예제 본문.", "children": []}]}
    assert data.render("예제법", "000001", article) == "예제법\n제1장 총칙\n제1조(예제)\n예제 본문."
    data.write_jsonl(tmp_path / "laws.jsonl", [{"uid": "L1", "mst": 1}, {"uid": "L2", "mst": 2}])
    data.write_jsonl(tmp_path / "pin.jsonl", [{"uid": "L1", "mst": 1}, {"uid": "L2", "mst": 3}])
    assert data.pin_differences(tmp_path, tmp_path / "pin.jsonl") == {"L2"}


def test_batches_respect_size_and_token_budget():
    from lawlean_ml.encoder.train import batches
    ids = [[0] * n for n in (10, 500, 12, 480, 11, 300)]
    plan = batches(ids, 3, 1000)
    assert sorted(i for b in plan for i in b) == list(range(6))
    assert all(len(b) <= 3 and max(len(ids[i]) for i in b) * len(b) <= 1000 for b in plan)


def test_llm_predictions_reads_classify_and_ir_answers(tmp_path):
    p = tmp_path / "base.jsonl"
    data.write_jsonl(p, [{"key": "a", "result": {"category": "power", "unit_kinds": [{"unit": "a", "kind": "power"}]}},
                         {"key": "b", "result": {"category": "purpose", "norms": [{"kind": "declaration"}]}}])
    got = metrics.llm_predictions(p, [{"article": "a", "title": "예제"}, {"article": "b"}, {"article": "c"}])
    assert got[0] == {"kinds": {"power"}, "needs_sym": True, "category": "substantive"}
    assert got[1] == {"kinds": {"declaration"}, "needs_sym": False, "category": "purpose"}
    assert got[2] == {}
