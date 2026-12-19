# SPDX-License-Identifier: Apache-2.0
import json
from types import SimpleNamespace

import interp_fixtures as fx
import pytest
from interp_run import analyse as e1

from lawlean.platform import view
from lawlean.signals import cases
from lawlean.signals.job import IJob


def rows(dest, name="rows.jsonl"):
    return [json.loads(x) for x in (dest / name).read_text(encoding="utf-8").splitlines() if x]


@pytest.fixture
def world(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    fx.expc(c, "1001", "「개인정보 보호법」 제15조제1항제3호의 계약 이행",
            "○○시는 주민과 계약을 체결하고 그 이행을 위하여 필요한 개인정보를 수집하였다. 「개인정보 보호법」 제15조제1항제3호에서 계약의 이행에 해당하는지 여부",
            "20120601", answer_text="계약 이행에 필요한 범위라면 동의 없이 수집할 수 있습니다.", )
    fx.expc(c, "1002", "「개인정보 보호법」 제15조 및 같은 법 제17조", "수집과 제공", "20150301",
            answer_text="제17조에 따른 제공은 할 수 없고, 제15조에 따른 수집은 할 수 있습니다.")
    fx.expc(c, "1004", "「개인정보 보호법」 제28조의8제1항제5호 적격성 인정", "국외 이전 시 인정", "20240101",
            answer_text="이 경우 제28조의8 에 해당하지 않습니다.")
    idx_dir, run = tmp_path / "idx", None
    job, run = e1("index", idx_dir, g, c)
    return SimpleNamespace(graph=g, cache=c, index=run, tmp=tmp_path)


def go(w, name="out", **kw):
    dest = w.tmp / name
    args = SimpleNamespace(runs=w.tmp / "none", interp_index=str(w.index), targets=kw.pop("targets", "L011357"), sample=kw.pop("sample", None), seed=3)
    with IJob(dest, w.graph, w.cache, w.tmp / "data", settle=0, **kw) as job:
        job.args = args
        cases.run(job)
    return job, dest


def test_cases_for_target_laws(world):
    job, dest = go(world)
    by = {r["case_id"]: r for r in rows(dest)}
    assert set(by) >= {"expc:1001", "expc:1002", "expc:1004"}
    one = by["expc:1001"]
    assert one["class"] == "yes" and one["candidate_use"] == "must_pass" and one["single_article"] is True
    assert one["facts"].startswith("○○시는") and one["question"].endswith("여부") and one["has_facts"] and one["anonymized"]
    assert "L011357.A15.P1.I3" in one["units"] and one["older_than_pinned_text"] is False
    assert by["expc:1002"]["class"] == "mixed" and by["expc:1002"]["candidate_use"] == "" and by["expc:1002"]["n_articles"] == 2
    assert by["expc:1004"]["class"] == "no" and by["expc:1004"]["candidate_use"] == "must_fail"
    assert "expc:1003" not in by                                      # cites the labour law only
    assert job.counts["rows"] == len(by) and job.counts["targets"] == ["L011357"]
    units = {r["uid"]: r for r in rows(dest, "by_unit.jsonl")}
    assert units["L011357.A15.P1.I3"]["cases"] >= 1


def test_answer_citations_extend_the_units(world):
    fx.expc(world.cache, "1001", "「개인정보 보호법」 제15조제1항제3호의 계약 이행", "계약 이행인지 여부", "20120601",
            answer_text="「개인정보 보호법」 제17조에 따라 제공할 수 있습니다.")
    job, dest = go(world)
    one = {r["case_id"]: r for r in rows(dest)}["expc:1001"]
    assert "L011357.A17" in one["units_in_answer"] and one["n_articles"] == 2 and one["facts"] == ""


def test_other_targets_and_unknown_group(world):
    job, dest = go(world, targets="L001234")
    got = rows(dest)
    assert {r["case_id"] for r in got} >= {"expc:1003", "moelCgmExpc:4001"} and all(r["law_uids"] == ["L001234"] for r in got)
    with pytest.raises(SystemExit):
        go(world, "bad", targets="nonsense")


def test_requires_an_index_run(world):
    world.index = world.tmp / "missing"
    with pytest.raises(SystemExit):
        go(world)


def test_sample_per_class_and_outputs(world):
    job, dest = go(world, sample=1)
    s = rows(dest, "sample.jsonl")
    from collections import Counter
    assert max(Counter(r["class"] for r in s).values()) == 1
    doc = view.load(dest)
    assert doc and not view.validate(doc) and doc["title_ko"]
    for name in ("rows.jsonl", "summary.json", "README.md", "by_unit.jsonl", "lawgo_snapshot.jsonl"):
        assert (dest / name).is_file(), name
    assert "Nothing here is turned into Lean" in (dest / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("text,klass", [
    ("계약 이행에 필요한 범위라면 동의 없이 수집할 수 있습니다.", "yes"),
    ("이 경우에는 제공할 수 없습니다.", "no"),
    ("산림소유자의 동의 없이 벌채를 할 수 있는 것은 아닙니다.", "no"),
    ("해당 요건에 해당하지 않는다고 할 것입니다.", "no"),
    ("신고하여야 합니다.", "yes"),
    ("사기죄를 구성한다고 보기 어렵습니다.", "no"),
    ("가. 질의 가에 대해 해당합니다. 나. 질의 나에 대해 해당합니다.", "multi"),
    ("과세 대상이 아닌 것으로 보는 것이 타당합니다.", "no"),
    ("납세의무가 성립되지 않은 것으로 보는 것이 타당할 것으로 판단", "no"),
    ("A는 할 수 있으나 B는 할 수 없습니다.", "mixed"),
    ("가. 질의 가에 대하여 할 수 있습니다. 나. 질의 나에 대하여 할 수 없습니다.", "multi"),
    ("참고하시기 바랍니다.", "unclear"), ("", "unclear")])
def test_classify_answers(text, klass):
    assert cases.classify(text) == klass


def test_split_question():
    facts, q = cases.split_question("갑은 계약을 체결하였다. 을이 동의하였다. 이 경우 수집이 가능한지 여부")
    assert facts == "갑은 계약을 체결하였다. 을이 동의하였다." and q.endswith("여부")
    assert cases.split_question("수집과 제공") == ("", "수집과 제공")
    assert cases.split_question("") == ("", "")


def test_target_groups_hold_the_pilot_laws():
    laws, names = cases.target_laws(None)
    assert {"L011357", "L011468", "L000167", "L001444", "L001706", "L001692", "L001702", "L001700", "L001671"} <= laws
    assert names == ["pipa", "pilot"] and len(cases.target_laws("pilot")[0]) == 8
