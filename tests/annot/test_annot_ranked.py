# SPDX-License-Identifier: Apache-2.0
"""Ranked answers: the format, the record, and what the merge counts from them."""
import annot_fake as fake
import pytest
from lawlean.annot import merge, merge_ranked, record

BOOK = "hs5-obligation"
A, B, C = "authority_bound_act", "regulated_party_duty", "required_contents"


def cands(*pairs):
    return [{"label": x, "p": p} for x, p in pairs]


@pytest.mark.parametrize("ok", [cands((A, 1)), cands((A, 0.5), (B, 0.5)), cands((A, 0.7), (B, 0.2), (C, 0.1)),
                                cands((A, 0.3)), cands((A, 0.9), (B, 0))])
def test_valid_candidates(ok):
    assert record.check_candidates(BOOK, ok) == []


@pytest.mark.parametrize("bad", [
    None, [], cands((A, 0.2), (B, 0.1), (C, 0.1), ("other", 0.1)),
    cands((A, 0.4), (B, 0.5)), cands((A, 0.7), (A, 0.2)), cands((A, 0.7), (B, 0.4)), cands((A, 1.2)), cands((A, -0.1)),
    cands((A, float("nan"))), cands((A, True)), cands((A, "0.5")), cands(("no_such", 0.5)), cands((A, 0)),
    [{"label": A}], [{"label": A, "p": 0.5, "why": "x"}],
])
def test_malformed_candidates(bad):
    assert record.check_candidates(BOOK, bad)


def test_record_with_and_without_candidates():
    old = fake.rec("hs5:o:p1", "p1", A)
    assert not record.validate(old) and "candidates" not in old
    new = {**old, "candidates": cands((A, 0.6), (B, 0.3))}
    assert not record.validate(new)
    assert record.validate({**old, "candidates": cands((B, 0.6), (A, 0.3))})          # label differs from first choice
    assert record.validate({**old, "candidates": cands((A, 0.6), (B, 0.6))})


def ranked_answer(item, candidates, **more):
    row = {"candidates": candidates, "actor": "court", "clause_function": "rule", "script_error": ["none"],
           "cue": "subject", **more}
    return {"item": item, "model": "model-b", "labels": row, "file": "f", "line": 1, "path": None, "prompt_sha256": ""}


def run_merge(rows, extra_records=()):
    recs = [fake.rec(f"hs5:o:p{i}", f"p{i}", A, uid=f"L000001.A{i}") for i in range(len(rows))] + list(extra_records)
    keys = [{"item": f"i{i}", "kind": "sample", "codebook": BOOK, "record": recs[i]["id"], "variant": "hinted",
             "answer": "ranked"} for i in range(len(rows))]
    answers = [ranked_answer(f"i{i}", c) for i, c in enumerate(rows)]
    for a in answers:
        a["path"] = __import__("pathlib").Path("x.labels.jsonl")
    return merge.merge(recs, keys, answers, "merge-test")


def test_wrong_figures_keep_the_labels_without_p():
    res = run_merge([cands((A, 0.5), (B, 0.6)), cands((A, 0.9))])
    s = res["summary"]
    assert s["rejected"] == 0 and s["ranked"]["p_invalid"] == 1 and s["ranked"]["items"] == 1
    got = next(x for x in res["records"] if x["id"].startswith("relabel") and x.get("p_invalid"))
    assert got["candidates"] == cands((A, None), (B, None)) and not record.validate(got)
    assert record.validate({**got, "candidates": cands((A, 0.5), (B, None))})
    assert "p_invalid" in merge.markdown(s)


def test_malformed_answer_is_rejected_not_repaired():
    res = run_merge([cands((A, 0.5), (A, 0.4))])
    assert res["summary"]["rejected"] == 1 and res["summary"]["new_records"] == 0 and res["missing"] == ["i0"]
    keys = {"item": "i0", "kind": "sample", "codebook": BOOK, "record": "hs5:o:p0", "variant": "hinted", "answer": "ranked"}
    single = ranked_answer("i0", cands((A, 0.9)), sense=A)          # a label beside the candidates
    res = merge.merge([fake.rec("hs5:o:p0", "p0", A)], [keys], [single])
    assert "keys not in the answer format" in res["rejected"][0]["reason"]
    empty = ranked_answer("i0", cands((A, 0.9)), cue=" ")
    assert merge.merge([fake.rec("hs5:o:p0", "p0", A)], [keys], [empty])["summary"]["rejected"] == 1


def test_margins_pairs_positions_calibration_and_copies():
    copy = fake.rec("hs5:o:dup", "dup", A, uid="L000001.A90", copied="p0")
    res = run_merge([cands((A, 0.95)),                               # margin 0.95, other label first
                     cands((B, 0.5), (A, 0.45)),                     # margin 0.05, second
                     cands((C, 0.4), (B, 0.25), (A, 0.2)),           # margin 0.15, third
                     cands((B, 0.6), (C, 0.35))], [copy])            # margin 0.25, none
    s = res["summary"]
    r = s["ranked"]
    m = r["margin"][f"model-b {BOOK}"]
    assert m["n"] == 4 and [m["below"][t]["n"] for t in ("0.1", "0.2", "0.3")] == [1, 2, 3] and len(m["deciles"]) == 9
    assert r["margin_by_class"][f"model-b {BOOK} {B}"]["n"] == 2
    pairs = {tuple(p["pair"]): p["below"]["0.3"] for p in r["close_pairs"][f"model-b {BOOK}"]}
    assert pairs == {(A, B): 1, (C, B) if C < B else (B, C): 2}
    assert r["other_label_position"][f"model-b {BOOK}"] == {"n": 4, "first": 1, "second": 1, "third": 1, "none": 1}
    bins = {b["bin"]: (b["n"], b["agree"]) for b in r["calibration"]["model-b (all codebooks)"]}
    assert bins == {"0.0-0.5": (1, 0), "0.5-0.6": (1, 0), "0.6-0.7": (1, 0), "0.9-1.0": (1, 1)}
    assert s["copies"] == {"relabelled_lines": 4, "with_copies": 1, "copy_records": 1}
    assert not any(x["id"].startswith(("relabel", "consensus")) and x["lineage"]["pid"] == "dup" for x in res["records"])
    assert all(not record.validate(x) for x in res["records"])
    text = merge.markdown(s)
    assert "not calibrated" in text and "copy records" in text


def test_margin_boundaries_are_exact():
    assert merge_ranked.margin(cands((A, 0.6), (B, 0.5))) == 0.1
    assert merge_ranked.margin(cands((A, 0.2), (B, 0))) == 0.2
