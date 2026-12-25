# SPDX-License-Identifier: Apache-2.0
import importlib.util
import json
from dataclasses import replace
from pathlib import Path

import annot_fake as fake
from lawlean.annot import evidence, marks, rules, store

ROOT = Path(__file__).resolve().parents[2]


def example(i, verb, label, split, **kw):
    return rules.Example(f"e{i}", f"L000001.A{i}", "hs5-obligation", label, {"verb": verb, "ending": "한다"}, split, **kw)


def rows_of():
    """Verb a is always x; verb b is half x, half y: only a rule for a can be accepted."""
    out = []
    for i in range(400):
        split = ("train", "train", "accept", "test")[i % 4]
        if i < 240:
            out.append(example(i, "a", "x", split))
        else:
            out.append(example(i, "b", "x" if (i // 4) % 2 else "y", split))
    return out


def test_learn_accepts_only_pure_rules_and_reports_held_out_figures():
    r = rules.learn(rows_of())
    assert [x["terms"] for x in r["rules"]] == [{"verb": "a"}]
    rule = r["rules"][0]
    assert rule["label"] == "x" and rule["accept"]["n"] == 60 and rule["test"]["n"] == 60 and rule["test"]["right"] == 60
    assert rule["test"]["low"] < 1.0 == rule["test"]["precision"]
    assert r["coverage"]["lines"] == 240 and len(r["residual"]) == 160
    assert r["candidates"]["tested_on_accept"] >= 1 <= r["candidates"]["kept"]
    assert rules.learn(rows_of(), rules.Params(min_n=100))["rules"] == []


def test_same_sentence_text_stays_on_one_side():
    a = rules.sentence_key(("갑은 ", "내야 한다", ". 30일"))
    assert a == rules.sentence_key(("갑은  ", "내야 한다", ". 45일"))
    sides = {rules.split_of(rules.sentence_key((f"{i}호 ", "한다", ".")), rules.Params()) for i in range(50)}
    assert len(sides) == 1
    words = {rules.split_of(f"sentence {chr(0xAC00 + i)}", rules.Params()) for i in range(200)}
    assert words == set(rules.SPLITS)


def test_bearer_from_the_actor_table():
    table = rules.actors(ROOT / "vocab" / "actors.tsv")
    assert rules.bearer("식품을 파는 사업자는 ", "", table) == ("private", "사업자")
    assert rules.bearer("누구든지 ", "", table)[0] == "anyone"
    assert rules.bearer("", "", table) == ("none", "")


def test_script_writes_rules_with_their_origin(tmp_path, monkeypatch):
    recs, fields = [], []
    for i in range(400):
        sense = "regulated_party_duty" if i % 2 else "authority_bound_act"
        recs.append(fake.rec(f"hs5:obligation_01:p{i}", f"p{i}", sense, uid=f"L000001.A{i + 1}"))
        fields.append({"pid": f"p{i}", "packet": "obligation_01", "group": "obligation|A하다", "attached": "A하다" if i % 2 else "B하다"})
    recs.append(fake.rec("hs5:obligation_01:dup", "dup", "authority_bound_act", uid="L000001.A999", copied="p0"))
    fake.jsonl(tmp_path / "out" / "runs" / fake.LABELS / "merged" / "labels_all.jsonl", fields)
    run = tmp_path / "store"
    run.mkdir()
    store.write_records(run / "records.jsonl", recs)
    uids = {r["id"]: r["uid"] for r in recs}
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(tmp_path))
    monkeypatch.setattr(marks.Sentences, "read", classmethod(
        lambda cls, *a, **k: (lambda r: (f"문장 {''.join(chr(0xAC00 + int(c)) for c in uids[r['id']].split('.A')[1])} ",
                                         "하여야 한다", "."), [])))
    spec = importlib.util.spec_from_file_location("annot_rules_cli", ROOT / "scripts" / "annot_rules.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main(["--store", str(run), "--out-dir", str(tmp_path / "o"), "--plain"]) == 0
    data = json.loads((tmp_path / "o" / "rules.json").read_text(encoding="utf-8"))
    c = data["classes"]["hs5-obligation"]
    assert sum(c["examples"].values()) == 400                     # the copy is not an example
    assert {r["terms"]["verb"] for r in c["rules"] if list(r["terms"]) == ["verb"]} == {"A하다", "B하다"}
    assert data["learned_from"]["records_sha256"] and data["params"]["seed"] == rules.Params().seed
    assert len((tmp_path / "o" / "split.tsv").read_text(encoding="utf-8").splitlines()) == 401


def test_sanction_input_takes_evidence_rows_or_uids():
    rec = fake.rec("hs5:obligation_01:p1", "p1", "x", uid="L000001.A5.P2")
    key = {k: rec[k] for k in ("uid", "start", "end", "text_sha256")}

    def row(links, **kw):
        return {**key, "text_found": True, "flags": evidence.flags(links, []), "sanction": links, **kw}

    def link(basis="direct", category="과태료", fit=None):
        return {"category": category, "basis": basis, "qualifier_fit": fit, "cited_sentences": 1, "relation": "exact",
                "level": "paragraph", "wording": "banned_act"}

    def of(*rows):
        return rules.Sanctions(list(rows)).of(rec)

    assert of(row([link()])) == {"sanction": "yes", "sanction_direct": "yes"}
    assert of(row([link("under")])) == {"sanction": "yes", "sanction_direct": "no"}
    for links in ([], [link(category="과징금")], [link(fit=False)]):
        assert of(row(links)) == {"sanction": "no", "sanction_direct": "no"}
    assert of(row([], start=1)) == {} and of(row([link()], text_sha256="1" * 64)) == {}
    assert of(row([], text_found=False)) == {}
    assert of({"uid": "L000001.A5"}) == {"sanction": "yes"}


def test_test_labels_choose_nothing():
    rows = rows_of()
    other = [replace(e, label="z") if e.split == "test" else e for e in rows]
    a, b = rules.learn(rows), rules.learn(other)

    def chosen(r):
        return [(x["label"], x["terms"], x["accept"], x["takes"]) for x in r["rules"]]

    assert chosen(a) == chosen(b) and a["residual"] == b["residual"]
    assert a["list_on_test"]["precision"] == 1.0 and b["list_on_test"]["precision"] == 0.0
