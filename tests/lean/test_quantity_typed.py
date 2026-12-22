# SPDX-License-Identifier: Apache-2.0
"""XK6 step 2: typed quantity predicates only where the statute text and the translation's atom agree."""
import pytest

from lawlean.lean import quantity as Q
from lawlean.leangen.typed import TypedEmitter


def doc(vocab_name, act, arity=2):
    return {"law": "L1", "vocab": [{"name": vocab_name, "arity": arity, "kind": "prim"},
                                   {"name": "통지", "arity": 1, "kind": "prim"},
                                   {"name": "회의", "arity": 1, "kind": "prim"}],
            "norms": [{"id": "N1", "src": "L1.A1.P1", "kind": "obligation", "vars": ["a", "e"],
                       "subject": "회의(a)", "cond": "회의(a)", "act": act}]}


def emit(d, text):
    em = TypedEmitter(d, False, True, texts={"L1.A1.P1": text}, laws=lambda name: None)
    return em.emit(), em


def test_agree_lead():
    text, em = emit(doc("7일전까지", "∃ e. 통지(e) ∧ 7일전까지(a, e)"), "회의 개최 7일 전까지 통지하여야 한다.")
    assert "(Quantity.lead ({ days := 7 }) w a e)" in text
    assert em.qcount["agree_lead"] == 1 and em.quses[-1]["agree"] == "lead"


def test_agree_share_with_base():
    text, em = emit(doc("재적위원3분의2이상", "회의(a) ∧ 재적위원3분의2이상(a, e)"), "재적위원 3분의 2 이상의 찬성으로 의결한다.")
    assert "(Quantity.shareIs .ge .enrolled 2 3 w a e)" in text
    assert "«재적위원□»" not in text


@pytest.mark.parametrize("name,sentence,why", [
    ("재적위원3분의2이상", "출석위원 3분의 2 이상의 찬성으로 의결한다.", "base"),          # 출석 in the text, 재적 in the name
    ("재적위원3분의2이상", "재적위원 3분의 2 초과의 찬성으로 의결한다.", "comparator"),
    ("재적위원3분의2이상", "재적위원 4분의 3 이상의 찬성으로 의결한다.", "no_text_value"),
    ("재적위원3분의2이상", "위원 3분의 2 이상의 찬성으로 의결한다.", "base"),               # the text names no base
])
def test_keep_when_disagree(name, sentence, why):
    text, em = emit(doc(name, f"회의(a) ∧ {name}(a, e)"), sentence)
    assert "Quantity.shareIs" not in text
    assert em.qcount["agree_" + why] == 1
    assert "(«재적위원□» (.bound .ge (.ratio" in text          # the atom is what the plain emitter makes


def test_before_needs_the_relation():
    # "7일 전" in the name but the text counts 7 days after: kept
    text, em = emit(doc("7일전까지", "∃ e. 통지(e) ∧ 7일전까지(a, e)"), "회의 후 7일 이내에 통지하여야 한다.")
    assert "Quantity.lead" not in text and em.qcount["agree_relation"] == 1


def test_group_emit_and_korean():
    from lawlean.leangen import emit as E
    d = doc("재적위원3분의2이상", "회의(a) ∧ 재적위원3분의2이상(a, e)")
    d["norms"].append({"id": "N2", "src": "L1.A1.P1", "kind": "obligation", "vars": ["a", "e"], "subject": "회의(a)",
                       "cond": "회의(a)", "act": "∃ e. 통지(e) ∧ 7일전까지(a, e)"})
    d["vocab"].append({"name": "7일전까지", "arity": 2, "kind": "prim"})
    res = E.emit_group(d, units={"L1.A1.P1": {"text": "재적위원 3분의 2 이상의 찬성. 회의 7일 전까지 통지한다.", "label_ko": "제1조제1항"}}, autofix=True,
                       quantity_args={"laws": lambda n: None})
    assert "Quantity.shareIs .ge .enrolled 2 3" in res["pure"] and "Quantity.lead" in res["pure"]
    assert res["quantities"]["counts"]["typed_share"] == 1 and res["quantities"]["counts"]["typed_lead"] == 1


def test_units_are_never_converted():
    # 1년 in the text, 12개월 in the name: a different value, kept
    text, em = emit(doc("12개월전까지", "∃ e. 통지(e) ∧ 12개월전까지(a, e)"), "회의 1년 전까지 통지하여야 한다.")
    assert "Quantity.lead" not in text and em.qcount["agree_no_text_value"] == 1


def test_no_text_no_change():
    em = TypedEmitter(doc("7일전까지", "∃ e. 통지(e) ∧ 7일전까지(a, e)"), False, True, laws=lambda name: None)
    assert "Quantity.lead" not in em.emit()


def test_facts_and_agree_pure():
    f = Q.atom_facts("재적□", {"t": "ratio", "num": 1, "den": 2})
    assert f.base == "재적" and f.cmp is None
    tv, why = Q.agree(f, Q.text_quantities("재적위원 2분의 1"))
    assert tv is None and why == "comparator"          # an exact share has no typed predicate yet


def test_korean_reading_of_typed_atoms():
    from lawlean.leangen import backtranslate as B
    d = doc("재적위원3분의2이상", "회의(a) ∧ 재적위원3분의2이상(a, e)")
    d["vocab"].append({"name": "7일전까지", "arity": 2, "kind": "prim"})
    d["norms"][0]["cond"] = "회의(a) ∧ 7일전까지(a, e)"
    from lawlean.leangen import emit as E
    res = E.emit_group(d, units={"L1.A1.P1": {"text": "재적위원 3분의 2 이상의 찬성. 회의 7일 전까지 통지한다.",
                                              "label_ko": "제1조"}}, autofix=True, quantity_args={"laws": lambda n: None})
    n = B.parse_lean(res["pure"])[0]
    assert B.Q.value_ko  # module wired
    assert n["fields"]["cond"][1][1][0] == "qlead" and n["fields"]["act"][1][1][0] == "qshare"


