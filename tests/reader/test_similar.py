# SPDX-License-Identifier: Apache-2.0
"""RE4: the judged queries, the deterministic order of the nearest forms and the cluster reading, on a small synthetic index."""
import json
from pathlib import Path

import numpy as np

from lawlean.reader import similar
from lawlean.survey import boilerplate as bp

J = json.loads((Path(__file__).parent / "judged" / "judged_similar.json").read_text(encoding="utf-8"))
QUERIES = [ln for ln in (Path(__file__).parent / "similar_queries.txt").read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]


def test_twenty_judged_queries_and_no_wrong():
    assert len(J["queries"]) == 20 == len(QUERIES) and J["summary"]["wrong"] == 0
    assert J["summary"]["sample_n"] == sum(J["summary"][k] for k in ("correct", "partly", "wrong"))
    assert all(q["why"] and q["verdict"] in ("correct", "partly", "wrong") for q in J["queries"])


def make_index(texts):
    ix = similar.Index()
    for i, t in enumerate(texts):
        norm = bp.normalize(t, numbers=False)
        ix.form_ix[norm] = i
        ix.forms.append(norm)
        ix.raw.append(t)
        ix.members.append([f"L00000{i % 7 + 1}.A{i + 1}"])
    ix.sigs = np.array([bp.signature(bp.shingles(bp.RE_DIGIT.sub("0", f)), ix.a, ix.b) for f in ix.forms])
    return ix


BASE = "위원회는 업무를 수행하기 위하여 필요한 경우에는 관계 행정기관의 장에게 자료의 제출을 요청할 수 있다."
TEXTS = [BASE, BASE.replace("요청할 수 있다", "요청하여야 한다"), "이 법은 국민의 권리를 보호함을 목적으로 한다는 점을 밝히는 규정이다."]


def test_nearest_is_deterministic_and_exact_first():
    ix = make_index(TEXTS)
    a = similar.unit_row(ix, "", BASE, set())
    b = similar.unit_row(ix, "", BASE, set())
    assert a == b
    assert a["nearest"][0]["exact"] and a["nearest"][0]["similarity"] == 1.0
    assert a["nearest"][1]["similarity"] > a["nearest"][2]["similarity"]


def test_cluster_is_reported_with_majority_form_and_difference():
    ix = make_index(TEXTS)
    ix.clusters["C00001"] = {"forms": [0, 1], "major": 0, "n_laws": 2, "majority_laws": 1, "n_units": 2}
    ix.cluster_of = {0: "C00001", 1: "C00001"}
    r = similar.unit_row(ix, "", TEXTS[1], set())
    assert r["status"] == "cluster_member" and r["cluster"]["id"] == "C00001"
    assert r["cluster"]["majority_form"] == BASE and not r["cluster"]["is_majority_form"]
    assert r["cluster"]["differs_from_majority"]
    assert similar.unit_row(ix, "", "전혀 다른 문장으로 아무 관련이 없는 내용을 길게 적은 것이다 그러므로 가깝지 않다.", set())["status"] == "no_close_form"


def test_label_of_unit():
    assert similar.label_of("L000001.A5_2.P1.I3", {"L000001": {"title": "갑법"}}) == "갑법 제5조의2제1항제3호"
