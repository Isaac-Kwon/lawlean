# SPDX-License-Identifier: Apache-2.0
"""Candidate-constrained assembly: choices, scope rule, pool merge, and a mocked 13_sym_run batch round."""
import copy
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llm import claude  # noqa: E402
from lawlean.llmops import assembly  # noqa: E402
from tests.llmops.test_perlaw import pipeline_out  # noqa: E402
from tests.llmops.test_perlaw_batch import FakeClaude  # noqa: E402

ART = {"kind": "article", "num": 2, "branch": 0, "label": "제2조", "children": [],
       "text": "사업자는 거래기록을 보존하여야 한다."}


def term(law, art, word, text="정의"):
    return {"id": f"{law}#{word}", "term": word, "law_uid": law, "article": art, "defined_in": art,
            "definition_text": text}


def terms_of(*ts, cited=()):
    store = SimpleNamespace(_load_graph=lambda: None, _terms={t["id"]: t for t in ts}, base=lambda law: law[1:],
                            edges_from=lambda uid: [{"kind": "ref", "dst": f"{x}.A1"} for x in cited])
    return assembly.Terms(store)


def context(*ts, cited=()):
    return assembly.Context(terms_of(*ts, cited=cited), "L000001", "", "L000001.A2", ART)


def answer(**over):
    n = {"slot": "N1", "kind": "obligation", "vars": ["x"], "subject": "사업자(x)", "cond": "⊤", "act": "⊤",
         "subject_ref": "C1", "tgt": "C2", "obj": "C2"}
    return {"norms": [{**n, **over}]}


def test_candidates_and_block():
    c = context()
    assert [(x["id"], x["text"]) for x in c.cands] == [("C1", "사업자"), ("C2", "거래기록")]
    assert "C2 목적어 [L000001.A2] 거래기록" in c.block()


def test_scope_order():
    own = term("L000001", "L000001.A1", "거래기록")
    cited = term("L000009", "L000009.A2", "거래기록")
    inside = term("L000001", "L000001.A2", "거래기록")
    assert assembly.scope_of("거래기록", context(own).scopes) == ("law", ["L000001.A1"])
    assert assembly.scope_of("거래기록", context(own, cited, cited=["L000009"]).scopes) == ("cited", ["L000009.A2"])
    assert assembly.scope_of("해당 거래기록", context(inside, cited, cited=["L000009"]).scopes)[0] == "article"
    assert assembly.scope_of("장부", context(own).scopes) == ("new", [])


def test_resolve_replaces_ids_and_is_idempotent():
    c = context(term("L000001", "L000001.A1", "거래기록"))
    a = answer()
    assert c.resolve(a) == []
    n = a["norms"][0]
    assert n["tgt"] == "거래기록" and n["refs"]["tgt"]["scope"] == "law" and n["refs"]["subject_ref"]["scope"] == "new"
    again = copy.deepcopy(a)
    assert c.resolve(again) == [] and again == a


def test_resolve_rejects_free_text_and_changes_nothing():
    c = context()
    for over in ({"tgt": "거래기록"}, {"tgt": "C9"}, {"obj": "new:장부"}, {"subject_ref": None},
                 {"subject": "국가(x)"}):
        a = answer(**over)
        before = copy.deepcopy(a)
        assert c.resolve(a) and a == before
    assert context().resolve(answer(obj="new:기록")) == []
    assert context().resolve({"norms": [{"slot": "N1", "skip": "delegation"}]}) == []


def test_merge_pool():
    e = [{"term": "장부", "law": law, "article": f"{law}.A1"} for law in ("L1", "L2")]
    e += [{"term": "시설", "law": "L1", "article": "L1.A2"}, {"term": "업체", "law": "L1", "article": "L1.A3"}]
    out = assembly.merge_pool(e, {"업체": ["갑", "을"]})
    got = {(x["term"], x["status"]) for x in out}
    assert got == {("장부", "merged"), ("시설", "single"), ("업체", "split")}
    assert [x["definition"] for x in out if x["term"] == "업체"] == ["갑", "을"]


class GoodClaude(FakeClaude):
    def results(self, bid, raw_dir=None):
        for cid, params in FakeClaude.batches[int(bid.split('_')[1]) - 1]:
            ans = answer(act="∃ e. 보존(e) ∧ 행위자(e,x)", tgt_class="record", obj_class="record")
            ans.update(vocab=[{"name": "사업자", "arity": 1, "kind": "prim"}, {"name": "보존", "arity": 1, "kind": "prim"}],
                       sanctions=[], deemings=[])
            yield claude.parse_result({"custom_id": cid, "result": {"type": "succeeded", "message": {
                "model": self.model, "stop_reason": "end_turn", "usage": {},
                "content": [{"type": "text", "text": json.dumps(ans, ensure_ascii=False)}]}}}, self.model)


def test_batch_run_with_candidates(tmp_path, monkeypatch):
    out, rd = tmp_path / "out", tmp_path / "run"
    pipeline_out(out)
    for f in (out / "parsed").glob("*.json"):
        doc = json.loads(f.read_text(encoding="utf-8"))
        for art in doc["articles"]:
            art["text"] = ART["text"]
        f.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    from lawlean.llm import pool
    monkeypatch.setattr(pool, "make_client", lambda *a, **k: GoodClaude())
    monkeypatch.setenv("LAWLEAN_BACKENDS", "")
    spec = importlib.util.spec_from_file_location("sym_run_cand", ROOT / "scripts" / "13_sym_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(sys, "argv", ["13", "--out", str(out), "--run-dir", str(rd), "--scope", "all",
                                      "--candidates", "--prep-procs", "1"])
    FakeClaude.batches = []
    mod.main()
    rows = [json.loads(x) for x in (rd / "answers.jsonl").open(encoding="utf-8")]
    assert len(rows) == 6 and all(r["ok"] for r in rows), rows[0]["errors"]
    assert rows[0]["answer"]["norms"][0]["tgt"] == "거래기록"
    system = FakeClaude.batches[0][0][1]["system"]
    assert "후보 제한" in system
    pooled = {x["term"]: x["status"] for x in map(json.loads, (rd / "newdefs.jsonl").open(encoding="utf-8"))}
    assert pooled["사업자"] == "merged"
