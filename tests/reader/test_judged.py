# SPDX-License-Identifier: Apache-2.0
"""The 20 articles judged against the statute text (data/judged_bundles.json): their bundle parts must not change."""
import json
from pathlib import Path

import pytest

from lawlean.reader import bundle, graphio

from .conftest import EXTRACT, GRAPH, real

J = json.loads((Path(__file__).parent / "judged" / "judged_bundles.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ctx():
    g = graphio.load_graph(GRAPH)
    c = bundle.Ctx(g, EXTRACT, "2026-12-09", set(), [], {})
    c.load_mutatis(EXTRACT / "mutatis.jsonl")
    c.load_terms(GRAPH)
    return c


def test_judgement_file_is_complete():
    assert len(J["articles"]) == 20 and J["summary"]["wrong"] == 0
    assert all(a["why"] and a["verdict"] in ("correct", "partly", "wrong") for a in J["articles"])


@real
@pytest.mark.parametrize("a", J["articles"], ids=[a["uid"] for a in J["articles"]])
def test_bundle_parts_of_judged_article(ctx, a):
    uid = a["uid"]
    rt = {e["dst_law"]: e.get("title") for rows in ctx.g.lawgo.values() for e in rows
          if e["type"] == "admrule_delegation" and e.get("dst_law")}
    b = bundle.build_bundle(ctx, uid, rt, bundle.law_buchik_index(ctx, ctx.g.arts[uid].law), 20000)
    d, e, x = b["delegation"], b["effective"], a["expect"]
    assert sorted({t["uid"] for m in b["mutatis"] for t in m["targets"]}) == x["mutatis_targets"]
    assert [[s["from"], s["to"]] for m in b["mutatis"] for s in m.get("substitutions", [])] == x["substitutions"]
    assert all(s["rule_based"] for m in b["mutatis"] for s in m.get("substitutions", []))
    assert sorted(t["term"] for t in b["terms"]["used"]) == x["terms_used"]
    assert sorted(t["term"] for t in b["terms"]["defines"]) == x["terms_defined"]
    assert sorted({y["dst"] for y in d["delegates"]}) == x["delegates_to"]
    assert sorted(y["article"] for y in d["lower_articles"]) == x["lower_articles"]
    assert sorted(y["article"] for y in d["upper"]) == x["upper"]
    assert (d["n_admrule"], d["n_ordinance"]) == (x["n_admrule"], x["n_ordinance"])
    assert (b["later_text"], e["effective"], e["n_mentions"]) == (x["later_text"], x["effective"], x["n_mentions"])
