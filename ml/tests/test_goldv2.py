# SPDX-License-Identifier: Apache-2.0
from lawlean_ml import goldv2


def cand(i, law, kind="statute", **f):
    features = dict.fromkeys(("deeming", "mutatis", "delegation", "sanction_sentences", "provisos", "items",
                              "definition"), 0)
    features.update(f)
    return {"key": f"{law}.A{i}", "law": law, "law_kind": kind, "category": "general", "features": features,
            "title": ""}


def test_select_one_per_law_and_features_take_turns():
    cands = [cand(i, f"L{i}") for i in range(50)] + [cand(i, f"M{i}", deeming=1) for i in range(5)]
    cands += [cand(99, "L0", deeming=1)]
    got = goldv2.select(cands, {"statute": 10})
    assert len(got) == 10 and len({c["law"] for c in got}) == 10
    assert sum(c["features"]["deeming"] for c in got) >= 5
    assert got == goldv2.select(list(reversed(cands)), {"statute": 10})
