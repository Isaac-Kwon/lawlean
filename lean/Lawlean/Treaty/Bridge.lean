-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Treaty.Basic
import Lawlean.Treaty.Gen.Units
import Lawlean.Terms.Gen.Treaty

/-!
# Lawlean.Treaty.Bridge: the two notions of domestic effect

`Lawlean.Terms.Treaty.DomesticEffect_*` (term-relation layer, one opaque proposition per treaty unit that appears in a
`TreatyExt` relation) and `Lawlean.Treaty.DomesticEffect` (this module, one predicate over all provision units) both say that a
treaty provision has domestic legal effect under 헌법 제6조제1항. They are separate opaque declarations, so Lean cannot relate
them by itself. The bridge below is a `Prop`, in no bundle and not an axiom: a proof that wants to use a statute-layer
`TreatyExt` relation together with a `Lawlean.Treaty` theorem takes `DomesticEffectAgrees` as an argument, like any other
hypothesis. The treaty_ext run cuts some provisions finer (a sentence) than the term layer (the paragraph); there the effect of
the whole provision is identified with the effect of each of its sentence units, which is a modelling choice, stated here.

[한국어] 두 가지 국내법적 효력 가설을 잇는 명제. 공리가 아니라 인자로 받는 가정이다.
-/

namespace Lawlean.Treaty

open Lawlean.Terms.Treaty

/-- The two notions of domestic effect agree on every treaty provision that both layers name. Hypothesis, status open. -/
def DomesticEffectAgrees : Prop :=
  (DomesticEffect Gen.unit_T188_A37_Id ↔ «DomesticEffect_T188.A37.Id») ∧
  (DomesticEffect Gen.unit_T188_A40_P2_Ib_i ↔ «DomesticEffect_T188.A40.P2.Ib.i») ∧
  (DomesticEffect Gen.unit_T188_A40_P2_Ib_ii ↔ «DomesticEffect_T188.A40.P2.Ib.ii») ∧
  (DomesticEffect Gen.unit_T2288_A2_P1 ↔ «DomesticEffect_T2288.A2.P1») ∧
  (DomesticEffect Gen.unit_T231_A14_P2 ↔ «DomesticEffect_T231.A14.P2») ∧
  (DomesticEffect Gen.unit_T231_A14_P3_Ig ↔ «DomesticEffect_T231.A14.P3.Ig») ∧
  (DomesticEffect Gen.unit_T231_A26 ↔ «DomesticEffect_T231.A26») ∧
  (DomesticEffect Gen.unit_T231_A7_S1 ↔ «DomesticEffect_T231.A7») ∧
  (DomesticEffect Gen.unit_T231_A9_P1_S1 ↔ «DomesticEffect_T231.A9.P1») ∧
  (DomesticEffect Gen.unit_T231_A14_P3_Id_S1 ↔ «DomesticEffect_T231.A14.P3.Id»)

/-- Under the bridge, a statute-layer hypothesis gives the effect of the unit of this module. -/
theorem domesticEffect_of_terms_A26 (h : DomesticEffectAgrees) (hd : «DomesticEffect_T231.A26») :
    DomesticEffect Gen.unit_T231_A26 :=
  h.2.2.2.2.2.2.1.mpr hd

end Lawlean.Treaty
