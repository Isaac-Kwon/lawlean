# SPDX-License-Identifier: Apache-2.0
from lawlean.nh import leanscan
from lawlean.nh.leanscan import Ref

SRC = '''import Lean
namespace K
/-- 제1조 ① 대한민국은 민주공화국이다. -/
structure P where
  /-- 12③ 본문: warrant -/
  art12_3 : Prop
  art1_1 a37_2 : Prop
-- a line comment (12④⑥)
theorem foo_follows_from_bar (h : P) : True := by
  have := "-- not a comment"
  trivial
/- block /- nested -/ still comment sorry -/
def x := "/- not a comment -/"
end K
'''


def test_comments_strings_and_nesting():
    sc = leanscan.scan(SRC, "t.lean")
    kinds = [c.kind for c in sc.comments]
    assert kinds.count("doc") == 2 and kinds.count("line") == 1 and kinds.count("block") == 1
    assert "not a comment" in sc.code
    assert sc.sorries == []                        # `sorry` inside a comment does not count
    assert sc.imports == ["Lean"]


def test_declarations_namespaces_and_fields():
    sc = leanscan.scan(SRC)
    names = {d.full: d.kind for d in sc.decls}
    assert names["K.P"] == "structure" and names["K.foo_follows_from_bar"] == "theorem"
    assert {"K.P.art12_3", "K.P.art1_1", "K.P.a37_2"} <= set(names)
    thm = next(d for d in sc.decls if d.kind == "theorem")
    assert thm.signature.startswith("(h : P) : True") and thm.line == 9
    doc = next(c for c in sc.comments if "12③" in c.text)
    assert doc.decl == "K.P.art12_3"


def test_name_refs():
    f = leanscan.name_refs
    assert f("art12_3") == [Ref(12, 3)]
    assert f("Art16") == [Ref(16)]
    assert f("a37_2") == [Ref(37, 2)]
    assert f("art37_1_follows_from_art37_2") == [Ref(37, 1), Ref(37, 2)]
    assert f("Art12_3Strict") == [Ref(12, 3)]
    assert f("art54_3_2") == [Ref(54, 3, 2)]
    assert f("part3") == [] and f("variable") == [] and f("a1") == []


def test_comment_refs_and_ranges():
    def refs(t): return [r for r, _ in leanscan.comment_refs(t)]
    assert refs("제12조제3항 단서") == [Ref(12, 3)]
    assert refs("제12조 ③④") == [Ref(12, 3), Ref(12, 4)]
    assert refs("(12④⑥) 체포") == [Ref(12, 4), Ref(12, 6)]
    assert refs("제54조 제3항 제2호") == [Ref(54, 3, 2)] or refs("제54조제3항제2호") == [Ref(54, 3, 2)]
    assert refs("제3조") == [Ref(3)]
    assert refs("see Art. 12(3)") == [Ref(12, 3)]
    assert refs("제1장 총강 (제1조 – 제9조).") == []             # a chapter label
    assert refs("Arts. 1–39 as formalised") == []
    assert refs("제10조 2문") == [Ref(10)]                       # sentence number is not a paragraph
