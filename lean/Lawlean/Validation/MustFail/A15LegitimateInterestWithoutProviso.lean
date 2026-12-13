-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.PIPA_A15_Reading

/-! False claim: the first sentence of 개인정보 보호법 제15조제1항제6호 is enough for the legitimate-interest
ground. The second sentence ("이 경우 … 에 한한다") is a further condition on the same interest. -/

open Lawlean Lawlean.Examples.PIPA15

theorem legitimate_interest_without_proviso (w : World) (x i c b : Entity)
    (hb : «이익» w b) (hx : «귀속» w b x) (hj : «정당한» "L011357.A15.P1.I6" w b)
    (h : A15.P1.I6.main w x i c b) : A15.P1.I6 w x i c := by
  -- PROOF
  exact ⟨b, hb, hx, hj, h, by simp_all [A15.P1.I6.proviso]⟩
  -- QED
