# SPDX-License-Identifier: Apache-2.0
"""Q2 analyses on a three-article synthetic run."""
import json
from contextlib import contextmanager
from types import SimpleNamespace

from lawlean.quality import q2cite, q2data, q2ground, q2words


def write(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def make(tmp_path):
    out, run = tmp_path / "out", tmp_path / "run"
    out.mkdir()
    (run / "lean").mkdir(parents=True)
    write(out / "laws.jsonl", [{"uid": "L1", "title": "소음법"}])
    write(out / "units.jsonl", [
        {"uid": "L1.A1", "kind": "article", "title": "고시", "text": "장관은 제2조에 따른 계획을 고시한다."},
        {"uid": "L1.A2", "kind": "article", "title": "계획", "text": "장관은 계획을 수립한다."}])
    write(out / "terms.jsonl", [])
    write(out / "term_uses.jsonl", [])
    write(out / "edges.jsonl", [{"src": "L1.A1", "kind": "ref", "surface": "제2조", "dst": "L1.A2"}])
    norm = {"slot": "N1", "subject": "장관(x)", "cond": "계획(p)", "act": "∃ e. 고시(e) ∧ 개인정보처리자(x)",
            "tgt": "계획", "obj": "계획"}
    vocab = [{"name": "장관", "src": "L1.A1"}, {"name": "계획", "src": "L1.A1"}, {"name": "고시", "src": "L1.A1"}]
    (run / "plan.tsv").write_text("article\tlaw\tgroup\nL1.A1\tL1\tlaw\nL1.A2\tL1\tlaw\nL1.A3\tL1\tlaw\n",
                                  encoding="utf-8")
    write(run / "answers.jsonl", [
        {"key": "L1.A1", "law": "L1", "ok": True, "bcid": "0:r0_0", "answer": {"norms": [norm]},
         "part": {"vocab": vocab}},
        {"key": "L1.A2", "law": "L1", "ok": False, "answer": {"norms": []}}])
    (run / "lean" / "L1.json").write_text(json.dumps(
        {"law": "L1", "vocab": vocab, "norms": [dict(norm, id="A1.N1", src="L1.A1")]}, ensure_ascii=False),
        encoding="utf-8")
    return out, q2data.Answers(run), q2data.Lean(run)


@contextmanager
def fake(tmp_path):
    d = tmp_path / "result"
    d.mkdir()
    yield SimpleNamespace(dir=d, run=SimpleNamespace(dir=d), output=lambda name, kind: d / name)


def test_answers_split(tmp_path):
    _, ans, lean = make(tmp_path)
    assert set(ans.accepted) == {"L1.A1"} and set(ans.rejected) == {"L1.A2"} and ans.unanswered == ["L1.A3"]
    assert list(lean.item_article.values()) == ["L1.A1"]


def test_grounding_flags_a_prompt_word_and_selects_reruns(tmp_path):
    out, ans, lean = make(tmp_path)
    with fake(tmp_path) as sr:
        res = q2ground.run(sr, ans, q2data.Corpus(out), lean)
    assert res["rerun"]["L1.A1"] == ["prompt_word"]
    assert res["rerun"]["L1.A2"] == ["rejected"] and res["rerun"]["L1.A3"] == ["unanswered"]


def test_a_citation_of_an_unformalized_article_is_reported(tmp_path):
    out, ans, lean = make(tmp_path)
    with fake(tmp_path) as sr:
        res = q2cite.run(sr, ans, q2data.Corpus(out), lean)
    assert res["counts"]["missing_target_not_formalized"] == 1


def test_log_odds_sign():
    assert q2words.log_odds_z(5, 1000, 100, 1000, 10, 1000) < -3
    assert q2words.log_odds_z(100, 1000, 100, 1000, 10, 1000) == 0


def test_the_head_of_an_organisation_is_grounded_by_x_ui_jang():
    from lawlean.quality.grounding import Sources
    src = Sources(["지방자치단체의 장은 신고를 받는다."])
    assert src.has("지방자치단체장") and src.has("지방자치단체의장") and not src.has("중앙행정기관장")
