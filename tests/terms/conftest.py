# SPDX-License-Identifier: Apache-2.0
"""A six-term fixture of the term layer, built in memory, plus a tiny graph (laws.jsonl, units.jsonl) it can be checked against."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.terms import load                                    # noqa: E402
from lawlean.terms.load import Data, relation_from               # noqa: E402
from lawlean.terms.model import Term                             # noqa: E402

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"

UNITS = {
    "L000001.A1": {"uid": "L000001.A1", "law_uid": "L000001", "kind": "article", "title": "정의",
                   "text": "재외국민은 국민이다. 외국인은 사람이다. 국민과 외국인은 서로 다르다."},
    "L000001.A2": {"uid": "L000001.A2", "law_uid": "L000001", "kind": "article", "title": "권리",
                   "text": "누구든지 이 법에 따른 권리를 가진다."},
    "L000002.A1": {"uid": "L000002.A1", "law_uid": "L000002", "kind": "article", "title": "정의",
                   "text": "재외국민은 외국에 있는 사람이다."},
}
LAWS = {"L000001": {"uid": "L000001", "title": "시험법", "effective": "2020-01-01"},
        "L000002": {"uid": "L000002", "title": "다른시험법", "effective": "2030-01-01"}}


def term(tid: str, **kw) -> Term:
    lemma = tid.split("@")[0].split("#")[0]
    d = dict(term_id=tid, surface=(lemma,), lemma=lemma, sense="", kind="lexeme", category="natural_person", relative_to="", scope_type="all",
             scope="*", scope_law="", force_at_pin="", base_term="", restrictor="", defined_in="", definition_form="", survey_lex="",
             survey_family="", base_symbol="", gloss_en="", note="", origin="hand")
    d.update(kw)
    return Term(**d)


def rel(rid: str, type_: str | None, a: str | None, b: str | None, status: str = "inferred", scope=None, source_uid: str = "L000001.A1",
        evidence: str = "재외국민은 국민이다.", kind: str = "text", **kw) -> dict:
    d = {"id": rid, "type": type_, "a": a, "b": b, "mode": kw.pop("mode", None), "scope": scope or {"type": "all", "uid": "*"},
         "source": {"kind": kind, "uid": source_uid, "law": "시험법", "force_at_pin": "in_force"}, "status": status, "evidence": evidence,
         "note": "", "group": "fixture"}
    d.update(kw)
    return d


BASE_RELS = [
    rel("TR-1", "subset", "국민", "사람", "statutory", kind="definition", strict=True),
    rel("TR-2", "subset", "외국인", "사람", "inferred", kind="reading", evidence="외국인은 사람이다."),
    rel("TR-3", "disjoint", "국민", "외국인", "inferred", kind="reading", evidence="국민과 외국인은 서로 다르다."),
    rel("TR-4", "subset", "재외국민@L000001", "국민", "statutory", scope={"type": "law", "uid": "L000001"}, kind="definition"),
]


TREATY_UNITS = {"T1.A1": {"unit_uid": "T1.A1", "treaty": "X", "serial": "1", "article": "1", "domestic_effect": "unknown", "note": ""}}


def treaty_rel(rid: str, a: str = "국민", b: str = "사람", status: str = "inferred", scope=None, units=("T1.A1",)) -> dict:
    return rel(rid, "extended_by_treaty", a, b, status, scope=scope, kind="treaty", treaty={"units": list(units)})


def make_data(extra_rels=(), extra_terms=(), policy=None, rels=None) -> Data:
    terms = [term("사람"), term("국민"), term("외국인"), term("재외국민@L000001", scope_type="law", scope="L000001"),
             term("누구든지", category="person_any"), term("법인", category="non_person")]
    terms += list(extra_terms)
    rs = [relation_from(copy.deepcopy(r)) for r in (BASE_RELS if rels is None else rels)] + [relation_from(copy.deepcopy(r)) for r in extra_rels]
    pol = dict(load.DEFAULT_POLICY)
    pol.update(policy or {})
    data = Data({t.term_id: t for t in terms}, rs, [], {}, pol, dict(TREATY_UNITS))
    data.policy_notes = load.apply_policy(rs, pol)
    return data


@pytest.fixture
def data() -> Data:
    return make_data()


@pytest.fixture
def graph_dir(tmp_path) -> Path:
    g = tmp_path / "graph"
    g.mkdir()
    (g / "laws.jsonl").write_text("\n".join(json.dumps(l, ensure_ascii=False) for l in LAWS.values()) + "\n", encoding="utf-8")
    (g / "units.jsonl").write_text("\n".join(json.dumps(u, ensure_ascii=False) for u in UNITS.values()) + "\n", encoding="utf-8")
    return g


def write_data_dir(d: Path, data: Data) -> Path:
    """The data files of a Data (terms.tsv, relations.jsonl) in a directory, as `terms build --data` reads them."""
    d.mkdir(parents=True, exist_ok=True)
    cols = list(load.TERM_FIELDS)
    with (d / "terms.tsv").open("w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(cols) + "\n")
        for t in data.terms.values():
            fh.write("\t".join("|".join(t.surface) if c == "surface" else getattr(t, c) for c in cols) + "\n")
    with (d / "relations.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for r in data.rels:
            fh.write(json.dumps(r.raw, ensure_ascii=False) + "\n")
    (d / "treaty_units.tsv").write_text("unit_uid\ttreaty\tserial\tarticle\tdomestic_effect\tnote\n" + "".join(
        "\t".join(u[c] for c in ("unit_uid", "treaty", "serial", "article", "domestic_effect", "note")) + "\n" for u in data.treaty_units.values()), encoding="utf-8")
    (d / "policy.json").write_text(json.dumps(data.policy, ensure_ascii=False), encoding="utf-8")
    return d
