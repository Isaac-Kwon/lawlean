# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from pathlib import Path

from lawlean_ml import runs, scoring


def test_predictions_and_leaderboard(tmp_path):
    p = tmp_path / "preds.jsonl"
    runs.write_jsonl(p, [{"article": "L1.A1", "answer": {"category": "purpose"}, "out_tok": 10},
                         {"key": "L1.A2", "result": None}])
    preds = scoring.read_predictions(p)
    assert preds["L1.A1"]["out_tok"] == 10 and preds["L1.A2"]["answer"] is None
    scoring.write_score(tmp_path, "m", "classify", p, {"n_articles": 2, "category_acc": 0.5}, "gold")
    assert "| m | gold | 2 | 0.500 |" in scoring.leaderboard(tmp_path)


def test_classify_counts_every_gold_article():
    gold = scoring.gold_rows("classify")
    key = sorted(gold)[0]
    res = scoring.score_classify({key: {"answer": {"category": gold[key]["category"]}}}, sorted(gold))
    assert res["n_articles"] == len(gold) and res["category_acc"] == round(1 / len(gold), 4)


def test_quantiles():
    assert scoring.quantiles([]) is None
    assert scoring.quantiles([1, 2, 3])["p50"] == 2
