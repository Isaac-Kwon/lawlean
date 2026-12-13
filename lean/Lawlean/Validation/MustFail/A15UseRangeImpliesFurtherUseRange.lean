-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.PIPA_A15_Reading

/-! False claim: a use within the range of the collection purpose (개인정보 보호법 제15조제1항) is by the text
also within a range reasonably related to that purpose (제3항). Both use the same purpose and range symbols,
but the link between "범위" set by the purpose and "합리적으로 관련된 범위" is not in the text; the proved version
takes it as a hypothesis (`A15.P3.range_from_P1`). -/

open Lawlean Lawlean.Examples.PIPA15

theorem use_range_implies_further_use_range (w : World) (x i c e : Entity)
    (hu : A15.P1.use.act w (x, i, c, e)) :
    ∃ p s, «목적» w p ∧ «목적의» w c p ∧
      «범위» w s ∧ «관련» w s p ∧ «합리적» "L011357.A15.P3" w s p ∧ «범위안» w e s := by
  -- PROOF
  obtain ⟨_, _, _, p, s, hp, hcp, hs, hb, hin⟩ := hu
  exact ⟨p, s, hp, hcp, hs, by simpa using hb, by simpa using hb, hin⟩
  -- QED
