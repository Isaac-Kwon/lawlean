# SPDX-License-Identifier: Apache-2.0
from lawlean.lean.symir import Parser
from lawlean.quality import adr_measure as am


def test_outside_terms_splits_local_cited_and_bare():
    definitions = {"개인정보": {"개인정보보호법": {"살아있는개인"}}, "사업자": {"가법": {"갑"}, "나법": {"을"}}}
    families = {"L1": "개인정보보호법", "L2": "다법", "L3": "라법"}
    texts = [("L1.A1", "L1", "개인정보를 처리한다."),
             ("L2.A1", "L2", "「개인정보 보호법」 제2조제1호에 따른 개인정보를 제공한다."),
             ("L3.A1", "L3", "사업자는 개인정보의 목록을 둔다.")]
    stats, bare = am.outside_terms(texts, definitions, families)
    assert stats["pairs_defined_locally"] == 1
    assert stats["pairs_not_local_cited_with_a_law"] == 1
    assert stats["bare_one_definition_elsewhere"] == 1 and stats["bare_several_definitions_elsewhere"] == 1
    assert bare == {"개인정보": 1, "사업자": 1}


def test_family_folds_decree_and_rule():
    assert am.family("소음ㆍ진동관리법 시행규칙") == am.family("소음ㆍ진동관리법")


def test_formula_json_flattens_conjunctions():
    tree = Parser("∀ x. A(x) ∧ B(x) ∧ ¬C(x)").parse()
    obj = am.to_json(tree)
    assert obj["op"] == "forall" and obj["body"]["op"] == "and" and len(obj["body"]["args"]) == 3
    sizes = am.format_sizes(["A(x) ∧ B(x)"], lambda f: Parser(f).parse())
    assert sizes["formulas"] == 1 and sizes["atoms"] == 2 and sizes["json_chars"] > sizes["string_chars"]