# ── XK6c: 과반수, 원 amounts, 일 이내 / 일 이상 ──────────────────────────────────────────────────────────────────
def test_majority_of_enrolled():
    text, em = emit(doc("재적위원과반수", "회의(a) ∧ 재적위원과반수(a, e)"), "재적위원 과반수의 찬성으로 의결한다.")
    assert "(Quantity.shareIs .gt .enrolled 1 2 w a e)" in text
    assert em.qcount["agree_share"] == 1 and em.quses[-1]["agree"] == "share"


@pytest.mark.parametrize("sentence,why", [
    ("출석위원 과반수의 찬성으로 의결한다.", "base"),
    ("재적위원 3분의 2 이상의 찬성으로 의결한다.", "no_text_value"),
    ("위원 과반수의 찬성으로 의결한다.", "base"),
])
def test_majority_kept_when_disagree(sentence, why):
    text, em = emit(doc("재적위원과반수", "회의(a) ∧ 재적위원과반수(a, e)"), sentence)
    assert "Quantity.shareIs" not in text and em.qcount["agree_" + why] == 1


def test_money_agrees():
    text, em = emit(doc("100만원이하", "회의(a) ∧ 100만원이하(a)", arity=1), "100만원 이하의 과태료를 부과한다.")
    assert "(Quantity.moneyIs .le 1000000 w a)" in text and em.qcount["agree_money"] == 1


@pytest.mark.parametrize("sentence,why", [
    ("100만원 이상의 과태료를 부과한다.", "comparator"),
    ("200만원 이하의 과태료를 부과한다.", "no_text_value"),
])
def test_money_kept_when_disagree(sentence, why):
    text, em = emit(doc("100만원이하", "회의(a) ∧ 100만원이하(a)", arity=1), sentence)
    assert "Quantity.moneyIs" not in text and em.qcount["agree_" + why] == 1


def test_span_within_agrees():
    text, em = emit(doc("30일이내", "∃ e. 통지(e) ∧ 30일이내(a, e)"), "회의 후 30일 이내에 통지하여야 한다.")
    assert "(Quantity.span .le ({ days := 30 }) w a e)" in text


# ── XK6d: span guard (N일 이내 / 이상) and 반수 이상, N할 ─────────────────────────────────────────────────────────
def span_doc(name):
    return doc(name, f"∃ e. 통지(e) ∧ {name}(a, e)")


@pytest.mark.parametrize("name,sentence,span", [
    ("30일이내", "회의 후 30일 이내에 통지하여야 한다.", ".le"),
    ("30일이내", "그 사실을 안 날부터 30일 이내에 통지하여야 한다.", ".le"),     # an anchor only the text names is fine
    ("30일이상", "회의 후 30일 이상 지난 때에 통지한다.", ".ge"),
])
def test_span_agrees_with_text(name, sentence, span):
    text, em = emit(span_doc(name), sentence)
    assert f"(Quantity.span {span} ({{ days := 30 }}) w a e)" in text
    assert em.qcount["agree_span"] == 1 and em.quses[-1]["agree"] == "span"


@pytest.mark.parametrize("name,sentence,why", [
    ("30일이내", "회의 후 60일 이내에 통지하여야 한다.", "no_text_value"),
    ("30일이내", "회의 후 30일 이상 지난 때에 통지한다.", "comparator"),
    ("30일이상", "회의 후 30일 이내에 통지하여야 한다.", "comparator"),
    ("1년이내", "회의 후 12개월 이내에 통지하여야 한다.", "no_text_value"),          # units never converted
])
def test_span_kept_when_text_disagrees(name, sentence, why):
    text, em = emit(span_doc(name), sentence)
    assert "Quantity.span" not in text
    assert em.qcount["agree_span_" + why] == 1 and em.quses[-1]["agree"] == "span_" + why
    assert f"«□» (.bound" in text


def test_span_without_text_unchanged():
    em = TypedEmitter(span_doc("30일이내"), False, True, laws=lambda name: None)
    assert "(Quantity.span .le ({ days := 30 }) w a e)" in em.emit()


def test_half_or_more_typed():
    text, em = emit(doc("재적위원반수이상", "회의(a) ∧ 재적위원반수이상(a, e)"), "재적위원 반수 이상의 출석으로 개의한다.")
    assert "(Quantity.shareIs .ge .enrolled 1 2 w a e)" in text and em.qcount["agree_share"] == 1


def test_half_kept_when_text_differs():
    # 과반수 in the text (more than half), 반수 이상 in the name
    text, em = emit(doc("재적위원반수이상", "회의(a) ∧ 재적위원반수이상(a, e)"), "재적위원 과반수의 출석으로 개의한다.")
    assert "Quantity.shareIs" not in text and em.qcount["agree_comparator"] == 1


def test_tenths_typed():
    text, em = emit(doc("재적위원3할이상", "회의(a) ∧ 재적위원3할이상(a, e)"), "재적위원 3할 이상의 출석으로 개의한다.")
    assert "(Quantity.shareIs .ge .enrolled 3 10 w a e)" in text
    text, em = emit(doc("재적위원3할이상", "회의(a) ∧ 재적위원3할이상(a, e)"), "재적위원 4할 이상의 출석으로 개의한다.")
    assert "Quantity.shareIs" not in text and em.qcount["agree_no_text_value"] == 1
