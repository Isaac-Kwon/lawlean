# SPDX-License-Identifier: Apache-2.0
from lawlean_ml import groups

ART = {"key": "L1.A1", "law": "L1", "bcid": "0:x", "gate": "pass", "checks": {"valid": "ok"}, "axes_missing": 0,
       "features": {"slots": 2, "provisos": 0, "items": 0, "sanction_sentences": 0, "mutatis": 0},
       "category": "general", "defects": ["T5", "N1"], "pin_excluded": False, "mapping_suspect": False}


def art(**kw):
    features = dict(ART["features"], **kw.pop("features", {}))
    return dict(ART, features=features, **kw)


def test_groups():
    assert groups.group_of(art()) == ("A", [])
    assert groups.group_of(art(gate="fail", checks={"items": "fail"})) == ("B", ["items"])
    assert groups.group_of(art(features={"mutatis": 1})) == ("C", ["complex:mutatis"])
    assert groups.group_of(art(gate="deferred", checks={"mutatis": "deferred"})) == ("C", ["deferred:mutatis"])
    assert groups.group_of(art(defects=["N2"])) == ("C", ["defect:N2"])
    assert groups.group_of(art(pin_excluded=True)) == ("X", ["pin"])
    assert groups.group_of(art(), {"L1"}) == ("X", ["holdout"])


def test_balance_caps_law_and_category():
    rows = [{"key": f"L{law}.A{i}", "law": f"L{law}", "category": c, "group": "A"}
            for law in range(20) for i in range(8) for c in ("general",)]
    rows += [{"key": f"L{law}.D{i}", "law": f"L{law}", "category": "definition", "group": "A"}
             for law in range(4) for i in range(2)]
    chosen = groups.balance(rows)
    general = [k for k in chosen if ".A" in k]
    defs = [k for k in chosen if ".D" in k]
    assert len(defs) == 8
    assert len(general) == len(defs)   # two categories: an even split is the best possible
    assert chosen == groups.balance(list(reversed(rows)))
